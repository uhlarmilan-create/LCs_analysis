"""Testy normalizácie (zarovnania nulových bodov sád) a paralelných výpočtov."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lca.core import normalize as N  # noqa: E402
from lca.core import methods, parallel  # noqa: E402

P, T0 = 2.780714, 2459001.3


def eb_mag(t, d1=0.25, d2=0.08, w=0.03):
    ph = np.mod((t - T0) / P + 0.5, 1) - 0.5
    f = 1 - d1 * np.exp(-0.5 * (ph / w) ** 2) - d2 * np.exp(-0.5 * ((np.abs(ph) - 0.5) / w) ** 2)
    return -2.5 * np.log10(f)


def _sets():
    rng = np.random.default_rng(0)
    t1 = np.arange(T0, T0 + 25, 10 / 1440)
    y1 = eb_mag(t1) + rng.normal(0, 0.001, len(t1))
    # sada 2: tri noci, posun +0.37
    t2 = np.concatenate([np.arange(2459100.30, 2459100.55, 0.003), np.arange(2459103.2, 2459103.4, 0.003),
                         np.arange(2459110.0, 2459110.3, 0.003)])
    y2 = eb_mag(t2) + 0.37 + rng.normal(0, 0.003, len(t2))
    # sada 3: dve noci s rôznym posunom
    t3 = np.concatenate([np.arange(2459200.3, 2459200.6, 0.003), np.arange(2459205.3, 2459205.6, 0.003)])
    o3 = np.where(t3 < 2459203, -0.2, 0.15)
    y3 = eb_mag(t3) + o3 + rng.normal(0, 0.003, len(t3))
    return [t1, t2, t3], [y1, y2, y3], o3


def test_median_align_constant_shift():
    rng = np.random.default_rng(1)
    t1 = np.linspace(0, 10, 2000); t2 = np.linspace(20, 30, 1500)
    y1 = 0.1 * np.sin(2 * np.pi * t1 / 0.7) + rng.normal(0, 0.01, len(t1))
    y2 = 0.1 * np.sin(2 * np.pi * t2 / 0.7) - 0.5 + rng.normal(0, 0.01, len(t2))
    A = N.median_align([t1, t2], [y1, y2], ref=0)
    assert np.allclose(A.offsets[0], 0)
    assert abs(np.mean(A.offsets[1]) - 0.5) < 0.01


def test_model_align_partial_phase_coverage():
    ts, ys, _ = _sets()
    A = N.model_align(ts, ys, None, P, ref=0)
    assert abs(np.mean(A.offsets[1]) + 0.37) < 0.01
    # medián je pri čiastočnom pokrytí fázy horší alebo rovnaký
    M = N.median_align(ts, ys, ref=0)
    assert abs(np.mean(A.offsets[1]) + 0.37) <= abs(np.mean(M.offsets[1]) + 0.37) + 1e-3


def test_model_align_per_segment():
    ts, ys, o3 = _sets()
    A = N.model_align(ts, ys, None, P, ref=0, per_segment=True, gap=0.5)
    assert np.max(np.abs(A.offsets[2] + o3)) < 0.01


def test_model_align_scale_with_eclipse():
    rng = np.random.default_rng(2)
    t1 = np.arange(T0, T0 + 25, 10 / 1440); y1 = eb_mag(t1) + rng.normal(0, 0.001, len(t1))
    t2 = np.arange(T0 + 100, T0 + 112, 0.004); y2 = 1.3 * eb_mag(t2) + 0.2 + rng.normal(0, 0.003, len(t2))
    A = N.model_align([t1, t2], [y1, y2], None, P, ref=0, scale=True)
    assert abs(A.scales[1] - 1.3) < 0.05
    yc = N.apply_scale(y2, A.offsets[1], A.scales[1], A.level)
    assert np.std(yc - eb_mag(t2) - np.median(yc - eb_mag(t2))) < 0.01


def test_parallel_equals_serial():
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(0, 30, 3000)); y = np.sin(2 * np.pi * 1.7 * t) + rng.normal(0, 0.3, len(t))
    e = np.full(len(t), 0.3); freq = np.linspace(0.05, 10, 4000)
    old = methods.PAR_MIN_ELEMS
    try:
        parallel.set_workers(1); a = methods.pdm_theta(t, y, freq); b1 = methods.bgls_power(t, y, e, freq)
        parallel.set_workers(2); methods.PAR_MIN_ELEMS = 0
        c = methods.pdm_theta(t, y, freq); b2 = methods.bgls_power(t, y, e, freq)
    finally:
        methods.PAR_MIN_ELEMS = old; parallel.set_workers(None); parallel.shutdown()
    assert np.allclose(a, c) and np.allclose(b1, b2)
    assert abs(freq[np.argmin(c)] - 1.7) < 0.02
