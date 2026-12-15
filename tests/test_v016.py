"""v0.16: minimá z jednej noci (pozemné dáta) a import hlavičky VYVAR."""
import numpy as np

from lca.core import io, minimum as MN
from lca.core.ebmodel import psi_mik

HDR = """# VYVAR 0.9.0b1 - differential ensemble aperture photometry | Observer: Test Observer (TOBS)
# Star: BO CVn | Type: EW | Gaia DR4 1 | G=9.463
# Setup: NoFilter_60_2 | Filter: NoFilter | Exp: 60 s | Bin: 2
# Time: BJD_TDB at mid-exposure
# BJD_TDB          mag      err
"""


def _night(T, noise=0.005, seed=0, start=0.0, span=0.207, kind="EA", P=0.5):
    rng = np.random.default_rng(seed)
    t = 2461154.0 + np.arange(start, start + span, 0.0014)
    x = ((t - T) / P + 0.5) % 1 - 0.5
    m = 0.4 * psi_mik(x * P, 0.012, 1.2) if kind == "EA" else 0.17 * np.cos(4 * np.pi * x)
    return t, 10 + m + rng.normal(0, noise, len(t)), np.full(len(t), noise)


def test_vyvar_header():
    t, y, e = _night(2461154.1)
    txt = HDR + "\n".join(f"{a:.6f} {b:.4f} {c:.4f}" for a, b, c in zip(t, y, e))
    L = txt.splitlines()
    sp = io.guess_spec(L)
    assert sp.time_system == "BJD_TDB" and sp.name == "BO CVn" and sp.band == "NoFilter"
    assert sp.var_type == "EW" and sp.observer.startswith("Test Observer")
    d = io.build_dataset(L, sp)
    assert d.n == len(t) and d.time_system == "BJD_TDB"


def test_hjd_header_column():
    L = ["# HJD mag err", "2459000.1 10.0 0.01", "2459000.2 10.1 0.01", "2459000.3 10.0 0.01"]
    assert io.guess_spec(L).time_system == "HJD_UTC"


def test_ea_minimum_recovered():
    T = 2461154.0 + 0.1037
    errs, zs = [], []
    for seed in range(5):
        t, y, e = _night(T, seed=seed)
        res = [m for m in MN.night_minima(t, y, e, "mag", n_boot=20) if m.complete]
        assert len(res) == 1
        nm = res[0]
        errs.append((nm.time - T) * 1440); zs.append((nm.time - T) / nm.sigma)
        assert set(k for k, r in nm.results.items() if r.ok) >= {"kvw", "bis", "poly", "mik"}
    assert np.sqrt(np.mean(np.square(errs))) < 0.3          # minúty
    assert np.max(np.abs(zs)) < 4


def test_partial_and_edge_rejected():
    # minimum 0.02 d pred začiatkom noci → len výstupná vetva
    t, y, e = _night(2461154.0 + 0.03, start=0.03 + 0.005)
    res = MN.night_minima(t, y, e, "mag", n_boot=0)
    assert res and not any(m.complete for m in res)


def test_kvw_symmetric_parabola():
    t = np.linspace(0, 0.1, 80)
    f = -((t - 0.0531) / 0.02) ** 2
    T, s = MN.kvw(t, f)
    assert abs(T - 0.0531) < 1e-5


def test_no_minimum_in_flat_night():
    rng = np.random.default_rng(3)
    t = 2461154.0 + np.arange(0, 0.2, 0.0014)
    y = 10 + rng.normal(0, 0.01, len(t))
    assert [m for m in MN.night_minima(t, y, None, "mag", n_boot=0) if m.complete] == []
