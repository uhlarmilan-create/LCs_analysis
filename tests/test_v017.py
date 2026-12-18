"""v0.17: export pre SWINGERsim, paleta príkazov, HTML report, zriedenie veľkých grafov."""
import csv
import numpy as np
import pytest
from lca.core import swinger, oc, report
from lca.core.model import Dataset, Project


def _proj():
    pr = Project(); pr.star.name = "BO CVn"; pr.star.ra_deg = 209.784; pr.star.dec_deg = 40.819
    t = 2459000 + np.arange(0, 2, 2 / 1440)
    pr.datasets.append(Dataset("TESS s23", t, 10 + 0.2 * np.cos(2 * np.pi * t / 0.5175), 0.002 + 0 * t,
                               time_system="BJD_TDB"))
    pr.datasets.append(Dataset("VYVAR", 2461154.3 + np.arange(100) / 1440, 9.6 + np.zeros(100), None,
                               time_system="HJD_UTC"))
    return pr


def _rows(path):
    with open(path) as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


def test_minima_table(tmp_path):
    p = tmp_path / "m.csv"
    mins = [oc.MinTime(2459000.1, 2e-4, "p", "TESS, s23"), oc.MinTime(2459000.36, 0, "s", "x"),
            oc.MinTime(2459001.0, 1e-4, "p", "y", use=False)]
    n, noerr = swinger.write_minima(p, mins, "A", "BJD_TDB", star="X")
    assert (n, noerr) == (2, 1)
    swinger.write_minima(p, [oc.MinTime(2459000.2, 1e-3, "p", "B")], "B", "BJD_TDB", append=True)
    r = _rows(p)
    assert [x["pair"] for x in r] == ["A", "A", "B"] and r[0]["type"] == "p" and r[1]["type"] == "s"
    assert r[0]["source"] == "TESS_s23"                       # čiarka by rozbila CSV
    assert "# time_system: BJD_TDB" in open(p).read()
    with pytest.raises(ValueError):
        swinger.write_minima(p, mins, "A", "HJD_UTC", append=True)   # iný časový systém do tej istej tabuľky


def test_lc_table_converts_and_bins(tmp_path):
    pr = _proj()
    n, seg = swinger.write_lc(tmp_path / "lc.csv", pr, bin_min=10)
    r = _rows(tmp_path / "lc.csv")
    assert seg == 2 and len(r) == n
    f = np.array([float(x["flux"]) for x in r]); s = np.array([float(x["sigma"]) for x in r])
    assert np.all(s > 0) and 0.7 < np.median(f) < 1.3
    vy = [float(x["time"]) for x in r if x["segment"] == "VYVAR"]
    assert abs(vy[0] - 2461154.3) * 1440 < 15                 # HJD_UTC → BJD_TDB: posun ~1 min + binovanie
    n2, _ = swinger.write_lc(tmp_path / "w.csv", pr, P=0.5175, T0=2459000.0, half_window=0.05)
    assert n2 < len(pr.datasets[0].t) + 100


def test_config_and_model_roundtrip(tmp_path):
    pr = _proj()
    y = swinger.write_config(tmp_path / "f.yaml", pr.star, {"A": 0.5174651}, tmp_path / "m.csv", tmp_path / "lc.csv", P3=1500)
    txt = open(y).read()
    assert "hierarchy: {out: [A, m3], A: [m1, m2]}" in txt and "P: 1500.0" in txt and "lc:" in txt
    y2 = swinger.write_config(tmp_path / "g.yaml", pr.star, {"A": 0.5, "B": 1.2}, tmp_path / "m.csv", e=0.1)
    assert 'topology: "2+2"' in open(y2).read() and "apsidal" in open(y2).read()
    p = tmp_path / "stage1_oc.csv"
    p.write_text("# x\npair,type,epoch,time,sigma,source,o_c_d,model_d,residual_d\nA,p,0,2459000.1,0.0002,s,0.001,0.0009,0.0001\n")
    m = swinger.read_model(p)
    assert m[0][1] == "p" and abs(m[0][0] - 2459000.0999) < 1e-9 and not m[0][3]
    p2 = tmp_path / "pred.csv"
    p2.write_text("pair,type,bjd_tdb,sigma_min\nA,s,2461500.2,1.5\n")
    assert swinger.read_model(p2)[0][3]


def test_palette_score():
    pytest.importorskip("PySide6")
    from lca.gui.palette import score, fold
    assert fold("O−C Minimá") == "o-c minima"
    assert score("perioda", "Periodogram › Vypočítat") > 0
    assert score("minima noc", "O−C › Minima z nocí…") > score("minima noc", "Analýza › Minima z celého pole") 
    assert score("xyz", "O−C › Fit") == 0


def test_report_builds():
    pr = _proj()
    mins = [oc.MinTime(2459000.0 + 0.5175 * e, 2e-4, "p", "s") for e in range(0, 400, 20)]
    st = {"mins": mins, "T0": 2459000.0, "P": 0.5175, "ph": 0.5,
          "fit": oc.fit(mins, 2459000.0, 0.5175, oc.OCModel()), "m12": 2.0}
    pr.analysis.period = 0.5175; pr.analysis.t0 = 2459000.0
    h = report.build(pr, None, st, "BJD_TDB")
    assert h.startswith("<!DOCTYPE html>") and h.count("<img") == 3 and "O−C" in h


def test_thin_big_plot():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from lca.gui.plots import DataPlot, BIG
    pr = Project(); t = 2455000 + np.arange(BIG + 5000) / 1440.
    pr.datasets.append(Dataset("big", t, 10 + 0 * t, None, time_system="BJD_TDB"))
    dp = DataPlot(); dp.show_project(pr)
    it = dp.listDataItems()[0]
    assert it.opts.get("autoDownsample") and it.opts.get("clipToView")
