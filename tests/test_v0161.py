"""v0.16.1: robustný Mikulášekov fit s trendom, dávka minim z priečinka, export protokolov (STEP/SILICUPS)."""
import os
import numpy as np
from lca.core import minimum as MN, io
from lca.core.model import Dataset, Project


def _ew(t, T, P=0.35, tr=0.0, rng=None):
    ph = 2 * np.pi * (t - T) / P
    y = 10 + 0.18 * np.cos(ph) + 0.08 * np.cos(2 * ph)   # mag; minimum (najslabšie) pri t = T
    y = y + tr * (t - t.mean())
    if rng is not None:
        y = y + rng.normal(0, 0.006, len(t))
    return y


def test_mik_trend_whole_night_stays_near_minimum():
    rng = np.random.default_rng(3)
    t = np.linspace(0.0, 0.21, 150)
    T = 0.085
    y = _ew(t, T, tr=0.25, rng=rng)
    Tt = MN._mik_fit(t, y, None, T0=T + 0.003, trend=True)[0]
    assert abs(Tt - T) < 0.01, Tt


def test_eph_oc_primary_secondary():
    k, E, d = MN.eph_oc(100.5 * 0.4 + 1000 + 0.001, 0.4, 1000.0)
    assert k == "s" and E == 100.5 and abs(d - 0.001) < 1e-9
    k, E, d = MN.eph_oc(1000 + 7 * 0.4 - 0.002, 0.4, 1000.0)
    assert k == "p" and E == 7 and abs(d + 0.002) < 1e-9
    assert MN.eph_oc(1.0, None, None)[0] == ""


def _write_vyvar(path, star, T, rng):
    t = 2461154.32 + np.arange(0, 0.2, 60 / 86400)
    y = _ew(t, T, rng=rng)
    with open(path, "w") as fh:
        fh.write(f"# VYVAR test | Observer: X\n# Star: {star} | Type: EW\n# Setup: a | Filter: NoFilter\n"
                 "# Time: BJD_TDB at mid-exposure\n# BJD_TDB mag err\n")
        for a, b in zip(t, y):
            fh.write(f"{a:.6f} {b:.4f} 0.006\n")


def test_batch_files_and_vsx_oc(tmp_path):
    rng = np.random.default_rng(1)
    _write_vyvar(tmp_path / "A_x.txt", "AA Tst", 2461154.42, rng)
    _write_vyvar(tmp_path / "B_x.txt", "BB Tst", 2461154.40, rng)
    (tmp_path / "bad.txt").write_text("nothing here\n")
    P = 0.35
    eph = {"AA Tst": {"period": P, "epoch": 2461154.42 - 1000 * P - 0.002}}
    items = MN.batch_files(sorted(str(p) for p in tmp_path.iterdir()), lookup=lambda n: eph.get(n), n_boot=8)
    ok = {it["star"]: it for it in items if it["nm"] is not None and it["nm"].complete}
    assert set(ok) == {"AA Tst", "BB Tst"}
    assert ok["AA Tst"]["kind"] == "p" and abs(ok["AA Tst"]["oc"] * 1440 - 2.88) < 1.5
    assert abs(ok["BB Tst"]["nm"].time - 2461154.40) * 1440 < 2
    assert ok["AA Tst"]["ts"] == "BJD_TDB"
    assert any(it["error"] for it in items if it["file"].endswith("bad.txt"))


def test_export_protocols_roundtrip(tmp_path):
    t = 2461154.3 + np.arange(50) * 0.001
    ds = Dataset("BO_CVn", t, 9.6 + 0 * t, 0.01 + 0 * t, time_system="BJD_TDB", band="V")
    pr = Project(); pr.datasets.append(ds)
    paths = io.export_protocols(str(tmp_path), pr, "BO CVn")
    assert len(paths) == 1 and os.path.basename(paths[0]) == "BO_CVn.txt"
    txt = open(paths[0]).read().splitlines()
    assert "# Unit: mag" in txt and "# Time system: BJD_TDB" in txt and "# Filter: V" in txt
    lines = io.read_lines(paths[0]); spec = io.guess_spec(lines)
    back = io.build_dataset(lines, spec)
    assert back.time_system == "BJD_TDB" and np.allclose(back.t, t)
