"""Spoločné štatistické pomôcky: robustné (Huberove) váhy, červený šum, úseky dát, binovanie v čase,
vážené najmenšie štvorce. Používajú ich rozklad, spline, normalizácia, test dvojhviezdy aj konsenzus."""
import numpy as np


def huber_weights(r, c=3.0, w0=None):
    """Huberove váhy rezíduí r: 1 do c·σ (σ z MAD), nad tým c·σ/|r|. Voliteľne vynásobené váhami w0."""
    r = np.asarray(r, float)
    s = 1.4826 * np.median(np.abs(r - np.median(r)))
    if not s > 0:
        return np.ones(len(r)) if w0 is None else w0
    a = np.abs(r) / (c * s)
    h = np.where(a <= 1, 1.0, 1.0 / np.maximum(a, 1e-12))
    return h if w0 is None else w0 * h


def wlstsq(X, y, w):
    """Vážené najmenšie štvorce (w = 1/σ²)."""
    sw = np.sqrt(w)
    c, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    return c


def med_dt(t):
    """Medián kladných rozostupov (duplicitné časy – napr. dve sady v tom istom okamihu – nesmú dať 0)."""
    d = np.diff(np.sort(np.asarray(t, float)))
    d = d[d > 1e-9]
    return float(np.median(d)) if len(d) else 1e-3


def red_noise_beta(t, r, w=None, n_widths=6):
    """β = (rozptyl binovaných rezíduí) / (očakávaný pre biely šum), medián cez šírky binov
    od ~5 kadencií po ~0.3 d (Pont et al. 2006, Winn et al. 2008). β = 1 pre biely šum."""
    t = np.asarray(t, float); r = np.asarray(r, float)
    if len(t) < 50:
        return 1.0
    dt = med_dt(t)
    s1 = float(np.std(r))
    if not s1 > 0:
        return 1.0
    widths = np.geomspace(5 * dt, max(0.3, 6 * dt), n_widths)
    bs = []
    for wd in widths:
        k = np.floor((t - t.min()) / wd).astype(np.int64)
        _, inv, cnt = np.unique(k, return_inverse=True, return_counts=True)
        if len(cnt) < 10:
            continue
        mean = np.bincount(inv, r) / cnt
        good = cnt >= max(3, 0.5 * np.median(cnt))
        if good.sum() < 10:
            continue
        M = good.sum(); N = float(np.mean(cnt[good]))
        exp = s1 / np.sqrt(N) * np.sqrt(M / (M - 1.0))
        bs.append(np.std(mean[good]) / exp)
    return float(max(1.0, np.median(bs))) if bs else 1.0


def safe_beta(t, r):
    """red_noise_beta, pri akejkoľvek chybe 1 (biely šum)."""
    try:
        return max(1.0, float(red_noise_beta(t, r)))
    except Exception:  # noqa: BLE001
        return 1.0


def segment_labels(t, gap):
    """Index úseku pre každý bod (úseky oddelené medzerou > gap). Funguje aj pre nezoradené t."""
    t = np.asarray(t, float)
    if len(t) == 0:
        return np.zeros(0, int)
    o = np.argsort(t, kind="stable")
    lab = np.empty(len(t), int)
    lab[o] = np.concatenate([[0], np.cumsum(np.diff(t[o]) > gap)])
    return lab


def segment_indices(t, gap):
    """Zoznam polí indexov bodov v jednotlivých úsekoch (v časovom poradí)."""
    t = np.asarray(t, float)
    if len(t) == 0:
        return []
    o = np.argsort(t, kind="stable")
    cut = np.nonzero(np.diff(t[o]) > gap)[0] + 1
    return np.split(o, cut)


def time_bin(t, y, w, width):
    """Vážené priemery v časových binoch šírky width. Vracia (t_bin, y_bin, súčet váh v bine)."""
    t = np.asarray(t, float)
    k = np.floor((t - t.min()) / width).astype(np.int64)
    _, inv = np.unique(k, return_inverse=True)
    sw = np.bincount(inv, w)
    return np.bincount(inv, w * t) / sw, np.bincount(inv, w * y) / sw, sw
