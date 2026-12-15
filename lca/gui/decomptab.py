"""Karta Rozklad: rozklad krivky na zložky (viac zákrytových dvojhviezd, pulzácie, harmonické, kombinácie)."""
from __future__ import annotations

import re

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QLineEdit, QPlainTextEdit, QPushButton, QSpinBox, QSplitter,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import decompose as dc, ebmodel as eb
from ..core.model import Dataset
from ..i18n import tr
from .plots import SimplePlot
from .tabs import _table

KIND_TR = {"eb": "dc_k_eb", "mode": "dc_k_mode", "periodic": "dc_k_periodic", "harm": "dc_k_harm", "comb": "dc_k_comb"}


def _dspin(v, lo, hi, dec=2, step=None):
    s = QDoubleSpinBox(); s.setRange(lo, hi); s.setDecimals(dec); s.setValue(v)
    if step:
        s.setSingleStep(step)
    return s


def _fmt_p(P, sig):
    """Perióda s počtom desatinných miest podľa chyby (2 platné číslice chyby, aspoň 7 miest)."""
    if not sig or not np.isfinite(sig) or sig <= 0:
        return f"{P:.7f}"
    nd = int(min(12, max(7, 1 - np.floor(np.log10(sig)))))
    return f"{P:.{nd}f} ± {sig:.{nd}f}"


def parse_seeds(text):
    """'EB 2.7807; f 12.3; P 0.5' → [("eb", 2.7807), ("mode", 12.3), ("periodic", 0.5)]."""
    out = []
    for part in re.split(r"[;,\n]+", text or ""):
        p = part.strip().split()
        if len(p) < 2:
            continue
        k = p[0].lower()
        try:
            v = float(p[1].replace(",", "."))
        except ValueError:
            continue
        if v <= 0:
            continue
        if k in ("eb", "e"):
            out.append(("eb", v))
        elif k in ("f", "mode", "m"):
            out.append(("mode", v))
        elif k in ("p", "per", "periodic"):
            out.append(("periodic", v))
    return out


class DecompTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw; self.dec = None; self.cur = None
        h = QHBoxLayout(self)
        left = QVBoxLayout(); h.addLayout(left, 0)

        g = QGroupBox(tr("dc_search")); f = QFormLayout(g)
        self.cb_eb = QCheckBox(tr("dc_allow_eb")); self.cb_eb.setChecked(True)
        self.cb_mode = QCheckBox(tr("dc_allow_mode")); self.cb_mode.setChecked(True)
        self.cb_per = QCheckBox(tr("dc_allow_periodic")); self.cb_per.setChecked(True)
        self.cb_bound = QCheckBox(tr("dc_allow_bound")); self.cb_bound.setChecked(True)
        for c in (self.cb_eb, self.cb_mode, self.cb_per, self.cb_bound):
            f.addRow(c)
        self.s_max = QSpinBox(); self.s_max.setRange(1, 60); self.s_max.setValue(15); f.addRow(tr("dc_max"), self.s_max)
        self.s_dbic = _dspin(10.0, 0.0, 1000.0, 1); f.addRow(tr("dc_dbic"), self.s_dbic)
        self.s_snr = _dspin(4.0, 0.0, 100.0, 1); f.addRow(tr("dc_snr"), self.s_snr)
        self.s_fmax = _dspin(0.0, 0.0, 1000.0, 2); f.addRow(tr("dc_fmax"), self.s_fmax)
        self.s_pmin = _dspin(0.2, 0.01, 1000.0, 3); f.addRow(tr("dc_pmin"), self.s_pmin)
        self.s_pmax = _dspin(0.0, 0.0, 10000.0, 2); f.addRow(tr("dc_pmax"), self.s_pmax)
        left.addWidget(g)

        g = QGroupBox(tr("dc_model")); f = QFormLayout(g)
        self.c_trend = QComboBox()
        for k, d in (("dc_tr0", 0), ("dc_tr1", 1), ("dc_tr2", 2), ("dc_trs", -1), ("dc_trg", -2)):
            self.c_trend.addItem(tr(k), d)
        self.c_trend.setCurrentIndex(1); f.addRow(tr("dc_trend"), self.c_trend)
        self.s_knot = _dspin(2.5, 0.3, 50.0, 1); f.addRow(tr("dc_knot"), self.s_knot)
        self.s_gap = _dspin(0.5, 0.05, 100.0, 2); f.addRow(tr("dc_gap"), self.s_gap)
        self.c_prof = QComboBox()
        for k, (cs, en) in eb.PROFILES.items():
            self.c_prof.addItem(cs, k)
        f.addRow(tr("eb_profile"), self.c_prof)
        self.cb_sector = QCheckBox(tr("dc_per_sector")); self.cb_sector.setChecked(True)
        self.cb_shape = QCheckBox(tr("dc_shape")); self.cb_shape.setChecked(True)
        self.cb_alias = QCheckBox(tr("dc_alias")); self.cb_alias.setChecked(True)
        self.cb_apsid = QCheckBox(tr("dc_apsid")); self.cb_apsid.setChecked(True)
        self.cb_red = QCheckBox(tr("dc_red")); self.cb_red.setChecked(True)
        self.cb_rob = QCheckBox(tr("eb_robust")); self.cb_rob.setChecked(True)
        self.cb_joint = QCheckBox(tr("dc_joint")); self.cb_joint.setChecked(True)
        self.cb_prune = QCheckBox(tr("dc_prune")); self.cb_prune.setChecked(True)
        self.cb_coh = QCheckBox(tr("dc_coh")); self.cb_coh.setChecked(True)
        for c in (self.cb_sector, self.cb_shape, self.cb_alias, self.cb_apsid, self.cb_coh, self.cb_red, self.cb_rob,
                  self.cb_joint, self.cb_prune):
            f.addRow(c)
        self.e_seeds = QLineEdit(); self.e_seeds.setPlaceholderText("EB 2.7807; f 12.3; P 0.52")
        f.addRow(tr("dc_seeds"), self.e_seeds)
        b = QPushButton(tr("dc_seed_phase")); b.clicked.connect(self.seed_from_phase); f.addRow(b)
        left.addWidget(g)
        b = QPushButton(tr("dc_run")); b.clicked.connect(self.run); left.addWidget(b)
        left.addStretch(1)

        mid = QSplitter(Qt.Vertical); h.addWidget(mid, 3)
        self.pl_time = SimplePlot(); self.pl_comp = SimplePlot(); self.pl_spec = SimplePlot()
        self.pl_time.setLabel("left", tr("dc_flux")); self.pl_time.setLabel("bottom", tr("time_axis"))
        self.pl_comp.setLabel("left", tr("dc_flux")); self.pl_comp.setLabel("bottom", tr("phase"))
        self.pl_spec.setLabel("left", tr("dc_amp_ppt")); self.pl_spec.setLabel("bottom", tr("frequency"))
        for w in (self.pl_time, self.pl_comp, self.pl_spec):
            mid.addWidget(w)
        mid.setSizes([260, 380, 220])

        right = QVBoxLayout(); h.addLayout(right, 2)
        gb = QGroupBox(tr("dc_components")); l = QVBoxLayout(gb)
        self.tab = _table([tr("dc_c_label"), tr("dc_c_kind"), tr("col_period"), tr("col_freq"), tr("dc_c_amp"),
                           tr("c_dbic"), tr("c_snr"), tr("dc_c_class"), tr("c_note")])
        self.tab.itemSelectionChanged.connect(self._sel)
        l.addWidget(self.tab)
        row = QHBoxLayout()
        for key, fn in (("dc_to_phase", self.to_phase), ("dc_minima", self.to_oc)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); row.addWidget(b)
        l.addLayout(row)
        row = QHBoxLayout()
        for key, fn in (("dc_resid_set", self.resid_set), ("dc_export", self.export)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); row.addWidget(b)
        l.addLayout(row)
        right.addWidget(gb, 3)
        gb = QGroupBox(tr("dc_log")); l = QVBoxLayout(gb)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True); l.addWidget(self.txt)
        right.addWidget(gb, 2)
        self._restore()

    def _restore(self):
        """Obnoví uložený rozklad z projektu (krivky sa prepočítajú z dát projektu)."""
        d = getattr(self.mw.project.analysis, "decomp", None)
        if not d:
            return
        try:
            t, y, e, idx = self.mw.project.combined()
            if len(t) == 0:
                return
            e = e if self.mw.cb_w.isChecked() else None
            dec = dc.from_dict(d, t, y, e, self.mw.project.value_kind(), idx)
        except Exception as ex:  # noqa: BLE001
            self.txt.setPlainText(tr("dc_restore_fail", e=str(ex)))
            return
        self._done(dec, store=False)
        self.txt.setPlainText(tr("dc_restored") + "\n\n" + self.txt.toPlainText())

    # ------------------------------------------------------------ výpočet
    def settings(self):
        return dc.Settings(
            max_components=self.s_max.value(), dbic_min=self.s_dbic.value(), snr_min=self.s_snr.value(),
            fmax=self.s_fmax.value() or None, pmin_eb=self.s_pmin.value(), pmax_eb=self.s_pmax.value() or None,
            allow_eb=self.cb_eb.isChecked(), allow_modes=self.cb_mode.isChecked(),
            allow_periodic=self.cb_per.isChecked(), allow_bound=self.cb_bound.isChecked(),
            trend_degree=self.c_trend.currentData(), gap=self.s_gap.value(), per_sector=self.cb_sector.isChecked(),
            red_noise=self.cb_red.isChecked(), robust=self.cb_rob.isChecked(), joint_fit=self.cb_joint.isChecked(),
            prune=self.cb_prune.isChecked(), profile=self.c_prof.currentData(),
            sector_shape=self.cb_shape.isChecked(), alias_check=self.cb_alias.isChecked(),
            apsidal=self.cb_apsid.isChecked(), coherence=self.cb_coh.isChecked(),
            spline_knot=self.s_knot.value(), gp_rho_min=self.s_knot.value() * 0.6,
            seeds=parse_seeds(self.e_seeds.text()))

    def seed_from_phase(self):
        P = self.mw.s_period.value()
        if P > 0:
            txt = self.e_seeds.text().strip()
            self.e_seeds.setText((txt + "; " if txt else "") + f"EB {P:.7f}")

    def run(self):
        mw = self.mw
        if not mw._check_ready():
            return
        t, y, e, idx = mw.project.combined()
        e = e if mw.cb_w.isChecked() else None
        kind = mw.project.value_kind()
        st = self.settings()
        if st.trend_degree == -2:
            try:
                import celerite2  # noqa: F401
            except ImportError:
                mw._err(tr("dc_gp_missing")); return

        self._st = st; self._n = len(t)

        def job(cb):
            return dc.decompose(t, y, e, kind, set_index=idx, settings=st, cb=cb)
        mw.start_job(job, self._done, tr("dc_run"))

    def _done(self, dec, store=True):
        self.dec = dec
        if store and getattr(self, "_st", None) is not None:
            try:
                self.mw.project.analysis.decomp = dc.to_dict(dec, self._st, self._n)
                self.mw.project.modified = True
                self.mw._update_title()
            except Exception:  # noqa: BLE001
                pass
        self.show_table()
        L = [tr("dc_summary", n=len(dec.components), rms=dec.rms * 1000, beta=dec.beta, bic=dec.bic), ""]
        L += dec.log
        for c in dec.components:
            if c.kind == "eb" and c.sec_par:
                L.append(""); L.append(tr("dc_sec_hdr", c=c.label))
                for s, tm, tmin, k in dec.sector_times(c):
                    d = c.sec_par[s][0]
                    L.append(f"  {s}: t = {tm:.2f}   δ = {d * 1440:+.2f} min   T_min = {tmin:.5f}   × {k:.3f}")
            if c.kind == "eb" and c.sec_dphi:
                ph0 = c.eb.p("phII")
                L.append(""); L.append(tr("dc_apsid_hdr", c=c.label, ph=ph0))
                for s, v in sorted(c.sec_dphi.items()):
                    L.append(f"  {s}: dφII = {v:+.4f}   φII = {ph0 + v:.4f}")
            if c.kind == "eb" and c.sec_lin:
                L.append(tr("dc_shape_note", c=c.label, n=len(c.sec_lin)))
            if c.kind == "eb" and c.sec_eph:
                L.append(""); L.append(tr("dc_eph_hdr", c=c.label)); L.append(tr("dc_eph_cols"))
                for r in sorted(c.sec_eph, key=lambda r: r["T0"]):
                    E = np.round((r["T0"] - c.t0) / c.period)
                    oc_ = (r["T0"] - (c.t0 + E * c.period)) * 1440
                    L.append(f"  {r['sector']:>5d}   {r['T0']:.5f} ± {r['eT0']:.5f}   {r['P']:.6f} ± {r['eP']:.6f}"
                             f"   {r['A1'] * 1000:5.1f} {r['A2'] * 1000:5.1f}   {r['phII']:.4f}  {oc_:+8.2f}")
            if c.kind == "eb" and c.alias_note:
                L.append(f"  {c.label}: {c.alias_note}")
            if c.kind == "eb" and c.period > 0.4 * (dec.t.max() - dec.t.min()):
                L.append(tr("dc_few_cycles", c=c.label))
        L += ["", tr("dc_note")]
        self.txt.setPlainText("\n".join(L))
        if dec.components:
            self.tab.selectRow(0)
        else:
            self.show_component(None)

    def show_table(self):
        dec = self.dec
        self.tab.setRowCount(len(dec.components))
        for r, c in enumerate(dec.components):
            vals = [c.label, tr(KIND_TR.get(c.kind, "dc_k_mode")),
                    _fmt_p(c.period, c.sigma_p),
                    f"{c.frequency:.5f}", f"{c.amplitude * 1000:.3f}",
                    f"{c.dbic:.0f}" if c.dbic else "", f"{c.snr:.1f}" if c.snr else "", c.klass, c.note]
            for k, v in enumerate(vals):
                it = QTableWidgetItem(v); it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                self.tab.setItem(r, k, it)
        self.tab.resizeColumnsToContents()
        self._plot_time(); self._plot_spec()

    def _selected(self):
        r = self.tab.currentRow()
        if self.dec is None or r < 0 or r >= len(self.dec.components):
            return None
        return self.dec.components[r]

    def _sel(self):
        self.show_component(self._selected())

    def _plot_time(self):
        dec = self.dec
        t0 = float(np.floor(dec.t.min()))
        self.pl_time.points(dec.t - t0, dec.flux, size=2)
        self.pl_time.line(dec.t - t0, dec.baseline + dec.model(), color="#FFFFFF", width=1, clear=False)
        self.pl_time.setLabel("bottom", f"{tr('time_axis')} − {t0:.0f}")

    def _plot_spec(self):
        dec = self.dec
        T = dec.t.max() - dec.t.min()
        dt = float(np.median(np.diff(dec.t)))
        fmax = min(0.5 / max(dt, 1e-5), 100.0)
        r = dec.residuals
        try:
            fr, amp = dc.amp_spectrum(dec.t, r, 0.5 / T, fmax)
        except Exception:  # noqa: BLE001
            return
        self.pl_spec.line(fr, amp * 1000, color="#B0BEC5")
        import pyqtgraph as pg
        for c in dec.components:
            col = "#FFB74D" if c.kind == "eb" else ("#81C784" if c.kind in ("mode", "periodic") else "#9575CD")
            if c.frequency <= fmax:
                self.pl_spec.addItem(pg.InfiniteLine(pos=c.frequency, angle=90, pen=pg.mkPen(col, style=Qt.DotLine)))

    def show_component(self, c):
        self.cur = c
        if c is None or self.dec is None:
            self.pl_comp.clear(); return
        dec = self.dec
        iso = dec.isolated(c)
        P = c.period; T0 = c.t0 if c.t0 is not None else float(np.floor(dec.t.min()))
        ph = np.mod((dec.t - T0) / P + 0.25, 1.0) - 0.25
        self.pl_comp.points(ph, iso, size=2)
        xx = np.linspace(-0.25, 0.75, 1500)
        grp = dec.group(c)
        model = sum(g.base_curve(T0 + xx * P) for g in grp)
        if c.kind == "eb" and c.sec_lin:
            # tvar po úsekoch: krivka každého úseku (farby od modrej po oranžovú podľa času)
            X, _ = c.lin_X(T0 + xx * P)
            harm = sum((g.base_curve(T0 + xx * P) for g in grp if g is not c), np.zeros(len(xx)))
            keys = sorted(c.sec_lin)
            for i, g in enumerate(keys):
                a = i / max(len(keys) - 1, 1)
                col = "#%02X%02X%02X" % (int(79 + a * (255 - 79)), int(195 - a * (195 - 138)), int(247 - a * (247 - 101)))
                self.pl_comp.line(xx, X @ c.sec_lin[g] + harm, color=col, width=1, clear=False)
        self.pl_comp.line(xx, model, color="#FFFFFF", width=2, clear=False)
        self.pl_comp.setLabel("bottom", f"{tr('phase')}  ({c.label}, P = {P:.6f} d)")

    # ------------------------------------------------------------ akcie
    def to_phase(self):
        """Izolovaná zložka (dáta mínus ostatné zložky) ako nová sada → fázový diagram s jej periódou."""
        c = self._selected()
        if c is None:
            self.mw._err(tr("dc_need_sel")); return
        dec = self.dec; mw = self.mw
        y = dec.isolated_input_units(c)
        if dec.kind_in == "mag":
            t, y0, e, _ = mw.project.combined()
            y = y + float(np.median(y0))
        t = dec.t
        e = None
        ds0 = next((d for d in mw.project.datasets if d.include), None)
        nd = Dataset(name=f"{c.label} (rozklad)", t=t, y=y, e=e, time_system=ds0.time_system if ds0 else "JD_UTC",
                     value_kind=dec.kind_in, source="rozklad")
        nd.color = mw.project.next_color(); nd.history.append(f"izolovaná zložka {c.label}")
        for d in mw.project.datasets:
            d.include = False
        mw.project.add(nd)
        mw._changed()
        mw.set_period(c.period)
        if c.t0 is not None:
            mw.set_t0(c.t0)
        mw.show_tab("phase")

    def to_oc(self):
        c = self._selected()
        if c is None or c.kind != "eb":
            self.mw._err(tr("dc_need_eb")); return
        dec = self.dec
        y = 1.0 + dec.isolated(c)
        e = 1.0 / np.sqrt(np.maximum(dec.w, 1e-12)) * float(np.std(dec.residuals))
        tt = dec.t.copy()
        ms = eb.minima_times(tt, y, e, c.eb)
        if not ms:
            self.mw._err(tr("eb_no_minima")); return
        self.mw.octab.add_minima(ms, c.eb, f"rozklad {c.label}")
        self.mw.show_tab("oc")

    def resid_set(self):
        if self.dec is None:
            return
        dec = self.dec
        fl = 1.0 + dec.residuals
        y = -2.5 * np.log10(np.maximum(fl, 1e-6)) if dec.kind_in == "mag" else fl
        self.mw.add_residual_set(dec.t, y, None, "rezidua rozkladu")

    def export(self):
        if self.dec is None:
            return
        fn, _ = QFileDialog.getSaveFileName(self, tr("dc_export"), "rozklad.csv", "CSV (*.csv)")
        if not fn:
            return
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write("label;kind;P_d;sigma_P;f_cd;T0;amp_relflux;dBIC;SNR;class;note\n")
            for c in self.dec.components:
                fh.write(f"{c.label};{c.kind};{c.period:.9f};{c.sigma_p or ''};{c.frequency:.7f};"
                         f"{'' if c.t0 is None else f'{c.t0:.6f}'};{c.amplitude:.6f};{c.dbic:.1f};"
                         f"{'' if c.snr is None else f'{c.snr:.2f}'};{c.klass};{c.note}\n")
