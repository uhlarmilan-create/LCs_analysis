"""Čas minima z jednej noci (pozemné pozorovania): nájdenie miním, kontrola úplnosti a päť nezávislých metód.

Metódy
  kvw    Kwee & van Woerden (1956, BAN 12, 327) – symetria vetiev, parabola S(T); chyba podľa KvW so Z = N/4.
  bis    bisektor – medián stredov tetív na 20–80 % hĺbky (ekvivalent KvW pre asymetrické minimá).
  poly   symetrický polynóm m = a0 + a2·x² + a4·x⁴ (+ a6·x⁶), x = t − T (Andronov 2005, Ap 48, 503); stupeň
         podľa BIC, chyba z kovariancie × √χ²r.
  mik    fenomenologický profil zákrytu (Mikulášek a kol. 2006/2015): m = A0 + A·ψ((t − T)/D, Γ, C) + b·(t − t̄),
         s lineárnym trendom (extinkcia, drift); ψ ako v modeli zákrytov.
  tmpl   šablóna z modelu zákrytov (ak je k dispozícii), posun + hladina + trend.

Výsledný čas = vážený priemer úspešných metód (váhy 1/σ² z blokového bootstrapu); σ = √(σ_stat² + σ_metód²),
kde σ_stat je rozptyl bootstrapu konsenzu (× β červeného šumu × kalibrácia CAL) a σ_metód rozptyl medzi
metódami nad rámec bootstrapu (systematika tvaru, trendu, výberu okna). Chyby KvW sú známe ako podhodnotené
(Mikulášek a kol. 2006; Deeg 2021, Galaxies 9, 1) – preto kombinácia s rozptylom metód.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy.optimize import least_squares

from .ebmodel import psi_mik

METHODS = ("kvw", "bis", "poly", "mik", "tmpl")
# Kalibrácia chyby konsenzu na umelých minimách (EA/EW, šum 0.005–0.02 mag, červený šum AR1 τ = 10 min,
# 2 % odľahlých bodov, 60 s expozície): skutočný rozptyl / bootstrap = 1.0–2.1 → násobok 1.6
CAL = 1.6
# „polyt“ (symetrický polynóm + lineárny trend) sa dá zapnúť, ale na umelých minimách EW mal rms 10–17 min:
# pri parabolickom dne je posun času a lineárny trend degenerovaný.


@dataclass
class MinResult:
    method: str
    time: float = float("nan")
    sigma: float = float("nan")
    ok: bool = False
    note: str = ""


@dataclass
class NightMinimum:
    t_guess: float
    lo: float
    hi: float
    depth: float
    n: int
    results: dict = field(default_factory=dict)
    time: float = float("nan")
    sigma: float = float("nan")
    sigma_stat: float = float("nan")
    sigma_sys: float = float("nan")
    kind: str = ""                    # p/s podľa efemeridy (ak je), inak ""
    beta: float = 1.0                 # faktor červeného šumu
    trend_shift: float = float("nan")  # posun času pri fite s lineárnym trendom (Mikulášek), d
    complete: bool = True
    note: str = ""

    def as_row(self):
        return {"time": self.time, "sigma": self.sigma, "kind": self.kind, "n": self.n, "depth": self.depth,
                **{m: r.time for m, r in self.results.items() if r.ok}}


# ------------------------------------------------------------------ pomocné
def nights(t, gap=0.25):
    """Indexy začiatkov/koncov nocí (medzera > gap dní)."""
    t = np.asarray(t, float)
    if not len(t):
        return []
    br = np.where(np.diff(t) > gap)[0]
    starts = np.r_[0, br + 1]; ends = np.r_[br + 1, len(t)]
    return list(zip(starts, ends))


def _faint(y, kind):
    """Slabosť: rastie k minimu (mag priamo, tok so záporným znamienkom)."""
    return np.asarray(y, float) if kind == "mag" else -np.asarray(y, float)


def _smooth(t, f, w):
    """Kĺzavý medián v časovom okne w (robustný voči odľahlým bodom)."""
    out = np.empty_like(f)
    j0 = j1 = 0
    n = len(t)
    for i in range(n):
        while t[j0] < t[i] - w / 2:
            j0 += 1
        while j1 < n and t[j1] <= t[i] + w / 2:
            j1 += 1
        out[i] = np.median(f[j0:j1])
    return out


def _noise(f):
    d = np.diff(f)
    return 1.4826 * np.median(np.abs(d - np.median(d))) / np.sqrt(2) if len(d) > 3 else np.std(f)


# ------------------------------------------------------------------ hľadanie miním
def locate(t, y, e=None, kind="mag", P=None, min_points=12):
    """Nájde minimá v každej noci a vyhodnotí ich úplnosť. Vracia zoznam NightMinimum (aj neúplných – complete=False,
    s dôvodom v note), zoradený podľa času."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    o = np.argsort(t); t, y = t[o], y[o]
    out = []
    for a, b in nights(t):
        tt, ff = t[a:b], _faint(y[a:b], kind)
        if len(tt) < min_points:
            continue
        span = tt[-1] - tt[0]
        w = max(span / 25, 3 * np.median(np.diff(tt)) if len(tt) > 1 else 0)
        fs = _smooth(tt, ff, w)
        sig = _noise(ff)
        rng = np.ptp(fs)
        if rng < 4 * sig / np.sqrt(max(1, (w / np.median(np.diff(tt))))) or rng < 3 * sig / 2:
            continue
        # kandidáti = lokálne maximá slabosti s prominenciou
        from scipy.signal import find_peaks
        nsm = max(1.0, w / np.median(np.diff(tt)))
        # minimum musí niesť podstatnú časť zmeny jasnosti v noci (inak je to šum / lokálny výkyv)
        prom = max(0.4 * rng, 5 * sig / np.sqrt(nsm))
        pk, props = find_peaks(np.r_[-np.inf, fs, -np.inf], prominence=prom)
        pk = pk - 1
        for k, i in enumerate(pk):
            tmin = tt[i]
            fmin = fs[i]
            left, right = fs[:i + 1], fs[i:]
            dL = fmin - left.min(); dR = fmin - right.min()
            d = min(dL, dR); D = max(dL, dR)
            nm = NightMinimum(t_guess=float(tmin), lo=float(tt[0]), hi=float(tt[-1]), depth=float(D), n=0)
            # úplnosť: obe vetvy musia vystúpiť aspoň do polovice hĺbky a minimum nesmie byť na kraji noci
            edge = (i < 3) or (i > len(tt) - 4)
            if edge or d < 0.5 * D:
                nm.complete = False
                nm.note = "edge" if edge else "partial"
                # okno aj tak – nech sa dá zobraziť
                nm.lo, nm.hi = float(tt[max(i - 5, 0)]), float(tt[min(i + 5, len(tt) - 1)])
                out.append(nm)
                continue
            # symetrické okno: kde vetvy dosiahnu 80 % menšej hĺbky (od dna)
            lvl = fmin - 0.8 * d
            jl = np.where(left < lvl)[0]; jr = np.where(right < lvl)[0]
            wl = tmin - tt[jl.max()] if len(jl) else tmin - tt[0]
            wr = tt[i + jr.min()] - tmin if len(jr) else tt[-1] - tmin
            hw = min(wl, wr)
            if P:
                hw = min(hw, 0.3 * P)
            nm.lo, nm.hi = float(tmin - hw), float(tmin + hw)
            m = (tt >= nm.lo) & (tt <= nm.hi)
            nm.n = int(m.sum())
            nm.depth = float(d)
            if nm.n < min_points:
                nm.complete = False; nm.note = "few"
            # medzera v jadre (±0.6 polšírky) – ako pri minimách z TESS
            core = tt[np.abs(tt - tmin) < 0.6 * hw]
            if nm.complete and (len(core) < 5 or np.max(np.diff(np.r_[tmin - 0.6 * hw, core, tmin + 0.6 * hw])) > 0.35 * hw):
                nm.complete = False; nm.note = "gap"
            out.append(nm)
    out.sort(key=lambda m: m.t_guess)
    return out


# ------------------------------------------------------------------ metódy
def kvw(t, f, T0=None, n_grid=None):
    """Kwee & van Woerden (1956). f = slabosť (rastie k minimu). Vracia (T, σ).
    Krivka sa interpoluje na rovnomernú mriežku (krok = medián kroku dát), S(T) = Σ [f(T+x) − f(T−x)]²
    cez spoločný rozsah, S(T) pri 3 časoch → parabola; σ² = (4ac − b²) / (4a²(Z − 1)), Z = N/4."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    dt = np.median(np.diff(t))
    if n_grid is None:
        n_grid = int(np.clip((t[-1] - t[0]) / dt, 20, 400))
    g = np.linspace(t[0], t[-1], n_grid)
    fg = np.interp(g, t, f)
    h = g[1] - g[0]
    T0 = g[np.argmax(fg)] if T0 is None else T0

    def S(T, half):
        x = np.arange(h / 2, half, h)
        if len(x) < 3:
            return np.inf, 0
        a = np.interp(T - x, g, fg); b = np.interp(T + x, g, fg)
        return float(np.sum((a - b) ** 2)), len(x)

    span = g[-1] - g[0]
    Ts = np.linspace(T0 - 0.2 * span, T0 + 0.2 * span, 161)
    Ss = np.array([S(x, min(x - g[0], g[-1] - x))[0] / max(1, S(x, min(x - g[0], g[-1] - x))[1]) for x in Ts])
    T1 = Ts[int(np.nanargmin(Ss))]
    d = max(h, 0.002 * span)
    tri = np.array([T1 - d, T1, T1 + d])
    half = min(tri[0] - g[0], g[-1] - tri[2])
    vals = [S(x, half) for x in tri]
    s = np.array([v[0] for v in vals]); npair = vals[1][1]
    if npair < 3 or not np.all(np.isfinite(s)):
        return float(T1), float("nan")
    A = np.vstack([tri ** 2, tri, np.ones(3)]).T
    xs = tri - T1
    A = np.vstack([xs ** 2, xs, np.ones(3)]).T
    a, bb, c = np.linalg.solve(A, s)
    if a <= 0:
        return float(T1), float("nan")
    Tm = T1 - bb / (2 * a)
    Z = max(2.0, 2 * npair / 4.0)             # 2·npair interpolovaných bodov → N/4 nezávislých párov
    var = (4 * a * c - bb ** 2) / (4 * a ** 2 * (Z - 1))
    return float(Tm), (float(np.sqrt(var)) if var > 0 else float("nan"))


def bisector(t, f, levels=np.linspace(0.2, 0.8, 13)):
    t = np.asarray(t, float); f = np.asarray(f, float)
    i = int(np.argmax(f))
    base = min(f[:i + 1].min(), f[i:].min())
    top = f[i]
    mids = []
    for lv in levels:
        L = base + lv * (top - base)
        jl = np.where(f[:i + 1] < L)[0]; jr = np.where(f[i:] < L)[0]
        if not len(jl) or not len(jr):
            continue
        j = jl.max(); k = i + jr.min()
        # lineárna interpolácia priesečníkov
        tl = t[j] + (L - f[j]) * (t[j + 1] - t[j]) / (f[j + 1] - f[j]) if f[j + 1] != f[j] else t[j]
        tr_ = t[k - 1] + (L - f[k - 1]) * (t[k] - t[k - 1]) / (f[k] - f[k - 1]) if f[k] != f[k - 1] else t[k]
        mids.append(0.5 * (tl + tr_))
    if len(mids) < 3:
        return float("nan"), float("nan")
    mids = np.array(mids)
    return float(np.median(mids)), float(1.2533 * np.std(mids) / np.sqrt(len(mids) / 3))


def sym_poly(t, f, e=None, T0=None, trend=False):
    """Symetrický polynóm párneho stupňa (4, 6, 8 → BIC) okolo T; T z profilovaného χ²(T) na mriežke
    + parabola okolo minima. σ z krivosti χ²(T) (Δχ² = 1) × √χ²r. Vracia (T, σ, stupeň)."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    w = 1.0 / e if e is not None and np.all(np.isfinite(e)) and np.all(e > 0) else np.ones_like(t)
    T0 = t[np.argmax(f)] if T0 is None else T0
    span = t[-1] - t[0]
    sc = 0.5 * span

    tm = t.mean()

    def chi2(T, k):
        x = (t - T) / sc
        X = np.column_stack([x ** (2 * j) for j in range(k + 1)] + ([(t - tm) / sc] if trend else []))
        c, *_ = np.linalg.lstsq(X * w[:, None], f * w, rcond=None)
        return float(np.sum(((X @ c - f) * w) ** 2))

    best = None
    n = len(t)
    for deg in (4, 6, 8):
        k = deg // 2
        if n < k + 4:
            continue
        Ts = np.linspace(T0 - 0.15 * span, T0 + 0.15 * span, 121)
        cs = np.array([chi2(T, k) for T in Ts])
        i = int(np.argmin(cs))
        if i == 0 or i == len(Ts) - 1:
            continue
        # jemná parabola okolo minima
        d = Ts[1] - Ts[0]
        Tf = np.linspace(Ts[i] - 2 * d, Ts[i] + 2 * d, 9)
        cf = np.array([chi2(T, k) for T in Tf])
        A, B, C = np.polyfit(Tf - Ts[i], cf, 2)
        if A <= 0:
            continue
        Tm = Ts[i] - B / (2 * A)
        cmin = C - B ** 2 / (4 * A)
        kpar = k + 2 + int(trend)
        s2 = cmin / max(n - kpar, 1)
        if e is None:
            bic = n * np.log(max(cmin, 1e-300) / n) + kpar * np.log(n)
            varT = s2 / A                   # Δχ²(=SS/s²) = 1  →  A·δ²/s² = 1
        else:
            bic = cmin + kpar * np.log(n)
            varT = (1.0 / A) * max(s2, 1.0)
        if best is None or bic < best[0]:
            best = (bic, float(Tm), float(np.sqrt(varT)), deg)
    if best is None:
        return float("nan"), float("nan"), 0
    return best[1], best[2], best[3]


def mik_fit(t, f, e=None, T0=None, trend=None):
    """trend=None: s trendom aj bez neho, výber podľa BIC (trend a čas minima sú čiastočne degenerované)."""
    if trend is None:
        r0 = _mik_fit(t, f, e, T0, False); r1 = _mik_fit(t, f, e, T0, True)
        if r1[2] is not None and r0[2] is not None and r1[3] + np.log(len(t)) < r0[3] - 2.0:
            return r1[:3]
        return r0[:3] if r0[2] is not None else r1[:3]
    return _mik_fit(t, f, e, T0, trend)[:3]


def _mik_fit(t, f, e=None, T0=None, trend=True):
    """Fenomenologický profil zákrytu (Mikulášek): f = A0 + A·ψ((t−T)/D; Γ, C) + b·(t − t̄)."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    w = 1.0 / e if e is not None and np.all(np.isfinite(e)) and np.all(e > 0) else np.ones_like(t)
    T0 = t[np.argmax(f)] if T0 is None else T0
    span = t[-1] - t[0]
    A0 = np.percentile(f, 10); A = max(np.max(f) - A0, 1e-4)
    tm = t.mean()

    def model(p):
        T, a0, a, D, G, C = p[:6]
        b = p[6] if trend else 0.0
        return a0 + a * psi_mik(t - T, D, G, C) + b * (t - tm)

    def res(p):
        return (model(p) - f) * w

    # čas minima smie byť len v strednej časti okna okolo odhadu: inak fit s trendom „uteká“ – trend vysvetlí
    # jednu vetvu a profil si nájde falošné minimum na kraji (celá noc BO CVn: T na okraji, o 3 h ďalej)
    Tlo = max(t[0], T0 - 0.3 * span); Thi = min(t[-1], T0 + 0.3 * span)
    if not Tlo < T0 < Thi:
        Tlo, Thi = t[0], t[-1]
    best = None
    for dT in (0.0, -0.04 * span, 0.04 * span):
        Ts = float(np.clip(T0 + dT, Tlo + 1e-9, Thi - 1e-9))
        for D0 in (0.15 * span, 0.3 * span):
            for G0 in (0.8, 1.5):
                if dT != 0.0 and G0 != 0.8:
                    continue
                p0 = [Ts, A0, A, D0, G0, 0.0] + ([0.0] if trend else [])
                lb = [Tlo, -np.inf, 0.0, 1e-4 * span, 0.2, -0.5] + ([-np.inf] if trend else [])
                ub = [Thi, np.inf, np.inf, 1.0 * span, 6.0, 2.0] + ([np.inf] if trend else [])
                try:
                    sol = least_squares(res, p0, bounds=(lb, ub), x_scale="jac")
                except Exception:
                    continue
                # riešenie na hranici času = nenašlo minimum
                if min(sol.x[0] - Tlo, Thi - sol.x[0]) < 1e-3 * span:
                    continue
                c = float(np.sum(sol.fun ** 2))
                if best is None or c < best[0]:
                    best = (c, sol)
    if best is None:
        return float("nan"), float("nan"), None, np.inf
    sol = best[1]
    n, k = len(t), len(sol.x)
    s2 = best[0] / max(n - k, 1)
    try:
        cov = np.linalg.pinv(sol.jac.T @ sol.jac) * (s2 if (e is None or s2 > 1) else 1.0)
        sT = float(np.sqrt(cov[0, 0]))
    except np.linalg.LinAlgError:
        sT = float("nan")
    crit = best[0] if e is not None else n * np.log(max(best[0], 1e-300) / n)
    return float(sol.x[0]), sT, sol.x, float(crit + k * np.log(n))


def template_fit(t, f, e, fr, tc, kind="mag"):
    """Šablóna z modelu zákrytov fr (ebmodel.EBFit): posun dt + hladina + lineárny trend."""
    t = np.asarray(t, float); f = np.asarray(f, float)
    w = 1.0 / e if e is not None and np.all(np.isfinite(e)) and np.all(e > 0) else np.ones_like(t)
    sg = 1.0 if kind == "mag" else -1.0
    tm = t.mean()

    def res(p):
        return (sg * fr.model(t - p[0]) + p[1] + p[2] * (t - tm) - f) * w

    # posun tak, aby minimum šablóny bolo pri tc
    ph0 = 0.0
    try:
        phII = fr.p("phII")
        ph = ((tc - fr.t0) / fr.period) % 1.0
        ph0 = phII if abs(ph - phII) < min(ph, 1 - ph) else 0.0
    except Exception:
        pass
    tpred = fr.t0 + fr.period * (np.round((tc - fr.t0) / fr.period - ph0) + ph0)
    best = None
    for d0 in np.linspace(-0.02, 0.02, 9) * fr.period:
        dt0 = tc - tpred + d0
        try:
            sol = least_squares(res, [dt0, float(np.median(f - sg * fr.model(t - dt0))), 0.0], x_scale="jac")
        except Exception:
            continue
        c = float(np.sum(sol.fun ** 2))
        if best is None or c < best[0]:
            best = (c, sol)
    if best is None:
        return float("nan"), float("nan")
    sol = best[1]
    s2 = best[0] / max(len(t) - 3, 1)
    try:
        cov = np.linalg.pinv(sol.jac.T @ sol.jac) * (s2 if (e is None or s2 > 1) else 1.0)
        sdt = float(np.sqrt(cov[0, 0]))
    except np.linalg.LinAlgError:
        sdt = float("nan")
    return float(tpred + sol.x[0]), sdt


# ------------------------------------------------------------------ celý postup
def _run_methods(tt, ff, ee, tw, fw, ew, t_guess, lo, hi, methods, fr=None, kind="mag", yw=None):
    """Časy minima všetkými metódami. (tt, ff) = okno minima, (tw, fw) = širšie okno (profil, šablóna)."""
    R = {}
    if "kvw" in methods:
        try:
            T, s = kvw(tt, ff, t_guess); R["kvw"] = MinResult("kvw", T, s, bool(np.isfinite(T)))
        except Exception as ex:  # noqa: BLE001
            R["kvw"] = MinResult("kvw", note=str(ex))
    if "bis" in methods:
        # bisektor na vyhladenej krivke (na surových dátach by priesečníky určoval šum)
        nsm = max(3, len(tt) // 15)
        fs = np.convolve(np.r_[[ff[0]] * nsm, ff, [ff[-1]] * nsm], np.ones(nsm) / nsm, "same")[nsm:-nsm]
        T, s = bisector(tt, fs); R["bis"] = MinResult("bis", T, s, bool(np.isfinite(T)))
    if "poly" in methods:
        T, s, deg = sym_poly(tt, ff, ee, t_guess); R["poly"] = MinResult("poly", T, s, bool(np.isfinite(T)), f"deg {deg}")
    if "polyt" in methods:
        T, s, deg = sym_poly(tt, ff, ee, t_guess, trend=True)
        R["polyt"] = MinResult("polyt", T, s, bool(np.isfinite(T)), f"deg {deg} + trend")
    if "mik" in methods:
        T, s, _p = mik_fit(tw, fw, ew, t_guess); R["mik"] = MinResult("mik", T, s, bool(np.isfinite(T)))
    if "tmpl" in methods and fr is not None:
        T, s = template_fit(tw, fw if kind == "mag" else yw, ew, fr, t_guess, kind)
        R["tmpl"] = MinResult("tmpl", T, s, bool(np.isfinite(T)))
    for r in R.values():
        if r.ok and not (lo <= r.time <= hi):
            r.ok = False; r.note = (r.note + " out").strip()
    return R


def _smooth_poly(t, f, degs=range(4, 15, 2)):
    """Hladká (nesymetrická) krivka cez okno: Legendrov polynóm so stupňom podľa BIC (robustne 2 iterácie).
    Na rozdiel od kĺzavého mediánu nepohltí červený šum (minútové vlny), takže bootstrap rezíduí ho zachová."""
    x = 2 * (t - t[0]) / max(t[-1] - t[0], 1e-12) - 1
    n = len(t)
    best = None
    for d in degs:
        if n < d + 6:
            break
        V = np.polynomial.legendre.legvander(x, d)
        w = np.ones(n)
        for _ in range(2):
            c, *_ = np.linalg.lstsq(V * w[:, None], f * w, rcond=None)
            r = f - V @ c
            s = 1.4826 * np.median(np.abs(r)) + 1e-12
            w = 1.0 / np.maximum(1.0, np.abs(r) / (3 * s))
        rss = float(np.sum((r * w) ** 2))
        bic = n * np.log(rss / n + 1e-300) + (d + 1) * np.log(n)
        if best is None or bic < best[0]:
            best = (bic, V @ c)
    return best[1] if best is not None else _smooth(t, f, (t[-1] - t[0]) / 10)


def _blocks(r, rng, L):
    n = len(r)
    out = np.empty(n)
    i = 0
    while i < n:
        j = rng.integers(0, max(1, n - L + 1))
        k = min(L, n - i)
        out[i:i + k] = r[j:j + k]
        i += k
    return out


def _corr_len(r):
    r = r - r.mean()
    if len(r) < 10 or np.var(r) == 0:
        return 1
    ac = np.correlate(r, r, "full")[len(r) - 1:] / (np.var(r) * len(r))
    k = np.where(ac < 1 / np.e)[0]
    return int(np.clip(k[0] if len(k) else 1, 1, max(1, len(r) // 8)))


def measure(nm: NightMinimum, t, y, e=None, kind="mag", fr=None, P=None, T0=None, phII=0.5,
            methods=METHODS, n_boot=40, seed=0):
    """Zmeria čas minima nm všetkými metódami. Neistoty: blokový bootstrap rezíduí voči vyhladenej
    (nesymetrickej) krivke – zachytí aj červený šum a trend; σ metódy = 1.4826·MAD bootstrapových časov.
    Konsenzus = vážený priemer metód (váhy 1/σ²); jeho σ priamo z bootstrapu konsenzu ⊕ rozptyl metód."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    o = np.argsort(t); t = t[o]; y = y[o]
    e = None if e is None else np.asarray(e, float)[o]
    if e is not None and not np.all(np.isfinite(e) & (e > 0)):
        e = None
    f = _faint(y, kind)
    hw = 0.5 * (nm.hi - nm.lo)
    m = (t >= nm.lo) & (t <= nm.hi)
    m2 = (t >= nm.t_guess - 1.6 * hw) & (t <= nm.t_guess + 1.6 * hw)
    tt, ff = t[m], f[m]; ee = None if e is None else e[m]
    tw, fw = t[m2], f[m2]; ew = None if e is None else e[m2]; yw = y[m2]
    nm.n = int(m.sum())
    R = _run_methods(tt, ff, ee, tw, fw, ew, nm.t_guess, nm.lo, nm.hi, methods, fr, kind, yw)
    ok = [k for k, r in R.items() if r.ok]
    # bootstrap
    boots = {k: [] for k in ok}
    if n_boot and ok:
        sm = _smooth_poly(tw, fw)
        res = fw - sm
        L = _corr_len(res)
        from .stats import red_noise_beta
        # blokový bootstrap červený šum na škále desiatok minút podhodnocuje (umelé minimá: z_std ≈ 2);
        # β (Pont a kol. 2006) z rezíduí celej noci voči hladkej krivke ho dorovná
        beta = red_noise_beta(tw, res) if len(tw) >= 50 else 1.0
        nm.beta = float(beta)
        rng = np.random.default_rng(seed)
        inw = (tw >= nm.lo) & (tw <= nm.hi)
        for ib in range(n_boot):
            fb = sm + _blocks(res, rng, L)
            Rb = _run_methods(tw[inw], fb[inw], None if ew is None else ew[inw], tw, fb, ew, nm.t_guess,
                              nm.lo, nm.hi, ok, fr, kind, (fb if kind == "mag" else -fb))
            for k in ok:
                boots[k].append(Rb[k].time if (k in Rb and Rb[k].ok) else np.nan)
        for k in ok:
            v = np.asarray(boots[k], float)
            good = np.isfinite(v)
            if good.sum() >= max(5, 0.5 * n_boot):
                R[k].sigma = float(max(1.4826 * np.median(np.abs(v[good] - np.median(v[good]))), 1e-7) * beta)
            else:
                R[k].ok = False; R[k].note = (R[k].note + " boot").strip()
        ok = [k for k in ok if R[k].ok]
    nm.results = R
    # citlivosť na lineárny trend (extinkcia, drift): Mikulášekov profil s trendom vs bez neho
    if "mik" in R and R["mik"].ok and len(tw) > 20:
        try:
            Tn = _mik_fit(tw, fw, ew, nm.t_guess, False); Tt = _mik_fit(tw, fw, ew, nm.t_guess, True)
            if Tn[2] is not None and Tt[2] is not None:
                nm.trend_shift = float(Tt[0] - Tn[0])
                nm.trend_pref = bool(Tt[3] + np.log(len(tw)) < Tn[3] - 2.0)
        except Exception:  # noqa: BLE001
            pass
    if ok:
        ts = np.array([R[k].time for k in ok]); ss = np.array([R[k].sigma for k in ok])
        ss = np.where(np.isfinite(ss) & (ss > 0), ss, np.nanmedian(ss) if np.any(np.isfinite(ss)) else 1e-3)
        wgt = 1 / ss ** 2
        nm.time = float(np.sum(wgt * ts) / np.sum(wgt))
        if n_boot:
            B = np.array([boots[k] for k in ok])               # metódy × bootstrap
            Bw = np.where(np.isfinite(B), B, np.nan)
            wb = np.where(np.isfinite(Bw), wgt[:, None], 0.0)
            cb = np.nansum(np.nan_to_num(Bw) * wb, axis=0) / np.maximum(wb.sum(axis=0), 1e-300)
            cb = cb[wb.sum(axis=0) > 0]
            nm.sigma_stat = (float(1.4826 * np.median(np.abs(cb - np.median(cb)))) * beta * CAL) if len(cb) > 5 \
                else float(np.min(ss))
        else:
            nm.sigma_stat = float(np.min(ss))
        # rozptyl metód nad rámec bootstrapu (systematika tvaru – asymetria, trend): vážený, len prebytok
        if len(ts) >= 2:
            chi = np.sum(wgt * (ts - nm.time) ** 2) / (len(ts) - 1) / np.mean(wgt)
            nm.sigma_sys = float(np.sqrt(max(chi - np.mean(ss ** 2), 0.0)))
        else:
            nm.sigma_sys = 0.0
        nm.sigma = float(np.hypot(nm.sigma_stat, nm.sigma_sys))
        if getattr(nm, "trend_pref", False) and np.isfinite(nm.trend_shift):
            # dáta podporujú trend → jeho vplyv na čas je reálna neistota (umelé EW: trend 0.08 mag/noc = +5 min)
            nm.sigma = float(np.hypot(nm.sigma, 0.5 * abs(nm.trend_shift)))
            nm.note = (nm.note + " trend").strip()
    if P and T0 is not None and np.isfinite(nm.time):
        ph = ((nm.time - T0) / P) % 1.0
        nm.kind = "s" if abs(ph - phII) < min(ph, 1 - ph) else "p"
    return nm


def method_label(nm: NightMinimum) -> str:
    """Popis metódy času minima z noci: vážený priemer použitých metód, napr. night:kvw+bis+mik."""
    ok = [k for k, r in (nm.results or {}).items() if getattr(r, "ok", False)]
    return "night:" + "+".join(ok) if ok else "night"


def night_minima(t, y, e=None, kind="mag", fr=None, P=None, T0=None, phII=0.5, min_points=12, n_boot=40):
    """Celý postup: nájdi minimá, zmeraj úplné; neúplné sa vrátia s complete=False (bez merania)."""
    out = locate(t, y, e, kind, P, min_points)
    for nm in out:
        if nm.complete:
            measure(nm, t, y, e, kind, fr, P, T0, phII, n_boot=n_boot)
    return out


# ------------------------------------------------------------------ dávka: priečinok kriviek z jednej noci
def read_curve(path):
    """Načíta krivku jedného súboru (hlavička VYVAR/AAVSO/stĺpce) → (meno hviezdy, typ, Dataset)."""
    import os
    from . import io
    lines = io.read_lines(path)
    spec = io.guess_spec(lines)
    ds = io.build_dataset(lines, spec, source=os.path.basename(path))
    if len(ds.t) < 5 or not np.any(np.isfinite(ds.y)):
        raise ValueError("no numeric data")
    meta = io.header_meta(lines)
    name = meta.get("name") or spec.name or os.path.splitext(os.path.basename(path))[0]
    return name, meta.get("var_type") or getattr(spec, "var_type", "") or "", ds


def eph_oc(T, P, T0, phII=0.5):
    """O−C času T voči efemeríde (P, T0); typ p/s podľa bližšej fázy. Vracia (typ, epocha E, O−C [d])."""
    if not (P and np.isfinite(P) and P > 0 and T0 and np.isfinite(T0)):
        return "", float("nan"), float("nan")
    ph = (T - T0) / P
    Ep = np.round(ph); Es = np.round(ph - phII) + phII
    if abs(ph - Ep) <= abs(ph - Es):
        return "p", float(Ep), float((ph - Ep) * P)
    return "s", float(Es), float((ph - Es) * P)


def batch_files(paths, lookup=None, cb=None, n_boot=40):
    """Minimá zo všetkých súborov (každý súbor = iná hviezda toho istého poľa/noci). lookup(meno) → dict
    s 'period','epoch' (napr. VSX) alebo None. Vracia zoznam dict (star, file, type, nm, P, T0, kind, E, oc, error)."""
    out = []
    for k, p in enumerate(paths):
        try:
            name, vtype, ds = read_curve(p)
        except Exception as ex:  # noqa: BLE001
            out.append({"star": p, "file": p, "type": "", "nm": None, "error": str(ex), "data": None})
            if cb:
                cb((k + 1) / len(paths))
            continue
        eph = None
        if lookup is not None:
            try:
                eph = lookup(name)
            except Exception:  # noqa: BLE001
                eph = None
        P = eph.get("period") if isinstance(eph, dict) else None
        T0 = eph.get("epoch") if isinstance(eph, dict) else None
        vtype = vtype or (eph.get("type") if isinstance(eph, dict) else "") or ""
        e = ds.e
        nms = night_minima(ds.t, ds.y, e, ds.value_kind, None, P, T0, 0.5, n_boot=n_boot)
        if not nms:
            out.append({"star": name, "file": p, "type": vtype, "nm": None, "P": P, "T0": T0, "error": "",
                        "data": (ds.t, ds.y, e, ds.value_kind), "ts": ds.time_system})
        for nm in nms:
            kind, E, d = eph_oc(nm.time if np.isfinite(nm.time) else nm.t_guess, P, T0)
            out.append({"star": name, "file": p, "type": vtype, "nm": nm, "P": P, "T0": T0, "kind": kind,
                        "E": E, "oc": d, "error": "", "data": (ds.t, ds.y, e, ds.value_kind), "ts": ds.time_system})
        if cb:
            cb((k + 1) / len(paths))
    return out
