"""Fenomenologické modely svetelných kriviek zákrytových dvojhviezd.

Namiesto desiatok harmonických (Fourier) popisuje krivku niekoľko parametrov s fyzikálnym významom:
hĺbka, šírka a tvar každého minima, fáza sekundárneho minima, mimozákrytové zmeny.

Profily minima (φ = vzdialenosť od stredu minima vo fáze):
  * Mikulášek (2015, A&A 584, A8, rov. 13):
        ψ(φ) = (1 + C·φ²/D²) · {1 − {1 − exp[1 − cosh(φ/D)]}^Γ}
    D = šírka, Γ = špicatosť (kurtóza), C = korekcia tvaru.
  * NAV – Andronov (2012, Astrophysics 55, 536):
        V(z) = (1 − |z|^β)^{3/2} pre |z| < 1, inak 0;  z = φ / w   (w = polšírka zákrytu)

Celý model (magnitúdy, s = +1; tok s = −1):
    y(t) = m0 + s·[A1·ψ1(φ1) + A2·ψ2(φ2)] + Σ_k a_k cos(2πkϑ) + Σ_k b_k sin(2πkϑ)
    ϑ = (t − T0)/P,  φ1 = ϑ − round(ϑ),  φ2 = (ϑ − φ_II) − round(ϑ − φ_II)
Kosínusové členy = elipsoidálny efekt a odraz, sínusové = O'Connellov efekt (Mikulášek 2015, rov. 15).
Sekundárne minimum má voľnú fázu φ_II (excentrická dráha) a vlastnú šírku.

Fit: nelineárne najmenšie štvorce; lineárne parametre (m0, A1, A2, a_k, b_k) sa v každom kroku
počítajú presne (variable projection), potom spoločný fit všetkých parametrov dá kovariančnú maticu
(škálovanú rezíduami) → chyby P, T0, φ_II, hĺbok a šírok.

Časy jednotlivých miním: tvar sa podrží pevný a pre každý zákryt pokrytý dátami sa fituje
len časový posun (a lokálna hladina) – podobne ako Mikulášek et al. (virtuálne minimá).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..i18n import tr as _tr

import numpy as np
from scipy.optimize import least_squares

from .period import cov_from_jac, fourier_fit
from .stats import huber_weights

PROFILES = {
    "mik": ("Mikulášek (2015)", "Mikulášek (2015)"),
    "nav": ("NAV – Andronov (2012)", "NAV – Andronov (2012)"),
}


# ------------------------------------------------------------------ profily
def psi_mik(phi, D, G, C=0.0):
    x = np.abs(phi) / D
    core = 1.0 - (1.0 - np.exp(1.0 - np.cosh(np.minimum(x, 50.0)))) ** G
    return (1.0 + C * x * x) * core


def psi_nav(phi, w, beta, C=0.0):
    z = np.abs(phi) / w
    out = np.zeros_like(z)
    m = z < 1.0
    out[m] = (1.0 - z[m] ** beta) ** 1.5
    return out


def profile(kind):
    return psi_mik if kind == "mik" else psi_nav


def half_width(kind, D, G, C=0.0):
    """Polšírka v polovici hĺbky (vo fáze), numericky."""
    f = profile(kind)
    x = np.linspace(0, 6 * D if kind == "mik" else D, 4000)
    p = f(x, D, G, C)
    p0 = p[0] if p[0] != 0 else 1.0
    i = np.argmax(p / p0 < 0.5)
    return float(x[i]) if i > 0 else float("nan")


def eclipse_halfwidth_total(kind, D, G, C=0.0, frac=0.01):
    """Polšírka, kde profil klesne na frac hĺbky (≈ trvanie zákrytu / 2)."""
    f = profile(kind)
    x = np.linspace(0, 10 * D if kind == "mik" else D, 8000)
    p = f(x, D, G, C)
    i = np.argmax(p / max(p[0], 1e-30) < frac)
    return float(x[i]) if i > 0 else float(x[-1])


# ------------------------------------------------------------------ výsledok
@dataclass
class EBFit:
    kind: str                      # 'mik' | 'nav'
    sign: float                    # +1 mag, −1 tok
    names: list                    # mená všetkých parametrov
    values: np.ndarray
    errors: np.ndarray
    n_cos: int
    n_sin: int
    t_ref: float
    rms: float
    n: int
    bic: float
    n_par: int
    chi2_red: Optional[float] = None
    n_down: int = 0
    fourier_compare: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)

    def p(self, name):
        return float(self.values[self.names.index(name)])

    def err(self, name):
        return float(self.errors[self.names.index(name)])

    @property
    def period(self):
        return self.p("P")

    @property
    def t0(self):
        return self.t_ref + self.p("T0")

    def model(self, t):
        return _eval(self.kind, self.sign, self.n_cos, self.n_sin, self.names, self.values,
                     np.asarray(t, float) - self.t_ref)

    def model_with(self, t, P=None, T0=None):
        """Model s inou periódou / epochou (tvar a hĺbky ostávajú) – pre posuvník periódy."""
        if P is None and T0 is None:
            return self.model(t)
        d = dict(zip(self.names, self.values))
        if P is not None:
            d["P"] = P
        if T0 is not None:
            d["T0"] = T0 - self.t_ref
        return _eval(self.kind, self.sign, self.n_cos, self.n_sin, list(d), np.array(list(d.values())),
                     np.asarray(t, float) - self.t_ref)

    def components(self, t):
        """(mimozákrytová časť, primárne, sekundárne) – na kreslenie."""
        tau = np.asarray(t, float) - self.t_ref
        d = dict(zip(self.names, self.values))
        th = (tau - d["T0"]) / d["P"]
        f = profile(self.kind)
        p1 = d["A1"] * f(_wrap(th), d["D1"], d["G1"], d.get("C1", 0.0))
        p2 = d["A2"] * f(_wrap(th - d["phII"]), d["D2"], d["G2"], d.get("C2", 0.0))
        out = d["m0"] + sum(d[f"a{k}"] * np.cos(2 * np.pi * k * th) for k in range(1, self.n_cos + 1)) \
            + sum(d[f"b{k}"] * np.sin(2 * np.pi * k * th) for k in range(1, self.n_sin + 1))
        return out, self.sign * p1, self.sign * p2

    def summary(self):
        d = dict(zip(self.names, self.values)); s = dict(zip(self.names, self.errors))
        hw1 = half_width(self.kind, d["D1"], d["G1"], d.get("C1", 0.0))
        hw2 = half_width(self.kind, d["D2"], d["G2"], d.get("C2", 0.0))
        tot1 = eclipse_halfwidth_total(self.kind, d["D1"], d["G1"], d.get("C1", 0.0))
        tot2 = eclipse_halfwidth_total(self.kind, d["D2"], d["G2"], d.get("C2", 0.0))
        return {
            "P": d["P"], "sP": s["P"], "T0": self.t0, "sT0": s["T0"],
            "phII": d["phII"], "sphII": s["phII"], "TII": self.t0 + d["phII"] * d["P"],
            "A1": d["A1"], "sA1": s["A1"], "A2": d["A2"], "sA2": s["A2"],
            "D1": d["D1"], "sD1": s["D1"], "D2": d["D2"], "sD2": s["D2"],
            "G1": d["G1"], "sG1": s["G1"], "G2": d["G2"], "sG2": s["G2"],
            "fwhm1": 2 * hw1, "fwhm2": 2 * hw2,
            "dur1_h": 2 * tot1 * d["P"] * 24, "dur2_h": 2 * tot2 * d["P"] * 24,
            "m0": d["m0"], "rms": self.rms, "n": self.n, "n_par": self.n_par, "bic": self.bic,
            "ecosw": np.pi / 2 * (d["phII"] - 0.5),
        }


def _wrap(x):
    return x - np.round(x)


def _lin_columns(kind, sign, n_cos, n_sin, d, tau):
    th = (tau - d["T0"]) / d["P"]
    f = profile(kind)
    cols = [np.ones_like(tau),
            sign * f(_wrap(th), d["D1"], d["G1"], d.get("C1", 0.0)),
            sign * f(_wrap(th - d["phII"] - d.get("_dphi", 0.0)), d["D2"], d["G2"], d.get("C2", 0.0))]
    names = ["m0", "A1", "A2"]
    for k in range(1, n_cos + 1):
        cols.append(np.cos(2 * np.pi * k * th)); names.append(f"a{k}")
    for k in range(1, n_sin + 1):
        cols.append(np.sin(2 * np.pi * k * th)); names.append(f"b{k}")
    return np.column_stack(cols), names


def _eval_d(fr, t, dphi):
    """Model EBFit s posunom fázy sekundárneho minima dphi (pole pre každý bod)."""
    d = dict(zip(fr.names, fr.values)); d["_dphi"] = dphi
    X, ln = _lin_columns(fr.kind, fr.sign, fr.n_cos, fr.n_sin, d, np.asarray(t, float) - fr.t_ref)
    return X @ np.array([d[n] for n in ln])


def _eval(kind, sign, n_cos, n_sin, names, values, tau):
    d = dict(zip(names, values))
    X, ln = _lin_columns(kind, sign, n_cos, n_sin, d, tau)
    return X @ np.array([d[n] for n in ln])


# ------------------------------------------------------------------ počiatočné odhady
def initial_guess(t, y, e, P, T0, kind="mag", nharm=20):
    """Odhad z Fourierovho modelu: fáza a hĺbka sekundárneho minima, polšírky miním."""
    sign = 1.0 if kind == "mag" else -1.0
    k = int(min(nharm, max(4, len(t) // 20)))
    model, _ = fourier_fit(t, y, e, P, k)
    ph = np.linspace(0, 1, 4001)[:-1]
    m = sign * model(T0 + ph * P)          # väčšie = slabšie (v zákryte)
    i1 = int(np.argmax(m))
    ph1 = ph[i1]
    # sekundárne minimum: najväčšie m mimo okolia primárneho
    dist = np.abs(_wrap(ph - ph1))
    mask = dist > 0.08
    i2 = int(np.argmax(np.where(mask, m, -np.inf)))
    phII = float(np.mod(ph[i2] - ph1, 1.0))
    base = float(np.percentile(m, 30))
    out = {}
    for name, ic in (("1", i1), ("2", i2)):
        depth = m[ic] - base
        level = base + 0.5 * depth
        j = 0
        while j < len(ph) // 4 and m[(ic + j) % len(ph)] > level:
            j += 1
        jl = 0
        while jl < len(ph) // 4 and m[(ic - jl) % len(ph)] > level:
            jl += 1
        hw = max(0.5 * (j + jl) / len(ph), 0.003)
        out["A" + name] = max(depth, 1e-4)
        out["hw" + name] = hw
    return {"T0_shift": ph1 * P, "phII": phII, **out}


# ------------------------------------------------------------------ fit
def fit(t, y, e=None, P=1.0, T0=0.0, kind="mag", profile_kind="mik", n_cos=2, n_sin=1,
        free_period=True, same_shape=False, use_c=False, ecc=True, robust=True, cb=None, fast=False, dphi=None,
        phII0=None):
    """Fit fenomenologického modelu. Vracia EBFit.
    fast – rýchly odhad (menej iterácií, bez záverečného spoločného fitu a kovariancie): kandidáti v rozklade.
    same_shape – obe minimá rovnaká šírka a tvar; ecc=False drží φ_II = 0.5; use_c – parameter C;
    robust – po prvom fite potlačí odľahlé body (Huberove váhy, prah 3σ z MAD) a fituje znova.
    dphi – posun fázy sekundárneho minima pre každý bod (stáčanie apsíd po sektoroch, rozklad);
    phII0 – štartovacia fáza sekundárneho minima (inak odhad z Fourierovho modelu)."""
    kw = dict(P=P, T0=T0, kind=kind, profile_kind=profile_kind, n_cos=n_cos, n_sin=n_sin,
              free_period=free_period, same_shape=same_shape, use_c=use_c, ecc=ecc, fast=fast, dphi=dphi,
              phII0=phII0)
    fr = _fit_once(t, y, e, cb=None if robust else cb, **kw)
    if not robust:
        return fr
    t = np.asarray(t, float); y = np.asarray(y, float)
    for it in range(2):
        r = y - (fr.model(t) if dphi is None else _eval_d(fr, t, dphi))
        if not 1.4826 * np.median(np.abs(r - np.median(r))) > 0:
            break
        hw = huber_weights(r, 3.0)
        kw.update(P=fr.period, T0=fr.t0)
        fr2 = _fit_once(t, y, e, extra_w=np.sqrt(hw), cb=cb if it == 1 else None, **kw)
        fr2.n_down = int(np.sum(hw < 0.999))
        fr = fr2
    return fr


def _fit_once(t, y, e=None, P=1.0, T0=0.0, kind="mag", profile_kind="mik", n_cos=2, n_sin=1,
              free_period=True, same_shape=False, use_c=False, ecc=True, extra_w=None, cb=None, fast=False,
              dphi=None, phII0=None):
    t = np.asarray(t, float); y = np.asarray(y, float)
    e = None if e is None else np.asarray(e, float)
    if len(t) < 30:
        raise ValueError(_tr("e_few_points", n=len(t), m=30))
    w = None if e is None else 1.0 / e
    if extra_w is not None:
        w = extra_w if w is None else w * extra_w
    sign = 1.0 if kind == "mag" else -1.0
    t_ref = float(np.round(T0, 4))
    tau = t - t_ref
    g = initial_guess(t, y, e, P, T0, kind)
    T0r = g["T0_shift"]
    # z polšírky na D (Mikulášek, Γ=1: polovičná hĺbka pri φ/D = arccosh(1+ln2) ≈ 1.1324)
    if profile_kind == "mik":
        D1, D2 = g["hw1"] / 1.1324, g["hw2"] / 1.1324; G0 = 1.0
    else:
        # NAV, β = 1.5: polovica pri z = (1 − 0.5^(2/3))^(1/β)
        zh = (1 - 0.5 ** (2 / 3)) ** (1 / 1.5)
        D1, D2 = g["hw1"] / zh, g["hw2"] / zh; G0 = 1.5
    phII = (g["phII"] if phII0 is None else float(phII0)) if ecc else 0.5

    free = ["T0"] + (["P"] if free_period else []) + (["phII"] if ecc else []) + ["D1", "G1"]
    if use_c:
        free.append("C1")
    if not same_shape:
        free += ["D2", "G2"] + (["C2"] if use_c else [])
    fixed = {"T0": T0r, "P": P, "phII": phII, "D1": D1, "G1": G0, "C1": 0.0, "D2": D2, "G2": G0, "C2": 0.0}
    lo = {"T0": T0r - 0.1 * P, "P": P * (1 - 0.01), "phII": 0.02, "D1": 1e-4, "G1": 0.05, "C1": -5,
          "D2": 1e-4, "G2": 0.05, "C2": -5}
    hi = {"T0": T0r + 0.1 * P, "P": P * (1 + 0.01), "phII": 0.98, "D1": 0.3, "G1": 20, "C1": 5,
          "D2": 0.3, "G2": 20, "C2": 5}
    if profile_kind == "nav":
        hi["D1"] = hi["D2"] = 0.5

    def full(p):
        d = dict(fixed)
        if dphi is not None:
            d["_dphi"] = dphi
        d.update(zip(free, p))
        if same_shape:
            d["D2"], d["G2"], d["C2"] = d["D1"], d["G1"], d["C1"]
        return d

    def vp_resid(p):
        d = full(p)
        X, _ = _lin_columns(profile_kind, sign, n_cos, n_sin, d, tau)
        if w is not None:
            c, *_ = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)
            return (X @ c - y) * w
        c, *_ = np.linalg.lstsq(X, y, rcond=None)
        return X @ c - y

    p0 = np.array([fixed[n] for n in free])
    lb = np.array([lo[n] for n in free]); ub = np.array([hi[n] for n in free])
    p0 = np.clip(p0, lb + 1e-12, ub - 1e-12)
    # krok 1: bez periódy (stabilnejšie), krok 2: všetko
    if free_period:
        idx = [i for i, n in enumerate(free) if n != "P"]

        def r1(q):
            pp = p0.copy(); pp[idx] = q
            return vp_resid(pp)
        s1 = least_squares(r1, p0[idx], bounds=(lb[idx], ub[idx]), x_scale="jac", max_nfev=60 if fast else 400,
                           **({"xtol": 1e-6, "ftol": 1e-6} if fast else {}))
        p0[idx] = s1.x
        if cb:
            cb(0.3)
    sol = least_squares(vp_resid, p0, bounds=(lb, ub), x_scale="jac", max_nfev=80 if fast else 800,
                        **({"xtol": 1e-7, "ftol": 1e-7} if fast else {}))
    if cb:
        cb(0.7)
    d = full(sol.x)
    X, lin_names = _lin_columns(profile_kind, sign, n_cos, n_sin, d, tau)
    if w is not None:
        c, *_ = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)
    else:
        c, *_ = np.linalg.lstsq(X, y, rcond=None)
    d.update(zip(lin_names, c))
    # ak sú minimá prehodené (sekundárne hlbšie), prehoď
    notes = []
    if d["A2"] > d["A1"] * 1.0001 and dphi is None:
        notes.append("swap")
        t0n = d["T0"] + d["phII"] * d["P"]
        d["T0"], d["phII"] = t0n, 1.0 - d["phII"]
        for a, b in (("A1", "A2"), ("D1", "D2"), ("G1", "G2"), ("C1", "C2")):
            d[a], d[b] = d[b], d[a]
        # lineárne členy sa posunom T0 zmenia – prepočítať
        X, lin_names = _lin_columns(profile_kind, sign, n_cos, n_sin, d, tau)
        c, *_ = np.linalg.lstsq(X if w is None else X * w[:, None], y if w is None else y * w, rcond=None)
        d.update(zip(lin_names, c))

    # spoločný fit všetkých parametrov → kovariancia
    all_free = [n for n in free] + lin_names
    if same_shape:
        pass
    pf = np.array([d[n] for n in all_free])

    def full_resid(p):
        dd = dict(d); dd.update(zip(all_free, p))
        if same_shape:
            dd["D2"], dd["G2"], dd["C2"] = dd["D1"], dd["G1"], dd["C1"]
        Xx, ln = _lin_columns(profile_kind, sign, n_cos, n_sin, dd, tau)
        r = Xx @ np.array([dd[n] for n in ln]) - y
        return r * w if w is not None else r
    if fast:
        J = None
    else:
        sol2 = least_squares(full_resid, pf, method="lm", x_scale="jac", max_nfev=50 * len(pf))
        if np.all(np.isfinite(sol2.x)) and np.sum(sol2.fun ** 2) <= np.sum(full_resid(pf) ** 2) * (1 + 1e-9):
            pf = sol2.x
        J = sol2.jac
    d.update(zip(all_free, pf))
    if same_shape:
        d["D2"], d["G2"], d["C2"] = d["D1"], d["G1"], d["C1"]
    names = ["T0", "P", "phII", "D1", "G1", "C1", "D2", "G2", "C2"] + lin_names
    values = np.array([d[n] for n in names])
    Xr, lnr = _lin_columns(profile_kind, sign, n_cos, n_sin, d, tau)
    res = y - Xr @ np.array([d[n_] for n_ in lnr])
    n = len(y); npar = len(all_free)
    dof = max(n - npar, 1)
    rr = res * w if w is not None else res
    s2 = float(np.sum(rr ** 2) / dof)
    errs = {nm: 0.0 for nm in names}
    try:
        if J is not None:
            cov = cov_from_jac(J, s2)
            for i, nm in enumerate(all_free):
                errs[nm] = float(np.sqrt(max(cov[i, i], 0.0)))
    except np.linalg.LinAlgError:
        pass
    if same_shape:
        for a, b in (("D2", "D1"), ("G2", "G1"), ("C2", "C1")):
            errs[a] = errs[b]
    if d.get("A1", 0.0) < 0 or d.get("A2", 0.0) < 0:
        notes.append("neg_depth")    # nefyzikálne: model nesedí (napr. vynútené φII = 0.5 pri excentrickej dráhe)
    rms = float(np.sqrt(np.mean(res ** 2)))
    bic = float(n * np.log(np.sum(res ** 2) / n) + npar * np.log(n))
    chi2r = None if e is None else float(np.sum((res / e) ** 2) / dof)
    fr = EBFit(kind=profile_kind, sign=sign, names=names, values=values,
               errors=np.array([errs[nm] for nm in names]), n_cos=n_cos, n_sin=n_sin, t_ref=t_ref,
               rms=rms, n=n, bic=bic, n_par=npar, chi2_red=chi2r, notes=notes)
    if cb:
        cb(1.0)
    return fr


def compare_fourier(t, y, e, fr, kmax=60):
    """Koľko harmonických potrebuje Fourier na rovnaké rms a aké má BIC pri najlepšom k."""
    n = len(t); best = None; need = None
    for k in range(2, kmax + 1):
        if n < 2 * k + 5:
            break
        model, _ = fourier_fit(t, y, e, fr.period, k)
        r = y - model(t)
        rms = float(np.sqrt(np.mean(r ** 2)))
        bic = float(n * np.log(np.sum(r ** 2) / n) + (2 * k + 2) * np.log(n))
        if best is None or bic < best[1]:
            best = (k, bic, rms)
        if need is None and rms <= fr.rms:
            need = (k, rms, bic)
    return {"best_k": best[0] if best else None, "best_bic": best[1] if best else None,
            "best_rms": best[2] if best else None,
            "k_same_rms": need[0] if need else None, "n_par_same": (2 * need[0] + 2) if need else None}


# ------------------------------------------------------------------ jednotlivé minimá
@dataclass
class Minimum:
    epoch: float          # E (celé pre primárne, +φ_II pre sekundárne)
    kind: str             # 'p' | 's'
    time: float
    sigma: float
    oc: float             # O − C [d] voči lineárnej efemeríde modelu
    n: int
    rms: float


def _bisector_offset(fr: EBFit, tc, half):
    """Posun stredu zákrytu šablóny (medián bisektorov na 30–90 % hĺbky) voči jej predpovedanému stredu tc.
    Pri symetrickom profile 0; pri asymetrickom (C≠0) zodpovedá meraniu metódou KvW/bisektora."""
    g = np.linspace(-half, half, 4001)
    prof = fr.model(tc + g) * fr.sign
    if not np.all(np.isfinite(prof)):
        return 0.0
    j = int(np.argmax(prof))
    base = 0.5 * (prof[0] + prof[-1])
    if prof[j] - base <= 0:
        return 0.0
    bs = []
    for frac in np.linspace(0.3, 0.9, 13):
        lvl = base + frac * (prof[j] - base)
        L = g[:j][prof[:j] < lvl]; R = g[j:][prof[j:] < lvl]
        if len(L) and len(R):
            bs.append(0.5 * (L.max() + R.min()))
    off = float(np.median(bs)) if bs else 0.0
    return off if abs(off) < 0.25 * half else 0.0


def minima_times(t, y, e, fr: EBFit, min_points=12, coverage=0.6):
    """Časy jednotlivých miním: tvar modelu pevný, fit posunu dt a lokálnej hladiny pre každý zákryt.
    Zákryt sa berie, ak má aspoň min_points bodov v ±trvanie a body na oboch stranách stredu."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    P, T0 = fr.period, fr.t0
    s = fr.summary()
    out = []
    for typ, ph0, half in (("p", 0.0, s["dur1_h"] / 48.0 / P), ("s", s["phII"], s["dur2_h"] / 48.0 / P)):
        half = max(half, 0.01)
        off = _bisector_offset(fr, T0 + ph0 * P, half * P)
        E_all = np.round((t - T0) / P - ph0)
        for E in np.unique(E_all):
            tc = T0 + (E + ph0) * P
            m = np.abs(t - tc) < 1.2 * half * P
            if m.sum() < min_points:
                continue
            tt, yy = t[m], y[m]
            left = np.sum(tt < tc - 0.2 * half * P); right = np.sum(tt > tc + 0.2 * half * P)
            span = (tt.max() - tt.min()) / (2.4 * half * P)
            if left < 3 or right < 3 or span < coverage:
                continue
            # obe vetvy musia byť pokryté bez veľkej medzery (čiastočné minimum pri výpadku dát
            # dáva posunutý čas o minúty až desiatky minút)
            w_in = 0.6 * half * P                       # jadro zákrytu (vetvy okolo dna)
            inner = tt[np.abs(tt - tc) < w_in]
            if len(inner) < 6 or np.max(np.diff(np.r_[tc - w_in, inner, tc + w_in])) > 0.35 * half * P:
                continue
            ww = None if e is None else 1.0 / np.asarray(e, float)[m]

            def r(p):
                mod = fr.model(tt - p[0]) + p[1]
                rr = mod - yy
                return rr * ww if ww is not None else rr
            try:
                sol = least_squares(r, [0.0, 0.0], method="lm", x_scale=[P * 1e-3, 1e-3])
            except Exception:
                continue
            dof = max(len(tt) - 2, 1)
            s2 = float(np.sum(sol.fun ** 2) / dof)
            try:
                cov = cov_from_jac(sol.jac, s2)
                sig = float(np.sqrt(max(cov[0, 0], 0.0)))
            except np.linalg.LinAlgError:
                sig = float("nan")
            dt = float(sol.x[0])
            if abs(dt) > 0.5 * half * P:
                continue
            res = (fr.model(tt - dt) + sol.x[1]) - yy
            # čas = stred šablóny posunutý o dt + bisektor šablóny (asymetrický profil C≠0 by inak
            # posunul čas voči skutočnému minimu – pri Y Cyg sek. o ~0.5 min; zhodne s KvW/bisektorom)
            out.append(Minimum(epoch=float(E + ph0), kind=typ, time=tc + dt + off, sigma=sig, oc=dt + off, n=int(m.sum()),
                               rms=float(np.sqrt(np.mean(res ** 2)))))
    out.sort(key=lambda m: m.time)
    return out


def linear_ephemeris(minima, kind=None):
    """Vážená lineárna efemerída z miním: T = T0 + P·E. Vracia (T0, sT0, P, sP)."""
    ms = [m for m in minima if (kind is None or m.kind == kind) and np.isfinite(m.sigma) and m.sigma > 0]
    if len(ms) < 2:
        return None
    E = np.array([m.epoch for m in ms]); T = np.array([m.time for m in ms]); w = 1 / np.array([m.sigma for m in ms]) ** 2
    X = np.column_stack([np.ones_like(E), E])
    A = X.T @ (X * w[:, None]); b = X.T @ (w * T)
    c = np.linalg.solve(A, b)
    r = T - X @ c
    s2 = float(np.sum(w * r ** 2) / max(len(T) - 2, 1))
    cov = np.linalg.inv(A) * s2
    return float(c[0]), float(np.sqrt(cov[0, 0])), float(c[1]), float(np.sqrt(cov[1, 1]))
