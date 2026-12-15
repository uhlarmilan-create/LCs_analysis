"""v0.13: chyby nájdené sériovým overením (umelé krivky, hviezdy z literatúry).
- riedke nepravidelné dáta (ZTF/ASAS-SN): rozsah frekvencií nesmie byť obmedzený mediánom rozostupov,
- plytké sekundárne minimum Algolu sa nesmie prehliadnuť (zbytočné 2P),
- subharmonická 3P sa nahradí P,
- excentrická EB, ktorej najsilnejší pík je vyššia harmonická orbity (V346 Cen),
- harmonické orbity nesmú byť kolineárne s kosínusovými členmi modelu EB,
- uloženie a obnovenie rozkladu (projekt)."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import consensus as C, decompose as D, ebmodel as EB, period as PR  # noqa: E402
from lca.core.ebtest import n_minima  # noqa: E402

wr = lambda x: x - np.round(x)  # noqa: E731


def ztf_like(rng, n_years=3):
    days = np.sort(rng.choice(np.arange(365 * n_years), 120 * n_years, replace=False)).astype(float)
    days = days[(days % 365) < 250]
    t = 2458300.3 + days + rng.normal(0, 0.03, len(days))
    # g a r v tú istú noc (posun ~30 min) – ako skutočné ZTF
    return np.sort(np.concatenate([t, t[::2] + 0.021]))


def tess(t0=2459000.0):
    return np.concatenate([np.arange(t0, t0 + 12.5, 10 / 1440), np.arange(t0 + 13.5, t0 + 26, 10 / 1440)])


def test_irregular_range():
    rng = np.random.default_rng(1)
    t = ztf_like(rng)
    dt, regular = PR.cadence(t)
    assert not regular
    fmin, fmax = PR.default_range(t)
    assert fmax >= 10.0                     # predtým ~0.3 c/d (medián rozostupov ~1.5 d)
    dt2, reg2 = PR.cadence(tess())
    assert reg2 and abs(dt2 - 10 / 1440) < 1e-6


def test_ztf_like_short_period():
    rng = np.random.default_rng(2)
    t = ztf_like(rng)
    P = 0.36712
    y = 15 + 0.15 * np.sin(2 * np.pi * t / P) + rng.normal(0, 0.02, len(t))
    r = C.analyze(t, y, np.full(len(t), 0.02), "mag")
    assert abs(1 / r.best.period - 1 / P) < 1.0 / np.ptp(t)


def test_algol_shallow_secondary_not_doubled():
    rng = np.random.default_rng(3)
    t = tess(); P = 0.76505
    th = (t - t[0]) / P
    m = 0.59 * EB.psi_mik(wr(th), 0.037, 1) + 0.05 * EB.psi_mik(wr(th - 0.5), 0.037, 1)
    y = 12 + m + rng.normal(0, 0.0125, len(t))
    assert n_minima(t, y, P) == 2
    r = C.analyze(t, y, np.full(len(t), 0.0125), "mag")
    assert abs(r.best.period / P - 1) < 1e-4


def test_subharmonic_3p_replaced():
    rng = np.random.default_rng(4)
    nights = np.sort(rng.choice(np.arange(200), 45, replace=False))
    t = np.concatenate([np.arange(2459000.3 + n, 2459000.3 + n + 0.25, 3 / 1440) for n in nights])
    P = 0.183316
    y = 12 + 0.03 * np.sin(2 * np.pi * t / P) + rng.normal(0, 0.013, len(t))
    r = C.analyze(t, y, np.full(len(t), 0.013), "mag")
    assert abs(r.best.period / P - 1) < 1e-4


def eb_ecc(t, P, T0, A1, A2, phII, D=0.02):
    th = (t - T0) / P
    return -A1 * EB.psi_mik(wr(th), D, 1.0) - A2 * EB.psi_mik(wr(th - phII), D, 1.0)


def test_eccentric_eb_found_from_harmonic_peak():
    """Úzke zákryty s φII = 0.65 a len ~4 cykly (1 sektor): najsilnejší pík je vyššia harmonická."""
    rng = np.random.default_rng(5)
    t = tess(); P = 6.3218
    F = 1 + eb_ecc(t, P, 2459002.1, 0.23, 0.20, 0.652) + rng.normal(0, 1e-3, len(t))
    dec = D.decompose(t, -2.5 * np.log10(F), np.full(len(t), 1e-3), "mag", settings=D.Settings(max_components=5))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1 and abs(ebs[0].period - P) < 2e-3
    assert abs(ebs[0].eb.p("phII") - 0.652) < 0.005
    for c in dec.components:                # žiadne obrovské protichodné harmonické
        assert c.amplitude < 0.5, (c.label, c.amplitude)


def test_harmonic_cos_dropped():
    t = tess()
    F = 1 + eb_ecc(t, 2.1, 2459000.5, 0.2, 0.1, 0.5)
    c = D.fit_eb(t, F - 1, np.ones(len(t)), 2.1)
    h = D.Component(kind="harm", period=1.05, owner=c, n=2)
    assert h.hdrop() == 1                   # n = 2 ≤ n_cos = 2 → kosínus patrí EB
    h3 = D.Component(kind="harm", period=0.7, owner=c, n=3)
    assert h3.hdrop() == -1
    b = D._bound("harm", t, F - 1, np.ones(len(t)), 2 / 2.1, c.eb.t0, 1)
    assert b.coef[1] == 0.0 and b.n_par == 1


def test_decomposition_roundtrip():
    rng = np.random.default_rng(6)
    t = np.concatenate([tess(), tess(2459060.0)])
    F = 1 + eb_ecc(t, 2.78071, 2459001.3, 0.25, 0.08, 0.5, 0.03) + 0.004 * np.sin(2 * np.pi * 13.7 * t) \
        + rng.normal(0, 1e-3, len(t))
    y = -2.5 * np.log10(F); e = np.full(len(t), 1e-3)
    st = D.Settings(max_components=4)
    dec = D.decompose(t, y, e, "mag", settings=st)
    d = json.loads(json.dumps(D.to_dict(dec, st, len(t))))       # musí prejsť cez JSON
    dec2 = D.from_dict(d, t, y, e, "mag")
    assert [c.label for c in dec2.components] == [c.label for c in dec.components]
    assert np.allclose(dec2.model() + dec2.baseline, dec.model() + dec.baseline, atol=2e-4)
    assert abs(np.std(dec2.residuals) - np.std(dec.residuals)) < 1e-4
    try:
        D.from_dict(d, t[:-5], y[:-5], e[:-5], "mag")
        raise AssertionError("má zlyhať pri zmenených dátach")
    except ValueError:
        pass


def _eb_aps(t, P, T0, A1, A2, ph2, Dw=0.03):
    th = (t - T0) / P
    return -A1 * EB.psi_mik(wr(th), Dw, 1.0) - A2 * EB.psi_mik(wr(th - ph2), Dw, 1.0)


def test_apsidal_motion_per_sector():
    """Stáčanie apsíd: φ_II sa mení po sektoroch → jedna EB s dφ_II po sektoroch, žiadne falošné módy."""
    rng = np.random.default_rng(5)
    t = np.concatenate([tess(), tess(2459086.0), tess(2459172.0)])
    sec = np.digitize(t, [2459050.0, 2459140.0])
    F = 1 + _eb_aps(t, 3.1234, 2459001.1, 0.20, 0.15, np.array([0.40, 0.42, 0.44])[sec]) \
        + rng.normal(0, 1e-3, len(t))
    dec = D.decompose(t, -2.5 * np.log10(F), np.full(len(t), 1e-3), "mag", settings=D.Settings(max_components=6))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1 and len(dec.components) <= 2
    c = ebs[0]
    assert abs(c.period - 3.1234) < 1e-4 and abs(c.amplitude - 0.20) < 0.005
    assert abs(c.eb.p("phII") - 0.42) < 0.002
    d = [c.sec_dphi[s] for s in sorted(c.sec_dphi)]
    assert np.allclose(d, [-0.02, 0.0, 0.02], atol=0.002)
    assert dec.rms < 1.1e-3


def test_eccentric_without_apsidal_motion():
    """Excentrická EB bez stáčania apsíd: dφ_II po sektoroch sa neprijme."""
    rng = np.random.default_rng(7)
    t = np.concatenate([tess(), tess(2459086.0)])
    F = 1 + _eb_aps(t, 3.1234, 2459001.1, 0.20, 0.15, 0.42) + rng.normal(0, 1e-3, len(t))
    dec = D.decompose(t, -2.5 * np.log10(F), np.full(len(t), 1e-3), "mag", settings=D.Settings(max_components=4))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1 and not ebs[0].sec_dphi


def test_eb_depth_over_100_percent_rejected():
    c = D.Component(kind="eb", period=1.0)
    c.eb = EB.EBFit(kind="mik", sign=-1.0, names=["A1", "A2"], values=np.array([25.0, 1.1]),
                    errors=np.zeros(2), n_cos=0, n_sin=0, t_ref=0.0, rms=0.0, n=0, bic=0.0, n_par=0)
    assert not D._eb_physical(c)
    c.eb.values = np.array([0.3, 0.1])
    assert D._eb_physical(c)


def test_split_minimum_not_counted_twice():
    """Rozštiepené minimum (blízko seba) nie sú dve minimá dvojhviezdy."""
    t = np.linspace(0, 30, 3000)
    ph = np.mod(t / 1.0, 1)
    y = 0.2 * np.exp(-0.5 * ((ph - 0.50) / 0.03) ** 2) + 0.2 * np.exp(-0.5 * ((ph - 0.58) / 0.03) ** 2)
    assert n_minima(t, y, 1.0) == 1


def test_catalog_mirror_fallback_and_message():
    """Pri výpadku hlavného servera (502/404) sa skúsi zrkadlo; ak padnú všetky, správa je zrozumiteľná."""
    import urllib.error
    from lca.core import catalogs as K
    calls = []

    def fake(url, params=None, data=None, timeout=None):
        calls.append(url)
        if "cds.unistra" in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return b"ok"
    orig = K.http_get
    K.http_get = fake
    try:
        assert K.http_get_any(K.SIMBAD_TAP, pause=0) == b"ok"
        assert calls[0].startswith("https://simbad.cds") and calls[-1].startswith("https://simbad.cfa")
        K.http_get = lambda *a, **k: (_ for _ in ()).throw(urllib.error.HTTPError("u", 502, "Bad", None, None))
        r = K.vsx(name="X")
        assert "502" in r["_error"] and r["_error"].startswith("VSX:")
    finally:
        K.http_get = orig


def test_oc_t0_aligned_to_primary():
    """T0 efemeridy zo sekundárneho minima (model prehodil minimá) → posun na primárne; inak O−C ~ P/2."""
    from lca.core import oc
    P, T0 = 0.3877, 2459640.99
    mins = [oc.MinTime(T0 + n * P + 1e-4 * np.sin(n), 1e-4, "p", "t") for n in range(0, 300, 7)] + \
           [oc.MinTime(T0 + (n + 0.5) * P, 1e-4, "s", "t") for n in range(0, 300, 7)]
    t_bad = T0 + 0.5 * P + 0.01 * P
    t_new = oc.align_t0(mins, t_bad, P)
    assert t_new is not None and abs(((t_new - T0) / P + 0.5) % 1 - 0.5) < 0.002
    assert oc.align_t0(mins, T0 + 0.02 * P, P) is None        # malý posun = O−C, nemeniť
    assert oc.n_groups(mins) == 1
    far = [oc.MinTime(m.time + 700, m.sigma, m.kind, m.source) for m in mins]
    assert oc.n_groups(mins + far) == 2
