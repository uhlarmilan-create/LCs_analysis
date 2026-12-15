"""Rozklad svetelnej krivky na zložky: zákrytové dvojhviezdy (aj viac naraz, 2+2, 2+1), pulzačné módy,
ich harmonické a kombinácie, nesínusové periodické signály, trend a nulové hladiny sád.

Model v RELATÍVNOM TOKU (svetlo zložiek sa sčítava, magnitúdy nie):

    F(t) = baseline(t) + Σ_zložky s_set · s_sektor · ΔF_k(t − δ_sektor) + ε

Postup (zovšeobecnenie STAR SHADOW, IJspeert et al. 2024, na viac dvojhviezd; prewhitening podľa
OGLE/Breger; striedavé odčítanie 2+2 podľa Zasche et al. 2025 je špeciálny prípad backfittingu):

1. Detekcia: v rezíduách GLS amplitúdové spektrum (3 najvyššie píky) + BLS. Pre každý pík sa testuje
   viac hypotéz: harmonická n·f_orb existujúcej dvojhviezdy (viazaná frekvencia), kombinácia
   n·f_i ± m·f_j existujúcich módov (viazaná), voľný sínus, nová EB s P = 1/f alebo 2/f,
   nesínusový periodický signál. Prijme sa hypotéza s najväčším poklesom BIC (prah ΔBIC a S/N).
   BIC aj S/N sú korigované na červený šum (faktor β z binovaných rezíduí, metóda časového
   priemerovania – Pont et al. 2006), inak by pri 10⁴ bodoch TESS prešiel takmer každý šum.
   Nový voľný sínus bližšie než 1.5/ΔT k existujúcej frekvencii sa odmietne (rozlíšenie).
2. Backfitting (Hastie & Tibshirani 1990) do ustálenia: každá zložka sa refituje na
   (dáta − ostatné zložky − baseline); Huberove váhy potláčajú odľahlé body.
3. Voliteľne parametre po sektoroch (EB: posun času δ a škála hĺbky – LTTE, zmena sklonu)
   a škála amplitúdy každej zložky pre každú sadu (rôzne filtre/prístroje).
4. Spoločný záverečný fit všetkých nelineárnych parametrov (scipy least_squares, baseline
   variable projection) → kovariančná matica (škálovaná β²) → chyby periód.
5. Spätné vyraďovanie zložiek, ktoré po spoločnom fite už nezlepšujú BIC.

Klasifikácia zložiek je orientačná (tvar + perióda/frekvencia), nie náhrada katalógu.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
from scipy.optimize import least_squares

from . import ebmodel as EB
from . import parallel
from .period import cov_from_jac
from .stats import huber_weights as _huber, med_dt as _med_dt, red_noise_beta, \
    segment_labels as segments, time_bin as _bin, wlstsq as _wlstsq


# ------------------------------------------------------------------ zložka
@dataclass(eq=False)
class Component:
    kind: str                         # 'eb' | 'mode' | 'periodic' | 'harm' | 'comb'
    period: float
    label: str = ""
    t0: Optional[float] = None
    amplitude: float = 0.0            # polamplitúda (sínus) / hĺbka primárneho minima (EB), rel. tok
    n_par: int = 0
    dbic: float = 0.0
    snr: Optional[float] = None
    klass: str = ""
    note: str = ""
    fixed: bool = False               # pevná perióda (zadaná používateľom)
    sigma_p: Optional[float] = None
    # EB
    eb: Optional[EB.EBFit] = None
    eb_cfg: dict = field(default_factory=lambda: {"profile": "mik", "use_c": False, "n_cos": 2})
    upgraded: int = 0                 # koľkokrát sa už skúšal pružnejší profil
    # sínusové rady
    coef: Optional[np.ndarray] = None  # [sin1, cos1, sin2, cos2, ...]
    nharm: int = 1
    t_ref: float = 0.0
    # viazané frekvencie
    owner: Optional["Component"] = None    # harm: n·f(owner)
    n: int = 0
    parents: tuple = ()                    # comb: ((comp, n), (comp, m))
    # škály
    set_scale: dict = field(default_factory=dict)       # set -> škála amplitúdy
    sec_par: dict = field(default_factory=dict)         # sektor -> (δ [d], škála) – len EB
    sec_lin: dict = field(default_factory=dict)         # úsek tvaru -> lineárne koef. EB (A1, A2, a_k, b_k)
    shape_tested: bool = False                          # test tvaru po úsekoch už prebehol
    sec_eph: list = field(default_factory=list)         # EB: lokálne efemeridy po sektoroch (kontrola aliasu)
    alias_note: str = ""
    sec_dphi: dict = field(default_factory=dict)        # EB: sektor -> posun fázy sek. minima dφ_II (stáčanie apsíd)
    apsid_tested: bool = False

    @property
    def frequency(self):
        return 1.0 / self.period

    def hdrop(self):
        """Harmonická orbity EB: kosínusová zložka n·f s n ≤ n_cos je už v modeli EB (členy a_n) –
        bola by s ním kolineárna (obrovské opačné amplitúdy). Vracia index koeficientu pevne 0 (1 = cos) alebo −1."""
        if self.kind == "harm" and self.owner is not None and self.owner.kind == "eb" and self.owner.eb is not None:
            if self.n <= self.owner.eb.n_cos:
                return 1
        return -1

    def sync(self):
        """Viazané frekvencie podľa rodičov (harmonická orbity aj vo fáze s T0 dvojhviezdy)."""
        if self.kind == "harm" and self.owner is not None:
            self.period = 1.0 / (self.n * self.owner.frequency)
            if self.owner.kind == "eb" and self.owner.eb is not None:
                self.t_ref = float(self.owner.eb.t0)
            if self.coef is not None and self.hdrop() >= 0:
                self.coef[self.hdrop()] = 0.0
        elif self.kind == "comb" and self.parents:
            f = sum(m * c.frequency for c, m in self.parents)
            self.period = 1.0 / f

    def base_curve(self, t):
        t = np.asarray(t, float)
        if self.kind == "eb":
            return self.eb.model(t) - self.eb.p("m0")
        X = _fdesign(t - self.t_ref, self.frequency, self.nharm)
        return X @ self.coef

    # ---- EB: lineárne stĺpce (tvar miním je nelineárny, hĺbky a kosínusové/sínusové členy lineárne)
    def eb_sec(self, s):
        """EB model sektora s: sekundárne minimum posunuté o dφ_II (stáčanie priamky apsíd)."""
        dp = self.sec_dphi.get(int(s), 0.0) if self.sec_dphi else 0.0
        if dp == 0.0:
            return self.eb
        fr = copy.copy(self.eb)
        v = fr.values.copy(); i = fr.names.index("phII")
        v[i] = v[i] + dp
        fr.values = v
        return fr

    def lin_X(self, t, fr=None):
        """Lineárne stĺpce modelu EB bez konštanty: model − m0 = lin_X(t) @ koef."""
        fr = fr or self.eb
        d = dict(zip(fr.names, fr.values))
        X, ln = EB._lin_columns(fr.kind, fr.sign, fr.n_cos, fr.n_sin, d, np.asarray(t, float) - fr.t_ref)
        return X[:, 1:], ln[1:]

    def lin_names(self):
        fr = self.eb
        return ["A1", "A2"] + [f"a{k}" for k in range(1, fr.n_cos + 1)] + [f"b{k}" for k in range(1, fr.n_sin + 1)]

    def global_lin(self):
        return np.array([self.eb.p(n) for n in self.lin_names()])

    def shifted_times(self, t, sec):
        """Čas posunutý o δ sektora a škála hĺbky pre každý bod."""
        kk = np.ones(len(t))
        if sec is None or not self.sec_par:
            return t, kk
        tt = t.copy()
        for s, (d, k) in self.sec_par.items():
            m = sec == s
            tt[m] = t[m] - d; kk[m] = k
        return tt, kk

    def curve(self, t, si=None, sec=None, shp=None):
        """Príspevok k relatívnemu toku; si/sec/shp = index sady, sektora a úseku tvaru pre každý bod
        (škály amplitúdy po sadách; EB: posun času a škála po sektoroch, tvar miním po úsekoch)."""
        t = np.asarray(t, float)
        if self.kind == "eb" and ((sec is not None and (self.sec_par or self.sec_dphi))
                                  or (shp is not None and self.sec_lin)):
            tt, kk = self.shifted_times(t, sec)
            if sec is not None and self.sec_dphi:
                out = np.empty(len(t))
                for s in np.unique(sec):
                    m = sec == s
                    out[m] = self._eb_piece(tt[m], kk[m], None if shp is None else shp[m], self.eb_sec(s))
            else:
                out = self._eb_piece(tt, kk, shp, self.eb)
        else:
            out = self.base_curve(t)
        if si is not None and self.set_scale:
            sc = np.ones(len(t))
            for s, k in self.set_scale.items():
                sc[si == s] = k
            out = out * sc
        return out

    def _eb_piece(self, tt, kk, shp, fr):
        if shp is not None and self.sec_lin:
            X, _ = self.lin_X(tt, fr)
            out = np.empty(len(tt)); done = np.zeros(len(tt), bool)
            for g, cf in self.sec_lin.items():
                m = shp == g
                if m.any():
                    out[m] = X[m] @ cf; done[m] = True
            if not done.all():
                out[~done] = kk[~done] * (X[~done] @ self.global_lin())
            return out
        return kk * (fr.model(tt) - fr.p("m0"))

    def depends_on(self, other):
        return self.owner is other or any(c is other for c, _m in self.parents)


@dataclass
class Decomposition:
    t: np.ndarray
    flux: np.ndarray
    w: np.ndarray
    set_index: np.ndarray
    sector: np.ndarray
    components: list
    baseline: np.ndarray
    bic: float
    rms: float
    beta: float
    log: list = field(default_factory=list)
    kind_in: str = "mag"
    order: Optional[np.ndarray] = None     # poradie bodov vzhľadom na vstup
    shape_seg: Optional[np.ndarray] = None  # úseky tvaru EB (napr. orbity TESS)

    def model(self, exclude=(), include=None):
        m = np.zeros(len(self.t))
        for c in self.components:
            if c in exclude or (include is not None and c not in include):
                continue
            m += c.curve(self.t, self.set_index, self.sector, self.shape_seg)
        return m

    @property
    def residuals(self):
        return self.flux - self.baseline - self.model()

    def group(self, c):
        """Zložka + všetko, čo je na ňu viazané (harmonické orbity)."""
        return [c] + [d for d in self.components if d.kind == "harm" and d.owner is c]

    def isolated(self, c):
        """Dáta mínus všetky ostatné zložky a baseline – tok zložky c (+ jej harmonické) + šum."""
        return self.flux - self.baseline - self.model(exclude=self.group(c))

    def isolated_input_units(self, c):
        fl = 1.0 + self.isolated(c)
        if self.kind_in == "mag":
            return -2.5 * np.log10(np.maximum(fl, 1e-6))
        return fl

    def sector_times(self, c):
        """Pre EB s parametrami po sektoroch: [(sektor, t_stred, T0 + δ, škála)]."""
        out = []
        for s, (d, k) in sorted(c.sec_par.items()):
            m = self.sector == s
            if m.any():
                tm = float(np.mean(self.t[m]))
                E = np.round((tm - c.t0) / c.period)
                out.append((s, tm, c.t0 + E * c.period + d, k))
        return out


# ------------------------------------------------------------------ pomocné
def _fdesign(tau, f, nharm):
    """Stĺpce [sin x, cos x, sin 2x, cos 2x, ...]; vyššie harmonické rekurenciou (2 trig. volania
    namiesto 2·nharm). Fáza sa redukuje mod 1 – pri τ ~ 10³ d a f ~ 10 c/d by inak chyba zaokrúhlenia rástla."""
    ph = np.mod(f * np.asarray(tau, float), 1.0)
    x = 2 * np.pi * ph
    s1, c1 = np.sin(x), np.cos(x)
    out = np.empty((len(x), 2 * nharm))
    out[:, 0] = s1; out[:, 1] = c1
    s, c = s1, c1
    for h in range(2, nharm + 1):
        s, c = s * c1 + c * s1, c * c1 - s * s1
        if h % 8 == 0:                       # obnova presnosti (akumulácia chyby rekurencie)
            xh = 2 * np.pi * np.mod(h * ph, 1.0)
            s, c = np.sin(xh), np.cos(xh)
        out[:, 2 * h - 2] = s; out[:, 2 * h - 1] = c
    return out


def bic_eff(r, w, k, beta=1.0):
    """BIC s efektívnym počtom nezávislých bodov n/β² (korekcia červeného šumu)."""
    n = len(r)
    neff = max(n / beta ** 2, k + 2.0)
    chi = float(np.sum(w * r ** 2) / np.mean(w))
    return neff * np.log(max(chi, 1e-300) / n) + k * np.log(neff)


def to_flux(y, e, kind, set_index):
    """Magnitúdy → relatívny tok, každá sada normovaná na medián 1."""
    y = np.asarray(y, float)
    if kind == "mag":
        F = 10 ** (-0.4 * (y - np.median(y)))
        eF = None if e is None else 0.921034 * F * np.asarray(e, float)
    else:
        F = y.copy(); eF = None if e is None else np.asarray(e, float).copy()
    for s in np.unique(set_index):
        m = set_index == s
        med = np.median(F[m])
        F[m] /= med
        if eF is not None:
            eF[m] /= med
    return F, eF


def _weights(eF, n):
    """Váhy 1/σ²; chýbajúce/nekonečné/nulové chyby (napr. sady bez chýb spojené so sadami s chybami)
    dostanú medián váh ostatných bodov. Bez chýb → rovnaké váhy."""
    if eF is None:
        return np.ones(n)
    eF = np.asarray(eF, float)
    ok = np.isfinite(eF) & (eF > 0)
    if not ok.any():
        return np.ones(len(eF))
    w = np.empty(len(eF))
    w[ok] = 1.0 / np.maximum(eF[ok], 1e-6) ** 2
    w[~ok] = np.median(w[ok])
    return w / np.mean(w)


def _baseline_design(t, set_index, seg, degree, knot=2.5):
    """Lineárny model pozadia: po sadách a úsekoch polynóm (degree ≥ 0) alebo kubický B-spline (degree = -1,
    uzly každých `knot` dní – zachytí systematiku s časovou škálou ≳ 2·knot, nie zákryty ani pulzácie)."""
    cols = []
    for s in np.unique(set_index):
        for g in np.unique(seg[set_index == s]):
            m = (set_index == s) & (seg == g)
            tt = t[m]; tc = 0.5 * (tt.min() + tt.max()); hs = max(0.5 * (tt.max() - tt.min()), 1e-6)
            L = float(tt.max() - tt.min())
            if degree == -1 and L > 1.5 * knot and m.sum() >= 40:
                from scipy.interpolate import BSpline
                nseg = max(int(round(L / knot)), 1)
                inner = np.linspace(tt.min(), tt.max(), nseg + 1)
                kn = np.concatenate([[inner[0]] * 3, inner, [inner[-1]] * 3])
                D = BSpline.design_matrix(np.clip(tt, inner[0], inner[-1]), kn, 3).toarray()
                for j in range(D.shape[1]):
                    col = np.zeros(len(t)); col[m] = D[:, j]
                    cols.append(col)
                continue
            dmax = degree if degree >= 0 else (1 if degree == -1 else 0)   # krátky úsek pri spline: priamka
            for d in range(dmax + 1):
                col = np.zeros(len(t)); col[m] = ((t[m] - tc) / hs) ** d
                cols.append(col)
    return np.column_stack(cols)


def _gp_mean(t, r, w, sigma, rho_min, cache=None, optimize=True):
    """Stredná hodnota Gaussovho procesu (celerite2, SHO s Q = 1/√2 ≈ Matérn) pre rezíduá r.
    Hyperparametre (amplitúda, ρ ≥ rho_min) sa odhadnú maximálnou vierohodnosťou. Vracia (krivka, ρ, k_eff)."""
    import celerite2
    from celerite2 import terms
    from scipy.optimize import minimize
    yerr = sigma / np.sqrt(np.maximum(w, 1e-12))
    r = r - np.average(r, weights=w)

    def build(p):
        s0, rho = np.exp(p[0]), rho_min + np.exp(p[1])
        gp = celerite2.GaussianProcess(terms.SHOTerm(sigma=s0, rho=rho, Q=1 / np.sqrt(2)), mean=0.0)
        gp.compute(t, yerr=yerr, quiet=True)
        return gp

    p0 = cache if cache is not None else np.array([np.log(max(np.std(r), 1e-6)), np.log(rho_min)])
    if optimize:
        def nll(p):
            try:
                v = -build(p).log_likelihood(r)
            except Exception:  # noqa: BLE001
                return 1e25
            return v if np.isfinite(v) else 1e25
        sol = minimize(nll, p0, method="Nelder-Mead", options={"maxiter": 120, "xatol": 1e-2, "fatol": 0.1})
        p0 = sol.x
    gp = build(p0)
    mu = gp.predict(r, return_cov=False)
    rho = rho_min + float(np.exp(p0[1]))
    # efektívny počet parametrov ~ pokrytý čas / ρ (hladkosť), aspoň 2 hyperparametre
    tt = np.sort(t); d = np.diff(tt); cov_t = float(np.sum(d[d < rho]))
    return mu, p0, 2.0 + cov_t / rho


def amp_spectrum(t, r, fmin, fmax, oversample=5.0, max_n=300000):
    from astropy.timeseries import LombScargle
    T = t.max() - t.min()
    df = 1.0 / (T * oversample)
    nf = int((fmax - fmin) / df)
    if nf > max_n:
        df = (fmax - fmin) / max_n; nf = max_n
    freq = fmin + df * np.arange(1, nf + 1)
    p = LombScargle(t, r, center_data=True, fit_mean=False).power(freq, normalization="psd", method="fast")
    return freq, np.sqrt(np.maximum(4.0 * p / len(t), 0))


def _refine_peak(t, r, w, f0, df, n=81):
    """Spresní polohu píku na jemnej mriežke (±1.5 kroku). Pri dlhých radoch s medzerami
    (napr. sektory TESS o 2 roky) je hrubý krok porovnateľný so vzdialenosťou aliasov
    a nepresná frekvencia by EB fit poslala do susedného aliasu."""
    from astropy.timeseries import LombScargle
    ff = np.linspace(f0 - 1.5 * df, f0 + 1.5 * df, n)
    ff = ff[ff > 0]
    try:
        p = LombScargle(t, r, 1.0 / np.sqrt(np.maximum(w, 1e-30))).power(ff, method="cython")
        return float(ff[int(np.argmax(p))])
    except Exception:  # noqa: BLE001
        return f0


def local_noise(freq, amp, f0, box=1.5):
    """Priemerná amplitúda rezíduí v okne ±box/2 c/d (bez samotného píku)."""
    d = np.abs(freq - f0)
    m = (d < box / 2) & (d > 0.05 * box)
    return float(np.mean(amp[m])) if m.sum() > 5 else float(np.median(amp))


def bls_peak(t, r, w, pmin, pmax, n_freq=20000):
    from astropy.timeseries import BoxLeastSquares
    dt = _med_dt(t)
    durs = np.array([d for d in (0.03, 0.05, 0.08, 0.12, 0.18, 0.27) if 2 * dt < d < 0.3 * pmin])
    if len(durs) == 0:
        durs = np.array([max(2.5 * dt, 0.15 * pmin)])
    freq = np.linspace(1.0 / pmax, 1.0 / pmin, n_freq)
    res = BoxLeastSquares(t, r, dy=1.0 / np.sqrt(w)).power(1.0 / freq, durs, objective="snr")
    pw = np.asarray(res.power)
    i = int(np.argmax(pw))
    sde = (pw[i] - np.mean(pw)) / max(np.std(pw), 1e-30)
    return float(1.0 / freq[i]), float(res.transit_time[i]), float(sde)


# ------------------------------------------------------------------ fit jednotlivých zložiek
def _eb_physical(c: Component):
    """Hĺbky oboch miním nezáporné (pri pružnom profile s viac kosínusmi môže fit „vymeniť“ zákryt
    za záporný zákryt + kosínusy – degenerované, fyzikálne nezmyselné riešenie). Hĺbka nad 100 %
    relatívneho toku je tiež nefyzikálna (fit „zákrytom“ vypĺňa medzeru v dátach alebo trend)."""
    if c.eb is None:
        return False
    a1, a2 = c.eb.p("A1"), c.eb.p("A2")
    return bool(np.isfinite(a1) and np.isfinite(a2) and 0 < a1 < 0.98 and -0.05 * abs(a1) <= a2 < 0.98)


def _guess_t0(t, y, P):
    """Čas minima toku z fázovej krivky. Fáza sa počíta od začiatku dát (t − t_min), nie od JD 0:
    pri JD ~ 2.46e6 by malá chyba periódy (δP/P ~ 1e-6) rozmazala fázu o desiatky cyklov."""
    tref = float(np.median(t))
    ph = np.mod((t - tref) / P, 1.0); nb = 100
    b = np.minimum((ph * nb).astype(int), nb - 1)
    s = np.bincount(b, y, nb); n = np.bincount(b, None, nb)
    prof = np.where(n > 0, s / np.maximum(n, 1), np.inf)
    i = int(np.argmin(prof))
    return float(tref + P * (i + 0.5) / nb)


def fit_eb(t, y, w, P, T0=None, free_period=True, profile="mik", use_c=False, n_cos=2, fast=False,
           dphi=None, phII0=None):
    if T0 is None:
        T0 = _guess_t0(t, y, P)
    fr = EB.fit(t, 1.0 + y, 1.0 / np.sqrt(w), P=P, T0=T0, kind="flux", profile_kind=profile,
                n_cos=n_cos, n_sin=1, free_period=free_period, use_c=use_c, robust=False, fast=fast,
                dphi=dphi, phII0=phII0)
    c = Component(kind="eb", period=fr.period, t0=fr.t0, eb=fr, n_par=fr.n_par - 1,
                  amplitude=float(max(fr.p("A1"), fr.p("A2"))), fixed=not free_period,
                  eb_cfg={"profile": profile, "use_c": use_c, "n_cos": n_cos})
    try:
        c.sigma_p = fr.err("P") or None
    except (ValueError, IndexError):
        pass
    return c


def _fit_sin_lin(t, y, w, f, nharm, t_ref):
    X = _fdesign(t - t_ref, f, nharm)
    X1 = np.column_stack([np.ones(len(t)), X])
    c = _wlstsq(X1, y, w)
    return c[1:]


def fit_mode(t, y, w, f, nharm=1, t_ref=None, refine=True, kind=None):
    """Sínus (nharm = 1) alebo Fourierov rad s voľnou frekvenciou."""
    t_ref = float(np.round(np.mean(t), 1)) if t_ref is None else t_ref
    T = t.max() - t.min()
    if refine:
        def res(p):
            c = _fit_sin_lin(t, y, w, p[0], nharm, t_ref)
            return (y - _fdesign(t - t_ref, p[0], nharm) @ c - np.average(y, weights=w)) * np.sqrt(w)
        sol = least_squares(res, [f], method="lm", x_scale=[1.0 / T], max_nfev=60)
        if np.isfinite(sol.x[0]) and abs(sol.x[0] - f) < 1.0 / T:
            f = float(sol.x[0])
    coef = _fit_sin_lin(t, y, w, f, nharm, t_ref)
    k = kind or ("mode" if nharm == 1 else "periodic")
    return Component(kind=k, period=1.0 / f, coef=coef, nharm=nharm, t_ref=t_ref,
                     n_par=2 * nharm + (0 if k in ("harm", "comb") else 1),
                     amplitude=float(np.hypot(coef[0], coef[1])))


def _periodic_grid_f(t, y, w, f0, nh=6, df=None):
    """Spresnenie frekvencie nesínusového signálu mriežkou χ² s nh harmonickými. Pri dátach z rokov vzdialených
    sektorov je pík GLS hrebeň aliasov s rozostupom 1/ΔT a najvyšší zub nemusí byť správny; pri 2P (slabá
    základná frekvencia) LM s jednou harmonickou skĺzne inam (Y Cyg s41+s55: 2.9845 → 2.975 namiesto 2.9963)."""
    T = float(t.max() - t.min())
    if T <= 0 or len(t) < 40:
        return f0
    gaps = np.diff(np.sort(t))
    big = np.where(gaps > 5.0)[0]
    if not len(big):
        return f0
    edges = np.concatenate([[0], big + 1, [len(t)]])
    ts = np.sort(t)
    seg = max(float(ts[edges[j + 1] - 1] - ts[edges[j]]) for j in range(len(edges) - 1))
    if seg <= 0 or T < 3 * seg:
        return f0
    df = 0.6 / seg if df is None else df
    n = int(min(3000, max(50, 2 * df * T * 4 * nh)))
    nh = int(min(nh, max(1, len(t) // 60)))
    sw = np.sqrt(w); yc = y - np.average(y, weights=w)
    t_ref = float(np.round(np.mean(t), 1))
    best = (np.inf, f0)
    for f in np.linspace(max(f0 - df, 0.5 * f0), f0 + df, n):
        X = _fdesign(t - t_ref, f, nh)
        A = np.column_stack([np.ones(len(t)), X]) * sw[:, None]
        c, *_ = np.linalg.lstsq(A, yc * sw, rcond=None)
        chi = float(np.sum((yc * sw - A @ c) ** 2))
        if chi < best[0]:
            best = (chi, float(f))
    return best[1]


def fit_periodic(t, y, w, P, kmax=30, beta=1.0):
    """Nesínusový periodický signál – počet harmonických podľa BIC."""
    best = None
    f = _periodic_grid_f(t, y, w, 1.0 / P)
    gridded = f != 1.0 / P
    if gridded:                            # dlhá rada s medzerami: 2. stupeň s viac harmonickými, jemnejšie
        f = _periodic_grid_f(t, y, w, f, nh=15, df=1.5 / (6 * (t.max() - t.min())))
    # po mriežke bez LM: so 6 harmonickými LM skĺzol na susedný alias (Y Cyg 2.99639 → 2.99769)
    base = fit_mode(t, y, w, f, min(6, max(1, len(t) // 60)), refine=not gridded)
    f = base.frequency
    for k in range(1, int(min(kmax, len(t) // 20)) + 1):
        c = fit_mode(t, y, w, f, nharm=k, t_ref=base.t_ref, refine=False)
        r = y - c.curve(t)
        b = bic_eff(r - np.average(r, weights=w), w, c.n_par, beta)
        if best is None or b < best[0] - 2:
            best = (b, c)
        elif k > best[1].nharm + 3:
            break
    return best[1]


def _bound(kind, t, y, w, f, t_ref, drop=-1):
    """Viazaná frekvencia (harmonická / kombinácia): len amplitúda a fáza (drop ≥ 0: bez sin/cos stĺpca)."""
    if drop >= 0:
        X = _fdesign(t - t_ref, f, 1)
        X1 = np.column_stack([np.ones(len(t)), X[:, 1 - drop]])
        cc = _wlstsq(X1, y, w)
        coef = np.zeros(2); coef[1 - drop] = cc[1]
        npar = 1
    else:
        coef = _fit_sin_lin(t, y, w, f, 1, t_ref); npar = 2
    return Component(kind=kind, period=1.0 / f, coef=coef, nharm=1, t_ref=t_ref, n_par=npar,
                     amplitude=float(np.hypot(coef[0], coef[1])))


def _copy_meta(new, old):
    for a in ("label", "dbic", "snr", "klass", "note", "fixed", "owner", "n", "parents", "set_scale",
              "sec_par", "upgraded", "sec_lin", "shape_tested", "sec_eph", "alias_note", "sec_dphi", "apsid_tested"):
        setattr(new, a, getattr(old, a))
    new.kind = old.kind
    if new.sec_lin:
        nl = len(new.lin_names()) if new.kind == "eb" and new.eb is not None else -1
        if any(len(v) != nl for v in new.sec_lin.values()):
            new.sec_lin = {}; new.shape_tested = False      # iný profil (napr. viac kosínusov) → nový test
        else:
            new.sec_lin = {k: np.array(v, float) for k, v in new.sec_lin.items()}
    return new


def _eb_linear(c: Component, t, y, w, sec=None):
    """Rýchly refit EB: nelineárne parametre (tvar, P, T0) ostanú, prepočítajú sa hĺbky a kosínusové členy.
    sec: pri posunoch fázy sekundárneho minima po sektoroch (stáčanie apsíd) stĺpce po sektoroch."""
    fr = c.eb
    t = np.asarray(t, float)
    if sec is not None and c.sec_dphi:
        X = None
        for s in np.unique(sec):
            m = sec == s
            f_ = c.eb_sec(s)
            Xs, ln = EB._lin_columns(f_.kind, f_.sign, f_.n_cos, f_.n_sin, dict(zip(f_.names, f_.values)),
                                     t[m] - fr.t_ref)
            if X is None:
                X = np.empty((len(t), Xs.shape[1]))
            X[m] = Xs
    else:
        d = dict(zip(fr.names, fr.values))
        X, ln = EB._lin_columns(fr.kind, fr.sign, fr.n_cos, fr.n_sin, d, t - fr.t_ref)
    cf = _wlstsq(X, 1.0 + y, w)
    vals = fr.values.copy()
    for nm, v in zip(ln, cf):
        vals[fr.names.index(nm)] = v
    a1, a2 = vals[fr.names.index("A1")], vals[fr.names.index("A2")]
    if _eb_physical(c) and not (np.isfinite(a1) and np.isfinite(a2) and 0 < a1 < 0.98
                                and -0.05 * abs(a1) <= a2 < 0.98):
        return c                  # lineárny refit by dal nefyzikálne hĺbky → ponechať predchádzajúce
    fr.values = vals
    c.amplitude = float(max(fr.p("A1"), fr.p("A2")))
    return c


def refit(c: Component, t, y, w, si=None, sec=None, per_sector=False, light=False):
    """Refit zložky na čiastkových dátach y (= dáta − ostatné zložky − baseline).
    light = True: EB len lineárne (rýchle, počas detekcie); plný nelineárny refit inak."""
    # dáta „odškálované“ na referenčnú sadu / sektor
    sc = np.ones(len(t)); tt = t
    if si is not None and c.set_scale:
        for s, k in c.set_scale.items():
            sc[si == s] *= k
    if c.kind == "eb" and per_sector and sec is not None and c.sec_par:
        tt = t.copy()
        for s, (d, k) in c.sec_par.items():
            m = sec == s
            tt[m] = t[m] - d; sc[m] *= k
    ok = np.abs(sc) > 0.05
    yy = np.where(ok, y / np.where(ok, sc, 1), 0.0); ww = np.where(ok, w * sc ** 2, 0.0) + 1e-12
    dph = None
    if c.kind == "eb" and c.sec_dphi:
        if sec is None or not per_sector:
            light = True                      # bez sektorov sa φ_II po sektoroch nedá použiť
        else:
            dph = np.zeros(len(t))
            for s_, v_ in c.sec_dphi.items():
                dph[sec == s_] = v_
    if c.kind == "eb" and light:
        new = _eb_linear(c, tt, yy, ww, sec if per_sector else None)
    elif c.kind == "eb":
        try:
            new = fit_eb(tt, yy, ww, c.period, c.t0, free_period=not c.fixed, **c.eb_cfg,
                         dphi=dph, phII0=c.eb.p("phII") if dph is not None else None)
            if not np.isfinite(new.period) or (_eb_physical(c) and not _eb_physical(new)):
                return c
        except Exception:      # noqa: BLE001
            return c
        new = _copy_meta(new, c)
    elif c.kind in ("harm", "comb"):
        c.sync()
        new = _copy_meta(_bound(c.kind, tt, yy, ww, c.frequency, c.t_ref, c.hdrop()), c)
    else:
        new = fit_mode(tt, yy, ww, c.frequency, c.nharm, c.t_ref, refine=not c.fixed, kind=c.kind)
        new = _copy_meta(new, c)
        new.n_par = 2 * new.nharm + (0 if c.fixed else 1)
    # škála amplitúdy po sadách (rôzne filtre)
    if si is not None and len(np.unique(si)) > 1:
        ref = int(np.bincount(si).argmax())
        base = new.curve(t, None, sec if per_sector else None) if new.kind == "eb" else new.base_curve(t)
        new.set_scale = {}
        for s in np.unique(si):
            if s == ref:
                continue
            m = si == s
            den = float(np.sum(w[m] * base[m] ** 2))
            if den > 0:
                new.set_scale[int(s)] = float(np.clip(np.sum(w[m] * base[m] * y[m]) / den, 0.0, 5.0))
    return new


def fit_sector_params(c: Component, t, y, w, sec, si=None, shp=None):
    """EB: posun času δ a škála hĺbky pre každý sektor (LTTE, zmena sklonu, zriedenie)."""
    if c.kind != "eb":
        return c
    P = c.period
    out = {}
    for s in np.unique(sec):
        m = sec == s
        if m.sum() < 50:
            continue
        tm, ym, wm = t[m], y[m], w[m]
        scs = np.ones(m.sum())
        if si is not None and c.set_scale:
            for k_, v in c.set_scale.items():
                scs[si[m] == k_] = v

        if c.sec_lin and shp is not None:
            # tvar po úsekoch už nesie hĺbku → len posun času δ
            sh = shp[m]

            dph = {int(s): c.sec_dphi[int(s)]} if int(s) in c.sec_dphi else {}

            def res1(p):
                cc = Component(kind="eb", period=P, eb=c.eb, sec_lin=c.sec_lin, sec_dphi=dph)
                return (ym - scs * cc.curve(tm - p[0], None, sec[m] if dph else None, sh)) * np.sqrt(wm)
            sol = least_squares(res1, [0.0], x_scale=[P * 1e-3], bounds=([-0.1 * P], [0.1 * P]))
            out[int(s)] = (float(sol.x[0]), 1.0)
            continue

        fr_s = c.eb_sec(s)

        def res(p):
            return (ym - p[1] * scs * (fr_s.model(tm - p[0]) - fr_s.p("m0"))) * np.sqrt(wm)
        sol = least_squares(res, [0.0, 1.0], x_scale=[P * 1e-3, 0.1],
                            bounds=([-0.1 * P, 0.2], [0.1 * P, 5.0]))
        out[int(s)] = (float(sol.x[0]), float(sol.x[1]))
    if out:
        # posuny sú degenerované s lineárnou efemeridou (T0, P): odstráni sa z nich lineárny trend v epoche,
        # zostane len odchýlka od lineárnej efemeridy (LTTE, apsidy); pri 2 sektoroch teda δ = 0.
        ks = sorted(out)
        E = np.array([np.round((np.mean(t[sec == s]) - c.t0) / P) for s in ks])
        dd = np.array([out[s][0] for s in ks])
        if len(ks) >= 3:
            A = np.column_stack([np.ones(len(ks)), E])
            cf, *_ = np.linalg.lstsq(A, dd, rcond=None)
            dd = dd - A @ cf
        else:
            dd = np.zeros(len(ks))
        k0 = np.mean([out[s][1] for s in ks])
        c.sec_par = {s: (float(d), out[s][1] / k0) for s, d in zip(ks, dd)}
    return c


def fit_sector_dphi(c: Component, t, y, w, sec, si=None, shp=None, max_d=0.08):
    """EB: posun fázy sekundárneho minima dφ_II v každom sektore (ostatné parametre pevné).
    Vracia {sektor: dφ, "_mu": priemer} – odchýlky so stredom 0 (vážené počtom bodov), priemer prejde
    do spoločného φ_II. Prázdny slovník, ak sú menej než 2 použiteľné sektory."""
    from scipy.optimize import minimize_scalar
    if c.kind != "eb" or c.eb is None:
        return {}
    ph0 = c.eb.p("phII")
    lo, hi = max(-max_d, 0.03 - ph0), min(max_d, 0.97 - ph0)
    out = {}; nn = {}
    for s in np.unique(sec):
        m = sec == s
        if m.sum() < 200 or np.ptp(t[m]) < 1.5 * c.period:
            continue
        tm, ym, wm, sm = t[m], y[m], w[m], sec[m]
        sim = None if si is None else si[m]
        shm = None if shp is None else shp[m]
        cc = copy.copy(c)

        def cost(dp):
            cc.sec_dphi = {int(s): float(dp)}
            r = ym - cc.curve(tm, sim, sm, shm)
            return float(np.sum(wm * r * r))
        # hrubá mriežka (minimum môže byť ďaleko od 0) + spresnenie
        grid = np.linspace(lo, hi, 17)
        g = [cost(x) for x in grid]
        i = int(np.argmin(g))
        a, b = grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]
        sol = minimize_scalar(cost, bounds=(a, b), method="bounded", options={"xatol": 1e-5})
        out[int(s)] = float(sol.x)
        nn[int(s)] = int(m.sum())
    if len(out) < 2:
        return {}
    mu = sum(out[s] * nn[s] for s in out) / sum(nn.values())
    res = {s: v - mu for s, v in out.items()}
    res["_mu"] = mu
    return res


def _set_dphi(c: Component, out):
    """Prenesie priemer dφ do spoločného φ_II a uloží odchýlky po sektoroch."""
    out = dict(out)
    mu = out.pop("_mu", 0.0)
    if mu:
        fr = copy.copy(c.eb)
        v = fr.values.copy(); i = fr.names.index("phII")
        v[i] = float(np.clip(v[i] + mu, 0.02, 0.98)); fr.values = v
        c.eb = fr
    c.sec_dphi = out


def fit_sector_shape(c: Component, t, y, w, shp, sec=None, si=None, min_pts=200, min_cycles=1.5, nbin=20):
    """EB: lineárne koeficienty tvaru (hĺbky miním A1, A2 a kosínusové/sínusové členy mimo zákrytov)
    zvlášť pre každý úsek (orbita TESS, sektor). Nelineárne parametre (P, T0, šírky, φ_II) ostávajú
    spoločné. Zachytí zmeny tvaru zo škvŕn (O'Connellov jav, migrujúce škvrny), ktoré by inak rozklad
    nahradil desiatkami falošných zložiek blízko n·f_orb. Úsek sa použije len pri dostatočnom pokrytí fázy;
    ostatné body ostanú so spoločným tvarom."""
    if c.kind != "eb":
        return {}
    P, T0 = c.eb.period, c.eb.t0
    tt, kk = c.shifted_times(np.asarray(t, float), sec)
    X, _ = c.lin_X(tt)
    scs = np.ones(len(t))
    if si is not None and c.set_scale:
        for k_, v in c.set_scale.items():
            scs[si == k_] = v
    out = {}
    for g in np.unique(shp):
        m = shp == g
        if m.sum() < min_pts or np.ptp(t[m]) < min_cycles * P:
            continue
        ph = np.mod((tt[m] - T0) / P, 1.0)
        if np.count_nonzero(np.bincount((ph * nbin).astype(int) % nbin, minlength=nbin)) < nbin:
            continue                                  # chýba časť fázy (minimum nepokryté)
        Xm = np.column_stack([np.ones(m.sum()), X[m] * scs[m, None]])
        cf = _wlstsq(Xm, y[m], w[m])
        if not np.all(np.isfinite(cf)):
            continue
        out[int(g)] = cf[1:]
    return out


def _shape_dk(c: Component, n_seg):
    """Počet parametrov navyše za tvar po úsekoch (spoločné lineárne koeficienty sa nahradia úsekovými;
    škála hĺbky po sektoroch odpadne)."""
    if not c.sec_lin:
        return 0
    nl = len(c.lin_names())
    return (len(c.sec_lin) - 1) * nl - len(c.sec_par)


def _k_of(c: Component, n_seg=0):
    """Všetky voľné parametre zložky (vrátane škál po sadách a parametrov po sektoroch/úsekoch)."""
    k = c.n_par + len(c.set_scale) + 2 * len(c.sec_par) + max(len(c.sec_dphi) - 1, 0)
    if c.sec_lin:
        k += _shape_dk(c, n_seg)
    return k


# ------------------------------------------------------------------ efemerida po sektoroch, alias periódy
def sector_ephemeris(c: Component, t, y, w, sec, min_cycles=2.0, min_pts=200):
    """EB: nezávislý fit (P, T0, tvar) v každom sektore. Vracia zoznam dict:
    sector, n, t_mid, T0, eT0, P, eP, A1, A2, phII. Chyby sú zväčšené faktorom β (červený šum)."""
    rows = []
    P = c.period
    for s in np.unique(sec):
        m = sec == s
        tm, ym, wm = t[m], y[m], w[m]
        if m.sum() < min_pts or np.ptp(tm) < min_cycles * P:
            continue
        T0s = c.t0 + np.round((np.median(tm) - c.t0) / P) * P
        try:
            fc = fit_eb(tm, ym, wm, P, T0s, free_period=True, **c.eb_cfg)
        except Exception:  # noqa: BLE001
            continue
        if not (_eb_physical(fc) and np.isfinite(fc.period)):
            continue
        r = ym - fc.curve(tm)
        b = red_noise_beta(tm, r)
        sm = fc.eb.summary()
        T0 = fc.eb.t0 + np.round((np.median(tm) - fc.eb.t0) / fc.period) * fc.period   # minimum v strede sektora
        rows.append({"sector": int(s), "n": int(m.sum()), "t_mid": float(np.median(tm)), "T0": float(T0),
                     "eT0": float(max(fc.eb.err("T0"), 1e-7) * b), "P": float(fc.period),
                     "eP": float(max(fc.eb.err("P"), 1e-9) * b), "A1": float(sm["A1"]), "A2": float(sm["A2"]),
                     "phII": float(sm["phII"])})
    return rows


def chain_cycles(rows):
    """Počty cyklov medzi sektormi postupne od najbližších (predpoveď z doterajšej efemeridy) →
    lineárna efemerida T0 + P·E zo všetkých sektorov (+ lokálne periódy ako ďalšie podmienky).
    Vracia dict: P, eP, T0, E (epochy sektorov), frac (odchýlky od celých cyklov pri priradení),
    ambiguous (predpoveď neistá > 0.15 cyklu alebo podobné minimá), oc (O−C sektorov [d])."""
    rows = sorted(rows, key=lambda r: r["T0"])
    eP = np.array([r["eP"] for r in rows]); Ps = np.array([r["P"] for r in rows])
    wP = 1.0 / eP ** 2
    Pr = float(np.sum(wP * Ps) / np.sum(wP)); ePr = float(1.0 / np.sqrt(np.sum(wP)))
    similar = any(r["A2"] > 0.9 * r["A1"] for r in rows)
    step = 0.5 if similar else 1.0
    ref = rows[0]["T0"]
    E = [0.0]; fracs = [0.0]; amb = False
    T0a = ref
    for k in range(1, len(rows)):
        x = (rows[k]["T0"] - T0a) / Pr
        N = np.round(x / step) * step
        sig = abs(x) * ePr / Pr + rows[k]["eT0"] / Pr
        if sig > 0.15 * step or abs(x - N) > 0.3 * step:
            amb = True
        E.append(float(N)); fracs.append(float(x - N))
        # nová efemerida z doterajších sektorov (T0 aj lokálne P)
        Ev = np.array(E); Tv = np.array([r["T0"] for r in rows[:k + 1]]); eT = np.array([r["eT0"] for r in rows[:k + 1]])
        A = np.vstack([np.column_stack([np.ones(len(Ev)), Ev]) / eT[:, None],
                       np.column_stack([np.zeros(k + 1), np.ones(k + 1)]) / eP[:k + 1, None]])
        b = np.concatenate([Tv / eT, Ps[:k + 1] / eP[:k + 1]])
        cf, *_ = np.linalg.lstsq(A, b, rcond=None)
        T0a, Pr = float(cf[0]), float(cf[1])
        cov = np.linalg.pinv(A.T @ A)
        ePr = float(np.sqrt(max(cov[1, 1], 0.0)))
    Ev = np.array(E); Tv = np.array([r["T0"] for r in rows])
    oc = Tv - (T0a + Pr * Ev)
    return {"P": Pr, "eP": ePr, "T0": T0a, "E": E, "frac": fracs, "ambiguous": bool(amb or similar),
            "similar": similar, "oc": [float(v) for v in oc], "rows": rows}


# ------------------------------------------------------------------ klasifikácia
def classify(c: Component):
    if c.kind == "eb":
        s = c.eb.summary()
        width = (s["dur1_h"] / 24.0) / s["P"]
        ratio = s["A2"] / s["A1"] if s["A1"] > 0 else 0
        d = dict(zip(c.eb.names, c.eb.values))
        ell = abs(d.get("a2", 0.0)) / max(s["A1"], 1e-9)
        if width > 0.25 and ratio > 0.6 and s["P"] < 1.5:
            k = "EW"
        elif width < 0.15 and ell < 0.15:
            k = "EA"
        else:
            k = "EB"
        return k + (" exc." if abs(s["phII"] - 0.5) > 0.01 else "")
    if c.kind == "harm":
        return "harm. orbity" if c.owner is not None and c.owner.kind == "eb" else "harmonická"
    if c.kind == "comb":
        return "harmonická módu" if len(c.parents) == 1 else "kombinácia"
    f = c.frequency
    if c.kind == "periodic":
        if f > 4.5:
            return "nesínus. pulzácie (HADS / δ Sct)"
        if 0.2 < c.period < 1.2:
            return "nesínus. (RR Lyr / rotácia?)"
        return "nesínus. (rotácia / ELL?)"
    if f > 50:
        return "rýchle pulzácie (roAp/sdBV?)"
    if f > 4.5:
        return "δ Sct mód"
    if f > 0.3:
        return "γ Dor / SPB / rotácia"
    return "dlhoperiodický (rotácia / systematika?)"


def _harm_match(f, comps, tol, tol1=None):
    """Harmonická n·f existujúcej EB / periodickej zložky; pre n = 1 (samotná frekvencia) platí
    prísnejšia tolerancia tol1 (blízky pík môže byť samostatný signál)."""
    best = None
    for c in comps:
        if c.kind not in ("eb", "periodic"):
            continue
        n = int(round(f / c.frequency))
        tl = tol1 if (n == 1 and tol1 is not None) else tol
        # Hrebeň harmonických hustejší než tolerancia → zhoda je náhoda (RZ Cas: „EB“ 13.3 d zo systematiky,
        # f = 0.075 c/d, tol 0.04 → δ Sct 64.19 c/d sa vyhlásil za jej 853. harmonickú). Pravdepodobnosť
        # náhodnej zhody 2·tol/f_orb musí byť < 25 %.
        if n >= 2 and c.frequency < 8.0 * tl:
            continue
        if n >= 1 and abs(f - n * c.frequency) < tl and (best is None or n < best[1]):
            best = (c, n)
    return best


def _comb_match(f, comps, tol, nmax=2):
    base = [c for c in comps if c.kind in ("mode", "periodic", "eb")]
    best = None
    for a in base:                       # harmonická módu: n·f_i
        if a.kind != "mode":
            continue
        n = int(round(f / a.frequency))
        if 2 <= n <= 4 and abs(f - n * a.frequency) < tol:
            key = (n, abs(f - n * a.frequency))
            if best is None or key < best[0]:
                best = (key, ((a, n),))
    for i, a in enumerate(base):
        for j, b in enumerate(base):
            if j <= i:
                continue
            for n in range(-nmax, nmax + 1):
                for m in range(-nmax, nmax + 1):
                    if n == 0 or m == 0:
                        continue
                    fc = n * a.frequency + m * b.frequency
                    if fc <= 0:
                        continue
                    d = abs(f - fc)
                    if d < tol and (best is None or (abs(n) + abs(m), d) < best[0]):
                        best = ((abs(n) + abs(m), d), ((a, n), (b, m)))
    return best[1] if best else None


# ------------------------------------------------------------------ nastavenia
@dataclass
class Settings:
    max_components: int = 15
    dbic_min: float = 10.0
    apsidal: bool = True          # EB: fáza sekundárneho minima po sektoroch (stáčanie apsíd), test cez ΔBIC
    snr_min: float = 4.0
    fmax: Optional[float] = None          # None = min(Nyquist, 100 c/d)
    pmin_eb: float = 0.2
    pmax_eb: Optional[float] = None       # None = ΔT/2
    allow_eb: bool = True
    allow_modes: bool = True
    allow_periodic: bool = True
    allow_bound: bool = True              # viazané harmonické a kombinácie
    trend_degree: int = 1                 # polynóm po úsekoch; 0 = len nulová hladina úseku;
                                          # -1 = kubický spline po úsekoch (uzly každých spline_knot d);
                                          # -2 = hladina úseku + Gaussov proces (celerite2, ρ ≥ gp_rho_min)
    spline_knot: float = 2.5              # rozostup uzlov pozadia „spline“ [d]
    gp_rho_min: float = 1.5               # najkratšia časová škála GP pozadia [d] – zákryty/pulzácie neprehltne
    coherence: bool = True                # dlhoperiodická zložka musí byť koherentná po orbitách (TESS)
    gap: float = 0.5                      # úseky trendu [d]
    sector_gap: float = 5.0               # sektory pre parametre EB [d]
    per_sector: bool = True               # EB: δ a škála po sektoroch (ak sú aspoň 2)
    sector_shape: bool = True             # EB: tvar miním po úsekoch (škvrny), prijme sa len ak zlepší BIC
    alias_check: bool = True              # EB: kontrola aliasu periódy cez efemeridy po sektoroch
    shape_gap: float = 0.5                # úseky tvaru EB [d] (orbity TESS ~13 d sú oddelené ~1 d)
    red_noise: bool = True
    robust: bool = True
    backfit_max: int = 12
    backfit_tol: float = 0.01             # zmena modelu < tol · σ rezíduí
    joint_fit: bool = True
    prune: bool = True
    profile: str = "mik"
    seeds: list = field(default_factory=list)   # ("eb", P[, T0]) | ("mode", f) | ("periodic", P)


# ------------------------------------------------------------------ kandidáti (paralelne)
def _score(t, r, w, rr, k0, k1, red):
    """ΔBIC = BIC(bez kandidáta) − BIC(s kandidátom); β z rezíduí PO odčítaní kandidáta
    (inak by nevymodelovaný signál nafúkol odhad červeného šumu)."""
    rr = rr - np.average(rr, weights=w)
    bc = red_noise_beta(t, rr) if red else 1.0
    return bic_eff(r, w, k0, bc) - bic_eff(rr, w, k1, bc), bc


def beta_at(t, r, f, beta_time, box=1.5):
    """Červený šum pri frekvencii f: β(f) = priemerná amplitúda spektra rezíduí v okne ±box okolo f
    / očakávaná pre biely šum (σ·√(π/N)), orezané na ⟨1, β_čas⟩. Časové β (binovanie 10 min – 7 h)
    meria šum na nízkych frekvenciách (zvyšky zákrytov, systematika); sínus s periódou 22 min
    (δ Sct v RZ Cas, 64 c/d) ním netreba penalizovať – inak sa pík so S/N 22 zamietne."""
    if not beta_time > 1.0 or not np.isfinite(f) or f <= 0:
        return max(beta_time, 1.0)
    t = np.asarray(t, float); r = np.asarray(r, float) - np.mean(r)
    n = len(t); sig = float(np.std(r))
    if n < 50 or not sig > 0:
        return max(beta_time, 1.0)
    T = float(np.ptp(t)) or 1.0
    fl = np.linspace(max(f - box, 0.5 / T), f + box, 160)
    fl = fl[np.abs(fl - f) > 1.5 / T]
    if len(fl) < 20:
        return max(beta_time, 1.0)
    if n > 20000:                                   # výber bodov stačí na úroveň šumu
        idx = np.random.default_rng(0).choice(n, 20000, replace=False); tt, rr = t[idx], r[idx]
    else:
        tt, rr = t, r
    tau = tt - tt.min()
    amp = np.empty(len(fl))
    for i0 in range(0, len(fl), 20):
        ph = 2 * np.pi * np.outer(fl[i0:i0 + 20], tau)
        amp[i0:i0 + 20] = 2.0 / len(tt) * np.abs(np.cos(ph) @ rr + 1j * (np.sin(ph) @ rr))
    b = float(np.mean(amp) / (sig * np.sqrt(np.pi / len(tt))))
    return float(min(max(b, 1.0), beta_time))


def _score_spec(t, r, w, rr, k0, k1, f, beta_time):
    """ΔBIC sínusového kandidáta s β(f) zo spektra rezíduí (beta_at) – len na rozhodnutie, či slabý
    vysokofrekvenčný mód prijať, keď pri časovom β nikto neprejde prahom."""
    rr = rr - np.average(rr, weights=w)
    bf = beta_at(t, rr, f, beta_time)
    return bic_eff(r - np.average(r, weights=w), w, k0, bf) - bic_eff(rr, w, k1, bf)


def _cand_task(kind, par, t, y, w, r_ref, npar0, red, profile, beta):
    """Fit jedného kandidáta na rezíduá (beží v pracovnom procese). Vracia (ΔBIC, zložka, β) alebo None."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        try:
            if kind == "eb":
                c = fit_eb(t, y, w, par[0], par[1], profile=profile, fast=True)
                if not (c.amplitude > 0 and np.isfinite(c.period) and _eb_physical(c)):
                    return None
                k1 = npar0 + c.n_par
            elif kind == "mode":
                c = fit_mode(t, y, w, par); k1 = npar0 + c.n_par
                d, bc = _score(t, r_ref, w, y - c.curve(t, None, None), npar0, k1, red)
                ds = _score_spec(t, r_ref, w, y - c.curve(t, None, None), npar0, k1, c.frequency, bc) if red else d
                return d, c, bc, ds
            elif kind == "periodic":
                c = fit_periodic(t, y, w, par, beta=beta); k1 = npar0 + c.n_par
            else:                                   # pružnejší profil existujúcej EB
                P, T0, fixed, cfg, old_np = par
                c = fit_eb(t, y, w, P, T0, free_period=not fixed, fast=True, **cfg)
                if not (np.isfinite(c.period) and _eb_physical(c)):
                    return None
                k1 = npar0 - old_np + c.n_par
            d, bc = _score(t, r_ref, w, y - c.curve(t, None, None), npar0, k1, red)
            return d, c, bc, None
        except Exception:  # noqa: BLE001
            return None


def _eb_distinct(c):
    """EB, ktorú periodický signál na P/2 nedokáže opísať: rôzne hĺbky miním alebo φII ≠ 0.5."""
    try:
        a1, a2, ph = float(c.eb.p("A1")), float(c.eb.p("A2")), float(c.eb.p("phII"))
    except Exception:  # noqa: BLE001
        return False
    big = max(abs(a1), abs(a2), 1e-12)
    return abs(a1 - a2) > 0.08 * big or abs(ph - 0.5) > 0.01


def _prefer_eb(best, scored, dbic_min):
    """Fyzikálny model pred fenomenologickým: ak vyhral nesínusový periodický signál s periódou P a
    kandidát EB s periódou 2P (alebo P) je takmer rovnako dobrý a má rôzne minimá, vezme sa EB.
    (S1 Cas: 2. pár 2+2 – hĺbky 0.083/0.069 – inak skončil ako „periodic“ na P/2.)"""
    d_b, obj = best[0], best[1]
    if isinstance(obj, tuple) or obj.kind != "periodic":
        return None
    tol_d = max(dbic_min, 0.05 * abs(d_b))
    out = None
    for d1, c in scored:
        if isinstance(c, tuple) or c.kind != "eb" or d1 < d_b - tol_d:
            continue
        if not any(abs(c.period - k * obj.period) < 0.003 * k * obj.period for k in (1.0, 2.0)):
            continue
        if _eb_distinct(c) and (out is None or d1 > out[0]):
            out = (d1, c)
    return out


def _prefer_wave(best, scored, dbic_min):
    """Opak _prefer_eb: EB s periódou 3P alebo 4P (kandidáti k/f pre excentrické EB) s rovnakými minimami
    vo fáze 0.5, ktorá je takmer rovnako dobrá ako vlna (mód / periodický signál) s periódou P, je len tá vlna
    rozkúskovaná na „zákryty“. (S3 Cas: vlna 0.93631 d z článku sa inak vykázala ako EB 3.7453 d = 4 × 0.9363.)"""
    d_b, obj = best[0], best[1]
    if isinstance(obj, tuple) or obj.kind != "eb" or _eb_distinct(obj):
        return None
    tol_d = max(dbic_min, 0.05 * abs(d_b))
    out = None
    for d1, c in scored:
        if isinstance(c, tuple) or c.kind not in ("mode", "periodic") or d1 < d_b - tol_d:
            continue
        if not any(abs(obj.period - k * c.period) < 0.003 * k * c.period for k in (3.0, 4.0)):
            continue
        if out is None or d1 > out[0]:
            out = (d1, c)
    return out


def _eb_wave_k(c):
    """EB s rovnakými minimami, ktorej krivka má prevládajúcu 3. alebo 4. harmonickú periódy, nie je dvojhviezda,
    ale vlna s periódou P/k „poskladaná“ zo zákrytov a členov tvaru (S3 Cas: vlna 0.93631 d z článku vyšla ako
    EB 3.7453 d = 4 × 0.9363 s h4 = 3.1 ppt, h2 = 1.3 ppt). Vracia k alebo 0."""
    if isinstance(c, tuple) or getattr(c, "kind", "") != "eb" or _eb_distinct(c):
        return 0
    try:
        tg = c.eb.t0 + c.period * np.linspace(0.0, 1.0, 512, endpoint=False)
        yv = c.curve(tg, None, None)
        h = np.abs(np.fft.rfft(yv - yv.mean()))[:9] * 2 / len(tg)
    except Exception:  # noqa: BLE001
        return 0
    k = int(np.argmax(h[1:])) + 1
    return k if k in (3, 4) and h[k] > 2.0 * h[2] else 0


# ------------------------------------------------------------------ hlavný algoritmus
def _ckey(c: Component):
    """Kľúč všetkých parametrov, od ktorých závisí krivka zložky (pre vyrovnávaciu pamäť)."""
    parts = [c.kind, c.period, c.t_ref, c.nharm, tuple(sorted(c.set_scale.items())),
             tuple(sorted(c.sec_par.items())), tuple(sorted(c.sec_dphi.items()))]
    if c.kind == "eb":
        parts.append(c.eb.values.tobytes()); parts.append(c.eb.t_ref)
    elif c.coef is not None:
        parts.append(np.asarray(c.coef).tobytes())
    sl = getattr(c, "sec_lin", None)
    if sl:
        parts.append(tuple((k, np.asarray(v).tobytes()) for k, v in sorted(sl.items())))
    return tuple(parts)


class _State:
    def __init__(self, t, F, w0, si, sec, B, st, shp=None):
        self.t, self.F, self.w0, self.si, self.sec, self.B, self.st = t, F, w0, si, sec, B, st
        self.shp = shp if shp is not None else np.zeros(len(t), int)
        self.n_shp = len(np.unique(self.shp))
        self.w = w0.copy()
        self.comps: list[Component] = []
        self.base = np.zeros(len(t))
        self.beta = 1.0
        self.log = []
        self._cache = {}             # id(zložka) -> (kľúč parametrov, krivka)
        self.banned_eb = []          # periódy EB vyradených ako duplikát (neskúšať znova)
        self.banned_f = []           # frekvencie zložiek vyradených testom koherencie
        self.gp = np.zeros(len(t))   # GP časť pozadia (trend_degree = -2)
        self.gp_par = None; self.gp_k = 0.0; self.gp_dirty = True
        # najväčšia možná hĺbka zákrytu: rozsah dát (s rezervou) – hlbší „zákryt“ v dátach nie je
        # a musia ho vyrovnávať iné zložky (typicky dlhoperiodická EB napodobňujúca systematiku sektorov)
        q = np.percentile(F, [0.1, 99.9]) if len(F) else np.zeros(2)
        self.amax = float(min(0.98, 1.3 * (q[1] - q[0]))) if q[1] > q[0] else 0.98

    def curve(self, c):
        """Krivka zložky na všetkých bodoch – s vyrovnávacou pamäťou (backfitting a výber kandidátov
        počítajú súčet ostatných zložiek mnohokrát, parametre sa pritom menia len jednej)."""
        key = _ckey(c)
        hit = self._cache.get(id(c))
        if hit is not None and hit[0] == key and hit[2] is c:
            return hit[1]
        v = c.curve(self.t, self.si, self.sec if self.st.per_sector else None, self.shp)
        self._cache[id(c)] = (key, v, c)
        return v

    def total(self, exclude=()):
        m = np.zeros(len(self.t))
        for c in self.comps:
            if c not in exclude:
                m += self.curve(c)
        return m

    def npar(self):
        return self.B.shape[1] + self.gp_k + sum(_k_of(c, self.n_shp) for c in self.comps)

    def fit_baseline(self):
        tot = self.total()
        c = _wlstsq(self.B, self.F - tot - self.gp, self.w)
        if self.st.trend_degree == -2 and self.comps:
            # GP až po prvej zložke: na surových dátach by GP čiastočne pohltil zákryty (RZ Cas 1.6 mag)
            # a hľadanie by začalo od skreslených rezíduí. Hladina úsekov ↔ GP striedavo; hyperparametre GP len po zmene zložiek (gp_dirty)
            for _ in range(2):
                r = self.F - tot - self.B @ c
                sig = 1.4826 * float(np.median(np.abs(r - np.median(r)))) or float(np.std(r)) or 1e-6
                try:
                    self.gp, self.gp_par, self.gp_k = _gp_mean(self.t, r, self.w, sig, self.st.gp_rho_min,
                                                               self.gp_par, optimize=self.gp_dirty)
                except Exception as ex:  # noqa: BLE001
                    self.log.append(f"GP pozadie zlyhalo ({ex}) – ostáva hladina úsekov")
                    self.gp = np.zeros(len(self.t)); self.gp_k = 0.0
                    break
                self.gp_dirty = False
                c = _wlstsq(self.B, self.F - tot - self.gp, self.w)
        self.base = self.B @ c + self.gp

    def coherent(self, c, min_seg=3):
        """Test koherencie dlhoperiodickej zložky po súvislých úsekoch (orbitách TESS). Skutočný signál hviezdy
        má v každom úseku rovnakú fázu a podobnú amplitúdu; systematika viazaná na orbitu družice nie.
        V každom úseku (≥ 3 d, ≥ 50 bodov) sa izolovaná zložka regresuje na [krivka, derivácia·P]: škála a,
        fázový posun. Vracia (ok, text)."""
        if c is None or c not in self.comps or c.period < 2.0:
            return True, ""
        t = self.t
        cur = self.curve(c)
        part = self.F - self.base - self.total(exclude=[c])
        dcur = np.gradient(cur, t) * c.period / (2 * np.pi)
        lab = segments(t, 0.5)
        A, S_, PH = [], [], []
        for g in np.unique(lab):
            m = lab == g
            if m.sum() < 50 or np.ptp(t[m]) < 3.0:
                continue
            x = cur[m] - np.average(cur[m], weights=self.w[m])
            if np.std(x) < 0.15 * np.std(cur):          # v úseku nič nie je (napr. bez zákrytu)
                continue
            dx = dcur[m] - np.average(dcur[m], weights=self.w[m])
            X = np.column_stack([np.ones(m.sum()), x, dx])
            try:
                coef = _wlstsq(X, part[m], self.w[m])
            except Exception:  # noqa: BLE001
                continue
            res = part[m] - X @ coef
            s2 = float(np.average(res ** 2, weights=self.w[m]))
            sa = np.sqrt(s2 / max(np.sum(self.w[m] * x ** 2) / np.mean(self.w[m]), 1e-30))
            A.append(coef[1]); S_.append(sa); PH.append(np.arctan2(coef[2], max(coef[1], 1e-12)) if coef[1] > 0 else np.pi)
        if len(A) < min_seg:
            return True, ""
        A = np.array(A); S_ = np.array(S_) * max(self.beta, 1.0); PH = np.array(PH)
        # skutočná zložka: škála v každej orbite ≈ 1 (zmena > 35 % aj nad 3σ je podozrivá) a fáza bez posunu
        # (> 35°); RZ Cas: falošné „EB“ 9.9–19.7 d mali škály 0.0–1.7, skutočné EB 0.9–1.1
        bad = ((np.abs(A - 1.0) > np.maximum(0.35, 3 * S_)) | (np.abs(PH) > 0.6))
        txt = ", ".join(f"{a:.2f}±{e:.2f}/{np.degrees(p):.0f}°" for a, e, p in zip(A, S_, PH))
        if bad.sum() >= max(1, int(np.ceil(len(A) / 3.0))):
            return False, f"škála po úsekoch {txt} ({int(bad.sum())} z {len(A)} nesúhlasí)"
        # celkový rozptyl škál: Y Cyg „EB“ 23.4 d mala škály 0.67–1.62 (χ²/n ≈ 8, σ 0.29), skutočné zložky
        # χ²/n ≲ 2 a σ ≲ 0.05 (S1 Cas 5.278 d: χ²/n ≈ 1.2 pri σ 0.25 z veľkých chýb)
        chi = float(np.mean(((A - 1.0) / np.maximum(S_, 1e-9)) ** 2))
        if chi > 5.0 and float(np.std(A)) > 0.15:
            return False, f"škála po úsekoch {txt} (χ²/n = {chi:.1f}, rozptyl {np.std(A):.2f})"
        return True, txt

    def coherence_check(self, c):
        ok, txt = self.coherent(c)
        if ok:
            if txt:
                self.log.append(f"  {c.kind} P = {c.period:.6f} d: koherentná po úsekoch (škála {txt})")
            return c
        self.log.append(f"  {c.kind} P = {c.period:.6f} d vyradená: nie je koherentná po úsekoch dát – "
                        f"systematika, nie hviezda ({txt})")
        if c.kind == "eb":
            self.banned_eb.append(c.period)
        else:
            self.banned_f.append(c.frequency)
        self.remove(c)
        self.backfit(3, full_eb=1)
        return None

    def resid(self):
        return self.F - self.base - self.total()

    def bic(self, extra_k=0, r=None):
        return bic_eff(self.resid() if r is None else r, self.w, self.npar() + extra_k, self.beta)

    def backfit(self, max_iter=None, sectors=None, full_eb=0):
        """full_eb = počet úvodných iterácií s plným nelineárnym refitom EB (ostatné len lineárne)."""
        st = self.st
        if sectors is None:
            sectors = st.per_sector and self._n_sectors() >= 2
        max_iter = max_iter or st.backfit_max
        self.fit_baseline()
        prev = self.total()
        for it in range(max_iter):
            for i, c in enumerate(list(self.comps)):
                for d in self.comps:
                    d.sync()
                # c sa fituje na dáta mínus všetko ostatné (aj mínus jej viazané harmonické)
                part = self.F - self.base - self.total(exclude=[c])
                new = refit(c, self.t, part, self.w, self.si, self.sec, st.per_sector, light=it >= full_eb)
                if sectors and new.kind == "eb" and self._n_sectors() >= 2:
                    fit_sector_params(new, self.t, part, self.w, self.sec, self.si, self.shp)
                if sectors and new.kind == "eb" and st.apsidal and self._n_sectors() >= 2:
                    if self._apsid(new, part):
                        # tvar miním bol fitovaný na rozmazanej fáze → hneď plný refit s φ_II po sektoroch
                        nn = refit(new, self.t, part, self.w, self.si, self.sec, True, light=False)
                        if nn is not new:
                            new = nn
                            fit_sector_params(new, self.t, part, self.w, self.sec, self.si, self.shp)
                if new.kind == "eb" and st.sector_shape and self.n_shp >= 2:
                    self._shape(new, part)
                self._replace(c, new)
            for d in self.comps:
                d.sync()
            self.fit_baseline()
            if st.robust:
                self.w = self.w0 * _huber(self.resid())
            cur = self.total()
            sig = float(np.std(self.resid()))
            if np.max(np.abs(cur - prev)) < st.backfit_tol * max(sig, 1e-9) and it >= 1:
                break
            prev = cur
        return it + 1

    def group(self, c):
        return [c] + [d for d in self.comps if d.depends_on(c) and d.kind == "harm"]

    def _eb_twin(self, c, tol=0.002):
        """Iná EB v modeli s tou istou periódou (do 0.2 %)."""
        return next((e for e in self.comps if e is not c and e.kind == "eb"
                     and abs(e.period - c.period) < tol * e.period), None)

    def depth_ok(self, c):
        return c.kind != "eb" or (_eb_physical(c) and max(c.eb.p("A1"), c.eb.p("A2")) <= self.amax)

    def sweep_unphysical(self, rounds=3):
        for _ in range(rounds):
            bad = [c for c in self.comps if c.kind == "eb" and not self.depth_ok(c)]
            if not bad:
                return
            for c in bad:
                self.log.append(f"vyradená nefyzikálna EB P = {c.period:.6f} d (A1 = {c.eb.p('A1'):.3f}, "
                                f"A2 = {c.eb.p('A2'):.3f} relatívneho toku, rozsah dát {self.amax:.3f})")
                self.remove(c)
            self.backfit(3, full_eb=1)

    def drop_too_deep(self, c):
        """EB hlbšia než rozsah dát sa vyradí (a jej perióda sa už neskúša)."""
        if c is None or c not in self.comps or self.depth_ok(c):
            return c
        self.log.append(f"  EB P = {c.period:.6f} d vyradená: hĺbka {max(c.eb.p('A1'), c.eb.p('A2')):.3f} "
                        f"je väčšia než rozsah dát ({self.amax:.3f}) – nefyzikálne")
        self.banned_eb.append(c.period)
        self.remove(c)
        self.backfit(3, full_eb=1)
        return None

    def edge_eb(self, c, edge=1.0):
        """Dlhoperiodická „EB“, ktorej zákryty ležia pri okrajoch úsekov dát (rampy na začiatku/konci orbity
        TESS, ~13.7 d), je systematika – vyradí sa. Zákryt = súvislá skupina bodov, kde krivka EB klesne pod
        30 % hĺbky; okraj = do 1 d od medzery > 0.5 d. Vyradí sa, ak sú pri okraji aspoň 2/3 zákrytov.
        (RZ Cas s18+s19: falošné EB 13.3 d a 24.9 d.)"""
        if c is None or c not in self.comps or c.kind != "eb" or c.period < 2.0:
            return c
        t = self.t
        cur = self.curve(c)
        dep = float(np.max(-cur)) if len(cur) else 0.0
        if not dep > 0:
            return c
        m = cur < -0.3 * dep
        if m.sum() < 10:
            return c
        te = t[m]
        br = np.where(np.diff(te) > 0.2 * c.period)[0]
        groups = np.split(te, br + 1)
        # okraje len súvislých úsekov (orbita TESS: ≥ 3 d a ≥ 50 bodov) – pri riedkych pozemných dátach je
        # „okrajom“ každý bod a skutočná EB by sa vyradila
        gap_idx = np.where(np.diff(t) > 0.5)[0]
        st_i = np.concatenate([[0], gap_idx + 1]); en_i = np.concatenate([gap_idx, [len(t) - 1]])
        dense = [(t[a], t[b]) for a, b in zip(st_i, en_i) if t[b] - t[a] >= 3.0 and b - a + 1 >= 50]
        edges = np.array([x for ab in dense for x in ab])
        near = sum(1 for g in groups if len(edges) and np.min(np.abs(edges - np.median(g))) < edge
                   and any(a - edge <= np.median(g) <= b + edge for a, b in dense))
        if len(groups) < 3:
            self.log.append(f"  EB P = {c.period:.6f} d vyradená: v dátach sú len {len(groups)} zákryty – perióda "
                            f"nie je podložená (dlhú EB treba zadať ručne, napr. „EB {c.period:.4f}“)")
            self.banned_eb.append(c.period)
            self.remove(c)
            self.backfit(3, full_eb=1)
            return None
        if near >= max(1, int(np.ceil(2.0 * len(groups) / 3.0))):
            self.log.append(f"  EB P = {c.period:.6f} d vyradená: {near} z {len(groups)} zákrytov leží pri okraji "
                            f"úseku dát (systematika, nie dvojhviezda)")
            self.banned_eb.append(c.period)
            self.remove(c)
            self.backfit(3, full_eb=1)
            return None
        return c

    def dedupe_eb(self, c):
        """Dve EB s tou istou periódou (napr. stáčanie apsíd napodobnené druhou EB s inou φ_II) → ponechá sa
        staršia, novšia sa vyradí a staršej sa znovu otestuje φ_II po sektoroch."""
        if c.kind != "eb" or c not in self.comps:
            return c
        twin = self._eb_twin(c)
        if twin is None:
            return c
        self.log.append(f"  EB P = {c.period:.6f} d vyradená: rovnaká perióda ako EB P = {twin.period:.6f} d "
                        f"(zmena tvaru/fázy miním, nie ďalšia dvojhviezda)")
        self.remove(c)
        self.banned_eb.append(c.period)
        twin.apsid_tested = False
        self.backfit(3, full_eb=1)
        return None

    def halve_check(self, c):
        """EB s rovnakými minimami presne v polovici fázy (A1 ≈ A2, φ_II = 0.5) môže byť dvojnásobok skutočnej
        periódy: dve „minimá“ sú primárne minimá a skutočné sekundárne sa rozpadne na harmonické. Skúsi P/2
        a nahradí, ak je model lepší (rovnaký počet parametrov → priame porovnanie)."""
        if c.kind != "eb" or c.fixed or c.eb is None or c not in self.comps:
            return c
        a1, a2, ph = c.eb.p("A1"), c.eb.p("A2"), c.eb.p("phII")
        if not (a2 > 0.85 * a1 and abs(ph - 0.5) < 0.005):
            return c
        part = self.F - self.base - self.total(exclude=self.group(c))
        try:
            new = fit_eb(self.t, part, self.w, c.period / 2, c.t0, free_period=True, **c.eb_cfg)
        except Exception:  # noqa: BLE001
            return c
        if not (_eb_physical(new) and np.isfinite(new.period)) or abs(new.period / c.period - 0.5) > 0.002:
            return c
        r_old = part - c.curve(self.t, self.si, None, None)
        r_new = part - new.curve(self.t, self.si, None, None)
        beta = max(self.beta, 1.0)
        d = bic_eff(r_old, self.w, 0, beta) - bic_eff(r_new, self.w, 0, beta)
        if d <= self.st.dbic_min:
            return c
        self.remove(c)
        twin = self._eb_twin(new)
        if twin is not None:
            self.banned_eb.append(c.period)
            # P/2 je už v modeli → c bol len obraz existujúcej EB na dvojnásobnej perióde
            self.log.append(f"  EB P = {c.period:.6f} d vyradená: je to 2× perióda EB P = {twin.period:.6f} d")
            twin.apsid_tested = False
            self.backfit(3, full_eb=1)
            return twin
        new = _copy_meta(new, c)
        new.sec_lin = {}; new.shape_tested = False; new.sec_par = {}; new.sec_dphi = {}; new.apsid_tested = False
        new.alias_note = f"perióda polovičná: {c.period:.6f} → {new.period:.6f} d (A1 ≈ A2 pri φII = 0.5)"
        self.log.append(f"  EB: {new.alias_note}, ΔBIC = {d:.1f}")
        self.comps.append(new)
        self.backfit(3, full_eb=1)
        return next((e for e in self.comps if e is new), self.comps[-1])

    def alias_check(self, c, final=False):
        """EB vo viacerých sektoroch: lokálne efemeridy → počty cyklov medzi sektormi. Ak vychádza iný
        alias periódy než má zložka (napr. o pol cyklu – primárne a sekundárne minimum zamenené medzi
        sektormi), EB sa prefituje s opravenou periódou a nahradí, ak model nie je horší (ΔBIC ≥ 0)."""
        if c.kind != "eb" or self._n_sectors() < 2 or c not in self.comps:
            return c
        part = self.F - self.base - self.total(exclude=[c])
        rows = sector_ephemeris(c, self.t, part, self.w, self.sec)
        if len(rows) < 2:
            return c
        ch = chain_cycles(rows)
        cur = [(r["T0"] - c.t0) / c.period for r in ch["rows"]]
        step = 0.5 if ch["similar"] else 1.0
        same = all(abs(x - np.round(x / step) * step) < 0.2 * step for x in cur) and \
            abs(ch["P"] - c.period) * (max(r["T0"] for r in rows) - min(r["T0"] for r in rows)) < 0.25 * step * c.period
        c.sec_eph = rows
        if same:
            c.alias_note = ""
            return c
        if ch["ambiguous"]:
            c.alias_note = f"alias? lokálne efemeridy naznačujú P ≈ {ch['P']:.6f} d (nejednoznačné)"
            self.log.append(f"  EB P = {c.period:.6f} d: {c.alias_note}")
            return c
        try:
            new = fit_eb(self.t, part, self.w, ch["P"], ch["T0"], free_period=not c.fixed, **c.eb_cfg)
        except Exception:  # noqa: BLE001
            return c
        if not (_eb_physical(new) and np.isfinite(new.period)):
            return c
        r_old = part - c.curve(self.t, self.si, None, None)
        r_new = part - new.curve(self.t, self.si, None, None)
        beta = max(self.beta, 1.0)
        d = bic_eff(r_old, self.w, 0, beta) - bic_eff(r_new, self.w, 0, beta)
        if d < 0:
            c.alias_note = f"lokálne efemeridy: P ≈ {ch['P']:.6f} d, ale spoločný fit ho nepotvrdil (ΔBIC = {d:.1f})"
            self.log.append(f"  EB P = {c.period:.6f} d: {c.alias_note}")
            return c
        new = _copy_meta(new, c)
        new.sec_lin = {}; new.shape_tested = False; new.sec_par = {}; new.sec_dphi = {}; new.apsid_tested = False
        new.alias_note = f"alias opravený: {c.period:.6f} → {new.period:.6f} d (efemeridy po sektoroch)"
        self.log.append(f"  EB: {new.alias_note}, ΔBIC = {d:.1f}")
        self._replace(c, new)
        for e in self.comps:
            e.sync()
        self.backfit(3, full_eb=1)
        nc = next((e for e in self.comps if e is new), None)
        if nc is not None and final:
            part = self.F - self.base - self.total(exclude=[nc])
            nc.sec_eph = sector_ephemeris(nc, self.t, part, self.w, self.sec)
        return nc or new

    def _apsid(self, c, part):
        """Stáčanie priamky apsíd: fáza sekundárneho minima zvlášť v každom sektore. Prvýkrát test cez ΔBIC,
        potom len obnovenie dφ_II. Pri kruhovej dráhe (φ_II = 0.5) sa netestuje."""
        sec = self.sec
        if c.sec_dphi:
            out = fit_sector_dphi(c, self.t, part, self.w, sec, self.si, self.shp)
            if out:
                _set_dphi(c, out)
            return False
        if c.apsid_tested or c.eb is None:
            return False
        c.apsid_tested = True
        if abs(c.eb.p("phII") - 0.5) < 0.002:
            return False
        out = fit_sector_dphi(c, self.t, part, self.w, sec, self.si, self.shp)
        if not out:
            return False
        trial = copy.copy(c)
        _set_dphi(trial, out)
        r0 = part - c.curve(self.t, self.si, sec, self.shp)
        r1 = part - trial.curve(self.t, self.si, sec, self.shp)
        beta = max(self.beta, red_noise_beta(self.t, r1) if self.st.red_noise else 1.0)
        dk = len(trial.sec_dphi) - 1
        d = bic_eff(r0, self.w, 0, beta) - bic_eff(r1, self.w, dk, beta)
        txt = ", ".join(f"{s}: {v:+.4f}" for s, v in sorted(trial.sec_dphi.items()))
        if d > self.st.dbic_min:
            c.eb = trial.eb; c.sec_dphi = trial.sec_dphi
            self.log.append(f"  EB P = {c.period:.6f} d: fáza sek. minima po sektoroch (stáčanie apsíd?) "
                            f"φ_II = {c.eb.p('phII'):.4f}, dφ_II = {txt}, ΔBIC = {d:.1f}")
            return True
        self.log.append(f"  EB P = {c.period:.6f} d: φ_II po sektoroch nezlepší BIC (ΔBIC = {d:.1f})")
        return False

    def _shape(self, c, part):
        """Tvar EB po úsekoch: obnovenie koeficientov, alebo (prvýkrát) test cez ΔBIC."""
        sec = self.sec if self.st.per_sector else None
        if c.sec_lin:
            out = fit_sector_shape(c, self.t, part, self.w, self.shp, sec, self.si)
            if out:
                c.sec_lin = out
                _global_from_sections(c, self.shp)
            return
        if c.shape_tested:
            return
        c.shape_tested = True
        out = fit_sector_shape(c, self.t, part, self.w, self.shp, sec, self.si)
        if len(out) < 2:
            return
        r0 = part - c.curve(self.t, self.si, sec, None)
        trial = Component(kind="eb", period=c.period, eb=c.eb, sec_par=c.sec_par, set_scale=c.set_scale, sec_lin=out)
        r1 = part - trial.curve(self.t, self.si, sec, self.shp)
        beta = max(self.beta, red_noise_beta(self.t, r1) if self.st.red_noise else 1.0)
        dk = _shape_dk(trial, self.n_shp)
        d = bic_eff(r0, self.w, 0, beta) - bic_eff(r1, self.w, dk, beta)
        if d > self.st.dbic_min:
            c.sec_lin = out
            _global_from_sections(c, self.shp)
            for s_ in list(c.sec_par):
                c.sec_par[s_] = (c.sec_par[s_][0], 1.0)
            self.log.append(f"  EB P = {c.period:.6f} d: tvar miním po úsekoch ({len(out)} úsekov, "
                            f"+{dk} parametrov), ΔBIC = {d:.1f}")
        else:
            self.log.append(f"  EB P = {c.period:.6f} d: tvar po úsekoch nezlepší BIC (ΔBIC = {d:.1f}) – spoločný tvar")

    def _replace(self, old, new):
        i = self.comps.index(old)
        self.comps[i] = new
        self._cache.pop(id(old), None)
        for d in self.comps:
            if d.owner is old:
                d.owner = new
            if d.parents:
                d.parents = tuple((new if p is old else p, m) for p, m in d.parents)

    def remove(self, c):
        dead = [c] + [d for d in self.comps if d.depends_on(c)]
        self.comps = [d for d in self.comps if d not in dead]
        for d in dead:
            self._cache.pop(id(d), None)

    def _n_sectors(self):
        return len(np.unique(self.sec))


def decompose(t, y, e=None, kind="mag", set_index=None, settings: Settings = None,
              cb: Optional[Callable] = None) -> Decomposition:
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        return _decompose(t, y, e, kind, set_index, settings, cb)


def _decompose(t, y, e, kind, set_index, settings, cb):
    st = settings or Settings()
    t = np.asarray(t, float); y = np.asarray(y, float)
    o = np.argsort(t, kind="stable"); t = t[o]; y = y[o]
    e = None if e is None else np.asarray(e, float)[o]
    si = np.zeros(len(t), int) if set_index is None else np.asarray(set_index, int)[o]
    F, eF = to_flux(y, e, kind, si)
    w0 = _weights(eF, len(t))
    T = float(t.max() - t.min())
    dt = _med_dt(t)
    fmax = st.fmax or min(0.5 / max(dt, 1e-5), 100.0)
    pmax_eb = st.pmax_eb or T / 2.0
    tol = 1.5 / T
    seg = segments(t, st.gap)
    sec = segments(t, st.sector_gap)
    shp = segments(t, st.shape_gap)
    # Harmonické orbity: pri dlhých radoch s medzerami (sektory TESS o roky) padne pík zvyšku tvaru
    # často na alias k/Δ medzery – tolerancia podľa najdlhšieho súvislého bloku (rozlíšenie bloku).
    blk = max(float(np.ptp(t[sec == s_])) for s_ in np.unique(sec))
    tol_h = max(tol, 1.0 / max(blk, 1e-3))
    B = _baseline_design(t, si, seg, st.trend_degree, st.spline_knot)
    S = _State(t, F, w0, si, sec, B, st, shp)

    def progress(x):
        if cb is not None and cb(float(min(max(x, 0.0), 1.0))) is False:
            raise InterruptedError

    S.fit_baseline()
    # ---- zadané zložky
    for sd in st.seeds:
        r = S.resid()
        if sd[0] == "eb":
            c = fit_eb(t, r, S.w, sd[1], sd[2] if len(sd) > 2 else None, profile=st.profile)
        elif sd[0] == "mode":
            c = fit_mode(t, r, S.w, sd[1])
        else:
            c = fit_periodic(t, r, S.w, sd[1])
        c.note = "zadaná"
        S.comps.append(c)
        idx = len(S.comps) - 1
        S.backfit(3)
        S.log.append(f"zadaná zložka {c.kind} P = {c.period:.6f} d")
        if c.kind == "eb" and st.alias_check and idx < len(S.comps):
            S.alias_check(S.comps[idx])

    # ---- detekcia
    for step in range(st.max_components):
        progress(0.85 * step / st.max_components)
        r = S.resid()
        S.beta = red_noise_beta(t, r) if st.red_noise else 1.0
        if len(t) > 30000:
            tb, rb, wb = _bin(t, r, S.w, max(2 * dt, 1.0 / (8 * fmax)))
        else:
            tb, rb, wb = t, r, S.w
        freq, amp = amp_spectrum(tb, rb, 0.5 / T, fmax)
        cands = []
        dfg = float(freq[1] - freq[0]) if len(freq) > 1 else tol
        # Poradie píkov: 3 najvyššie amplitúdy, potom 2 s najvyšším S/N voči okoliu – slabý mód na vysokej
        # frekvencii (RZ Cas: δ Sct 64.19 c/d, 1 ppt, S/N 22) by inak prehral s píkmi červeného šumu pri 0–2 c/d.
        snr_order = []
        if len(freq) > 50 and st.allow_modes:
            nb = max(int(round(0.75 / max(dfg, 1e-12))), 3)
            k_ = np.ones(2 * nb + 1) / (2 * nb + 1)
            loc = np.convolve(amp, k_, mode="same")
            ratio = amp / np.maximum(loc, 1e-300)
            ratio[: nb] = 0; ratio[-nb:] = 0
            for _ in range(2):
                j = int(np.argmax(ratio))
                if ratio[j] <= 0:
                    break
                snr_order.append(float(freq[j]))
                ratio[np.abs(freq - freq[j]) < max(tol, 0.75)] = 0
        for ipk in range(3 + len(snr_order)):
            if ipk >= 3:
                fj = snr_order[ipk - 3]
                if amp[int(np.argmin(np.abs(freq - fj)))] <= 0:
                    continue           # už vybraný medzi najvyššími
                i = int(np.argmin(np.abs(freq - fj)))
            else:
                i = int(np.argmax(amp))
            f0 = float(freq[i]); snr = float(amp[i] / max(local_noise(freq, amp, f0), 1e-12))
            amp[np.abs(freq - f0) < tol] = 0
            f0 = _refine_peak(tb, rb, wb, f0, dfg)
            if snr < st.snr_min or any(abs(f0 - fb) < tol for fb in S.banned_f):
                continue
            hm = _harm_match(f0, S.comps, tol_h, tol) if st.allow_bound else None
            if hm is None:
                hm = _harm_match(f0, S.comps, tol_h, tol)
                if hm is not None:
                    continue
            if hm is not None:
                dup = any(c.kind == "harm" and c.owner is hm[0] and c.n == hm[1] for c in S.comps)
                if hm[1] >= 2 and not dup:       # tá istá harmonická už v modeli je (pík = jej zvyšok)
                    cands.append(("harm", hm, snr))
                    # zvyšky pri harmonických orbity = nepresný tvar zákrytu → skús pružnejší profil
                    if hm[0].kind == "eb" and hm[0].upgraded < 2:
                        cands.append(("upgrade", hm[0], snr))
                # pri krátkom ΔT sú harmonické husté – voľný sínus súťaží s viazanou harmonickou cez BIC
                near = any(abs(f0 - c.frequency) < tol for c in S.comps if c.kind in ("mode", "comb", "harm"))
                if st.allow_modes and not near and hm[1] >= 2:
                    cands.append(("mode", f0, snr))
                continue
            if st.allow_bound:
                cm = _comb_match(f0, S.comps, tol)
                if cm is not None:
                    cands.append(("comb", cm, snr))
            near = any(abs(f0 - c.frequency) < tol for c in S.comps if c.kind in ("mode", "comb"))
            if st.allow_modes and not near:
                cands.append(("mode", f0, snr))
            if st.allow_eb and ipk < 3:
                # Nová EB: najvyšší pík môže byť aj vyššia harmonická orbity – pri excentrickej dráhe
                # (φII ≠ 0.5) býva najsilnejšia 3. či 4. harmonická (V346 Cen: pík 3·f_orb), preto k = 1…4;
                # pre ďalšie píky len k = 1, 2.
                for k in ((2, 1, 3, 4) if ipk == 0 else (2, 1)):
                    P = k / f0
                    if st.pmin_eb <= P <= pmax_eb and not any(
                            c_[0] == "eb" and abs(c_[1][0] - P) < 0.002 * P for c_ in cands):
                        cands.append(("eb", (P, None), snr))
            if st.allow_periodic and not near and ipk < 3:      # píky vybrané podľa S/N → len sínus
                cands.append(("periodic", 1.0 / f0, snr))
                if not st.allow_eb and ipk == 0:
                    # bez EB musí zákrytovú krivku opísať periodický signál – najvyšší pík EB je na P/2
                    # (Y Cyg bez EB: periodický P/2 = 1.504 d s ΔBIC 17 a po spoločnom fite nič)
                    cands.append(("periodic", 2.0 / f0, snr))
        if st.allow_eb and pmax_eb > st.pmin_eb:
            try:
                # BLS je len návrh periódy – stačia hrubšie biny (≈ 1/4 najkratšieho trvania zákrytu)
                wbls = max(2 * dt, min(0.0075, 0.02 * st.pmin_eb))
                if len(t) > 8000 and wbls > 1.5 * dt:
                    tq, rq, wq = _bin(t, r, S.w, wbls)
                else:
                    tq, rq, wq = tb, rb, wb
                Pb, t0b, sde = bls_peak(tq, rq, wq, st.pmin_eb, pmax_eb)
                if sde > 7 and _harm_match(1.0 / Pb, [c for c in S.comps if c.kind == "eb"], tol) is None:
                    cands += [("eb", (Pb, t0b), sde), ("eb", (2 * Pb, t0b), sde)]
            except Exception:  # noqa: BLE001
                pass
        best = None; seen = set()
        tasks, meta = [], []           # ťažké kandidáty → paralelne v procesoch
        npar0 = S.npar()

        allc = []

        def consider(d, obj, bc, spec=None):
            # fit kandidáta môže skončiť na perióde už vyradenej zložky (aj keď začal inde) – neprijať znova
            if not isinstance(obj, tuple) and (
                    (obj.kind == "eb" and any(abs(obj.period - pb) < 0.01 * pb for pb in S.banned_eb)) or
                    (obj.kind in ("mode", "periodic") and any(abs(obj.frequency - fb) < tol for fb in S.banned_f))):
                return
            if np.isfinite(d):
                if isinstance(obj, tuple):
                    dk = obj[2].n_par - obj[1].n_par
                else:
                    dk = obj.n_par
                allc.append((d, obj, bc, dk, spec))

        for kind_c, par, snr in cands:
            key = (kind_c, str(par)[:40])
            if key in seen:
                continue
            seen.add(key)
            if kind_c == "upgrade":
                old = par
                old.upgraded += 1
                r_old = r + old.curve(t, None, None)
                cur = old.eb_cfg
                other = "nav" if cur["profile"] == "mik" else "mik"
                for v in (dict(cur, use_c=True), dict(cur, profile=other), dict(cur, profile=other, use_c=True),
                          dict(cur, n_cos=4)):
                    if v != cur:
                        tasks.append(("upgrade", (old.period, old.t0, old.fixed, v, old.n_par), t, r_old, S.w, r,
                                      npar0, st.red_noise, st.profile, S.beta))
                        meta.append((old, snr))
                continue
            if kind_c == "eb" and any(c.kind == "eb" and (abs(c.period - par[0]) < 0.002 * c.period or
                                                         abs(1.0 / par[0] - c.frequency) < max(tol_h, 0.005 * c.frequency))
                                      for c in S.comps):
                continue      # bočný pík existujúcej EB (zmena tvaru/časov miním), nie nová dvojhviezda
            if kind_c == "eb" and any(abs(par[0] / c.period - k) < 0.003 * k for c in S.comps if c.kind == "eb"
                                      for k in (2.0,)):
                continue      # 2P existujúcej EB – ten istý systém
            if kind_c == "eb" and any(abs(par[0] - pb) < 0.003 * pb for pb in S.banned_eb):
                continue      # už raz vyradená ako duplikát
            if kind_c in ("eb", "mode", "periodic"):
                tasks.append((kind_c, par, t, r, S.w, r, npar0, st.red_noise, st.profile, S.beta))
                meta.append((None, snr))
                continue
            try:                         # viazané frekvencie – lacné, v hlavnom procese (odkazy na zložky)
                if kind_c == "harm":
                    owner, n = par
                    tref = float(owner.eb.t0) if owner.kind == "eb" else (owner.t0 or float(np.round(np.mean(t), 1)))
                    probe = Component(kind="harm", period=1.0, owner=owner, n=n)
                    c = _bound("harm", t, r, S.w, n * owner.frequency, tref, probe.hdrop())
                    c.owner, c.n = owner, n
                else:
                    c = _bound("comb", t, r, S.w, sum(m * p.frequency for p, m in par), float(np.round(np.mean(t), 1)))
                    c.parents = par
            except Exception:  # noqa: BLE001
                continue
            c.snr = snr
            rr_c = r - c.curve(t, None, None)
            d, bc = _score(t, r, S.w, rr_c, npar0, npar0 + c.n_par, st.red_noise)
            ds = _score_spec(t, r, S.w, rr_c, npar0, npar0 + c.n_par, c.frequency, bc) if st.red_noise else None
            consider(d, c, bc, ds)
        if tasks:
            results = parallel.pmap(_cand_task, tasks)
            for (old, snr), res in zip(meta, results):
                if res is None:
                    continue
                d, c, bc, spec = res
                if old is not None:
                    consider(d, ("upgrade", old, c), bc)
                else:
                    c.snr = snr
                    consider(d, c, bc, spec)
        # Spoločné β pre všetkých kandidátov v kroku: vlastné β každého kandidáta znevýhodňovalo
        # lepší model (napr. EB s tvarom miním), ktorého zvyšok je viac „červený“ než zvyšok sínusu.
        # ΔBIC = n_eff·ln(χ0/χ1) − Δk·ln n_eff → prepočet na β = min(β kandidátov).
        if allc:
            n = len(t)
            b_common = min(a[2] for a in allc)
            scored = []
            for d0, obj, bc, dk, spec in allc:
                ne0 = max(n / bc ** 2, 2.0); ne1 = max(n / b_common ** 2, 2.0)
                L = (d0 + dk * np.log(ne0)) / ne0
                d1 = L * ne1 - dk * np.log(ne1)
                scored.append((d1, obj))
                if best is None or d1 > best[0]:
                    best = (d1, obj, b_common)
            # Nikto neprešiel prahom pri časovom β (šum zvyškov zákrytov/systematiky na nízkych frekvenciách)?
            # Sínusový kandidát sa posúdi s β(f) zo spektra okolo svojej frekvencie (RZ Cas: δ Sct 64 c/d, S/N 22).
            if best is not None and best[0] < st.dbic_min:
                sp = [(a[4], a[1]) for a in allc if a[4] is not None and a[4] >= st.dbic_min
                      and getattr(a[1], "snr", 0) and a[1].snr >= st.snr_min]
                if sp:
                    ds, cs = max(sp, key=lambda x: x[0])
                    if cs.kind == "mode":        # tá istá frekvencia ako viazaná harmonická/kombinácia → viazaná
                        bnd = [x for x in sp if x[1].kind in ("harm", "comb")
                               and abs(x[1].frequency - cs.frequency) < tol and x[0] >= ds - st.dbic_min]
                        if bnd:
                            ds, cs = max(bnd, key=lambda x: x[0])
                    S.log.append(f"krok {step + 1}: sínus f = {cs.frequency:.5f} c/d posúdený s β(f) zo spektra rezíduí "
                                 f"(ΔBIC = {ds:.1f})")
                    best = (ds, cs, b_common)
            alt = _prefer_eb(best, scored, st.dbic_min) if best is not None else None
            wav = _prefer_wave(best, scored, st.dbic_min) if best is not None and alt is None else None
            if wav is not None:
                S.log.append(f"krok {step + 1}: EB P = {best[1].period:.6f} d s rovnakými minimami je len vlna "
                             f"P = {wav[1].period:.6f} d (= P/{best[1].period / wav[1].period:.0f}) – berie sa vlna")
                best = (wav[0], wav[1], b_common)
            wk = _eb_wave_k(best[1]) if best is not None and alt is None and wav is None else 0
            if wk:
                eb_w = best[1]
                res = _cand_task("mode", wk / eb_w.period, t, r, S.w, r, npar0, st.red_noise, st.profile, S.beta)
                if res is not None and res[0] >= st.dbic_min:
                    res[1].snr = getattr(eb_w, "snr", 0.0)
                    S.log.append(f"krok {step + 1}: EB P = {eb_w.period:.6f} d má v tvare prevládajúcu {wk}. harmonickú "
                                 f"(rovnaké minimá) – je to vlna P = {eb_w.period / wk:.6f} d, berie sa sínus")
                    best = (res[0], res[1], res[2])
                else:
                    S.banned_eb.append(eb_w.period)
                    S.log.append(f"krok {step + 1}: EB P = {eb_w.period:.6f} d je len rozkúskovaná vlna "
                                 f"P/{wk} – vyradená")
                    rest = [x for x in scored if x[1] is not eb_w]
                    best = (max(rest, key=lambda x: x[0])[0], max(rest, key=lambda x: x[0])[1], b_common) if rest else None
            if alt is not None:
                S.log.append(f"krok {step + 1}: periodický signál P = {best[1].period:.6f} d nahradený EB "
                             f"P = {alt[1].period:.6f} d (rôzne hĺbky miním / φII ≠ 0.5, ΔBIC {alt[0]:.1f} vs {best[0]:.1f})")
                best = (alt[0], alt[1], b_common)
        if best is None or best[0] < st.dbic_min:
            S.log.append(f"krok {step + 1}: žiadny kandidát nezlepší BIC o > {st.dbic_min:g} (β = {S.beta:.2f}) – koniec")
            break
        d, c, S.beta = best
        if isinstance(c, tuple):                 # pružnejší profil existujúcej EB
            _, old, new = c
            new = _copy_meta(new, old); new.eb_cfg = new.eb_cfg  # noqa: PLW0127
            S._replace(old, new)
            cfg = new.eb_cfg
            desc = cfg["profile"].upper() + (" + C" if cfg["use_c"] else "") + (f", {cfg['n_cos']} cos" if cfg["n_cos"] != 2 else "")
            S.log.append(f"krok {step + 1}: EB P = {old.period:.6f} d – pružnejší profil ({desc}), ΔBIC = {d:.1f}")
            S.backfit(3)
            continue
        c.dbic = float(d)
        S.comps.append(c)
        S.log.append(f"krok {step + 1}: + {c.kind} P = {c.period:.6f} d, f = {c.frequency:.5f} c/d, "
                     f"ΔBIC = {d:.1f}, S/N = {c.snr:.1f}, β = {S.beta:.2f}")
        idx = len(S.comps) - 1
        S.gp_dirty = True
        S.backfit(3)
        if st.coherence and idx < len(S.comps) and S.comps[idx].kind in ("eb", "periodic", "mode") \
                and S.comps[idx].period >= 2.0:
            if S.coherence_check(S.comps[idx]) is None:
                continue
        if c.kind == "eb" and idx < len(S.comps):
            cc = S.drop_too_deep(S.comps[idx])
            if cc is not None:
                cc = S.edge_eb(cc)
            if cc is not None:
                cc = S.dedupe_eb(cc)
            if cc is not None:
                cc = S.halve_check(cc)
            if cc is not None and st.alias_check and cc in S.comps:
                cc = S.alias_check(cc)
            if cc is not None:
                S.dedupe_eb(cc)

    progress(0.87)
    nit = S.backfit(sectors=st.per_sector and S._n_sectors() >= 2, full_eb=2)
    S.log.append(f"backfitting: {nit} iterácií")
    if st.alias_check:
        for c in [e for e in S.comps if e.kind == "eb"]:
            S.alias_check(c, final=True)
    # ---- spoločný fit
    if st.joint_fit and S.comps:
        progress(0.9)
        try:
            _joint_fit(S)
        except Exception as ex:  # noqa: BLE001
            S.log.append(f"spoločný fit zlyhal: {ex}")
    # ---- nefyzikálne EB (hĺbka nad rozsah dát, záporná hĺbka) – vypĺňajú medzery v dátach alebo trend
    S.sweep_unphysical()
    # ---- spätné vyraďovanie
    if st.prune and S.comps:
        S.beta = red_noise_beta(t, S.resid()) if st.red_noise else 1.0
        changed = True
        while changed:
            changed = False
            full = S.bic()
            worst = None
            for c in S.comps:
                grp = [c] + [d for d in S.comps if d.depends_on(c)]
                r = S.F - S.base - S.total(exclude=grp)
                k = S.npar() - sum(_k_of(g, S.n_shp) for g in grp)
                if c.kind in ("mode", "harm", "comb") and st.red_noise and len(grp) == 1:
                    bf = beta_at(t, S.resid(), c.frequency, S.beta)
                    db = bic_eff(r, S.w, k, bf) - bic_eff(S.resid(), S.w, S.npar(), bf)
                else:
                    db = bic_eff(r, S.w, k, S.beta) - full
                if db < st.dbic_min and (worst is None or db < worst[0]):
                    worst = (db, c)
            if worst is not None:
                S.log.append(f"vyradená zložka {worst[1].kind} P = {worst[1].period:.6f} d (ΔBIC = {worst[0]:.1f})")
                S.remove(worst[1])
                S.backfit(4, full_eb=1)
                changed = True
    S.sweep_unphysical()             # backfitting po vyradení môže hĺbku opäť zväčšiť
    progress(0.97)
    _finalize(S, T)
    res = S.resid()
    S.beta = red_noise_beta(t, res) if st.red_noise else 1.0
    dec = Decomposition(t=t, flux=F, w=S.w, set_index=si, sector=sec if st.per_sector else np.zeros(len(t), int),
                        components=S.comps, baseline=S.base, bic=float(S.bic()),
                        rms=float(np.sqrt(np.average(res ** 2, weights=S.w))), beta=S.beta, log=S.log,
                        kind_in=kind, order=o, shape_seg=shp if st.sector_shape else None)
    progress(1.0)
    return dec


# ------------------------------------------------------------------ spoločný fit
_EB_FREE = ("T0", "P", "phII", "D1", "G1", "D2", "G2", "A1", "A2")
_EB_LO = {"C1": -5.0, "C2": -5.0, "phII": 0.02, "D1": 1e-4, "G1": 0.05, "D2": 1e-4, "G2": 0.05, "A1": 0.0, "A2": 0.0}
_EB_HI = {"C1": 5.0, "C2": 5.0, "phII": 0.98, "A1": 1.0, "A2": 1.0, "D1": 0.5, "G1": 20.0, "D2": 0.5, "G2": 20.0}


def _joint_fit(S: _State):
    """Všetky parametre všetkých zložiek naraz; baseline lineárne (variable projection)."""
    slots = []        # (comp, typ, meno/index)
    x0, lo, hi = [], [], []
    for c in S.comps:
        if c.kind == "eb":
            names = list(_EB_FREE) + (["C1", "C2"] if c.eb_cfg.get("use_c") else []) + \
                [n for n in c.eb.names if n[0] in "ab" and n[1:].isdigit()]
            if c.sec_lin:
                # lineárne koeficienty sú po úsekoch; spoločné = ich priemer (body mimo úsekov)
                lin = set(c.lin_names())
                names = [n for n in names if n not in lin]
                for g in sorted(c.sec_lin):
                    for i in range(len(c.sec_lin[g])):
                        slots.append((c, "sl", (g, i))); x0.append(c.sec_lin[g][i])
                        lo.append(-np.inf); hi.append(np.inf)
            for nm in names:
                if nm == "P" and c.fixed:
                    continue
                v = c.eb.p(nm)
                slots.append((c, "eb", nm)); x0.append(v)
                lo.append(_EB_LO.get(nm, -np.inf)); hi.append(_EB_HI.get(nm, np.inf))
        else:
            if c.kind in ("mode", "periodic") and not c.fixed:
                slots.append((c, "f", 0)); x0.append(c.frequency); lo.append(0.0); hi.append(np.inf)
            for i in range(len(c.coef)):
                if i == c.hdrop():
                    continue                       # kolineárne s členmi modelu EB
                slots.append((c, "coef", i)); x0.append(c.coef[i]); lo.append(-np.inf); hi.append(np.inf)
    x0 = np.array(x0, float); lo = np.array(lo, float); hi = np.array(hi, float)
    bad = ~np.isfinite(x0)
    if bad.any():        # napr. nedefinovaný parameter profilu – štart do stredu/okraja hraníc
        x0[bad] = np.where(np.isfinite(lo[bad]) & np.isfinite(hi[bad]), 0.5 * (lo[bad] + hi[bad]),
                           np.where(np.isfinite(lo[bad]), lo[bad], np.where(np.isfinite(hi[bad]), hi[bad], 0.0)))
    eps_lo = np.where(np.isfinite(lo), lo + 1e-9 * np.maximum(1.0, np.abs(lo)), -np.inf)
    eps_hi = np.where(np.isfinite(hi), hi - 1e-9 * np.maximum(1.0, np.abs(hi)), np.inf)
    # štart mimo hraníc (napr. záporná hĺbka pri degenerovanom profile s viac kosínusmi): hranicu
    # radšej rozšíriť, než štart orezať – orezanie by zničilo výsledok backfittingu
    lo = np.where(x0 < eps_lo, x0 - 1e-6 * np.maximum(1.0, np.abs(x0)), lo)
    hi = np.where(x0 > eps_hi, x0 + 1e-6 * np.maximum(1.0, np.abs(x0)), hi)
    sw = np.sqrt(S.w)

    def apply(p):
        for (c, typ, key), v in zip(slots, p):
            if typ == "eb":
                c.eb.values[c.eb.names.index(key)] = v
            elif typ == "sl":
                c.sec_lin[key[0]][key[1]] = v
            elif typ == "f":
                c.period = 1.0 / v
            else:
                c.coef[key] = v
        for c in S.comps:
            c.sync()
            if c.kind == "eb" and c.sec_lin:
                _global_from_sections(c, S.shp)

    def resid(p):
        apply(p)
        r = S.F - S.total() - S.gp
        cb = _wlstsq(S.B, r, S.w)
        return (r - S.B @ cb) * sw

    r_bf = float(np.sum(S.w * S.resid() ** 2))      # výsledok backfittingu
    r0 = float(np.sum(resid(x0) ** 2))
    sol = least_squares(resid, x0, bounds=(lo, hi), x_scale="jac", max_nfev=30 * len(x0) + 50)
    if not np.all(np.isfinite(sol.x)) or float(np.sum(sol.fun ** 2)) > min(r0, r_bf * (1 + 1e-9)):
        apply(x0)
        S.log.append("spoločný fit nezlepšil model – ponechaný výsledok backfittingu")
        S.fit_baseline()
        return
    apply(sol.x)
    S.fit_baseline()
    for c in S.comps:
        if c.kind == "eb" and c.sec_lin:
            _global_from_sections(c, S.shp)
        if c.kind == "eb":
            c.t0 = c.eb.t0; c.period = c.eb.period
            c.amplitude = float(max(c.eb.p("A1"), c.eb.p("A2")))
        elif c.coef is not None:
            c.amplitude = float(np.hypot(c.coef[0], c.coef[1]))
    n = len(S.t)
    dof = max(n - len(x0) - S.B.shape[1], 1)
    s2 = float(np.sum(sol.fun ** 2) / dof) * S.beta ** 2
    try:
        cov = cov_from_jac(sol.jac, s2)
        sd = np.sqrt(np.maximum(np.diag(cov), 0))
        for (c, typ, key), s in zip(slots, sd):
            if typ == "eb" and key == "P":
                c.sigma_p = float(s)
            elif typ == "eb" and key == "T0":
                c.eb.errors[c.eb.names.index("T0")] = float(s)
            elif typ == "f":
                c.sigma_p = float(s) / c.frequency ** 2
    except np.linalg.LinAlgError:
        pass
    S.log.append(f"spoločný fit: {len(x0)} parametrov, χ² {r0:.4g} → {float(np.sum(sol.fun ** 2)):.4g}")


def _global_from_sections(c: Component, shp):
    """Spoločné lineárne koeficienty EB = priemer úsekových (vážený počtom bodov) – pre súhrn,
    klasifikáciu a šablónu miním."""
    ks = sorted(c.sec_lin)
    if not ks:
        return
    wts = np.array([np.count_nonzero(shp == g) for g in ks], float)
    if wts.sum() <= 0:
        return
    mean = np.average(np.array([c.sec_lin[g] for g in ks]), axis=0, weights=wts)
    for nm, v in zip(c.lin_names(), mean):
        c.eb.values[c.eb.names.index(nm)] = v
    c.amplitude = float(max(c.eb.p("A1"), c.eb.p("A2")))


def _finalize(S: _State, T):
    comps = S.comps
    for c in comps:
        c.sync()
        if c.kind == "eb":
            if c.sec_lin:
                _global_from_sections(c, S.shp)
            c.t0 = c.eb.t0; c.period = c.eb.period
    key = {"eb": 0, "periodic": 1, "mode": 2, "harm": 3, "comb": 4}
    comps.sort(key=lambda c: (key.get(c.kind, 9), -c.amplitude))
    ne = npr = nm = 0
    for c in comps:
        if c.kind == "eb":
            ne += 1; c.label = f"EB{ne}"
        elif c.kind == "periodic":
            npr += 1; c.label = f"P{npr}"
        elif c.kind == "mode":
            nm += 1; c.label = f"f{nm}"
    for c in comps:
        if c.kind == "harm" and c.owner is not None:
            c.label = f"{c.n}·{c.owner.label}"
        elif c.kind == "comb" and c.parents:
            parts = []
            for p, m in c.parents:
                s = ("-" if m < 0 else "+") + (str(abs(m)) if abs(m) != 1 else "") + ("·" if abs(m) != 1 else "") + p.label
                parts.append(s)
            c.label = "".join(parts).lstrip("+")
        c.klass = classify(c)
        if c.kind in ("mode", "periodic"):
            # blízko harmonickej orbity → skôr zmena tvaru EB (škvrny, diferenciálna rotácia) než pulzácia
            for e in comps:
                if e.kind == "eb":
                    n = int(round(c.frequency / e.frequency))
                    if 1 <= n <= 6 and abs(c.frequency - n * e.frequency) < 0.1 * e.frequency:
                        c.klass = f"≈ {n}·f({e.label}): škvrny / zmena tvaru?"
                        break
        if c.amplitude and c.kind != "eb":
            c.amplitude = float(np.hypot(c.coef[0], c.coef[1]))


# ------------------------------------------------------------------ uloženie do projektu
_C_SCALAR = ("kind", "period", "label", "t0", "amplitude", "n_par", "dbic", "snr", "klass", "note", "fixed",
             "sigma_p", "upgraded", "nharm", "t_ref", "n", "shape_tested", "alias_note", "apsid_tested")


def _num(x):
    if x is None:
        return None
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return float(x) if np.isfinite(x) else None
    return x


def to_dict(dec: Decomposition, settings: Settings, n_points: int):
    """Výsledok rozkladu → JSON (parametre zložiek, nastavenia, log). Dáta sa neukladajú – pri otvorení
    sa krivky prepočítajú z údajov projektu (from_dict)."""
    comps = dec.components
    idx = {id(c): i for i, c in enumerate(comps)}
    out = []
    for c in comps:
        d = {k: _num(getattr(c, k)) for k in _C_SCALAR}
        d["eb_cfg"] = dict(c.eb_cfg)
        d["coef"] = None if c.coef is None else [float(v) for v in c.coef]
        d["owner"] = idx.get(id(c.owner)) if c.owner is not None else None
        d["parents"] = [[idx[id(p)], int(m)] for p, m in c.parents]
        d["set_scale"] = [[int(k), float(v)] for k, v in c.set_scale.items()]
        d["sec_par"] = [[int(k), float(v[0]), float(v[1])] for k, v in c.sec_par.items()]
        d["sec_lin"] = [[int(k), [float(x) for x in v]] for k, v in c.sec_lin.items()]
        d["sec_dphi"] = [[int(k), float(v)] for k, v in c.sec_dphi.items()]
        d["sec_eph"] = [{k: _num(v) for k, v in r.items()} for r in c.sec_eph]
        if c.eb is not None:
            fr = c.eb
            d["eb"] = {"kind": fr.kind, "sign": float(fr.sign), "names": list(fr.names),
                       "values": [float(v) for v in fr.values], "errors": [float(v) for v in fr.errors],
                       "n_cos": int(fr.n_cos), "n_sin": int(fr.n_sin), "t_ref": float(fr.t_ref), "rms": float(fr.rms),
                       "n": int(fr.n), "bic": float(fr.bic), "n_par": int(fr.n_par)}
        out.append(d)
    st = {k: _num(v) for k, v in settings.__dict__.items() if k != "seeds"}
    st["seeds"] = [list(s) for s in settings.seeds]
    return {"version": 1, "n_points": int(n_points), "components": out, "settings": st, "log": list(dec.log),
            "bic": float(dec.bic), "rms": float(dec.rms), "beta": float(dec.beta)}


def from_dict(d, t, y, e=None, kind="mag", set_index=None) -> Decomposition:
    """Obnoví rozklad z uloženého slovníka a aktuálnych dát projektu (musia mať rovnaký počet bodov)."""
    if d.get("version") != 1:
        raise ValueError("neznáma verzia uloženého rozkladu")
    if int(d.get("n_points", -1)) != len(t):
        raise ValueError("dáta projektu sa od uloženia rozkladu zmenili")
    st = Settings(**{k: v for k, v in d["settings"].items() if k in Settings.__dataclass_fields__})
    st.seeds = [tuple(s) for s in st.seeds]
    t = np.asarray(t, float); y = np.asarray(y, float)
    o = np.argsort(t, kind="stable"); t = t[o]; y = y[o]
    e = None if e is None else np.asarray(e, float)[o]
    si = np.zeros(len(t), int) if set_index is None else np.asarray(set_index, int)[o]
    F, eF = to_flux(y, e, kind, si)
    w0 = _weights(eF, len(t))
    seg = segments(t, st.gap); sec = segments(t, st.sector_gap); shp = segments(t, st.shape_gap)
    comps = []
    for cd in d["components"]:
        c = Component(kind=cd["kind"], period=float(cd["period"]))
        for k in _C_SCALAR:
            if k in cd and cd[k] is not None:
                setattr(c, k, cd[k])
        c.eb_cfg = dict(cd.get("eb_cfg") or c.eb_cfg)
        c.coef = None if cd.get("coef") is None else np.array(cd["coef"], float)
        c.set_scale = {int(k): float(v) for k, v in cd.get("set_scale", [])}
        c.sec_par = {int(k): (float(a), float(b)) for k, a, b in cd.get("sec_par", [])}
        c.sec_lin = {int(k): np.array(v, float) for k, v in cd.get("sec_lin", [])}
        c.sec_dphi = {int(k): float(v) for k, v in cd.get("sec_dphi", [])}
        c.sec_eph = list(cd.get("sec_eph", []))
        if cd.get("eb"):
            g = cd["eb"]
            c.eb = EB.EBFit(kind=g["kind"], sign=g["sign"], names=list(g["names"]), values=np.array(g["values"], float),
                            errors=np.array(g["errors"], float), n_cos=g["n_cos"], n_sin=g["n_sin"], t_ref=g["t_ref"],
                            rms=g["rms"], n=g["n"], bic=g["bic"], n_par=g["n_par"])
        comps.append(c)
    for c, cd in zip(comps, d["components"]):
        if cd.get("owner") is not None:
            c.owner = comps[cd["owner"]]
        c.parents = tuple((comps[i], m) for i, m in cd.get("parents", []))
        c.sync()
    sector = sec if st.per_sector else np.zeros(len(t), int)
    shape = shp if st.sector_shape else None
    dec = Decomposition(t=t, flux=F, w=w0, set_index=si, sector=sector, components=comps,
                        baseline=np.zeros(len(t)), bic=float(d.get("bic", np.nan)), rms=float(d.get("rms", np.nan)),
                        beta=float(d.get("beta", 1.0)), log=list(d.get("log", [])), kind_in=kind, order=o,
                        shape_seg=shape)
    B = _baseline_design(t, si, seg, st.trend_degree, st.spline_knot)
    cb = _wlstsq(B, F - dec.model(), w0)
    dec.baseline = B @ cb
    if st.trend_degree == -2:
        try:
            r = F - dec.model() - dec.baseline
            sig = 1.4826 * float(np.median(np.abs(r - np.median(r)))) or 1e-6
            gp, _, _ = _gp_mean(t, r, w0, sig, st.gp_rho_min)
            dec.baseline = dec.baseline + gp
        except Exception:  # noqa: BLE001
            pass
    return dec
