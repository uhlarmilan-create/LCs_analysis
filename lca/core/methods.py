"""Metódy hľadania periódy (fáza 1).

Každá metóda vracia PeriodogramResult so štatistikou na mriežke frekvencií a
príznakom better = "max" (vrchol = perióda) alebo "min" (údolie = perióda).

Implementované podľa pôvodných článkov:
- GLS / multiharmonický GLS ... Zechmeister & Kürster 2009 (astropy)
- BGLS .................... Mortier a kol. 2015, A&A 573, A101
- DFT (amplitúdové spektrum)  Deeming 1975
- PDM ..................... Stellingwerf 1978, ApJ 224, 953 (biny + prekryvy)
- AoV (fázové biny) ....... Schwarzenberg-Czerny 1989, MNRAS 241, 153
- ANOVA (multiharm. AoV) .. Schwarzenberg-Czerny 1996, ApJ 460, L107
- Lafler-Kinman ........... Lafler & Kinman 1965, ApJS 11, 216
- BLS ..................... Kovács, Zucker & Mazeh 2002 (astropy BoxLeastSquares)
- CLEAN ................... Roberts, Lehár & Dreher 1987, AJ 93, 968
- spektrálne okno ......... Deeming 1975
"""
from __future__ import annotations

from ..i18n import tr as _tr

from typing import Callable, Optional

import numpy as np

from . import parallel
from .period import (PeriodogramResult, baseline, default_range, find_peaks,
                     frequency_grid, gls, sine_amplitude)

CHUNK_ELEMS = 3_000_000
PAR_MIN_ELEMS = 4_000_000        # menšie úlohy sa počítajú sériovo (réžia procesov sa neoplatí)

METHODS = {
    # kľúč: (názov, better, používa chyby, poznámka)
    "gls": ("GLS", "max", True, "sínusový model, chyby ako váhy"),
    "gls_multi": ("GLS multiharm.", "max", True, "Fourierov rad s n harmonickými"),
    "anova": ("ANOVA (S-C 1996)", "max", True, "F-štatistika multiharm. modelu"),
    "bgls": ("BGLS", "max", True, "relatívna pravdepodobnosť (log)"),
    "dft": ("DFT (Deeming)", "max", False, "amplitúdové spektrum"),
    "pdm": ("PDM (Stellingwerf)", "min", False, "θ, biny s prekryvom"),
    "aov": ("AoV (S-C 1989)", "max", False, "fázové biny, F-štatistika"),
    "lk": ("Lafler-Kinman", "min", False, "dĺžka struny θ"),
    "bls": ("BLS", "max", True, "box model – zákryty, tranzity"),
    "clean": ("CLEAN (Roberts 1987)", "max", False, "dekonvolúcia okna"),
}


def _prep(t, y, e):
    t = np.asarray(t, float); y = np.asarray(y, float)
    e = None if e is None else np.asarray(e, float)
    return t - np.floor(t.min()), y, e


def _chunks(nf, n):
    step = max(1, CHUNK_ELEMS // max(n, 1))
    for i in range(0, nf, step):
        yield slice(i, min(nf, i + step))


def _progress(cb, frac):
    if cb is not None and cb(frac) is False:
        raise InterruptedError("zrušené")


def _run(kernel, freq, cost, args, cb=None, dtype=float, frac=(0.0, 1.0)):
    """Spočíta kernel(freq_časť, *args) pre celú mriežku – na viacerých jadrách, ak sa to oplatí.
    cost = počet prvkov poľa na jednu frekvenciu (pre veľkosť blokov)."""
    freq = np.asarray(freq, float)
    nf = len(freq)
    a0, a1 = frac
    if nf * cost < PAR_MIN_ELEMS or parallel.workers() <= 1:
        out = np.empty(nf, dtype)
        for sl in _chunks(nf, cost):
            out[sl] = kernel(freq[sl], *args)
            _progress(cb, a0 + (a1 - a0) * sl.stop / nf)
        return out
    nparts = max(parallel.workers() * 3, int(np.ceil(nf * cost / CHUNK_ELEMS)))
    parts = parallel.pmap(kernel, [(freq[a:b],) + tuple(args) for a, b in parallel.split(nf, nparts)],
                          cb, frac)
    return np.concatenate(parts).astype(dtype, copy=False)


# ---------------------------------------------------------------- BGLS
def _k_bgls(freq, t, y, w):
    W = w.sum(); bigY = np.sum(w * y)
    out = np.empty(len(freq))
    for sl in _chunks(len(freq), len(t)):
        x = 2 * np.pi * np.outer(freq[sl], t)
        th = 0.5 * np.arctan2(np.sum(w * np.sin(2 * x), 1), np.sum(w * np.cos(2 * x), 1))
        xs = x - th[:, None]
        c, s = np.cos(xs), np.sin(xs)
        YC, YS = (w * y * c).sum(1), (w * y * s).sum(1)
        C, S = (w * c).sum(1), (w * s).sum(1)
        CC, SS = (w * c * c).sum(1), (w * s * s).sum(1)
        K = (C ** 2 * SS + S ** 2 * CC - W * CC * SS) / (2 * CC * SS)
        L = (bigY * CC * SS - C * YC * SS - S * YS * CC) / (CC * SS)
        M = (YC ** 2 * SS + YS ** 2 * CC) / (2 * CC * SS)
        out[sl] = np.log(1 / np.sqrt(CC * SS * np.abs(K))) + (M - L ** 2 / (4 * K))
    return out


def bgls_power(t, y, e, freq, cb=None, raw=False):
    """log10 relatívnej pravdepodobnosti, maximum = 0 (Mortier a kol. 2015, rov. 13–17).
    raw=True vráti nenormované log10 p (na skladanie viacerých mriežok)."""
    if e is None:
        e = np.full(len(y), np.std(np.diff(y)) / np.sqrt(2) or 1.0)
    w = 1.0 / e ** 2
    out = _run(_k_bgls, freq, 12 * len(t), (t, y, w), cb) / np.log(10)
    return out if raw else out - out.max()


# ---------------------------------------------------------------- DFT
def _k_dft(freq, t, yc):
    n = len(t); out = np.empty(len(freq))
    for sl in _chunks(len(freq), n):
        ph = 2 * np.pi * np.outer(freq[sl], t)
        re = (yc * np.cos(ph)).sum(1); im = (yc * np.sin(ph)).sum(1)
        out[sl] = 2.0 / n * np.hypot(re, im)
    return out


def dft_amplitude(t, y, freq, cb=None):
    return _run(_k_dft, freq, 4 * len(t), (t, y - y.mean()), cb)


def _k_window(freq, t):
    n = len(t); out = np.empty(len(freq))
    for sl in _chunks(len(freq), n):
        ph = 2 * np.pi * np.outer(freq[sl], t)
        out[sl] = np.hypot(np.cos(ph).sum(1), np.sin(ph).sum(1)) / n
    return out


def spectral_window(t, freq, cb=None):
    """Amplitúda spektrálneho okna |W(f)| (1 = plná odozva)."""
    return _run(_k_window, freq, 4 * len(t), (t,), cb)


# ---------------------------------------------------------------- binned (PDM, AoV)
def _bin_sums(phase, y, nb, offset):
    """Súčty v binoch pre maticu fáz (nf × n). Vracia počty, Σy, Σy² tvaru (nf, nb)."""
    nf, n = phase.shape
    b = np.floor(np.mod(phase + offset, 1.0) * nb).astype(np.int64)
    b = np.minimum(b, nb - 1) + (np.arange(nf) * nb)[:, None]
    flat = b.ravel()
    cnt = np.bincount(flat, minlength=nf * nb).reshape(nf, nb)
    yy = np.broadcast_to(y, (nf, n)).ravel()
    s1 = np.bincount(flat, weights=yy, minlength=nf * nb).reshape(nf, nb)
    s2 = np.bincount(flat, weights=yy * yy, minlength=nf * nb).reshape(nf, nb)
    return cnt, s1, s2


def pdm_theta(t, y, freq, nbins=10, ncovers=2, cb=None):
    """Stellingwerf (1978): θ = s² / σ², s² = Σ(n_j−1)s_j² / (Σn_j − M), M = počet použitých binov."""
    return _run(_k_pdm, freq, 6 * len(t) * ncovers, (t, y, nbins, ncovers), cb)


def _k_pdm(freq, t, y, nbins, ncovers):
    var = np.var(y, ddof=1); out = np.empty(len(freq))
    for sl in _chunks(len(freq), len(t) * ncovers):
        ph = np.outer(freq[sl], t)
        num = np.zeros(sl.stop - sl.start); den = np.zeros_like(num)
        for c in range(ncovers):
            cnt, s1, s2 = _bin_sums(ph, y, nbins, c / (nbins * ncovers))
            ok = cnt > 1
            ss = np.where(ok, s2 - s1 ** 2 / np.where(cnt > 0, cnt, 1), 0.0)   # Σ(n_j−1)s_j²
            num += ss.sum(1); den += np.where(ok, cnt, 0).sum(1) - ok.sum(1)
        out[sl] = (num / np.maximum(den, 1)) / var
    return out


def aov_theta(t, y, freq, nbins=10, cb=None):
    """Schwarzenberg-Czerny (1989): Θ = [Σ n_j(ȳ_j−ȳ)²/(r−1)] / [ΣΣ(y−ȳ_j)²/(N−r)]."""
    return _run(_k_aov, freq, 6 * len(t), (t, y, nbins), cb)


def _k_aov(freq, t, y, nbins):
    n = len(t); ybar = y.mean(); out = np.empty(len(freq))
    for sl in _chunks(len(freq), n):
        cnt, s1, s2 = _bin_sums(np.outer(freq[sl], t), y, nbins, 0.0)
        ok = cnt > 0
        r = ok.sum(1)
        mean_j = np.where(ok, s1 / np.where(ok, cnt, 1), 0.0)
        between = np.sum(np.where(ok, cnt * (mean_j - ybar) ** 2, 0.0), 1)
        within = np.sum(np.where(ok, s2 - cnt * mean_j ** 2, 0.0), 1)
        out[sl] = (between / np.maximum(r - 1, 1)) / (within / np.maximum(n - r, 1))
    return out


def lafler_kinman(t, y, freq, cb=None):
    """θ = Σ(y_{i+1}−y_i)² / Σ(y_i−ȳ)² pre body zoradené podľa fázy (vrátane prechodu 1→0)."""
    return _run(_k_lk, freq, 8 * len(t), (t, y), cb)


def _k_lk(freq, t, y):
    den = np.sum((y - y.mean()) ** 2); out = np.empty(len(freq))
    for sl in _chunks(len(freq), len(t) * 4):
        ph = np.mod(np.outer(freq[sl], t), 1.0)
        o = np.argsort(ph, axis=1)
        ys = y[o]
        d = np.diff(ys, axis=1, append=ys[:, :1])
        out[sl] = np.sum(d * d, 1) / den
    return out


# ---------------------------------------------------------------- ANOVA (multiharm.)
def _k_anova(freq, t, y, e, nterms):
    from astropy.timeseries import LombScargle
    ls = LombScargle(t, y, e, nterms=nterms, fit_mean=True, center_data=True)
    d = np.diff(freq)
    regular = len(freq) > 2 and np.allclose(d, d[0], rtol=1e-6, atol=0)
    return ls.power(freq, method="fastchi2" if regular else "chi2", normalization="standard")


def anova_power(t, y, e, freq, nterms=2, cb=None):
    """Schwarzenberg-Czerny (1996): Θ = (N−2n−1)/(2n) · p/(1−p), p = redukcia χ² multiharm. modelom."""
    freq = np.asarray(freq, float)
    d = np.diff(freq)
    if len(freq) > 2 and np.allclose(d, d[0], rtol=1e-6, atol=0):
        p = _k_anova(freq, t, y, e, nterms)      # pravidelná mriežka: rýchla FFT metóda, delenie sa neoplatí
        _progress(cb, 1.0)
    else:
        p = _run(_k_anova, freq, 40 * nterms * len(t), (t, y, e, nterms), cb)
    p = np.clip(p, 0, 1 - 1e-12)
    n = len(t)
    return (n - 2 * nterms - 1) / (2 * nterms) * p / (1 - p)


# ---------------------------------------------------------------- BLS
def bls_durations(lo, pmin, qmax=0.25, step=1.6, nmax=14):
    """Geometrická mriežka trvaní zákrytu od lo po qmax·pmin (krok ≤ 1.6× → strata S/N < ~6 %)."""
    hi = qmax * pmin
    if hi <= lo:
        return np.array([lo])
    n = int(min(nmax, max(3, np.ceil(np.log(hi / lo) / np.log(step)) + 1)))
    return np.geomspace(lo, hi, n)


def _k_bls(freq, t, yy, e, durations):
    """durations = pole trvaní, alebo ('auto', lo): trvania sa volia po oktávach periódy – dlhé periódy
    potrebujú dlhé zákryty (KIC 8410637: P = 408 d, zákryt 2.2 d; pevná mriežka podľa najkratšej
    periódy by mala len 0.04–0.05 d a zákryt by nenašla)."""
    from astropy.timeseries import BoxLeastSquares
    bls = BoxLeastSquares(t, yy, e)
    P = 1.0 / np.asarray(freq, float)
    if not (isinstance(durations, tuple) and durations[0] == "auto"):
        return np.asarray(bls.power(P, durations, objective="snr").power)
    lo = durations[1]
    out = np.empty(len(P))
    o = np.argsort(P); Ps = P[o]
    i = 0
    while i < len(Ps):
        j = int(np.searchsorted(Ps, 2.0 * Ps[i], side="left")); j = max(j, i + 1)
        d = bls_durations(lo, Ps[i])
        d = d[d < Ps[i]]
        out[o[i:j]] = np.asarray(bls.power(Ps[i:j], d, objective="snr").power)
        i = j
    return out


def bls_power(t, y, e, freq, kind="mag", durations=None, cb=None):
    yy = -y if kind == "mag" else y        # BLS hľadá poklesy toku; magnitúda rastie pri zákryte
    periods = np.sort(1.0 / freq)
    if durations is None:
        dt = np.median(np.diff(np.sort(t)))
        lo = max(2 * dt, 1e-3)
        if 0.25 * periods.min() <= lo:
            raise ValueError(_tr("e_bls_fmax"))
        durations = ("auto", lo)
    fr_sorted = np.sort(np.asarray(freq, float))
    pw = _run(_k_bls, fr_sorted, 40 * len(t), (t, yy, e, durations), cb)
    return pw


# ---------------------------------------------------------------- CLEAN
def _k_ft(freq, t, vals):
    n = len(t); out = np.empty(len(freq), complex)
    for sl in _chunks(len(freq), n):
        out[sl] = (vals * np.exp(-2j * np.pi * np.outer(freq[sl], t))).sum(1) / n
    return out


def clean_spectrum(t, y, fmax, oversample=10.0, gain=0.5, n_iter=200, cb=None):
    """CLEAN podľa Roberts, Lehár & Dreher (1987). Vracia (freq ≥ 0, amplitúda vyčisteného spektra)."""
    T = baseline(t); df = 1.0 / (oversample * T)
    M = int(np.ceil(fmax / df))
    if 4 * M + 1 > 2_000_000:
        raise ValueError(_tr("e_clean_grid"))
    n = len(t); yc = y - y.mean()
    if (6 * M + 2) * n > 4e9:
        raise ValueError(_tr("e_clean_big", nf=6 * M + 2, n=n))
    fd = df * np.arange(-M, M + 1)
    fw = df * np.arange(-2 * M, 2 * M + 1)

    def ft(vals, f, frac0, frac1):
        return _run(_k_ft, f, 6 * n, (t, vals), cb, dtype=complex, frac=(frac0, frac1))

    D = ft(yc, fd, 0.0, 0.3)
    W = ft(np.ones(n), fw, 0.3, 0.8)
    R = D.copy(); comps = np.zeros(len(fd), complex)
    for it in range(n_iter):
        p = M + np.argmax(np.abs(R[M:]))          # len f ≥ 0
        if p == M:
            break
        j = p - M                                  # index frekvencie f_p
        w2 = W[2 * M + 2 * j]
        alpha = (R[p] - np.conj(R[p]) * w2) / (1 - abs(w2) ** 2)
        c = gain * alpha
        comps[p] += c; comps[2 * M - p] += np.conj(c)
        idx = np.arange(len(fd)) - M
        R -= c * W[2 * M + idx - j] + np.conj(c) * W[2 * M + idx + j]
        if it % 20 == 0:
            _progress(cb, 0.8 + 0.2 * it / n_iter)
    # čistý lúč: gauss s FWHM hlavného laloka okna
    absW = np.abs(W[2 * M:])
    half = np.argmax(absW < 0.5) if np.any(absW < 0.5) else 1
    sigma = max(half, 1) / 1.1774
    k = np.arange(-int(5 * sigma) - 1, int(5 * sigma) + 2)
    beam = np.exp(-0.5 * (k / sigma) ** 2)
    C = np.convolve(comps, beam, mode="same") + R
    return fd[M:], 2 * np.abs(C[M:])


# ---------------------------------------------------------------- dvojstupňové hľadanie (dlhé rady s medzerami)
TWO_STAGE_METHODS = ("bgls", "dft", "pdm", "aov", "lk", "anova", "bls")
TWO_STAGE_ELEMS = 1.5e9        # nf · N, od ktorého sa oplatí (inak plná mriežka)
BLOCK_GAP = 5.0                # d – medzera, ktorá delí bloky (sektory, sezóny)


def blocks(t, gap=BLOCK_GAP, min_pts=20):
    """Súvislé bloky dát (indexy) oddelené medzerou > gap."""
    o = np.argsort(t); ts = t[o]
    cut = np.where(np.diff(ts) > gap)[0] + 1
    return [o[a:b] for a, b in zip(np.r_[0, cut], np.r_[cut, len(t)]) if b - a >= min_pts]


def two_stage_grid(method, t, y, e, fmin, fmax, oversample, better, cb=None, k_cand=12, **kw):
    """Hrubá mriežka podľa najdlhšieho bloku (nekoherentný súčet štatistík po blokoch =
    hladká obálka bez aliasového hrebeňa) → plná jemná mriežka len okolo k_cand kandidátov.
    Vracia (freq, stat) alebo None, ak sa to neoplatí."""
    T = baseline(t)
    n_full = int((fmax - fmin) * oversample * T)
    if n_full * len(t) < TWO_STAGE_ELEMS:
        return None
    bl = blocks(t)
    Tseg = max((float(np.ptp(t[b])) for b in bl), default=0.0)
    if len(bl) < 2 or Tseg > T / 4:
        # súvislé dlhé dáta (Kepler 4 roky, len krátke medzery) → umelé úseky dĺžky L pre hrubú mriežku
        # (bez toho plná mriežka ~3·10⁵ frekvencií × 6·10⁴ bodov = desiatky minút)
        L = float(np.clip(T / 8, 10.0, 50.0))
        nb = []
        for b in bl:
            tb = t[b]; n = int(np.ceil(np.ptp(tb) / L)) if np.ptp(tb) > L else 1
            k = np.minimum(((tb - tb.min()) / (np.ptp(tb) / n if n > 1 else 1.0)).astype(int), n - 1)
            nb += [b[k == j] for j in range(n) if (k == j).sum() >= 20]
        bl = nb
        if len(bl) < 2:
            return None
        Tseg = max(float(np.ptp(t[b])) for b in bl)
        if Tseg <= 0 or Tseg > T / 4:
            return None
    # 1) hrubo: každý blok zvlášť, vážený priemer štatistiky (BGLS: súčet log p)
    fc = frequency_grid(np.array([0.0, Tseg]), fmin, fmax, oversample)
    acc = np.zeros(len(fc)); wsum = 0.0
    # Lafler-Kinman je pri hustých dátach extrémne ostrý (struna citlivá na malé rozmazanie fázy),
    # hrubá mriežka by pík minula → kandidátov hľadá tolerantnejšie PDM (rovnaký princíp, θ-min)
    cm = "pdm" if method == "lk" else method
    for i, b in enumerate(bl):
        fn = stat_function(cm, t[b], y[b], None if e is None else e[b], **kw)
        sub = None if cb is None else (lambda fr, i=i: cb(0.5 * (i + fr) / len(bl)))
        st = np.asarray(fn(fc, sub), float)
        if method == "bgls":
            acc += st
        else:
            acc += len(b) * st; wsum += len(b)
    if wsum:
        acc /= wsum
    score = acc if METHODS[cm][1] == "max" else -acc
    cand = find_peaks(fc, score, k_cand, min_sep=1.0 / Tseg)
    # 2) jemne: plné dáta, krok 1/(ov·T), okno ±1.5/Tseg okolo každého kandidáta
    df = 1.0 / (oversample * T); half = 1.5 / Tseg
    wins = [(max(fmin, p.frequency - half), min(fmax, p.frequency + half)) for p in cand]
    # periódy dlhšie než úsek hrubá mriežka nerozlíši → nízke frekvencie vždy na plnej mriežke (lacné)
    wins = sorted(wins + [(fmin, min(fmax, max(fmin, 2.0 / Tseg)))])
    merged = []
    for a, b in wins:
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    fn = stat_function(method, t, y, e, **kw)
    ff, ss = [], []
    for j, (a, b) in enumerate(merged):
        f = a + df * np.arange(int(np.ceil((b - a) / df)) + 1)
        sub = None if cb is None else (lambda fr, j=j: cb(0.5 + 0.5 * (j + fr) / len(merged)))
        ff.append(f); ss.append(np.asarray(fn(f, sub), float))
    ff = np.concatenate(ff); ss = np.concatenate(ss)
    # mimo okien ukáž hrubú obálku preškálovanú na úroveň plných dát (len na graf)
    out_mask = np.ones(len(fc), bool)
    for a, b in merged:
        out_mask &= ~((fc >= a) & (fc <= b))
    if method == "bgls" or cm != method:
        # obálka mimo okien len na graf: prenes na úroveň plnej štatistiky
        if cm != method:
            acc = np.full(len(acc), float(np.nanmedian(ss)))
        else:
            acc = acc * (np.nanmedian(ss) / np.nanmedian(acc) if np.nanmedian(acc) else 1.0)
    freq = np.concatenate([fc[out_mask], ff]); stat = np.concatenate([acc[out_mask], ss])
    o = np.argsort(freq)
    return freq[o], stat[o], dict(n_coarse=len(fc), n_fine=len(ff), n_full=n_full, Tseg=Tseg, n_blocks=len(bl))


# ---------------------------------------------------------------- spoločné rozhranie
def stat_function(method, t, y, e, kind="mag", nterms=2, nbins=10, ncovers=2):
    """Funkcia freq -> štatistika pre danú metódu (t už posunuté k malým číslam)."""
    if method in ("gls", "gls_multi"):
        from astropy.timeseries import LombScargle
        k = 1 if method == "gls" else nterms
        ls = LombScargle(t, y, e, nterms=k, fit_mean=True, center_data=True)
        return lambda f, cb=None: ls.power(f, method="cython" if k == 1 else "chi2")
    if method == "bgls":
        return lambda f, cb=None: bgls_power(t, y, e, f, cb, raw=True)     # nenormované; normuje run()
    if method == "dft":
        return lambda f, cb=None: dft_amplitude(t, y, f, cb)
    if method == "pdm":
        return lambda f, cb=None: pdm_theta(t, y, f, nbins, ncovers, cb)
    if method == "aov":
        return lambda f, cb=None: aov_theta(t, y, f, nbins, cb)
    if method == "lk":
        return lambda f, cb=None: lafler_kinman(t, y, f, cb)
    if method == "anova":
        return lambda f, cb=None: anova_power(t, y, e, f, nterms, cb)
    if method == "bls":
        return lambda f, cb=None: bls_power(t, y, e, f, kind, cb=cb)
    return None


def safe_fmax(t, fmax=None, method=None):
    """Horná hranica pre robustné hľadanie: string/bin metódy dávajú falošné minimá pri
    f ≈ j/(m·Δt) (Δt = kadencia), preto max. 0.1/Δt. Lafler-Kinman ešte prísnejšie 0.05/Δt:
    pri f = 0.1/Δt sú susedia vo fáze body vzdialené 10 kadencií a hladký signál (EB s P ~ 1 d)
    dá menšiu „strunu“ než správna perióda (S1 Cas, Y Cyg: LK skončil na hornej hranici)."""
    from .period import cadence
    dt, regular = cadence(t)
    # pri nepravidelných dátach nie je pravidelná kadencia, ktorá by dávala falošné minimá
    cap = (0.05 if method == "lk" else 0.1) / dt if regular else 50.0
    _, dmax = default_range(t)
    f = dmax if fmax is None else fmax
    return float(min(f, max(cap, 2.0 / baseline(t) if baseline(t) > 0 else cap)))


def run(method, t, y, e=None, fmin=None, fmax=None, oversample=10.0, kind="mag",
        nterms=2, nbins=10, ncovers=2, use_errors=True, n_peaks=20, cb: Optional[Callable] = None,
        clean_iter=200, clean_gain=0.5):
    """Spustí metódu na mriežke a vráti PeriodogramResult so spresnenými píkmi a odhadmi chyby."""
    if method not in METHODS:
        raise ValueError(f"neznáma metóda {method}")
    name, better, uses_err, _ = METHODS[method]
    tr, y, e = _prep(t, y, e)
    e = e if (use_errors and uses_err) else None
    dfmin, dfmax = default_range(tr)
    fmin = dfmin if fmin is None else fmin
    fmax = dfmax if fmax is None else fmax
    if method in ("gls", "gls_multi"):
        r = gls(tr, y, e, fmin, fmax, oversample, 1 if method == "gls" else nterms, n_peaks)
        _progress(cb, 1.0)
        r.better = "max"
        _add_errors(r, tr, y, e)
        return r
    capped = None
    if method in ("pdm", "aov", "lk"):
        fs = safe_fmax(tr, fmax, method)
        if fs < fmax:
            capped, fmax = fmax, fs
        fmin = min(fmin, 0.5 * fmax)
    fn = stat_function(method, tr, y, e, kind, nterms, nbins, ncovers)
    two_stage = None; bgls_off = 0.0
    if method == "clean":
        freq, stat = clean_spectrum(tr, y, fmax, oversample, clean_gain, clean_iter, cb)
        m = freq >= fmin
        freq, stat = freq[m], stat[m]
    else:
        ts = None
        if method in TWO_STAGE_METHODS:
            ts = two_stage_grid(method, tr, y, e, fmin, fmax, oversample, better, cb,
                                kind=kind, nterms=nterms, nbins=nbins, ncovers=ncovers)
        if ts is not None:
            freq, stat, two_stage = ts
        else:
            freq = frequency_grid(tr, fmin, fmax, oversample)
            stat = fn(freq, cb)
            two_stage = None
        if method == "bgls":
            bgls_off = float(np.max(stat)); stat = stat - bgls_off
    T = baseline(tr)
    score = stat if better == "max" else -stat
    peaks = find_peaks(freq, score, n_peaks, min_sep=1.0 / T)
    step = 1.0 / (oversample * T)
    for ip, p in enumerate(peaks):
        if fn is not None and method == "lk" and ip < 10:
            # LK pík je pri hustých dátach užší ako krok mriežky → prehľadaj okolie ±1.5/T (susedné aliasy)
            ff = np.linspace(p.frequency - 1.5 / T, p.frequency + 1.5 / T, 601)
            ff = ff[ff > 0]
            p.frequency = float(ff[int(np.argmin(fn(ff)))])
            step_l = 3.0 / T / 600
            ff = np.linspace(p.frequency - step_l, p.frequency + step_l, 41)
            ss = -np.asarray(fn(ff), float)
            k = int(np.argmax(ss)); p.frequency, p.power = float(ff[k]), float(ss[k])
        elif fn is not None and method != "bgls":
            ff = np.linspace(p.frequency - step, p.frequency + step, 41)
            ff = ff[ff > 0]
            sv = np.asarray(fn(ff), float)
            if method == "bgls":
                sv = sv - bgls_off
            ss = sv if better == "max" else -sv
            k = int(np.argmax(ss))
            p.frequency, p.power = float(ff[k]), float(ss[k])
        elif 0 < np.searchsorted(freq, p.frequency) < len(freq) - 1:   # parabolická interpolácia
            i = int(np.argmin(np.abs(freq - p.frequency)))
            y0, y1, y2 = score[i - 1], score[i], score[i + 1]
            den = y0 - 2 * y1 + y2
            if den < 0:
                p.frequency = float(freq[i] + 0.5 * step * (y0 - y2) / den)
        p.power = float(p.power if better == "max" else -p.power)
    peaks.sort(key=lambda p: -p.power if better == "max" else p.power)
    uniq = []                       # po spresnení môžu dva píky skončiť na tej istej frekvencii
    for p in peaks:
        if not any(abs(p.frequency - q.frequency) < 0.5 / T for q in uniq):
            uniq.append(p)
    peaks = uniq
    label = name + (f" ({nterms} harm.)" if method == "anova" else "")
    r = PeriodogramResult(method=label, frequency=freq, power=stat, nterms=nterms, peaks=peaks,
                          n_points=len(tr), baseline=T)
    r.better = better
    r.fmax_capped = capped
    r.two_stage = two_stage
    if peaks:
        r.best_frequency = peaks[0].frequency
        r.amplitude = sine_amplitude(tr, y, r.best_frequency)
        r.sigma_f = lsq_sigma(tr, y, e, r.best_frequency, nterms if method in ("anova",) else 6)
        _add_errors(r, tr, y, e)
    return r


def lsq_sigma(t, y, e, f, nharm=6):
    """1σ chyba frekvencie z kovariancie nelineárneho fitu Fourierovým radom (nharm harmonických),
    škálovanej rezíduami. Pre sínusovku sa rovná M&O'D (1999), pre nesínusové krivky
    (zákryty, RR Lyr) je realistickejšia ako M&O'D z amplitúdy 1. harmonickej."""
    from .multifreq import fit
    try:
        T = float(t.max() - t.min())
        k = int(max(1, min(nharm, np.floor(0.45 * len(t) / 2))))
        sf = fit(t, y, None, [f], [k]).terms[0].sigma_f
        return float(sf) if sf and np.isfinite(sf) and sf < 1.0 / T else None
    except Exception:
        return None


def _add_errors(r, t, y, e):
    """Doplní neistotu frekvencie zo šírky píku (Schwarzenberg-Czerny 1991)."""
    r.sigma_f_sc = None
    if r.peaks and not r.method.startswith("BGLS"):
        try:
            r.sigma_f_sc = sc91_sigma(r.frequency, r.power, r.peaks[0].frequency, r.baseline,
                                      getattr(r, "better", "max"), r.peaks)
        except Exception:
            pass


def _score(stat, better):
    """Štatistika, kde šum ~ 0 a perióda = vrchol (θ-metódy: 1 − θ)."""
    return stat if better == "max" else 1.0 - stat


def mean_noise_level(freq, score, f0, T, peaks, width=None):
    """Priemerná úroveň šumu (MNPL) v okolí f0 mimo silných píkov a ich okolia."""
    width = width or 50.0 / T
    m = np.abs(freq - f0) < width
    for p in list(peaks)[:8]:
        m &= np.abs(freq - p.frequency) > 2.0 / T
    if m.sum() < 10:
        m = np.abs(freq - f0) > 2.0 / T
    return float(np.mean(score[m]))


def sc91_sigma(freq, stat, f0, T, better="max", peaks=()):
    """1σ chyba frekvencie = polovičná šírka píku na úrovni MNPL pod vrcholom
    (Schwarzenberg-Czerny 1991, rovnaký postup ako Peranso)."""
    s = _score(stat, better)
    i0 = int(np.argmin(np.abs(freq - f0)))
    top = s[i0]
    mnpl = mean_noise_level(freq, s, f0, T, peaks)
    if not (top > mnpl > -np.inf) or mnpl <= 0:
        return None
    level = top - mnpl
    il = i0
    while il > 0 and s[il] > level:
        il -= 1
    ir = i0
    while ir < len(s) - 1 and s[ir] > level:
        ir += 1
    if il == 0 or ir == len(s) - 1 or il == i0 or ir == i0:
        return None

    def cross(a, b):        # a pod úrovňou, b nad ňou
        return freq[a] + (level - s[a]) * (freq[b] - freq[a]) / (s[b] - s[a])
    return float(abs(cross(ir, ir - 1) - cross(il, il + 1)) / 2)
