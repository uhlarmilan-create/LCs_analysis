"""Testy fázy 1: periodické metódy, multifrekvenčný fit, neistoty, významnosť, konsenzus.
Spustenie: python -m pytest tests  (alebo python tests/test_faza1.py)

Referencie sú nezávislé od testovaného kódu: priamočiare (pomalé) implementácie vzorcov
z pôvodných článkov, syntetické dáta so známymi parametrami a publikované periódy
XY Cet (2.78071392 d, arXiv:1103.1519) a AG Ari (1.963115 d, var.astro.cz).
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lca.core import consensus, methods, multifreq, significance  # noqa: E402

RNG = np.random.default_rng(7)


def _data(n=600, days=20.0, f=(1.37,), a=(0.1,), noise=0.02, seed=1):
    r = np.random.default_rng(seed)
    t = np.sort(r.uniform(0, days, n))
    y = sum(ai * np.sin(2 * np.pi * fi * t + 0.3 * k) for k, (fi, ai) in enumerate(zip(f, a)))
    return t, y + r.normal(0, noise, n), np.full(n, noise)


# ------------------------------------------------------------ nezávislé referencie
def _bins(t, f, nb, off):
    ph = np.mod(f * t + off, 1.0)
    return np.minimum((ph * nb).astype(int), nb - 1)


def pdm_ref(t, y, f, nb=10, nc=2):
    num = den = 0.0
    for c in range(nc):
        b = _bins(t, f, nb, c / (nb * nc))
        for j in range(nb):
            v = y[b == j]
            if len(v) > 1:
                num += (len(v) - 1) * np.var(v, ddof=1); den += len(v) - 1
    return (num / den) / np.var(y, ddof=1)


def aov_ref(t, y, f, nb=10):
    b = _bins(t, f, nb, 0.0); ybar = y.mean(); between = within = 0.0; r = 0
    for j in range(nb):
        v = y[b == j]
        if len(v):
            r += 1; between += len(v) * (v.mean() - ybar) ** 2; within += np.sum((v - v.mean()) ** 2)
    return (between / (r - 1)) / (within / (len(y) - r))


def lk_ref(t, y, f):
    o = np.argsort(np.mod(f * t, 1.0)); ys = y[o]
    return np.sum((np.roll(ys, -1) - ys) ** 2) / np.sum((y - y.mean()) ** 2)


def anova_ref(t, y, f, n=2):
    cols = [np.ones_like(t)]
    for k in range(1, n + 1):
        cols += [np.sin(2 * np.pi * k * f * t), np.cos(2 * np.pi * k * f * t)]
    X = np.column_stack(cols); c, *_ = np.linalg.lstsq(X, y, rcond=None)
    chi0 = np.sum((y - y.mean()) ** 2); chi = np.sum((y - X @ c) ** 2)
    p = 1 - chi / chi0
    return (len(t) - 2 * n - 1) / (2 * n) * p / (1 - p)


def test_statistics_match_reference():
    t, y, e = _data()
    freqs = np.array([0.31, 1.37, 2.05, 4.4])
    np.testing.assert_allclose(methods.pdm_theta(t, y, freqs), [pdm_ref(t, y, f) for f in freqs], rtol=1e-9)
    np.testing.assert_allclose(methods.aov_theta(t, y, freqs), [aov_ref(t, y, f) for f in freqs], rtol=1e-9)
    np.testing.assert_allclose(methods.lafler_kinman(t, y, freqs), [lk_ref(t, y, f) for f in freqs], rtol=1e-9)
    np.testing.assert_allclose(methods.anova_power(t, y, None, freqs, 2),
                               [anova_ref(t, y, f) for f in freqs], rtol=1e-5)


def test_all_methods_find_frequency():
    f0 = 1.37
    t, y, e = _data(f=(f0,), a=(0.1,))
    T = t.max() - t.min()
    for m in ("gls", "gls_multi", "anova", "bgls", "dft", "pdm", "aov", "lk", "clean"):
        r = methods.run(m, t, y, e, 0.05, 5.0, oversample=10)
        # multiharmonické a fázovo-binovacie metódy nevedia odlíšiť čistú sínusovku od f/2, f/3 (subharmonické)
        ok = [f0] if m in ("gls", "bgls", "dft", "clean") else [f0, f0 / 2, f0 / 3]
        assert min(abs(r.best_frequency - x) for x in ok) < 0.2 / T, (m, r.best_frequency)
        assert r.sigma_f is not None and r.sigma_f > 0, m


def test_bls_finds_box_period():
    r = np.random.default_rng(3)
    t = np.sort(r.uniform(0, 25, 3000)); P = 2.3
    y = r.normal(0, 0.003, len(t)); y[np.mod(t / P, 1) < 0.04] += 0.05   # zákryt (mag rastie)
    res = methods.run("bls", t, y, None, 0.1, 3.0, kind="mag")
    p = 1 / res.best_frequency
    assert min(abs(p - P), abs(p - P / 2), abs(p - 2 * P)) / P < 2e-3


def test_errors_vs_monte_carlo():
    """M&O'D (1999) a bootstrap musia súhlasiť s rozptylom frekvencie v Monte Carlo do faktora ~1.6."""
    f0 = 1.37; est = []
    for s in range(60):
        t, y, e = _data(f=(f0,), a=(0.05,), noise=0.05, seed=100 + s)
        est.append(methods.run("gls", t, y, e, 1.2, 1.5, oversample=20).best_frequency)
    mc = np.std(est, ddof=1)
    t, y, e = _data(f=(f0,), a=(0.05,), noise=0.05, seed=100)
    r = methods.run("gls", t, y, e, 1.2, 1.5, oversample=20)
    assert 0.6 < r.sigma_f / mc < 1.6, (r.sigma_f, mc)
    b = significance.bootstrap_frequency("gls", t, y, e, r.best_frequency, n_boot=60, seed=2)
    assert 0.6 < b["sigma_f"] / mc < 1.7, (b["sigma_f"], mc)


def test_permutation_fap():
    t, y, e = _data(f=(1.37,), a=(0.03,), noise=0.03)
    r = significance.permutation_fap("gls", t, y, e, 1.37, 0.05, 5.0, n_perm=40, seed=1)
    assert r["FAP1"] < 0.05
    yn = RNG.normal(0, 0.03, len(t))
    f_noise = methods.run("gls", t, yn, e, 0.05, 5.0).best_frequency
    r2 = significance.permutation_fap("gls", t, yn, e, f_noise, 0.05, 5.0, n_perm=40, seed=1)
    assert r2["FAP1"] > 0.05


def test_multifrequency_prewhitening():
    f = (5.668, 5.84, 0.73); a = (0.05, 0.02, 0.01)
    t, y, e = _data(n=1500, days=25, f=f, a=a, noise=0.005)
    fr = multifreq.prewhiten(t, y, e, 0.1, 15.0, n_max=5, snr_stop=4.0)
    got = sorted(tm.frequency for tm in fr.terms)
    for fi in f:
        k = int(np.argmin(np.abs(np.array(got) - fi)))
        tm = [x for x in fr.terms if x.frequency == got[k]][0]
        assert abs(got[k] - fi) < 5 * max(tm.sigma_f, 1e-6), (fi, got[k], tm.sigma_f)
    assert len(got) == 3        # nič navyše nad SNR 4


def test_combination_labels():
    T = 25.0
    assert multifreq.combination_label(2 * 5.668, [5.668, 5.84], T) == "2f1"
    assert multifreq.combination_label(5.668 + 5.84, [5.668, 5.84], T) == "f1+f2"
    assert multifreq.combination_label(32 * 0.359618, [0.359618], T) == "32f1"
    assert multifreq.combination_label(3.1, [5.668, 5.84], T) == ""


def _load(name):
    for d in (ROOT, os.path.dirname(ROOT), "/tmp"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return np.loadtxt(p, unpack=True)[:3]
    return None


def _check_star(name, p_lit, tol):
    d = _load(name)
    if d is None:
        print(f"  (preskočené, chýba {name})")
        return
    t, y, e = d
    res = consensus.analyze(t, y, e, kind="mag")
    p = res.best.period
    assert abs(p - p_lit) / p_lit < tol, (name, p, p_lit)


def test_xy_cet_literature():
    _check_star("XY_Cet_31_TESS_NORM.txt", 2.78071392, 1e-4)


def test_ag_ari_literature():
    _check_star("AG_Ari_42_TESS_NORM.txt", 1.963115, 3e-4)


if __name__ == "__main__":
    import time
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            t0 = time.time(); fn(); print(f"OK  {name}  ({time.time() - t0:.1f} s)")
