"""Karty Robustná analýza a Frekvencie (prewhitening)."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QDoubleSpinBox, QFormLayout, QGridLayout,
                               QGroupBox, QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit, QPushButton,
                               QSpinBox, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import consensus as C, methods as M, multifreq as mf
from ..i18n import tr
from .plots import SimplePlot


def _table(headers):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    t.horizontalHeader().setStretchLastSection(True)
    t.verticalHeader().setVisible(False)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setSelectionMode(QAbstractItemView.SingleSelection)
    return t


def _fmt(v, d=6):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "–"
    return f"{v:.{d}f}"


def _dspin(v, lo, hi, dec):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setValue(v); return s


class RobustTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw; self.res = None
        h = QHBoxLayout(self)
        left = QVBoxLayout(); h.addLayout(left, 0)
        g = QGroupBox(tr("methods_box")); v = QVBoxLayout(g)
        self.checks = {}
        for k, (name, better, _, note) in M.METHODS.items():
            cb = QCheckBox(name); cb.setToolTip(note); cb.setChecked(k in C.DEFAULT_METHODS)
            self.checks[k] = cb; v.addWidget(cb)
        left.addWidget(g)
        self.b_run = QPushButton(tr("run_robust")); self.b_run.clicked.connect(self.run); left.addWidget(self.b_run)
        self.b_use = QPushButton(tr("use_period")); self.b_use.clicked.connect(self.use); left.addWidget(self.b_use)
        left.addStretch(1)
        mid = QSplitter(Qt.Vertical); h.addWidget(mid, 3)
        self.t_methods = _table([tr("method_lbl"), tr("col_period"), "σP (S-C 1991)"])
        self.t_cand = _table([tr("col_period"), "σP", tr("c_harm"), tr("c_cv"), tr("c_dcv"), tr("c_dbic"),
                              tr("c_votes"), tr("c_origin")])
        self.t_cand.itemSelectionChanged.connect(self._show_family)
        for title, w in ((tr("method_results"), self.t_methods), (tr("candidates"), self.t_cand)):
            gb = QGroupBox(title); l = QVBoxLayout(gb); l.addWidget(w); mid.addWidget(gb)
        gp = QWidget(); grid = QGridLayout(gp)
        self.mini = []
        for i, lab in enumerate(("P/2", "P", "2P")):
            pl = SimplePlot(); pl.setTitle(lab); grid.addWidget(pl, 0, i); self.mini.append(pl)
        mid.addWidget(gp)
        right = QVBoxLayout(); h.addLayout(right, 2)
        gb = QGroupBox(tr("params")); l = QVBoxLayout(gb)
        self.txt_params = QPlainTextEdit(); self.txt_params.setReadOnly(True); l.addWidget(self.txt_params)
        right.addWidget(gb, 1)
        gb = QGroupBox(tr("notes")); l = QVBoxLayout(gb)
        self.txt_notes = QPlainTextEdit(); self.txt_notes.setReadOnly(True); l.addWidget(self.txt_notes)
        right.addWidget(gb, 1)

    def run(self, then=None):
        mw = self.mw
        if not mw._check_ready():
            return False
        t, y, e, gi = mw.project.combined()
        e = e if mw.cb_w.isChecked() else None
        meths = tuple(k for k, c in self.checks.items() if c.isChecked())
        kind = mw.project.value_kind()
        fmin, fmax = mw.s_fmin.value(), mw.s_fmax.value()
        vt = mw.star_var_type()
        over = mw.s_over.value()

        def done(res):
            self.show(res)
            if then:
                then(res)
        mw.start_job(lambda cb: C.analyze(t, y, e, kind, fmin, fmax, meths, over, cb=cb, var_type=vt, groups=gi),
                     done, tr("run_robust"))
        return True

    def show(self, res):
        self.res = res
        self.t_methods.setRowCount(len(res.method_results))
        for r, (m, x) in enumerate(res.method_results.items()):
            sp = x.sigma_f_sc / x.best_frequency ** 2 if getattr(x, "sigma_f_sc", None) else None
            for c, v in enumerate((x.method, _fmt(x.best_period), _fmt(sp, 6))):
                self.t_methods.setItem(r, c, QTableWidgetItem(v))
        self.t_cand.setRowCount(len(res.candidates))
        for r, c in enumerate(res.candidates):
            vals = (_fmt(c.period, 6), _fmt(c.sigma_p, 6), str(c.n_harm), _fmt(c.cv_rms, 5),
                    _fmt(c.delta_cv, 1), _fmt(c.delta_bic, 0), str(c.votes), c.origin)
            for k, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if r == 0:
                    it.setForeground(Qt.green)
                self.t_cand.setItem(r, k, it)
        p = res.params
        lines = []
        if p:
            sp = f" ± {p['sigma_P']:.6f}" if p.get("sigma_P") else ""
            lines += [f"{tr('p_P')}: {p['P']:.6f}{sp} d   (f = {1 / p['P']:.6f} c/d)",
                      f"{tr('p_T0')}: {p['T0']:.5f}",
                      f"{tr('p_amp')}: {p['amplitude']:.4f}",
                      f"{tr('p_max')}: {p['max_light']:.4f}   {tr('p_min')}: {p['min_light']:.4f}",
                      f"{tr('p_harm')}: {p['n_harm']}   {tr('p_rms')}: {p['rms']:.5f}",
                      f"N = {p['N']}   T = {p['T']:.2f} d"]
            if "depth_I" in p:
                lines += [f"{tr('p_dI')}: {p['depth_I']:.4f}   {tr('p_dII')}: {p['depth_II']:.4f}",
                          f"{tr('p_phII')}: {p['phase_II']:.4f}"]
        self.txt_params.setPlainText("\n".join(lines))
        notes = list(res.notes)
        if res.window_peaks:
            notes.append(tr("cn_window") + ": " + ", ".join(f"{w.frequency:.4f} c/d ({w.power:.2f})" for w in res.window_peaks))
        self.txt_notes.setPlainText("\n\n".join(notes))
        if res.candidates:
            self.t_cand.selectRow(0)

    def _selected(self):
        if not self.res or not self.res.candidates:
            return None
        r = self.t_cand.currentRow()
        return self.res.candidates[max(r, 0)]

    def _show_family(self):
        c = self._selected()
        if c is None:
            return
        t, y, e, _ = self.mw.project.combined()
        inv = self.mw.project.value_kind() == "mag"
        for pl, P in zip(self.mini, (c.period / 2, c.period, 2 * c.period)):
            ph = np.mod((t - t.min()) / P, 1.0)
            pl.points(ph, y, size=2); pl.getPlotItem().getViewBox().invertY(inv)
            pl.setTitle(f"{P:.5f} d")

    def use(self):
        c = self._selected()
        if c is None:
            return
        if getattr(c, "n_harm", None):
            self.mw.s_model.setValue(int(min(max(c.n_harm, 1), self.mw.s_model.maximum())))
        self.mw.set_period(c.period, auto_t0=True)
        if self.res and self.res.best is c and self.res.params.get("T0"):
            self.mw.set_t0(self.res.params["T0"])
        self.mw.show_tab("phase")


class FreqTab(QWidget):
    """Viac frekvencií: pridávanie, prewhitening, simultánny fit, SNR, rezíduá."""

    def __init__(self, mw):
        super().__init__()
        self.mw = mw; self.fr = None; self.terms = []   # [(f, H)]
        h = QHBoxLayout(self)
        left = QVBoxLayout(); h.addLayout(left, 0)
        g = QGroupBox("Prewhitening"); f = QFormLayout(g)
        self.s_snr = _dspin(4.0, 0.0, 100.0, 1); f.addRow(tr("snr_stop"), self.s_snr)
        self.s_nmax = QSpinBox(); self.s_nmax.setRange(1, 100); self.s_nmax.setValue(10); f.addRow(tr("n_max"), self.s_nmax)
        self.s_harm = QSpinBox(); self.s_harm.setRange(1, 30); self.s_harm.setValue(1); f.addRow(tr("harm_new"), self.s_harm)
        left.addWidget(g)
        for key, fn in (("f_add_current", self.add_current), ("f_next", self.find_next), ("f_auto", self.auto),
                        ("f_refine", self.refine), ("f_phase", self.phase_selected), ("f_remove", self.remove),
                        ("f_clear", self.clear), ("resid_set", self.resid_set)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); left.addWidget(b)
        left.addStretch(1)
        self.info = QLabel(""); left.addWidget(self.info)
        mid = QSplitter(Qt.Vertical); h.addWidget(mid, 1)
        self.table = _table(["#", tr("col_freq"), tr("col_period"), tr("c_sigf"), tr("c_harm"), tr("c_amp"),
                             tr("c_phase"), tr("c_snr"), tr("c_note")])
        mid.addWidget(self.table)
        self.p_spec = SimplePlot(); self.p_spec.setTitle(tr("resid_spec")); mid.addWidget(self.p_spec)
        self.p_res = SimplePlot(); self.p_res.setTitle(tr("residuals")); mid.addWidget(self.p_res)

    # --- dáta
    def _data(self):
        t, y, e, _ = self.mw.project.combined()
        return t, y, (e if self.mw.cb_w.isChecked() else None)

    def _range(self):
        return self.mw.s_fmin.value(), self.mw.s_fmax.value()

    def _refit(self, nonlinear=True):
        t, y, e = self._data()
        if not self.terms:
            self.fr = None; self.show(); return
        fmin, fmax = self._range()
        freqs = [f for f, _ in self.terms]; H = [k for _, k in self.terms]

        def job(cb):
            fr = mf.fit(t, y, e, freqs, H, nonlinear=nonlinear)
            cb(0.7)
            return mf.annotate(fr, t, fmax, fmin)
        self.mw.start_job(job, self._done, tr("f_refine"))

    def _done(self, fr):
        self.fr = fr
        if fr is not None:
            self.terms = [(tm.frequency, tm.n_harm) for tm in fr.terms]
        self.show()

    def show(self):
        fr = self.fr
        self.table.setRowCount(0 if fr is None else len(fr.terms))
        if fr is None:
            self.p_spec.clear(); self.p_res.clear(); self.info.setText(""); return
        for r, tm in enumerate(fr.terms):
            vals = (f"f{r + 1}", _fmt(tm.frequency, 6), _fmt(tm.period, 6), _fmt(tm.sigma_f, 6), str(tm.n_harm),
                    _fmt(tm.amplitudes[0], 4), _fmt(tm.phases[0], 4), _fmt(tm.snr, 1), tm.note)
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if tm.snr is not None and tm.snr < 4.0:
                    it.setForeground(Qt.gray)
                self.table.setItem(r, c, it)
        t, y, e = self._data()
        fmin, fmax = self._range()
        key = (fmin, fmax, len(t))
        if getattr(fr, "_spec", None) is None or fr._spec[0] != key:
            fr._spec = (key,) + tuple(mf.residual_amplitude_spectrum(t, fr.residuals, fmax, 5.0, fmin))
        fs, amp = fr._spec[1], fr._spec[2]
        self.p_spec.line(fs, amp, "#4FC3F7")
        box = max(1.0, 20.0 / fr.baseline)
        # 4 × priemerný šum v kĺzavom okne
        k = max(1, int(box / (fs[1] - fs[0]))) if len(fs) > 1 else 1
        # kĺzavý priemer cez kumulatívny súčet – O(n) (np.convolve s oknom ~10⁴ bodov trval minúty)
        cs = np.concatenate([[0.0], np.cumsum(amp)])
        i = np.arange(len(amp)); lo_i = np.maximum(i - k, 0); hi_i = np.minimum(i + k + 1, len(amp))
        noise = (cs[hi_i] - cs[lo_i]) / (hi_i - lo_i)
        self.p_spec.line(fs, 4 * noise, "#E57373", clear=False, dash=True)
        for tm in fr.terms:
            self.p_spec.addItem(__import__("pyqtgraph").InfiniteLine(pos=tm.frequency, angle=90,
                                pen=__import__("pyqtgraph").mkPen("#FFB74D", style=Qt.DotLine)))
        ref = np.floor(t.min())
        self.p_res.points(t - ref, fr.residuals, size=2)
        self.p_res.getPlotItem().getViewBox().invertY(self.mw.project.value_kind() == "mag")
        self.info.setText(tr("fit_info", n=fr.n, rms=fr.rms, bic=fr.bic))

    # --- akcie
    def add_current(self):
        if not self.mw._check_ready():
            return
        self.terms.append((1.0 / self.mw.s_period.value(), max(1, self.mw.s_model.value())))
        self._refit()

    def find_next(self):
        self._prewhiten(1)

    def auto(self):
        self._prewhiten(self.s_nmax.value())

    def _prewhiten(self, n):
        if not self.mw._check_ready():
            return
        t, y, e = self._data()
        fmin, fmax = self._range()
        start = [f for f, _ in self.terms]; sh = [k for _, k in self.terms]
        snr = self.s_snr.value() if n > 1 else 0.0
        harm = self.s_harm.value()
        self.mw.start_job(lambda cb: mf.prewhiten(t, y, e, fmin, fmax, n, snr, self.mw.s_over.value(), harm,
                                                  cb, start, sh), self._done, "Prewhitening")

    def refine(self):
        self._refit(True)

    def remove(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.terms):
            self.terms.pop(r); self._refit()

    def clear(self):
        self.terms = []; self.fr = None; self.show()

    def phase_selected(self):
        r = self.table.currentRow()
        if self.fr is None or not (0 <= r < len(self.fr.terms)):
            return
        fr = self.fr

        def adjust(d, fr=fr, r=r):
            return fr.model(d.t_eff, exclude=r) - fr.offset
        self.mw.set_phase_adjust(adjust, f"f{r + 1}")
        self.mw.set_period(fr.terms[r].period, auto_t0=True)
        self.mw.show_tab("phase")

    def resid_set(self):
        if self.fr is None:
            return
        t, y, e = self._data()
        self.mw.add_residual_set(t, self.fr.residuals + self.fr.offset, e,
                                 f"rezidua ({len(self.fr.terms)} f)")
