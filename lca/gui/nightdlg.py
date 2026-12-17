"""Minimá z nocí (pozemné pozorovania): nájde minimá v každej noci zahrnutých sád, vyradí neúplné,
zmeria čas piatimi metódami s bootstrapom a výsledky pridá do O−C alebo exportuje."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QSplitter,
                               QTableWidgetItem, QVBoxLayout)

from ..core import minimum as MN
from ..core import oc
from ..i18n import tr
from .plots import SimplePlot
from .tabs import _table

_COL = {"kvw": "#4FC3F7", "bis": "#AED581", "poly": "#FFB74D", "mik": "#BA68C8", "tmpl": "#F06292"}


class NightMinimaDialog(QDialog):
    def __init__(self, octab):
        super().__init__(octab)
        self.oct = octab; self.mw = octab.mw
        self.setWindowTitle(tr("nm_title")); self.resize(1250, 760)
        self.rows = []                     # (dataset, NightMinimum)
        v = QVBoxLayout(self)
        self.lbl = QLabel(tr("nm_help")); self.lbl.setWordWrap(True); v.addWidget(self.lbl)
        sp = QSplitter(Qt.Horizontal); v.addWidget(sp, 1)
        self.table = _table(["#", tr("nm_set"), "T min", "σ [min]", "p/s", "O−C [min]", "N", tr("nm_depth"),
                             tr("nm_spread"), tr("nm_status")])
        self.table.setSelectionMode(self.table.SelectionMode.ExtendedSelection)
        self.table.cellClicked.connect(lambda r, c: self._show(r))
        sp.addWidget(self.table)
        right = QSplitter(Qt.Vertical); sp.addWidget(right)
        self.pl = SimplePlot(); self.pl.setLabel("bottom", tr("oc_det_x")); right.addWidget(self.pl)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True)
        self.txt.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont)); right.addWidget(self.txt)
        right.setSizes([480, 220]); sp.setSizes([620, 620])
        h = QHBoxLayout(); v.addLayout(h)
        for key, fn in (("nm_run", self.run), ("nm_add", self.add_selected), ("nm_add_all", self.add_all),
                        ("nm_export", self.export)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); h.addWidget(b)
        h.addStretch(1)
        b = QPushButton(tr("close")); b.clicked.connect(self.accept); h.addWidget(b)

    # ------------------------------------------------------------ výpočet
    def _eph(self):
        o = self.oct
        P, T0, ph = o.s_p.value(), o.s_t0.value(), o.s_ph.value()
        if not (P > 0 and abs(T0) > 1):
            return None, None, 0.5
        return P, T0, ph

    def run(self):
        mw = self.mw
        sets = [(i, d) for i, d in enumerate(mw.project.datasets) if d.include and d.n_active > 5]
        if not sets:
            mw._err(tr("nm_nodata")); return
        P, T0, ph = self._eph()
        fr = getattr(mw, "eb_fit", None) or getattr(mw.ebtab, "fr", None)
        if fr is not None and P and abs(fr.period - P) > 1e-3 * P:
            fr = None
        kind = mw.project.value_kind()
        data = []
        for i, d in sets:
            m = d.active
            e = d.e[m] if d.e is not None else None
            data.append((d.name, d.t_eff[m], d.y_eff[m], e, d.value_kind))   # mag / tok po sadách

        def job(cb):
            out = []
            for k, (name, t, y, e, vk) in enumerate(data):
                # šablóna z modelu zákrytov len pre sady v tých istých jednotkách ako model
                for nm in MN.night_minima(t, y, e, vk, fr if vk == kind else None, P, T0, ph):
                    out.append((name, nm))
                cb((k + 1) / len(data))
            return out
        self._data = {name: (t, y, e) for name, t, y, e, _vk in data}
        self._kinds = {name: vk for name, _t, _y, _e, vk in data}
        self._fr = fr; self._kind = kind
        mw.start_job(job, self._done, tr("nm_title"))

    def _done(self, rows):
        self.rows = rows
        P, T0, ph = self._eph()
        self.table.setRowCount(len(rows))
        for r, (name, nm) in enumerate(rows):
            ocm = ""
            if P and np.isfinite(nm.time):
                _n, _E, d = oc.oc_values([oc.MinTime(nm.time, 0, nm.kind or "p")], T0, P, ph)
                ocm = f"{d[0] * 1440:+.2f}"
            ts = [x.time for x in nm.results.values() if x.ok]
            spread = f"{(max(ts) - min(ts)) * 1440:.2f}" if len(ts) >= 2 else ""
            st = tr("nm_ok") if nm.complete else tr("nm_" + (nm.note or "partial"))
            if nm.complete and "trend" in nm.note:
                st += ", " + tr("nm_trend")
            if nm.complete and self._doubtful(nm):
                st += ", " + tr("nm_doubt")
            vals = (str(r + 1), name, f"{nm.time:.5f}" if nm.complete else f"~{nm.t_guess:.4f}",
                    f"{nm.sigma * 1440:.2f}" if nm.complete else "", nm.kind, ocm, str(nm.n),
                    f"{nm.depth:.3f}", spread, st)
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if not nm.complete:
                    it.setForeground(Qt.gray)
                self.table.setItem(r, c, it)
        n_ok = sum(nm.complete for _, nm in rows)
        self.lbl.setText(tr("nm_found", n=len(rows), ok=n_ok))
        if rows:
            self.table.selectRow(0); self._show(0)

    @staticmethod
    def _doubtful(nm):
        """Metódy sa nezhodujú (rozptyl > 3σ) alebo chyba > 5 % trvania okna → minimum je pochybné."""
        ts = [x.time for x in nm.results.values() if x.ok]
        if len(ts) < 2 or not np.isfinite(nm.sigma):
            return True
        return (max(ts) - min(ts)) > 6 * nm.sigma or nm.sigma > 0.05 * (nm.hi - nm.lo)

    # ------------------------------------------------------------ zobrazenie
    def _show(self, r):
        if not (0 <= r < len(self.rows)):
            return
        name, nm = self.rows[r]
        t, y, e = self._data[name]
        kind = getattr(self, "_kinds", {}).get(name, self._kind)
        c = nm.time if np.isfinite(nm.time) else nm.t_guess
        hw = max(0.5 * (nm.hi - nm.lo), 0.01)
        m = np.abs(t - c) < 2.2 * hw
        pl = self.pl; pl.clear()
        pl.points((t[m] - c) * 1440, y[m], color="#90A4AE", size=4)
        pl.getPlotItem().invertY(kind == "mag")
        pl.addItem(pg.LinearRegionItem(values=((nm.lo - c) * 1440, (nm.hi - c) * 1440), movable=False,
                                       brush=pg.mkBrush(255, 255, 255, 18)))
        L = [f"{name}   {tr('nm_status')}: " + (tr("nm_ok") if nm.complete else tr("nm_" + (nm.note or "partial")))]
        if nm.complete:
            for k, x in nm.results.items():
                if x.ok:
                    pl.addItem(pg.InfiniteLine(pos=(x.time - c) * 1440, angle=90, pen=pg.mkPen(_COL.get(k, "#fff"))))
                L.append(f"  {k:<5s} " + (f"{x.time:.6f}  {(x.time - c) * 1440:+6.2f} min  σ {x.sigma * 1440:5.2f} min  {x.note}"
                                          if x.ok else f"–  {x.note}"))
            pl.addItem(pg.InfiniteLine(pos=0.0, angle=90, pen=pg.mkPen("#FFEB3B", width=2)))
            # Mikulášekov profil pre názornosť
            try:
                mm = (t >= c - 1.6 * hw) & (t <= c + 1.6 * hw)
                f = y[mm] if kind == "mag" else -y[mm]
                T, _s, p = MN.mik_fit(t[mm], f, None if e is None else e[mm], nm.t_guess)
                if p is not None:
                    tm = np.linspace(t[mm].min(), t[mm].max(), 400)
                    from ..core.ebmodel import psi_mik
                    yy = p[1] + p[2] * psi_mik(tm - p[0], p[3], p[4], p[5]) + (p[6] * (tm - t[mm].mean()) if len(p) > 6 else 0)
                    pl.line((tm - c) * 1440, yy if kind == "mag" else -yy, color="#BA68C8", width=2, clear=False)
            except Exception:  # noqa: BLE001
                pass
            L += ["", f"T = {nm.time:.6f} ± {nm.sigma:.6f} d  (± {nm.sigma * 1440:.2f} min)",
                  tr("nm_err", st=nm.sigma_stat * 1440, sy=nm.sigma_sys * 1440, b=nm.beta)]
            if np.isfinite(nm.trend_shift):
                L.append(tr("nm_trend_txt", d=nm.trend_shift * 1440))
            if self._doubtful(nm):
                L.append(tr("nm_doubt_txt"))
        else:
            L.append(tr("nm_incomplete_txt"))
        self.txt.setPlainText("\n".join(L))

    # ------------------------------------------------------------ výstupy
    def _sel(self):
        return sorted({i.row() for i in self.table.selectedIndexes()})

    def _add(self, rows):
        ms = []
        for r in rows:
            name, nm = self.rows[r]
            if nm.complete and np.isfinite(nm.time):
                ms.append(oc.MinTime(nm.time, nm.sigma, nm.kind or "p", f"noc:{name}", method=MN.method_label(nm)))
        if not ms:
            return
        self.oct._add_parsed(ms)
        if any(not m.kind for m in ms) or not self._eph()[0]:
            pass
        self.mw.statusBar().showMessage(tr("oc_added", n=len(ms)), 6000)

    def add_selected(self):
        self._add(self._sel())

    def add_all(self):
        self._add([r for r, (_n, nm) in enumerate(self.rows) if nm.complete and not self._doubtful(nm)])

    def export(self):
        if not self.rows:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("nm_export"), "minima_noc.txt", "Text (*.txt)")
        if not fn:
            return
        ts = self.mw._ts_label()
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(f"# Times of minima from single nights ({ts}); sigma = bootstrap (x beta x {MN.CAL}) + method scatter\n")
            fh.write("# T_min\tsigma[d]\ttype\tN\tdepth\t" + "\t".join(MN.METHODS) + "\tstatus\tset\n")
            for name, nm in self.rows:
                if not nm.complete:
                    continue
                meth = "\t".join(f"{nm.results[k].time:.6f}" if k in nm.results and nm.results[k].ok else "-"
                                 for k in MN.METHODS)
                st = ("doubtful" if self._doubtful(nm) else "ok") + (" trend" if "trend" in nm.note else "")
                fh.write(f"{nm.time:.6f}\t{nm.sigma:.6f}\t{nm.kind or '-'}\t{nm.n}\t{nm.depth:.4f}\t{meth}\t{st}\t{name}\n")


class BatchNightDialog(NightMinimaDialog):
    """Minimá zo všetkých kriviek v priečinku (napr. výstup VYVAR – celé pole hviezd z jednej noci) naraz,
    voliteľne s O−C voči efemeríde z VSX. Bez zakladania hviezd a efemeríd ako v STEP."""

    def __init__(self, mw):
        QDialog.__init__(self, mw)
        self.mw = mw; self.oct = getattr(mw, "octab", None)
        self.setWindowTitle(tr("bm_title")); self.resize(1350, 780)
        self.rows = []; self.items = []; self._data = {}; self._kinds = {}; self._kind = "mag"
        v = QVBoxLayout(self)
        self.lbl = QLabel(tr("bm_help")); self.lbl.setWordWrap(True); v.addWidget(self.lbl)
        sp = QSplitter(Qt.Horizontal); v.addWidget(sp, 1)
        self.table = _table(["#", tr("bm_star"), tr("bm_type"), "T min", "σ [min]", "p/s", "O−C VSX [min]", "E", "N",
                             tr("nm_depth"), tr("nm_spread"), tr("nm_status")])
        self.table.setSelectionMode(self.table.SelectionMode.ExtendedSelection)
        self.table.cellClicked.connect(lambda r, c: self._show(r))
        sp.addWidget(self.table)
        right = QSplitter(Qt.Vertical); sp.addWidget(right)
        self.pl = SimplePlot(); self.pl.setLabel("bottom", tr("oc_det_x")); right.addWidget(self.pl)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True)
        self.txt.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont)); right.addWidget(self.txt)
        right.setSizes([480, 220]); sp.setSizes([720, 620])
        h = QHBoxLayout(); v.addLayout(h)
        from PySide6.QtWidgets import QCheckBox
        self.cb_vsx = QCheckBox(tr("bm_vsx")); self.cb_vsx.setChecked(True); h.addWidget(self.cb_vsx)
        for key, fn in (("bm_folder", self.run), ("nm_add", self.add_selected), ("nm_export", self.export)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); h.addWidget(b)
        h.addStretch(1)
        b = QPushButton(tr("close")); b.clicked.connect(self.accept); h.addWidget(b)

    def _eph(self):
        return None, None, 0.5

    def run(self):
        import glob
        import os
        folder = QFileDialog.getExistingDirectory(self, tr("bm_folder"), self.mw.settings.value("dir", ""))
        if not folder:
            return
        paths = sorted(p for ext in ("*.txt", "*.dat", "*.csv") for p in glob.glob(os.path.join(folder, ext)))
        if not paths:
            self.mw._err(tr("nm_nodata")); return
        use_vsx = self.cb_vsx.isChecked()

        def lookup(name):
            from ..core import catalogs
            r = catalogs.vsx(name)
            return r if r and "_error" not in r else None

        def job(cb):
            return MN.batch_files(paths, lookup if use_vsx else None, cb)
        self.mw.start_job(job, self._done_b, tr("bm_title"))

    def _done_b(self, items):
        self.items = items
        self.rows = [(it["star"], it["nm"]) for it in items]
        self.table.setRowCount(len(items))
        for r, it in enumerate(items):
            nm = it["nm"]
            if nm is None:
                vals = (str(r + 1), it["star"], it.get("type", ""), "", "", "", "", "", "", "", "",
                        it["error"] or tr("bm_nomin"))
                for c, val in enumerate(vals):
                    x = QTableWidgetItem(val); x.setForeground(Qt.gray); self.table.setItem(r, c, x)
                continue
            ts = [x.time for x in nm.results.values() if x.ok]
            spread = f"{(max(ts) - min(ts)) * 1440:.2f}" if len(ts) >= 2 else ""
            st = tr("nm_ok") if nm.complete else tr("nm_" + (nm.note or "partial"))
            if nm.complete and "trend" in nm.note:
                st += ", " + tr("nm_trend")
            if nm.complete and self._doubtful(nm):
                st += ", " + tr("nm_doubt")
            ocv = it.get("oc", float("nan"))
            vals = (str(r + 1), it["star"], it.get("type", ""),
                    f"{nm.time:.5f}" if nm.complete else f"~{nm.t_guess:.4f}",
                    f"{nm.sigma * 1440:.2f}" if nm.complete else "", it.get("kind", ""),
                    f"{ocv * 1440:+.1f}" if np.isfinite(ocv) else "",
                    f"{it['E']:g}" if np.isfinite(it.get("E", float("nan"))) else "", str(nm.n),
                    f"{nm.depth:.3f}", spread, st)
            for c, val in enumerate(vals):
                x = QTableWidgetItem(val)
                if not nm.complete:
                    x.setForeground(Qt.gray)
                self.table.setItem(r, c, x)
        n_ok = sum(1 for it in items if it["nm"] is not None and it["nm"].complete)
        self.lbl.setText(tr("bm_found", f=len({it['file'] for it in items}), ok=n_ok))
        if items:
            self.table.selectRow(0); self._show(0)

    def _show(self, r):
        if not (0 <= r < len(self.items)):
            return
        it = self.items[r]
        if it["nm"] is None or it["data"] is None:
            self.pl.clear(); self.txt.setPlainText(f"{it['star']}: {it['error'] or tr('bm_nomin')}"); return
        t, y, e, kind = it["data"]
        self._data = {it["star"]: (t, y, e)}; self._kinds = {}; self._kind = kind
        NightMinimaDialog._show(self, r)
        extra = [f"{tr('bm_file')}: {it['file']}", f"{tr('bm_ts')}: {it.get('ts', '')}"]
        if it.get("P"):
            extra.append(f"VSX: P = {it['P']}  T0 = {it.get('T0')}  →  {it.get('kind', '')}  E = {it.get('E')}  "
                         f"O−C = {it.get('oc', float('nan')) * 1440:+.2f} min")
            extra.append(tr("bm_vsx_note"))
        self.txt.appendPlainText("\n" + "\n".join(extra))

    def add_selected(self):
        if self.oct is None:
            return
        star = (self.mw.project.star.name or "").replace(" ", "").lower()
        rows = [r for r in self._sel() if self.items[r]["nm"] is not None]
        other = [r for r in rows if star and self.items[r]["star"].replace(" ", "").lower() != star]
        if other:
            self.mw._err(tr("bm_other_star", s=self.mw.project.star.name)); return
        self._add(rows)

    def export(self):
        if not self.items:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("nm_export"), "minima_pole.txt", "Text (*.txt)")
        if not fn:
            return
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(f"# Times of minima from single nights, whole folder; sigma = bootstrap (x beta x {MN.CAL}) + method scatter\n")
            fh.write("# star\ttype\tT_min\tsigma[d]\tp/s\tE\tO-C_VSX[d]\tN\tdepth\tstatus\ttime_system\tfile\n")
            for it in self.items:
                nm = it["nm"]
                if nm is None or not nm.complete:
                    continue
                st = ("doubtful" if self._doubtful(nm) else "ok") + (" trend" if "trend" in nm.note else "")
                ocv = it.get("oc", float("nan"))
                fh.write(f"{it['star']}\t{it.get('type', '')}\t{nm.time:.6f}\t{nm.sigma:.6f}\t{it.get('kind') or '-'}\t"
                         f"{it.get('E', float('nan')):g}\t{ocv:.6f}\t{nm.n}\t{nm.depth:.4f}\t{st}\t{it.get('ts', '')}\t{it['file']}\n")
