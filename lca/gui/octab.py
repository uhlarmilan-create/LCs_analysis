"""Karta O−C: minimá (z modelu zákrytov, zo súboru, zo schránky), efemerída, kvadratický člen,
LTTE (tretie teleso) a apsidálny pohyb."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFontDatabase
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGridLayout, QGroupBox,
                               QHBoxLayout, QInputDialog, QPlainTextEdit, QPushButton, QSplitter,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import oc
from ..i18n import tr
from .plots import SimplePlot
from .tabs import _table


def _dspin(v, lo, hi, dec):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setValue(v); return s


def _rank(fits):
    """Zoradenie modelov podľa BIC. Ak lineárny model má χ²r ≫ 1, chyby miním sú podhodnotené (škvrny,
    systematika) a χ² by preháňal ΔBIC → ΔBIC sa delí χ²r lineárneho modelu (ekvivalent zväčšenia chýb)."""
    lin = [f for f in fits if not (f.model.quad or f.model.ltte or f.model.apsidal)]
    infl = max(1.0, lin[0].chi2_red) if (lin and lin[0].sigma_known) else 1.0
    for f in fits:
        f.bic_adj = (f.bic - (len(f.names) * np.log(f.n))) / infl + len(f.names) * np.log(f.n)
        f.infl = infl
    fits.sort(key=lambda f: f.bic_adj)
    return fits


class OCTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.fit = getattr(mw, "oc_last_fit", None)
        a = mw.project.analysis
        self.mins = [oc.MinTime.from_dict(d) for d in (a.minima or [])]
        h = QHBoxLayout(self)
        left = QVBoxLayout(); h.addLayout(left, 0)

        g = QGroupBox(tr("oc_eph")); f = QFormLayout(g)
        self.s_t0 = _dspin(a.oc_t0 or (mw.t0 or 0.0), -1e8, 1e8, 6)
        self.s_p = _dspin(a.oc_p or (mw.period or 1.0), 1e-6, 1e6, 9)
        self.s_ph = _dspin(a.oc_phII or 0.5, 0.01, 0.99, 4)
        f.addRow("T0", self.s_t0); f.addRow("P [d]", self.s_p); f.addRow(tr("oc_phII"), self.s_ph)
        for sp in (self.s_t0, self.s_p, self.s_ph):
            sp.valueChanged.connect(lambda _: self._eph_changed())
        b = QPushButton(tr("oc_from_phase")); b.clicked.connect(self.eph_from_phase); f.addRow(b)
        left.addWidget(g)

        g = QGroupBox(tr("oc_minima")); grid = QGridLayout(g)
        btns = (("oc_add_model", self.add_from_model), ("oc_import", self.import_file),
                ("oc_paste", self.paste), ("oc_toggle", self.toggle_selected),
                ("oc_swap", self.swap_selected), ("oc_kinds", self.kinds_by_phase),
                ("oc_remove", self.remove_selected), ("oc_clear", self.clear),
                ("oc_varastro", self.open_varastro), ("oc_predict", self.predict),
                ("oc_night", self.night_minima), ("oc_swinger", self.swinger))
        for i, (key, fn) in enumerate(btns):
            bb = QPushButton(tr(key)); bb.clicked.connect(fn); grid.addWidget(bb, i // 2, i % 2)
        # zdroj miním (sektor/sada, súbor) – zapnúť/vypnúť celý naraz
        self.cmb_src = QComboBox(); self.cmb_src.setToolTip(tr("oc_src_tip"))
        b_src = QPushButton(tr("oc_src_toggle")); b_src.setToolTip(tr("oc_src_tip")); b_src.clicked.connect(self.toggle_source)
        r0 = (len(btns) + 1) // 2
        grid.addWidget(self.cmb_src, r0, 0); grid.addWidget(b_src, r0, 1)
        left.addWidget(g)

        g = QGroupBox(tr("oc_model")); f = QFormLayout(g)
        self.cb_q = QCheckBox(tr("oc_quad")); self.cb_l = QCheckBox(tr("oc_ltte")); self.cb_a = QCheckBox(tr("oc_aps"))
        self.cb_avg = QCheckBox(tr("oc_avg"))
        self.cb_avg.toggled.connect(lambda _: self._avg_toggled())
        self.cb_clean = QCheckBox(tr("oc_clean")); self.cb_clean.setChecked(True); self.cb_clean.setToolTip(tr("oc_clean_tip"))
        for c in (self.cb_q, self.cb_l, self.cb_a, self.cb_avg, self.cb_clean):
            f.addRow(c)
        self.s_inc = _dspin(90.0, 60.0, 90.0, 2); f.addRow(tr("oc_incl"), self.s_inc)
        self.s_m12 = _dspin(2.0, 0.1, 100.0, 2); f.addRow(tr("oc_m12"), self.s_m12)
        left.addWidget(g)
        for key, fn in (("oc_fit", self.run_fit), ("oc_compare", self.compare), ("oc_boot", self.run_boot),
                        ("oc_use", self.use_ephemeris), ("oc_export", self.export)):
            bb = QPushButton(tr(key)); bb.clicked.connect(fn); left.addWidget(bb)
        left.addStretch(1)

        mid = QSplitter(Qt.Vertical); h.addWidget(mid, 3)
        self.pl = SimplePlot(); self.pl.setLabel("left", "O − C [min]"); self.pl.setLabel("bottom", "E")
        self.pl_res = SimplePlot(); self.pl_res.setLabel("left", tr("residuals") + " [min]"); self.pl_res.setLabel("bottom", "E")
        self.pl_det = SimplePlot(); self.pl_det.setLabel("bottom", tr("oc_det_x")); self.pl_det.setTitle(tr("oc_det_hint"))
        mid.addWidget(self.pl); mid.addWidget(self.pl_res); mid.addWidget(self.pl_det); mid.setSizes([520, 180, 240])
        self.pl.scene().sigMouseClicked.connect(self._oc_clicked)
        self.pl.setToolTip(tr("oc_click_tip"))

        right = QVBoxLayout(); h.addLayout(right, 2)
        gb = QGroupBox(tr("eb_params")); l = QVBoxLayout(gb)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True); l.addWidget(self.txt)
        self.txt.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.txt.setLineWrapMode(QPlainTextEdit.NoWrap)
        right.addWidget(gb, 2)
        gb = QGroupBox(tr("oc_minima")); l = QVBoxLayout(gb)
        self.table = _table(["T min", "σ [d]", "p/s", "E", "O−C [min]", tr("oc_src"), tr("oc_used")])
        self.table.setSelectionMode(self.table.SelectionMode.ExtendedSelection)
        l.addWidget(self.table); right.addWidget(gb, 3)
        self.table.cellClicked.connect(lambda r, c: self._show_detail(r))
        self.stab = None; self.excl = []
        self.refresh()
        if self.fit is not None:
            self.show_fit()

    # ------------------------------------------------------------ pomocné
    def _store(self):
        a = self.mw.project.analysis
        a.minima = [m.as_dict() for m in self.mins]
        a.oc_t0, a.oc_p, a.oc_phII = self.s_t0.value(), self.s_p.value(), self.s_ph.value()
        self.fit = None; self.mw.oc_last_fit = None; self.stab = None
        self.mw.project.modified = True
        self.mw._update_title()
        if hasattr(self.mw, "_hist_push"):
            self.mw._hist_push()

    def _eph_changed(self):
        self.fit = None; self.mw.oc_last_fit = None
        self._store(); self.refresh()

    def _model(self):
        return oc.OCModel(quad=self.cb_q.isChecked(), ltte=self.cb_l.isChecked(), apsidal=self.cb_a.isChecked(),
                          incl=self.s_inc.value())

    def _fit_mins(self):
        """Minimá vstupujúce do fitu: buď použité minimá, alebo priemery p+s (potlačenie škvŕn)."""
        mins = [oc.MinTime(m.time, m.sigma, m.kind, m.source, m.use, method=m.method) for m in self.mins]
        if self.cb_avg.isChecked():
            return oc.mean_ps(mins, self.s_t0.value(), self.s_p.value(), self.s_ph.value())
        return mins

    def _avg_toggled(self):
        self.fit = None; self.mw.oc_last_fit = None
        self.refresh(); self.txt.clear()

    def _selected_rows(self):
        return sorted({i.row() for i in self.table.selectedIndexes()})

    def _sort(self):
        self.mins.sort(key=lambda m: m.time)

    # ------------------------------------------------------------ minimá
    def eph_from_phase(self):
        mw = self.mw
        self.s_t0.blockSignals(True); self.s_p.blockSignals(True)
        self.s_t0.setValue(mw.s_t0.value()); self.s_p.setValue(mw.s_period.value())
        fr = getattr(mw, "eb_fit", None) or getattr(mw.ebtab, "fr", None)
        if fr is not None:
            self.s_ph.setValue(fr.p("phII"))
            P = mw.s_period.value()
            if P > 0 and abs(fr.period - P) < 1e-4 * P:
                # T0 z modelu zákrytov: patrí hlbšiemu (primárnemu) minimu, T0 fázového diagramu nemusí
                self.s_t0.setValue(fr.t0)
        self.s_t0.blockSignals(False); self.s_p.blockSignals(False)
        self._eph_changed()

    def replace_model_minima(self, ms, fr):
        """Minimá z modelu zákrytov nahradia predchádzajúce minimá z modelu (importované ostanú)."""
        self.mins = [m for m in self.mins if not m.source.startswith("model:")]
        self.add_minima(ms, fr, "model")

    def add_from_model(self):
        ms = getattr(self.mw.ebtab, "minima", [])
        if not ms:
            self.mw._err(tr("eb_no_minima")); return
        self.add_minima(ms, self.mw.ebtab.fr, "model")

    def add_minima(self, ms, fr, src):
        """Pridá časy miním (ebmodel.Minimum) a ak ešte nie je efemerida, prevezme ju z modelu fr."""
        name = self.mw.project.star.name or "LC"
        ranges = self._src_ranges()
        have = {round(m.time, 5) for m in self.mins}
        for m in ms:
            if round(m.time, 5) not in have:
                # zdroj = sada dát (sektor), z ktorej minimum pochádza → dá sa vypnúť celá naraz
                self.mins.append(oc.MinTime(m.time, m.sigma, m.kind, f"{src}:{oc.source_for_time(m.time, ranges, name)}",
                                            method="eb-model" if src == "model" else src))
        if fr is not None and not self.mins_had_eph():
            self.s_t0.blockSignals(True); self.s_p.blockSignals(True)
            self.s_t0.setValue(fr.t0); self.s_p.setValue(fr.period); self.s_ph.setValue(fr.p("phII"))
            self.s_t0.blockSignals(False); self.s_p.blockSignals(False)
        self._sort(); self._align_t0(); self._store(); self.refresh()

    def _src_ranges(self):
        out = []
        for d in self.mw.project.datasets:
            if d.include and d.n > 0:
                te = d.t_eff
                out.append((d.name, float(np.min(te)), float(np.max(te))))
        return out

    def _sources(self):
        seen = []
        for m in self.mins:
            if m.source not in seen:
                seen.append(m.source)
        return seen

    def toggle_source(self):
        src = self.cmb_src.currentText()
        sel = [m for m in self.mins if m.source == src]
        if not sel:
            return
        on = not any(m.use for m in sel)
        for m in sel:
            m.use = on; m.auto = False
        self._store(); self.refresh()
        self.mw.statusBar().showMessage(tr("oc_src_on" if on else "oc_src_off", src=src, n=len(sel)), 8000)

    def _align_t0(self):
        """T0 efemeridy musí patriť primárnemu minimu – inak dostanú minimá zlé čísla cyklov a O−C má
        rozptyl ~P/2 (stovky minút). Typicky T0 z fázového diagramu, keď model zákrytov prehodil minimá."""
        t0n = oc.align_t0(self.mins, self.s_t0.value(), self.s_p.value())
        if t0n is None:
            return False
        old = self.s_t0.value()
        self.s_t0.blockSignals(True); self.s_t0.setValue(t0n); self.s_t0.blockSignals(False)
        self.fit = None; self.mw.oc_last_fit = None
        self.mw.statusBar().showMessage(tr("oc_t0_aligned", a=old, b=t0n), 15000)
        return True

    def mins_had_eph(self):
        a = self.mw.project.analysis
        return a.oc_t0 is not None and a.oc_p is not None and len(self.mins) > 0 and a.oc_p > 0

    def _add_parsed(self, items):
        if not items:
            self.mw._err(tr("oc_none_parsed")); return
        have = {round(m.time, 5) for m in self.mins}
        n0 = len(self.mins)
        for m in items:
            if round(m.time, 5) not in have:
                self.mins.append(m)
        self._sort(); self._store(); self.refresh()
        self.mw.statusBar().showMessage(tr("oc_added", n=len(self.mins) - n0), 5000)

    def import_file(self):
        fns, _ = QFileDialog.getOpenFileNames(self, tr("oc_import"), self.mw.settings.value("dir", ""),
                                              tr("oc_import_filter"))
        items = []; conv = []
        for fn in fns:
            try:
                ms, ts = oc.read_minima_file(fn)
            except Exception as e:  # noqa: BLE001
                self.mw._err(e); return
            ms, note = self._convert_ts(ms, ts)
            if note:
                conv.append(note)
            items += ms
        if fns:
            self._add_parsed(items)
            if conv:
                self.mw.statusBar().showMessage("; ".join(conv), 10000)

    def _convert_ts(self, ms, ts):
        """Minimá v HJD/BJD podľa hlavičky → časový systém dát projektu."""
        from ..core import timesys
        target = self.mw.project.datasets[0].time_system if self.mw.project.datasets else "BJD_TDB"
        if not ms or ts is None or ts == target:
            return ms, ""
        s = self.mw.project.star
        if s.ra_deg is None or s.dec_deg is None:
            return ms, tr("oc_ts_nocoord", src=ts, dst=target)
        t = timesys.convert(np.array([m.time for m in ms]), ts, target, s.ra_deg, s.dec_deg)
        for m, tt in zip(ms, t):
            m.time = float(tt)
        return ms, tr("oc_ts_conv", src=ts, dst=target)

    def open_varastro(self):
        """VarAstro (O−C Gate) – stránka hviezdy; minimá sa exportujú tlačidlom tabuľky a načítajú cez Import."""
        import urllib.parse
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        s = self.mw.project.star
        if s.name:
            url = "https://var.astro.cz/en/Stars?fName=" + urllib.parse.quote(s.name)
        elif s.ra_deg is not None:
            url = f"https://var.astro.cz/en/Stars?ra={s.ra_deg:.5f}&dec={s.dec_deg:.5f}&radiusArcmin=1"
        else:
            url = "https://var.astro.cz/en/Stars"
        QDesktopServices.openUrl(QUrl(url))
        self.mw.statusBar().showMessage(tr("oc_varastro_hint"), 15000)

    def swinger(self):
        from .swingerdlg import SwingerDialog
        self._sw = SwingerDialog(self); self._sw.show()

    def night_minima(self):
        from .nightdlg import NightMinimaDialog
        self._night = NightMinimaDialog(self); self._night.show()
        self._night.run()

    def predict(self):
        from .predictdlg import PredictDialog
        self._pred = PredictDialog(self); self._pred.show()

    def paste(self):
        text, ok = QInputDialog.getMultiLineText(self, tr("oc_paste"), tr("oc_paste_help"), "")
        if ok and text.strip():
            ms, ts = oc.parse_minima_table(text, tr("oc_pasted"))
            if ms:
                ms, note = self._convert_ts(ms, ts)
                self._add_parsed(ms)
                if note:
                    self.mw.statusBar().showMessage(note, 10000)
            else:
                self._add_parsed(oc.parse_minima(text, tr("oc_pasted")))

    def toggle_selected(self):
        for r in self._selected_rows():
            self.mins[r].use = not self.mins[r].use; self.mins[r].auto = False
        self._store(); self.refresh()

    def swap_selected(self):
        for r in self._selected_rows():
            self.mins[r].kind = "s" if self.mins[r].kind == "p" else "p"
        self._store(); self.refresh()

    def kinds_by_phase(self):
        oc.guess_kinds(self.mins, self.s_t0.value(), self.s_p.value(), self.s_ph.value())
        self._store(); self.refresh()

    def remove_selected(self):
        for r in reversed(self._selected_rows()):
            del self.mins[r]
        self._store(); self.refresh()

    def clear(self):
        self.mins = []; self.fit = None; self.mw.oc_last_fit = None
        self._store(); self.refresh()

    # ------------------------------------------------------------ zobrazenie
    def refresh(self):
        T0, P, ph = self.s_t0.value(), self.s_p.value(), self.s_ph.value()
        self.table.setRowCount(len(self.mins))
        self.pl.clear(); self.pl_res.clear()
        cur = self.cmb_src.currentText()
        self.cmb_src.blockSignals(True); self.cmb_src.clear()
        for src in self._sources():
            ms = [m for m in self.mins if m.source == src]
            self.cmb_src.addItem(src)
            self.cmb_src.setItemData(self.cmb_src.count() - 1, tr("oc_src_count", n=len(ms), u=sum(m.use for m in ms)),
                                     Qt.ToolTipRole)
        i = self.cmb_src.findText(cur)
        if i >= 0:
            self.cmb_src.setCurrentIndex(i)
        self.cmb_src.blockSignals(False)
        if not self.mins or P <= 0:
            return
        n, E, d = oc.oc_values(self.mins, T0, P, ph)
        for r, m in enumerate(self.mins):
            vals = (f"{m.time:.6f}", f"{m.sigma:.6f}" if m.sigma > 0 else "–", m.kind, f"{E[r]:.1f}",
                    f"{d[r] * 1440:+.3f}", m.source, "✓" if m.use else ("auto" if m.auto else "–"))
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if not m.use:
                    it.setForeground(Qt.gray)
                self.table.setItem(r, c, it)
        use = np.array([m.use for m in self.mins]); s = np.array([m.kind == "s" for m in self.mins])
        sig = np.array([m.sigma for m in self.mins])
        for mask, col in ((use & ~s, "#4FC3F7"), (use & s, "#FF8A65"), (~use, "#777777")):
            if mask.any():
                self.pl.points(E[mask], d[mask] * 1440, color=col, size=7, clear=False)
                ok = mask & (sig > 0)
                if ok.any():
                    self.pl.addItem(pg.ErrorBarItem(x=E[ok], y=d[ok] * 1440, height=2 * sig[ok] * 1440,
                                                    pen=pg.mkPen(col)))
        if self.cb_avg.isChecked():
            av = self._fit_mins()
            if av:
                _n, Ea, da = oc.oc_values(av, T0, P, ph)
                self.pl.points(Ea, da * 1440, color="#AED581", size=9, clear=False)
        self.pl.hline(0.0)
        if self.fit is not None:
            self._plot_model(E)
        sw = getattr(self, "sw_model", None)
        if sw:
            # model SWINGERsim (časy miním modelu) v O−C voči našej efemeríde: fialové krúžky, predpovede kosoštvorce
            ms = [oc.MinTime(t, 0, k, "SWINGERsim") for t, k, _p, _pr in sw]
            _n, Es, ds = oc.oc_values(ms, T0, P, ph)
            pred = np.array([r[3] for r in sw])
            if (~pred).any():
                self.pl.points(Es[~pred], ds[~pred] * 1440, color="#CE93D8", size=5, clear=False, symbol="o")
            if pred.any():
                self.pl.points(Es[pred], ds[pred] * 1440, color="#CE93D8", size=7, clear=False, symbol="d")
        self._link_items = []
        self.draw_links()

    # ------------------------------------------------------------ spoločný výber (linked brushing)
    def _half_window(self):
        P = self.s_p.value()
        return float(np.clip(0.04 * P, 0.01, 0.2))

    def linked(self):
        """Maska miním, v okolí ktorých sú body vybrané v grafe Dáta alebo Fáza."""
        sel = getattr(self.mw, "selection", {}) or {}
        ts = [d.t_eff[m] for d in self.mw.project.datasets
              for m in [sel.get(id(d))] if m is not None and len(m) == d.n and m.any()]
        if not ts or not self.mins:
            return np.zeros(len(self.mins), bool)
        ts = np.sort(np.concatenate(ts)); h = self._half_window()
        tm = np.array([m.time for m in self.mins])
        lo = np.searchsorted(ts, tm - h); hi = np.searchsorted(ts, tm + h)
        return hi > lo

    def draw_links(self):
        for it in getattr(self, "_link_items", []):
            try:
                self.pl.removeItem(it)
            except Exception:  # noqa: BLE001
                pass
        self._link_items = []
        P = self.s_p.value()
        if not self.mins or P <= 0:
            return
        lk = self.linked()
        for r in range(self.table.rowCount()):
            for c in range(self.table.columnCount()):
                it = self.table.item(r, c)
                if it is not None:
                    it.setBackground(QBrush(QColor(255, 235, 59, 60)) if r < len(lk) and lk[r] else QBrush())
        if lk.any():
            _n, E, d = oc.oc_values(self.mins, self.s_t0.value(), P, self.s_ph.value())
            it = self.pl.plot(E[lk], d[lk] * 1440, pen=None, symbol="o", symbolSize=14,
                              symbolPen=pg.mkPen("#FFEB3B", width=1.5), symbolBrush=None)
            self._link_items.append(it)

    def select_in_data(self, r):
        """Body okolo minima r sa stanú výberom – zvýraznia sa v grafoch Dáta a Fáza (a dajú sa vyradiť)."""
        m = self.mins[r]; h = self._half_window()
        sel = {}
        n = 0
        for d in self.mw.project.datasets:
            if d.include:
                k = np.abs(d.t_eff - m.time) < h
                if k.any():
                    sel[id(d)] = k; n += int(k.sum())
        self.mw.selection = sel
        self.mw._sel_count(); self.mw._refresh_data_plot(); self.mw._refresh_phase_plot()
        self.mw.statusBar().showMessage(tr("oc_linked", n=n), 6000)

    def _plot_model(self, E):
        fit = self.fit
        T0, P = self.s_t0.value(), self.s_p.value()
        lo, hi = float(np.min(E)) - 0.05 * np.ptp(E) - 1, float(np.max(E)) + 0.05 * np.ptp(E) + 1
        kinds = [False] + ([True] if any(m.kind == "s" for m in self.mins) else [])
        for ks, col in zip(kinds, ("#FFFFFF", "#FFCC80")):
            x, y = oc.model_curve(fit, T0, P, lo, hi, ks)
            self.pl.line(x, y * 1440, color=col, width=2, clear=False)
        use = [m for m in self._fit_mins() if m.use]
        _, Eu, _ = oc.oc_values(use, T0, P, self.s_ph.value())
        if len(Eu) != len(fit.residuals):
            return
        su = np.array([m.kind == "s" for m in use])
        for mask, col in ((~su, "#4FC3F7"), (su, "#FF8A65")):
            if mask.any():
                self.pl_res.points(Eu[mask], fit.residuals[mask] * 1440, color=col, size=6, clear=False)
        self.pl_res.hline(0.0)

    def show_fit(self):
        fit = self.fit
        if fit is None:
            return
        d = fit.derived(self.s_m12.value())
        er = dict(zip(fit.names, fit.errors))
        L = [tr("oc_model_name", m=self._model_name(fit.model)), "",
             f"T0 = {d['T0']:.6f} ± {er['T0']:.6f}",
             f"P = {d['P']:.9f} ± {er['P']:.9f} d"]
        if fit.model.quad:
            L.append(f"Q = {d['Q']:.3e} ± {er['Q']:.1e} d   dP/dt = {d['dPdt_d_per_yr'] * 86400:.4f} s/{tr('oc_year')}")
        if fit.model.ltte:
            sp = self._prop_err(fit)
            L += ["", tr("oc_ltte_hdr"),
                  f"P3 = {d['P3']:.1f} ± {er['P3']:.1f} d  ({d['P3_yr']:.3f} {tr('oc_years')})",
                  f"T3 (periastron) = {d['T3']:.1f} ± {er['T3']:.1f}",
                  f"e3 = {d['e3']:.3f} ± {sp.get('e3', float('nan')):.3f}",
                  f"ω3 = {d['w3_deg']:.1f}° ± {sp.get('w3', float('nan')):.1f}°",
                  f"K = a12·sin i3 / c = {d['K'] * 1440:.3f} ± {er['K'] * 1440:.3f} min",
                  f"{tr('oc_amp')} = {d['amp_oc'] * 1440:.3f} min",
                  f"a12·sin i3 = {d['a12sini_AU']:.3f} AU",
                  f"f(m3) = {d['f_m']:.5f} M☉",
                  tr("oc_m3min", m=d["m3_min"], m12=self.s_m12.value())]
        if fit.model.apsidal:
            sp = self._prop_err(fit)
            L += ["", tr("oc_aps_hdr"),
                  f"e = {d['e']:.4f} ± {sp.get('e', float('nan')):.4f}",
                  f"ω0 = {d['w0_deg']:.2f}° ± {sp.get('w0', float('nan')):.2f}°",
                  f"dω/dE = {d['wdot_deg_cyc']:.5f} ± {np.degrees(er['wdot']):.5f} °/{tr('oc_cycle')}",
                  f"Pa = {d['Pa']:.8f} d",
                  f"U = {d['U_yr']:.1f} {tr('oc_years')}"]
        L += ["", f"N = {fit.n}   rms = {fit.rms * 1440:.3f} min   χ²_red = {fit.chi2_red:.2f}",
              f"BIC = {fit.bic:.1f}   AICc = {fit.aicc:.1f}"]
        if not fit.sigma_known:
            L.append(tr("oc_nosig"))
        elif fit.chi2_red > 1.0:
            L.append(tr("oc_err_scaled", x=float(np.sqrt(fit.chi2_red))))
        auto = [m for m in self.mins if m.auto]
        if auto:
            L.append(tr("oc_auto_excl", n=len(auto),
                        lst=", ".join(f"{m.time:.4f} {m.kind}" for m in auto[:6]) + (" …" if len(auto) > 6 else "")))
        if "few" in fit.notes:
            L.append(tr("oc_few"))
        if "p3_long" in fit.notes:
            L.append(tr("oc_p3long"))
        if "e3_edge" in fit.notes:
            L.append(tr("oc_e3edge"))
        L += self._stab_lines()
        if getattr(self, "boot", None) is not None and len(self.boot) == len(fit.names):
            L += ["", tr("oc_boot_hdr")] + [f"  {k}: {v:.3g}" for k, v in zip(fit.names, self.boot)]
        self.txt.setPlainText("\n".join(L))

    _STAB_FMT = {"P": ("P [d]", 1.0, "{:.8f}"), "dPdt_d_per_yr": ("dP/dt [s/r]", 86400.0, "{:.4f}"),
                 "P3_yr": ("P3 [r]", 1.0, "{:.3f}"), "e3": ("e3", 1.0, "{:.3f}"),
                 "amp_oc": ("A_LTTE [min]", 1440.0, "{:.3f}"), "e": ("e", 1.0, "{:.4f}"),
                 "w0_deg": ("ω0 [°]", 1.0, "{:.2f}"), "wdot_deg_cyc": ("dω/dE [°/c]", 1.0, "{:.5f}"),
                 "U_yr": ("U [r]", 1.0, "{:.1f}")}

    def _stab_lines(self):
        st = self.stab
        if not st or not st.get("zmax"):
            return []
        L = ["", tr("oc_stab_hdr", n=len(st["groups"]))]
        for k in st["keys"]:
            if k not in st["jack"]:
                continue
            lab, sc, fmt = self._STAB_FMT.get(k, (k, 1.0, "{:.4g}"))
            vals = [d[k] * sc for d in st["per"] if d is not None and np.isfinite(d[k])]
            fe = st["formal"].get(k, float("nan")) * sc
            L.append(f"  {lab:<13s} {fmt.format(st['full'][k] * sc)} ± {fmt.format(fe)}   "
                     f"{tr('oc_stab_range')} {fmt.format(min(vals))} … {fmt.format(max(vals))}   "
                     f"z_max {st['zmax'].get(k, float('nan')):.1f}" + ("  ⚠" if k in st["unstable"] else ""))
        # skupina s najväčším vplyvom (najväčšie z) na hlavnú odvodenú veličinu
        main = next((k for k in ("U_yr", "P3_yr", "e", "dPdt_d_per_yr") if k in st["zmax"]), None)
        if main:
            zs = [z[main] if z is not None and np.isfinite(z.get(main, np.nan)) else -1 for z in st["z"]]
            g = int(np.argmax(zs)); a, b, n = st["groups"][g]
            L.append(tr("oc_stab_most", a=a, b=b, n=n, z=zs[g]))
        L.append(tr("oc_stab_bad", k=", ".join(self._STAB_FMT.get(k, (k,))[0] for k in st["unstable"]))
                 if st["unstable"] else tr("oc_stab_ok"))
        return L

    def _prop_err(self, fit):
        """Chyby e, ω z kovariancie √e·cos ω, √e·sin ω (Monte Carlo z diag. chýb)."""
        rng = np.random.default_rng(0); out = {}
        d = fit.p(); er = dict(zip(fit.names, fit.errors))
        for a, b, ke, kw in (("sqe3cos", "sqe3sin", "e3", "w3"), ("sqecos", "sqesin", "e", "w0")):
            if a in d:
                x = rng.normal(d[a], er[a] if np.isfinite(er[a]) else 0, 4000)
                y = rng.normal(d[b], er[b] if np.isfinite(er[b]) else 0, 4000)
                out[ke] = float(np.std(x * x + y * y))
                w = np.degrees(np.arctan2(y, x)); w0 = np.degrees(np.arctan2(d[b], d[a]))
                out[kw] = float(np.std((w - w0 + 180) % 360 - 180))
        return out

    def _model_name(self, m):
        parts = [tr("oc_lin")]
        if m.quad:
            parts.append(tr("oc_quad"))
        if m.ltte:
            parts.append("LTTE")
        if m.apsidal:
            parts.append(tr("oc_aps"))
        return " + ".join(parts)

    # ------------------------------------------------------------ detail zákrytu
    def _oc_clicked(self, ev):
        """Klik na bod O−C → vyberie riadok tabuľky a ukáže dáta okolo minima; dvojklik zapne/vypne minimum."""
        vb = self.pl.getPlotItem().getViewBox()
        P = self.s_p.value()
        if not self.mins or P <= 0 or not vb.sceneBoundingRect().contains(ev.scenePos()):
            return
        pt = vb.mapSceneToView(ev.scenePos())
        _n, E, d = oc.oc_values(self.mins, self.s_t0.value(), P, self.s_ph.value())
        (x0, x1), (y0, y1) = vb.viewRange()
        dist = np.hypot((E - pt.x()) / max(x1 - x0, 1e-12), (d * 1440 - pt.y()) / max(y1 - y0, 1e-12))
        r = int(np.argmin(dist))
        if dist[r] > 0.04:
            return
        if ev.double():
            self.mins[r].use = not self.mins[r].use; self.mins[r].auto = False
            self._store(); self.refresh()
        self.table.selectRow(r)
        it = self.table.item(r, 0)
        if it is not None:
            self.table.scrollToItem(it)
        self._show_detail(r)
        self.select_in_data(r)

    def _show_detail(self, r):
        """Dáta okolo vybraného minima + model zákrytu posunutý na nameraný čas (kontrola kvality minima)."""
        if not (0 <= r < len(self.mins)):
            return
        m = self.mins[r]
        P = self.s_p.value()
        _n, _E, d = oc.oc_values([m], self.s_t0.value(), P, self.s_ph.value())
        pl = self.pl_det
        pl.clear()
        pl.setTitle(f"{m.kind}  {m.time:.5f}   O−C {d[0] * 1440:+.2f} min   {m.source}"
                    + ("" if m.use else "   (" + tr("oc_excluded") + ")"))
        t, y, _e, _g = self.mw.project.combined()
        fr = getattr(self.mw.ebtab, "fr", None) or getattr(self.mw, "eb_fit", None)
        half = 0.04 * P
        if fr is not None:
            try:
                sm = fr.summary()
                half = max((sm["dur1_h"] if m.kind == "p" else sm["dur2_h"]) / 48.0, 0.005 * P)
            except Exception:
                pass
        w = 1.6 * half
        sel = np.abs(t - m.time) < w
        if sel.sum() < 3:
            pl.setTitle(pl.getPlotItem().titleLabel.text + "  –  " + tr("oc_det_nodata"))
            return
        tt, yy = t[sel], y[sel]
        pl.points((tt - m.time) * 1440, yy, color="#4FC3F7" if m.kind == "p" else "#FF8A65", size=4)
        if fr is not None and abs(fr.period - P) < 1e-3 * P:
            ph0 = fr.p("phII") if m.kind == "s" else 0.0
            tc = fr.t0 + fr.period * (np.round((m.time - fr.t0) / fr.period - ph0) + ph0)
            shift = m.time - tc
            mod = fr.model(tt - shift)
            off = float(np.median(yy - mod))
            tm = np.linspace(m.time - w, m.time + w, 400)
            pl.line((tm - m.time) * 1440, fr.model(tm - shift) + off, color="#FFFFFF", width=2, clear=False)
        pl.addItem(pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#FFEB3B", style=Qt.DashLine)))
        mag = bool(self.mw.project.datasets) and self.mw.project.datasets[0].value_kind == "mag"
        pl.getPlotItem().invertY(mag)
        pl.setLabel("left", "mag" if mag else tr("flux"))

    # ------------------------------------------------------------ fit
    def _check(self):
        if sum(m.use for m in self.mins) < 3 and getattr(self.mw.ebtab, "minima", None):
            # tabuľka je prázdna, ale model zákrytov už má časy miním → prevezmi ich automaticky
            self.add_minima(self.mw.ebtab.minima, self.mw.ebtab.fr, "model")
            self.mw.statusBar().showMessage(tr("oc_auto_added", n=len(self.mw.ebtab.minima)), 8000)
        if sum(m.use for m in self.mins) < 3:
            self.mw._err(tr("oc_need3")); return False
        if self._align_t0():
            self._store(); self.refresh()
        if self.cb_avg.isChecked():
            if self.cb_a.isChecked():
                self.mw._err(tr("oc_avg_no_aps")); return False
            if len(self._fit_mins()) < 3:
                self.mw._err(tr("oc_avg_need")); return False
            return True
        if self.cb_a.isChecked() and not any(m.kind == "s" and m.use for m in self.mins):
            self.mw._err(tr("oc_need_s")); return False
        return True

    def run_fit(self):
        if not self._check():
            return
        clean = self._prep_clean()
        mins = self._fit_mins()
        T0, P, ph, model = self.s_t0.value(), self.s_p.value(), self.s_ph.value(), self._model()
        self._m12 = self.s_m12.value()

        def job(cb):
            if clean:
                f, ex = oc.fit_clean(mins, T0, P, model, ph)
            else:
                f, ex = oc.fit(mins, T0, P, model, ph), []
            for j in ex:
                mins[j].use = False
            cb(0.7)
            st = self._stab_job(mins, T0, P, model, f, ph)
            return f, ex, st
        self.mw.start_job(job, self._fit_done, tr("oc_fit"))

    def _prep_clean(self):
        """Pri automatickom vyraďovaní sa predtým automaticky vyradené minimá vrátia – rozhodne sa znova."""
        clean = self.cb_clean.isChecked() and not self.cb_avg.isChecked()
        for m in self.mins:
            if m.auto:
                m.auto = False
                if clean:
                    m.use = True
        return clean

    def _stab_job(self, mins, T0, P, model, f, ph):
        try:
            return oc.stability(mins, T0, P, model, f, ph, m12=self._m12)
        except Exception:
            return None

    def _apply_excl(self, ex):
        """Vyradené odľahlé minimá: use=False, auto=True (sivé, 'auto'); uloží sa bez zrušenia fitu."""
        self.excl = list(ex)
        for j in ex:
            self.mins[j].use = False; self.mins[j].auto = True
        a = self.mw.project.analysis
        a.minima = [m.as_dict() for m in self.mins]
        self.mw.project.modified = True; self.mw._update_title()

    def _fit_done(self, res):
        fit, ex, st = res
        self._apply_excl(ex)
        self.fit = fit; self.boot = None; self.mw.oc_last_fit = fit; self.stab = st
        self.refresh(); self.show_fit()

    def compare(self, then=None):
        if self.cb_avg.isChecked() and self.cb_a.isChecked():
            self.cb_a.setChecked(False)          # porovnanie si modely vyberá samo; apsidy z priemeru nejdú
        if not self._check():
            return False
        orig = [oc.MinTime(m.time, m.sigma, m.kind, m.source, m.use, method=m.method) for m in self.mins]
        mins = self._fit_mins()
        T0, P, ph, inc = self.s_t0.value(), self.s_p.value(), self.s_ph.value(), self.s_inc.value()
        has_s = any(m.kind == "s" and m.use for m in mins)
        # LTTE (5 parametrov navyše) z menej než 4 skupín miním nie je podložené – fit len vyplní medzery
        self._ngroups = oc.n_groups(mins)
        ltte_ok = self._ngroups >= 4
        # kvadratický člen z 2 skupín určujú len sklony vnútri skupín (škvrny) → aspoň 3 skupiny
        combos = [oc.OCModel()] + ([oc.OCModel(quad=True)] if self._ngroups >= 3 else [])
        if ltte_ok:
            combos += [oc.OCModel(ltte=True), oc.OCModel(quad=True, ltte=True)]
        vt = (self.mw.star_var_type() or "").upper()
        # kontaktné/blízke páry: kruhová dráha (slapová cirkularizácia; pri P < 1 d prakticky vždy) –
        # aj keď typ z katalógu chýba (napr. VSX nedostupný)
        self._circular = vt.startswith(("EW", "EB", "ELL", "EC")) or 0 < P < 1.0
        if has_s and not self._circular and not self.cb_avg.isChecked():
            combos += [oc.OCModel(apsidal=True, incl=inc)] + ([oc.OCModel(apsidal=True, ltte=True, incl=inc)] if ltte_ok else [])
        self._spot = oc.spot_signature(orig, T0, P, ph)
        self._avg_used = self.cb_avg.isChecked()

        clean = self._prep_clean()
        if clean:
            mins = self._fit_mins()
        self._m12 = self.s_m12.value()

        def fit_all(ms, lo, hi):
            out = []
            for i, m in enumerate(combos):
                try:
                    out.append(oc.fit(ms, T0, P, m, ph))
                except Exception:
                    pass
                cb_[0](lo + (hi - lo) * (i + 1) / len(combos))
            return out
        cb_ = [None]

        def job(cb):
            cb_[0] = cb
            fits = fit_all(mins, 0.0, 0.45 if clean else 0.85)
            ex = []
            if clean and fits:
                best = _rank(fits)[0]
                try:
                    _f, ex = oc.fit_clean(mins, T0, P, best.model, ph)
                except Exception:
                    ex = []
                if ex:
                    for j in ex:
                        mins[j].use = False
                    fits = fit_all(mins, 0.5, 0.85) or fits
            st = self._stab_job(mins, T0, P, _rank(fits)[0].model, _rank(fits)[0], ph) if fits else None
            return fits, ex, st

        def done(res):
            self._compare_done(res)
            if then:
                then()
        self.mw.start_job(job, done, tr("oc_compare"))
        return True

    def _compare_done(self, res):
        fits, ex, st = res
        if not fits:
            return
        self._apply_excl(ex)
        infl = _rank(fits)
        infl = getattr(fits[0], "infl", 1.0)
        b0 = fits[0].bic_adj
        L = [tr("oc_cmp_hdr"), ""]
        for f in fits:
            L.append(f"{self._model_name(f.model):<52s} k={len(f.names):2d}  ΔBIC={f.bic_adj - b0:8.1f}  "
                     f"rms={f.rms * 1440:.3f} min  χ²r={f.chi2_red:.2f}")
        L += ["", tr("oc_cmp_note")]
        if infl > 2.0:
            L.append(tr("oc_cmp_infl", x=infl))
        if getattr(self, "_circular", False):
            L.append(tr("oc_cmp_circ"))
        r, npair = getattr(self, "_spot", (float("nan"), 0))
        if np.isfinite(r):
            L.append(tr("oc_spot_anti" if r < -0.4 else "oc_spot_ok", r=r, n=npair))
        best = fits[0]
        if getattr(self, "_ngroups", 99) < 4:
            L.append(tr("oc_ltte_sparse", n=self._ngroups))
        if getattr(self, "_avg_used", False):
            L.append(tr("oc_avg_note", n=fits[0].n))
        elif (best.model.ltte or best.model.apsidal) and np.isfinite(r) and r < -0.4:
            L.append(tr("oc_spot_warn"))
        self.fit = fits[0]; self.boot = None; self.mw.oc_last_fit = fits[0]; self.stab = st
        m = fits[0].model
        self.cb_q.setChecked(m.quad); self.cb_l.setChecked(m.ltte); self.cb_a.setChecked(m.apsidal)
        self.refresh(); self.show_fit()
        self.txt.setPlainText("\n".join(L) + "\n\n" + self.txt.toPlainText())

    def run_boot(self):
        if self.fit is None:
            self.mw._err(tr("eb_need_fit")); return
        n, ok = QInputDialog.getInt(self, tr("oc_boot"), tr("oc_boot_n"), 100, 20, 2000, 20)
        if not ok:
            return
        mins = self._fit_mins()
        T0, P, ph, fit = self.s_t0.value(), self.s_p.value(), self.s_ph.value(), self.fit
        self.mw.start_job(lambda cb: oc.bootstrap(mins, T0, P, fit.model, fit, ph, n, cb=cb),
                          self._boot_done, tr("oc_boot"))

    def _boot_done(self, b):
        self.boot = b
        self.show_fit()

    def use_ephemeris(self):
        if self.fit is None:
            self.mw._err(tr("eb_need_fit")); return
        d = self.fit.p()
        self.mw.set_period(d["P"]); self.mw.set_t0(d["T0"])
        self.mw.show_tab("phase")

    def export(self):
        if not self.mins:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("oc_export"), "o-c.txt", "Text (*.txt *.csv)")
        if not fn:
            return
        T0, P, ph = self.s_t0.value(), self.s_p.value(), self.s_ph.value()
        n, E, d = oc.oc_values(self.mins, T0, P, ph)
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(f"# ephemeris T0={T0:.6f} P={P:.9f}  ({self.mw._ts_label()})\n")
            fh.write("# T_min\tsigma[d]\ttype\tE\tO-C[d]\tused\tsource\n")
            for m, e, o in zip(self.mins, E, d):
                fh.write(f"{m.time:.6f}\t{m.sigma:.6f}\t{m.kind}\t{e:.1f}\t{o:+.6f}\t{int(m.use)}\t{m.source}\n")
            if self.fit is not None:
                fh.write("\n# " + self.txt.toPlainText().replace("\n", "\n# ") + "\n")
