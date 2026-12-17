"""O−C analýza časov miním: efemerídy, svetelný čas v trojnom systéme (LTTE) a apsidálny pohyb.

Modely (ľubovoľná kombinácia, sčítajú sa):
  * lineárna efemerída       T = T0 + P·E
  * kvadratická              + Q·E²            (dP/dE = 2Q,  dP/dt = 2Q/P)
  * LTTE – Irwin (1952)      + K·[(1 − e²)/(1 + e·cos ν)·sin(ν + ω) + e·sin ω]
        K = a12·sin i3 / c [d], ν = pravá anomália tretieho telesa v čase T, perióda P3, periastrum T3
  * apsidálny pohyb          priama poloha konjunkcie na excentrickej dráhe (presne, nie rad v e):
        stredná dĺžka L = M + ω rastie rovnomerne s periódou Ps, ω = ω0 + ω̇·E,
        primárne minimum pri pravej dĺžke λ = 90°, sekundárne pri 270° (i = 90°),
        T_j = T0 + Ps·[E + (j−1)/2] + (Pa/2π)·(M_j − ν_j),  Pa = Ps/(1 − ω̇/2π)
        Pre i < 90° sa minimum hľadá ako minimum projektovanej vzdialenosti (numericky).
        Zodpovedá Giménez & García-Pelayo (1983), ktorí to isté rozvíjajú do 5. rádu v e.

Fit: vážené nelineárne najmenšie štvorce, viac štartov (LTTE: perióda z periodogramu rezíduí,
mriežka e, ω; apsidálny pohyb: mriežka ω0), chyby z kovariancie (škálované χ²_red, ak > 1),
voliteľne bootstrap. Výber modelu: BIC a AICc.
"""
from __future__ import annotations

from ..i18n import tr as _tr

import re
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy.optimize import least_squares

C_AU_PER_DAY = 173.1446326846693      # rýchlosť svetla [AU/d]
DAYS_PER_YEAR = 365.25


# ------------------------------------------------------------------ dáta
@dataclass
class MinTime:
    time: float
    sigma: float = 0.0           # 0 = neznáma
    kind: str = "p"              # 'p' | 's'
    source: str = ""
    use: bool = True
    auto: bool = False           # vyradené automaticky (odľahlé), nie používateľom
    method: str = ""             # ako čas vznikol (night:kvw+mik…, eb-model, p+s, zo súboru); "" = neznáme

    def as_dict(self):
        d = {"t": self.time, "s": self.sigma, "k": self.kind, "src": self.source, "use": self.use}
        if self.auto:
            d["auto"] = True
        if self.method:
            d["m"] = self.method
        return d

    @staticmethod
    def from_dict(d):
        return MinTime(float(d["t"]), float(d.get("s", 0.0)), d.get("k", "p"), d.get("src", ""),
                       bool(d.get("use", True)), bool(d.get("auto", False)), str(d.get("m", "")))


_NUM = re.compile(r"[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?")


def parse_minima(text, source=""):
    """Čítanie zoznamu miním z textu. Riadok: čas [chyba] [typ].
    Čas: JD/HJD/BJD (2 4xx xxx.x), skrátený (4xxxx–6xxxx → +2 400 000) alebo MJD-like (+2 400 000.5 sa NEpridáva).
    Chyba: '±', '+-' alebo druhé malé číslo (< 0.1). Typ: p/s, I/II, 1/2, pri/sec, prim/sek, (p)/(s)."""
    out = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in "#;%!":
            continue
        line = line.replace("TminHJD=", " ").replace("±", " +- ")
        low = line.lower()
        kind = "p"
        if re.search(r"(^|[\s(,;])(s|ii|2|sec|sek|secondary|sekundar\w*)(\)|\s|,|;|$)", low):
            kind = "s"
        nums = []
        for m in _NUM.finditer(line):
            try:
                nums.append(float(m.group().replace(",", ".")))
            except ValueError:
                pass
        if not nums:
            continue
        t = nums[0]
        if 30000 < t < 90000:
            t += 2400000.0
        if t < 2.0e6:
            continue
        sig = 0.0
        if "+-" in line:
            after = line.split("+-", 1)[1]
            mm = _NUM.search(after)
            if mm:
                sig = abs(float(mm.group().replace(",", ".")))
        else:
            for v in nums[1:]:
                if 0 < abs(v) < 0.1:
                    sig = abs(v); break
        # typ zadaný číslom 1/2 ako posledné samostatné číslo
        if re.search(r"(\s|,|;)2\s*$", line):
            kind = "s"
        out.append(MinTime(t, sig, kind, source))
    return out


def assign_epochs(mins, T0, P, phII=0.5):
    """Číslo cyklu n (celé) pre každé minimum podľa typu a nominálna epocha E = n (p) alebo n + φII (s)."""
    t = np.array([m.time for m in mins])
    s = np.array([m.kind == "s" for m in mins])
    n = np.where(s, np.round((t - T0) / P - phII), np.round((t - T0) / P))
    E = n + np.where(s, phII, 0.0)
    return n, E


def n_groups(mins, gap=30.0):
    """Počet skupín miním oddelených medzerou > gap dní (napr. sektory TESS, sezóny)."""
    t = np.sort([m.time for m in mins if getattr(m, "use", True)])
    return int(1 + np.sum(np.diff(t) > gap)) if len(t) else 0


def align_t0(mins, T0, P, tol=0.1):
    """Kontrola, či T0 efemeridy sedí s primárnymi minimami. Ak primárne minimá ležia v priemere ďalej než
    tol fázy od 0 (typicky T0 zo sekundárneho minima, keď model zákrytov prehodil minimá), vráti posunuté T0
    tak, aby primárne minimá boli vo fáze 0; inak None. Kruhový priemer fázy (odolný voči prechodu 0/1)."""
    if not P or P <= 0:
        return None
    tp = np.array([m.time for m in mins if m.kind == "p" and getattr(m, "use", True)])
    if len(tp) < 2:
        return None
    ang = 2 * np.pi * ((tp - T0) / P)
    c, s_ = np.mean(np.cos(ang)), np.mean(np.sin(ang))
    if np.hypot(c, s_) < 0.5:                  # fázy primárnych miním rozhádzané – nerozhodovať
        return None
    ph = np.arctan2(s_, c) / (2 * np.pi)       # −0.5 … 0.5
    if abs(ph) < tol:
        return None
    return float(T0 + ph * P)


def guess_kinds(mins, T0, P, phII=0.5):
    """Typ miním podľa fázy (bližšie k 0 → p, k φII → s)."""
    for m in mins:
        ph = ((m.time - T0) / P) % 1.0
        d0 = min(ph, 1 - ph); d2 = abs(ph - phII)
        m.kind = "s" if d2 < d0 else "p"


# ------------------------------------------------------------------ Kepler
def kepler_E(M, e, it=30):
    M = np.mod(M, 2 * np.pi)
    E = np.where(e < 0.8, M, np.pi * np.ones_like(M))
    for _ in range(it):
        f = E - e * np.sin(E) - M
        E = E - f / (1 - e * np.cos(E))
    return E


def true_anomaly(M, e):
    E = kepler_E(M, e)
    return 2 * np.arctan2(np.sqrt(1 + e) * np.sin(E / 2), np.sqrt(1 - e) * np.cos(E / 2))


def mean_anomaly_from_true(nu, e):
    E = 2 * np.arctan2(np.sqrt(1 - e) * np.sin(nu / 2), np.sqrt(1 + e) * np.cos(nu / 2))
    return E - e * np.sin(E)


def ltte(t, P3, T3, e3, w3, K):
    """Irwin (1952): oneskorenie [d] v čase t."""
    M = 2 * np.pi * (np.asarray(t, float) - T3) / P3
    nu = true_anomaly(M, e3)
    return K * ((1 - e3 ** 2) / (1 + e3 * np.cos(nu)) * np.sin(nu + w3) + e3 * np.sin(w3))


def _wrapang(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def apsidal_offset(n, kind_s, Ps, e, w0, wdot, incl_deg=90.0):
    """Posun minima voči T0 + Ps·(n + j/2) [d] pri excentrickej dráhe s apsidálnym pohybom.
    n – číslo cyklu, kind_s – True pre sekundárne, wdot – rad/cyklus."""
    n = np.asarray(n, float); s = np.asarray(kind_s, bool)
    w = w0 + wdot * (n + 0.5 * s)
    lam = np.where(s, 1.5 * np.pi, 0.5 * np.pi)
    nu = lam - w
    if incl_deg < 89.999:
        # minimum projektovanej vzdialenosti: ρ² ∝ [1 − sin²(ν+ω)·sin²i] / (1 + e·cos ν)²
        si2 = np.sin(np.radians(incl_deg)) ** 2

        def g(v):
            return (1 - np.sin(v + w) ** 2 * si2) / (1 + e * np.cos(v)) ** 2
        h = 1e-4
        for _ in range(8):
            g0, gp, gm = g(nu), g(nu + h), g(nu - h)
            d1 = (gp - gm) / (2 * h); d2 = (gp - 2 * g0 + gm) / h ** 2
            step = np.where(d2 > 0, d1 / np.where(d2 > 0, d2, 1), 0.0)
            nu = nu - np.clip(step, -0.2, 0.2)
    M = mean_anomaly_from_true(nu, e)
    Pa = Ps / (1 - wdot / (2 * np.pi))
    return (Pa / (2 * np.pi)) * _wrapang(M - nu)


# ------------------------------------------------------------------ model
@dataclass
class OCModel:
    quad: bool = False
    ltte: bool = False
    apsidal: bool = False
    incl: float = 90.0
    phII: float = 0.5            # fáza sekundárneho minima (bez apsidálneho modelu pevná; fit ju nastaví)

    def sec_phase(self):
        """Fáza sekundárnych miním v lineárnom člene: φII; s apsidálnym modelom 0.5 (posun nesie apsidal_offset)."""
        return 0.5 if self.apsidal else float(self.phII)

    def names(self):
        n = ["T0", "P"]
        if self.quad:
            n.append("Q")
        if self.ltte:
            n += ["P3", "T3", "sqe3cos", "sqe3sin", "K"]
        if self.apsidal:
            n += ["sqecos", "sqesin", "wdot"]
        return n


def evaluate(model: OCModel, p: dict, n, s, t_lin):
    """Model času minima pre cykly n, typy s (True = sek.), t_lin = približné časy (pre LTTE)."""
    n = np.asarray(n, float); s = np.asarray(s, bool)
    E = n + model.sec_phase() * s
    T = p["T0"] + p["P"] * E
    if model.quad:
        T = T + p["Q"] * E ** 2
    if model.apsidal:
        e = p["sqecos"] ** 2 + p["sqesin"] ** 2
        w0 = np.arctan2(p["sqesin"], p["sqecos"])
        T = T + apsidal_offset(n, s, p["P"], min(e, 0.95), w0, p["wdot"], model.incl)
    if model.ltte:
        e3 = p["sqe3cos"] ** 2 + p["sqe3sin"] ** 2
        w3 = np.arctan2(p["sqe3sin"], p["sqe3cos"])
        T = T + ltte(t_lin, p["P3"], p["T3"], min(e3, 0.95), w3, p["K"])
    return T


@dataclass
class OCFit:
    model: OCModel
    names: list
    values: np.ndarray
    errors: np.ndarray
    n: int
    rms: float
    chi2_red: float
    bic: float
    aicc: float
    sigma_known: bool
    residuals: np.ndarray = field(default_factory=lambda: np.zeros(0))
    notes: list = field(default_factory=list)
    cov: Optional[np.ndarray] = None          # kovariancia parametrov (pre chyby predpovedí)

    def p(self):
        return dict(zip(self.names, self.values))

    def derived(self, m12=2.0):
        """Odvodené veličiny s chybami (lineárne šírenie cez Monte Carlo z kovariancie)."""
        d = self.p(); out = {}
        out["T0"], out["P"] = d["T0"], d["P"]
        if self.model.quad:
            out["Q"] = d["Q"]; out["dPdt_d_per_yr"] = 2 * d["Q"] / d["P"] * DAYS_PER_YEAR
        if self.model.ltte:
            e3 = d["sqe3cos"] ** 2 + d["sqe3sin"] ** 2
            w3 = np.degrees(np.arctan2(d["sqe3sin"], d["sqe3cos"])) % 360
            K = d["K"]
            a12 = abs(K) * C_AU_PER_DAY
            P3y = d["P3"] / DAYS_PER_YEAR
            fm = a12 ** 3 / P3y ** 2
            out.update(P3=d["P3"], P3_yr=P3y, T3=d["T3"], e3=e3, w3_deg=w3, K=K,
                       amp_oc=abs(K) * np.sqrt(max(1 - e3 ** 2 * np.cos(np.radians(w3)) ** 2, 0.0)),
                       a12sini_AU=a12, f_m=fm, m3_min=min_third_mass(fm, m12))
        if self.model.apsidal:
            e = d["sqecos"] ** 2 + d["sqesin"] ** 2
            w0 = np.degrees(np.arctan2(d["sqesin"], d["sqecos"])) % 360
            wd = np.degrees(d["wdot"])
            Pa = d["P"] / (1 - d["wdot"] / (2 * np.pi))
            # wdot je na siderický (zákrytový) cyklus → U = 360°·Ps/ω̇ (Giménez & Garcia-Pelayo 1983)
            U = 360.0 * d["P"] / wd / DAYS_PER_YEAR if wd != 0 else np.inf
            out.update(e=e, w0_deg=w0, wdot_deg_cyc=wd, Pa=Pa, U_yr=U)
        return out


def min_third_mass(fm, m12):
    """Minimálna hmotnosť 3. telesa (sin i = 1): m3³ / (m12 + m3)² = f(m)."""
    if not (fm > 0):
        return float("nan")
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if mid ** 3 / (m12 + mid) ** 2 > fm:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _prepare(mins, T0, P, phII):
    use = [m for m in mins if m.use]
    t = np.array([m.time for m in use]); s = np.array([m.kind == "s" for m in use])
    n, E = assign_epochs(use, T0, P, phII)
    sig = np.array([m.sigma for m in use], float)
    known = sig > 0
    sigma_known = bool(known.all())
    if not known.all():
        fill = np.median(sig[known]) if known.any() else 1.0
        sig = np.where(known, sig, fill)
    return use, t, s, n, E, sig, sigma_known


def fit(mins, T0, P, model: OCModel, phII=0.5, starts=None, cb=None, extra=None):
    """Fit O−C. Vracia OCFit. starts – voliteľný zoznam počiatočných dict hodnôt (namiesto mriežky);
    extra – štarty pridané k automatickej mriežke (napr. riešenie predchádzajúceho fitu)."""
    from dataclasses import replace
    model = replace(model, phII=float(phII))      # sekundárne minimá na φII (excentrická dráha)
    use, t, s, n, E, sig, known = _prepare(mins, T0, P, phII)
    if len(t) < 3:
        raise ValueError(_tr("e_oc_min3"))
    names = model.names()
    w = 1.0 / sig
    if not known:
        w = np.ones_like(w)                # bez chýb: rovnaké váhy, mierka z rezíduí

    # lineárny štart (+ kvadratický)
    Ex = n + model.sec_phase() * s
    cols = [np.ones_like(n), Ex] + ([Ex ** 2] if model.quad else [])
    X = np.column_stack(cols)
    c, *_ = np.linalg.lstsq(X * w[:, None], t * w, rcond=None)
    base = {"T0": c[0], "P": c[1]}
    if model.quad:
        base["Q"] = c[2]
    res0 = t - X @ c
    tspan = t.max() - t.min()

    cand = []
    if starts:
        cand = [dict(base, **st) for st in starts]
    else:
        ltte_st = [{}]
        if model.ltte:
            P3s = _ltte_period_guesses(t, res0, w, tspan)
            amp = 0.5 * (np.percentile(res0, 95) - np.percentile(res0, 5))
            ltte_st = []
            for P3 in P3s:
                for e3 in (0.05, 0.4):
                    for w3 in (0.0, np.pi / 2, np.pi, 1.5 * np.pi):
                        for ph in (0.0, 0.5):
                            ltte_st.append({"P3": P3, "T3": t.min() + ph * P3, "sqe3cos": np.sqrt(e3) * np.cos(w3),
                                            "sqe3sin": np.sqrt(e3) * np.sin(w3), "K": max(amp, 1e-5)})
        aps_st = [{}]
        if model.apsidal and model.ltte:
            # najprv samotný apsidálny pohyb, jeho riešenie je štartom pre kombinovaný fit
            fa = fit(mins, T0, P, OCModel(quad=model.quad, apsidal=True, incl=model.incl), phII)
            pa = fa.p()
            aps_st = [{k: pa[k] for k in ("sqecos", "sqesin", "wdot")}]
            for k in ("T0", "P", "Q"):
                if k in pa:
                    base[k] = pa[k]
        elif model.apsidal:
            # e·cos ω z posunu sekundárnych miním
            d2 = res0[s].mean() - res0[~s].mean() if s.any() and (~s).any() else 0.0
            ecw = np.pi * d2 / (2 * P)
            aps_st = []
            # hustejšia mriežka (v0.15): pri 8×3 štartoch Y Cyg (TESS) skončil fit v lokálnom minime
            # (U 54–61 r, χ²r 16) namiesto globálneho (U 47.8 r, χ²r 11)
            wds = [1e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2]
            if tspan > 0:
                wds.append(2 * np.pi * P / tspan)        # ~ jedna otočka za čas pozorovaní
            for w0 in np.linspace(0, 2 * np.pi, 12, endpoint=False):
                e1 = max(abs(ecw / np.cos(w0)) if abs(np.cos(w0)) > 0.2 else abs(ecw) + 0.02, 0.01)
                for e0 in sorted({min(e1, 0.6), 0.05, 0.2}):
                    for wd in wds:
                        aps_st.append({"sqecos": np.sqrt(e0) * np.cos(w0), "sqesin": np.sqrt(e0) * np.sin(w0),
                                       "wdot": wd})
        for a in ltte_st:
            for b in aps_st:
                cand.append(dict(base, **a, **b))
        if len(cand) > 400:                  # obmedzenie počtu štartov
            rng = np.random.default_rng(1)
            cand = [cand[i] for i in rng.choice(len(cand), 400, replace=False)]
        if extra:
            cand = [dict(base, **st) for st in extra] + cand

    lb = {"T0": -np.inf, "P": 0, "Q": -np.inf, "P3": max(tspan / 50, 2 * P), "T3": -np.inf, "sqe3cos": -0.97,
          "sqe3sin": -0.97, "K": 0.0, "sqecos": -0.97, "sqesin": -0.97, "wdot": 0.0}
    # ω̇ ≥ 0: stáčanie apsíd je vždy v smere obehu (GR aj klasické slapy). Bez toho má fit zrkadlové riešenie
    # (ω → −ω, ω̇ → −ω̇ dáva takmer rovnaké O−C, Y Cyg: U = −46.6 r)
    ub = {"T0": np.inf, "P": np.inf, "Q": np.inf, "P3": max(10 * tspan, 4 * P), "T3": np.inf, "sqe3cos": 0.97,
          "sqe3sin": 0.97, "K": 10.0, "sqecos": 0.97, "sqesin": 0.97, "wdot": 0.2}
    LB = np.array([lb[k] for k in names]); UB = np.array([ub[k] for k in names])

    def resid(x):
        d = dict(zip(names, x))
        return (evaluate(model, d, n, s, t) - t) * w

    H = {"T0": 1e-5 * P, "P": 1e-9 * P, "Q": 1e-13, "P3": None, "T3": None, "sqe3cos": 1e-5, "sqe3sin": 1e-5,
         "K": 1e-7, "sqecos": 1e-5, "sqesin": 1e-5, "wdot": 1e-8}

    def jac(x):
        d0 = dict(zip(names, x)); cols = []
        for k in names:
            h = H[k] if H[k] is not None else 1e-6 * d0.get("P3", 1.0)
            dp = dict(d0); dm = dict(d0); dp[k] += h; dm[k] -= h
            cols.append((evaluate(model, dp, n, s, t) - evaluate(model, dm, n, s, t)) / (2 * h) * w)
        return np.column_stack(cols)

    best = None
    for i, st in enumerate(cand):
        x0 = np.array([st[k] for k in names], float)
        eps = 1e-9 * np.maximum(1.0, np.abs(x0))
        x0 = np.minimum(np.maximum(x0, np.where(np.isfinite(LB), LB + eps, -np.inf)),
                        np.where(np.isfinite(UB), UB - eps, np.inf))
        try:
            sol = least_squares(resid, x0, jac=jac, bounds=(LB, UB), x_scale="jac", max_nfev=200 * len(x0))
        except Exception:
            continue
        cost = float(np.sum(sol.fun ** 2))
        if best is None or cost < best[0]:
            best = (cost, sol)
        if cb and i % 10 == 0:
            cb(0.9 * (i + 1) / len(cand))
    if best is None:
        raise RuntimeError("fit O−C nekonvergoval")
    sol = best[1]
    x = sol.x.copy()
    # model používa e = min(√e·cos ω² + √e·sin ω², 0.95) – pri e > 0.95 je rovnaký pre všetky väčšie e;
    # parametre sa preto zmenšia na hranicu, aby odvodené e nebolo nefyzikálne (≥ 1)
    for a, b in (("sqe3cos", "sqe3sin"), ("sqecos", "sqesin")):
        if a in names:
            ia, ib = names.index(a), names.index(b)
            e = x[ia] ** 2 + x[ib] ** 2
            if e > 0.95:
                k = np.sqrt(0.95 / e); x[ia] *= k; x[ib] *= k
    r = (evaluate(model, dict(zip(names, x)), n, s, t) - t)
    k = len(x); N = len(t); dof = max(N - k, 1)
    chi2 = float(np.sum((r * w) ** 2))
    chi2r = chi2 / dof
    scale = chi2r if (not known or chi2r > 1) else 1.0
    try:
        Jf = jac(x)
        cn = np.linalg.norm(Jf, axis=0); cn[cn == 0] = 1.0
        Js = Jf / cn                                   # normovanie stĺpcov (P vs P3 majú mierky 1e10)
        cov = np.linalg.pinv(Js.T @ Js, rcond=1e-12) / np.outer(cn, cn) * scale
        err = np.sqrt(np.clip(np.diag(cov), 0, None))
    except np.linalg.LinAlgError:
        err = np.full(k, np.nan); cov = None
    if known:
        lnL = chi2
    else:
        lnL = N * np.log(np.sum(r ** 2) / N)
    bic = float(lnL + k * np.log(N))
    aicc = float(lnL + 2 * k + (2 * k * (k + 1)) / max(N - k - 1, 1))
    notes = []
    if N < 2 * k:
        notes.append("few")
    if model.ltte and x[names.index("P3")] > tspan:
        notes.append("p3_long")
    if model.ltte and x[names.index("sqe3cos")] ** 2 + x[names.index("sqe3sin")] ** 2 >= 0.94:
        notes.append("e3_edge")      # S1 Cas z 4 epoch TESS: P3 = 1.7 r, e3 = 0.95 – nepodložené
    if cb:
        cb(1.0)
    return OCFit(model=model, names=names, values=x, errors=err, n=N, rms=float(np.sqrt(np.mean(r ** 2))),
                 chi2_red=chi2r, bic=bic, aicc=aicc, sigma_known=known, residuals=-r, notes=notes, cov=cov)


def _ltte_period_guesses(t, res, w, tspan, n=4):
    """Kandidáti periódy 3. telesa: maximá GLS v rezíduách O−C (perióda od tspan/20 do 3·tspan)."""
    from astropy.timeseries import LombScargle
    if len(t) < 6:
        return [tspan, 2 * tspan]
    fmin, fmax = 1 / (3 * tspan), 20 / tspan
    f = np.linspace(fmin, fmax, 4000)
    pw = LombScargle(t, res, 1 / w).power(f)
    idx = np.argsort(pw)[::-1]
    out = []
    for i in idx:
        P = 1 / f[i]
        if all(abs(P - q) / q > 0.15 for q in out):
            out.append(P)
        if len(out) >= n:
            break
    out.append(1.2 * tspan)
    return out


def spot_signature(mins, T0, P, phII=0.5, max_dE=1.0):
    """Test škvŕn (Tran a kol. 2013, ApJ 774, 81): pri migrujúcich škvrnách sú O−C primárnych
    a sekundárnych miním ANTIKORELOVANÉ, kým LTTE / zmena periódy posúva obe rovnako.
    Vracia (r, n_párov) – Pearsonov koeficient O−C(p) vs O−C(s) pre susedné minimá (|ΔE| ≤ max_dE)."""
    use = [m for m in mins if m.use]
    n, E, d = oc_values(use, T0, P, phII)
    E = np.asarray(E, float); d = np.asarray(d, float)
    s = np.array([m.kind == "s" for m in use])
    if s.sum() < 3 or (~s).sum() < 3:
        return float("nan"), 0
    X = np.column_stack([np.ones_like(E), E])
    c, *_ = np.linalg.lstsq(X, d, rcond=None)
    r = d - X @ c                       # O−C po odstránení lineárnej efemeridy
    # v0.15: odstráni sa aj priemer p a s zvlášť v každej skupine (sektor, sezóna). Dlhodobé zmeny –
    # apsidálny pohyb (p a s sa pohybujú PROTI sebe!), LTTE, zmena periódy – tak nevytvoria falošnú
    # antikoreláciu (Y Cyg: r = −0.94 len z apsíd); škvrny menia O−C v rámci dní až týždňov a ostanú.
    lab = group_labels(use)
    for g in np.unique(lab):
        for kind in (False, True):
            mk = (lab == g) & (s == kind)
            if mk.sum() >= 4:                 # lineárny trend v skupine (apsidy za 27 d posunú p/s o ~minúty)
                cc = np.polyfit(E[mk] - E[mk].mean(), r[mk], 1)
                r[mk] -= np.polyval(cc, E[mk] - E[mk].mean())
            elif mk.sum() >= 2:
                r[mk] -= r[mk].mean()
            elif mk.any():
                r[mk] = np.nan
    ok = np.isfinite(r)
    E, r, s = E[ok], r[ok], s[ok]
    Ep, rp = E[~s], r[~s]; Es, rs = E[s], r[s]
    a, b = [], []
    for e_, v in zip(Ep, rp):
        k = int(np.argmin(np.abs(Es - e_)))
        if abs(Es[k] - e_) <= max_dE:
            a.append(v); b.append(rs[k])
    if len(a) < 5 or np.std(a) == 0 or np.std(b) == 0:
        return float("nan"), len(a)
    return float(np.corrcoef(a, b)[0, 1]), len(a)


def mean_ps(mins, T0, P, phII=0.5):
    """Priemer primárneho a susedného sekundárneho minima → „pseudo-primárne“ minimum.

    Migrujúce škvrny posúvajú primárne a sekundárne minimum OPAČNE (Tran a kol. 2013), takže ich
    priemer je na škvrny takmer necitlivý; posun spoločný obom (LTTE, zmena periódy) ostane celý.
    Pri excentrickej dráhe sa v priemere vyruší aj apsidálny pohyb (prvý rád v e), preto sa
    z priemerov apsidálny model nefituje.

    Pár: primárne v cykle n + sekundárne v tom istom cykle (po ňom), inak sekundárne z cyklu n − 1.
    Čas: t' = (t_p + t_s)/2 − P·ΔE/2, ΔE = E_s − E_p (φII alebo φII − 1) → minimum leží v epoche n.
    Chyba: σ' = ½·√(σp² + σs²) (ak sú obe známe, inak 0 = neznáma). Vracia zoznam MinTime typu 'p'."""
    use = [m for m in mins if m.use]
    if not use:
        return []
    n, _E = assign_epochs(use, T0, P, phII)
    prim = {}
    sec = {}
    for m, k in zip(use, n):
        (sec if m.kind == "s" else prim).setdefault(int(k), []).append(m)
    out = []
    used_s = set()
    for k in sorted(prim):
        mp = prim[k][0]
        for ks, dE in ((k, phII), (k - 1, phII - 1.0)):
            if ks in sec and ks not in used_s:
                ms = sec[ks][0]
                used_s.add(ks)
                tm = 0.5 * (mp.time + ms.time) - 0.5 * P * dE
                sg = 0.5 * np.hypot(mp.sigma, ms.sigma) if (mp.sigma > 0 and ms.sigma > 0) else 0.0
                out.append(MinTime(float(tm), float(sg), "p", "p+s", True, method="p+s mean"))
                break
    return out


def oc_values(mins, T0, P, phII=0.5):
    """O−C [d] voči lineárnej efemeríde (T0, P) pre všetky minimá (aj vypnuté)."""
    n, E = assign_epochs(mins, T0, P, phII)
    s = np.array([m.kind == "s" for m in mins])
    t = np.array([m.time for m in mins])
    return n, n + 0.5 * s, t - (T0 + P * (n + 0.5 * s))


def model_curve(fit: OCFit, T0, P, n_from, n_to, kind_s=False, npts=1500):
    """Krivka modelu O−C (voči lineárnej efemeríde T0, P) pre graf."""
    nn = np.linspace(n_from, n_to, npts)
    if fit.model.apsidal:
        nn = np.round(nn)                       # apsidálny člen je definovaný pre celé cykly
        nn = np.unique(nn)
    s = np.full(len(nn), bool(kind_s))
    t_lin = T0 + P * (nn + 0.5 * s)
    T = evaluate(fit.model, fit.p(), nn, s, t_lin)
    return nn + 0.5 * s, T - t_lin


def bootstrap(mins, T0, P, model: OCModel, fit0: OCFit, phII=0.5, n_boot=100, seed=0, cb=None):
    """Bootstrap rezíduí: chyby parametrov ako smerodajná odchýlka z n_boot fitov."""
    use, t, s, n, E, sig, known = _prepare(mins, T0, P, phII)
    from dataclasses import replace
    model = replace(model, phII=float(phII))
    rng = np.random.default_rng(seed)
    p0 = fit0.p()
    tm = evaluate(model, p0, n, s, t)
    res = t - tm
    vals = []
    for b in range(n_boot):
        tb = tm + rng.choice(res, len(res), replace=True)
        mb = [MinTime(float(x), m.sigma, m.kind, m.source, method=m.method) for x, m in zip(tb, use)]
        try:
            fb = fit(mb, T0, P, model, phII, starts=[{k: p0[k] for k in fit0.names if k not in ("T0", "P", "Q")}])
            vals.append(fb.values)
        except Exception:
            pass
        if cb:
            cb((b + 1) / n_boot)
    if len(vals) < 10:
        return None
    return np.std(np.array(vals), axis=0, ddof=1)


# ------------------------------------------------------------------ robustnosť: odľahlé minimá, stabilita
def _seed(fit0):
    """Štart nelineárnych parametrov z predchádzajúceho fitu (T0, P, Q dopočíta lineárny štart)."""
    p0 = fit0.p()
    return [{k: p0[k] for k in fit0.names if k not in ("T0", "P", "Q")}]


def fit_clean(mins, T0, P, model: OCModel, phII=0.5, k=5.0, max_iter=4, max_frac=0.2, cb=None):
    """Fit O−C s automatickým vyradením odľahlých miním. V každom kroku sa vyradí najhoršie minimum, ak
    |r − medián| > k·1.4826·MAD rezíduí a zároveň (pri známych chybách) |r| > 3σ. Najviac max_frac použitých
    miním, aspoň (počet parametrov + 3) zostáva. Vracia (fit, indexy vyradených miním v zozname mins).
    Vstupný zoznam sa nemení."""
    work = [MinTime(m.time, m.sigma, m.kind, m.source, m.use, method=m.method) for m in mins]
    idx_used = [i for i, m in enumerate(work) if m.use]
    n_used = len(idx_used)
    out = []
    fitk = fit(work, T0, P, model, phII)
    nmin = len(fitk.names) + 3
    for it in range(max_iter * 50):
        cur = [i for i, m in enumerate(work) if m.use]
        r = np.asarray(fitk.residuals)
        sig = np.array([work[i].sigma for i in cur])
        med = np.median(r)
        mad = 1.4826 * np.median(np.abs(r - med))
        if not (mad > 0):
            break
        bad = np.abs(r - med) > k * mad
        if fitk.sigma_known:
            bad &= np.abs(r) > 3 * sig
        if not bad.any() or len(out) + 1 > max_frac * n_used or len(cur) - 1 < nmin:
            break
        j = int(np.argmax(np.where(bad, np.abs(r - med), -1)))
        work[cur[j]].use = False; out.append(cur[j])
        try:
            # plná mriežka štartov + predchádzajúce riešenie (len seed by uviazol v lokálnom minime
            # fitu so všetkými, aj odľahlými minimami – Y Cyg: U 39.9 r namiesto 46.3 r)
            fitk = fit(work, T0, P, model, phII, extra=_seed(fitk) if (model.ltte or model.apsidal) else None)
        except Exception:
            work[cur[j]].use = True; out.pop(); break
        if cb:
            cb(min(0.95, 0.1 * len(out)))
    if cb:
        cb(1.0)
    return fitk, sorted(out)


def source_for_time(t, ranges, default=""):
    """Názov sady (sektora), do ktorej časového rozsahu padne čas t. ranges = [(názov, t_min, t_max)].
    Ak nepadne do žiadnej, najbližšia sada do 1 d, inak default."""
    best, dbest = default, 1.0
    for name, a, b in ranges:
        if a <= t <= b:
            return name
        dd = min(abs(t - a), abs(t - b))
        if dd < dbest:
            best, dbest = name, dd
    return best


def group_labels(mins, gap=30.0):
    """Číslo skupiny (sektor, sezóna) pre každé minimum: skupiny sú oddelené medzerou > gap dní."""
    t = np.array([m.time for m in mins], float)
    if not len(t):
        return np.zeros(0, int)
    o = np.argsort(t)
    g = np.zeros(len(t), int)
    g[o] = np.r_[0, np.cumsum(np.diff(t[o]) > gap)]
    return g


_STAB_KEYS = ("P", "dPdt_d_per_yr", "P3_yr", "e3", "amp_oc", "e", "w0_deg", "wdot_deg_cyc", "U_yr")


def derived_errors(fit0: OCFit, m12=2.0, n=400, seed=0):
    """Formálne chyby odvodených veličín Monte Carlo z kovariancie parametrov (robustná σ = 1.4826·MAD)."""
    rng = np.random.default_rng(seed)
    if fit0.cov is not None and np.all(np.isfinite(fit0.cov)):
        try:
            X = rng.multivariate_normal(fit0.values, fit0.cov, n, check_valid="ignore")
        except Exception:
            X = fit0.values + rng.normal(size=(n, len(fit0.values))) * np.nan_to_num(fit0.errors)
    else:
        X = fit0.values + rng.normal(size=(n, len(fit0.values))) * np.nan_to_num(fit0.errors)
    vals = {}
    for x in X:
        f = OCFit(fit0.model, fit0.names, x, fit0.errors, fit0.n, fit0.rms, fit0.chi2_red, fit0.bic, fit0.aicc,
                  fit0.sigma_known)
        for kk, v in f.derived(m12).items():
            vals.setdefault(kk, []).append(v)
    out = {}
    for kk, v in vals.items():
        v = np.asarray(v, float); v = v[np.isfinite(v)]
        if kk in ("w0_deg", "w3_deg") and len(v):
            v = (v - v[0] + 180) % 360 - 180
        out[kk] = float(1.4826 * np.median(np.abs(v - np.median(v)))) if len(v) > 10 else float("nan")
    return out


def _scale(f: OCFit):
    return f.chi2_red if (not f.sigma_known or f.chi2_red > 1) else 1.0


def stability(mins, T0, P, model: OCModel, fit0: OCFit, phII=0.5, gap=30.0, m12=2.0, z_lim=3.5, cb=None):
    """Test stability po skupinách miním (sektor, sezóna): fit sa zopakuje bez každej skupiny.
    Vplyv skupiny g na veličinu θ: z_g = |θ₋g − θ| / √(σ²₋g − σ²), kde σ₋g a σ sú formálne chyby na rovnakej
    škále šumu (pri vnorených odhadoch je Var(θ₋g − θ) = σ²₋g − σ²; Cookova vzdialenosť po skupinách).
    Nestabilná veličina: max z_g > z_lim – výsledok ťahá jedna skupina viac, než pripúšťajú chyby.
    Vracia dict: groups [(t_od, t_do, počet)], keys, full, formal, per [dict | None], z [ {k: z} | None ],
    jack {k: σ_jackknife}, zmax {k}, unstable [kľúče]. None ak sú menej než 3 skupiny."""
    use = [m for m in mins if m.use]
    lab = group_labels(use, gap)
    ng = int(lab.max() + 1) if len(lab) else 0
    if ng < 3:
        return None
    full = fit0.derived(m12)
    keys = [k for k in _STAB_KEYS if k in full]
    formal = derived_errors(fit0, m12)
    s0 = _scale(fit0)
    groups, per, zz = [], [], []
    for g in range(ng):
        tg = np.array([m.time for m, l in zip(use, lab) if l == g])
        groups.append((float(tg.min()), float(tg.max()), int(len(tg))))
        sub = [m for m, l in zip(use, lab) if l != g]
        ok = len(sub) >= len(fit0.names) + 2
        if model.apsidal:
            ok &= any(m.kind == "s" for m in sub) and any(m.kind == "p" for m in sub)
        d = z = None
        if ok:
            try:
                st = _seed(fit0) if (model.ltte or model.apsidal) else None
                fg = fit(sub, T0, P, model, phII, extra=st)
                d = fg.derived(m12)
                eg = derived_errors(fg, m12)
                k2 = s0 / max(_scale(fg), 1e-300)
                z = {}
                for k in keys:
                    fe = formal.get(k, np.nan); ge = eg.get(k, np.nan)
                    dv = d[k] - full[k]
                    if k == "w0_deg":
                        dv = (dv + 180) % 360 - 180
                    var = ge ** 2 * k2 - fe ** 2
                    z[k] = abs(dv) / np.sqrt(max(var, (0.3 * fe) ** 2)) if np.isfinite(fe) and fe > 0 else np.nan
            except Exception:
                d = z = None
        per.append(d); zz.append(z)
        if cb:
            cb((g + 1) / ng)
    jack, zmax, unstable = {}, {}, []
    for k in keys:
        v = np.array([d[k] for d in per if d is not None and np.isfinite(d[k])], float)
        if len(v) < 3:
            continue
        if k == "w0_deg":
            v = full[k] + (v - full[k] + 180) % 360 - 180
        m = len(v)
        jack[k] = float(np.sqrt((m - 1) / m * np.sum((v - v.mean()) ** 2)))
        zs = [z[k] for z in zz if z is not None and np.isfinite(z.get(k, np.nan))]
        zmax[k] = float(max(zs)) if zs else float("nan")
        if zs and zmax[k] > z_lim and k != "P":
            unstable.append(k)
    return {"groups": groups, "keys": keys, "full": {k: full[k] for k in keys}, "formal": formal, "per": per,
            "z": zz, "jack": jack, "zmax": zmax, "unstable": unstable}


# ------------------------------------------------------------------ tabuľky miním (VarAstro / O−C Gate, B.R.N.O., vlastné)
_TIME_KEYS = ("bjd", "hjd", "jd", "tmin", "t_min", "min. time", "time of min", "minimum", "time")
_SKIP_KEYS = ("epoch", "cycle", "o-c", "o−c", "oc", "e ", "date", "datum")


def _norm_hdr(h):
    return h.strip().strip('"').strip().lower()


def parse_minima_table(text, source=""):
    """Tabuľka s hlavičkou (CSV/TSV/;) – napr. export z VarAstro (O−C Gate), B.R.N.O. alebo z tabuľkového
    procesora. Stĺpce sa hľadajú podľa názvu (čas: BJD/HJD/JD/Min…, chyba: err/±/sigma, typ: type/p-s,
    pozorovateľ, filter, metóda). Vracia (minimá, časový_systém | None); bez hlavičky → ([], None)."""
    lines = [l for l in text.splitlines() if l.strip() and not l.lstrip().startswith(("#", "%", "!"))]
    if len(lines) < 2:
        return [], None
    head = lines[0]
    delim = max(("\t", ";", ","), key=lambda d: head.count(d))
    if head.count(delim) == 0:
        delim = None
    hdr = [_norm_hdr(h) for h in (head.split(delim) if delim else head.split())]
    if not any(re.search(r"[a-z]", h) for h in hdr) or _NUM.fullmatch(hdr[0].replace(",", ".") or "x"):
        return [], None

    def find(keys, skip=()):
        for k in keys:
            for i, h in enumerate(hdr):
                if k in h and not any(s in h for s in skip):
                    return i
        return None
    it = find(("bjd", "hjd", "min. time", "tmin", "t_min", "time of min", "minimum", "jd", "time"), _SKIP_KEYS)
    if it is None:
        return [], None
    ie = find(("error", "err", "±", "sigma", "unc", "σ"), ("method",))
    ik = None
    for i, h in enumerate(hdr):
        if h in ("type", "typ", "kind", "p/s", "min type", "min. type", "minimum type", "ps", "i/ii", "druh"):
            ik = i
    iobs = find(("observer", "pozorovatel", "author", "autor"))
    ifl = find(("filter", "filtr", "band"))
    imet = find(("method", "metoda", "metóda"))
    th = hdr[it]
    ts = "BJD_TDB" if "bjd" in th else ("HJD_UTC" if "hjd" in th else None)
    out = []
    for l in lines[1:]:
        p = [x.strip().strip('"') for x in (l.split(delim) if delim else l.split())]
        if len(p) <= it:
            continue
        try:
            t = float(p[it].replace(",", ".").replace(" ", ""))
        except ValueError:
            continue
        if 30000 < t < 90000:
            t += 2400000.0
        if t < 2.0e6:
            continue
        sig = 0.0
        if ie is not None and ie < len(p):
            try:
                sig = abs(float(p[ie].replace(",", ".")))
            except ValueError:
                sig = 0.0
            if sig >= 0.5:
                sig = 0.0
        kind = "p"
        if ik is not None and ik < len(p):
            k = p[ik].strip().lower()
            if k in ("s", "ii", "2", "sec", "sek", "secondary", "sekundární", "sekundárne", "sekundarni"):
                kind = "s"
        src = [source] if source else []
        for j in (iobs, ifl, imet):
            if j is not None and j < len(p) and p[j]:
                src.append(p[j])
        met = p[imet] if imet is not None and imet < len(p) else ""
        out.append(MinTime(t, sig, kind, ", ".join(src), method=met))
    return out, ts


def read_minima_file(path):
    """Súbor s minimami: .xlsx/.xls (tabuľka), alebo text (tabuľka s hlavičkou, inak voľný formát)."""
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    if path.lower().endswith((".xlsx", ".xls", ".ods")):
        import pandas as pd
        df = pd.read_excel(path)
        text = df.to_csv(sep="\t", index=False)
    else:
        with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read()
    mins, ts = parse_minima_table(text, name)
    if mins:
        return mins, ts
    return parse_minima(text, name), None
