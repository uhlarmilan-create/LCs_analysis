"""Okno predpovede miním: efemerída (lineárna alebo model O−C), miesto pozorovania, obmedzenia, tabuľka."""
from __future__ import annotations

import datetime as dt

import numpy as np
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (QCheckBox, QDateEdit, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QTableWidgetItem,
                               QVBoxLayout)

from ..core import predict as pr
from ..i18n import tr
from .dialogs import _Tips
from .tabs import _table


def _local(jd_utc):
    """JD(UTC) → miestny čas tohto počítača (vrátane letného času), 'YYYY-MM-DD HH:MM'."""
    ts = (float(jd_utc) - 2440587.5) * 86400.0
    return dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def _ds(v, lo, hi, dec, suffix=""):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setValue(v)
    if suffix:
        s.setSuffix(suffix)
    return s


class PredictDialog(_Tips, QDialog):
    def __init__(self, octab):
        super().__init__(octab)
        self.oct = octab; self.mw = octab.mw; st = self.mw.settings
        self.setWindowTitle(tr("pr_title")); self.resize(1100, 700)
        self.rows = []
        v = QVBoxLayout(self)
        h = QHBoxLayout(); v.addLayout(h)
        f1 = QFormLayout(); h.addLayout(f1)
        self.d_from = QDateEdit(QDate.currentDate()); self.d_from.setCalendarPopup(True); self.d_from.setDisplayFormat("yyyy-MM-dd")
        f1.addRow(tr("pr_from"), self.d_from)
        self.s_days = QSpinBox(); self.s_days.setRange(1, 3650); self.s_days.setValue(int(st.value("pr_days", 60) or 60))
        f1.addRow(tr("pr_days"), self.s_days)
        dur = self._auto_duration()
        self.s_dur = _ds(dur * 24 if dur else float(st.value("pr_dur_h", 3.0) or 3.0), 0.05, 200, 2, " h")
        f1.addRow(tr("pr_dur"), self.s_dur)
        self.lbl_dur = QLabel(tr("pr_dur_auto") if dur else tr("pr_dur_manual")); f1.addRow(self.lbl_dur)
        self.cb_p = QCheckBox(tr("pr_prim")); self.cb_s = QCheckBox(tr("pr_sec"))
        self.cb_p.setChecked(True); self.cb_s.setChecked(True)
        hk = QHBoxLayout(); hk.addWidget(self.cb_p); hk.addWidget(self.cb_s); f1.addRow(hk)
        self.cb_oc = QCheckBox(tr("pr_use_oc")); self.cb_oc.setEnabled(octab.fit is not None)
        self.cb_oc.setChecked(octab.fit is not None); f1.addRow(self.cb_oc)

        f2 = QFormLayout(); h.addLayout(f2)
        self.e_site = QLineEdit(st.value("site_name", "") or ""); f2.addRow(tr("pr_site"), self.e_site)
        self.s_lat = _ds(float(st.value("site_lat", 48.15) or 48.15), -90, 90, 4, "°"); f2.addRow(tr("pr_lat"), self.s_lat)
        self.s_lon = _ds(float(st.value("site_lon", 17.11) or 17.11), -180, 180, 4, "°"); f2.addRow(tr("pr_lon"), self.s_lon)
        self.s_hgt = _ds(float(st.value("site_h", 150) or 150), -400, 6000, 0, " m"); f2.addRow(tr("pr_h"), self.s_hgt)

        f3 = QFormLayout(); h.addLayout(f3)
        self.s_sun = _ds(float(st.value("pr_sun", -12) or -12), -18, 0, 1, "°"); f3.addRow(tr("pr_sun"), self.s_sun)
        self.s_alt = _ds(float(st.value("pr_alt", 20) or 20), 0, 80, 1, "°"); f3.addRow(tr("pr_alt"), self.s_alt)
        self.s_frac = _ds(float(st.value("pr_frac", 0.5) or 0.5), 0, 1, 2); f3.addRow(tr("pr_frac"), self.s_frac)
        self.s_moon = _ds(float(st.value("pr_moon", 0) or 0), 0, 90, 0, "°"); f3.addRow(tr("pr_moon"), self.s_moon)
        h.addStretch(1)

        hb = QHBoxLayout(); v.addLayout(hb)
        b = QPushButton(tr("pr_run")); b.clicked.connect(self.run); hb.addWidget(b)
        b = QPushButton(tr("pr_export")); b.clicked.connect(self.export); hb.addWidget(b)
        self.cb_all = QCheckBox(tr("pr_all")); hb.addWidget(self.cb_all)
        hb.addStretch(1)
        self.lbl = QLabel(""); self.lbl.setWordWrap(True); v.addWidget(self.lbl)
        self.table = _table([tr("pr_c_kind"), "E", tr("pr_c_local"), "UTC", tr("pr_c_obs"), tr("pr_c_alt"),
                             tr("pr_c_sun"), tr("pr_c_moon"), tr("pr_c_frac"), "σ [min]", tr("pr_c_tmin")])
        v.addWidget(self.table, 1)

    def _auto_duration(self):
        eb = getattr(self.mw, "eb_fit", None) or (getattr(self.mw, "ebtab", None) and self.mw.ebtab.fr)
        P = self.oct.s_p.value()
        if eb is None or not P > 0:
            return None
        return pr.eclipse_duration_from_model(eb, P)

    def _store(self):
        st = self.mw.settings
        for k, w in (("pr_days", self.s_days), ("site_lat", self.s_lat), ("site_lon", self.s_lon), ("site_h", self.s_hgt),
                     ("pr_sun", self.s_sun), ("pr_alt", self.s_alt), ("pr_frac", self.s_frac), ("pr_moon", self.s_moon),
                     ("pr_dur_h", self.s_dur)):
            st.setValue(k, w.value())
        st.setValue("site_name", self.e_site.text())

    def run(self):
        s = self.mw.project.star
        ra, dec = s.ra_deg, s.dec_deg
        if ra is None or dec is None:
            self.mw._err(tr("pr_need_coords")); return
        self._store()
        T0, P, phII = self.oct.s_t0.value(), self.oct.s_p.value(), self.oct.s_ph.value()
        if not P > 0:
            self.mw._err(tr("pr_need_eph")); return
        eph = pr.Ephemeris(T0, P, phII, self.oct.fit if self.cb_oc.isChecked() else None)
        ts = self.mw.project.datasets[0].time_system if self.mw.project.datasets else "BJD_TDB"
        qd = self.d_from.date()
        from astropy.time import Time
        jd0 = Time(dt.datetime(qd.year(), qd.month(), qd.day(), 12, 0)).jd
        from ..core import timesys
        t_from = float(timesys.convert(np.array([jd0]), "JD_UTC", ts, ra, dec)[0])
        t_to = t_from + self.s_days.value()
        kinds = tuple(k for k, c in (("p", self.cb_p), ("s", self.cb_s)) if c.isChecked())
        cons = pr.Constraints(self.s_sun.value(), self.s_alt.value(), self.s_frac.value(), self.s_moon.value(), kinds)
        site = pr.Site(self.e_site.text(), self.s_lat.value(), self.s_lon.value(), self.s_hgt.value())
        dur = self.s_dur.value() / 24.0
        keep = self.cb_all.isChecked()

        def job(cb):
            return pr.predict(eph, t_from, t_to, site, ra, dec, dur, ts, cons, keep_all=keep, cb=cb)
        self.mw.start_job(job, self._show, tr("pr_title"))

    def _show(self, rows):
        self.rows = rows
        self.table.setRowCount(len(rows))
        for r, p in enumerate(rows):
            obs = "–" if not np.isfinite(p.t_start_utc) else \
                f"{_local(p.t_start_utc)[11:]} – {_local(p.t_end_utc)[11:]}"
            vals = (tr("pr_prim") if p.kind == "p" else tr("pr_sec"), f"{p.epoch:.1f}", _local(p.jd_utc),
                    pr.jd_to_iso(p.jd_utc)[11:], obs, f"{p.alt:.0f}°", f"{p.sun_alt:.0f}°",
                    f"{p.moon_sep:.0f}° / {100 * p.moon_illum:.0f} %", f"{100 * p.frac:.0f} %" + (" " + tr("pr_full") if p.full else ""),
                    "–" if not np.isfinite(p.sigma) else f"{p.sigma * 1440:.1f}", f"{p.t_min:.5f}")
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                if p.full:
                    it.setForeground(Qt.green)
                self.table.setItem(r, c, it)
        self.table.resizeColumnsToContents()
        nf = sum(p.full for p in rows)
        self.lbl.setText(tr("pr_done", n=len(rows), f=nf))

    def export(self):
        if not self.rows:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("pr_export"), self.mw.settings.value("dir", ""), "CSV (*.csv)")
        if not fn:
            return
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write("kind;E;T_min;sigma_min;UTC;alt;sun_alt;moon_sep;moon_illum;frac;full;obs_start_UTC;obs_end_UTC\n")
            for p in self.rows:
                fh.write(f"{p.kind};{p.epoch:.1f};{p.t_min:.6f};{p.sigma * 1440:.2f};{pr.jd_to_iso(p.jd_utc)};"
                         f"{p.alt:.1f};{p.sun_alt:.1f};{p.moon_sep:.1f};{p.moon_illum:.2f};{p.frac:.2f};{int(p.full)};"
                         f"{pr.jd_to_iso(p.t_start_utc) if np.isfinite(p.t_start_utc) else ''};"
                         f"{pr.jd_to_iso(p.t_end_utc) if np.isfinite(p.t_end_utc) else ''}\n")
