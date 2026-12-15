"""Periodický spline model fázovej krivky.

Kubický B-spline na kružnici (fáza 0..1), uzly ADAPTÍVNE: hustota uzlov ∝ |f''|^(1/3) z predbežného
modelu, takže úzke zákryty dostanú veľa uzlov a ploché maximum málo (rovnaký počet parametrov,
menšia chyba ako pri rovnomerných uzloch alebo Fourierovom rade).

Robustnosť:
  * počet uzlov K podľa BIC s korekciou červeného šumu (β z binovaných rezíduí) – nie ručne,
  * malá penalizácia 2. diferencií koeficientov (P-spline) – stabilita v medzerách fázy,
  * IRLS s Huberovými váhami – odľahlé body nepokazia tvar,
  * voliteľne doladenie periódy a posunu nulového bodu.

Oproti Fourierovmu radu: žiadne Gibbsove zvlnenie pri ostrých zákrytoch, lokálna zmena tvaru
neovplyvní zvyšok krivky. Oproti fenomenologickému modelu EB: nepredpokladá tvar (vhodné aj
pre RR Lyr, Cefeidy, eliptické premenné, škvrny).
"""
from __future__ import annotations

from ..i18n import tr as _tr

from dataclasses import dataclass, field

import numpy as np
from scipy.interpolate import BSpline

from .stats import huber_weights, safe_beta as _beta

DEGREE = 3


def _ext_knots(u):
    u = np.sort(np.mod(u, 1.0))
    return np.concatenate([u[-DEGREE:] - 1.0, u, u[:DEGREE + 1] + 1.0])


def periodic_basis(phase, knots):
    """Matica (n, K) periodických kubických B-splinov s uzlami `knots` (K hodnôt v 0..1)."""
    u = np.sort(np.mod(np.asarray(knots, float), 1.0))
    K = len(u)
    if K < DEGREE + 1:
        raise ValueError(_tr("e_knots"))
    tk = _ext_knots(u)
    x = np.mod(np.asarray(phase, float) - u[0], 1.0) + u[0]
    x = np.clip(x, tk[DEGREE], np.nextafter(tk[-DEGREE - 1], -np.inf))
    B = BSpline.design_matrix(x, tk, DEGREE).toarray()        # (n, K + 3)
    out = B[:, :K].copy()
    out[:, :DEGREE] += B[:, K:K + DEGREE]                       # zloženie periodických kópií
    return out


def _diff_penalty(K, order=2):
    """Cyklická matica diferencií rádu `order` (K × K)."""
    D = np.eye(K)
    for _ in range(order):
        D = D - np.roll(D, 1, axis=1)
    return D


def adaptive_knots(phase, y, w, K, n_pre=None, floor=0.15):
    """K uzlov s hustotou ∝ (|f''| + floor·mean)^(1/3) z predbežného rovnomerného splinu."""
    K = int(K)
    n_pre = n_pre or int(min(max(2 * K, 24), max(8, len(phase) // 6)))
    u0 = (np.arange(n_pre) + 0.5) / n_pre
    try:
        c, _ = _solve(periodic_basis(phase, u0), y, w, lam=1e-3)
    except Exception:  # noqa: BLE001
        return (np.arange(K) + 0.5) / K
    g = np.linspace(0, 1, 2000, endpoint=False)
    f = periodic_basis(g, u0) @ c
    d2 = np.abs(np.roll(f, -1) - 2 * f + np.roll(f, 1))
    # vyhladenie (kruhové) a podlaha, aby ploché časti nezostali bez uzlov
    ker = np.ones(21) / 21
    d2 = np.convolve(np.concatenate([d2[-10:], d2, d2[:10]]), ker, mode="valid")[:len(g)]
    dens = (d2 + floor * np.mean(d2) + 1e-12) ** (1.0 / 3.0)
    cdf = np.cumsum(dens); cdf = cdf / cdf[-1]
    q = (np.arange(K) + 0.5) / K
    u = np.interp(q, cdf, g)
    # minimálny odstup uzlov (aby matica nebola singulárna)
    u = np.sort(u)
    dmin = 0.25 / K
    for i in range(1, K):
        if u[i] - u[i - 1] < dmin:
            u[i] = u[i - 1] + dmin
    return np.mod(u, 1.0)


def _solve(B, y, w, lam=1e-4, extra=None):
    """Vážené LS s P-spline penalizáciou; extra = ďalšie stĺpce (konštanta, posuny sád)."""
    K = B.shape[1]
    X = B if extra is None else np.column_stack([B, extra])
    sw = np.sqrt(w)
    A = X * sw[:, None]
    D = _diff_penalty(K)
    scale = float(np.sum(A[:, :K] ** 2) / K) if K else 1.0
    P = np.zeros((X.shape[1], X.shape[1]))
    P[:K, :K] = lam * scale * (D.T @ D)
    M = A.T @ A + P
    c = np.linalg.solve(M + 1e-12 * np.eye(len(M)) * np.trace(M) / len(M), A.T @ (y * sw))
    # efektívny počet parametrov (stopa „hat“ matice)
    try:
        edf = float(np.trace(np.linalg.solve(M, A.T @ A)))
    except np.linalg.LinAlgError:
        edf = float(X.shape[1])
    return c, edf


@dataclass
class SplineFit:
    period: float
    t0: float
    knots: np.ndarray
    coef: np.ndarray
    level: float
    rms: float
    bic: float
    edf: float
    beta: float = 1.0
    adaptive: bool = True
    tried: list = field(default_factory=list)     # (K, BIC)

    @property
    def K(self):
        return len(self.knots)

    def phase_curve(self, phase):
        return periodic_basis(phase, self.knots) @ self.coef + self.level

    def __call__(self, t):
        return self.phase_curve(np.mod((np.asarray(t, float) - self.t0) / self.period, 1.0))

    def model_with(self, t, P, T0):
        return self.phase_curve(np.mod((np.asarray(t, float) - T0) / P, 1.0))


def _fit_K(phase, y, w0, K, adaptive, robust, lam, n_iter=3):
    w = w0.copy()
    u = adaptive_knots(phase, y, w, K) if adaptive else (np.arange(K) + 0.5) / K
    B = periodic_basis(phase, u)
    for it in range(n_iter if robust else 1):
        # konštanta je v span-e periodických B-splinov (súčet = 1) → bez extra stĺpca
        c, edf = _solve(B, y, w, lam)
        r = y - B @ c
        if robust:
            w = huber_weights(r, 2.0, w0)
    return u, c, edf, r, w


def fit_spline(t, y, e=None, period=1.0, t0=None, K=None, adaptive=True, robust=True,
               k_grid=(6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96), lam=1e-4,
               red_noise=True) -> SplineFit:
    """Periodický spline; K=None → výber podľa BIC (s β červeného šumu)."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok]
    w0 = np.ones(len(t)) if e is None else 1.0 / np.maximum(np.asarray(e, float)[ok], 1e-9) ** 2
    w0 = w0 / np.mean(w0)
    t0 = float(t.min()) if t0 is None else float(t0)
    phase = np.mod((t - t0) / period, 1.0)
    level = float(np.median(y))
    yy = y - level
    n = len(t)
    if K is not None:
        grid = [int(K)]
    else:
        # nedovoliť viac uzlov, než koľko je obsadených fázových binov
        occ = np.unique(np.floor(phase * 400)).size
        grid = [k for k in k_grid if k <= max(6, min(n // 8, occ // 2))] or [6]
    best = None; tried = []
    beta = 1.0
    if red_noise and n > 200:
        # β z rezíduí bohatého modelu (podfitovaný model by β nafúkol)
        _, _, _, r_hi, _ = _fit_K(phase, yy, w0, grid[-1], adaptive, robust, lam)
        beta = _beta(t, r_hi)
    for k in grid:
        u, c, edf, r, w = _fit_K(phase, yy, w0, k, adaptive, robust, lam)
        neff = max(n / beta ** 2, edf + 2)
        chi = float(np.sum(w * r ** 2) / np.mean(w))
        bic = neff * np.log(max(chi, 1e-300) / n) + edf * np.log(neff)
        tried.append((k, bic))
        if best is None or bic < best[0]:
            best = (bic, u, c, edf, r, w)
        elif len(tried) >= 3 and bic > best[0] + 10 and k > 2 * len(best[1]):
            break
    bic, u, c, edf, r, w = best
    rms = float(np.sqrt(np.average(r ** 2, weights=w)))
    return SplineFit(period=float(period), t0=t0, knots=u, coef=c, level=level, rms=rms, bic=float(bic),
                     edf=float(edf), beta=float(beta), adaptive=adaptive, tried=tried)


def refine_period(t, y, e, period, t0=None, rel=2e-4, n_grid=41, K=None, **kw):
    """Doladenie periódy: χ² splinu (s pevným K) na mriežke okolo P a parabola v minime."""
    t = np.asarray(t, float)
    base = fit_spline(t, y, e, period, t0, K=K, **kw)
    span = max(t.max() - t.min(), period)
    dP = min(rel * period, 0.5 * period ** 2 / span)
    Pc = period; Ps_all = []; chi_all = []
    for stage in range(3):                       # hrubá mriežka → 2× zjemnenie okolo minima
        Ps = Pc + np.linspace(-dP, dP, n_grid)
        chi = np.array([fit_spline(t, y, e, P, t0, K=base.K, red_noise=False, **kw).rms for P in Ps])
        Ps_all.append(Ps); chi_all.append(chi)
        i = int(np.argmin(chi))
        Pc = Ps[i]
        if 0 < i < len(Ps) - 1:
            a, b, c = chi[i - 1], chi[i], chi[i + 1]
            den = a - 2 * b + c
            if den > 0:
                Pc = Ps[i] + 0.5 * (a - c) / den * (Ps[1] - Ps[0])
        dP = 3 * (Ps[1] - Ps[0])
    Pb = Pc
    Ps = np.concatenate(Ps_all); chi = np.concatenate(chi_all)
    o = np.argsort(Ps); Ps, chi = Ps[o], chi[o]
    return fit_spline(t, y, e, Pb, t0, K=base.K, **kw), Ps, chi
