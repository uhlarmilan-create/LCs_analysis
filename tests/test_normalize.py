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


# ---------------------------------------------------------------- v0.19.2: trend v čase (TESS systematika)
def _tess_drift(seed=3):
    """Dva „sektory“ 2-min dát s hladinou plávajúcou medzi momentum dumps (skoky v medzerách 0.2 d)."""
    rng = np.random.default_rng(seed)
    t = np.arange(T0, T0 + 26, 2 / 1440)
    t = t[~(((t - T0) % 6.5) < 0.2)]                      # medzery po ~6.5 d
    t2 = t + 27.0
    tr = []
    for tt in (t, t2):
        seg = np.floor((tt - T0) % 27.0 / 6.5)
        x = ((tt - T0) % 27.0) % 6.5 / 6.5
        tr.append(-0.06 * x ** 3 + 0.02 * np.sin(seg) + 0.01 * np.sin(2 * np.pi * (tt - T0) / 11.0))
    ys = [eb_mag(tt) + d + rng.normal(0, 0.002, len(tt)) for tt, d in zip((t, t2), tr)]
    return [t, t2], ys, tr


def test_trend_align_removes_drift_keeps_eclipses():
    ts, ys, tr = _tess_drift()
    A0 = N.model_align(ts, ys, None, P, ref=0)
    A = N.model_align(ts, ys, None, P, ref=0, trend="auto")
    assert A0.rms > 0.01                                  # bez trendu: pásy nad sebou
    assert A.rms < 0.0035 and A.trend_step >= P - 1e-9
    # opravené dáta = pôvodná krivka + jedna konštanta
    for i in range(2):
        diff = ys[i] + A.offsets[i] - eb_mag(ts[i])
        assert np.std(diff) < 0.003
    # hĺbka zákrytu zachovaná (trend nesmie „zjesť“ zákryt)
    t = np.concatenate(ts); y = np.concatenate([ys[i] + A.offsets[i] for i in range(2)])
    ph = np.mod((t - T0) / P + 0.5, 1) - 0.5
    depth = np.median(y[np.abs(ph) < 0.003]) - np.median(y[np.abs(ph - 0.25) < 0.02])
    true = eb_mag(np.array([T0]))[0] - eb_mag(np.array([T0 + 0.25 * P]))[0]
    assert abs(depth - true) < 0.005


def test_trend_align_clean_data_untouched():
    rng = np.random.default_rng(5)
    t = np.arange(T0, T0 + 25, 10 / 1440)
    y = eb_mag(t) + rng.normal(0, 0.001, len(t))
    A = N.model_align([t], [y], None, P, trend="auto")
    assert np.ptp(A.offsets[0]) < 0.003
    assert N.level_drift(t, y, P) == 0.0


def test_level_drift_detects_tess_bands():
    ts, ys, _ = _tess_drift()
    assert N.level_drift(np.concatenate(ts), np.concatenate(ys), P) > 0.005


def test_trend_ground_nights_equal_offsets():
    """Pri pozemných nociach (kratších než P) je trend len posun každej noci – ako per_segment."""
    ts, ys, o3 = _sets()
    A = N.model_align(ts, ys, None, P, ref=0, trend="auto")
    assert np.max(np.abs(A.offsets[2] + o3 - np.median(A.offsets[2] + o3))) < 0.01


def test_trend_scale_smooth_amplitude():
    """Amplitúda sa mení plynulo v čase (±5 %) – trend so škálou ju vyrovná, bez škály ostane rozptyl v minimách."""
    ts, ys, tr = _tess_drift(seed=7)
    amp = [1.0 + 0.05 * np.sin(2 * np.pi * (tt - T0) / 15.0) for tt in ts]
    rng = np.random.default_rng(8)
    ys = [eb_mag(tt) * a + d + rng.normal(0, 0.002, len(tt)) for tt, a, d in zip(ts, amp, tr)]
    A1 = N.model_align(ts, ys, None, P, ref=0, trend="auto")
    A2 = N.model_align(ts, ys, None, P, ref=0, trend="auto", scale=True)
    assert A2.rms < 0.8 * A1.rms and A2.rms < 0.003
    a = np.concatenate(A2.scale_pts); at = np.concatenate(amp)
    assert np.corrcoef(a, at)[0, 1] > 0.9
