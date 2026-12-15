"""Karta Model zákrytov: fenomenologický model (Mikulášek 2015 / NAV Andronov 2012), časy miním, O−C."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                               QPlainTextEdit, QPushButton, QSpinBox, QSplitter, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from ..core import ebmodel as eb
from ..i18n import tr
from .plots import SimplePlot
from .tabs import _table


class EBTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw; self.fr = None; self.minima = []
        h = QHBoxLayout(self)
        left = QVBoxLayout(); h.addLayout(left, 0)
        g = QGroupBox(tr("eb_model_box")); f = QFormLayout(g)
        self.c_prof = QComboBox()
        for k, (cs, en) in eb.PROFILES.items():
            self.c_prof.addItem(cs, k)
        f.addRow(tr("eb_profile"), self.c_prof)
        self.s_cos = QSpinBox(); self.s_cos.setRange(0, 4); self.s_cos.setValue(2); f.addRow(tr("eb_ncos"), self.s_cos)
        self.s_sin = QSpinBox(); self.s_sin.setRange(0, 2); self.s_sin.setValue(1); f.addRow(tr("eb_nsin"), self.s_sin)
        self.cb_P = QCheckBox(tr("eb_freeP")); self.cb_P.setChecked(True)
        self.cb_ecc = QCheckBox(tr("eb_ecc")); self.cb_ecc.setChecked(True)
        self.cb_same = QCheckBox(tr("eb_same"))
        self.cb_C = QCheckBox(tr("eb_C")); self.cb_C.setChecked(True)
        self.cb_rob = QCheckBox(tr("eb_robust")); self.cb_rob.setChecked(True)
        for c in (self.cb_P, self.cb_ecc, self.cb_same, self.cb_C, self.cb_rob):
            f.addRow(c)
        left.addWidget(g)
        for key, fn in (("eb_fit", self.run), ("eb_use", self.use), ("eb_minima", self.find_minima),
                        ("eb_min_eph", self.use_min_eph), ("eb_export", self.export)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); left.addWidget(b)
        left.addStretch(1)

        mid = QSplitter(Qt.Vertical); h.addWidget(mid, 3)
        self.pl_phase = SimplePlot(); self.pl_res = SimplePlot(); self.pl_oc = SimplePlot()
        self.pl_res.setLabel("left", tr("residuals")); self.pl_oc.setLabel("left", tr("eb_oc"))
        self.pl_phase.setLabel("bottom", tr("phase")); self.pl_res.setLabel("bottom", tr("phase"))
        self.pl_oc.setLabel("bottom", "E")
        for w in (self.pl_phase, self.pl_res, self.pl_oc):
            mid.addWidget(w)
        mid.setSizes([500, 180, 200])

        right = QVBoxLayout(); h.addLayout(right, 2)
        gb = QGroupBox(tr("eb_params")); l = QVBoxLayout(gb)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True); l.addWidget(self.txt)
        right.addWidget(gb, 3)
        gb = QGroupBox(tr("eb_min_table")); l = QVBoxLayout(gb)
        self.t_min = _table(["E", "p/s", "T min", "σ [d]", "O−C [min]", "N"])
        l.addWidget(self.t_min); right.addWidget(gb, 2)

    # ------------------------------------------------------------ výpočet
    def _data(self):
        t, y, e, _ = self.mw.project.combined()
        e = e if self.mw.cb_w.isChecked() else None
        return t, y, e

    def run(self, then=None):
        mw = self.mw
        if not mw._check_ready():
            return False
        P, T0 = mw.s_period.value(), mw.s_t0.value()
        if not mw.period or P <= 0:
            mw._err(tr("eb_need_period")); return False
        t, y, e = self._data()
        kind = mw.project.value_kind()
        opts = dict(kind=kind, profile_kind=self.c_prof.currentData(), n_cos=self.s_cos.value(),
                    n_sin=self.s_sin.value(), free_period=self.cb_P.isChecked(), same_shape=self.cb_same.isChecked(),
                    use_c=self.cb_C.isChecked(), ecc=self.cb_ecc.isChecked(), robust=self.cb_rob.isChecked())

        def job(cb):
            fr = eb.fit(t, y, e, P, T0, cb=lambda f: cb(0.8 * f), **opts)
            fr.fourier_compare = eb.compare_fourier(t, y, e, fr)
            cb(0.9)
            mins = eb.minima_times(t, y, e, fr)
            cb(1.0)
            return fr, mins
        def done(res):
            self._done(res)
            if then:
                then(res)
        mw.start_job(job, done, tr("eb_fit"))
        return True

    def _done(self, res):
        self.fr, self.minima = res
        self.show_fit(); self.show_minima()

    def show_fit(self):
        fr = self.fr
        if fr is None:
            return
        t, y, e = self._data()
        inv = self.mw.project.value_kind() == "mag"
        P, T0 = fr.period, fr.t0
        ph = np.mod((t - T0) / P + 0.25, 1.0) - 0.25          # primárne minimum v strede
        self.pl_phase.points(ph, y, size=2)
        xx = np.linspace(-0.25, 0.75, 1500)
        self.pl_phase.line(xx, fr.model(T0 + xx * P), color="#FFFFFF", width=2, clear=False)
        self.pl_phase.getPlotItem().getViewBox().invertY(inv)
        r = y - fr.model(t)
        self.pl_res.points(ph, r, size=2); self.pl_res.hline(0.0)
        self.pl_res.getPlotItem().getViewBox().invertY(inv)
        s = fr.summary()
        prof = self.c_prof.itemText(self.c_prof.findData(fr.kind))
        L = [prof, "",
             f"{tr('eb_l_P')}: {s['P']:.8f} ± {s['sP']:.8f} d",
             f"{tr('eb_l_T0')}: {s['T0']:.6f} ± {s['sT0']:.6f}",
             f"{tr('eb_l_TII')}: {s['TII']:.6f}",
             f"{tr('eb_l_phII')}: {s['phII']:.5f} ± {s['sphII']:.5f}",
             f"{tr('eb_l_ecosw')}: {s['ecosw']:+.5f}",
             f"{tr('eb_l_depth')}: {s['A1']:.4f} ± {s['sA1']:.4f} / {s['A2']:.4f} ± {s['sA2']:.4f}",
             f"{tr('eb_l_D')}: {s['D1']:.5f} / {s['D2']:.5f}",
             f"{tr('eb_l_G')}: {s['G1']:.3f} / {s['G2']:.3f}",
             f"{tr('eb_l_fwhm')}: {s['fwhm1']:.5f} / {s['fwhm2']:.5f}",
             f"{tr('eb_l_dur')}: {s['dur1_h']:.2f} / {s['dur2_h']:.2f}",
             f"{tr('eb_l_fit')}: {s['rms']:.5f} / {s['n']} / {s['n_par']} / {s['bic']:.0f}"]
        fc = fr.fourier_compare
        if fc and fc.get("best_k"):
            L.append(tr("eb_l_four", k=fc["k_same_rms"] if fc["k_same_rms"] else "> 60",
                         n=fc["n_par_same"] if fc["n_par_same"] else "> 122", kb=fc["best_k"], bic=fc["best_bic"]))
        if fr.n_down:
            L.append(tr("eb_l_down", n=fr.n_down))
        if "swap" in fr.notes:
            L.append(tr("eb_l_swap"))
        if "neg_depth" in fr.notes:
            L.append(tr("eb_l_negdepth"))
        try:
            if abs(fr.p("a2")) > 0.8 * max(s["A1"], s["A2"]):
                L.append(tr("eb_l_ew"))          # kontaktná/elipsoidálna: väčšinu zmeny nesie cos 2φ
        except ValueError:
            pass
        if np.any(np.diff(np.sort(t)) > 5.0):
            L.append(tr("eb_l_multi"))
        L += ["", tr("eb_l_err")]
        eph = eb.linear_ephemeris(self.minima)
        if eph:
            L.append(""); L.append(tr("eb_l_mineph", t0=eph[0], st0=eph[1], p=eph[2], sp=eph[3], n=len(self.minima)))
        self.txt.setPlainText("\n".join(L))

    def show_minima(self):
        ms = self.minima
        self.t_min.setRowCount(len(ms))
        for r, m in enumerate(ms):
            vals = (f"{m.epoch:.3f}", m.kind, f"{m.time:.6f}", f"{m.sigma:.6f}", f"{m.oc * 1440:+.2f}", str(m.n))
            for c, v in enumerate(vals):
                self.t_min.setItem(r, c, QTableWidgetItem(v))
        self.pl_oc.clear()
        for typ, col in (("p", "#4FC3F7"), ("s", "#FF8A65")):
            sel = [m for m in ms if m.kind == typ]
            if sel:
                self.pl_oc.points([m.epoch for m in sel], [m.oc * 1440 for m in sel], color=col, size=7, clear=False)
                import pyqtgraph as pg
                err = pg.ErrorBarItem(x=np.array([m.epoch for m in sel]), y=np.array([m.oc * 1440 for m in sel]),
                                      height=2 * np.array([m.sigma * 1440 for m in sel]), pen=pg.mkPen(col))
                self.pl_oc.addItem(err)
        self.pl_oc.hline(0.0)

    # ------------------------------------------------------------ akcie
    def find_minima(self):
        if self.fr is None:
            self.mw._err(tr("eb_need_fit")); return
        t, y, e = self._data()
        self.minima = eb.minima_times(t, y, e, self.fr)
        if not self.minima:
            self.mw._err(tr("eb_no_minima"))
        self.show_minima(); self.show_fit()

    def use(self):
        if self.fr is None:
            self.mw._err(tr("eb_need_fit")); return
        mw = self.mw
        mw.eb_fit = self.fr
        mw.set_period(self.fr.period)
        mw.set_t0(self.fr.t0)
        mw.c_ptype.setCurrentIndex(mw.c_ptype.findData("eb"))
        mw.show_tab("phase")

    def use_min_eph(self):
        eph = eb.linear_ephemeris(self.minima) if self.minima else None
        if not eph:
            self.mw._err(tr("eb_no_minima")); return
        mw = self.mw
        if self.fr is not None:
            mw.eb_fit = self.fr
            mw.c_ptype.setCurrentIndex(mw.c_ptype.findData("eb"))
        mw.set_period(eph[2]); mw.set_t0(eph[0])
        mw.show_tab("phase")

    def export(self):
        if not self.minima:
            self.mw._err(tr("eb_no_minima")); return
        fn, _ = QFileDialog.getSaveFileName(self, tr("eb_export"), "minima.txt", "Text (*.txt *.csv)")
        if not fn:
            return
        ts = self.mw._ts_label()
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(f"# T_min ({ts})  sigma[d]  type  E  O-C[d]  N   model: {self.fr.kind}\n")
            for m in self.minima:
                fh.write(f"{m.time:.6f}\t{m.sigma:.6f}\t{m.kind}\t{m.epoch:.3f}\t{m.oc:+.6f}\t{m.n}\n")
