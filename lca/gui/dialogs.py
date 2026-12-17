"""Dialógy: import, vlastnosti sady, detrend, outliery, binning, prevod času."""
from __future__ import annotations

import os

import numpy as np
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QRadioButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QColorDialog)
from PySide6.QtGui import QColor, QFont

from ..core import io
from ..core.model import TIME_SYSTEMS
from ..i18n import tr

TS_LABELS = {"JD_UTC": "JD (UTC, geocentr.)", "HJD_UTC": "HJD (UTC)", "BJD_TDB": "BJD_TDB",
             "BTJD": "BTJD = BJD_TDB − 2457000 (TESS)", "MJD_UTC": "MJD = JD − 2400000.5",
             "RJD_UTC": "RJD = JD − 2400000"}


def _dspin(v, lo, hi, dec=6, step=0.1):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setSingleStep(step); s.setValue(v)
    return s


def _ts_combo(current="JD_UTC"):
    c = QComboBox()
    for k in TIME_SYSTEMS:
        c.addItem(TS_LABELS[k], k)
    c.setCurrentIndex(TIME_SYSTEMS.index(current))
    return c


def _buttons(dlg):
    bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    bb.accepted.connect(dlg.accept); bb.rejected.connect(dlg.reject)
    return bb


class _Tips:
    """Pri zobrazení dialógu doplní popisky k poliam (lca.tips)."""
    def showEvent(self, ev):
        from ..tips import install_tips
        install_tips(self)
        super().showEvent(ev)


class ImportDialog(_Tips, QDialog):
    """Import s náhľadom: formát, oddeľovač, stĺpce, časový systém, mag/tok."""

    def __init__(self, path, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("import_title"))
        self.resize(980, 680)
        self.path = path
        self.lines = io.read_lines(path)
        self.result = []
        spec = io.guess_spec(self.lines)

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(f"{tr('file')}: {path}"))
        top = QHBoxLayout(); lay.addLayout(top)
        form = QFormLayout(); box = QGroupBox(tr("format")); box.setLayout(form); top.addWidget(box, 2)

        self.fmt = QComboBox()
        self.fmt.addItem(tr("fmt_custom"), "custom"); self.fmt.addItem(tr("fmt_aavso"), "aavso")
        self.fmt.addItem(tr("fmt_aavso_ext"), "aavso_ext")
        if io.is_aavso_extended(self.lines):
            self.fmt.setCurrentIndex(2)
        elif io.is_aavso_csv(self.lines):
            self.fmt.setCurrentIndex(1)
        form.addRow(tr("format"), self.fmt)
        self.delim = QComboBox()
        for k, cs, en in (("whitespace", "mezera/tab", "whitespace"), ("comma", "čárka ,", "comma ,"),
                          ("semicolon", "středník ;", "semicolon ;"), ("tab", "tabulátor", "tab")):
            self.delim.addItem(cs if tr("none").startswith("(ž") else en, k)
        self.delim.setCurrentIndex([self.delim.itemData(i) for i in range(4)].index(spec.delimiter))
        form.addRow(tr("delimiter"), self.delim)
        self.skip = QSpinBox(); self.skip.setRange(0, 10000); self.skip.setValue(spec.skip_rows)
        form.addRow(tr("skip_rows"), self.skip)
        self.dcomma = QCheckBox(tr("decimal_comma")); self.dcomma.setChecked(bool(spec.decimal_comma))
        form.addRow("", self.dcomma)
        self.ct, self.cv, self.ce = QComboBox(), QComboBox(), QComboBox()
        form.addRow(tr("c_time"), self.ct); form.addRow(tr("c_value"), self.cv); form.addRow(tr("c_error"), self.ce)

        form2 = QFormLayout(); box2 = QGroupBox(tr("time_system")); box2.setLayout(form2); top.addWidget(box2, 2)
        self.ts = _ts_combo(spec.time_system); form2.addRow(tr("time_system"), self.ts)
        self.tadd = _dspin(0.0, -1e7, 1e7, 5, 1.0); form2.addRow(tr("time_add"), self.tadd)
        self.kind = QComboBox(); self.kind.addItem(tr("mag"), "mag"); self.kind.addItem(tr("flux"), "flux")
        form2.addRow(tr("value_kind"), self.kind)
        self.f2m = QCheckBox(tr("flux_to_mag")); form2.addRow("", self.f2m)
        self.name = QLineEdit(os.path.splitext(os.path.basename(path))[0]); form2.addRow(tr("set_name"), self.name)
        self.band = QLineEdit(spec.band); form2.addRow(tr("band"), self.band)
        self.observer = QLineEdit(spec.observer); form2.addRow(tr("observer"), self.observer)
        self.meta = io.header_meta(self.lines)        # hviezda, typ (VYVAR) → doplní sa do projektu

        mid = QHBoxLayout(); lay.addLayout(mid, 1)
        raw = QPlainTextEdit("\n".join(self.lines[:60])); raw.setReadOnly(True)
        raw.setFont(QFont("Consolas", 9)); raw.setLineWrapMode(QPlainTextEdit.NoWrap)
        g1 = QGroupBox(tr("raw_preview")); v1 = QVBoxLayout(g1); v1.addWidget(raw); mid.addWidget(g1, 1)
        self.table = QTableWidget()
        g2 = QGroupBox(tr("parsed_preview")); v2 = QVBoxLayout(g2); v2.addWidget(self.table)
        self.count = QLabel(); v2.addWidget(self.count); mid.addWidget(g2, 1)
        lay.addWidget(_buttons(self))

        self._fill_columns(spec)
        for w in (self.delim, self.fmt):
            w.currentIndexChanged.connect(self._reparse)
        self.skip.valueChanged.connect(self._reparse); self.dcomma.toggled.connect(self._reparse)
        for w in (self.ct, self.cv, self.ce):
            w.currentIndexChanged.connect(self._update_preview)
        self.kind.currentIndexChanged.connect(lambda _: self.f2m.setEnabled(self.kind.currentData() == "flux"))
        self.f2m.setEnabled(False)
        self._update_preview()

    def spec(self) -> io.ImportSpec:
        return io.ImportSpec(delimiter=self.delim.currentData(), skip_rows=self.skip.value(),
                             col_time=self.ct.currentData(), col_value=self.cv.currentData(),
                             col_error=self.ce.currentData(), decimal_comma=self.dcomma.isChecked(),
                             time_system=self.ts.currentData(), value_kind=self.kind.currentData(),
                             time_add=self.tadd.value(), flux_to_mag=self.f2m.isChecked() and self.kind.currentData() == "flux",
                             name=self.name.text().strip(), band=self.band.text().strip(),
                             observer=self.observer.text().strip())

    def _fill_columns(self, spec):
        s = io.ImportSpec(delimiter=self.delim.currentData(), skip_rows=self.skip.value(),
                          decimal_comma=self.dcomma.isChecked())
        df = io.parse_table(self.lines[:300], s)
        ncol = df.shape[1] if not df.empty else 0
        names = spec.header_names if spec and len(spec.header_names) == ncol else []
        for c in (self.ct, self.cv, self.ce):
            c.blockSignals(True); c.clear()
        self.ce.addItem(tr("none"), None)
        for i in range(ncol):
            lab = f"{i + 1}" + (f" – {names[i]}" if names else "")
            self.ct.addItem(lab, i); self.cv.addItem(lab, i); self.ce.addItem(lab, i)
        if spec and ncol:
            self.ct.setCurrentIndex(min(spec.col_time, ncol - 1))
            self.cv.setCurrentIndex(min(spec.col_value, ncol - 1))
            self.ce.setCurrentIndex(0 if spec.col_error is None else min(spec.col_error, ncol - 1) + 1)
        for c in (self.ct, self.cv, self.ce):
            c.blockSignals(False)

    def _reparse(self, *_):
        custom = self.fmt.currentData() == "custom"
        for w in (self.delim, self.skip, self.dcomma, self.ct, self.cv, self.ce, self.kind, self.f2m, self.tadd):
            w.setEnabled(custom)
        if custom:
            spec = io.guess_spec(self.lines)
            spec.skip_rows = self.skip.value()
            self._fill_columns(spec)
        self._update_preview()

    def _update_preview(self, *_):
        self.table.clear()
        fmt = self.fmt.currentData()
        try:
            if fmt == "custom":
                ds = [io.build_dataset(self.lines, self.spec(), os.path.basename(self.path))]
            elif fmt == "aavso":
                ds = io.read_aavso_csv(self.lines, self.name.text().strip())
            else:
                ds = io.read_aavso_extended(self.lines)
        except Exception as e:  # náhľad nesmie spadnúť
            self.count.setText(f"{tr('error')}: {e}")
            self.result = []
            return
        self.result = ds
        rows = []
        for d in ds:
            for i in range(min(d.n, 200 // max(1, len(ds)))):
                rows.append((d.name, d.t[i], d.y[i], np.nan if d.e is None else d.e[i]))
        self.table.setColumnCount(4); self.table.setRowCount(len(rows))
        self.table.setHorizontalHeaderLabels([tr("col_name"), tr("time_axis"), tr("brightness"), tr("errors")])
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                self.table.setItem(r, c, QTableWidgetItem(v if isinstance(v, str) else f"{v:.6f}"))
        self.count.setText(tr("n_rows", n=sum(d.n for d in ds)))

    def accept(self):
        self._update_preview()
        if self.fmt.currentData() == "custom":
            for d in self.result:
                d.name = self.name.text().strip() or d.name
        if self.result:
            super().accept()


class DatasetPropsDialog(_Tips, QDialog):
    def __init__(self, ds, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("props")); self.ds = ds
        f = QFormLayout(self)
        self.name = QLineEdit(ds.name); f.addRow(tr("set_name"), self.name)
        self.band = QLineEdit(ds.band); f.addRow(tr("band"), self.band)
        self.observer = QLineEdit(ds.observer); f.addRow(tr("observer"), self.observer)
        self.dt = _dspin(ds.time_offset, -1e6, 1e6, 6, 0.001); f.addRow(tr("col_dt"), self.dt)
        self.dm = _dspin(ds.value_offset, -1e6, 1e6, 5, 0.01); f.addRow(tr("col_dm"), self.dm)
        self.exp = _dspin(float(ds.exposure_s or 0.0), 0.0, 86400.0, 3, 10.0); self.exp.setSuffix(" s")
        f.addRow(tr("exposure_s"), self.exp)
        self.kind = QComboBox(); self.kind.addItem(tr("mag"), "mag"); self.kind.addItem(tr("flux"), "flux")
        self.kind.setCurrentIndex(0 if ds.value_kind == "mag" else 1); f.addRow(tr("value_kind"), self.kind)
        self.color = QPushButton(ds.color); self.color.setStyleSheet(f"background:{ds.color}; color:black")
        self.color.clicked.connect(self._pick); f.addRow("Barva / Color", self.color)
        info = QLabel(f"{TS_LABELS.get(ds.time_system, ds.time_system)}   N = {ds.n}   {ds.source}\n" +
                      "\n".join(ds.history[-6:]))
        info.setWordWrap(True); f.addRow(info)
        f.addRow(_buttons(self))

    def _pick(self):
        c = QColorDialog.getColor(QColor(self.color.text()), self)
        if c.isValid():
            self.color.setText(c.name()); self.color.setStyleSheet(f"background:{c.name()}; color:black")

    def apply(self):
        d = self.ds
        d.name = self.name.text().strip() or d.name; d.band = self.band.text().strip()
        d.observer = self.observer.text().strip(); d.time_offset = self.dt.value()
        d.value_offset = self.dm.value(); d.value_kind = self.kind.currentData(); d.color = self.color.text()
        d.exposure_s = self.exp.value() if self.exp.value() > 0 else None


class _ApplyToMixin:
    def _apply_to(self, layout):
        g = QGroupBox(tr("apply_to")); h = QHBoxLayout(g)
        self.r_sel = QRadioButton(tr("sel_set")); self.r_all = QRadioButton(tr("all_sets"))
        self.r_sel.setChecked(True); h.addWidget(self.r_sel); h.addWidget(self.r_all)
        layout.addRow(g)

    def all_sets(self):
        return self.r_all.isChecked()


class DetrendDialog(_Tips, QDialog, _ApplyToMixin):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle(tr("detrend"))
        f = QFormLayout(self)
        self.method = QComboBox(); self.method.addItem(tr("poly"), "poly"); self.method.addItem(tr("spline"), "spline")
        f.addRow(tr("method"), self.method)
        self.degree = QSpinBox(); self.degree.setRange(0, 10); self.degree.setValue(1); f.addRow(tr("degree"), self.degree)
        self.gap = _dspin(0.0, 0, 1000, 3, 0.5); f.addRow(QLabel(tr("gap")), self.gap)
        self._apply_to(f); f.addRow(_buttons(self))


class OutlierDialog(_Tips, QDialog, _ApplyToMixin):
    def __init__(self, has_period, parent=None):
        super().__init__(parent); self.setWindowTitle(tr("outliers"))
        f = QFormLayout(self)
        self.m_med = QRadioButton(tr("around_median")); self.m_mod = QRadioButton(tr("around_model"))
        self.m_med.setChecked(True); self.m_mod.setEnabled(has_period)
        f.addRow(self.m_med); f.addRow(self.m_mod)
        self.window = _dspin(0.1, 0.0001, 100, 4, 0.01); f.addRow(tr("window"), self.window)
        self.kappa = _dspin(4.0, 1.0, 20, 1, 0.5); f.addRow(tr("kappa"), self.kappa)
        self.iters = QSpinBox(); self.iters.setRange(1, 20); self.iters.setValue(3); f.addRow(tr("iterations"), self.iters)
        self._apply_to(f); f.addRow(_buttons(self))


class BinDialog(_Tips, QDialog):
    def __init__(self, parent=None):
        super().__init__(parent); self.setWindowTitle(tr("binning"))
        f = QFormLayout(self)
        self.width = _dspin(10.0, 0.01, 100000, 3, 1.0); f.addRow(tr("bin_width"), self.width)
        self.minp = QSpinBox(); self.minp.setRange(1, 1000); self.minp.setValue(2); f.addRow(tr("min_pts"), self.minp)
        f.addRow(_buttons(self))


class TimeConvertDialog(_Tips, QDialog, _ApplyToMixin):
    def __init__(self, current, parent=None):
        super().__init__(parent); self.setWindowTitle(tr("time_convert"))
        f = QFormLayout(self)
        f.addRow(QLabel(f"{TS_LABELS.get(current, current)}  →"))
        self.target = _ts_combo("BJD_TDB"); f.addRow(tr("to_system"), self.target)
        self._apply_to(f); f.addRow(_buttons(self))


class NormalizeDialog(_Tips, QDialog):
    """Zjednotenie nulových bodov sád (medián ako lightkurve, spoločný fázový model, alebo model + trend v čase)."""
    def __init__(self, names, ref, has_period, parent=None):
        super().__init__(parent); self.setWindowTitle(tr("normalize"))
        f = QFormLayout(self)
        self.m_med = QRadioButton(tr("nm_median")); self.m_mod = QRadioButton(tr("nm_model"))
        self.m_trend = QRadioButton(tr("nm_trend_mode"))
        (self.m_trend if has_period else self.m_med).setChecked(True)
        self.m_mod.setEnabled(has_period); self.m_trend.setEnabled(has_period)
        f.addRow(self.m_med); f.addRow(self.m_mod); f.addRow(self.m_trend)
        self.ref = QComboBox(); self.ref.addItems(names); self.ref.setCurrentIndex(ref)
        f.addRow(tr("nm_ref"), self.ref)
        self.seg = QCheckBox(tr("nm_segments")); f.addRow(self.seg)
        self.gap = _dspin(0.5, 0.01, 1000, 2, 0.1); f.addRow(tr("nm_seg_gap"), self.gap)
        self.step = _dspin(0.0, 0.0, 100, 2, 0.5); f.addRow(tr("nm_trend_step"), self.step)
        self.bgap = _dspin(0.1, 0.01, 100, 2, 0.05); f.addRow(tr("nm_break_gap"), self.bgap)
        self.scale = QCheckBox(tr("nm_scale")); self.scale.setChecked(has_period); f.addRow(self.scale)

        def sync(*_):
            tr_on = self.m_trend.isChecked()
            self.seg.setEnabled(not tr_on); self.gap.setEnabled(not tr_on)
            self.step.setEnabled(tr_on); self.bgap.setEnabled(tr_on)
            self.scale.setEnabled(has_period and not self.m_med.isChecked())
        for r in (self.m_med, self.m_mod, self.m_trend):
            r.toggled.connect(sync)
        sync()
        f.addRow(_buttons(self))
