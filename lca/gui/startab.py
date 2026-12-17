"""Karta Hviezda: údaje z katalógov (VSX, SIMBAD, GCVS, Gaia DR3, TIC), odkazy do databáz
a sťahovanie svetelných kriviek z prehliadok (TESS po sektoroch, ZTF po filtroch, ASAS-SN)."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QPushButton, QScrollArea, QSpinBox, QSplitter,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ..core import catalogs as C, surveys as S, timesys
from ..core.model import Dataset
from ..i18n import tr
from .tabs import _table


def _v(x, fmt="{:.4f}"):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "–"
    return fmt.format(x) if isinstance(x, (int, float)) else str(x)


class StarTab(QWidget):
    def __init__(self, mw):
        super().__init__()
        self.mw = mw; self.products = []
        v = QVBoxLayout(self)
        top = QHBoxLayout(); v.addLayout(top)
        top.addWidget(QLabel(tr("st_name")))
        self.e_name = QLineEdit(mw.project.star.name or ""); top.addWidget(self.e_name, 1)
        top.addWidget(QLabel(tr("st_or_coords")))
        self.e_coords = QLineEdit(self._coord_text()); self.e_coords.setPlaceholderText("02 59 33.5 +03 31 03  /  44.8897 3.5176")
        top.addWidget(self.e_coords, 1)
        self.b_search = QPushButton(tr("st_search")); self.b_search.clicked.connect(self.search); top.addWidget(self.b_search)

        split = QSplitter(Qt.Horizontal); v.addWidget(split, 1)
        # ---- ľavá časť: údaje + odkazy
        lw = QWidget(); lv = QVBoxLayout(lw); lv.setContentsMargins(0, 0, 0, 0)
        g = QGroupBox(tr("st_info")); gl = QVBoxLayout(g)
        self.t_info = _table([tr("st_cat"), tr("st_param"), tr("st_value")])
        self.t_info.setSelectionMode(self.t_info.SelectionMode.ExtendedSelection)
        gl.addWidget(self.t_info)
        h = QHBoxLayout()
        self.b_use_vsx = QPushButton(tr("st_use_vsx")); self.b_use_vsx.clicked.connect(self.use_vsx); h.addWidget(self.b_use_vsx)
        self.b_use_gaia = QPushButton(tr("st_use_gaia")); self.b_use_gaia.clicked.connect(self.use_gaia); h.addWidget(self.b_use_gaia)
        gl.addLayout(h)
        lv.addWidget(g, 3)
        g = QGroupBox(tr("st_links")); gl = QVBoxLayout(g)
        self.lbl_links = QLabel(""); self.lbl_links.setOpenExternalLinks(True); self.lbl_links.setWordWrap(True)
        self.lbl_links.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.lbl_links.setTextInteractionFlags(Qt.TextBrowserInteraction)
        gl.addWidget(self.lbl_links)
        lv.addWidget(g, 1)
        split.addWidget(lw)

        # ---- pravá časť: sťahovanie
        rw = QWidget(); rv = QVBoxLayout(rw); rv.setContentsMargins(0, 0, 0, 0)
        g = QGroupBox("TESS"); gl = QVBoxLayout(g)
        h = QHBoxLayout()
        self.b_tess_list = QPushButton(tr("st_tess_list")); self.b_tess_list.clicked.connect(self.tess_list); h.addWidget(self.b_tess_list)
        self.cb_q0 = QCheckBox(tr("st_q0")); self.cb_q0.setChecked(True); h.addWidget(self.cb_q0)
        h.addStretch(1); gl.addLayout(h)
        self.t_tess = _table([tr("st_get"), tr("st_sector"), tr("st_pipeline"), tr("st_cadence"), tr("st_size")])
        self.t_tess.setSelectionMode(self.t_tess.SelectionMode.NoSelection)
        gl.addWidget(self.t_tess)
        h = QHBoxLayout()
        self.b_tess_get = QPushButton(tr("st_tess_get")); self.b_tess_get.clicked.connect(self.tess_get); h.addWidget(self.b_tess_get)
        b = QPushButton(tr("st_best_only")); b.clicked.connect(self.tess_best_only); h.addWidget(b)
        gl.addLayout(h)
        rv.addWidget(g, 3)

        g = QGroupBox("Kepler"); gl = QVBoxLayout(g)
        h = QHBoxLayout()
        self.b_kep_list = QPushButton(tr("st_kep_list")); self.b_kep_list.clicked.connect(self.kepler_list); h.addWidget(self.b_kep_list)
        self.e_kic = QLineEdit(); self.e_kic.setPlaceholderText("KIC"); self.e_kic.setMaximumWidth(110); h.addWidget(self.e_kic)
        h.addStretch(1); gl.addLayout(h)
        self.t_kep = _table([tr("st_get"), tr("st_quarter"), tr("st_cadence"), tr("st_size")])
        self.t_kep.setSelectionMode(self.t_kep.SelectionMode.NoSelection)
        gl.addWidget(self.t_kep)
        h = QHBoxLayout()
        b = QPushButton(tr("st_kep_get")); b.clicked.connect(self.kepler_get); h.addWidget(b)
        b = QPushButton(tr("st_kep_lc")); b.clicked.connect(lambda: self.kepler_select("LC")); h.addWidget(b)
        b = QPushButton(tr("st_kep_sc")); b.clicked.connect(lambda: self.kepler_select("SC")); h.addWidget(b)
        gl.addLayout(h)
        rv.addWidget(g, 2)
        self.kep_products = []

        g = QGroupBox("ZTF"); f = QFormLayout(g)
        h = QHBoxLayout()
        self.cb_zg = QCheckBox("g"); self.cb_zr = QCheckBox("r"); self.cb_zi = QCheckBox("i")
        for c in (self.cb_zg, self.cb_zr):
            c.setChecked(True)
        for c in (self.cb_zg, self.cb_zr, self.cb_zi):
            h.addWidget(c)
        h.addStretch(1); f.addRow(tr("st_filters"), h)
        self.s_zrad = QDoubleSpinBox(); self.s_zrad.setRange(0.5, 10.0); self.s_zrad.setValue(1.5); self.s_zrad.setDecimals(1)
        f.addRow(tr("st_radius"), self.s_zrad)
        b = QPushButton(tr("st_ztf_get")); b.clicked.connect(self.ztf_get); f.addRow(b)
        rv.addWidget(g)

        g = QGroupBox("ASAS-SN"); gl = QVBoxLayout(g)
        self.b_asassn = QPushButton(tr("st_asassn_get")); self.b_asassn.clicked.connect(self.asassn_get); gl.addWidget(self.b_asassn)
        b = QPushButton(tr("st_asassn_csv")); b.clicked.connect(self.asassn_csv); gl.addWidget(b)
        self.lbl_asassn = QLabel(tr("st_asassn_ok") if S.asassn_available() else tr("st_asassn_missing"))
        self.lbl_asassn.setWordWrap(True); gl.addWidget(self.lbl_asassn)
        rv.addWidget(g)

        g = QGroupBox(tr("st_more")); f = QFormLayout(g)
        h = QHBoxLayout()
        for key, fn in (("st_ps1_get", self.ps1_get), ("st_gaia_get", self.gaia_get), ("st_wasp_get", self.wasp_get)):
            b = QPushButton(tr(key)); b.clicked.connect(fn); h.addWidget(b)
        f.addRow(h)
        h = QHBoxLayout()
        self.e_cut = QLineEdit(); self.e_cut.setPlaceholderText(tr("st_cut_all")); h.addWidget(self.e_cut, 1)
        self.s_cut = QSpinBox(); self.s_cut.setRange(5, 51); self.s_cut.setValue(15); self.s_cut.setSuffix(" px"); h.addWidget(self.s_cut)
        b = QPushButton(tr("st_cut_get")); b.clicked.connect(self.tesscut_get); h.addWidget(b)
        f.addRow(tr("st_cut"), h)
        h = QHBoxLayout()
        self.e_atlas = QLineEdit(self.mw.settings.value("atlas_token", "") or ""); self.e_atlas.setEchoMode(QLineEdit.Password)
        self.e_atlas.setPlaceholderText(tr("st_atlas_token")); h.addWidget(self.e_atlas, 1)
        b = QPushButton(tr("st_atlas_login")); b.clicked.connect(self.atlas_login); h.addWidget(b)
        f.addRow("ATLAS", h)
        h = QHBoxLayout()
        b = QPushButton(tr("st_atlas_get")); b.clicked.connect(self.atlas_get); h.addWidget(b)
        b = QPushButton(tr("st_atlas_file")); b.clicked.connect(self.atlas_file); h.addWidget(b)
        f.addRow(h)
        rv.addWidget(g)
        self.cb_align = QCheckBox(tr("st_auto_align")); self.cb_align.setChecked(True); rv.addWidget(self.cb_align)
        self.lbl_status = QLabel(tr("st_time_note")); self.lbl_status.setWordWrap(True); rv.addWidget(self.lbl_status)
        rv.addStretch(1)
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setWidget(rw)
        split.addWidget(sa); split.setSizes([700, 600])
        self.show_info()

    # ------------------------------------------------------------ pomocné
    def _coord_text(self):
        s = self.mw.project.star
        if s.ra_deg is None or s.dec_deg is None:
            return ""
        return f"{C.fmt_ra(s.ra_deg)}  {C.fmt_dec(s.dec_deg)}"

    def _coords(self):
        s = self.mw.project.star
        txt = self.e_coords.text().strip()
        if txt:
            p = txt.replace(",", " ").split()
            try:
                if len(p) == 2:
                    return float(p[0]), float(p[1])
                if len(p) == 6:
                    return C.parse_ra(" ".join(p[:3])), C.parse_dec(" ".join(p[3:]))
            except ValueError:
                pass
        return s.ra_deg, s.dec_deg

    def _need_coords(self):
        ra, dec = self._coords()
        if ra is None or dec is None:
            self.mw._err(tr("st_need_coords")); return None
        return ra, dec

    def _set_star(self, name=None, ra=None, dec=None):
        s = self.mw.project.star
        if name:
            s.name = name; self.e_name.setText(name); self.mw.e_star.setText(name)
        if ra is not None and dec is not None:
            s.ra_deg, s.dec_deg = ra, dec
            self.e_coords.setText(self._coord_text())
            self.mw.e_ra.setText(C.fmt_ra(ra)); self.mw.e_dec.setText(C.fmt_dec(dec))
        self.mw.project.modified = True; self.mw._update_title()

    # ------------------------------------------------------------ katalógy
    def search(self):
        name = self.e_name.text().strip()
        ra, dec = self._coords()
        if not name and (ra is None or dec is None):
            self.mw._err(tr("st_need_name")); return

        def job(cb):
            info = {}
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(2) as ex:      # VSX a SIMBAD súčasne
                fs = ex.submit(lambda: C.simbad(name=name) if name else C.simbad(ra=ra, dec=dec))
                v = C.vsx(name=name) if name else None
                if (not v or "_error" in v) and ra is not None:
                    v = C.vsx(ra=ra, dec=dec)
                info["VSX"] = v; cb(0.15)
                try:
                    sb = fs.result()
                except Exception as e:      # noqa
                    sb = {"_error": str(e)}
            info["SIMBAD"] = sb; cb(0.3)
            r0, d0 = ra, dec
            for src in (v, sb):
                if (r0 is None or d0 is None) and src and "_error" not in src and src.get("ra") is not None:
                    r0, d0 = src["ra"], src["dec"]
            if (r0 is None or d0 is None) and name:
                # SIMBAD aj VSX nedostupné → meno cez MAST (má vlastnú kópiu výsledkov resolvera)
                m = C.resolve_name(name)
                if m and "_error" not in m and m.get("ra") is not None:
                    info["MAST"] = m
                    r0, d0 = m["ra"], m["dec"]
                    if (not v or "_error" in v):
                        v2 = C.vsx(ra=r0, dec=d0)
                        if v2 and "_error" not in v2:
                            info["VSX"] = v = v2
            if r0 is None:
                return info, None, None
            # GCVS, Gaia a TIC naraz (vlákna) – čas = najpomalší katalóg, nie súčet
            from concurrent.futures import ThreadPoolExecutor
            jobs = {"GCVS": C.gcvs, "Gaia DR3": C.gaia, "TIC": C.tic}
            with ThreadPoolExecutor(len(jobs)) as ex:
                futs = {k: ex.submit(fn, r0, d0) for k, fn in jobs.items()}
                for i, (k, fu) in enumerate(futs.items()):
                    try:
                        info[k] = fu.result()
                    except Exception as e:      # noqa
                        info[k] = {"_error": str(e)}
                    cb(0.3 + 0.7 * (i + 1) / len(futs))
            return info, r0, d0
        self.mw.start_job(job, self._search_done, tr("st_search"))

    def _search_done(self, res):
        info, ra, dec = res
        nm = None
        v = info.get("VSX")
        if v and "_error" not in v:
            nm = v.get("name")
        if not nm and info.get("SIMBAD") and "_error" not in info["SIMBAD"]:
            nm = str(info["SIMBAD"].get("main_id", "")).replace("V* ", "").strip() or None
        if not nm and info.get("MAST") and "_error" not in info["MAST"]:
            nm = str(info["MAST"].get("name", "")).replace("V* ", "").strip() or None
        self._set_star(nm if not self.e_name.text().strip() else self.e_name.text().strip(), ra, dec)
        s = self.mw.project.star
        s.info = {k: v for k, v in info.items() if v is not None}
        if v and "_error" not in v:
            s.var_type = v.get("type") or ""; s.catalog_period = v.get("period"); s.catalog_epoch = v.get("epoch")
        self.show_info()

    def show_info(self):
        s = self.mw.project.star
        rows = []
        info = s.info or {}
        lab = {
            "VSX": [("name", tr("st_p_name")), ("type", tr("st_p_type")), ("period", tr("st_p_period")),
                    ("epoch", tr("st_p_epoch")), ("max", "max"), ("min", "min"), ("sptype", tr("st_p_sp")),
                    ("ecl_dur", tr("st_p_ecldur")), ("auid", "AUID")],
            "MAST": [("name", tr("st_p_name")), ("otype", tr("st_p_otype")), ("resolver", tr("st_resolved_mast"))],
            "SIMBAD": [("main_id", tr("st_p_name")), ("otype", tr("st_p_otype")), ("sptype", tr("st_p_sp")),
                       ("V", "V"), ("B", "B"), ("plx", "π [mas]"), ("rv", "RV [km/s]")],
            "GCVS": [("name", tr("st_p_name")), ("type", tr("st_p_type")), ("period", tr("st_p_period")),
                     ("epoch", tr("st_p_epoch")), ("max", "max"), ("min1", "min I"), ("min2", "min II"), ("sptype", tr("st_p_sp"))],
            "Gaia DR3": [("source_id", "source_id"), ("G", "G"), ("bp_rp", "BP−RP"), ("plx", "π [mas]"),
                         ("dist_pc", tr("st_p_dist")), ("M_G", "M_G"), ("ruwe", "RUWE"), ("teff", "Teff [K]"),
                         ("logg", "log g"), ("radius", "R [R☉]"), ("mass", "M [M☉]"), ("lum", "L [L☉]"),
                         ("var_flag", tr("st_p_varflag")), ("vari_class", tr("st_p_gclass")),
                         ("vari_score", tr("st_p_gscore")), ("eb_period", tr("st_p_gebp")), ("puls_period", tr("st_p_gpp"))],
            "TIC": [("tic", "TIC"), ("Tmag", "Tmag"), ("Vmag", "V"), ("Teff", "Teff [K]"), ("rad", "R [R☉]"),
                    ("mass", "M [M☉]"), ("d", tr("st_p_dist")), ("contratio", tr("st_p_contam"))],
        }
        for cat, d in info.items():
            if not d:
                continue
            if "_error" in d:
                rows.append((cat, tr("error"), d["_error"])); continue
            for key, name in lab.get(cat, []):
                if key in d and d[key] not in (None, ""):
                    val = d[key]
                    fmt = "{:.7f}" if key in ("period", "eb_period", "puls_period") else (
                        "{:.5f}" if key == "epoch" else ("{:.0f}" if key in ("tic",) else "{:.4g}"))
                    rows.append((cat, name, _v(val, fmt)))
        if s.ra_deg is not None:
            rows.insert(0, ("", "RA / Dec (J2000)", f"{C.fmt_ra(s.ra_deg)}  {C.fmt_dec(s.dec_deg)}   ({s.ra_deg:.5f}, {s.dec_deg:+.5f})"))
        self.t_info.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.t_info.setItem(r, c, QTableWidgetItem(str(val)))
        links = C.links(s.name, s.ra_deg, s.dec_deg)
        self.lbl_links.setText("  ·  ".join(f'<a href="{u}" style="color:#4FC3F7">{n}</a>' for n, u in links)
                               or tr("st_links_hint"))

    def use_vsx(self):
        s = self.mw.project.star; v = (s.info or {}).get("VSX") or (s.info or {}).get("GCVS")
        if not v or "_error" in v or not v.get("period"):
            self.mw._err(tr("st_no_period")); return
        self.mw.set_period(v["period"])
        if v.get("epoch"):
            self.mw.set_t0(v["epoch"] if v["epoch"] > 2.4e6 else v["epoch"] + 2400000.0)
        self.mw.show_tab("phase")

    def use_gaia(self):
        g = (self.mw.project.star.info or {}).get("Gaia DR3") or {}
        p = g.get("eb_period") or g.get("puls_period")
        if not p:
            self.mw._err(tr("st_no_period")); return
        self.mw.set_period(p, auto_t0=True)
        self.mw.show_tab("phase")

    # ------------------------------------------------------------ prehliadky
    def _target_system(self):
        systems = {d.time_system for d in self.mw.project.datasets}
        return systems.pop() if len(systems) == 1 else "BJD_TDB"

    def _add_sets(self, items):
        """items: list (name, t_bjd, mag, err, band, source, color[, extra]); extra = info z čítania
        (exposure_s = doba bodu, time_note = poznámka k času) – ide do sady a jej histórie."""
        ra, dec = self._coords()
        target = self._target_system()
        n = 0
        old = list(self.mw.project.datasets); new = []
        for it in items:
            name, t, m, e, band, src, col = it[:7]
            extra = it[7] if len(it) > 7 and isinstance(it[7], dict) else {}
            if len(t) == 0:
                continue
            tt = timesys.convert(t, "BJD_TDB", target, ra, dec) if target != "BJD_TDB" else t
            d = Dataset(name=name, t=tt, y=m, e=e, time_system=target, value_kind="mag", band=band, source=src, color=col,
                        exposure_s=extra.get("exposure_s"))
            d.history.append(f"{src}: {len(t)} b.")
            if extra.get("time_note"):
                d.history.append(str(extra["time_note"]))
            self.mw.project.add(d); n += 1; new.append(d)
        if n and self.cb_align.isChecked():
            self._auto_align(old, new)
        if n:
            self.mw._auto_range(); self.mw._changed()
        self.lbl_status.setText(tr("st_added", n=n, ts=target))

    def _auto_align(self, old, new):
        """Zarovná nové sady na najväčšiu existujúcu (alebo najväčšiu novú) – model, ak je známa perióda."""
        from ..core import normalize as nz
        old = [d for d in old if d.n_active > 0]
        if old:
            sets = [max(old, key=lambda d: d.n_active)] + new; ref = 0
        else:
            sets = new; ref = nz.choose_reference([d.n_active for d in sets])
        if len(sets) < 2:
            return
        mw = self.mw
        use_model = bool(mw.period) and mw.s_period.value() > 0
        try:
            mw.apply_normalization(sets, ref, use_model, True, 5.0, False)
        except Exception:  # noqa: BLE001
            pass

    def tess_list(self):
        rc = self._need_coords()
        if rc is None:
            return
        ra, dec = rc
        tic = ((self.mw.project.star.info or {}).get("TIC") or {}).get("tic")

        def job(cb):
            if not tic:
                t = C.tic(ra, dec); tid = t.get("tic") if t and "_error" not in t else None
            else:
                tid = tic
            cb(0.3)
            return S.tess_products(ra, dec, tid)
        self.mw.start_job(job, self._tess_listed, tr("st_tess_list"))

    def _tess_listed(self, prods):
        self.products = prods
        self.t_tess.setRowCount(len(prods))
        for r, p in enumerate(prods):
            it = QTableWidgetItem(); it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled); it.setCheckState(Qt.Unchecked)
            self.t_tess.setItem(r, 0, it)
            for c, val in enumerate((str(p["sector"]), p["pipeline"], f"{p['exptime']} s", f"{p['size'] / 1e6:.1f} MB"), 1):
                self.t_tess.setItem(r, c, QTableWidgetItem(val))
        self.tess_best_only()
        self.lbl_status.setText(tr("st_tess_n", n=len(prods), s=len({p['sector'] for p in prods})))

    def tess_best_only(self):
        """Pre každý sektor označí najlepší produkt: SPOC 120 s > TESS-SPOC > QLP (20 s sa vynechá – veľké súbory)."""
        best = {}
        rank = {"SPOC": 0, "TESS-SPOC": 1, "QLP": 2}
        for i, p in enumerate(self.products):
            if p["exptime"] == 20:
                continue
            k = (rank[p["pipeline"]], p["exptime"])
            if p["sector"] not in best or k < best[p["sector"]][0]:
                best[p["sector"]] = (k, i)
        chosen = {i for _, i in best.values()}
        for r in range(self.t_tess.rowCount()):
            self.t_tess.item(r, 0).setCheckState(Qt.Checked if r in chosen else Qt.Unchecked)

    def tess_get(self):
        sel = [p for r, p in enumerate(self.products) if self.t_tess.item(r, 0).checkState() == Qt.Checked]
        if not sel:
            self.mw._err(tr("st_nothing")); return
        q0 = self.cb_q0.isChecked()
        name = self.mw.project.star.name or "TESS"

        def job(cb):
            out = []
            for i, p in enumerate(sel):
                path = S.download_tess(p)
                t, m, e, info = S.read_tess_fits(path, quality_zero=q0)
                col = S.TESS_COLORS[p["sector"] % len(S.TESS_COLORS)]
                out.append((f"{name} TESS s{p['sector']} {p['pipeline']} {p['exptime']}s", t, m, e, "TESS",
                            f"TESS {p['pipeline']}", col, {"exposure_s": info.get("exposure_s") or p.get("exptime") or None}))
                cb((i + 1) / len(sel))
            return out
        self.mw.start_job(job, self._add_sets, tr("st_tess_get"))

    def kepler_list(self):
        rc = self._coords()
        txt = self.e_kic.text().strip().upper().replace("KIC", "").strip()
        kic = int(txt) if txt.isdigit() else None
        if kic is None:
            kic = ((self.mw.project.star.info or {}).get("TIC") or {}).get("kic")
        if kic is None and (rc is None or rc[0] is None):
            self.mw._err(tr("st_need_coords")); return
        ra, dec = rc if rc else (None, None)

        def job(cb):
            return S.kepler_products(ra, dec, kic)
        self.mw.start_job(job, self._kepler_listed, tr("st_kep_list"))

    def _kepler_listed(self, prods):
        self.kep_products = prods
        self.t_kep.setRowCount(len(prods))
        for r, p in enumerate(prods):
            it = QTableWidgetItem(); it.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled); it.setCheckState(Qt.Unchecked)
            self.t_kep.setItem(r, 0, it)
            for c, val in enumerate((f"Q{p['quarter']}", f"{p['cadence']} {p['exptime']} s", f"{p['size'] / 1e6:.1f} MB"), 1):
                self.t_kep.setItem(r, c, QTableWidgetItem(val))
        if prods:
            self.e_kic.setText(str(prods[0]["kic"]))
        self.kepler_select("LC")
        nq = len({p['quarter'] for p in prods})
        self.lbl_status.setText(tr("st_kep_n", n=len(prods), q=nq) if prods else tr("st_kep_none"))

    def kepler_select(self, cad):
        for r, p in enumerate(self.kep_products):
            self.t_kep.item(r, 0).setCheckState(Qt.Checked if p["cadence"] == cad else Qt.Unchecked)

    def kepler_get(self):
        sel = [p for r, p in enumerate(self.kep_products) if self.t_kep.item(r, 0).checkState() == Qt.Checked]
        if not sel:
            self.mw._err(tr("st_nothing")); return
        q0 = self.cb_q0.isChecked()
        name = self.mw.project.star.name or f"KIC {sel[0]['kic']}"

        def job(cb):
            out = []
            for i, p in enumerate(sel):
                path = S.download_kepler(p)
                t, m, e, info = S.read_tess_fits(path, quality_zero=q0)
                q = info.get("quarter") if info.get("quarter") is not None else p["quarter"]
                col = S.KEPLER_COLORS[int(q) % len(S.KEPLER_COLORS)]
                tag = f"Q{q}" + (f" {p['stamp'][:8]}" if p["cadence"] == "SC" else "")
                out.append((f"{name} Kepler {tag} {p['cadence']}", t, m, e, "Kp", f"Kepler {p['cadence']}", col,
                            {"exposure_s": info.get("exposure_s") or p.get("exptime") or None}))
                cb((i + 1) / len(sel))
            return out
        self.mw.start_job(job, self._add_sets, tr("st_kep_get"))

    def ztf_get(self):
        rc = self._need_coords()
        if rc is None:
            return
        ra, dec = rc
        bands = tuple(b for b, c in (("g", self.cb_zg), ("r", self.cb_zr), ("i", self.cb_zi)) if c.isChecked())
        rad = self.s_zrad.value(); name = self.mw.project.star.name or "ZTF"

        def job(cb):
            res = S.ztf(ra, dec, rad, bands)
            cb(1.0)
            out = []
            for (fc, oid), (t, m, e, info) in sorted(res.items()):
                out.append((f"{name} ZTF {fc[1:]} {oid[-6:]}", t, m, e, f"ZTF {fc[1:]}", "ZTF", S.ZTF_COLORS.get(fc, "#FFFFFF")))
            return out
        self.mw.start_job(job, self._add_ztf, "ZTF")

    def _add_ztf(self, items):
        if not items:
            self.lbl_status.setText(tr("st_none_found")); return
        self._add_sets(items)

    def asassn_get(self):
        if not S.asassn_available():
            self.mw._err(tr("st_asassn_missing")); return
        rc = self._need_coords()
        if rc is None:
            return
        ra, dec = rc; name = self.mw.project.star.name or "ASAS-SN"

        def job(cb):
            res = S.asassn(ra, dec)
            return [(f"{name} ASAS-SN {f}", t, m, e, f, "ASAS-SN", S.ASASSN_COLORS.get(f, "#FFCC80"))
                    for f, (t, m, e, info) in res.items()]
        self.mw.start_job(job, self._add_ztf, "ASAS-SN")

    def asassn_csv(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("st_asassn_csv"), self.mw.settings.value("dir", ""), "CSV (*.csv *.txt)")
        if not fn:
            return
        ra, dec = self._coords()
        try:
            with open(fn, "r", encoding="utf-8", errors="replace") as fh:
                res = S.parse_asassn_csv(fh.read(), ra, dec)
        except Exception as e:      # noqa: BLE001
            self.mw._err(e); return
        if ra is None:
            self.mw._err(tr("st_asassn_nocoord"))
        name = self.mw.project.star.name or "ASAS-SN"
        self._add_ztf([(f"{name} ASAS-SN {f}", t, m, e, f, "ASAS-SN", S.ASASSN_COLORS.get(f, "#FFCC80"))
                       for f, (t, m, e, info) in res.items()])

    # ------------------------------------------------------------ ďalšie prehliadky (v0.9)
    def _survey_job(self, title, fetch, label, colors, src):
        rc = self._need_coords()
        if rc is None:
            return
        ra, dec = rc; name = self.mw.project.star.name or src

        def job(cb):
            res = fetch(ra, dec, cb)
            cb(1.0)
            out = []
            for i, (k, (t, m, e, info)) in enumerate(sorted(res.items())):
                col = colors.get(k) if isinstance(colors, dict) else colors[i % len(colors)]
                out.append((f"{name} {label(k, info)}", t, m, e, str(info.get("filter", k)), src, col or "#FFFFFF",
                            {"exposure_s": info.get("exposure_s"), "time_note": info.get("time_note")}))
            return out
        self.mw.start_job(job, self._add_ztf, title)

    def ps1_get(self):
        self._survey_job("Pan-STARRS", lambda ra, dec, cb: S.panstarrs(ra, dec), lambda k, i: f"PS1 {k}",
                         S.PS1_COLORS, "Pan-STARRS1")

    def gaia_get(self):
        self._survey_job("Gaia DR3", lambda ra, dec, cb: S.gaia_epoch(ra, dec), lambda k, i: f"Gaia {k}",
                         S.GAIA_COLORS, "Gaia DR3")

    def wasp_get(self):
        self._survey_job("SuperWASP", lambda ra, dec, cb: S.superwasp(ra, dec), lambda k, i: f"SuperWASP cam{k}",
                         S.WASP_COLORS, "SuperWASP")

    def tesscut_get(self):
        txt = self.e_cut.text().strip(); size = self.s_cut.value(); q0 = self.cb_q0.isChecked()

        def fetch(ra, dec, cb):
            secs = [int(x) for x in txt.replace(";", ",").replace(" ", ",").split(",") if x.strip().isdigit()] \
                if txt else S.tesscut_sectors(ra, dec)
            out = {}
            for i, sec in enumerate(secs):
                for fp in S.tesscut_download(ra, dec, sec, size):
                    t, m, e, info = S.tesscut_photometry(fp, ra, dec, quality_zero=q0)
                    if len(t):
                        info["filter"] = "TESS"
                        out[f"s{sec}"] = (t, m, e, info)
                cb((i + 1) / max(len(secs), 1))
            return out
        self._survey_job("TESSCut", fetch, lambda k, i: f"TESSCut {k} ({i.get('n_ap')} px)", S.TESS_COLORS, "TESSCut")

    def atlas_login(self):
        user, ok = QInputDialog.getText(self, "ATLAS", tr("st_atlas_user"))
        if not ok or not user:
            return
        pw, ok = QInputDialog.getText(self, "ATLAS", tr("st_atlas_pw"), QLineEdit.Password)
        if not ok or not pw:
            return
        try:
            tok = S.atlas_token(user, pw)
        except Exception as e:  # noqa: BLE001
            self.mw._err(e); return
        self.e_atlas.setText(tok); self.mw.settings.setValue("atlas_token", tok)
        self.lbl_status.setText(tr("st_atlas_ok"))

    def atlas_get(self):
        tok = self.e_atlas.text().strip()
        if not tok:
            self.mw._err(tr("st_atlas_need")); return
        self.mw.settings.setValue("atlas_token", tok)
        self._survey_job("ATLAS", lambda ra, dec, cb: S.atlas(ra, dec, tok, cb=cb), lambda k, i: f"ATLAS {k}",
                         S.ATLAS_COLORS, "ATLAS")

    def atlas_file(self):
        fn, _ = QFileDialog.getOpenFileName(self, tr("st_atlas_file"), self.mw.settings.value("dir", ""),
                                            "ATLAS (*.txt *.csv *.dat);;* (*)")
        if not fn:
            return
        ra, dec = self._coords()
        try:
            with open(fn, "r", encoding="utf-8", errors="replace") as fh:
                res = S.parse_atlas(fh.read(), ra, dec)
        except Exception as e:  # noqa: BLE001
            self.mw._err(e); return
        name = self.mw.project.star.name or "ATLAS"
        self._add_ztf([(f"{name} ATLAS {k}", t, m, e, k, "ATLAS", S.ATLAS_COLORS.get(k, "#FFFFFF"))
                       for k, (t, m, e, info) in res.items()])
