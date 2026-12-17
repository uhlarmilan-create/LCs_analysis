"""Pracovisko poľa / noci: karty všetkých hviezd z priečinka (napr. výstup VYVAR), minimá a O−C naraz,
sledovanie priečinka počas noci (nové alebo prepísané súbory sa spracujú automaticky)."""
from __future__ import annotations

import glob
import os
import time

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QFileSystemWatcher, QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from ..core import minimum as MN
from ..core import oc
from ..i18n import tr

EXTS = ("*.txt", "*.dat", "*.csv")
CARD_W = 310


def _files(folder):
    return sorted(p for ext in EXTS for p in glob.glob(os.path.join(folder, ext)))


def _stamp(p):
    try:
        st = os.stat(p)
        return (st.st_mtime, st.st_size)
    except OSError:
        return None


def _doubtful(nm):
    ts = [x.time for x in nm.results.values() if x.ok]
    if len(ts) < 2 or not np.isfinite(nm.sigma):
        return True
    return (max(ts) - min(ts)) > 6 * nm.sigma or nm.sigma > 0.05 * (nm.hi - nm.lo)


def status(items):
    """Stav hviezdy z jej položiek batch_files: 'error' | 'none' | 'partial' | 'doubt' | 'ok'."""
    if any(it.get("error") for it in items) and not any(it.get("nm") for it in items):
        return "error"
    nms = [it["nm"] for it in items if it.get("nm") is not None]
    if not nms:
        return "none"
    ok = [nm for nm in nms if nm.complete]
    if not ok:
        return "partial"
    return "doubt" if all(_doubtful(nm) for nm in ok) else "ok"


COLORS = {"ok": "#66BB6A", "doubt": "#FFB74D", "partial": "#FFB74D", "none": "#757575", "error": "#E57373"}
ORDER = {"ok": 0, "doubt": 1, "partial": 2, "none": 3, "error": 4}


class FieldState(QObject):
    """Stav pracoviska (prežije prestavbu UI pri zmene jazyka/projektu): priečinok, výsledky, sledovanie."""
    changed = Signal()

    def __init__(self, mw):
        super().__init__(mw)
        self.mw = mw
        self.folder = mw.settings.value("field_dir", "") or ""
        self.use_vsx = True
        self.stamps = {}            # cesta -> (mtime, size) spracovanej verzie
        self.items = {}             # cesta -> [položky batch_files]
        self.fresh = set()          # cesty spracované pri poslednom behu (odznak „nové“)
        self.last = None
        self.vsx_cache = {}
        self.watch = QFileSystemWatcher(self)
        self.watch.directoryChanged.connect(self._poke)
        self.watch.fileChanged.connect(self._poke)
        self.timer = QTimer(self); self.timer.setSingleShot(True); self.timer.setInterval(4000)
        self.timer.timeout.connect(self.scan)
        self.watching = False

    # ------------------------------------------------------------ sledovanie
    def set_folder(self, folder):
        if folder != self.folder:
            self.stamps.clear(); self.items.clear(); self.fresh.clear()
        self.folder = folder
        self.mw.settings.setValue("field_dir", folder)
        if self.watching:
            self.set_watching(True)

    def set_watching(self, on):
        self.watching = bool(on)
        if self.watch.directories():
            self.watch.removePaths(self.watch.directories())
        if self.watch.files():
            self.watch.removePaths(self.watch.files())
        if on and self.folder and os.path.isdir(self.folder):
            self.watch.addPath(self.folder)
            fs = _files(self.folder)
            if fs:
                self.watch.addPaths(fs)
            self._poke()

    def _poke(self, *_):
        """Zmena v priečinku – počká, kým VYVAR dopíše súbory (4 s bez ďalšej zmeny), potom spracuje."""
        self.timer.start()

    # ------------------------------------------------------------ spracovanie
    def todo(self):
        if not self.folder or not os.path.isdir(self.folder):
            return []
        out = []
        for p in _files(self.folder):
            s = _stamp(p)
            if s is not None and self.stamps.get(p) != s:
                out.append(p)
        return out

    def scan(self, force=False):
        if force:
            self.stamps.clear()
        paths = self.todo()
        gone = [p for p in self.items if not os.path.exists(p)]
        for p in gone:
            self.items.pop(p, None); self.stamps.pop(p, None)
        if not paths:
            if gone:
                self.changed.emit()
            return
        if self.mw.job is not None:               # beží iný výpočet – skúsiť neskôr
            self.timer.start(); return
        stamps = {p: _stamp(p) for p in paths}
        use_vsx = self.use_vsx
        cache = self.vsx_cache

        def lookup(name):
            if name not in cache:
                from ..core import catalogs
                try:
                    r = catalogs.vsx(name)
                except Exception:  # noqa: BLE001
                    r = None
                cache[name] = r if r and "_error" not in r else None
            return cache[name]

        def job(cb):
            return MN.batch_files(paths, lookup if use_vsx else None, cb)

        def done(items):
            by = {}
            for it in items:
                by.setdefault(it["file"], []).append(it)
            for p in paths:
                self.items[p] = by.get(p, [{"star": os.path.basename(p), "file": p, "nm": None, "error": "?",
                                            "data": None}])
                self.stamps[p] = stamps[p]
            self.fresh = set(paths); self.last = time.time()
            if self.watching:
                new = [p for p in _files(self.folder) if p not in self.watch.files()]
                if new:
                    self.watch.addPaths(new)
            self.changed.emit()
            if self.todo():                       # počas výpočtu pribudli ďalšie
                self.timer.start()
        self.mw.start_job(job, done, tr("fd_title"))

    def stars(self):
        """[(meno, súbor, položky, stav)] zoradené: s minimom → bez → chyby, potom podľa mena."""
        out = []
        for p, its in self.items.items():
            name = its[0].get("star") or os.path.basename(p)
            out.append((name, p, its, status(its)))
        out.sort(key=lambda r: (ORDER[r[3]], r[0].lower()))
        return out


class StarCard(QFrame):
    def __init__(self, tab, name, path, items, st, fresh):
        super().__init__()
        self.tab, self.name, self.path, self.items = tab, name, path, items
        self.setFrameShape(QFrame.StyledPanel)
        self.setFixedWidth(CARD_W)
        self.setStyleSheet(f"StarCard {{ border: 2px solid {COLORS[st]}; border-radius: 6px; }}")
        v = QVBoxLayout(self); v.setContentsMargins(6, 6, 6, 6); v.setSpacing(3)
        typ = next((it.get("type") for it in items if it.get("type")), "")
        head = QLabel(f"<b>{name}</b>" + (f"  <span style='color:#9e9e9e'>{typ}</span>" if typ else "") +
                      ("  <span style='color:#4FC3F7'>● " + tr("fd_new") + "</span>" if fresh else ""))
        v.addWidget(head)
        data = next((it["data"] for it in items if it.get("data") is not None), None)
        pl = pg.PlotWidget(); pl.setFixedHeight(130); pl.setMouseEnabled(False, False); pl.hideButtons()
        pl.setMenuEnabled(False); pl.getPlotItem().hideAxis("left"); pl.getPlotItem().hideAxis("bottom")
        if data is not None:
            t, y, _e, kind = data
            t0 = float(np.floor(t.min())) if len(t) else 0.0
            pl.plot((t - t0) * 24, y, pen=None, symbol="o", symbolSize=3, symbolPen=None,
                    symbolBrush=pg.mkBrush("#4FC3F7"))
            pl.getPlotItem().invertY(kind == "mag")
            for it in items:
                nm = it.get("nm")
                if nm is not None:
                    tm = nm.time if nm.complete and np.isfinite(nm.time) else nm.t_guess
                    col = "#FFEB3B" if nm.complete else "#9E9E9E"
                    pl.addItem(pg.InfiniteLine(pos=(tm - t0) * 24, angle=90, pen=pg.mkPen(col, style=Qt.DashLine)))
        v.addWidget(pl)
        lines = []
        for it in items:
            nm = it.get("nm")
            if nm is None:
                if it.get("error"):
                    lines.append(f"<span style='color:#E57373'>{it['error'][:80]}</span>")
                continue
            if nm.complete:
                s = f"{it.get('kind') or nm.kind or 'min'}: <b>{nm.time:.5f}</b> ± {nm.sigma * 1440:.2f} min"
                ocv = it.get("oc", float("nan"))
                if ocv is not None and np.isfinite(ocv):
                    s += f"  O−C {ocv * 1440:+.1f} min"
                if _doubtful(nm):
                    s += f"  <span style='color:#FFB74D'>({tr('nm_doubt')})</span>"
            else:
                s = f"<span style='color:#9e9e9e'>~{nm.t_guess:.4f} ({tr('nm_' + (nm.note or 'partial'))})</span>"
            lines.append(s)
        if not lines:
            lines.append(f"<span style='color:#9e9e9e'>{tr('bm_nomin')}</span>")
        n = len(data[0]) if data is not None else 0
        info = QLabel("<br>".join(lines) + f"<br><span style='color:#9e9e9e'>N = {n}</span>")
        info.setWordWrap(True); info.setTextFormat(Qt.RichText); v.addWidget(info)
        h = QHBoxLayout()
        for key, fn in (("fd_open", self.open), ("fd_to_oc", self.to_oc)):
            b = QPushButton(tr(key)); b.setToolTip(tr(key + "_tip")); b.clicked.connect(fn); h.addWidget(b)
        v.addLayout(h)

    def open(self):
        self.tab.open_star(self.name, self.path, self.items)

    def to_oc(self):
        self.tab.to_oc(self.name, self.items)


class FieldTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.st = mw.field
        v = QVBoxLayout(self)
        h = QHBoxLayout()
        self.e_dir = QLineEdit(self.st.folder); self.e_dir.setPlaceholderText(tr("fd_dir_ph"))
        self.e_dir.editingFinished.connect(lambda: self.st.set_folder(self.e_dir.text().strip()))
        h.addWidget(QLabel(tr("fd_dir"))); h.addWidget(self.e_dir, 1)
        b = QPushButton(tr("fd_browse")); b.clicked.connect(self.browse); h.addWidget(b)
        b = QPushButton(tr("fd_run")); b.setToolTip(tr("fd_run_tip")); b.clicked.connect(lambda: self.run(True)); h.addWidget(b)
        v.addLayout(h)
        h = QHBoxLayout()
        self.cb_watch = QCheckBox(tr("fd_watch")); self.cb_watch.setToolTip(tr("fd_watch_tip"))
        self.cb_watch.setChecked(self.st.watching); self.cb_watch.toggled.connect(self.st.set_watching)
        h.addWidget(self.cb_watch)
        self.cb_vsx = QCheckBox(tr("bm_vsx")); self.cb_vsx.setChecked(self.st.use_vsx)
        self.cb_vsx.toggled.connect(lambda on: setattr(self.st, "use_vsx", on)); h.addWidget(self.cb_vsx)
        h.addWidget(QLabel(tr("fd_show")))
        self.c_filter = QComboBox()
        for key in ("fd_f_all", "fd_f_min", "fd_f_nomin", "fd_f_err"):
            self.c_filter.addItem(tr(key), key)
        self.c_filter.currentIndexChanged.connect(lambda *_: self.refresh()); h.addWidget(self.c_filter)
        self.e_find = QLineEdit(); self.e_find.setPlaceholderText(tr("fd_find")); self.e_find.setMaximumWidth(180)
        self.e_find.textChanged.connect(lambda *_: self.refresh()); h.addWidget(self.e_find)
        h.addStretch(1)
        b = QPushButton(tr("nm_export")); b.clicked.connect(self.export); h.addWidget(b)
        v.addLayout(h)
        self.lbl = QLabel(tr("fd_help")); self.lbl.setWordWrap(True); v.addWidget(self.lbl)
        self.area = QScrollArea(); self.area.setWidgetResizable(True)
        self.inner = QWidget(); self.grid = QGridLayout(self.inner); self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.area.setWidget(self.inner); v.addWidget(self.area, 1)
        self._cols = 0
        self.st.changed.connect(self.refresh)
        self.refresh()

    def browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("fd_dir"), self.st.folder or self.mw.settings.value("dir", ""))
        if d:
            self.e_dir.setText(d); self.st.set_folder(d); self.run(False)

    def run(self, force=False):
        self.st.set_folder(self.e_dir.text().strip())
        if not self.st.folder or not os.path.isdir(self.st.folder):
            self.mw._err(tr("fd_nodir")); return
        if not _files(self.st.folder):
            self.mw._err(tr("nm_nodata")); return
        self.st.scan(force)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        cols = max(1, (self.area.viewport().width() - 10) // (CARD_W + 10))
        if cols != self._cols:
            self.refresh()

    def _visible(self):
        key = self.c_filter.currentData(); q = self.e_find.text().strip().lower().replace(" ", "")
        out = []
        for name, p, its, st in self.st.stars():
            if q and q not in name.lower().replace(" ", ""):
                continue
            if key == "fd_f_min" and st not in ("ok", "doubt"):
                continue
            if key == "fd_f_nomin" and st not in ("none", "partial"):
                continue
            if key == "fd_f_err" and st != "error":
                continue
            out.append((name, p, its, st))
        return out

    def refresh(self):
        while self.grid.count():
            w = self.grid.takeAt(0).widget()
            if w is not None:
                w.deleteLater()
        self._cols = max(1, (self.area.viewport().width() - 10) // (CARD_W + 10))
        rows = self._visible()
        for k, (name, p, its, st) in enumerate(rows):
            c = StarCard(self, name, p, its, st, p in self.st.fresh)
            c.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            self.grid.addWidget(c, k // self._cols, k % self._cols)
        allst = self.st.stars()
        n_ok = sum(1 for r in allst if r[3] in ("ok", "doubt"))
        n_min = sum(1 for r in allst for it in r[2] if it.get("nm") is not None and it["nm"].complete)
        if allst:
            when = time.strftime("%H:%M:%S", time.localtime(self.st.last)) if self.st.last else "–"
            self.lbl.setText(tr("fd_summary", n=len(allst), ok=n_ok, m=n_min, t=when) +
                             ("   " + tr("fd_watching") if self.st.watching else ""))
        else:
            self.lbl.setText(tr("fd_help"))

    # ------------------------------------------------------------ akcie karty
    def open_star(self, name, path, items):
        """Otvorí hviezdu ako projekt (krivka z noci + súradnice/efemerida sa doplnia na karte Hviezda)."""
        mw = self.mw
        same = (mw.project.star.name or "").replace(" ", "").lower() == name.replace(" ", "").lower()
        if mw.project.datasets and not same:
            if not mw._maybe_save():
                return
            from ..core.model import Project
            mw.project = Project(); mw.result = None; mw.period = None; mw.t0 = None; mw.eb_fit = None
            mw.oc_last_fit = None; mw.phase_adjust = None
            mw._build(); mw._hist_reset()
        try:
            _n, _vt, ds = MN.read_curve(path)
        except Exception as ex:  # noqa: BLE001
            mw._err(ex); return
        if any(d.name == ds.name and d.n == ds.n for d in mw.project.datasets):
            mw.statusBar().showMessage(tr("fd_already"), 5000)
        else:
            mw.project.star.name = mw.project.star.name or name
            ds.history.append(f"import: {path}")
            mw.project.add(ds)
            if hasattr(mw, "e_star"):
                mw.e_star.setText(mw.project.star.name)
            mw._auto_range(); mw._changed()
        P = next((it.get("P") for it in items if it.get("P")), None)
        T0 = next((it.get("T0") for it in items if it.get("T0")), None)
        if P and T0 and not mw.period:
            mw.set_period(float(P)); mw.set_t0(float(T0))
        mw.open_tab("data")

    def to_oc(self, name, items):
        mw = self.mw
        star = (mw.project.star.name or "").replace(" ", "").lower()
        if star and star != name.replace(" ", "").lower():
            mw._err(tr("bm_other_star", s=mw.project.star.name)); return
        ms = [oc.MinTime(it["nm"].time, it["nm"].sigma, it.get("kind") or it["nm"].kind or "p", f"noc:{name}",
                         method=MN.method_label(it["nm"]))
              for it in items if it.get("nm") is not None and it["nm"].complete and np.isfinite(it["nm"].time)]
        if not ms:
            mw.statusBar().showMessage(tr("bm_nomin"), 5000); return
        if not mw.project.star.name:
            mw.project.star.name = name
        mw.octab._add_parsed(ms)
        mw.open_tab("oc")

    def export(self):
        rows = [(name, it) for name, _p, its, _s in self.st.stars() for it in its
                if it.get("nm") is not None and it["nm"].complete]
        if not rows:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("nm_export"), "minima_pole.txt", "Text (*.txt)")
        if not fn:
            return
        with open(fn, "w", encoding="utf-8") as f:
            f.write("# star\ttype\tT_min\tsigma_d\tkind\tO-C_VSX_d\tE\tN\tfile\n")
            for name, it in rows:
                nm = it["nm"]; ocv = it.get("oc", float("nan")); E = it.get("E", float("nan"))
                f.write(f"{name}\t{it.get('type', '')}\t{nm.time:.6f}\t{nm.sigma:.6f}\t{it.get('kind', '')}\t"
                        f"{'' if ocv is None or not np.isfinite(ocv) else f'{ocv:.6f}'}\t"
                        f"{'' if E is None or not np.isfinite(E) else f'{E:g}'}\t{nm.n}\t{os.path.basename(it['file'])}\n")
        self.mw.statusBar().showMessage(tr("fd_exported", n=len(rows)), 6000)
