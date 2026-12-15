"""Úpravy svetelnej krivky: detrend, outliery, binning, prevody tok/mag.

Všetky funkcie pracujú s numpy poliami a vracajú nové polia (vstupy nemenia).
"""
from __future__ import annotations

import numpy as np
from scipy.interpolate import UnivariateSpline
from scipy.ndimage import median_filter

from .stats import segment_indices as segments


def fit_trend(t, y, mask, method="poly", degree=1, smooth=None, w=None):
    """Trend cez aktívne body (mask) vyhodnotený vo všetkých t."""
    tt, yy = t[mask], y[mask]
    if len(tt) < max(3, degree + 2):
        return np.full_like(y, np.median(yy) if len(yy) else 0.0)
    t0 = tt.mean(); sc = max(tt.max() - tt.min(), 1e-9)
    if method == "poly":
        c = np.polyfit((tt - t0) / sc, yy, degree, w=None if w is None else w[mask])
        return np.polyval(c, (t - t0) / sc)
    if method == "spline":
        s = smooth if smooth is not None else len(tt) * np.var(yy - median_filter(yy, size=min(len(yy), 15)))
        sp = UnivariateSpline(tt, yy, k=3, s=s)
        return sp(t)
    raise ValueError(method)


def detrend(t, y, active, kind="mag", method="poly", degree=1, smooth=None, gap=None):
    """Odstráni trend; pri magnitúdach odčíta, pri toku delí. Úroveň (medián) sa zachová.
    gap: ak je zadané, trend sa fituje zvlášť pre každý úsek (napr. orbity TESS)."""
    y_new = y.copy(); trend = np.zeros_like(y)
    parts = segments(t, gap) if gap else [np.arange(len(t))]
    level = np.median(y[active]) if active.any() else np.median(y)
    for idx in parts:
        m = active[idx]
        if m.sum() < 3:
            trend[idx] = np.median(y[idx]); continue
        trend[idx] = fit_trend(t[idx], y[idx], m, method, degree, smooth)
    if kind == "flux":
        y_new = y / trend * level
    else:
        y_new = y - trend + level
    return y_new, trend


def robust_sigma(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) else np.nan


def running_median(t, y, window_days):
    """Bežiaci medián v časovom okne (pre nerovnomerné dáta)."""
    out = np.empty_like(y)
    lo = np.searchsorted(t, t - window_days / 2, "left")
    hi = np.searchsorted(t, t + window_days / 2, "right")
    for i in range(len(t)):
        out[i] = np.median(y[lo[i]:hi[i]])
    return out


def neighbor_median(t, y, window_days, k=3, local_poly=False):
    """Medián z ±k susedných bodov bez bodu samotného (len tých do window_days/2 od bodu). Pri hustých dátach (TESS) sleduje
    aj strmé zákryty a rýchle pulzácie (SX Phe: P = 79 min), ktoré bežiaci medián v okne 0.1 d vyhladí."""
    n = len(y)
    if n < 2 * k + 1:
        return running_median(t, y, window_days)
    pad_t = np.concatenate([np.full(k, np.nan), t, np.full(k, np.nan)])
    pad_y = np.concatenate([np.full(k, np.nan), y, np.full(k, np.nan)])
    from numpy.lib.stride_tricks import sliding_window_view as swv
    W_t = swv(pad_t, 2 * k + 1); W_y = swv(pad_y, 2 * k + 1).copy()
    W_y[~(np.abs(W_t - t[:, None]) <= window_days / 2)] = np.nan
    W_y[:, k] = np.nan      # bez samotného bodu: na monotónnom úseku by medián = bod a odchýlka = 0
    out = np.nanmedian(W_y, axis=1)
    bad = ~np.isfinite(out)
    out[bad] = y[bad]
    if not local_poly:
        return out
    # Lokálna parabola zo susedov (bez bodu): medián nestíha zakrivenie dna zákrytu pri riedkej kadencii
    # (binované 10 min Y Cyg: 7 % falošných outlierov, takmer všetky v zákryte). Berie sa bližšia z oboch
    # predpovedí – skutočný odľahlý bod je ďaleko od oboch, odľahlý sused pokazí len parabolu, nie medián.
    x = (W_t - t[:, None]) / max(window_days / 2, 1e-12)
    ok = np.isfinite(W_y)
    x = np.where(ok, x, 0.0); yy = np.where(ok, W_y, 0.0); w = ok.astype(float)
    S = [np.sum(w * x ** j, axis=1) for j in range(5)]
    M = np.stack([np.stack([S[0], S[1], S[2]], -1), np.stack([S[1], S[2], S[3]], -1),
                  np.stack([S[2], S[3], S[4]], -1)], -2)
    b = np.stack([np.sum(yy, axis=1), np.sum(yy * x, axis=1), np.sum(yy * x * x, axis=1)], -1)
    good = (w.sum(axis=1) >= 5) & ~bad
    if good.any():
        Mg = M[good]; sc = np.maximum(np.abs(Mg).max(axis=(1, 2)), 1e-300)
        try:
            c0 = np.linalg.solve(Mg / sc[:, None, None], (b[good] / sc[:, None])[..., None])[:, 0, 0]
        except np.linalg.LinAlgError:
            return out
        q = out.copy(); q[np.where(good)[0]] = c0
        fin = np.isfinite(q)
        pick = fin & (np.abs(y - q) < np.abs(y - out))
        out = np.where(pick, q, out)
    return out


SLOPE_FLOOR = 0.1


def find_outliers(t, y, active, method="running", window_days=0.1, k=4.0, iterations=3,
                  model=None):
    """Vráti masku outlierov (True = outlier) medzi aktívnymi bodmi.
    method='running': odchýlka od bežiaceho mediánu, prah k * robustná sigma (MAD).
    method='model': odchýlka od zadaného modelu (napr. Fourierov fit pri známej perióde)."""
    act = active.copy()
    out = np.zeros(len(y), bool)
    for _ in range(iterations):
        idx = np.where(act)[0]
        if len(idx) < 5:
            break
        if method == "model" and model is not None:
            ref = model[idx]
        else:
            ref = neighbor_median(t[idx], y[idx], window_days, local_poly=True)
        r = y[idx] - ref
        s = robust_sigma(r)
        if not np.isfinite(s) or s == 0:
            break
        if method != "model":
            # Lokálna robustná σ: bežiaci medián nestíha strmé časti krivky (zákryty EB) – tam sú odchýlky
            # susedných bodov veľké a súvislé, nie odľahlé. Y Cyg (zákryt 0.6 mag): globálna σ označila 27 %
            # bodov, s lokálnou σ len skutočné odľahlé body.
            s_loc = 1.4826 * neighbor_median(t[idx], np.abs(r - np.median(r)), 3.0 * window_days, k=7)
            s = np.maximum(s, s_loc)
            # Podlaha zo strmosti: na vetvách zákrytu (a v kontaktoch) parabola z ±3 susedov nesedí presne;
            # pri presných binovaných dátach (σ ≈ 0.2 mmag) by sa inak označili kontakty zákrytu.
            # Mimo zákrytu je |Δy| ≈ šum, takže podlaha nič nemení.
            ty, yy = t[idx], y[idx]
            dy = np.abs(np.diff(yy)) / np.maximum(np.diff(ty), 1e-12) * np.median(np.diff(ty))
            dy = np.concatenate([[dy[0]], np.minimum(dy[1:], dy[:-1]) if len(dy) > 1 else [], [dy[-1]]])[:len(yy)]
            s = np.maximum(s, SLOPE_FLOOR * neighbor_median(ty, dy, 3.0 * window_days, k=3))
        bad = np.abs(r) > k * s
        if not bad.any():
            break
        out[idx[bad]] = True
        act[idx[bad]] = False
    return out


def bin_time(t, y, e=None, width_days=0.01, min_points=1):
    """Binning podľa času. Chyba binu = vážená chyba priemeru (ak sú chyby),
    inak smerodajná odchýlka / sqrt(n)."""
    if len(t) == 0:
        return t, y, e
    edges_idx = np.floor((t - t[0]) / width_days).astype(np.int64)
    bt, by, be = [], [], []
    for b in np.unique(edges_idx):
        m = edges_idx == b
        n = m.sum()
        if n < min_points:
            continue
        if e is not None:
            w = 1 / e[m] ** 2
            by.append(np.sum(w * y[m]) / w.sum())
            be.append(max(np.sqrt(1 / w.sum()), (np.std(y[m], ddof=1) / np.sqrt(n)) if n > 1 else 0))
        else:
            by.append(np.mean(y[m]))
            be.append(np.std(y[m], ddof=1) / np.sqrt(n) if n > 1 else np.nan)
        bt.append(np.mean(t[m]))
    be = np.array(be)
    if not np.isfinite(be).any():
        be = None
    return np.array(bt), np.array(by), be


def flux_to_mag(f, ef=None, zp=0.0):
    f = np.asarray(f, float)
    m = np.where(f > 0, zp - 2.5 * np.log10(np.where(f > 0, f, 1)), np.nan)
    em = None if ef is None else 2.5 / np.log(10) * np.abs(ef / np.where(f > 0, f, np.nan))
    return m, em
