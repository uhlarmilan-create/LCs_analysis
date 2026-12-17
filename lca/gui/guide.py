"""Navádzanie používateľa: úvodná karta Přehled (pracovný postup, stav projektu, ďalší krok)
a skladateľné panely „Co zde mohu dělat“ nad každou kartou. Texty CZ/EN."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)

from ..i18n import language, tr

# key -> {"cs": (nadpis, súhrn, [čo sa dá], [postup]), "en": (...)}
GUIDE = {
    "star": {
        "cs": ("Hvězda a přehlídky",
               "Najděte hvězdu v katalozích a stáhněte její světelné křivky z přehlídek.",
               ["Údaje z VSX, GCVS, SIMBAD, Gaia DR3 a TIC (typ, perioda, epocha, vzdálenost, kontaminace)",
                "Stažení TESS po sektorech (SPOC, TESS-SPOC, QLP) i vlastní fotometrie z FFI (TESSCut)",
                "ZTF, ASAS-SN, Gaia epochy, SuperWASP, Pan-STARRS, ATLAS",
                "Automatické sjednocení časů na BJD_TDB a zarovnání sad bez posunu v Y",
                "Typ hvězdy z katalogu se použije při určení periody (zákrytové → 2P)"],
               ["Napište jméno (např. MN Boo) nebo souřadnice a dejte Hledat v katalozích",
                "Najít sektory TESS → vybrat → Stáhnout; případně další přehlídky",
                "Pokračujte na kartě Periodogram nebo Robustní analýza"]),
        "en": ("Star and surveys",
               "Look the star up in catalogues and download its light curves from surveys.",
               ["Data from VSX, GCVS, SIMBAD, Gaia DR3 and TIC (type, period, epoch, distance, contamination)",
                "TESS download per sector (SPOC, TESS-SPOC, QLP) and own photometry from FFIs (TESSCut)",
                "ZTF, ASAS-SN, Gaia epochs, SuperWASP, Pan-STARRS, ATLAS",
                "Times unified to BJD_TDB and sets aligned without Y offsets automatically",
                "The catalogue type is used when determining the period (eclipsing → 2P)"],
               ["Type a name (e.g. MN Boo) or coordinates and press Search catalogues",
                "Find TESS sectors → select → Download; optionally other surveys",
                "Continue in the Periodogram or Robust analysis tab"]),
    },
    "data": {
        "cs": ("Data",
               "Prohlédněte si měření v čase a připravte je pro analýzu.",
               ["Posun, zoom, výběr a deaktivace bodů myší (nástroje nad grafem)",
                "Úpravy: odstranění trendu, odlehlých bodů, binování, převod času (HJD/BJD/JD)",
                "Normalizace sad: medián (jako lightkurve), společný model fáze, nebo model + plynulý trend v čase (TESS)",
                "Historie úprav každé sady a návrat k původním datům"],
               ["Zkontrolujte, zda všechny sady leží na sobě (jinak Úpravy → Normalizovat)",
                "Vyřaďte zjevně špatné body nástrojem Výběr → Deaktivovat",
                "Pokračujte periodogramem"]),
        "en": ("Data",
               "Inspect the measurements in time and prepare them for analysis.",
               ["Pan, zoom, select and deactivate points with the mouse (tools above the plot)",
                "Edit: detrend, outliers, binning, time conversion (HJD/BJD/JD)",
                "Normalize sets: median (like lightkurve), common phase model, or model + smooth trend in time (TESS)",
                "Edit history of every set and restore to original data"],
               ["Check that all sets overlap (otherwise Edit → Normalize)",
                "Remove obviously bad points with Select → Deactivate",
                "Continue with the periodogram"]),
    },
    "period": {
        "cs": ("Periodogram",
               "Hledání periody jednou metodou a kontrola jejích chyb.",
               ["10 metod: GLS, víceharmonický GLS, ANOVA, BGLS, DFT, PDM, AoV, Lafler–Kinman, BLS, CLEAN",
                "Spektrální okno (aliasy), chyby periody, bootstrap, FAP",
                "U dvojhvězd program sám nabídne 2P, když periodogram najde polovinu (podle typu z katalogu, střídání minim a tvaru)"],
               ["Vyberte metodu (pro zákrytové PDM nebo BLS, pro pulzace GLS) a stiskněte F5",
                "Zkontrolujte fázový diagram; P × 2 / P ÷ 2 přepne periodu",
                "Pro jistotu spusťte Robustní analýzu"]),
        "en": ("Periodogram",
               "Find the period with one method and check its uncertainty.",
               ["10 methods: GLS, multi-harmonic GLS, ANOVA, BGLS, DFT, PDM, AoV, Lafler–Kinman, BLS, CLEAN",
                "Spectral window (aliases), period errors, bootstrap, FAP",
                "For binaries the program offers 2P when the periodogram finds half (catalogue type, alternating minima, shape)"],
               ["Pick a method (PDM or BLS for eclipsing, GLS for pulsators) and press F5",
                "Check the phase diagram; P × 2 / P ÷ 2 switches the period",
                "Run the Robust analysis to be sure"]),
    },
    "phase": {
        "cs": ("Fázový diagram",
               "Data složená s periodou, model křivky a rezidua.",
               ["Modely: Fourier, zákrytový (fenomenologický), adaptivní spline",
                "Barvy podle sady, úseku (orbity TESS, noci) nebo času – je vidět, zda se tvar mění",
                "Model po úsecích, když se tvar mění (skvrny, O'Connellův jev)",
                "Jemné ladění periody posuvníkem, T0 = minimum světla, rezidua jako nová sada",
                "Zarovnat sady: všechny sektory a oběhy na jednu křivku (společný model + trend v čase)"],
               ["Leží-li oběhy v pásech nad sebou (TESS u jasné hvězdy), stiskněte Zarovnat sady",
                "Zkontrolujte, že rezidua jsou bez struktury",
                "Pokud upozornění hlásí změnu tvaru, zkuste Zarovnat nebo Model po úsecích",
                "Pro zákrytové pokračujte na Model zákrytů a O−C"]),
        "en": ("Phase diagram",
               "Data folded with the period, light-curve model and residuals.",
               ["Models: Fourier, eclipsing (phenomenological), adaptive spline",
                "Colours by set, segment (TESS orbits, nights) or time – shows whether the shape changes",
                "Per-segment model when the shape changes (spots, O'Connell effect)",
                "Period fine-tuning slider, T0 = light minimum, residuals as a new set",
                "Align sets: all sectors and cycles on one curve (common model + trend in time)"],
               ["If the cycles lie in stacked bands (TESS, bright star), press Align sets",
                "Check that the residuals show no structure",
                "If the warning reports a shape change, try Align or Per-segment model",
                "For eclipsing binaries continue with Eclipse model and O−C"]),
    },
    "robust": {
        "cs": ("Robustní analýza",
               "Více nezávislých metod najednou a rozhodnutí mezi P, 2P a P/2.",
               ["Hlasování metod, BIC, křížová validace po časových blocích",
                "Test dvojhvězdy: střídání minim po úsecích, tvar křivky, typ z katalogu",
                "Varování na aliasy přes spektrální okno, ukázky fázových diagramů pro P/2, P, 2P"],
               ["Spusťte robustní analýzu", "Přečtěte si zdůvodnění vpravo dole", "Použít periodu → fázový diagram"]),
        "en": ("Robust analysis",
               "Several independent methods at once and a decision between P, 2P and P/2.",
               ["Method voting, BIC, block cross-validation",
                "Binary test: alternating minima per segment, light-curve shape, catalogue type",
                "Alias warnings from the spectral window, phase previews for P/2, P, 2P"],
               ["Run the robust analysis", "Read the reasoning at the bottom right", "Use period → phase diagram"]),
    },
    "freq": {
        "cs": ("Frekvence (prewhitening)",
               "Více period v jedné křivce: pulzace, více módů, kombinace.",
               ["Postupné hledání frekvencí v reziduích a společný nelineární fit",
                "Významnost (S/N), harmonické a kombinační frekvence",
                "Odečtení ostatních frekvencí ve fázovém diagramu"],
               ["Nastavte počet frekvencí a S/N", "Spusťte prewhitening", "Kliknutím na frekvenci ji zobrazíte ve fázi"]),
        "en": ("Frequencies (prewhitening)",
               "Several periods in one light curve: pulsations, multiple modes, combinations.",
               ["Iterative search in residuals and a joint non-linear fit",
                "Significance (S/N), harmonics and combination frequencies",
                "Subtract the other frequencies in the phase diagram"],
               ["Set the number of frequencies and S/N", "Run prewhitening", "Click a frequency to show it in phase"]),
    },
    "eb": {
        "cs": ("Model zákrytů",
               "Fyzikálně motivovaný model zákrytové dvojhvězdy místo desítek harmonických.",
               ["Mikuláškův model (2015) a NAV (Andronov 2012): šířky, hloubky a tvar zákrytů",
                "Fit periody a T0, časy minim jednotlivých zákrytů s chybami",
                "Minima rovnou do karty O−C"],
               ["Nastavte periodu ve fázovém diagramu", "Fit modelu", "Minima → O−C"]),
        "en": ("Eclipse model",
               "A physically motivated eclipsing-binary model instead of dozens of harmonics.",
               ["Mikulášek model (2015) and NAV (Andronov 2012): eclipse widths, depths and shape",
                "Fit of period and T0, individual minima times with errors",
                "Minima straight to the O−C tab"],
               ["Set the period in the phase diagram", "Fit the model", "Minima → O−C"]),
    },
    "oc": {
        "cs": ("O−C",
               "Změny periody z časů minim a předpovědi minim.",
               ["Minima z modelu, souboru, schránky nebo VarAstro (O−C Gate, CSV/Excel)",
                "Lineární a kvadratická efemerida, třetí těleso (LTTE), apsidální pohyb; srovnání podle BIC",
                "Předpověď minim s chybou a viditelností z vašeho místa"],
               ["Přidejte minima", "Zvolte model a Fit", "Předpověď minim pro plánování pozorování"]),
        "en": ("O−C",
               "Period changes from minima times and minima predictions.",
               ["Minima from the model, file, clipboard or VarAstro (O−C Gate, CSV/Excel)",
                "Linear and quadratic ephemeris, third body (LTTE), apsidal motion; BIC comparison",
                "Minima prediction with uncertainty and visibility from your site"],
               ["Add minima", "Choose a model and Fit", "Predict minima to plan observations"]),
    },
    "decomp": {
        "cs": ("Rozklad",
               "Rozložení křivky na složky: dvě zákrytové dvojice (2+2), pulzace, trend.",
               ["Automatické hledání složek s BIC (červený šum), vázané harmonické a kombinace",
                "Parametry po sektorech (LTTE, změna hloubky), škála amplitudy po filtrech",
                "Izolovaná složka jako nová sada, minima každé dvojice do O−C"],
               ["Volitelně zadejte známé periody", "Spusťte rozklad", "Prohlédněte izolované složky"]),
        "en": ("Decomposition",
               "Split the light curve into components: two eclipsing pairs (2+2), pulsations, trend.",
               ["Automatic component search with BIC (red noise), bound harmonics and combinations",
                "Per-sector parameters (LTTE, depth change), amplitude scale per filter",
                "Isolated component as a new set, minima of each pair to O−C"],
               ["Optionally enter known periods", "Run the decomposition", "Inspect the isolated components"]),
    },
}


def _g(key):
    return GUIDE[key]["cs" if language() == "cs" else "en"]


class GuideBanner(QFrame):
    """Skladateľný panel nad kartou: nadpis + jedna veta; po rozbalení „Co zde mohu dělat“ a postup."""

    def __init__(self, key, mw):
        super().__init__()
        self.key, self.mw = key, mw
        self.setObjectName("guide")
        title, summary, can, steps = _g(key)
        v = QVBoxLayout(self); v.setContentsMargins(12, 8, 12, 8); v.setSpacing(4)
        h = QHBoxLayout(); v.addLayout(h)
        lt = QLabel(f"<b>{title}</b> &nbsp; <span style='color:#aab2c0'>{summary}</span>")
        lt.setWordWrap(True); h.addWidget(lt, 1)
        self.b_more = QPushButton(tr("g_more")); self.b_more.setObjectName("flat"); self.b_more.setCheckable(True)
        self.b_more.toggled.connect(self._toggle); h.addWidget(self.b_more)
        b = QPushButton(tr("g_hide")); b.setObjectName("flat"); b.clicked.connect(self._hide); h.addWidget(b)
        self.body = QLabel(
            f"<b>{tr('g_can')}</b><ul style='margin:2px'>" + "".join(f"<li>{x}</li>" for x in can) + "</ul>"
            f"<b>{tr('g_steps')}</b><ol style='margin:2px'>" + "".join(f"<li>{x}</li>" for x in steps) + "</ol>")
        self.body.setWordWrap(True); self.body.setTextFormat(Qt.RichText); self.body.hide()
        v.addWidget(self.body)
        self.setVisible(str(mw.settings.value("guides", "true")).lower() == "true")

    def _toggle(self, on):
        self.body.setVisible(on)
        self.b_more.setText(tr("g_less") if on else tr("g_more"))

    def _hide(self):
        self.hide()
        self.mw.statusBar().showMessage(tr("g_hidden_hint"), 8000)


def with_guide(key, widget, mw):
    """Obalí kartu panelom s návodom."""
    w = QWidget(); v = QVBoxLayout(w); v.setContentsMargins(0, 0, 0, 0); v.setSpacing(4)
    gb = GuideBanner(key, mw); v.addWidget(gb)
    v.addWidget(widget, 1)
    w.guide = gb
    return w


# ------------------------------------------------------------------ úvodná karta
class OverviewTab(QWidget):
    """Prehľad: stav projektu, odporúčaný ďalší krok a pracovný postup s odkazmi na karty."""

    STEPS = ("star", "data", "period", "phase", "eb", "oc", "decomp")

    def __init__(self, mw):
        super().__init__()
        self.mw = mw
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea(); sa.setWidgetResizable(True); sa.setFrameShape(QFrame.NoFrame); outer.addWidget(sa)
        inner = QWidget(); sa.setWidget(inner)
        self.v = QVBoxLayout(inner); self.v.setContentsMargins(24, 18, 24, 18); self.v.setSpacing(14)
        self.lbl_head = QLabel(); self.lbl_head.setObjectName("h1"); self.v.addWidget(self.lbl_head)
        self.lbl_sub = QLabel(); self.lbl_sub.setObjectName("muted"); self.lbl_sub.setWordWrap(True); self.v.addWidget(self.lbl_sub)
        # ďalší krok
        self.next = QFrame(); self.next.setObjectName("cardAccent")
        hn = QHBoxLayout(self.next); hn.setContentsMargins(16, 12, 16, 12)
        self.lbl_next = QLabel(); self.lbl_next.setWordWrap(True); hn.addWidget(self.lbl_next, 1)
        self.b_next = QPushButton(); self.b_next.setObjectName("primary"); hn.addWidget(self.b_next)
        self._next_key = "star"
        self.b_next.clicked.connect(lambda: self.mw.open_tab(self._next_key))
        self.v.addWidget(self.next)
        # automatický postup jedným klikom
        self.auto = QFrame(); self.auto.setObjectName("card")
        va = QVBoxLayout(self.auto); va.setContentsMargins(16, 12, 16, 12)
        ha = QHBoxLayout(); va.addLayout(ha)
        la = QLabel(tr("ov_auto_text")); la.setWordWrap(True); ha.addWidget(la, 1)
        self.cb_auto_p = QCheckBox(tr("ov_auto_p")); self.cb_auto_p.setToolTip(tr("ov_auto_p_tip")); ha.addWidget(self.cb_auto_p)
        self.b_auto = QPushButton(tr("ov_auto")); self.b_auto.setObjectName("primary"); ha.addWidget(self.b_auto)
        self.b_auto.clicked.connect(lambda: self.auto_run())
        self.lbl_auto = QLabel(); self.lbl_auto.setWordWrap(True); self.lbl_auto.setTextFormat(Qt.RichText)
        self.lbl_auto.setTextInteractionFlags(Qt.TextSelectableByMouse); self.lbl_auto.hide(); va.addWidget(self.lbl_auto)
        self.v.addWidget(self.auto)
        # postup
        lab = QLabel(tr("ov_workflow")); lab.setObjectName("h2"); self.v.addWidget(lab)
        self.grid = QGridLayout(); self.grid.setSpacing(12); self.v.addLayout(self.grid)
        self.cards = {}
        for i, key in enumerate(self.STEPS):
            c = QFrame(); c.setObjectName("card"); c.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            cv = QVBoxLayout(c); cv.setContentsMargins(14, 12, 14, 12); cv.setSpacing(6)
            t = QLabel(f"<span style='color:#7a8494'>{i + 1}</span> &nbsp;<b>{_g(key)[0]}</b>"); cv.addWidget(t)
            st = QLabel(); st.setObjectName("status"); st.setWordWrap(True); cv.addWidget(st)
            d = QLabel(_g(key)[1]); d.setWordWrap(True); d.setObjectName("muted"); cv.addWidget(d)
            b = QPushButton(tr("ov_open")); b.clicked.connect(lambda _=False, k=key: self.mw.open_tab(k)); cv.addWidget(b)
            cv.addStretch(1)
            self.grid.addWidget(c, i // 4, i % 4)
            self.cards[key] = st
        # čo všetko sa dá spočítať
        lab = QLabel(tr("ov_can")); lab.setObjectName("h2"); self.v.addWidget(lab)
        cap = QLabel(tr("ov_can_text")); cap.setWordWrap(True); cap.setTextFormat(Qt.RichText); self.v.addWidget(cap)
        self.v.addStretch(1)
        self.refresh()

    def refresh(self):
        mw = self.mw; p = mw.project; s = p.star
        name = s.name or tr("ov_noname")
        self.lbl_head.setText(name)
        bits = []
        if s.var_type:
            bits.append(tr("ov_type", t=s.var_type))
        if s.catalog_period:
            bits.append(tr("ov_catp", p=s.catalog_period))
        if mw.period:
            bits.append(tr("ov_curp", p=mw.s_period.value()))
        n = sum(d.n_active for d in p.datasets)
        bits.append(tr("ov_sets", n=len(p.datasets), pts=n))
        self.lbl_sub.setText("   ·   ".join(bits))
        st = self.cards
        st["star"].setText(tr("ov_done") if (s.info or s.ra_deg is not None) else tr("ov_todo"))
        st["data"].setText(tr("ov_sets", n=len(p.datasets), pts=n) if p.datasets else tr("ov_todo"))
        st["period"].setText(tr("ov_curp", p=mw.s_period.value()) if mw.period else tr("ov_todo"))
        st["phase"].setText(tr("ov_done") if mw.period else tr("ov_wait"))
        st["eb"].setText(tr("ov_done") if getattr(mw, "eb_fit", None) is not None else
                         (tr("ov_todo") if mw.period else tr("ov_wait")))
        nmin = len(getattr(mw.octab, "mins", []) or []) if hasattr(mw, "octab") else 0
        st["oc"].setText(tr("ov_nmin", n=nmin) if nmin else tr("ov_todo"))
        st["decomp"].setText(tr("ov_optional"))
        # ďalší krok
        key, text = self._next_step()
        self.lbl_next.setText(f"<b>{tr('ov_next')}</b><br>{text}")
        self._next_key = key
        self.b_next.setText(tr("ov_go"))

    # ------------------------------------------------------------ automatický postup
    def _say(self, lines, done=False):
        self.lbl_auto.setText("<br>".join(lines) + ("" if done else "<br><i>" + tr("ov_auto_running") + "</i>"))
        self.lbl_auto.show()

    def auto_run(self):
        """Perióda (robustná analýza) → model zákrytov → časy miním → porovnanie modelov O−C, s krátkym súhrnom."""
        mw = self.mw
        if mw.job is not None:
            mw.statusBar().showMessage(tr("computing"), 3000); return
        if not mw._check_ready():
            return
        self._log = []
        if mw.period and not self.cb_auto_p.isChecked():
            self._log.append(tr("ov_a_pkeep", p=mw.s_period.value()))
            self._say(self._log)
            self._auto_eb(None)
        else:
            self._say(self._log + [tr("ov_a_s1")])
            if not mw.robust.run(then=self._auto_period):
                self._say(self._log + [tr("ov_a_stop")], True)

    def _auto_period(self, res):
        mw = self.mw
        if not res.candidates:
            self._log.append(tr("ov_a_nop")); self._say(self._log, True); return
        mw.robust.t_cand.selectRow(0)
        mw.robust.use()
        c = res.candidates[0]
        sp = f" ± {c.sigma_p:.6f}" if getattr(c, "sigma_p", None) else ""
        self._log.append(tr("ov_a_p", p=c.period, sp=sp))
        self._auto_eb(res)

    def _auto_eb(self, res):
        mw = self.mw
        from ..core.ebtest import is_eb_type
        eb_like = is_eb_type(mw.star_var_type()) or (res is not None and "depth_I" in res.params) or \
            mw.c_ptype.currentData() == "eb" or getattr(mw, "eb_fit", None) is not None
        if not eb_like:
            self._log.append(tr("ov_a_noteb")); self._say(self._log, True); mw.show_tab("phase"); return
        self._say(self._log + [tr("ov_a_s2")])
        if not mw.ebtab.run(then=self._auto_minima):
            self._log.append(tr("ov_a_stop")); self._say(self._log, True)

    def _auto_minima(self, res):
        mw = self.mw
        fr, mins = res
        mw.ebtab.use()
        sm = fr.summary()
        self._log.append(tr("ov_a_eb", p=sm["P"], a1=sm["A1"], a2=sm["A2"], ph=sm["phII"], ecw=sm["ecosw"]))
        np_ = sum(m.kind == "p" for m in mins); ns = len(mins) - np_
        self._log.append(tr("ov_a_min", n=len(mins), p=np_, s=ns))
        oct_ = mw.octab
        oct_.eph_from_phase()
        oct_.replace_model_minima(mins, fr)
        if sum(m.use for m in oct_.mins) < 3:
            self._log.append(tr("ov_a_few")); self._say(self._log, True); mw.show_tab("eb"); return
        self._say(self._log + [tr("ov_a_s3")])
        if not oct_.compare(then=self._auto_done):
            self._log.append(tr("ov_a_stop")); self._say(self._log, True)

    def _auto_done(self):
        mw = self.mw; oct_ = mw.octab; f = oct_.fit
        if f is None:
            self._say(self._log, True); return
        d = f.derived(oct_.s_m12.value())
        bits = [oct_._model_name(f.model), f"rms {f.rms * 1440:.2f} min"]
        if f.model.quad:
            bits.append(f"dP/dt {d['dPdt_d_per_yr'] * 86400:.3f} s/{tr('oc_year')}")
        if f.model.ltte:
            bits.append(f"P3 {d['P3_yr']:.2f} {tr('oc_years')}, A {d['amp_oc'] * 1440:.2f} min")
        if f.model.apsidal:
            bits.append(f"e {d['e']:.4f}, U {d['U_yr']:.1f} {tr('oc_years')}")
        self._log.append(tr("ov_a_oc", m=", ".join(bits)))
        na = sum(m.auto for m in oct_.mins)
        if na:
            self._log.append(tr("ov_a_excl", n=na))
        st = oct_.stab
        if st and st.get("zmax"):
            self._log.append(tr("ov_a_unstable", k=", ".join(st["unstable"])) if st["unstable"] else tr("ov_a_stable"))
        self._log.append(tr("ov_a_end"))
        self._say(self._log, True)
        self.refresh()
        mw.show_tab("oc")

    def _next_step(self):
        mw = self.mw; p = mw.project; s = p.star
        if not p.datasets:
            return ("star", tr("ov_n_load"))
        if s.ra_deg is None and not s.info:
            return ("star", tr("ov_n_star"))
        if not mw.period:
            return ("robust", tr("ov_n_period"))
        from ..core.ebtest import is_eb_type
        if is_eb_type(mw.star_var_type()) and getattr(mw, "eb_fit", None) is None:
            return ("eb", tr("ov_n_eb"))
        if hasattr(mw, "lbl_shape") and not mw.lbl_shape.isHidden():
            return ("phase", tr("ov_n_shape"))
        if hasattr(mw, "octab") and not mw.octab.mins and is_eb_type(mw.star_var_type()):
            return ("oc", tr("ov_n_oc"))
        return ("phase", tr("ov_n_check"))
