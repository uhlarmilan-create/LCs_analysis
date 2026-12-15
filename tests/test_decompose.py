"""Rozklad krivky na zložky – umelé krivky so známym obsahom (vzorkovanie ako TESS, 2 sektory).
Overuje: nájdenie zložiek, presnosť periód, žiadne falošné zložky, viazané kombinácie a harmonické,
parametre po sektoroch (LTTE, zmena hĺbky), škálu amplitúdy pre iný filter, test na čistý šum."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import decompose as D, ebmodel as EB  # noqa: E402

CAD = 20 / 1440


def tess_times(nsec=2, sec_gap=30.0):
    ts = []; t0 = 2459000.0
    for _ in range(nsec):
        ts += [np.arange(t0, t0 + 12.5, CAD), np.arange(t0 + 13.5, t0 + 26.0, CAD)]
        t0 += 26.0 + sec_gap
    return np.concatenate(ts)


def eb_flux(t, P, T0, A1, A2, Dw=0.025, ell=0.0):
    th = (t - T0) / P
    wr = lambda x: x - np.round(x)  # noqa: E731
    return -A1 * EB.psi_mik(wr(th), Dw, 1.0) - A2 * EB.psi_mik(wr(th - 0.5), Dw, 1.0) - ell * np.cos(4 * np.pi * th)


def run(t, F, si=None, **kw):
    y = -2.5 * np.log10(F)
    return D.decompose(t, y, np.full(len(t), 0.0011), "mag", set_index=si, settings=D.Settings(**kw))


def kinds(dec):
    return sorted(c.kind for c in dec.components)


def test_single_eb():
    rng = np.random.default_rng(1); t = tess_times()
    F = 1 + eb_flux(t, 2.780714, 2459001.3, 0.25, 0.08, ell=0.002) + rng.normal(0, 0.001, len(t))
    dec = run(t, F)
    assert kinds(dec) == ["eb"]
    c = dec.components[0]
    assert abs(c.period - 2.780714) < 5 * c.sigma_p + 2e-6
    assert abs(c.amplitude - 0.25) < 0.005 and c.klass.startswith("EA")


def test_quadruple_2plus2():
    rng = np.random.default_rng(2); t = tess_times()
    F = 1 + eb_flux(t, 2.780714, 2459001.3, 0.25, 0.08) + eb_flux(t, 1.21345, 2459000.7, 0.10, 0.09, Dw=0.04) \
        + rng.normal(0, 0.001, len(t))
    dec = run(t, F)
    assert kinds(dec) == ["eb", "eb"]
    P = sorted(c.period for c in dec.components)
    assert abs(P[0] - 1.21345) < 2e-5 and abs(P[1] - 2.780714) < 2e-5
    A = sorted(c.amplitude for c in dec.components)
    assert abs(A[0] - 0.10) < 0.005 and abs(A[1] - 0.25) < 0.005


def test_eb_plus_dsct_modes():
    rng = np.random.default_rng(3); t = tess_times()
    modes = ((12.3, 0.004), (17.85, 0.002), (23.1, 0.0015))
    F = 1 + eb_flux(t, 2.780714, 2459001.3, 0.25, 0.08, ell=0.002) + rng.normal(0, 0.001, len(t))
    for f, a in modes:
        F += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6))
    dec = run(t, F)
    assert kinds(dec) == ["eb", "mode", "mode", "mode"]
    fs = sorted(c.frequency for c in dec.components if c.kind == "mode")
    for (f, a), fd in zip(sorted(modes), fs):
        assert abs(fd - f) < 2e-4


def test_multimode_pulsator_combinations():
    rng = np.random.default_rng(4); t = tess_times()
    f1, f2 = 5.123, 7.891
    F = 1 + 0.01 * np.sin(2 * np.pi * f1 * t) + 0.006 * np.sin(2 * np.pi * f2 * t + 1) \
        + 0.0015 * np.sin(2 * np.pi * (f1 + f2) * t + 2) + 0.001 * np.sin(2 * np.pi * 2 * f1 * t) \
        + rng.normal(0, 0.001, len(t))
    dec = run(t, F)
    # f1+f2 musí byť viazaná kombinácia; 2·f1 buď viazaná harmonická, alebo f1 ako nesínusový rad (≥ 2 harm.)
    comb = [c for c in dec.components if c.kind == "comb" and len(c.parents) == 2]
    assert len(comb) == 1 and abs(comb[0].frequency - (f1 + f2)) < 1e-4
    h2 = any(c.kind == "comb" and len(c.parents) == 1 for c in dec.components) or \
        any(c.kind == "periodic" and c.nharm >= 2 and abs(c.frequency - f1) < 1e-4 for c in dec.components)
    assert h2
    free = [c for c in dec.components if c.kind in ("mode", "periodic")]
    assert len(free) == 2


def test_noise_only_no_components():
    rng = np.random.default_rng(5); t = tess_times()
    x = np.zeros(len(t))
    for i in range(1, len(t)):          # červený šum (AR(1), τ = 0.3 d)
        a = np.exp(-(t[i] - t[i - 1]) / 0.3); x[i] = a * x[i - 1] + np.sqrt(1 - a * a) * rng.normal()
    F = 1 + 0.0015 * x + rng.normal(0, 0.001, len(t))
    dec = run(t, F)
    assert dec.components == [] and dec.beta > 1.5


def test_sector_ltte_and_depth_change():
    rng = np.random.default_rng(6); t = tess_times(nsec=3)
    sec = D.segments(t, 5.0); shifts = [0.0, 5 / 1440, 0.0]; scale = [1.0, 1.0, 0.8]
    F = 1 + rng.normal(0, 0.001, len(t))
    for k in range(3):
        m = sec == k
        F[m] += scale[k] * eb_flux(t[m] - shifts[k], 2.780714, 2459001.3, 0.25, 0.08)
    dec = run(t, F, per_sector=True)
    assert kinds(dec) == ["eb"]
    sp = dec.components[0].sec_par
    d = np.array([sp[k][0] for k in range(3)]) * 1440      # po odstránení lineárnej efemeridy: −5/3, +10/3, −5/3 min
    assert np.allclose(d, [-5 / 3, 10 / 3, -5 / 3], atol=0.3)
    assert abs(sp[2][1] / sp[0][1] - 0.8) < 0.02
    assert abs(dec.rms - 0.001) < 0.0001


def test_filter_amplitude_scale():
    rng = np.random.default_rng(7)
    t1 = tess_times(nsec=1); t2 = np.sort(rng.uniform(t1.min() - 100, t1.max() + 100, 600))
    t = np.concatenate([t1, t2]); si = np.r_[np.zeros(len(t1), int), np.ones(len(t2), int)]
    F = 1 + eb_flux(t, 2.780714, 2459001.3, 0.25, 0.08) * np.where(si == 1, 1.3, 1.0) \
        + rng.normal(0, 0.001, len(t)) * np.where(si == 1, 5, 1)
    dec = run(t, F, si=si)
    assert kinds(dec) == ["eb"]
    assert abs(dec.components[0].set_scale[1] - 1.3) < 0.06


def test_seed_and_isolated_curve():
    rng = np.random.default_rng(8); t = tess_times()
    F = 1 + eb_flux(t, 2.780714, 2459001.3, 0.25, 0.08) + 0.004 * np.sin(2 * np.pi * 12.3 * t) \
        + rng.normal(0, 0.001, len(t))
    dec = run(t, F, seeds=[("eb", 2.7807)])
    eb = [c for c in dec.components if c.kind == "eb"][0]
    assert eb.note == "zadaná"
    iso = dec.isolated(eb)                    # bez pulzácií
    truth = eb_flux(dec.t, 2.780714, 2459001.3, 0.25, 0.08)
    assert np.std(iso - truth - np.median(iso - truth)) < 0.0013
