"""Testy výpočtového jadra. Spustenie: python -m pytest tests  (alebo python tests/test_core.py)

Referencie sú nezávislé od testovaného kódu: syntetické dáta so známymi parametrami,
vlastná implementácia GLS podľa Zechmeister & Kürster (2009) a fyzikálne limity časových korekcií.
"""
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import io, period as per, preprocess as pp, project_io, timesys  # noqa: E402
from lca.core.model import Dataset, Project  # noqa: E402

RNG = np.random.default_rng(42)


def _sampled_times(n=1500, days=30.0):
    """Nerovnomerné časy s nočnými medzerami (ako pozemné pozorovania)."""
    t = np.sort(RNG.uniform(0, days, n))
    t = t[(t % 1.0) < 0.35]            # len "noc"
    return 2459000.0 + t


def gls_reference(t, y, e, f):
    """Nezávislý GLS (Zechmeister & Kürster 2009, rov. 4–20), normalizácia 'standard'."""
    w = 1 / e ** 2; w = w / w.sum()
    Y = np.sum(w * y); YY = np.sum(w * y * y) - Y * Y
    out = []
    for fi in f:
        x = 2 * np.pi * fi * t
        c, s = np.cos(x), np.sin(x)
        C, S = np.sum(w * c), np.sum(w * s)
        YC = np.sum(w * y * c) - Y * C; YS = np.sum(w * y * s) - Y * S
        CC = np.sum(w * c * c) - C * C; SS = np.sum(w * s * s) - S * S; CS = np.sum(w * c * s) - C * S
        D = CC * SS - CS ** 2
        out.append((SS * YC ** 2 + CC * YS ** 2 - 2 * CS * YC * YS) / (YY * D))
    return np.array(out)


def test_gls_matches_reference():
    t = _sampled_times(600, 20)
    y = 0.3 * np.sin(2 * np.pi * 1.7 * t) + RNG.normal(0, 0.05, len(t))
    e = RNG.uniform(0.03, 0.08, len(t))
    from astropy.timeseries import LombScargle
    f = np.linspace(0.5, 3.0, 50)
    tr = t - np.floor(t.min())
    ours = LombScargle(tr, y, e, fit_mean=True, center_data=True).power(f, method="cython")
    ref = gls_reference(tr, y, e, f)
    assert np.allclose(ours, ref, rtol=1e-6, atol=1e-9)


def test_gls_recovers_frequency_with_error():
    f_true = 2.345678
    t = _sampled_times()
    sig = 0.02
    y = 12.0 + 0.15 * np.sin(2 * np.pi * f_true * (t - t[0]) + 0.7) + RNG.normal(0, sig, len(t))
    e = np.full(len(t), sig)
    r = per.gls(t, y, e, 0.1, 10.0, 10, 1)
    assert abs(r.best_frequency - f_true) < 5 * r.sigma_f, (r.best_frequency, r.sigma_f)
    assert r.sigma_f < 1e-3
    assert abs(r.amplitude - 0.15) < 0.01
    assert r.fap < 1e-10


def test_multiharmonic_finds_true_period_of_eclipsing_binary():
    """Dva rovnaké zákryty za periódu: 1 harmonická dá P/2, viac harmonických + P×2 kontrola dá P."""
    P, T0 = 2.78, 2459000.3
    t = 2459000.0 + np.sort(RNG.uniform(0, 25, 3000))
    ph = np.mod((t - T0) / P, 1)
    d = lambda x: np.minimum(np.abs(x), 1 - np.abs(x))
    y = 10.0 + 0.40 * np.exp(-0.5 * (d(ph) / 0.02) ** 2) + 0.35 * np.exp(-0.5 * (d(ph - 0.5) / 0.02) ** 2)
    y += RNG.normal(0, 0.003, len(t))
    r1 = per.gls(t, y, None, 0.05, 5, 10, 1)
    assert abs(r1.best_period - P / 2) < 0.01
    r4 = per.gls(t, y, None, 0.05, 5, 10, 4)
    assert any(abs(p.period - P) < 0.01 for p in r4.peaks[:3])
    # epocha minima z modelu (primárne minimum = hlbšie, mag = maximum hodnoty)
    t0 = per.epoch_of_extremum(t, y, None, P, "mag", nterms=12)
    k = np.round((t0 - T0) / P)
    assert abs(t0 - (T0 + k * P)) < 0.003


def test_frequency_grid_limits():
    t = np.linspace(0, 10, 100)
    g = per.frequency_grid(t, 0.1, 1.0, 10)
    assert np.isclose(g[1] - g[0], 1 / 100)
    try:
        per.frequency_grid(t, 0, 1e6, 100)
        raise AssertionError("mala byť chyba pre príliš veľkú mriežku")
    except ValueError:
        pass


def test_time_conversions():
    ra, dec = 40.0, 3.0          # cca XY Cet
    jd = np.array([2459144.8, 2459300.2, 2459447.9])
    bjd = timesys.convert(jd, "JD_UTC", "BJD_TDB", ra, dec)
    hjd = timesys.convert(jd, "JD_UTC", "HJD_UTC", ra, dec)
    # roemerovské oneskorenie je max. ~8.3 min; TDB−UTC v rokoch 2020–21 = 69.184 s
    assert np.all(np.abs(hjd - jd) < 8.4 / 1440)
    diff_s = (bjd - hjd) * 86400
    assert np.all(np.abs(diff_s - 69.184) < 5.0), diff_s     # Eastman a kol. 2010: HJD vs BJD do ~4 s
    back = timesys.convert(bjd, "BJD_TDB", "JD_UTC", ra, dec)
    assert np.max(np.abs(back - jd)) * 86400 < 1e-3
    back_h = timesys.convert(hjd, "HJD_UTC", "JD_UTC", ra, dec)
    assert np.max(np.abs(back_h - jd)) * 86400 < 1e-3
    assert np.allclose(timesys.convert(bjd, "BJD_TDB", "BTJD"), bjd - 2457000)
    assert np.allclose(timesys.convert(jd, "JD_UTC", "MJD_UTC"), jd - 2400000.5)
    assert abs(timesys.parse_sexagesimal("02 40 00", True) - 40.0) < 1e-9
    assert abs(timesys.parse_sexagesimal("-03 30 00", False) + 3.5) < 1e-9


def test_detrend_and_outliers_and_binning():
    t = np.linspace(0, 5, 2000)
    y = 10 + 0.05 * t + RNG.normal(0, 0.01, len(t))
    act = np.ones(len(t), bool)
    yd, trend = pp.detrend(t, y, act, "mag", "poly", 1)
    assert abs(np.polyfit(t, yd, 1)[0]) < 2e-3
    bad = RNG.choice(len(t), 15, replace=False)
    y2 = yd.copy(); y2[bad] += 0.3
    out = pp.find_outliers(t, y2, act, "running", 0.2, 5.0)
    assert set(np.where(out)[0]) == set(bad)
    bt, by, be = pp.bin_time(t, yd, np.full(len(t), 0.01), 0.1)
    assert len(bt) in (50, 51) and np.all(be > 0)   # posledný bod (t=5) padne do 51. binu
    # flux <-> mag
    m, em = pp.flux_to_mag(np.array([1.0, 10.0]), np.array([0.01, 0.1]))
    assert np.allclose(m, [0, -2.5]) and np.allclose(em, 0.0108574, atol=1e-6)


def test_import_formats(tmp=tempfile.gettempdir()):
    p = os.path.join(tmp, "lca_t1.csv")
    with open(p, "w") as f:
        f.write("# komentár\nHJD;mag;err\n")
        for i in range(30):
            f.write(f"{2459000.1 + i * 0.01:.5f};{12 + 0.01 * i:.4f};0.005\n")
    L = io.read_lines(p); s = io.guess_spec(L)
    assert s.delimiter == "semicolon" and s.col_time == 0 and s.col_value == 1 and s.col_error == 2
    d = io.build_dataset(L, s)
    assert d.n == 30 and d.has_errors
    aavso = ("JD,Magnitude,Uncertainty,HQuncertainty,Band,Observer Code,Fainter Than\n"
             "2459000.5,11.20,0.01,,V,ABC,0\n2459000.6,<12.5,,,Vis.,XYZ,1\n"
             "2459000.7,11.25,0.02,,V,ABC,0\n2459000.8,11.9,,,Vis.,XYZ,0\n")
    ds = io.read_aavso_csv(aavso.splitlines(), "TT")
    bands = {x.band: x.n for x in ds}
    assert bands == {"V": 2, "Vis.": 1}
    ext = ["#TYPE=EXTENDED", "#OBSCODE=MUH", "#DELIM=,", "#DATE=HJD",
           "XY CET,2459144.81,9.12,0.005,V,NO,STD,C1,9.5,K1,10.1,1.2,na,X1,",
           "XY CET,2459144.82,9.13,0.005,V,NO,STD,C1,9.5,K1,10.1,1.2,na,X1,"]
    de = io.read_aavso_extended(ext)
    assert len(de) == 1 and de[0].n == 2 and de[0].time_system == "HJD_UTC"


def test_project_roundtrip(tmp=tempfile.gettempdir()):
    p = Project()
    d = Dataset("A", t=np.array([3.0, 1.0, 2.0]), y=np.array([1.0, 2.0, 3.0]), e=np.array([0.1, 0.1, 0.1]))
    d.active[1] = False; d.y = d.y + 1
    p.add(d); p.star.name = "X"; p.analysis.period = 1.234
    path = os.path.join(tmp, "lca_t.lcaproj")
    project_io.save_project(p, path)
    q = project_io.load_project(path)
    e = q.datasets[0]
    assert np.allclose(e.t, [1, 2, 3]) and np.allclose(e.y, d.y) and list(e.active) == list(d.active)
    assert np.allclose(e.y_raw, [2, 3, 1]) and q.analysis.period == 1.234
    e.restore_original(); assert np.allclose(e.y, [2, 3, 1]) and e.active.all()


if __name__ == "__main__":
    fails = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("OK  ", name)
            except Exception as ex:
                fails += 1; print("FAIL", name, repr(ex))
    sys.exit(1 if fails else 0)
