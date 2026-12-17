"""v0.19.1: prepojenie so SWINGERsim – čas hviezdy z výrezov TESScut (TIMECORR), expozícia bodov
a súbory fit.lc podľa filtra a expozície, predpovede stage 1 späť do O−C, metóda miním."""
import csv
import math
import os

import numpy as np
import pytest
from astropy import units as u
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.io import fits
from astropy.time import Time

from lca.core import minimum, oc, project_io, surveys, swinger, undo
from lca.core.model import Dataset, Project

TBJD0 = 2457000.0


def _ltt_geocentre_d(jd_tdb, ra, dec):
    """Barycentrická korekcia stredu Zeme k smeru (ra, dec) [d] – nezávisle cez astropy."""
    t = Time(jd_tdb, format="jd", scale="tdb", location=EarthLocation.from_geocentric(0, 0, 0, u.m))
    return t.light_travel_time(SkyCoord(ra * u.deg, dec * u.deg), kind="barycentric").to_value(u.day)


def _rows(path):
    with open(path) as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


# ------------------------------------------------------------------ 1. čas hviezdy z TESScut
RA, DEC = 320.0, 60.0                 # hviezda
RA0, DEC0 = 332.0, 64.5               # referenčný smer FFI, 7.2° od hviezdy


def _ffi_times(n=400, cad_d=600 / 86400):
    t_sc = 2459800.0 + np.arange(n) * cad_d                    # čas na palube (TDB)
    tc = _ltt_geocentre_d(t_sc, RA0, DEC0)                      # korekcia pre referenčný smer
    return t_sc, t_sc + tc - TBJD0, tc                          # TIME v BTJD


def test_target_time_equals_astropy():
    t_sc, time, tc = _ffi_times()
    t = surveys.tess_target_time(time, tc, RA, DEC)
    truth = t_sc + _ltt_geocentre_d(t_sc, RA, DEC)
    assert np.max(np.abs(t - truth)) * 86400 < 1e-3                     # zhoda na 1 ms
    off = (time + TBJD0 - truth) * 86400
    assert np.max(np.abs(off)) > 5.0                                    # bez opravy chyba sekúnd až desiatok s


def _cutout(path, timecorr=True, timedel=True):
    t_sc, time, tc = _ffi_times()
    n, ny, nx = len(time), 9, 9
    yy, xx = np.mgrid[:ny, :nx]
    star = 5000.0 * np.exp(-((yy - 4) ** 2 + (xx - 4) ** 2) / 2.0)
    rng = np.random.default_rng(1)
    flux = 100.0 + star[None] * (1 - 0.1 * (np.abs(np.arange(n) - 200) < 10))[:, None, None]
    flux = flux + rng.normal(0, 2.0, (n, ny, nx))
    cols = [fits.Column("TIME", "D", array=time),
            fits.Column("FLUX", f"{ny * nx}E", dim=f"({nx},{ny})", array=flux.astype(np.float32)),
            fits.Column("FLUX_ERR", f"{ny * nx}E", dim=f"({nx},{ny})", array=np.full((n, ny, nx), 2.0, np.float32)),
            fits.Column("QUALITY", "J", array=np.zeros(n, np.int32))]
    if timecorr:
        cols.append(fits.Column("TIMECORR", "E", array=tc.astype(np.float32)))
    h1 = fits.BinTableHDU.from_columns(cols)
    h1.header["BJDREFI"] = 2457000; h1.header["BJDREFF"] = 0.0
    if timedel:
        h1.header["TIMEDEL"] = 600 / 86400
    h0 = fits.PrimaryHDU(); h0.header["SECTOR"] = 55; h0.header["RA_OBJ"] = RA; h0.header["DEC_OBJ"] = DEC
    fits.HDUList([h0, h1]).writeto(path)
    return t_sc


def test_tesscut_photometry_uses_target_time(tmp_path):
    t_sc = _cutout(tmp_path / "c.fits")
    t, mag, err, info = surveys.tesscut_photometry(str(tmp_path / "c.fits"), RA, DEC)
    truth = t_sc + _ltt_geocentre_d(t_sc, RA, DEC)
    # TIMECORR je v súbore float32 (ako vo výrezoch MAST): presnosť ~ 1e-8 d
    assert len(t) == len(t_sc) and np.max(np.abs(t - truth)) * 86400 < 0.01
    assert info["exposure_s"] == pytest.approx(600.0) and "TIMECORR" in info["time_note"]
    t2, *_r, info2 = surveys.tesscut_photometry(str(tmp_path / "c.fits"))          # súradnice z hlavičky
    assert np.allclose(t2, t, atol=1e-9)


def test_tesscut_without_timecorr_says_so(tmp_path):
    _cutout(tmp_path / "c.fits", timecorr=False, timedel=False)
    t, mag, err, info = surveys.tesscut_photometry(str(tmp_path / "c.fits"), RA, DEC)
    time = fits.getdata(tmp_path / "c.fits", 1)["TIME"]
    assert np.allclose(t, time + TBJD0) and "no TIMECORR" in info["time_note"]
    # bez TIMEDEL: medián rozdielov TIME, ktoré nesú aj zmenu barycentrickej korekcie (~0.02 s)
    assert info["exposure_s"] == pytest.approx(600.0, abs=0.1)


def test_cadence_of_light_curve_files(tmp_path):
    n = 300
    time = 3000.0 + np.arange(n) * 2 / 1440
    h1 = fits.BinTableHDU.from_columns([fits.Column("TIME", "D", array=time),
                                        fits.Column("PDCSAP_FLUX", "E", array=np.full(n, 1000.0, np.float32)),
                                        fits.Column("PDCSAP_FLUX_ERR", "E", array=np.full(n, 1.0, np.float32)),
                                        fits.Column("QUALITY", "J", array=np.zeros(n, np.int32))])
    h1.header["BJDREFI"] = 2457000; h1.header["TIMEDEL"] = 0.00138888888888889
    h0 = fits.PrimaryHDU(); h0.header["SECTOR"] = 17; h0.header["TESSMAG"] = 9.5
    fits.HDUList([h0, h1]).writeto(tmp_path / "lc.fits")
    t, m, e, info = surveys.read_tess_fits(str(tmp_path / "lc.fits"))
    assert info["exposure_s"] == pytest.approx(120.0)
    assert surveys.cadence_s(None, time) == pytest.approx(120.0)
    assert surveys.cadence_s(None, None) is None


# ------------------------------------------------------------------ 2. expozícia a súbory fit.lc
@pytest.mark.parametrize("band, source, want", [
    ("TESS", "TESS SPOC", "TESS"), ("V", "", "V"), ("Rc", "", "R"), ("I", "", "I"), ("Ic", "", "I"),
    ("G", "Gaia DR3", "Gaia_G"), ("BP", "Gaia DR3", "Gaia_BP"), ("RP", "Gaia DR3", "Gaia_RP"),
    ("r", "", None), ("i", "", None), ("g", "ASAS-SN", None), ("G", "", None), ("ZTF g", "ZTF", None),
    ("Kp", "Kepler LC", "Kepler"), ("CV", "", None), ("g", "Pan-STARRS1", "PS_g"), ("y", "Pan-STARRS1", "PS_y"),
    ("g", "SDSS", "SDSS_g"), ("SDSS_z", "", "SDSS_z"), ("PS1_i", "", "PS_i"), ("u", "", None)])
def test_passbands(band, source, want):
    assert swinger.sw_band(band, source) == want


def _box(t, w_s):
    """Presný priemer f(t) = sin(2πt/0.3) + 0.3 cos(2πt/0.07) cez okno šírky w_s so stredom t."""
    h = w_s / 86400 / 2

    def F(x):          # primitívna funkcia
        return -0.3 / (2 * np.pi) * np.cos(2 * np.pi * x / 0.3) + 0.3 * 0.07 / (2 * np.pi) * np.sin(2 * np.pi * x / 0.07)
    return (F(t + h) - F(t - h)) / (2 * h)


def test_binning_keeps_a_known_window():
    cad = 120.0
    t = 2459000.0 + np.arange(1000) * cad / 86400
    t = np.delete(t, np.r_[103:110, 500:503])                        # dve medzery
    t0 = t - 2459000.0
    f = _box(t0, cad)                                                # body = priemery cez 2 min
    s = np.full(len(t), 1e-3)
    tb, fb, sb, win = swinger.bin_for_model(t, f, s, cad, 600.0)
    assert win == pytest.approx(600.0)                               # 5 susedných 2-min bodov = okno 10 min
    # binovaný bod = priemer cez 10 min (presnosť JD v double ~ 4e-10 d → 1e-8 vo f); 2-min okno je ďaleko
    assert np.max(np.abs(fb - _box(tb - 2459000.0, 600.0))) < 1e-7
    assert np.max(np.abs(fb - _box(tb - 2459000.0, cad))) > 1e-3
    assert np.all(sb >= 1e-3 / math.sqrt(5) - 1e-12)
    # žiadna skupina neprekračuje medzeru: počet = súčet celých pätíc v súvislých úsekoch
    runs = np.split(np.arange(len(t)), np.nonzero(np.diff(t) > 1.5 * cad / 86400)[0] + 1)
    assert len(tb) == sum(len(r) // 5 for r in runs)
    t2, f2, s2, w2 = swinger.bin_for_model(t, f, s, cad, 150.0)      # bin < 1.5 kadencie: bez zmeny
    assert len(t2) == len(t) and w2 == cad


def _project():
    pr = Project(); pr.star.name = "Test Star"; pr.star.ra_deg = 320.0; pr.star.dec_deg = 60.0
    t2 = 2459000 + np.arange(0, 3, 2 / 1440)
    pr.datasets.append(Dataset("TESS s20 SPOC 120s", t2, 10 + 0.1 * np.cos(2 * np.pi * t2 / 0.8), 0.001 + 0 * t2,
                               time_system="BJD_TDB", band="TESS", source="TESS SPOC", exposure_s=120.0))
    t10 = 2459400 + np.arange(0, 3, 10 / 1440)
    pr.datasets.append(Dataset("TESSCut s50", t10, 10 + 0.1 * np.cos(2 * np.pi * t10 / 0.8), 0.001 + 0 * t10,
                               time_system="BJD_TDB", band="TESS", source="TESSCut", exposure_s=600.0))
    tv = 2459500.3 + np.arange(200) / 1440
    pr.datasets.append(Dataset("VYVAR V", tv, 9.6 + 0 * tv, 0.005 + 0 * tv, time_system="HJD_UTC", band="V"))
    pr.datasets.append(Dataset("ZTF g", tv + 1, 12 + 0 * tv, 0.01 + 0 * tv, time_system="BJD_TDB", band="ZTF g",
                               source="ZTF"))
    pr.datasets.append(Dataset("Kepler Q3 LC", tv + 2, 11 + 0 * tv, 0.001 + 0 * tv, time_system="BJD_TDB",
                               band="Kp", source="Kepler LC", exposure_s=1765.5))
    return pr


def test_one_file_per_band_and_exposure(tmp_path):
    pr = _project()
    ent, skipped, notes = swinger.write_lcs(str(tmp_path), "Test Star", "A", pr)
    got = {(x["band"], x["exposure_min"], x["n_sub"], x["segments"]) for x in ent}
    assert got == {("TESS", 2.0, 1, 1), ("TESS", 10.0, 5, 1), ("V", 0.0, 1, 1), ("Kepler", 29.425, 15, 1)}
    assert set(skipped) == {("ZTF g", "band", "ZTF g")}
    assert notes == [("VYVAR V", "unknown")]
    for x in ent:
        r = _rows(x["file"])
        assert len(r) == x["n"] and os.path.basename(x["file"]).startswith("lc_Test_Star_A_")
        assert f"exposure (window of one point): {x['exposure_min']:g} min" in open(x["file"]).read()
    # binovanie 10 min: 2-min sada → okno 10 min, spolu s výrezom v jednom súbore; V (neznáma) nebinovaná
    ent2, _s, notes2 = swinger.write_lcs(str(tmp_path), "b", "A", pr, bin_min=10)
    got2 = {(x["band"], x["exposure_min"], x["segments"]) for x in ent2}
    assert got2 == {("TESS", 10.0, 2), ("V", 0.0, 1), ("Kepler", 29.425, 1)} and notes2 == [("VYVAR V", "unknown_nobin")]


def test_config_lists_every_light_curve(tmp_path):
    pr = _project()
    ent, _s, _n = swinger.write_lcs(str(tmp_path), "x", "A", pr)
    y = swinger.write_config(tmp_path / "f.yaml", pr.star, {"A": 0.8}, tmp_path / "m.csv", lc=ent)
    txt = open(y).read()
    assert txt.count("    - {file: lc_x_A_") == 4 and "band: Kepler, exposure_min: 29.425, n_sub: 15}" in txt
    assert "band: TESS, exposure_min: 10, n_sub: 5}" in txt and "band: V, exposure_min: 0, n_sub: 1}" in txt
    y2 = swinger.write_config(tmp_path / "g.yaml", pr.star, {"A": 0.8}, tmp_path / "m.csv", tmp_path / "lc.csv",
                              exposure_min=30)                                     # starý tvar volania
    assert "{file: lc.csv, band: TESS, exposure_min: 30, n_sub: 15}" in open(y2).read()
    with pytest.raises(ValueError):
        swinger.write_config(tmp_path / "h.yaml", pr.star, {"A": 0.8}, tmp_path / "m.csv",
                             lc=[{"file": "a.csv", "band": "Kp", "exposure_min": 29.4, "n_sub": 15}])
    assert [swinger.n_sub_for(x) for x in (0, 2, 2.0001, 10, 30, 60)] == [1, 1, 2, 5, 15, 15]


def test_exposure_is_kept_in_project_and_undo(tmp_path):
    pr = _project()
    project_io.save_project(pr, str(tmp_path / "p.lcaproj"))
    p2 = project_io.load_project(str(tmp_path / "p.lcaproj"))
    assert [d.exposure_s for d in p2.datasets] == [120.0, 600.0, None, None, 1765.5]
    import json
    js = json.load(open(tmp_path / "p.lcaproj"))
    for d in js["datasets"]:
        d.pop("exposure_s")                                                         # projekt z verzie 0.19.0
    json.dump(js, open(tmp_path / "old.lcaproj", "w"))
    assert all(d.exposure_s is None for d in project_io.load_project(str(tmp_path / "old.lcaproj")).datasets)
    st = undo.snapshot(pr, [], "x")
    assert [d.exposure_s for d in undo.restore(st)] == [120.0, 600.0, None, None, 1765.5]


# ------------------------------------------------------------------ 3. predpovede stage 1 späť do O−C
def test_stage1_predictions_load(tmp_path):
    p = tmp_path / "stage1_predictions.csv"
    p.write_text("pair,type,epoch,time_bjd_tdb,sigma_d\nA,p,10,2461000.1,0.0001\nA,s,10,2461000.5,0.0002\n")
    r = swinger.read_model(p)
    assert r == [(2461000.1, "p", "A", True), (2461000.5, "s", "A", True)]


# ------------------------------------------------------------------ 4. metóda minima
def test_method_column(tmp_path):
    mins = [oc.MinTime(2459000.1, 2e-4, "p", "noc:X", method="night:kvw+mik"),
            oc.MinTime(2459000.5, 3e-4, "s", "model:TESS s20", method="eb-model"),
            oc.MinTime(2459001.1, 2e-4, "p", "file")]
    swinger.write_minima(tmp_path / "m.csv", mins, "A", "BJD_TDB")
    assert [r["method"] for r in _rows(tmp_path / "m.csv")] == ["LCA:night:kvw+mik", "LCA:eb-model", "LCs_analysis"]
    d = mins[0].as_dict()
    assert d["m"] == "night:kvw+mik" and oc.MinTime.from_dict(d) == mins[0]
    assert "m" not in mins[2].as_dict() and oc.MinTime.from_dict(mins[2].as_dict()).method == ""
    assert oc.mean_ps(mins[:2], 2459000.1, 0.8, 0.5)[0].method == "p+s mean"


def test_method_label():
    class R:
        def __init__(self, ok):
            self.ok = ok
    nm = minimum.NightMinimum(1.0, 0.9, 1.1, 0.2, 30)
    assert minimum.method_label(nm) == "night"
    nm.results = {"kvw": R(True), "bis": R(False), "mik": R(True)}
    assert minimum.method_label(nm) == "night:kvw+mik"


def test_minima_file_method_column(tmp_path):
    p = tmp_path / "m.txt"
    p.write_text("BJD;err;type;method\n2459000.1234;0.0002;p;KvW\n2459000.5234;0.0003;s;CCD fit\n")
    ms, ts = oc.read_minima_file(str(p))
    assert ts == "BJD_TDB" and [m.method for m in ms] == ["KvW", "CCD fit"]


# ------------------------------------------------------------------ GUI: vlastnosti sady a dialóg SWINGERsim
def test_gui_exposure_and_export(tmp_path, monkeypatch):
    pytest.importorskip("PySide6")
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication
    QSettings.setDefaultFormat(QSettings.IniFormat)                                  # nastavenia do tmp,
    QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, str(tmp_path / "cfg"))   # nie do registrov/~
    app = QApplication.instance() or QApplication([])
    from lca.gui.dialogs import DatasetPropsDialog
    from lca.gui.main_window import MainWindow
    from lca.gui.swingerdlg import SwingerDialog
    pr = _project()
    dlg = DatasetPropsDialog(pr.datasets[2])
    dlg.exp.setValue(60.0); dlg.apply()
    assert pr.datasets[2].exposure_s == 60.0
    dlg = DatasetPropsDialog(pr.datasets[2]); dlg.exp.setValue(0.0); dlg.apply()
    assert pr.datasets[2].exposure_s is None
    w = MainWindow()
    v = pr.datasets[2]
    w.project = pr; w._build()
    o = w.octab
    o.mins = [oc.MinTime(2459000.1, 2e-4, "p", "x")]
    sd = SwingerDialog(o); sd.e_dir.setText(str(tmp_path)); sd.export()
    assert "different time systems" in sd.txt.toPlainText() or "různé časové systémy" in sd.txt.toPlainText()
    v.t = v.t + 0.0; v.time_system = "BJD_TDB"                       # (posun ~ minúta nevadí testu)
    o = w.octab
    o.mins = [oc.MinTime(2459000.1 + k * 0.8, 2e-4, "p", "x", method="eb-model") for k in range(4)]
    o.s_p.setValue(0.8); o.s_t0.setValue(2459000.1)
    sd = SwingerDialog(o)
    sd.e_dir.setText(str(tmp_path)); sd.e_base.setText("T"); sd.s_bin.setValue(0.0)
    sd.export()
    out = sd.txt.toPlainText()
    files = sorted(os.listdir(tmp_path))
    assert "lc_T_A_TESS_2min.csv" in files and "lc_T_A_TESS_10min.csv" in files and "lc_T_A_V_0min.csv" in files
    assert "minima_T.csv" in files and "T_fit.yaml" in files and "ZTF g" in out and "lc_T_A_Kepler_29.43min.csv" in files
    assert open(tmp_path / "T_fit.yaml").read().count("    - {file: lc_T_A_") == 4
    # nové sady z prehliadok nesú expozíciu a poznámku k času (TESS, TESSCut)
    n0 = len(w.project.datasets)
    tt = 2459600.0 + np.arange(50) / 144
    w.startab._add_sets([("S s60 TESSCut", tt, 10 + 0 * tt, 0.001 + 0 * tt, "TESS", "TESSCut", "#29B6F6",
                          {"exposure_s": 200.0, "time_note": "time of the target (TIMECORR): +21.0 to +44.8 s"}),
                         ("S ZTF g", tt, 12 + 0 * tt, 0.01 + 0 * tt, "ZTF g", "ZTF", "#00FF00")])
    new = w.project.datasets[n0:]
    assert [d.exposure_s for d in new] == [200.0, None] and any("TIMECORR" in h for h in new[0].history)
    w.project.modified = False
    w.close(); app.processEvents()
