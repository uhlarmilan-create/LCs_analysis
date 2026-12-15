"""Panely pri hlavnom okne: časová os úprav (Späť/Znova, porovnanie pred/po) a inšpektor bodu."""
from __future__ import annotations

import html
import time

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QHBoxLayout, QListWidget, QListWidgetItem, QPushButton, QTextBrowser,
                               QVBoxLayout, QWidget)

from ..core import undo
from ..i18n import tr


class HistoryPanel(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        v = QVBoxLayout(self); v.setContentsMargins(4, 4, 4, 4)
        self.lst = QListWidget(); self.lst.itemDoubleClicked.connect(lambda *_: self.go())
        self.lst.setToolTip(tr("un_list_tip"))
        v.addWidget(self.lst, 2)
        h = QHBoxLayout()
        for key, fn in (("un_go", self.go), ("un_cmp", self.compare), ("un_cmp_off", self.compare_off)):
            b = QPushButton(tr(key)); b.setToolTip(tr(key + "_tip")); b.clicked.connect(fn); h.addWidget(b)
        v.addLayout(h)
        self.info = QTextBrowser(); self.info.setMinimumHeight(90)
        v.addWidget(self.info, 1)

    def refresh(self):
        H = self.mw.hist
        self.lst.blockSignals(True); self.lst.clear()
        for i, st in enumerate(H.steps):
            mark = "▶ " if i == H.pos else "   "
            it = QListWidgetItem(f"{mark}{time.strftime('%H:%M:%S', time.localtime(st.when))}  {st.label}"
                                 f"   [{st.n_active()} b.]")
            it.setToolTip(st.label)
            if i == H.pos:
                f = QFont(); f.setBold(True); it.setFont(f)
            elif i > H.pos:
                it.setForeground(QColor("#888888"))
            if self.mw.ghost is st:
                it.setBackground(QColor(90, 90, 90, 120))
            self.lst.addItem(it)
        self.lst.blockSignals(False)
        if H.steps:
            self.lst.setCurrentRow(H.pos); self.lst.scrollToItem(self.lst.currentItem())
        self.show_compare()

    def _row(self):
        r = self.lst.currentRow()
        return r if 0 <= r < len(self.mw.hist.steps) else None

    def go(self):
        r = self._row()
        if r is not None:
            self.mw.hist_goto(r)

    def compare(self):
        r = self._row()
        if r is not None:
            self.mw.set_ghost(self.mw.hist.steps[r])

    def compare_off(self):
        self.mw.set_ghost(None)

    def show_compare(self):
        g, cur = self.mw.ghost, self.mw.hist.current
        if g is None or cur is None:
            self.info.setHtml(f"<i>{html.escape(tr('un_cmp_hint'))}</i>"); return
        rows = undo.compare(g, cur)

        def f(x, fmt):
            return "–" if x is None or not np.isfinite(x) else fmt.format(x)
        h = [f"<b>{html.escape(tr('un_cmp_title', a=g.label))}</b>",
             "<table cellspacing=0 cellpadding=2 border=1>",
             f"<tr><th>{tr('col_name')}</th><th>N {tr('un_before')}</th><th>N {tr('un_after')}</th>"
             f"<th>σ {tr('un_before')}</th><th>σ {tr('un_after')}</th><th>Δ</th></tr>"]
        for name, na, nb, sa, sb, sh in rows:
            h.append(f"<tr><td>{html.escape(name)}</td><td>{na}</td><td>{nb}</td><td>{f(sa, '{:.4f}')}</td>"
                     f"<td>{f(sb, '{:.4f}')}</td><td>{f(sh, '{:+.4f}')}</td></tr>")
        h.append("</table>")
        if g.period and cur.period and abs(g.period - cur.period) > 1e-12:
            h.append(f"P: {g.period:.8f} → {cur.period:.8f} d")
        if g.minima != cur.minima:
            h.append(f"<br>{tr('oc_minima')}: {len(g.minima)} → {len(cur.minima)}")
        h.append(f"<br><span style='color:#888'>{html.escape(tr('un_sigma_note'))}</span>")
        self.info.setHtml("".join(h))


class InspectorPanel(QWidget):
    """Podrobnosti o bode, na ktorý používateľ klikol v grafe dát alebo vo fáze."""

    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        self.pick = None            # (dataset, index)
        v = QVBoxLayout(self); v.setContentsMargins(4, 4, 4, 4)
        self.txt = QTextBrowser(); v.addWidget(self.txt, 1)
        h = QHBoxLayout()
        for key, fn in (("in_toggle", self.toggle), ("in_select", self.select), ("in_zoom", self.zoom)):
            b = QPushButton(tr(key)); b.setToolTip(tr(key + "_tip")); b.clicked.connect(fn); h.addWidget(b)
        v.addLayout(h)
        self.txt.setHtml(f"<i>{html.escape(tr('in_hint'))}</i>")

    def _valid(self):
        if self.pick is None:
            return None
        d, i = self.pick
        if d not in self.mw.project.datasets or i >= d.n:
            self.pick = None; return None
        return d, i

    def show_point(self, d, i):
        self.pick = (d, i)
        self.update_text()

    def update_text(self):
        p = self._valid()
        if p is None:
            self.txt.setHtml(f"<i>{html.escape(tr('in_hint'))}</i>"); return
        d, i = p
        mw = self.mw
        t = float(d.t_eff[i]); y = float(d.y_eff[i])
        rows = [(tr("col_name"), f"<span style='color:{d.color}'>■</span> {html.escape(d.name)}  (#{i + 1}/{d.n})"),
                (tr("in_state"), tr("in_active") if d.active[i] else tr("in_inactive")),
                (tr("time_axis"), f"{t:.6f} {d.time_system}")]
        s = mw.project.star
        if d.time_system != "BJD_TDB" and s.ra_deg is not None:
            try:
                from ..core import timesys
                rows.append(("BJD_TDB", f"{float(timesys.convert(np.array([t]), d.time_system, 'BJD_TDB', s.ra_deg, s.dec_deg)[0]):.6f}"))
            except Exception:  # noqa: BLE001
                pass
        err = f" ± {d.e[i]:.4f}" if d.e is not None else ""
        rows.append((tr("brightness"), f"{y:.4f}{err} {d.value_kind}" +
                     (f"  ({tr('col_dm')} {d.value_offset:+.4f})" if d.value_offset else "")))
        if mw.period:
            P, T0 = mw.s_period.value(), mw.s_t0.value()
            E = (t - T0) / P
            rows.append((tr("phase"), f"{E % 1.0:.4f}   E = {int(np.floor(E))}"))
            m = getattr(mw, "_ph_model", None)
            if m is not None:
                try:
                    r = y - float(m(np.array([t]))[0])
                    rows.append((tr("residuals"), f"{r:+.4f}" + (f"  ({r / d.e[i]:+.1f} σ)" if d.e is not None else "")))
                except Exception:  # noqa: BLE001
                    pass
        oct_ = getattr(mw, "octab", None)
        if oct_ is not None and oct_.mins:
            tm = np.array([x.time for x in oct_.mins])
            j = int(np.argmin(np.abs(tm - t))); dt = (t - tm[j]) * 24.0
            if abs(dt) < 24.0:
                mn = oct_.mins[j]
                rows.append((tr("in_min"), f"{mn.time:.5f} ({mn.kind}, {html.escape(mn.source)}), Δt = {dt:+.2f} h"))
        sel = getattr(mw, "selection", {}).get(id(d))
        if sel is not None and len(sel) == d.n and sel[i]:
            rows.append((tr("in_sel"), "✓"))
        hist = "<br>".join(html.escape(x) for x in d.history[-5:]) or "–"
        body = "".join(f"<tr><td style='color:#9e9e9e;padding-right:8px'>{html.escape(k)}</td><td>{v}</td></tr>"
                       for k, v in rows)
        self.txt.setHtml(f"<table>{body}</table><p><b>{tr('in_hist')}</b><br>{hist}</p>")

    def toggle(self):
        p = self._valid()
        if p is None:
            return
        d, i = p
        d.active[i] = not d.active[i]
        d.history.append(("aktivovaný" if d.active[i] else "deaktivovaný") + f" bod #{i + 1} (inšpektor)")
        self.mw._changed(); self.update_text()

    def select(self):
        p = self._valid()
        if p is None:
            return
        d, i = p
        sel = getattr(self.mw, "selection", None) or {}
        m = sel.get(id(d))
        if m is None or len(m) != d.n:
            m = np.zeros(d.n, bool)
        m[i] = not m[i]; sel[id(d)] = m; self.mw.selection = sel
        self.mw._sel_count(); self.mw._refresh_all(); self.update_text()

    def zoom(self):
        """Priblíži graf dát na noc/úsek okolo bodu (±0.3 d)."""
        p = self._valid()
        if p is None:
            return
        d, i = p
        ref = self.mw._t_ref(); x = d.t_eff[i] - ref
        self.mw.open_tab("data")
        self.mw.data_plot.setXRange(x - 0.3, x + 0.3, padding=0)
        a = d.active & (np.abs(d.t_eff - d.t_eff[i]) < 0.3)
        if a.any():
            yy = d.y_eff[a]; pad = 0.1 * (yy.max() - yy.min() + 1e-3)
            self.mw.data_plot.setYRange(yy.min() - pad, yy.max() + pad, padding=0)
