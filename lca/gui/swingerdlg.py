"""Prepojenie so SWINGERsim: export miním, kriviek a kostry fit YAML; načítanie modelu späť do O−C."""
from __future__ import annotations

import os
import re

import numpy as np
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit, QPushButton, QVBoxLayout)

from ..core import swinger
from ..i18n import tr


class SwingerDialog(QDialog):
    def __init__(self, octab):
        super().__init__(octab)
        self.oct = octab; self.mw = octab.mw
        self.setWindowTitle(tr("sw_title")); self.resize(640, 560)
        v = QVBoxLayout(self)
        lb = QLabel(tr("sw_help")); lb.setWordWrap(True); v.addWidget(lb)
        f = QFormLayout(); v.addLayout(f)
        h = QHBoxLayout()
        self.e_dir = QLineEdit(self.mw.settings.value("sw_dir", "") or self.mw.settings.value("dir", ""))
        b = QPushButton("…"); b.clicked.connect(self._browse); h.addWidget(self.e_dir, 1); h.addWidget(b)
        f.addRow(tr("sw_dir"), h)
        star = self.mw.project.star.name or "star"
        self.e_base = QLineEdit(re.sub(r"[^A-Za-z0-9_+-]+", "_", star).strip("_")); f.addRow(tr("sw_base"), self.e_base)
        self.cmb_pair = QComboBox(); self.cmb_pair.addItems(["A", "B"]); f.addRow(tr("sw_pair"), self.cmb_pair)
        self.cb_append = QCheckBox(tr("sw_append")); f.addRow("", self.cb_append)
        self.cb_lc = QCheckBox(tr("sw_lc")); self.cb_lc.setChecked(True); f.addRow("", self.cb_lc)
        n = sum(int(d.n_active) for d in self.mw.project.datasets if d.include)
        self.s_bin = QDoubleSpinBox(); self.s_bin.setRange(0, 120); self.s_bin.setDecimals(1)
        self.s_bin.setValue(10.0 if n > 20000 else 0.0); self.s_bin.setSuffix(" min"); f.addRow(tr("sw_bin"), self.s_bin)
        self.s_win = QDoubleSpinBox(); self.s_win.setRange(0, 0.25); self.s_win.setDecimals(3); self.s_win.setSingleStep(0.01)
        self.s_win.setValue(0.0); f.addRow(tr("sw_win"), self.s_win)
        self.cb_yaml = QCheckBox(tr("sw_yaml")); self.cb_yaml.setChecked(True); f.addRow("", self.cb_yaml)
        self.s_pb = QDoubleSpinBox(); self.s_pb.setRange(0, 1e5); self.s_pb.setDecimals(7); self.s_pb.setValue(0.0)
        f.addRow(tr("sw_pb"), self.s_pb)
        self.txt = QPlainTextEdit(); self.txt.setReadOnly(True); v.addWidget(self.txt, 1)
        h = QHBoxLayout(); v.addLayout(h)
        b = QPushButton(tr("sw_export")); b.clicked.connect(self.export); h.addWidget(b)
        b = QPushButton(tr("sw_load")); b.clicked.connect(self.load_model); h.addWidget(b)
        h.addStretch(1)
        b = QPushButton(tr("close")); b.clicked.connect(self.accept); h.addWidget(b)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, tr("sw_dir"), self.e_dir.text())
        if d:
            self.e_dir.setText(d)

    def _derived(self):
        fit = getattr(self.oct, "fit", None)
        if fit is None:
            return None, None
        try:
            d = fit.derived(self.oct.s_m12.value())
        except Exception:  # noqa: BLE001
            return None, None
        return d.get("P3"), d.get("e")

    def export(self):
        mw = self.mw; o = self.oct; st = mw.project.star
        folder = self.e_dir.text().strip()
        if not folder or not os.path.isdir(folder):
            mw._err(tr("sw_nodir")); return
        mw.settings.setValue("sw_dir", folder)
        base = self.e_base.text().strip() or "star"
        pair = self.cmb_pair.currentText()
        L = []
        try:
            P, T0, ph = o.s_p.value(), o.s_t0.value(), o.s_ph.value()
            mpath = os.path.join(folder, f"minima_{base}.csv")
            ts = None                       # systém, v ktorom sú minimá naozaj zapísané (→ fit.time_system)
            if o.mins and mw._ts_label() == "?":
                L.append(tr("sw_mixed_ts"))
            elif o.mins:
                n, no_err = swinger.write_minima(mpath, o.mins, pair, mw._ts_label(), st.ra_deg, st.dec_deg, st.name,
                                                 append=self.cb_append.isChecked())
                ts = swinger.file_time_system(mpath)
                L.append(tr("sw_done_min", n=n, f=mpath) + (tr("sw_noerr", n=no_err) if no_err else ""))
            else:
                L.append(tr("sw_nomin"))
            entries = []
            if self.cb_lc.isChecked() and mw.project.datasets:
                hw = self.s_win.value()
                entries, skipped, notes = swinger.write_lcs(folder, base, pair, mw.project, self.s_bin.value(),
                                                            P if P > 0 else None, T0 if P > 0 else None, ph,
                                                            hw if P > 0 else 0.0)
                for x in entries:
                    L.append(tr("sw_done_lc2", n=x["n"], s=x["segments"], b=x["band"], e=f"{x['exposure_min']:g}",
                                k=x["n_sub"], f=x["file"]))
                for name, why, band in skipped:
                    L.append(tr("sw_skip_band", s=name, b=band, l=", ".join(swinger.SW_BANDS)) if why == "band"
                             else tr("sw_skip_empty", s=name))
                for name, what in notes:
                    L.append(tr("sw_exp_unknown", s=name) + (tr("sw_exp_nobin") if what == "unknown_nobin" else ""))
                if not entries:
                    L.append(tr("sw_nolc"))
            if self.cb_yaml.isChecked() and P > 0 and ts is None:
                L.append(tr("sw_noyaml"))
            elif self.cb_yaml.isChecked() and P > 0:
                P3, e = self._derived()
                pairs = {pair: P}
                if self.s_pb.value() > 0:
                    other = "B" if pair == "A" else "A"
                    pairs[other] = self.s_pb.value()
                    pairs = dict(sorted(pairs.items()))
                ypath = os.path.join(folder, f"{base}_fit.yaml")
                ecc = {pair: e} if (e is not None and e > 0) else {}
                lc_all = list(entries)
                if self.cb_append.isChecked():
                    # druhý pár: krivky a excentricity prvého páru z jeho kostry ostanú
                    old = swinger.read_skeleton(ypath)
                    new_files = {os.path.basename(x["file"]) for x in entries}
                    lc_all = [dict(x, file=os.path.join(folder, x["file"])) for x in old["lc"]
                              if x["file"] not in new_files] + lc_all
                    ecc = {**{k: v for k, v in old["e"].items() if k != pair and k in pairs}, **ecc}
                swinger.write_config(ypath, st, pairs, mpath, P3=P3, e=ecc, time_system=ts, lc=lc_all)
                L.append(tr("sw_done_yaml", f=ypath))
                L.append(tr("sw_run", f=os.path.basename(ypath)))
        except Exception as ex:  # noqa: BLE001
            L.append(f"{tr('error')}: {ex}")
        self.txt.setPlainText("\n".join(L))

    def load_model(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("sw_load"), self.e_dir.text(), "CSV (*.csv)")
        if not fn:
            return
        try:
            rows = swinger.read_model(fn)
        except Exception as ex:  # noqa: BLE001
            self.mw._err(str(ex)); return
        pair = self.cmb_pair.currentText()
        sel = [r for r in rows if not r[2] or r[2] == pair]
        if not sel:
            self.mw._err(tr("sw_nopair", p=pair, l=", ".join(sorted({r[2] for r in rows})))); return
        # časy modelu sú BJD_TDB → do časového systému dát projektu (v ňom je O−C)
        target = self.mw._ts_label()
        st = self.mw.project.star
        if target == "?":
            self.mw._err(tr("sw_mixed_ts")); return
        if target != "BJD_TDB":
            from ..core import timesys
            try:
                tt = timesys.convert(np.array([r[0] for r in sel]), "BJD_TDB", target, st.ra_deg, st.dec_deg)
            except ValueError:
                self.mw._err(tr("need_coords")); return
            sel = [(float(t), *r[1:]) for t, r in zip(tt, sel)]
        self.oct.sw_model = sel
        self.oct.refresh()
        npred = sum(r[3] for r in sel)
        self.txt.setPlainText(tr("sw_loaded", n=len(sel) - npred, p=npred, f=fn))
