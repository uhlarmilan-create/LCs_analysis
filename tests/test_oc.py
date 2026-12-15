"""Testy O−C: čítanie miním, apsidálny pohyb proti presnému Sternovmu vzťahu, LTTE (Irwin 1952),
obnovenie parametrov zo syntetických miním, výber modelu cez BIC."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import oc  # noqa: E402

T0, P = 2450000.123, 1.2345678


def test_parse_formats():
    txt = """# komentár
2459144.87904 0.00017 p
TminHJD=2459146.26941+-0.00014 s
59147.65971 ± 0.0002 I
2459149.050 II
2459150.44053;0.00015;1
"""
    m = oc.parse_minima(txt)
    assert [x.kind for x in m] == ["p", "s", "p", "s", "p"]
    assert abs(m[2].time - 2459147.65971) < 1e-9 and abs(m[1].sigma - 0.00014) < 1e-12
    assert m[3].sigma == 0.0 and abs(m[4].sigma - 0.00015) < 1e-12


def test_apsidal_exact_sterne():
    """Posun sekundárneho minima pri i = 90°: Sterne (1939), presne pre ľubovoľné e."""
    for e, w in ((0.05, 0.3), (0.2, 2.5), (0.5, 0.7), (0.7, 4.0)):
        ec, es = e * np.cos(w), e * np.sin(w)
        ref = (np.arctan(ec / np.sqrt(1 - e * e)) + ec * np.sqrt(1 - e * e) / (1 - es * es)) / np.pi
        d1 = oc.apsidal_offset([0], [False], P, e, w, 0.0)[0]
        d2 = oc.apsidal_offset([0], [True], P, e, w, 0.0)[0]
        assert abs((d2 - d1) / P - ref) < 1e-10


def test_ltte_irwin_limits():
    """Kruhová dráha: Irwinov člen = K·sin(2π(t−T3)/P3 + ω)."""
    t = np.linspace(0, 5000, 50)
    np.testing.assert_allclose(oc.ltte(t, 1000.0, 100.0, 0.0, 0.7, 0.01),
                               0.01 * np.sin(2 * np.pi * (t - 100) / 1000 + 0.7), atol=1e-12)


def _synth(model_fn, noise, frac_s=0.4, seed=3, N=160):
    rng = np.random.default_rng(seed)
    n = np.sort(rng.choice(np.arange(0, 12000), N, replace=False)).astype(float)
    s = rng.random(N) < frac_s
    tl = T0 + P * (n + 0.5 * s)
    T = tl + model_fn(n, s, tl) + rng.normal(0, noise, N)
    return [oc.MinTime(x, noise, "s" if k else "p") for x, k in zip(T, s)]


def _within(val, true, err, k=4.0):
    return abs(val - true) < k * err


def test_ltte_recovery():
    tr = dict(P3=3300.0, T3=2452000.0, e3=0.35, w3=1.2, K=0.012)
    mins = _synth(lambda n, s, tl: oc.ltte(tl, tr["P3"], tr["T3"], tr["e3"], tr["w3"], tr["K"]), 0.0008)
    f = oc.fit(mins, T0 + 0.001, P, oc.OCModel(ltte=True))
    er = dict(zip(f.names, f.errors)); d = f.derived()
    assert _within(d["P3"], tr["P3"], er["P3"]) and _within(d["K"], tr["K"], er["K"])
    assert abs(d["e3"] - tr["e3"]) < 0.1 and abs(np.radians(d["w3_deg"]) - tr["w3"]) < 0.2
    assert 0.7 < f.chi2_red < 1.4


def test_apsidal_recovery():
    tr = dict(e=0.15, w0=0.8, wdot=np.radians(0.02))
    mins = _synth(lambda n, s, tl: oc.apsidal_offset(n, s, P, tr["e"], tr["w0"], tr["wdot"]), 0.0005)
    f = oc.fit(mins, T0, P, oc.OCModel(apsidal=True))
    d = f.derived(); er = dict(zip(f.names, f.errors))
    assert abs(d["e"] - tr["e"]) < 0.003 and abs(np.radians(d["w0_deg"]) - tr["w0"]) < 0.02
    assert _within(np.radians(d["wdot_deg_cyc"]), tr["wdot"], er["wdot"])


def test_model_selection_bic():
    mins = _synth(lambda n, s, tl: oc.apsidal_offset(n, s, P, 0.12, 0.8, np.radians(0.015))
                  + oc.ltte(tl, 4000.0, 2453000.0, 0.3, 2.0, 0.004), 0.0004, frac_s=0.45, seed=5, N=200)
    fits = {k: oc.fit(mins, T0, P, m) for k, m in
            (("lin", oc.OCModel()), ("aps", oc.OCModel(apsidal=True)), ("both", oc.OCModel(apsidal=True, ltte=True)))}
    assert fits["both"].bic < fits["aps"].bic - 10 < fits["lin"].bic
    d = fits["both"].derived()
    assert abs(d["P3"] - 4000) < 50 and abs(d["e"] - 0.12) < 0.005 and abs(d["K"] - 0.004) < 0.0005


def test_min_third_mass():
    # f(m) = m3³/(m12+m3)²: pre m12 = 2, m3 = 1 → 1/9
    assert abs(oc.min_third_mass(1 / 9, 2.0) - 1.0) < 1e-6


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("OK ", name)
