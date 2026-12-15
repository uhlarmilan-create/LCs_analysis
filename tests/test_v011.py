"""Testy opráv v0.11: dvojstupňové hľadanie, test škvŕn v O−C, signál v rezíduách, T0 v rozklade, apsidy."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import consensus, decompose, methods, oc  # noqa: E402


def _gapped(P=0.3877, n_per=4000, seed=1):
    """Tri bloky po ~25 d rozložené cez ~2 roky (ako sektory TESS), EW-like krivka."""
    rng = np.random.default_rng(seed)
    t = np.concatenate([2459600 + s + np.sort(rng.uniform(0, 25, n_per)) for s in (0, 380, 760)])
    ph = (t - 2459600.1) / P
    y = 0.15 * np.cos(4 * np.pi * ph) + 0.02 * np.cos(2 * np.pi * ph) + rng.normal(0, 0.002, len(t))
    return t, y


def test_two_stage_matches_true_period(monkeypatch):
    monkeypatch.setattr(methods, "TWO_STAGE_ELEMS", 1e8)
    t, y = _gapped()
    for m in ("pdm", "aov", "dft"):
        r = methods.run(m, t, y, None, fmin=0.5, fmax=12, oversample=10)
        assert r.two_stage is not None, m
        assert r.two_stage["n_coarse"] + r.two_stage["n_fine"] < r.two_stage["n_full"] / 3
        P = r.best_period
        assert min(abs(P - 0.3877), abs(P - 0.3877 / 2)) < 2e-5, (m, P)


def test_blocks():
    t, _ = _gapped()
    assert len(methods.blocks(t)) == 3


def test_spot_signature_anticorrelated():
    rng = np.random.default_rng(3)
    T0, P = 2459600.0, 0.35
    mins = []
    for E in range(0, 400, 2):
        d = 0.002 * np.sin(2 * np.pi * E / 150)           # migrujúca škvrna
        mins.append(oc.MinTime(T0 + E * P + d + rng.normal(0, 2e-4), 2e-4, "p", "", True))
        mins.append(oc.MinTime(T0 + (E + 0.5) * P - d + rng.normal(0, 2e-4), 2e-4, "s", "", True))
    r, n = oc.spot_signature(mins, T0, P)
    assert r < -0.8 and n > 100


def test_spot_signature_ltte_positive():
    T0, P = 2459600.0, 0.35
    mins = []
    for E in range(0, 400, 2):
        d = 0.002 * np.sin(2 * np.pi * E / 150)            # LTTE posúva obe minimá rovnako
        mins.append(oc.MinTime(T0 + E * P + d, 2e-4, "p", "", True))
        mins.append(oc.MinTime(T0 + (E + 0.5) * P + d, 2e-4, "s", "", True))
    r, _ = oc.spot_signature(mins, T0, P)
    assert r > 0.8


def test_residual_signal_second_binary():
    rng = np.random.default_rng(5)
    t = 2459600 + np.sort(rng.uniform(0, 27, 15000))
    y = 0.15 * np.cos(4 * np.pi * t / 0.2277) + rng.normal(0, 0.003, len(t))
    ph2 = np.mod(t / 1.3056 + 0.2, 1.0)
    y += 0.2 * np.exp(-0.5 * (np.minimum(ph2, 1 - ph2) / 0.02) ** 2)     # úzke zákryty 2. páru
    rs = consensus.residual_signal(t, y, None, 0.2277, 20.0)
    assert rs is not None
    k = rs["P"] / 1.3056
    assert min(abs(k - 1), abs(k - 0.5), abs(k - 1 / 3), abs(k - 0.25)) < 0.01


def test_residual_signal_none_for_clean_curve():
    rng = np.random.default_rng(6)
    t = 2459600 + np.sort(rng.uniform(0, 27, 8000))
    y = 0.15 * np.cos(4 * np.pi * t / 0.2277) + rng.normal(0, 0.003, len(t))
    assert consensus.residual_signal(t, y, None, 0.2277, 20.0) is None


def test_guess_t0_absolute_jd():
    """Fáza od JD 0 s nepresnou periódou rozmazala profil – T0 musí sedieť aj pri δP/P = 1e-6."""
    rng = np.random.default_rng(7)
    P = 0.387704; T0 = 2459640.0209
    t = np.concatenate([2459640 + np.sort(rng.uniform(0, 25, 3000)), 2460400 + np.sort(rng.uniform(0, 25, 3000))])
    ph = np.mod((t - T0) / P + 0.5, 1.0) - 0.5
    F = 1 - 0.2 * np.exp(-0.5 * (ph / 0.05) ** 2)
    g = decompose._guess_t0(t, F, P * (1 + 1e-6))
    d = np.mod((g - T0) / P + 0.5, 1.0) - 0.5
    assert abs(d) < 0.03


def test_apsidal_period_uses_sidereal():
    f = oc.OCFit(model=oc.OCModel(apsidal=True), names=["T0", "P", "sqecos", "sqesin", "wdot"],
                 values=np.array([0.0, 2.0, 0.3, 0.0, np.radians(0.1)]), errors=np.zeros(5), n=10,
                 rms=0, chi2_red=1, bic=0, aicc=0, sigma_known=True)
    U = f.derived()["U_yr"]
    assert abs(U - 360.0 * 2.0 / 0.1 / 365.25) < 1e-9
