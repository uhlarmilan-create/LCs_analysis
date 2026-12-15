"""Grafy pyqtgraph: dáta (s výberom bodov), periodogram, fázový diagram."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt, Signal

from .theme import GRID_ALPHA

INACTIVE = (120, 120, 120, 110)


class SelectViewBox(pg.ViewBox):
    """Nástroje myši: posun (pan), zoom obdĺžnikom, výber bodov obdĺžnikom.
    Vždy platí: Shift+ťahanie = deaktivovať body, Ctrl+ťahanie = aktivovať, koliesko = zoom."""
    sigRect = Signal(object, object)   # QRectF v súradniciach dát; True = deaktivovať, False = aktivovať, None = vybrať

    sigPoint = Signal(object)          # klik (bez ťahania) – QPointF v súradniciach dát, pre inšpektor

    tool = "pan"

    def mouseClickEvent(self, ev):
        if ev.button() == Qt.LeftButton and not ev.double():
            ev.accept()
            self.sigPoint.emit(self.mapSceneToView(ev.scenePos()))
            return
        super().mouseClickEvent(ev)

    def set_tool(self, tool):
        self.tool = tool
        self.setMouseMode(pg.ViewBox.RectMode if tool == "zoom" else pg.ViewBox.PanMode)

    def mouseDragEvent(self, ev, axis=None):
        mods = ev.modifiers()
        shift_ctrl = bool(mods & (Qt.ShiftModifier | Qt.ControlModifier))
        if ev.button() == Qt.LeftButton and (shift_ctrl or self.tool == "select"):
            ev.accept()
            if ev.isFinish():
                self.rbScaleBox.hide()
                p1 = self.mapToView(ev.buttonDownPos()); p2 = self.mapToView(ev.pos())
                mode = None if not shift_ctrl else (not bool(mods & Qt.ControlModifier))
                self.sigRect.emit(QRectF(p1, p2).normalized(), mode)
            else:
                self.updateScaleBox(ev.buttonDownPos(), ev.pos())
        else:
            super().mouseDragEvent(ev, axis)


SEL_PEN = pg.mkPen("#FFEB3B", width=1.5)


def _draw_selection(plot, x, y):
    if len(x):
        plot.plot(x, y, pen=None, symbol="o", symbolSize=9, symbolPen=SEL_PEN, symbolBrush=None)


BIG = 30000          # nad toľko bodov v jednej sade: zriedenie podľa rozlíšenia (peak = zachová minimá/maximá)


def _thin(item, n):
    """Veľké dáta (Kepler SC, dlhé rady TESS): kreslí sa len viditeľná časť a zriedená na rozlíšenie
    obrazovky (min/max v každom pixeli), takže hĺbky zákrytov a odľahlé body ostanú viditeľné."""
    if n > BIG and item is not None:
        item.setClipToView(True)
        item.setDownsampling(auto=True, method="peak")
    return item


GHOST_BRUSH = pg.mkBrush(200, 200, 200, 70)
PICK_PEN = pg.mkPen("#FF4081", width=2)


def draw_ghost(plot, x, y):
    """Body iného kroku histórie (porovnanie pred/po) – sivé, pod aktuálnymi dátami."""
    if len(x):
        if len(x) > BIG:
            o = np.argsort(x, kind="stable"); x, y = x[o], y[o]
        it = _thin(plot.plot(x, y, pen=None, symbol="o", symbolSize=3, symbolPen=None, symbolBrush=GHOST_BRUSH), len(x))
        it.setZValue(-10)


def draw_pick(plot, x, y):
    """Zvýraznenie bodu, ktorý ukazuje inšpektor."""
    it = plot.plot([x], [y], pen=None, symbol="o", symbolSize=14, symbolPen=PICK_PEN, symbolBrush=None)
    it.setZValue(20)


def _style(pw: pg.PlotWidget):
    pw.showGrid(x=True, y=True, alpha=GRID_ALPHA)
    for ax in ("left", "bottom"):
        pw.getAxis(ax).enableAutoSIPrefix(False)
    pw.getPlotItem().getViewBox().setMouseMode(pg.ViewBox.RectMode)


class DataPlot(pg.PlotWidget):
    def __init__(self, parent=None):
        self.vb = SelectViewBox()
        super().__init__(parent, viewBox=self.vb)
        _style(self)
        self.vb.setMouseMode(pg.ViewBox.PanMode)

    def show_project(self, project, show_errors=True, t_ref=0.0, selection=None):
        self.clear()
        inv = project.value_kind() == "mag"
        self.vb.invertY(inv)
        for d in project.datasets:
            if not d.include:
                continue
            x = d.t_eff - t_ref; y = d.y_eff; a = d.active
            if show_errors and d.e is not None and d.n <= 60000:
                err = pg.ErrorBarItem(x=x[a], y=y[a], height=2 * d.e[a], pen=pg.mkPen(d.color, width=1))
                err.setOpacity(0.45)
                self.addItem(err)
            xa, ya = x[a], y[a]
            if len(xa) > BIG and np.any(np.diff(xa) < 0):
                o = np.argsort(xa, kind="stable"); xa, ya = xa[o], ya[o]
            _thin(self.plot(xa, ya, pen=None, symbol="o", symbolSize=4, symbolPen=None,
                            symbolBrush=pg.mkBrush(d.color), name=d.name), len(xa))
            if (~a).any():
                self.plot(x[~a], y[~a], pen=None, symbol="x", symbolSize=5,
                          symbolPen=pg.mkPen(INACTIVE), symbolBrush=None)
            sel = (selection or {}).get(id(d))
            if sel is not None and len(sel) == d.n and sel.any():
                _draw_selection(self, x[sel], y[sel])


class PeriodogramPlot(pg.PlotWidget):
    sigPicked = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        _style(self)
        self.getPlotItem().getViewBox().setMouseMode(pg.ViewBox.PanMode)
        self.marker = pg.InfiniteLine(angle=90, movable=False, pen=pg.mkPen("#FFB74D", width=1, style=Qt.DashLine))
        self.scene().sigMouseClicked.connect(self._clicked)

    def show_result(self, res, picked=None, window=None):
        self.clear()
        if window is not None:
            wf, wa = window
            top = np.nanmax(res.power) if getattr(res, "better", "max") == "max" else np.nanmax(res.power)
            self.plot(wf, wa * top, pen=pg.mkPen((255, 255, 255, 90), width=1))
        self.plot(res.frequency, res.power, pen=pg.mkPen("#4FC3F7", width=1))
        colors = {0.1: "#FFB74D", 0.05: "#81C784", 0.01: "#E57373"}
        for lvl, val in sorted(res.fap_levels.items()):
            line = pg.InfiniteLine(pos=val, angle=0, pen=pg.mkPen(colors.get(lvl, "#888"), style=Qt.DotLine),
                                   label=f"FAP {lvl:.0%}", labelOpts={"position": 0.97, "color": colors.get(lvl)})
            self.addItem(line)
        self.addItem(self.marker)
        self.marker.setValue(picked if picked else res.best_frequency)

    def _clicked(self, ev):
        if ev.button() != Qt.LeftButton or ev.double():
            return
        vb = self.getPlotItem().getViewBox()
        if not vb.sceneBoundingRect().contains(ev.scenePos()):
            return
        f = vb.mapSceneToView(ev.scenePos()).x()
        if f > 0:
            self.marker.setValue(f)
            self.sigPicked.emit(float(f))


class PhasePlot(pg.PlotWidget):
    def __init__(self, parent=None):
        self.vb = SelectViewBox()
        super().__init__(parent, viewBox=self.vb)
        _style(self)
        self.vb.setMouseMode(pg.ViewBox.PanMode)

    def show_phase(self, project, period, t0, show_errors=True, two_cycles=True, model=None,
                   adjust=None, invert=None, selection=None, show_inactive=True, color_mode="set", seg_gap=1.0):
        """adjust: funkcia (dataset) -> pole, ktoré sa od jasnosti odčíta (iné frekvencie / model).
        color_mode: 'set' (farba sady), 'segment' (súvislé úseky – orbity TESS, noci), 'time' (gradient času)."""
        self.clear()
        self.vb.invertY(project.value_kind() == "mag" if invert is None else invert)
        reps = (0, 1) if two_cycles else (0,)
        brushes = {}
        if color_mode in ("segment", "time"):
            t_all = np.concatenate([d.t_eff for d in project.datasets if d.include] or [np.zeros(0)])
            if len(t_all):
                tmin, tmax = t_all.min(), t_all.max()
                ts = np.sort(t_all); cuts = ts[1:][np.diff(ts) > seg_gap]
                for d in project.datasets:
                    if not d.include:
                        continue
                    if color_mode == "segment":
                        k = np.searchsorted(cuts, d.t_eff, side="right")
                        cols = [pg.mkBrush(SEG_COLORS[i % len(SEG_COLORS)]) for i in range(int(k.max()) + 1)]
                        brushes[id(d)] = np.array([cols[i] for i in k], dtype=object)
                    else:
                        u = (d.t_eff - tmin) / max(tmax - tmin, 1e-9)
                        lut = [pg.mkBrush(_time_color(x)) for x in np.linspace(0, 1, 64)]
                        brushes[id(d)] = np.array([lut[int(round(x * 63))] for x in u], dtype=object)
        for d in project.datasets:
            if not d.include:
                continue
            a = d.active
            ph = np.mod((d.t_eff - t0) / period, 1.0)
            yv = d.y_eff if adjust is None else d.y_eff - adjust(d)
            for r in reps:
                x = ph[a] + r
                if show_errors and d.e is not None and d.n <= 60000:
                    err = pg.ErrorBarItem(x=x, y=yv[a], height=2 * d.e[a], pen=pg.mkPen(d.color, width=1))
                    err.setOpacity(0.4)
                    self.addItem(err)
                br = brushes.get(id(d))
                if br is None and len(x) > BIG:
                    o = np.argsort(x, kind="stable")
                    _thin(self.plot(x[o], yv[a][o], pen=None, symbol="o", symbolSize=4, symbolPen=None,
                                    symbolBrush=pg.mkBrush(d.color)), len(x))
                else:
                    self.plot(x, yv[a], pen=None, symbol="o", symbolSize=4, symbolPen=None,
                              symbolBrush=list(br[a]) if br is not None else pg.mkBrush(d.color))
                if (~a).any() and show_inactive:
                    self.plot(ph[~a] + r, yv[~a], pen=None, symbol="x", symbolSize=5,
                              symbolPen=pg.mkPen(INACTIVE), symbolBrush=None)
                sel = (selection or {}).get(id(d))
                if sel is not None and len(sel) == d.n and sel.any():
                    _draw_selection(self, ph[sel] + r, yv[sel])
        if model is not None:
            curves = model if isinstance(model, list) else [(model[0], model[1], "#FFFFFF")]
            for mx, my, col in curves:
                for r in reps:
                    self.plot(mx + r, my, pen=pg.mkPen(col, width=2))
        self.setXRange(0, 2 if two_cycles else 1, padding=0.01)


SEG_COLORS = ["#4FC3F7", "#FFB74D", "#81C784", "#E57373", "#BA68C8", "#FFF176", "#4DB6AC", "#F06292",
              "#90A4AE", "#AED581"]


def _time_color(x):
    """Gradient času: modrá → tyrkysová → žltá → oranžová (dobre čitateľné na tmavom pozadí)."""
    stops = [(0.0, (66, 133, 244)), (0.35, (38, 198, 218)), (0.7, (255, 238, 88)), (1.0, (255, 112, 67))]
    for (a, ca), (b, cb) in zip(stops[:-1], stops[1:]):
        if x <= b:
            u = (x - a) / (b - a)
            return tuple(int(ca[i] + u * (cb[i] - ca[i])) for i in range(3))
    return stops[-1][1]


class SimplePlot(pg.PlotWidget):
    """Jednoduchý graf (rezíduá, spektrum reziduí, malé fázové diagramy)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        _style(self)
        self.getPlotItem().getViewBox().setMouseMode(pg.ViewBox.PanMode)

    def points(self, x, y, color="#4FC3F7", size=3, clear=True, symbol="o"):
        if clear:
            self.clear()
        self.plot(x, y, pen=None, symbol=symbol, symbolSize=size, symbolPen=None, symbolBrush=pg.mkBrush(color))

    def line(self, x, y, color="#4FC3F7", width=1, clear=True, dash=False):
        if clear:
            self.clear()
        pen = pg.mkPen(color, width=width, style=Qt.DashLine if dash else Qt.SolidLine)
        self.plot(x, y, pen=pen)

    def hline(self, y, color="#888888"):
        self.addItem(pg.InfiniteLine(pos=y, angle=0, pen=pg.mkPen(color, style=Qt.DashLine)))
