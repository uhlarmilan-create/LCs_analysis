"""v1.0.0-beta: opravy z prehliadky kódu (prepojenie so SWINGERsim, časové systémy, O−C excentrickej dráhy)."""
import ast
import csv
import os

import numpy as np
import pytest

from lca.core import oc, predict, swinger, timesys
from lca.core.model import Dataset, Project, Star

RA, DEC = 338.9, 57.5


def _gui(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "cfg"))
    return QApplication.instance() or QApplication([])


def _window(pr):
    from lca.gui.main_window import MainWindow
    w = MainWindow(); w.project = pr; w._build()
    return w


def _close(w, app):
    w.project.modified = False; w.close(); app.processEvents()


def _rows(path):
    with open(path) as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


# ------------------------------------------------------------------ F1, F5: fit.time_system = systém zapísaných miním
def test_yaml_time_system_of_minima(tmp_path, monkeypatch):
    app = _gui(tmp_path, monkeypatch)
    from lca.gui.swingerdlg import SwingerDialog
    t = 2459000 + np.linspace(0, 10, 300)
    pr = Project(star=Star("X", RA, DEC))
    pr.datasets.append(Dataset("V", t, 10 + 0 * t, 0.01 + 0 * t, time_system="HJD_UTC", band="V"))
    w = _window(pr); o = w.octab
    T = 2459000.1 + 1.5 * np.arange(5)
    o.mins = [oc.MinTime(x, 2e-4, "p", "obs") for x in T]
    o.s_p.setValue(1.5); o.s_t0.setValue(2459000.1)
    sd = SwingerDialog(o); sd.e_dir.setText(str(tmp_path)); sd.e_base.setText("X"); sd.cb_lc.setChecked(False)
    sd.export()
    y = open(tmp_path / "X_fit.yaml").read()
    assert swinger.file_time_system(tmp_path / "minima_X.csv") == "BJD_TDB" and "time_system: BJD_TDB" in y
    truth = timesys.convert(T, "HJD_UTC", "BJD_TDB", RA, DEC)
    got = np.array([float(r["time"]) for r in _rows(tmp_path / "minima_X.csv")])
    assert np.max(np.abs(got - truth)) * 86400 < 0.01                 # jeden prevod, nie dva (predtým +69 s)
    # zmiešané systémy: minimá ani konfigurácia nevzniknú
    os.remove(tmp_path / "X_fit.yaml")
    pr.datasets.append(Dataset("TESS", t, 10 + 0 * t, None, time_system="BJD_TDB", band="TESS"))
    sd.export()
    assert not (tmp_path / "X_fit.yaml").exists()
    txt = sd.txt.toPlainText()
    assert "SWINGERsim" in txt and ("fit.minima" in txt)
    _close(w, app)


# ------------------------------------------------------------------ F12: chyba binu nezahŕňa sklon vetvy zákrytu
def test_bin_sigma_ignores_slope():
    rng = np.random.default_rng(2)
    cad = 120.0
    t = 2459000 + np.arange(3000) * cad / 86400
    s0 = 1e-3
    slope = 2.0                                       # tok/deň: vetva zákrytu (0.0028 za 2 min)
    f = 1 - slope * (t - t[0]) + rng.normal(0, s0, len(t))
    tb, fb, sb, win = swinger.bin_for_model(t, f, np.full(len(t), s0), cad, 600.0)
    formal = s0 / np.sqrt(5)
    assert win == pytest.approx(600.0) and np.median(sb) / formal == pytest.approx(1.0, abs=0.15)
    # podhodnotené formálne chyby (skutočný šum 3×) poistka stále zachytí
    f3 = 1 - slope * (t - t[0]) + rng.normal(0, 3 * s0, len(t))
    _t, _f, sb3, _w = swinger.bin_for_model(t, f3, np.full(len(t), s0), cad, 600.0)
    assert np.median(sb3) / formal > 2.0


# ------------------------------------------------------------------ F2: Obnoviť pôvodné po prevode času
def test_restore_after_time_conversion(tmp_path, monkeypatch):
    app = _gui(tmp_path, monkeypatch)
    from lca.gui import dialogs
    t = 2459000 + np.arange(20.0)
    pr = Project(star=Star("X", RA, DEC))
    pr.datasets.append(Dataset("V", t, 10 + 0 * t, None, time_system="HJD_UTC"))
    w = _window(pr)
    w.table.selectRow(0)

    class D:
        def __init__(self, *a, **k):
            self.target = type("C", (), {"currentData": lambda s: "BTJD"})()

        def exec(self):
            return True

        def all_sets(self):
            return True
    monkeypatch.setattr(dialogs, "TimeConvertDialog", D)
    w.do_time_convert()
    d = w.project.datasets[0]
    assert d.time_system == "BTJD" and d.t[0] < 3000
    d.restore_original()
    expect = timesys.convert(t, "HJD_UTC", "BTJD", RA, DEC)
    assert d.time_system == "BTJD" and np.allclose(d.t, expect, atol=1e-9)
    _close(w, app)


# ------------------------------------------------------------------ F3, F4, F7: načítanie modelu SWINGERsim
def test_load_model_pair_system_and_table(tmp_path, monkeypatch):
    app = _gui(tmp_path, monkeypatch)
    from PySide6.QtWidgets import QFileDialog
    from lca.gui.swingerdlg import SwingerDialog
    t = 2459000 + np.linspace(0, 10, 300)
    pr = Project(star=Star("X", RA, DEC))
    pr.datasets.append(Dataset("V", t, 10 + 0 * t, None, time_system="HJD_UTC"))
    w = _window(pr); o = w.octab
    o.mins = [oc.MinTime(2459000.1 + 1.5 * k, 2e-4, "p", "obs") for k in range(4)]
    o.s_p.setValue(1.5); o.s_t0.setValue(2459000.1)
    p = tmp_path / "stage1_predictions.csv"
    p.write_text("pair,type,epoch,time_bjd_tdb,sigma_d\nA,p,10.0,2459015.1,0.001\nA,s,10.5,2459015.85,0.001\n")
    errs = []
    monkeypatch.setattr(w, "_err", lambda m: errs.append(str(m)))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(p), ""))
    sd = SwingerDialog(o)
    sd.load_model()
    want = timesys.convert(np.array([2459015.1]), "BJD_TDB", "HJD_UTC", RA, DEC)[0]
    assert not errs and o.sw_model[0][0] == pytest.approx(want, abs=1e-9)     # v systéme projektu
    assert abs(o.sw_model[0][0] - 2459015.1) * 86400 > 30
    o.sw_model = None
    sd.cmb_pair.setCurrentText("B"); sd.load_model()                           # pár B v tabuľke nie je
    assert errs and "B" in errs[-1] and o.sw_model is None
    q = tmp_path / "astrometry.csv"
    q.write_text("bjd_tdb,transit,psi_deg\n2459015.1,1,30\n")
    with pytest.raises(ValueError):
        swinger.read_model(q)
    _close(w, app)


# ------------------------------------------------------------------ F8: O−C fit excentrickej dráhy (φII ≠ 0.5)
def test_oc_fit_secondary_phase():
    P, T0, phII = 2.0, 2459000.0, 0.45
    rng = np.random.default_rng(1)
    ms = []
    for n in range(0, 400, 7):
        ms.append(oc.MinTime(T0 + n * P + rng.normal(0, 1e-4), 1e-4, "p", "x"))
        ms.append(oc.MinTime(T0 + (n + phII) * P + rng.normal(0, 1e-4), 1e-4, "s", "x"))
    f = oc.fit(ms, T0, P, oc.OCModel(), phII)
    assert abs(f.p()["T0"] - T0) * 1440 < 0.05 and f.rms * 1440 < 0.3 and f.chi2_red < 2
    fq = oc.fit(ms, T0, P, oc.OCModel(quad=True), phII)
    eph = predict.Ephemeris(T0, P, phII, fq)
    assert abs(eph.times([500], [True])[0] - (T0 + 500.45 * P)) * 86400 < 5
    assert abs(eph.times([500], [False])[0] - (T0 + 500 * P)) * 86400 < 5
    f5 = oc.fit([m for m in ms], T0, P, oc.OCModel(), 0.5)      # kruhová dráha: bez zmeny
    assert f5.model.phII == 0.5


# ------------------------------------------------------------------ F11, F15: kostra YAML (stage2, pár B, append)
def test_yaml_stage2_block_and_second_pair(tmp_path, monkeypatch):
    app = _gui(tmp_path, monkeypatch)
    from lca.gui.swingerdlg import SwingerDialog
    t = 2459000 + np.arange(0, 5, 120 / 86400)
    pr = Project(star=Star("X", RA, DEC))
    d = Dataset("TESS s1", t, 10 + 0.01 * np.sin(t), np.full(len(t), 1e-3), time_system="BJD_TDB", band="TESS",
                source="SPOC"); d.exposure_s = 120.0
    pr.datasets.append(d)
    w = _window(pr); o = w.octab
    o.mins = [oc.MinTime(2459000.1 + 1.5 * k, 2e-4, "p", "obs") for k in range(4)]
    o.s_p.setValue(1.5); o.s_t0.setValue(2459000.1)
    sd = SwingerDialog(o); sd.e_dir.setText(str(tmp_path)); sd.e_base.setText("X")
    sd.export()                                                     # pár A s krivkou
    y = open(tmp_path / "X_fit.yaml").read()
    assert "#   bjd_t0: 2458999.0" in y and "# stage2:" in y and "lc_X_A_TESS_2min.csv" in y
    # pár B z iného projektu: append, perióda páru A; e z fitu páru B patrí B
    pr2 = Project(star=Star("X", RA, DEC))
    d2 = Dataset("TESS s2", t + 3, 10 + 0.01 * np.sin(t), np.full(len(t), 1e-3), time_system="BJD_TDB",
                 band="TESS", source="SPOC"); d2.exposure_s = 120.0
    pr2.datasets.append(d2)
    w2 = _window(pr2); o2 = w2.octab
    o2.mins = [oc.MinTime(2459003.3 + 2.7 * k, 2e-4, "p", "obs") for k in range(4)]
    o2.s_p.setValue(2.7); o2.s_t0.setValue(2459003.3)
    sd2 = SwingerDialog(o2); sd2.e_dir.setText(str(tmp_path)); sd2.e_base.setText("X")
    sd2.cmb_pair.setCurrentText("B"); sd2.cb_append.setChecked(True); sd2.s_pb.setValue(1.5)
    monkeypatch.setattr(sd2, "_derived", lambda: (900.0, 0.12))
    sd2.export()
    y2 = open(tmp_path / "X_fit.yaml").read()
    assert "B: {P: 2.70000000, e: 0.1200" in y2 and "A: {P: 1.50000000, i:" in y2
    assert "pairs: {A: [lite], B: [lite, apsidal]}" in y2
    assert "lc_X_A_TESS_2min.csv" in y2 and "lc_X_B_TESS_2min.csv" in y2      # krivka páru A ostala
    assert {r["pair"] for r in _rows(tmp_path / "minima_X.csv")} == {"A", "B"}
    _close(w2, app); _close(w, app)


def test_write_config_e_dict_and_float():
    from types import SimpleNamespace
    st = SimpleNamespace(name="X", ra_deg=None, dec_deg=None)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "c.yaml")
        swinger.write_config(p, st, {"A": 1.0, "B": 2.0}, os.path.join(d, "m.csv"), e=0.2, e_pair="B")
        y = open(p).read()
        assert "B: {P: 2.00000000, e: 0.2000" in y and "A: {P: 1.00000000, i:" in y
        assert "bjd_t0: TODO" in y
        sk = swinger.read_skeleton(p)
        assert sk["e"] == {"B": 0.2} and sk["lc"] == []


# ------------------------------------------------------------------ F6: kľúče textov sú jedinečné
def test_i18n_and_tips_keys_unique():
    import lca
    base = os.path.dirname(lca.__file__)
    for fn in ("i18n.py", "tips.py"):
        tree = ast.parse(open(os.path.join(base, fn), encoding="utf-8").read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Dict):
                keys = [k.value for k in node.keys if isinstance(k, ast.Constant)]
                dup = {k for k in keys if keys.count(k) > 1}
                assert not dup, (fn, dup)


# ------------------------------------------------------------------ F13: minimá z nocí pri sadách mag aj tok
def test_night_minima_mixed_kinds(tmp_path, monkeypatch):
    app = _gui(tmp_path, monkeypatch)
    from lca.gui.nightdlg import NightMinimaDialog
    tt = 2459000.3 + np.linspace(-0.12, 0.12, 300)
    prof = 0.4 * np.exp(-0.5 * ((tt - 2459000.3) / 0.025) ** 2)
    rng = np.random.default_rng(4)
    pr = Project(star=Star("X", RA, DEC))
    pr.datasets.append(Dataset("mag", tt, 10 + prof + rng.normal(0, 0.003, len(tt)), None, time_system="BJD_TDB"))
    ft = tt + 1.0
    pr.datasets.append(Dataset("flux", ft, 1 - 0.3 * prof / 0.4 + rng.normal(0, 0.003, len(ft)), None,
                               time_system="BJD_TDB", value_kind="flux"))
    w = _window(pr); o = w.octab
    monkeypatch.setattr(w, "start_job", lambda fn, done, label="": done(fn(lambda f: None)))
    dlg = NightMinimaDialog(o); dlg.run()
    got = sorted(nm.time for _n, nm in dlg.rows if nm.complete)
    assert len(got) == 2
    assert abs(got[0] - 2459000.3) * 1440 < 2 and abs(got[1] - 2459001.3) * 1440 < 2
    _close(w, app)
