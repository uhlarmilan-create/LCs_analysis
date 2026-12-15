"""Testy fenomenologických modelov zákrytov (Mikulášek 2015, NAV Andronov 2012) a časov miním.
Referencia: syntetické krivky vytvorené priamo podľa vzorcov z článkov so známymi parametrami
(nezávisle od kódu fitu), plus publikovaná perióda XY Cet."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lca.core import ebmodel as eb  # noqa: E402

TRUE = dict(P=1.734567, T0=2459000.3, phII=0.47, A1=0.60, A2=0.25, D1=0.025, D2=0.028, G1=0.9, G2=1.1,
            m0=10.0, a1=-0.01, a2=0.02, b1=0.004)


def mik_ref(phi, D, G):
    """Mikulášek (2015) rov. 13 s C = 0, napísané priamo."""
    return 1 - (1 - np.exp(1 - np.cosh(phi / D))) ** G


def synth(n=3000, days=30.0, noise=0.003, seed=5, shifts=None):
    r = np.random.default_rng(seed)
    t = np.sort(TRUE["T0"] + r.uniform(0, days, n))
    P = TRUE["P"]; th = (t - TRUE["T0"]) / P
    if shifts is not None:                      # časový posun každého cyklu (O−C)
        th = th - shifts(np.floor(th + 0.25)) / P
    p1 = th - np.round(th); p2 = (th - TRUE["phII"]) - np.round(th - TRUE["phII"])
    y = (TRUE["m0"] + TRUE["A1"] * mik_ref(p1, TRUE["D1"], TRUE["G1"]) + TRUE["A2"] * mik_ref(p2, TRUE["D2"], TRUE["G2"])
         + TRUE["a1"] * np.cos(2 * np.pi * th) + TRUE["a2"] * np.cos(4 * np.pi * th) + TRUE["b1"] * np.sin(2 * np.pi * th))
    return t, y + r.normal(0, noise, n), np.full(n, noise)


def test_profile_formula():
    phi = np.linspace(-0.1, 0.1, 51)
    np.testing.assert_allclose(eb.psi_mik(phi, 0.02, 1.3), mik_ref(phi, 0.02, 1.3), rtol=1e-12, atol=1e-15)
    z = np.linspace(-1.2, 1.2, 49)
    ref = (1 - np.minimum(np.abs(z), 1.0) ** 1.7) ** 1.5
    np.testing.assert_allclose(eb.psi_nav(z * 0.05, 0.05, 1.7), ref, rtol=1e-12, atol=1e-15)


def test_recover_parameters():
    t, y, e = synth()
    fr = eb.fit(t, y, e, TRUE["P"] * (1 + 2e-4), TRUE["T0"] + 0.003, "mag", "mik", n_cos=2, n_sin=1, robust=False)
    s = fr.summary()
    for key, true, err in (("P", TRUE["P"], s["sP"]), ("phII", TRUE["phII"], s["sphII"]),
                           ("A1", TRUE["A1"], s["sA1"]), ("A2", TRUE["A2"], s["sA2"]),
                           ("D1", TRUE["D1"], s["sD1"]), ("G2", TRUE["G2"], s["sG2"])):
        assert abs(s[key] - true) < 5 * err, (key, s[key], true, err)
    dT = (s["T0"] - TRUE["T0"]) / TRUE["P"]
    assert abs((dT - round(dT)) * TRUE["P"]) < 5 * s["sT0"]
    assert abs(fr.rms - 0.003) < 3e-4
    # Fourier potrebuje oveľa viac parametrov na rovnaké rms
    assert eb.compare_fourier(t, y, e, fr)["n_par_same"] is None or eb.compare_fourier(t, y, e, fr)["n_par_same"] > 3 * fr.n_par


def test_minima_times_recover_shifts():
    def shifts(E):
        return 0.0005 * np.sin(E / 3.0)           # O−C až ±43 s
    t, y, e = synth(n=8000, noise=0.002, shifts=shifts)
    fr = eb.fit(t, y, e, TRUE["P"], TRUE["T0"], "mag", "mik", robust=False)
    ms = [m for m in eb.minima_times(t, y, e, fr) if m.kind == "p"]
    assert len(ms) >= 10
    T_lin = fr.t0 + fr.period * np.array([m.epoch for m in ms])
    true_shift = shifts(np.array([m.epoch for m in ms]))
    got = np.array([m.time for m in ms]) - T_lin
    E = np.array([m.epoch for m in ms])
    c = np.polyfit(E, got - true_shift, 1)      # lineárnu časť pohltí efemerída (T0, P) modelu
    got -= np.polyval(c, E)
    z = (got - true_shift) / np.array([m.sigma for m in ms])
    assert np.sqrt(np.mean(z ** 2)) < 2.5, z


def test_xy_cet_eclipse_model():
    p = None
    for d in (ROOT, os.path.dirname(ROOT), "/tmp"):
        if os.path.exists(os.path.join(d, "XY_Cet_31_TESS_NORM.txt")):
            p = os.path.join(d, "XY_Cet_31_TESS_NORM.txt")
    if p is None:
        print("  (preskočené, chýbajú dáta XY Cet)"); return
    t, y, e = np.loadtxt(p, unpack=True)[:3]
    from lca.core.period import epoch_of_extremum
    P0 = 2.7807
    fr = eb.fit(t, y, None, P0, epoch_of_extremum(t, y, None, P0, "mag", nterms=20), "mag", "nav")
    assert abs(fr.period - 2.78071392) / 2.78071392 < 1e-5
    assert abs(fr.p("phII") - 0.5) < 1e-3            # kruhová dráha (arXiv:1103.1519)
    assert fr.rms < 0.0025


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("OK ", name)
