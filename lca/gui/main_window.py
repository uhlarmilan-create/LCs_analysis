"""Hlavné okno LCs_analysis."""
from __future__ import annotations

import traceback

import numpy as np
from PySide6.QtCore import QObject, QRunnable, QSettings, Qt, QThreadPool, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDockWidget, QDoubleSpinBox,
                               QFileDialog, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QInputDialog,
                               QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton,
                               QSlider, QSpinBox, QSplitter, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from .. import APP_NAME, __version__
from ..core import io, methods as M, period as per, preprocess as pp, project_io, significance as S, timesys
from ..core.model import Dataset, Project
from ..core import undo as undo_mod
from ..tips import install_tips
from ..i18n import language, set_language, tr
from . import dialogs
from .plots import DataPlot, PeriodogramPlot, PhasePlot, SimplePlot
from .tabs import FreqTab, RobustTab
from .ebtab import EBTab
from .octab import OCTab
from .startab import StarTab
from .decomptab import DecompTab
from .historydock import HistoryPanel, InspectorPanel
from .fieldtab import FieldState, FieldTab


class _Signals(QObject):
    done = Signal(object)
    failed = Signal(str)
    progress = Signal(float)


class _Job(QRunnable):
    """Výpočet na pozadí. fn(cb) dostane cb(frac) -> False, ak používateľ zrušil."""

    def __init__(self, fn):
        super().__init__(); self.fn = fn; self.sig = _Signals(); self.cancelled = False

    def _cb(self, frac):
        self.sig.progress.emit(float(frac))
        return not self.cancelled

    def run(self):
        try:
            self.sig.done.emit(self.fn(self._cb))
        except InterruptedError:
            self.sig.failed.emit("__cancel__")
        except ValueError as e:  # očakávaná chyba vstupu – stačí zrozumiteľná správa
            self.sig.failed.emit(str(e))
        except Exception as e:  # chyba sa zobrazí v okne, aplikácia nespadne
            self.sig.failed.emit(f"{e}\n\n{traceback.format_exc(limit=3)}")


def _dspin(v, lo, hi, dec):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setValue(v)
    s.setKeyboardTracking(False)
    return s


def _alive(w):
    try:
        w.objectName()
        return True
    except RuntimeError:
        return False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings(APP_NAME, APP_NAME)
        set_language(self.settings.value("lang", "cs"))
        from ..core import parallel
        try:
            w = int(self.settings.value("workers", 0) or 0)
            if w > 0:
                parallel.set_workers(w)
        except (TypeError, ValueError):
            pass
        self.project = Project()
        self.result = None          # posledný periodogram
        self.period = None
        self.t0 = None
        self.pool = QThreadPool.globalInstance()
        self.job = None
        self.boot = None             # bootstrap výsledok pre posledný výsledok
        self.phase_adjust = None     # funkcia odčítania ostatných frekvencií
        self.phase_adjust_name = ""
        self.p_base = None           # perióda, okolo ktorej ladí posuvník
        self.resize(1500, 900)
        self.pbar = QProgressBar(); self.pbar.setMaximumWidth(220); self.pbar.setRange(0, 1000)
        self.bcancel = QPushButton(); self.bcancel.clicked.connect(self._cancel_job)
        self.statusBar().addPermanentWidget(self.pbar); self.statusBar().addPermanentWidget(self.bcancel)
        self.pbar.hide(); self.bcancel.hide()
        self.hist = undo_mod.History(tr=tr)   # Späť / Znova a časová os úprav
        self.ghost = None                      # krok histórie zobrazený na porovnanie (sivé body)
        self._restoring = False
        self.field = FieldState(self)         # pracovisko poľa/noci (prežije prestavbu UI)
        self._build()
        self._hist_reset()

    # ------------------------------------------------------------------ UI
    def _build(self):
        """Postaví celé UI (volá sa aj pri zmene jazyka)."""
        self.menuBar().clear()
        for d in self.findChildren(QDockWidget):
            self.removeDockWidget(d); d.deleteLater()
        self._menus()
        self._dock()
        self._side_docks()
        self.tabs = QTabWidget(); self.tabs.setDocumentMode(True)
        self.startab = StarTab(self)
        self.tab_w = {"star": self.startab, "data": self._tab_data(), "period": self._tab_period(),
                      "phase": self._tab_phase()}
        self.robust = RobustTab(self); self.freqtab = FreqTab(self); self.ebtab = EBTab(self)
        self.octab = OCTab(self); self.decomptab = DecompTab(self)
        self.tab_w.update(robust=self.robust, freq=self.freqtab, eb=self.ebtab, oc=self.octab, decomp=self.decomptab)
        from .guide import OverviewTab, with_guide
        self.overview = OverviewTab(self)
        self.tab_pages = {"overview": self.overview}
        self.tabs.addTab(self.overview, tr("tab_overview"))
        for key, lab in (("star", "tab_star"), ("data", "tab_data"), ("period", "tab_period"), ("phase", "tab_phase"),
                         ("robust", "tab_robust"), ("freq", "tab_freq"), ("eb", "tab_eb"), ("oc", "tab_oc"),
                         ("decomp", "tab_decomp")):
            page = with_guide(key, self.tab_w[key], self)
            self.tab_pages[key] = page
            self.tabs.addTab(page, tr(lab))
        self.fieldtab = FieldTab(self)
        self.tab_w["field"] = self.fieldtab; self.tab_pages["field"] = self.fieldtab
        self.tabs.addTab(self.fieldtab, tr("tab_field"))
        self.tabs.currentChanged.connect(self._tab_changed)
        self.tabs.setCurrentWidget(self.overview)
        self.bcancel.setText(tr("cancel"))
        self.setCentralWidget(self.tabs)
        self._refresh_all()
        install_tips(self)

    def _act(self, menu, key, slot, shortcut=None):
        a = QAction(tr(key), self); a.triggered.connect(slot); a.setProperty("tr_key", key)
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        menu.addAction(a); return a

    def _menus(self):
        mb = self.menuBar()
        m = mb.addMenu(tr("m_file"))
        self._act(m, "new_project", self.new_project, "Ctrl+N")
        self._act(m, "open_project", self.open_project, "Ctrl+O")
        self._act(m, "save_project", self.save_project, "Ctrl+S")
        self._act(m, "save_project_as", self.save_project_as)
        m.addSeparator()
        self._act(m, "import_data", self.import_data, "Ctrl+I")
        self._act(m, "export_data", self.export_data)
        self._act(m, "export_protocols", self.export_protocols)
        self._act(m, "rep_menu", self.star_report, "Ctrl+R")
        self._act(m, "oc_swinger", lambda: (self.open_tab("oc"), self.octab.swinger()))
        m.addSeparator()
        self._act(m, "quit", self.close, "Ctrl+Q")
        m = mb.addMenu(tr("m_edit"))
        self.a_undo = self._act(m, "un_undo", self.undo, "Ctrl+Z")
        self.a_redo = self._act(m, "un_redo", self.redo, "Ctrl+Y")
        self.a_redo.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        self._act(m, "un_panel", lambda: self._show_dock("dock_hist"), "Ctrl+H")
        self._act(m, "in_panel", lambda: self._show_dock("dock_insp"), "Ctrl+Shift+I")
        m.addSeparator()
        self._act(m, "detrend", self.do_detrend)
        self._act(m, "outliers", self.do_outliers)
        self._act(m, "binning", self.do_binning)
        self._act(m, "time_convert", self.do_time_convert)
        self._act(m, "normalize", self.do_normalize)
        m.addSeparator()
        self._act(m, "activate_all", self.activate_all)
        self._act(m, "restore", self.restore_set)
        m = mb.addMenu(tr("m_analysis"))
        self._act(m, "periodogram", lambda: (self.open_tab("period"), self.compute_periodogram()), "F5")
        self._act(m, "significance", lambda: (self.open_tab("period"), self.run_significance()))
        self._act(m, "bootstrap", lambda: (self.open_tab("period"), self.run_bootstrap()))
        self._act(m, "run_robust", lambda: (self.open_tab("robust"), self.robust.run()), "F6")
        m.addSeparator()
        self._act(m, "mn_freq_auto", lambda: (self.open_tab("freq"), self.freqtab.auto()))
        self._act(m, "mn_eb_fit", lambda: (self.open_tab("eb"), self.ebtab.run()), "F7")
        self._act(m, "mn_eb_min", lambda: (self.open_tab("eb"), self.ebtab.find_minima()))
        self._act(m, "mn_oc_fit", lambda: (self.open_tab("oc"), self.octab.run_fit()), "F8")
        self._act(m, "oc_predict", lambda: (self.open_tab("oc"), self.octab.predict()))
        self._act(m, "mn_dc", lambda: (self.open_tab("decomp"), self.decomptab.run()), "F9")
        self._act(m, "oc_night", lambda: (self.open_tab("oc"), self.octab.night_minima()))
        self._act(m, "bm_menu", self.batch_minima)
        m.addSeparator()
        self._act(m, "cpu_workers", self.set_cpu_workers)
        m = mb.addMenu(tr("m_star"))
        self._act(m, "st_search", lambda: (self.open_tab("star"), self.startab.search()), "Ctrl+F")
        self._act(m, "st_use_vsx", lambda: self.startab.use_vsx())
        self._act(m, "st_tess_list", lambda: (self.open_tab("star"), self.startab.tess_list()))
        self._act(m, "st_tess_get", lambda: (self.open_tab("star"), self.startab.tess_get()))
        self._act(m, "st_ztf_get", lambda: (self.open_tab("star"), self.startab.ztf_get()))
        m = mb.addMenu(tr("m_view"))
        a = self._act(m, "pal_title", self.command_palette, "Ctrl+K")
        a.setShortcuts([QKeySequence("Ctrl+K"), QKeySequence("Ctrl+Shift+P")])
        m.addSeparator()
        lm = m.addMenu(tr("language")); g = QActionGroup(self)
        for code, label in (("cs", "Čeština"), ("en", "English")):
            a = QAction(label, self, checkable=True); a.setChecked(language() == code)
            a.triggered.connect(lambda _=False, c=code: self.switch_language(c)); g.addAction(a); lm.addAction(a)
        a = QAction(tr("g_show"), self, checkable=True)
        a.setChecked(str(self.settings.value("guides", "true")).lower() == "true")
        a.toggled.connect(self.toggle_guides); m.addAction(a)
        m = mb.addMenu(tr("m_help"))
        self._act(m, "about", lambda: QMessageBox.about(self, APP_NAME, tr("about_text", v=__version__)))

    def _dock(self):
        w = QWidget(); v = QVBoxLayout(w)
        g = QGroupBox(tr("star")); f = QFormLayout(g)
        self.e_star = QLineEdit(self.project.star.name)
        self.e_ra = QLineEdit("" if self.project.star.ra_deg is None else f"{self.project.star.ra_deg:.6f}")
        self.e_dec = QLineEdit("" if self.project.star.dec_deg is None else f"{self.project.star.dec_deg:.6f}")
        f.addRow(tr("star_name"), self.e_star); f.addRow(tr("ra"), self.e_ra); f.addRow(tr("dec"), self.e_dec)
        for e in (self.e_star, self.e_ra, self.e_dec):
            e.editingFinished.connect(self._star_edited)
        v.addWidget(g)
        g2 = QGroupBox(tr("datasets")); v2 = QVBoxLayout(g2)
        self.table = QTableWidget(0, 6)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.itemChanged.connect(self._table_changed)
        self.table.cellDoubleClicked.connect(lambda *_: self.edit_set())
        v2.addWidget(self.table)
        h = QHBoxLayout()
        for key, slot in (("import_data", self.import_data), ("props", self.edit_set), ("remove_set", self.remove_set)):
            b = QPushButton(tr(key)); b.clicked.connect(slot); h.addWidget(b)
        v2.addLayout(h); v.addWidget(g2, 1)
        dock = QDockWidget(tr("datasets"), self); dock.setObjectName("dock_sets"); dock.setWidget(w)
        dock.setFeatures(QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)
        dock.setMinimumWidth(430)

    def _tab_data(self):
        w = QWidget(); v = QVBoxLayout(w)
        self.data_plot = DataPlot(); self.data_plot.vb.sigRect.connect(self._rect_data)
        self.data_plot.vb.sigPoint.connect(self._pick_data)
        v.addLayout(self._plot_tools(self.data_plot))
        v.addWidget(self.data_plot, 1)
        h = QHBoxLayout()
        self.cb_err_data = QCheckBox(tr("errors")); self.cb_err_data.setChecked(True)
        self.cb_err_data.toggled.connect(lambda _: self._refresh_data_plot())
        h.addWidget(self.cb_err_data); h.addStretch(1); h.addWidget(QLabel(tr("sel_hint")))
        v.addLayout(h)
        # rovnaké úpravy ako v menu Úpravy – priamo pri grafe dát
        h2 = QHBoxLayout()
        for key, slot in (("detrend", self.do_detrend), ("outliers", self.do_outliers), ("binning", self.do_binning),
                          ("time_convert", self.do_time_convert), ("normalize", self.do_normalize),
                          ("activate_all", self.activate_all), ("restore", self.restore_set)):
            b = QPushButton(tr(key)); b.clicked.connect(slot); h2.addWidget(b)
        h2.addStretch(1); v.addLayout(h2)
        return w

    def _tab_period(self):
        w = QWidget(); h = QHBoxLayout(w)
        left = QVBoxLayout(); h.addLayout(left, 3)
        self.pg_plot = PeriodogramPlot(); self.pg_plot.sigPicked.connect(self._picked_frequency)
        left.addWidget(self.pg_plot, 1)
        self.lbl_result = QLabel(""); self.lbl_result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.lbl_errors = QLabel(""); self.lbl_errors.setTextInteractionFlags(Qt.TextSelectableByMouse)
        left.addWidget(self.lbl_result); left.addWidget(self.lbl_errors)
        right = QVBoxLayout(); h.addLayout(right, 1)
        g = QGroupBox(tr("method_lbl")); f = QFormLayout(g)
        a = self.project.analysis
        self.c_method = QComboBox()
        for k, (name, _b, _e, note) in M.METHODS.items():
            self.c_method.addItem(name, k)
            self.c_method.setItemData(self.c_method.count() - 1, note, Qt.ToolTipRole)
        if a.method in M.METHODS:
            self.c_method.setCurrentIndex(list(M.METHODS).index(a.method))
        f.addRow(tr("method_lbl"), self.c_method)
        self.s_fmin = _dspin(a.fmin or 0.05, 0.0, 1e4, 6); self.s_fmax = _dspin(a.fmax or 10.0, 0.0, 1e4, 6)
        self.s_over = _dspin(a.oversample, 1.0, 100.0, 1)
        self.s_nterms = QSpinBox(); self.s_nterms.setRange(1, 30); self.s_nterms.setValue(max(a.nterms, 2))
        self.s_nbins = QSpinBox(); self.s_nbins.setRange(3, 100); self.s_nbins.setValue(10)
        self.s_ncov = QSpinBox(); self.s_ncov.setRange(1, 10); self.s_ncov.setValue(2)
        self.s_citer = QSpinBox(); self.s_citer.setRange(1, 5000); self.s_citer.setValue(200)
        self.s_cgain = _dspin(0.5, 0.05, 1.0, 2)
        self.cb_w = QCheckBox(tr("use_errors")); self.cb_w.setChecked(True)
        f.addRow(tr("fmin"), self.s_fmin); f.addRow(tr("fmax"), self.s_fmax)
        f.addRow(tr("oversample"), self.s_over)
        self._param_rows = {}
        for key, wdg in (("nterms", self.s_nterms), ("nbins", self.s_nbins), ("ncovers", self.s_ncov),
                         ("clean_iter", self.s_citer), ("clean_gain", self.s_cgain)):
            lab = QLabel(tr(key)); f.addRow(lab, wdg); self._param_rows[key] = (lab, wdg)
        f.addRow(self.cb_w)
        self.cb_window = QCheckBox(tr("show_window")); f.addRow(self.cb_window)
        b1 = QPushButton(tr("auto_range")); b1.clicked.connect(self._auto_range)
        self.b_compute = QPushButton(tr("compute")); self.b_compute.clicked.connect(self.compute_periodogram)
        hb = QHBoxLayout(); hb.addWidget(b1); hb.addWidget(self.b_compute); f.addRow(hb)
        b2 = QPushButton(tr("significance")); b2.clicked.connect(self.run_significance)
        b3 = QPushButton(tr("bootstrap")); b3.clicked.connect(self.run_bootstrap)
        hb2 = QHBoxLayout(); hb2.addWidget(b2); hb2.addWidget(b3); f.addRow(hb2)
        hint = QLabel(tr("harm_hint")); hint.setWordWrap(True); f.addRow(hint)
        right.addWidget(g)
        self.c_method.currentIndexChanged.connect(self._method_changed); self._method_changed()
        g2 = QGroupBox(tr("peaks")); v2 = QVBoxLayout(g2)
        self.peaks = QTableWidget(0, 3)
        self.peaks.setHorizontalHeaderLabels([tr("col_freq"), tr("col_period"), tr("col_power")])
        self.peaks.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.peaks.horizontalHeader().setStretchLastSection(True)
        self.peaks.verticalHeader().setVisible(False)
        self.peaks.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.peaks.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.peaks.cellClicked.connect(self._peak_clicked)
        v2.addWidget(self.peaks); right.addWidget(g2, 1)
        return w

    def _method_changed(self, *_):
        m = self.c_method.currentData()
        need = {"nterms": m in ("gls_multi", "anova"), "nbins": m in ("pdm", "aov"), "ncovers": m == "pdm",
                "clean_iter": m == "clean", "clean_gain": m == "clean"}
        for key, (lab, wdg) in self._param_rows.items():
            lab.setVisible(need[key]); wdg.setVisible(need[key])

    def _tab_phase(self):
        w = QWidget(); v = QVBoxLayout(w)
        split = QSplitter(Qt.Vertical)
        self.ph_plot = PhasePlot(); self.ph_plot.vb.sigRect.connect(self._rect_phase)
        self.ph_plot.vb.sigPoint.connect(self._pick_phase)
        v.addLayout(self._plot_tools(self.ph_plot))
        self.res_plot = SimplePlot()
        split.addWidget(self.ph_plot); split.addWidget(self.res_plot); split.setSizes([700, 220])
        v.addWidget(split, 1)
        h = QHBoxLayout()
        self.s_period = _dspin(self.period or 1.0, 1e-6, 1e6, 8)
        self.s_t0 = _dspin(self.t0 or 0.0, -1e8, 1e8, 6)
        self.s_period.valueChanged.connect(self._period_spin_changed)
        self.s_t0.valueChanged.connect(self._phase_params_changed)
        h.addWidget(QLabel(tr("period"))); h.addWidget(self.s_period)
        for key, fn in (("times2", lambda: self.set_period(self.s_period.value() * 2)),
                        ("div2", lambda: self.set_period(self.s_period.value() / 2))):
            b = QPushButton(tr(key)); b.clicked.connect(fn); h.addWidget(b)
        h.addSpacing(12); h.addWidget(QLabel(tr("epoch"))); h.addWidget(self.s_t0)
        b = QPushButton(tr("t0_min")); b.clicked.connect(self._t0_min); h.addWidget(b)
        h.addSpacing(12); h.addWidget(QLabel(tr("ph_model")))
        self.eb_fit = getattr(self, "eb_fit", None)
        self.c_ptype = QComboBox(); self.c_ptype.addItem(tr("ph_fourier"), "fourier"); self.c_ptype.addItem(tr("ph_eb"), "eb")
        self.c_ptype.addItem(tr("ph_spline"), "spline")
        self.c_ptype.currentIndexChanged.connect(lambda _: self._refresh_phase_plot()); h.addWidget(self.c_ptype)
        h.addWidget(QLabel(tr("show_model")))
        self.s_model = QSpinBox(); self.s_model.setRange(0, 60); self.s_model.setValue(8)
        self.s_model.valueChanged.connect(lambda _: self._refresh_phase_plot()); h.addWidget(self.s_model)
        self.cb_two = QCheckBox(tr("two_cycles"))
        self.cb_two.setChecked(str(self.settings.value("two_cycles", "false")).lower() == "true")
        self.cb_two.toggled.connect(lambda on: self.settings.setValue("two_cycles", "true" if on else "false"))
        self.cb_err_ph = QCheckBox(tr("errors")); self.cb_err_ph.setChecked(False)
        for c in (self.cb_two, self.cb_err_ph):
            c.toggled.connect(lambda _: self._refresh_phase_plot()); h.addWidget(c)
        h.addWidget(QLabel(tr("ph_colors")))
        self.c_colors = QComboBox()
        for key in ("set", "segment", "time"):
            self.c_colors.addItem(tr("ph_col_" + key), key)
        self.c_colors.currentIndexChanged.connect(lambda _: self._refresh_phase_plot()); h.addWidget(self.c_colors)
        self.cb_segmodel = QCheckBox(tr("ph_segmodel"))
        self.cb_segmodel.toggled.connect(lambda _: self._refresh_phase_plot()); h.addWidget(self.cb_segmodel)
        h.addStretch(1)
        v.addLayout(h)
        h2 = QHBoxLayout()
        h2.addWidget(QLabel(tr("fine_tune")))
        self.slider = QSlider(Qt.Horizontal); self.slider.setRange(-1000, 1000); self.slider.setValue(0)
        self.slider.valueChanged.connect(self._slider_moved)
        self.slider.sliderReleased.connect(self._slider_released)
        h2.addWidget(self.slider, 1)
        h2.addWidget(QLabel(tr("span")))
        self.c_span = QComboBox()
        for lab, val in (("±0.001 %", 1e-5), ("±0.01 %", 1e-4), ("±0.1 %", 1e-3), ("±1 %", 1e-2), ("±5 %", 5e-2)):
            self.c_span.addItem(lab, val)
        self.c_span.setCurrentIndex(1); h2.addWidget(self.c_span)
        self.cb_sub = QCheckBox(tr("subtract_model")); self.cb_sub.toggled.connect(lambda _: self._refresh_phase_plot())
        self.cb_adj = QCheckBox(""); self.cb_adj.setVisible(False)
        self.cb_adj.toggled.connect(lambda _: self._refresh_phase_plot())
        self.cb_resplot = QCheckBox(tr("show_resid")); self.cb_resplot.setChecked(True)
        self.cb_resplot.toggled.connect(lambda on: (self.res_plot.setVisible(on), self._refresh_phase_plot()))
        b = QPushButton(tr("resid_set")); b.clicked.connect(self._phase_resid_set)
        b_al = QPushButton(tr("ph_align")); b_al.clicked.connect(self.align_sets_trend)
        for wdg in (self.cb_sub, self.cb_adj, self.cb_resplot, b, b_al):
            h2.addWidget(wdg)
        v.addLayout(h2)
        self.lbl_phase = QLabel(""); self.lbl_phase.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(self.lbl_phase)
        hw = QHBoxLayout()
        self.lbl_shape = QLabel(""); self.lbl_shape.setWordWrap(True); self.lbl_shape.setObjectName("warn")
        self.b_shape_fix = QPushButton(tr("ph_shape_fix")); self.b_shape_fix.clicked.connect(self._shape_fix)
        hw.addWidget(self.lbl_shape, 1); hw.addWidget(self.b_shape_fix)
        self.lbl_shape.hide(); self.b_shape_fix.hide()
        v.addLayout(hw)
        return w

    # ------------------------------------------------------------ zmena tvaru medzi úsekmi
    SEG_GAP = 1.0

    def _segments_combined(self, t):
        from ..core.ebtest import segments
        return [s for s in segments(t, self.SEG_GAP)]

    def _check_shape(self, P):
        """Porovná fit spline po úsekoch a spolu; ak spoločný model sedí výrazne horšie, upozorní."""
        if not hasattr(self, "lbl_shape"):
            return
        self.lbl_shape.hide(); self.b_shape_fix.hide()
        try:
            from ..core import spline as spl
            from ..core import normalize as nz
            t, y, e, _ = self.project.combined()
            drift = nz.level_drift(t, y, P)
            if drift > 0.003:
                self.lbl_shape.setText(tr("ph_level_warn", d=drift * 1000))
                self.lbl_shape.show(); self.b_shape_fix.show()
                return
            segs = [s for s in self._segments_combined(t) if len(s) > 60 and np.ptp(t[s]) > 1.5 * P]
            if len(segs) < 2 or len(t) < 200:
                return
            sel = np.concatenate(segs)
            fj = spl.fit_spline(t[sel], y[sel], None, P, red_noise=False)
            rs = [spl.fit_spline(t[s], y[s], None, P, K=fj.K, red_noise=False).rms for s in segs]
            r_seg = float(np.sqrt(np.mean(np.square(rs))))
            if fj.rms > 1.8 * r_seg and fj.rms - r_seg > 0.0005:
                self.lbl_shape.setText(tr("ph_shape_warn", n=len(segs), rj=fj.rms * 1000, rs=r_seg * 1000))
                self.lbl_shape.show(); self.b_shape_fix.show()
        except Exception:  # noqa: BLE001
            pass

    def _shape_fix(self):
        """Zarovnanie úsekov: posun + škála amplitúdy po úsekoch voči spoločnému modelu, potom farby podľa úseku."""
        sets = [d for d in self.project.datasets if d.include and d.n_active > 3]
        if not sets or not self.period:
            return
        from ..core import normalize as nz
        ref = nz.choose_reference([d.n_active for d in sets])
        self.apply_normalization(sets, ref, True, False, self.SEG_GAP, True, trend="auto")
        self.c_colors.setCurrentIndex(self.c_colors.findData("segment"))
        self._check_shape(self.s_period.value())
        if self.lbl_shape.isVisible():
            self.lbl_shape.setText(self.lbl_shape.text() + " " + tr("ph_shape_still"))

    # ------------------------------------------------------------ helpers
    def _t_ref(self):
        t, *_ = self.project.combined(only_active=False)
        return float(np.floor(t.min() / 1000.0) * 1000.0) if len(t) else 0.0

    def _ts_label(self):
        systems = {d.time_system for d in self.project.datasets if d.include}
        return systems.pop() if len(systems) == 1 else "?"

    def _current_set(self):
        r = self.table.currentRow()
        if 0 <= r < len(self.project.datasets):
            return r, self.project.datasets[r]
        if len(self.project.datasets) == 1:
            return 0, self.project.datasets[0]
        return None, None

    def _targets(self, all_sets):
        if all_sets:
            return [d for d in self.project.datasets if d.include]
        _, d = self._current_set()
        return [d] if d else []

    def _changed(self):
        self.project.modified = True
        self._refresh_all()
        self._hist_push()

    # ------------------------------------------------------------ história úprav (Späť / Znova)
    def _side_docks(self):
        self.hist_panel = HistoryPanel(self); self.insp = InspectorPanel(self)
        for name, key, w in (("dock_hist", "un_panel", self.hist_panel), ("dock_insp", "in_panel", self.insp)):
            dock = QDockWidget(tr(key), self); dock.setObjectName(name); dock.setWidget(w)
            self.addDockWidget(Qt.RightDockWidgetArea, dock)
            dock.hide()
        if hasattr(self, "a_undo"):
            self._hist_ui()

    def _show_dock(self, name):
        for d in self.findChildren(QDockWidget):
            if d.objectName() == name:
                d.show(); d.raise_()

    def _hist_minima(self):
        oct_ = getattr(self, "octab", None)
        if oct_ is not None and _alive(oct_):
            return [m.as_dict() for m in oct_.mins]
        return list(self.project.analysis.minima or [])

    def _hist_period(self):
        return (self.s_period.value(), self.s_t0.value()) if self.period and hasattr(self, "s_period") else (None, None)

    def _hist_reset(self):
        self.ghost = None
        self.hist.reset(self.project, self._hist_minima(), *self._hist_period())
        self._hist_ui()

    def _hist_push(self, label=None):
        if self._restoring or not hasattr(self, "hist"):
            return
        if self.hist.push(self.project, self._hist_minima(), *self._hist_period(), label=label):
            if self.ghost is not None and self.ghost not in self.hist.steps:
                self.ghost = None
            self._hist_ui()

    def _hist_ui(self):
        H = self.hist
        if hasattr(self, "a_undo") and _alive(self.a_undo):
            self.a_undo.setEnabled(H.can_undo()); self.a_redo.setEnabled(H.can_redo())
            self.a_undo.setText(tr("un_undo") + (f": {H.current.label}" if H.can_undo() else ""))
            self.a_redo.setText(tr("un_redo") + (f": {H.steps[H.pos + 1].label}" if H.can_redo() else ""))
        if hasattr(self, "hist_panel") and _alive(self.hist_panel):
            self.hist_panel.refresh()

    def _apply_step(self, st):
        if st is None:
            return
        from ..core import oc
        self._restoring = True
        try:
            self.project.datasets = undo_mod.restore(st)
            self.project.analysis.minima = [dict(m) for m in st.minima]
            oct_ = getattr(self, "octab", None)
            if oct_ is not None and _alive(oct_):
                oct_.mins = [oc.MinTime.from_dict(m) for m in st.minima]
                oct_.fit = None; self.oc_last_fit = None; oct_.stab = None
                oct_.refresh()
            self.selection = {}; self._sel_count()
            self.project.modified = True
            self._refresh_all()
            if hasattr(self, "insp"):
                self.insp.update_text()
        finally:
            self._restoring = False
        self._hist_ui()
        self.statusBar().showMessage(tr("un_now", s=st.label), 5000)

    def undo(self):
        self._apply_step(self.hist.undo())

    def redo(self):
        self._apply_step(self.hist.redo())

    def hist_goto(self, i):
        if i != self.hist.pos:
            self._apply_step(self.hist.goto(i))

    def set_ghost(self, st):
        self.ghost = st
        self._refresh_data_plot(); self._refresh_phase_plot(); self._hist_ui()
        if st is not None:
            self.statusBar().showMessage(tr("un_cmp_on", s=st.label), 6000)

    def _ghost_xy(self):
        """[(t_eff, y_eff)] aktívnych bodov zahrnutých sád z porovnávaného kroku."""
        out = []
        for s in (self.ghost.sets if self.ghost is not None else []):
            if s["include"]:
                a = s["active"]
                out.append(((s["t"] + s["time_offset"])[a], (s["y"] + s["value_offset"])[a]))
        return out

    # ------------------------------------------------------------ inšpektor bodu
    def _nearest(self, plot, pos, xy_fn):
        """Najbližší bod (v pixeloch obrazovky) k miestu kliknutia; xy_fn(d) -> (x, y) pre všetky body sady."""
        (x0, x1), (y0, y1) = plot.getPlotItem().getViewBox().viewRange()
        sx, sy = max(x1 - x0, 1e-12), max(y1 - y0, 1e-12)
        best = (np.inf, None, None)
        for d in self.project.datasets:
            if not d.include or d.n == 0:
                continue
            x, y = xy_fn(d)
            dist = ((x - pos.x()) / sx) ** 2 + ((y - pos.y()) / sy) ** 2
            i = int(np.nanargmin(dist))
            if dist[i] < best[0]:
                best = (dist[i], d, i)
        return (best[1], best[2]) if best[0] < 0.03 ** 2 else (None, None)

    def _pick(self, d, i):
        if d is None:
            return
        self.insp.show_point(d, i)
        self._show_dock("dock_insp")
        self._refresh_data_plot(); self._refresh_phase_plot()

    def _pick_data(self, pos):
        ref = self._t_ref()
        self._pick(*self._nearest(self.data_plot, pos, lambda d: (d.t_eff - ref, d.y_eff)))

    def _pick_phase(self, pos):
        if not self.period:
            return
        P, t0 = self.s_period.value(), self.s_t0.value()
        base = np.floor(pos.x())

        def xy(d):
            ph = np.mod((d.t_eff - t0) / P, 1.0) + base
            y = d.y_eff
            adj = getattr(self, "_ph_adjust_fn", None)
            if adj is not None:
                y = y - adj(d)
            return ph, y
        self._pick(*self._nearest(self.ph_plot, pos, xy))

    def _pick_xy(self):
        p = self.insp._valid() if hasattr(self, "insp") and _alive(self.insp) else None
        return p

    def _err(self, msg):
        QMessageBox.warning(self, tr("error"), str(msg))

    def _update_title(self):
        name = self.project.star.name or (self.project.path or "")
        self.setWindowTitle(f"{APP_NAME} {__version__}" + (f" – {name}" if name else "") + (" *" if self.project.modified else ""))

    # ------------------------------------------------------------ refresh
    def _refresh_all(self):
        self._refresh_table()
        self._refresh_data_plot()
        self._refresh_phase_plot()
        self._update_title()

    def _refresh_table(self):
        t = self.table; t.blockSignals(True)
        t.setColumnCount(6)
        t.setHorizontalHeaderLabels([tr("col_use"), tr("col_name"), tr("col_points"), tr("col_band"),
                                     tr("col_time"), tr("col_dm")])
        from ..tips import tip
        for c, k in enumerate(("col_use", "col_name", "col_points", "col_band", "col_time", "col_dm")):
            if tip(k):
                t.horizontalHeaderItem(c).setToolTip(tip(k))
        t.setRowCount(len(self.project.datasets))
        for r, d in enumerate(self.project.datasets):
            it = QTableWidgetItem(); it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            it.setCheckState(Qt.Checked if d.include else Qt.Unchecked); t.setItem(r, 0, it)
            n = QTableWidgetItem(d.name); n.setForeground(QColor(d.color)); t.setItem(r, 1, n)
            t.setItem(r, 2, QTableWidgetItem(f"{d.n_active}/{d.n}"))
            t.setItem(r, 3, QTableWidgetItem(d.band))
            t.setItem(r, 4, QTableWidgetItem(d.time_system))
            t.setItem(r, 5, QTableWidgetItem(f"{d.value_offset:+.4f}" if d.value_offset else ""))
        t.resizeColumnsToContents(); t.horizontalHeader().setStretchLastSection(True)
        t.blockSignals(False)

    def _refresh_data_plot(self):
        if not hasattr(self, "data_plot"):
            return
        ref = self._t_ref()
        self.data_plot.show_project(self.project, self.cb_err_data.isChecked(), ref, getattr(self, 'selection', {}))
        self.data_plot.setLabel("bottom", f"{tr('time_axis')} [{self._ts_label()}" + (f" − {ref:.0f}]" if ref else "]"))
        self.data_plot.setLabel("left", f"{tr('brightness')} [{self.project.value_kind()}]")
        from .plots import draw_ghost, draw_pick
        for gt, gy in self._ghost_xy():
            draw_ghost(self.data_plot, gt - ref, gy)
        p = self._pick_xy()
        if p is not None and p[0].include:
            d, i = p
            draw_pick(self.data_plot, d.t_eff[i] - ref, d.y_eff[i])

    def _phase_fit(self, P):
        """Fourierov model (s_model harmonických) cez aktívne dáta; vracia funkciu t -> model."""
        if self.c_ptype.currentData() == "eb" and self.eb_fit is not None:
            fr = self.eb_fit; T0 = self.s_t0.value()
            return lambda tt: fr.model_with(tt, P, T0)
        k = self.s_model.value()
        t, y, e, _ = self.project.combined()
        if self.phase_adjust is not None and self.cb_adj.isChecked():
            y = y - self._adjust_combined(t)
        if getattr(self, "cb_segmodel", None) is not None and self.cb_segmodel.isChecked() and len(t) > 30:
            return self._seg_model(P, t, y, e if self.cb_w.isChecked() else None, k)
        if self.c_ptype.currentData() == "spline":
            from ..core import spline as spl
            if len(t) < 30:
                return None
            key = (round(P, 12), len(t), float(np.sum(y)), self.cb_w.isChecked())
            if getattr(self, "_spl_cache", (None,))[0] != key:
                f = spl.fit_spline(t, y, e if self.cb_w.isChecked() else None, P, self.s_t0.value())
                self._spl_cache = (key, f)
            f = self._spl_cache[1]
            return lambda tt: f.model_with(tt, P, f.t0)
        if k == 0 or len(t) < 2 * k + 3:
            return None
        model, _ = per.fourier_fit(t, y, e if self.cb_w.isChecked() else None, P, k)
        return model

    def _seg_model(self, P, t, y, e, k):
        """Model zvlášť pre každý súvislý úsek (tvar sa môže meniť – škvrny, systematika).
        Vracia funkciu t -> model s atribútom curves = [(fáza, krivka, farba), ...]."""
        from ..core import spline as spl
        from .plots import SEG_COLORS
        segs = self._segments_combined(t)
        T0 = self.s_t0.value()
        fits, bounds = [], []
        for i, sidx in enumerate(segs):
            ts = t[sidx]
            if len(ts) < 30:
                continue
            if self.c_ptype.currentData() == "fourier" and k > 0 and len(ts) > 2 * k + 3:
                m, _ = per.fourier_fit(ts, y[sidx], None if e is None else e[sidx], P, k)
            else:
                f = spl.fit_spline(ts, y[sidx], None if e is None else e[sidx], P, T0, red_noise=False)
                m = (lambda tt, f=f: f.model_with(tt, P, T0))
            fits.append(m); bounds.append((ts.min(), ts.max()))
        if not fits:
            return None
        mids = np.array([0.5 * (a + b) for a, b in bounds])

        def model(tt):
            tt = np.asarray(tt, float)
            out = np.empty(len(tt))
            j = np.argmin(np.abs(tt[:, None] - mids[None, :]), axis=1)
            for i, m in enumerate(fits):
                sel = j == i
                if sel.any():
                    out[sel] = m(tt[sel])
            return out
        ph = np.linspace(0, 1, 800)
        model.curves = [(ph, m(T0 + ph * P + np.round((mids[i] - T0) / P) * P), SEG_COLORS[i % len(SEG_COLORS)])
                        for i, m in enumerate(fits)]
        return model

    def _adjust_combined(self, t):
        """Odčítanie ostatných frekvencií pre spojené dáta (rovnaké poradie ako combined())."""
        out = np.empty_like(t)
        tt, _, _, idx = self.project.combined()
        for i, d in enumerate(self.project.datasets):
            m = idx == i
            if m.any():
                full = self.phase_adjust(d)
                out[m] = full[d.active]
        return out

    def _refresh_phase_plot(self):
        if not hasattr(self, "ph_plot"):
            return
        self._ph_model = None; self._ph_adjust_fn = None
        if not self.project.datasets or not self.period:
            self.ph_plot.clear(); self.res_plot.clear(); self.lbl_phase.setText(""); return
        P, t0 = self.s_period.value(), self.s_t0.value()
        try:
            model = self._phase_fit(P)
        except Exception:
            model = None
        adj_on = self.phase_adjust is not None and self.cb_adj.isChecked()

        def adjust(d):
            a = self.phase_adjust(d) if adj_on else 0.0
            if self.cb_sub.isChecked() and model is not None:
                a = a + model(d.t_eff)
            return a
        use_adj = adj_on or (self.cb_sub.isChecked() and model is not None)
        curve = None
        if model is not None and not self.cb_sub.isChecked():
            ph = np.linspace(0, 1, 800)
            curve = getattr(model, "curves", None) or (ph, model(t0 + ph * P))
        self.ph_plot.show_phase(self.project, P, t0, self.cb_err_ph.isChecked(), self.cb_two.isChecked(),
                                curve, adjust if use_adj else None, selection=getattr(self, "selection", {}),
                                color_mode=self.c_colors.currentData() if hasattr(self, "c_colors") else "set",
                                seg_gap=self.SEG_GAP)
        self.ph_plot.setLabel("bottom", tr("phase"))
        self._ph_model = model if (model is not None and not adj_on) else None
        self._ph_adjust_fn = adjust if use_adj else None
        from .plots import draw_ghost, draw_pick
        reps = (0, 1) if self.cb_two.isChecked() else (0,)
        if not use_adj:
            for gt, gy in self._ghost_xy():
                gph = np.mod((gt - t0) / P, 1.0)
                for r in reps:
                    draw_ghost(self.ph_plot, gph + r, gy)
        p = self._pick_xy()
        if p is not None and p[0].include:
            d, i = p
            yy = d.y_eff[i] - (adjust(d)[i] if use_adj else 0.0)
            for r in reps:
                draw_pick(self.ph_plot, np.mod((d.t_eff[i] - t0) / P, 1.0) + r, yy)
        self.ph_plot.setLabel("left", (tr("residuals") if self.cb_sub.isChecked() else tr("brightness")) +
                              f" [{self.project.value_kind()}]")
        rms = ""
        if model is not None:
            t, y, e, _ = self.project.combined()
            if adj_on:
                y = y - self._adjust_combined(t)
            r = y - model(t)
            rms = f"   rms = {np.sqrt(np.mean(r ** 2)):.5f}"
            if self.cb_resplot.isChecked():
                ph = np.mod((t - t0) / P, 1.0)
                self.res_plot.points(ph, r, size=2)
                self.res_plot.hline(0.0)
                self.res_plot.getPlotItem().getViewBox().invertY(self.project.value_kind() == "mag")
                self.res_plot.setLabel("left", tr("residuals"))
        else:
            self.res_plot.clear()
        extra = f"   [{self.phase_adjust_name}]" if adj_on else ""
        mtxt = (tr("ph_eb") + f" ({self.eb_fit.kind})") if (self.c_ptype.currentData() == "eb" and self.eb_fit is not None) \
            else f"harm. = {self.s_model.value()}"
        if self.c_ptype.currentData() == "eb" and self.eb_fit is None:
            mtxt += "   " + tr("ph_eb_missing")
        if self.c_ptype.currentData() == "spline" and getattr(self, "_spl_cache", None):
            f = self._spl_cache[1]
            mtxt = f"spline K = {f.K} (BIC, β = {f.beta:.1f})"
        self.lbl_phase.setText(f"P = {P:.8f} d   f = {1 / P:.8f} c/d   T0 = {t0:.6f} ({self._ts_label()})"
                               f"   {mtxt}{rms}{extra}")

    # ------------------------------------------------------------ project
    def _maybe_save(self) -> bool:
        if not self.project.modified or not self.project.datasets:
            return True
        r = QMessageBox.question(self, APP_NAME, tr("unsaved"),
                                 QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel)
        if r == QMessageBox.Save:
            return self.save_project()
        return r == QMessageBox.Discard

    def new_project(self):
        if self._maybe_save():
            self.project = Project(); self.result = None; self.period = None; self.t0 = None; self.eb_fit = None
            self.oc_last_fit = None
            self.phase_adjust = None
            self._build()
            self._hist_reset()

    def open_project(self):
        if not self._maybe_save():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("open_project"), self.settings.value("dir", ""),
                                              "LCs_analysis (*.lcaproj)")
        if not path:
            return
        try:
            self.project = project_io.load_project(path)
        except Exception as e:
            return self._err(e)
        self.settings.setValue("dir", path.rsplit("/", 1)[0])
        a = self.project.analysis
        self.period, self.t0, self.result = a.period, a.t0, None
        self.phase_adjust = None; self.eb_fit = None; self.oc_last_fit = None
        self._build()
        if self.period:
            self.s_period.setValue(self.period); self.s_t0.setValue(self.t0 or 0.0)
        self._hist_reset()

    def save_project(self) -> bool:
        if not self.project.path:
            return self.save_project_as()
        self._store_analysis()
        try:
            project_io.save_project(self.project, self.project.path)
        except Exception as e:
            self._err(e); return False
        self._update_title(); return True

    def save_project_as(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(self, tr("save_project_as"),
                                              self.project.path or self.settings.value("dir", ""),
                                              "LCs_analysis (*.lcaproj)")
        if not path:
            return False
        if not path.lower().endswith(".lcaproj"):
            path += ".lcaproj"
        self.project.path = path
        return self.save_project()

    def _store_analysis(self):
        a = self.project.analysis
        a.fmin, a.fmax = self.s_fmin.value(), self.s_fmax.value()
        a.oversample, a.nterms = self.s_over.value(), self.s_nterms.value()
        if self.period:
            a.period, a.t0 = self.s_period.value(), self.s_t0.value()
        a.method = self.c_method.currentData()

    def closeEvent(self, ev):
        if self._maybe_save():
            from ..core import parallel
            parallel.shutdown()
            ev.accept()
        else:
            ev.ignore()

    def switch_language(self, code):
        if self.period:
            self.period, self.t0 = self.s_period.value(), self.s_t0.value()
        self._store_analysis()
        set_language(code); self.settings.setValue("lang", code)
        res = self.result
        ebs = (self.ebtab.fr, self.ebtab.minima) if hasattr(self, "ebtab") else (None, [])
        ptype = self.c_ptype.currentIndex() if hasattr(self, "c_ptype") else 0
        self._build()
        if ebs[0] is not None:
            self.ebtab.fr, self.ebtab.minima = ebs
            self.ebtab.show_fit(); self.ebtab.show_minima()
        self.c_ptype.setCurrentIndex(ptype)
        if self.period:
            self.s_period.setValue(self.period); self.s_t0.setValue(self.t0)
        if res:
            self._show_result(res, keep_phase=True)

    def _star_edited(self):
        s = self.project.star
        s.name = self.e_star.text().strip()
        try:
            s.ra_deg = timesys.parse_sexagesimal(self.e_ra.text(), True) if self.e_ra.text().strip() else None
            s.dec_deg = timesys.parse_sexagesimal(self.e_dec.text(), False) if self.e_dec.text().strip() else None
        except ValueError as e:
            self._err(e)
        self.project.modified = True; self._update_title()

    # ------------------------------------------------------------ datasets
    def import_data(self):
        paths, _ = QFileDialog.getOpenFileNames(self, tr("import_data"), self.settings.value("dir", ""),
                                                "Data (*.txt *.csv *.dat *.tsv);;All (*.*)")
        for path in paths:
            self.settings.setValue("dir", path.rsplit("/", 1)[0])
            try:
                dlg = dialogs.ImportDialog(path, self)
            except Exception as e:
                self._err(e); continue
            if dlg.exec():
                for d in dlg.result:
                    d.color = self.project.next_color(); self.project.add(d)
                    d.history.append(f"import: {path}")
                meta = getattr(dlg, "meta", {}) or {}
                if not self.project.star.name:
                    self.project.star.name = meta.get("name") or dlg.name.text().split("_")[0]
                    self.e_star.setText(self.project.star.name)
                if meta.get("var_type") and not self.project.star.var_type:
                    self.project.star.var_type = meta["var_type"]
        if paths:
            self._auto_range(); self._changed()

    def edit_set(self):
        r, d = self._current_set()
        if d is None:
            return
        dlg = dialogs.DatasetPropsDialog(d, self)
        if dlg.exec():
            dlg.apply(); self._changed()

    def remove_set(self):
        r, d = self._current_set()
        if d is None:
            return
        if QMessageBox.question(self, APP_NAME, f"{tr('remove_set')}: {d.name}?") == QMessageBox.Yes:
            self.project.datasets.pop(r)
            # Po zmazaní odvodenej sady (binovanie, rezíduá), ktorá vypla pôvodné, by nezostala žiadna zahrnutá
            # sada a každý výpočet by hlásil „0 bodov“ – zahrnú sa znova všetky zostávajúce.
            if self.project.datasets and not any(x.include for x in self.project.datasets):
                for x in self.project.datasets:
                    x.include = True
            self._changed()

    def _table_changed(self, item):
        if item.column() == 0:
            d = self.project.datasets[item.row()]
            d.include = item.checkState() == Qt.Checked
            self.project.modified = True
            self._refresh_data_plot(); self._refresh_phase_plot(); self._update_title()

    def activate_all(self):
        for d in self._targets(False):
            d.active[:] = True; d.history.append("aktivované všetky body")
        self._changed()

    def restore_set(self):
        for d in self._targets(False):
            d.restore_original()
        self._changed()

    # ------------------------------------------------------------ selection
    # ------------------------------------------------------------ nástroje grafu a výber bodov
    def _plot_tools(self, plot):
        from PySide6.QtWidgets import QButtonGroup, QToolButton
        h = QHBoxLayout()
        grp = QButtonGroup(h)
        for key, tool in (("pt_pan", "pan"), ("pt_zoom", "zoom"), ("pt_select", "select")):
            b = QToolButton(); b.setText(tr(key)); b.setCheckable(True); b.setChecked(tool == "pan")
            b.setToolTip(tr(key + "_tip")); grp.addButton(b)
            b.toggled.connect(lambda on, t=tool: on and plot.vb.set_tool(t)); h.addWidget(b)
        h.addSpacing(10)
        for key, fn in (("pt_all", lambda: plot.getPlotItem().getViewBox().autoRange()),
                        ("pt_deact", lambda: self.sel_apply("deactivate")),
                        ("pt_act", lambda: self.sel_apply("activate")),
                        ("pt_delete", lambda: self.sel_apply("delete")),
                        ("pt_clear", lambda: self.sel_apply("clear"))):
            b = QToolButton(); b.setText(tr(key)); b.setToolTip(tr(key + "_tip")); b.clicked.connect(fn); h.addWidget(b)
        lbl = QLabel(""); h.addWidget(lbl); h.addStretch(1)
        self._sel_labels = getattr(self, "_sel_labels", [])
        self._sel_labels = [x for x in self._sel_labels if _alive(x)] + [lbl]
        return h

    def _sel_count(self):
        n = sum(int(m.sum()) for m in getattr(self, "selection", {}).values())
        for lbl in getattr(self, "_sel_labels", []):
            if _alive(lbl):
                lbl.setText(tr("pt_n_sel", n=n) if n else "")
        oct_ = getattr(self, "octab", None)
        if oct_ is not None and _alive(oct_) and hasattr(oct_, "draw_links"):
            oct_.draw_links()
        return n

    def sel_apply(self, action):
        sel = getattr(self, "selection", {})
        n = 0
        for d in self.project.datasets:
            m = sel.get(id(d))
            if m is None or len(m) != d.n or not m.any():
                continue
            k = int(m.sum())
            if action == "deactivate":
                d.active[m] = False; d.history.append(f"deaktivované (výber): {k} b."); n += k
            elif action == "activate":
                d.active[m] = True; d.history.append(f"aktivované (výber): {k} b."); n += k
            elif action == "delete":
                keep = ~m
                d.t, d.y, d.active = d.t[keep], d.y[keep], d.active[keep]
                if d.e is not None:
                    d.e = d.e[keep]
                d.history.append(f"zmazané (výber): {k} b."); n += k
        if action in ("delete", "clear", "deactivate", "activate"):
            self.selection = {}
        if action != "clear":
            self.statusBar().showMessage(tr("pt_done_" + action, n=n), 5000)
        self._sel_count()
        self._changed() if n else self._refresh_all()

    def _apply_rect(self, inside_fn, deactivate):
        if deactivate is None:                     # nástroj Výber: pridá body do výberu
            self.selection = getattr(self, "selection", {})
            for d in self.project.datasets:
                if not d.include:
                    continue
                m = inside_fn(d)
                old = self.selection.get(id(d))
                self.selection[id(d)] = (old | m) if old is not None and len(old) == d.n else m
            self._sel_count(); self._refresh_all()
            return
        n = 0
        for d in self.project.datasets:
            if not d.include:
                continue
            m = inside_fn(d) & (d.active if deactivate else ~d.active)
            if m.any():
                d.active[m] = not deactivate; n += int(m.sum())
                d.history.append(("deaktivované" if deactivate else "aktivované") + f" ručne: {int(m.sum())} b.")
        self.statusBar().showMessage(tr("deactivated_n" if deactivate else "activated_n", n=n), 5000)
        if n:
            self._changed()

    def _rect_data(self, rect, deactivate):
        ref = self._t_ref()
        x0, x1, y0, y1 = rect.left(), rect.right(), rect.top(), rect.bottom()
        lo_y, hi_y = min(y0, y1), max(y0, y1)
        self._apply_rect(lambda d: (d.t_eff - ref >= x0) & (d.t_eff - ref <= x1) &
                         (d.y_eff >= lo_y) & (d.y_eff <= hi_y), deactivate)

    def _rect_phase(self, rect, deactivate):
        P, t0 = self.s_period.value(), self.s_t0.value()
        x0, x1 = rect.left(), rect.right()
        lo_y, hi_y = min(rect.top(), rect.bottom()), max(rect.top(), rect.bottom())

        def inside(d):
            ph = np.mod((d.t_eff - t0) / P, 1.0)
            inx = ((ph >= x0) & (ph <= x1)) | ((ph + 1 >= x0) & (ph + 1 <= x1))
            return inx & (d.y_eff >= lo_y) & (d.y_eff <= hi_y)
        self._apply_rect(inside, deactivate)

    # ------------------------------------------------------------ edits
    def _need_data(self):
        if not self.project.datasets:
            QMessageBox.information(self, APP_NAME, tr("no_data")); return False
        return True

    def do_detrend(self):
        if not self._need_data():
            return
        dlg = dialogs.DetrendDialog(self)
        if not dlg.exec():
            return
        for d in self._targets(dlg.all_sets()):
            try:
                y, _ = pp.detrend(d.t, d.y, d.active, d.value_kind, dlg.method.currentData(),
                                  dlg.degree.value(), gap=dlg.gap.value() or None)
            except Exception as e:
                self._err(f"{d.name}: {e}"); continue
            d.y = y; d.history.append(f"detrend {dlg.method.currentData()} st.{dlg.degree.value()} gap={dlg.gap.value()}")
        self._changed()

    def do_outliers(self):
        if not self._need_data():
            return
        dlg = dialogs.OutlierDialog(bool(self.period), self)
        if not dlg.exec():
            return
        use_model = dlg.m_mod.isChecked() and self.period
        n = 0
        for d in self._targets(dlg.all_sets()):
            model = None
            if use_model:
                f, _ = per.fourier_fit(d.t_eff[d.active], d.y_eff[d.active], None, self.s_period.value(),
                                       max(self.s_model.value(), 2))
                model = f(d.t_eff) - d.value_offset
            out = pp.find_outliers(d.t, d.y, d.active, "model" if use_model else "running",
                                   dlg.window.value(), dlg.kappa.value(), dlg.iters.value(), model)
            d.active[out] = False; n += int(out.sum())
            d.history.append(f"outliery: {int(out.sum())} b. (k={dlg.kappa.value()})")
        self.statusBar().showMessage(tr("deactivated_n", n=n), 6000)
        self._changed()
        tot = sum(d.n for d in self._targets(dlg.all_sets()))
        if not use_model and tot and n / tot > 0.03:
            QMessageBox.information(self, tr("outliers"), tr("outl_many", p=100 * n / tot, n=n))

    def do_normalize(self):
        """Zjednotí nulové body (a voliteľne amplitúdy) zahrnutých sád – aby sa krivky prekrývali."""
        if not self._need_data():
            return
        sets = [d for d in self.project.datasets if d.include and d.n_active > 3]
        if len(sets) < 1:
            return
        from ..core import normalize as nz
        ref = nz.choose_reference([d.n_active for d in sets])
        has_p = bool(self.period) and self.s_period.value() > 0
        dlg = dialogs.NormalizeDialog([d.name for d in sets], ref, has_p, self)
        if not dlg.exec():
            return
        trend = None
        if dlg.m_trend.isChecked() and has_p:
            trend = "auto" if dlg.step.value() <= 0 else dlg.step.value() * self.s_period.value()
        self.apply_normalization(sets, dlg.ref.currentIndex(), (dlg.m_mod.isChecked() or trend is not None) and has_p,
                                 dlg.seg.isChecked() and trend is None, dlg.gap.value(), dlg.scale.isChecked(),
                                 trend=trend, break_gap=dlg.bgap.value())

    def align_sets_trend(self):
        """Jedno kliknutie vo fázovom diagrame: všetky zahrnuté sady na spoločný model + trend v čase."""
        if not self._need_data():
            return
        sets = [d for d in self.project.datasets if d.include and d.n_active > 3]
        if not sets or not self.period or self.s_period.value() <= 0:
            self.statusBar().showMessage(tr("eb_need_period"), 6000)
            return
        from ..core import normalize as nz
        ref = nz.choose_reference([d.n_active for d in sets])
        self.apply_normalization(sets, ref, True, False, self.SEG_GAP, True, trend="auto")
        self._check_shape(self.s_period.value())

    def apply_normalization(self, sets, ref, use_model, per_segment, gap, scale, trend=None, break_gap=0.1):
        from ..core import normalize as nz
        from PySide6.QtWidgets import QApplication
        ts = [d.t_eff[d.active] for d in sets]
        ys = [nz.to_mag(d.y_eff[d.active], d.value_kind) for d in sets]
        es = [None if d.e is None else d.e[d.active] for d in sets]
        if any(e is None for e in es):
            es = None
        try:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            if use_model:
                A = nz.model_align(ts, ys, es, self.s_period.value(), ref, per_segment, gap, scale,
                                   trend=trend, break_gap=break_gap)
            else:
                A = nz.median_align(ts, ys, ref, per_segment, gap)
        except Exception as ex:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            self._err(ex); return
        QApplication.restoreOverrideCursor()
        msg = []
        for i, d in enumerate(sets):
            ta = ts[i]; oa = A.offsets[i]
            sca = A.scale_pts[i] if A.scale_pts else np.full(len(ta), A.scales[i])
            if len(ta) == 0:
                continue
            # posun a škála pre všetky body (aj neaktívne): podľa najbližšieho aktívneho bodu v čase
            o = np.argsort(ta); j = np.clip(np.searchsorted(ta[o], d.t_eff), 0, len(ta) - 1)
            jm = np.clip(j - 1, 0, len(ta) - 1)
            near = np.where(np.abs(ta[o][jm] - d.t_eff) < np.abs(ta[o][j] - d.t_eff), jm, j)
            off = oa[o][near]; sc = sca[o][near]
            const = np.allclose(off, off[0], atol=1e-9)
            noscale = np.allclose(sc, 1.0, atol=1e-9)
            if d.value_kind == "mag" and const and noscale:
                d.value_offset += float(off[0])
                d.history.append(f"normalizácia: posun {off[0]:+.4f} mag")
            else:
                ym = nz.to_mag(d.y, d.value_kind) + (d.value_offset if d.value_kind == "mag" else 0.0)
                ym = nz.apply_scale(ym + off, 0.0, sc, A.level if use_model else 0.0)
                if d.value_kind == "mag":
                    d.y = ym - d.value_offset
                else:
                    fac = 10 ** (-0.4 * (ym - nz.to_mag(d.y, d.value_kind)))
                    d.y = d.y * fac
                    if d.e is not None:
                        d.e = d.e * fac
                if d.value_kind == "mag" and d.e is not None and not noscale:
                    d.e = d.e / sc
                usc = np.unique(np.round(sc, 3))
                d.history.append(f"normalizácia: posun {np.mean(off):+.4f} mag" +
                                 ((f" trend v čase (uzly {A.trend_step:.2f} d)" if trend is not None else " po úsekoch")
                                  if not const else "") +
                                 ((f", škála {', '.join(f'{x:.3f}' for x in usc)}" if len(usc) <= 6 else
                                   f", škála {usc.min():.3f}–{usc.max():.3f} (plynulá v čase)") if not noscale else ""))
            usc = np.unique(np.round(sc, 2))
            msg.append(f"{d.name}: {np.mean(off):+.4f}" + ("" if noscale else (
                " ×" + "/".join(f"{x:.2f}" for x in usc) if len(usc) <= 4 else f" ×{usc.min():.2f}–{usc.max():.2f}")))
        self._changed()
        if use_model and trend is not None:
            self.statusBar().showMessage(tr("nm_done_trend", s=A.trend_step or 0.0, r0=A.rms_before * 1000,
                                            r1=A.rms * 1000) + f"  ({A.basis}, {A.nharm})", 15000)
        else:
            self.statusBar().showMessage(tr("nm_done") + "  " + "; ".join(msg[:6]) +
                                         (f"  ({A.basis}, {A.nharm})" if use_model else ""), 10000)

    def set_cpu_workers(self):
        from PySide6.QtWidgets import QInputDialog
        from ..core import parallel
        n, ok = QInputDialog.getInt(self, tr("cpu_workers"), tr("cpu_workers_q", n=parallel.cpu_count()),
                                    parallel.workers(), 1, parallel.cpu_count())
        if ok:
            parallel.set_workers(n); self.settings.setValue("workers", n)

    def do_binning(self):
        r, d = self._current_set()
        if d is None:
            return self._need_data()
        dlg = dialogs.BinDialog(self)
        if not dlg.exec():
            return
        m = d.active
        bt, by, be = pp.bin_time(d.t[m], d.y[m], None if d.e is None else d.e[m],
                                 dlg.width.value() / 1440.0, dlg.minp.value())
        nd = Dataset(name=f"{d.name} (bin {dlg.width.value():g} min)", t=bt, y=by, e=be,
                     time_system=d.time_system, value_kind=d.value_kind, band=d.band,
                     observer=d.observer, source=d.source, time_offset=d.time_offset,
                     value_offset=d.value_offset)
        nd.color = self.project.next_color(); nd.history.append(f"binning z {d.name}")
        d.include = False
        self.project.add(nd); self._changed()

    def do_time_convert(self):
        r, d = self._current_set()
        if d is None:
            return self._need_data()
        dlg = dialogs.TimeConvertDialog(d.time_system, self)
        if not dlg.exec():
            return
        dst = dlg.target.currentData(); s = self.project.star
        done = 0
        for ds in self._targets(dlg.all_sets()):
            try:
                # prevádzajú sa aj pôvodné časy (t_raw): „Obnoviť pôvodné“ ich vráti v systéme sady
                t_new = timesys.convert(ds.t, ds.time_system, dst, s.ra_deg, s.dec_deg)
                raw_new = timesys.convert(ds.t_raw, ds.time_system, dst, s.ra_deg, s.dec_deg)
            except ValueError as e:
                if done:
                    self._changed()
                return self._err(tr("need_coords") if (s.ra_deg is None or s.dec_deg is None) else e)
            ds.t, ds.t_raw = t_new, raw_new
            ds.history.append(f"čas {ds.time_system} -> {dst}"); ds.time_system = dst
            done += 1
        self._changed()

    def export_data(self):
        if not self._need_data():
            return
        path, _ = QFileDialog.getSaveFileName(self, tr("export_data"), self.settings.value("dir", ""), "CSV (*.csv)")
        if path:
            n = io.export_csv(path, self.project)
            self.statusBar().showMessage(f"{path}: {n}", 6000)

    def star_report(self):
        if not self._need_data():
            return
        import os
        import re as _re
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from ..core import report
        name = _re.sub(r"[^A-Za-z0-9_+-]+", "_", self.project.star.name or "star").strip("_")
        path, _ = QFileDialog.getSaveFileName(self, tr("rep_menu"), os.path.join(self.settings.value("dir", ""),
                                              f"{name}_report.html"), "HTML (*.html)")
        if not path:
            return
        o = self.octab
        st = {"mins": list(o.mins), "T0": o.s_t0.value(), "P": o.s_p.value(), "ph": o.s_ph.value(),
              "fit": o.fit, "m12": o.s_m12.value()} if o.mins else None
        try:
            txt = report.build(self.project, getattr(self, "eb_fit", None), st, self._ts_label(), tr, __version__)
        except Exception as ex:  # noqa: BLE001
            return self._err(ex)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(txt)
        self.statusBar().showMessage(path, 8000)
        QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def command_palette(self):
        from .palette import CommandPalette
        self._pal = CommandPalette(self); self._pal.show(); self._pal.e.setFocus()

    def batch_minima(self):
        from .nightdlg import BatchNightDialog
        self._batch = BatchNightDialog(self); self._batch.show()

    def export_protocols(self):
        if not self._need_data():
            return
        folder = QFileDialog.getExistingDirectory(self, tr("export_protocols"), self.settings.value("dir", ""))
        if folder:
            paths = io.export_protocols(folder, self.project, self.project.star.name)
            self.statusBar().showMessage(tr("export_protocols_done").format(n=len(paths), d=folder), 8000)

    # ------------------------------------------------------------ period
    def _auto_range(self):
        t, *_ = self.project.combined()
        if len(t) > 2:
            fmin, fmax = per.default_range(t)
            self.s_fmin.setValue(fmin); self.s_fmax.setValue(fmax)

    # ------------------------------------------------------------ jobs
    def start_job(self, fn, on_done, label=""):
        if self.job is not None:
            self.statusBar().showMessage(tr("computing"), 3000); return
        job = _Job(fn); self.job = job
        job.sig.done.connect(lambda r: self._job_end(on_done, r))
        job.sig.failed.connect(self._job_failed)
        job.sig.progress.connect(lambda f: self.pbar.setValue(int(1000 * min(max(f, 0), 1))))
        self.pbar.setValue(0); self.pbar.show(); self.bcancel.show()
        self.statusBar().showMessage(f"{label} – {tr('computing')}")
        self.pool.start(job)

    def _job_end(self, on_done, result):
        self.job = None; self.pbar.hide(); self.bcancel.hide(); self.statusBar().clearMessage()
        try:
            on_done(result)
        except Exception as e:
            self._err(f"{e}\n\n{traceback.format_exc(limit=3)}")

    def _job_failed(self, msg):
        self.job = None; self.pbar.hide(); self.bcancel.hide()
        if msg == "__cancel__":
            self.statusBar().showMessage(tr("cancelled"), 4000)
        else:
            self.statusBar().clearMessage(); self._err(msg)

    def _cancel_job(self):
        if self.job is not None:
            self.job.cancelled = True

    def _check_ready(self):
        if not self._need_data():
            return False
        n = len(self.project.combined()[0])
        if n < 10:
            self._err(tr("e_few_points", n=n, m=10)); return False
        if self.project.value_kind() == "mixed":
            self._err(tr("mixed_kinds")); return False
        if self._ts_label() == "?":
            self._err("Sady mají různé časové systémy – nejdřív je převeď (Úpravy → Převod časového systému). / "
                      "Sets use different time systems – convert them first.")
            return False
        return True

    # ------------------------------------------------------------ period
    def compute_periodogram(self):
        if not self._check_ready():
            return
        t, y, e, _ = self.project.combined()
        e = e if self.cb_w.isChecked() else None
        m = self.c_method.currentData()
        kw = dict(fmin=self.s_fmin.value(), fmax=self.s_fmax.value(), oversample=self.s_over.value(),
                  kind=self.project.value_kind(), nterms=self.s_nterms.value(), nbins=self.s_nbins.value(),
                  ncovers=self.s_ncov.value(), use_errors=self.cb_w.isChecked(),
                  clean_iter=self.s_citer.value(), clean_gain=self.s_cgain.value())
        want_win = self.cb_window.isChecked()

        def job(cb):
            r = M.run(m, t, y, e, cb=cb, **kw)
            win = None
            if want_win:
                tr0 = t - np.floor(t.min())
                win = (r.frequency, M.spectral_window(tr0, r.frequency))
            return r, win
        self.start_job(job, lambda rw: self._show_result(rw[0], window=rw[1]), M.METHODS[m][0])

    def _show_result(self, res, keep_phase=False, window=None):
        self.result = res; self.boot = None
        self.pg_plot.show_result(res, window=window)
        self.pg_plot.setLabel("bottom", tr("frequency"))
        self.pg_plot.setLabel("left", res.method + ("  (θ: min.)" if getattr(res, "better", "max") == "min" else ""))
        self.peaks.setRowCount(len(res.peaks))
        for r, p in enumerate(res.peaks):
            for c, v in enumerate((f"{p.frequency:.6f}", f"{p.period:.6f}", f"{p.power:.4g}")):
                self.peaks.setItem(r, c, QTableWidgetItem(v))
        if not np.isfinite(res.best_frequency):
            self.lbl_result.setText(""); self.lbl_errors.setText(""); return
        # počet desatinných miest podľa chyby (2 platné číslice chyby), min. 6
        dec = 6
        if res.sigma_p and res.sigma_p > 0:
            dec = int(min(10, max(6, 1 - np.floor(np.log10(res.sigma_p)))))
        sp = f"{res.sigma_p:.{dec}f}" if res.sigma_p else "?"
        p_txt = f"{res.best_period:.{dec}f}"
        fap = f"{res.fap:.2e}" if res.fap is not None else "–"
        self.lbl_result.setText(f"{res.method}:  " + tr("best", f=res.best_frequency, p=p_txt, sp=sp,
                                                       a=res.amplitude or 0, fap=fap, n=res.n_points, T=res.baseline))
        self._update_errors()
        if not keep_phase:
            P = res.best_period
            try:
                from ..core.ebtest import suggest_period
                t, y, _, _ = self.project.combined()
                P2, ev = suggest_period(t, y, P, self.project.value_kind(), self.star_var_type())
            except Exception:  # noqa: BLE001
                P2, ev = P, None
            if P2 != P and ev is not None:
                why = ", ".join(tr("cn_why_" + r) for r in ev.reasons)
                self.lbl_result.setText(self.lbl_result.text() + "\n" + tr("pg_doubled", p=P2, why=why))
            self.set_period(P2, auto_t0=True)
        self.project.modified = True; self._update_title()

    def star_var_type(self):
        """Typ premennosti z katalógov (VSX, inak GCVS, inak Gaia DR3 klasifikácia ECL → 'E')."""
        s = self.project.star
        if s.var_type:
            return s.var_type
        info = s.info or {}
        g = info.get("GCVS") or {}
        if isinstance(g, dict) and g.get("type"):
            return g["type"]
        ga = info.get("Gaia") or info.get("Gaia DR3") or {}
        if isinstance(ga, dict) and "ECL" in str(ga.get("vari_class", "")).upper():
            return "E"
        return ""

    def _update_errors(self):
        res = self.result
        if res is None or not np.isfinite(res.best_frequency):
            return
        f = res.best_frequency

        def p(sf):
            return f"{sf / f ** 2:.6f} d" if sf else "–"
        bs = f"{self.boot['sigma_p']:.6f} d (n={self.boot['n']})" if self.boot else "–"
        txt = tr("errors_line", mo=p(res.sigma_f), sc=p(getattr(res, "sigma_f_sc", None)), bs=bs)
        if getattr(res, "fmax_capped", None):
            txt += "\n" + tr("fmax_capped", f=res.frequency[-1])
        ts = getattr(res, "two_stage", None)
        if ts:
            txt += "\n" + tr("two_stage", nb=ts["n_blocks"], nc=ts["n_coarse"], nf=ts["n_fine"], nfull=ts["n_full"])
        self.lbl_errors.setText(txt)

    def run_significance(self):
        if self.result is None or not self._check_ready():
            return
        m = self.c_method.currentData()
        if m in ("clean", "bgls"):
            return self._err(tr("sig_no_clean"))
        n, ok = QInputDialog.getInt(self, tr("significance"), tr("n_perm"), 200, 20, 100000, 50)
        if not ok:
            return
        t, y, e, _ = self.project.combined()
        e = e if self.cb_w.isChecked() else None
        f0 = 1.0 / self.s_period.value() if self.period else self.result.best_frequency
        fmin, fmax, kind = self.s_fmin.value(), self.s_fmax.value(), self.project.value_kind()
        nterms, nbins = self.s_nterms.value(), self.s_nbins.value()
        over = min(self.s_over.value(), 5.0)

        def done(r):
            QMessageBox.information(self, tr("significance"), tr("sig_result", m=M.METHODS[m][0], f=f0, p1=r["FAP1"],
                                    s1=r["FAP1_err"], p2=r["FAP2"], s2=r["FAP2_err"], n=r["n"], lim=r["limit"])
                                    + (f"\n\n{tr('sig_reduced')}: {r['note']}" if r.get("note") else ""))
        self.start_job(lambda cb: S.permutation_fap(m, t, y, e, f0, fmin, fmax, over, n, kind, nterms, nbins, cb=cb),
                       done, tr("significance"))

    def run_bootstrap(self):
        if self.result is None or not self._check_ready():
            return
        m = self.c_method.currentData()
        t, y, e, _ = self.project.combined()
        e = e if self.cb_w.isChecked() else None
        f0 = 1.0 / self.s_period.value() if self.period else self.result.best_frequency
        kind, nterms, nbins = self.project.value_kind(), self.s_nterms.value(), self.s_nbins.value()

        def done(r):
            self.boot = r; self._update_errors()
        self.start_job(lambda cb: S.bootstrap_frequency(m, t, y, e, f0, 200, kind, nterms, nbins, cb=cb),
                       done, tr("bootstrap"))

    # ------------------------------------------------------------ fáza
    def show_tab(self, key):
        w = self.tab_pages.get(key)
        if w is not None:
            self.tabs.setCurrentWidget(w)

    open_tab = show_tab

    def _tab_changed(self, i):
        if self.tabs.widget(i) is getattr(self, "overview", None):
            self.overview.refresh()

    def toggle_guides(self, on):
        self.settings.setValue("guides", "true" if on else "false")
        for page in getattr(self, "tab_pages", {}).values():
            g = getattr(page, "guide", None)
            if g is not None:
                g.setVisible(on)

    def set_period(self, P, auto_t0=False):
        if not P or P <= 0:
            return
        self.period = P; self.p_base = P
        self.s_period.blockSignals(True); self.s_period.setValue(P); self.s_period.blockSignals(False)
        self.slider.blockSignals(True); self.slider.setValue(0); self.slider.blockSignals(False)
        if auto_t0 or not self.t0:
            self._t0_min(refresh=False)
        self._refresh_phase_plot()
        self._check_shape(P)

    _set_period = set_period

    def set_t0(self, t0):
        self.t0 = t0
        self.s_t0.blockSignals(True); self.s_t0.setValue(t0); self.s_t0.blockSignals(False)
        self._refresh_phase_plot()

    def set_phase_adjust(self, fn, name):
        self.phase_adjust = fn; self.phase_adjust_name = name
        self.cb_adj.setText(f"odečíst ostatní frekvence ({name}) / remove other frequencies")
        self.cb_adj.setVisible(True)
        self.cb_adj.blockSignals(True); self.cb_adj.setChecked(True); self.cb_adj.blockSignals(False)

    def _slider_moved(self, v):
        if not self.p_base:
            self.p_base = self.s_period.value()
        P = self.p_base * (1.0 + v / 1000.0 * self.c_span.currentData())
        self.period = P
        self.s_period.blockSignals(True); self.s_period.setValue(P); self.s_period.blockSignals(False)
        self._refresh_phase_plot()

    def _slider_released(self):
        # nové centrum posuvníka = aktuálna perióda (dá sa ladiť ďalej jemnejším rozsahom)
        self.p_base = self.s_period.value()
        self.slider.blockSignals(True); self.slider.setValue(0); self.slider.blockSignals(False)

    def _period_spin_changed(self, v):
        self.p_base = v
        self.slider.blockSignals(True); self.slider.setValue(0); self.slider.blockSignals(False)
        self._phase_params_changed()

    def _picked_frequency(self, f):
        self.set_period(1.0 / f)
        self.statusBar().showMessage(f"f = {f:.6f} c/d   P = {1 / f:.6f} d", 6000)

    def _peak_clicked(self, row, _col):
        if self.result and row < len(self.result.peaks):
            p = self.result.peaks[row]
            self.pg_plot.marker.setValue(p.frequency)
            self.set_period(p.period)

    def _t0_min(self, refresh=True):
        t, y, e, _ = self.project.combined()
        P = self.s_period.value()
        if len(t) < 10 or P <= 0:
            return
        if self.phase_adjust is not None and self.cb_adj.isChecked():
            y = y - self._adjust_combined(t)
        try:
            t0 = per.epoch_of_extremum(t, y, e, P, self.project.value_kind(), nterms=max(self.s_model.value(), 2))
        except Exception as ex:
            return self._err(ex)
        self.t0 = t0
        self.s_t0.blockSignals(True); self.s_t0.setValue(t0); self.s_t0.blockSignals(False)
        if refresh:
            self._refresh_phase_plot()

    def _phase_params_changed(self, *_):
        if self.project.datasets:
            self.period = self.s_period.value(); self.t0 = self.s_t0.value()
            self._refresh_phase_plot()

    def _phase_resid_set(self):
        if not self.period or not self.project.datasets:
            return
        model = self._phase_fit(self.s_period.value())
        if model is None:
            return
        t, y, e, _ = self.project.combined()
        if self.phase_adjust is not None and self.cb_adj.isChecked():
            y = y - self._adjust_combined(t)
        off = float(np.median(y))
        self.add_residual_set(t, y - model(t) + off, e, f"rezidua P={self.s_period.value():.6f}")

    def add_residual_set(self, t, r, e, name):
        """Rezíduá ako nová sada; ostatné sady sa vypnú, aby ďalšia analýza bežala na rezíduách."""
        ds0 = next((d for d in self.project.datasets if d.include), None)
        nd = Dataset(name=name, t=t, y=r, e=e, time_system=ds0.time_system if ds0 else "JD_UTC",
                     value_kind=self.project.value_kind() if self.project.value_kind() != "mixed" else "mag",
                     source="rezidua")
        nd.color = self.project.next_color(); nd.history.append(name)
        for d in self.project.datasets:
            d.include = False
        self.project.add(nd)
        self.phase_adjust = None; self.cb_adj.setVisible(False)
        self._changed()
        self.show_tab("period")
        self.statusBar().showMessage(name, 6000)
