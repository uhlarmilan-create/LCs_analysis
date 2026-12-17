"""Popisky (tooltipy) k metódam, poliam a tlačidlám – CZ / EN.

Kľúč = kľúč prekladu z i18n.T (text popisu, tlačidla, hlavičky stĺpca),
alebo "meth_<kľúč metódy>" pre periodogramové metódy, "prof_<kľúč>" pre profily minima.
install_tips(root) prejde widgety a podľa ich textu nastaví popisky – netreba
ich písať pri každom widgete zvlášť a fungujú aj po prepnutí jazyka.
"""
from __future__ import annotations

from .i18n import T, language

TIPS = {
    # ---------------------------------------------------------------- hviezda / sady
    "star_name": ("Označení hvězdy (např. XY Cet). Používá se v projektu a pro vyhledávání v katalozích.",
                  "Star designation (e.g. XY Cet). Used in the project and for catalogue look-up."),
    "ra": ("Rektascenze J2000. Potřebná pro převod HJD/BJD a pro hledání v přehlídkách.",
           "Right ascension J2000. Needed for HJD/BJD conversion and survey queries."),
    "dec": ("Deklinace J2000. Potřebná pro převod HJD/BJD a pro hledání v přehlídkách.",
            "Declination J2000. Needed for HJD/BJD conversion and survey queries."),
    "col_use": ("Zaškrtnutá sada vstupuje do všech výpočtů.", "Checked datasets enter all computations."),
    "col_points": ("Aktivní / všechny body sady.", "Active / all points of the set."),
    "col_time": ("Časový systém sady (JD_UTC, HJD, BJD_TDB …). Sady by měly mít stejný systém.",
                 "Time system of the set (JD_UTC, HJD, BJD_TDB …). Sets should share one system."),
    "col_dt": ("Posun času sady [d] – přičítá se ke všem časům.", "Time shift of the set [d], added to all times."),
    "col_dm": ("Posun jasnosti sady – vyrovná nulové body různých přístrojů nebo filtrů.",
               "Brightness offset of the set – aligns zero points of different instruments or filters."),
    "value_kind": ("Magnituda: větší = slabší (osa Y se obrátí). Tok: větší = jasnější.",
                   "Magnitude: larger = fainter (Y axis inverted). Flux: larger = brighter."),
    "exposure_s": ("Doba, přes kterou je jeden bod průměrem světla (TESS, Kepler: kadence, doplní se sama). "
                   "SWINGERsim jí rozmaže model křivky. 0 = neznámá: model bez rozmazání, křivka se pro SWINGERsim nebinuje.",
                   "Time over which one point averages the light (TESS, Kepler: the cadence, filled in automatically). "
                   "SWINGERsim smears the model curve with it. 0 = unknown: no smearing, the curve is not binned for SWINGERsim."),
    "sw_bin": ("Spojí vždy n = šířka/expozice sousedních bodů bez mezery stejnými vahami; neúplné skupiny vypadnou. "
               "Expozice v YAML = okno skupiny. Sady s neznámou expozicí se nebinují.",
               "Joins n = width/exposure neighbouring points without a gap with equal weights; incomplete groups are dropped. "
               "The exposure in the YAML is the window of a group. Sets with an unknown exposure are not binned."),
    # ---------------------------------------------------------------- periodogram
    "method_lbl": ("Metoda hledání periody. Najeďte myší na položku v seznamu pro popis.",
                   "Period-search method. Hover over a list item for its description."),
    "fmin": ("Nejnižší zkoumaná frekvence (1/perioda). 0.01 c/d = periody až 100 dní. Nemá být menší než ~1/(délka dat).",
             "Lowest frequency searched (1/period). 0.01 c/d = periods up to 100 days. Should not be below ~1/(data span)."),
    "fmax": ("Nejvyšší zkoumaná frekvence. Rozumné maximum je asi polovina typické hustoty měření (Nyquist); u TESS 2 min až 360 c/d.",
             "Highest frequency searched. A sensible maximum is about half the typical sampling rate (Nyquist); TESS 2-min up to 360 c/d."),
    "oversample": ("Kolikrát jemnější krok než 1/(délka dat). 5–10 stačí; víc = přesnější vrchol, ale pomalejší výpočet.",
                   "How many times finer than 1/(data span) the frequency step is. 5–10 is enough; more = sharper peak, slower."),
    "nterms": ("Počet harmonických v modelu (GLS/ANOVA). 1 = sinusovka. Zákrytové dvojhvězdy potřebují 2–4, jinak vyjde P/2.",
               "Number of harmonics in the model (GLS/ANOVA). 1 = sine. Eclipsing binaries need 2–4, otherwise P/2 is found."),
    "use_errors": ("Body s menší chybou mají větší váhu (1/σ²). Vypněte, pokud chyby nejsou spolehlivé.",
                   "Points with smaller errors weigh more (1/σ²). Turn off if the errors are unreliable."),
    "nbins": ("Počet fázových binů (PDM, AoV). Málo binů = hrubý tvar, hodně = šum. Typicky 10–20; pro úzké zákryty víc.",
              "Number of phase bins (PDM, AoV). Few bins = coarse shape, many = noise. Typically 10–20; more for narrow eclipses."),
    "ncovers": ("Počet posunutých sad binů (PDM). Zlepšuje stabilitu výsledku bez zmenšení binů; 2–3 stačí.",
                "Number of shifted bin sets (PDM). Improves stability without smaller bins; 2–3 is enough."),
    "clean_iter": ("Kolik kroků CLEAN odečte vrchol spektrálního okna. Víc = čistší spektrum, ale riziko odečtení šumu.",
                   "How many CLEAN steps remove a spectral-window peak. More = cleaner spectrum, risk of fitting noise."),
    "clean_gain": ("Jakou část nejvyššího vrcholu odečte jeden krok CLEAN (0.1–0.5). Menší = stabilnější.",
                   "Fraction of the highest peak removed per CLEAN step (0.1–0.5). Smaller = more stable."),
    "show_window": ("Spektrální okno = periodogram samotného rozložení měření. Jeho vrcholy (1 c/d, 1/13.7 d u TESS) způsobují aliasy.",
                    "Spectral window = periodogram of the sampling alone. Its peaks (1 c/d, 1/13.7 d for TESS) cause aliases."),
    "significance": ("Pravděpodobnost falešného poplachu (FAP) permutací: data se zamíchají v čase a změří se, jak často šum dá stejně vysoký vrchol.",
                     "False-alarm probability (FAP) by permutation: data are shuffled in time and we count how often noise gives as high a peak."),
    "bootstrap": ("Chyba periody bootstrapem: opakovaný výpočet na náhodně převzorkovaných datech. Realističtější než formální chyba.",
                  "Period error by bootstrap: repeated computation on resampled data. More realistic than the formal error."),
    "auto_range": ("Nastaví fmin/fmax podle délky dat a hustoty měření.", "Sets fmin/fmax from data span and sampling."),
    "peaks": ("Nejvyšší vrcholy periodogramu. Dvojklik = použít periodu ve fázovém diagramu.",
              "Highest periodogram peaks. Double-click = use the period in the phase diagram."),
    "col_power": ("Výška vrcholu v jednotkách zvolené metody (u PDM/LK je lepší menší hodnota).",
                  "Peak height in the units of the method (for PDM/LK smaller is better)."),
    # ---------------------------------------------------------------- fázový diagram
    "period": ("Perioda použitá pro fázování [d].", "Period used for phasing [d]."),
    "epoch": ("Okamžik nulové fáze (obvykle primární minimum) ve stejném časovém systému jako data.",
              "Time of zero phase (usually primary minimum), in the same time system as the data."),
    "t0_min": ("Posune T0 na nejhlubší minimum modelu.", "Moves T0 to the deepest minimum of the model."),
    "times2": ("Zdvojnásobí periodu – u zákrytových dvojhvězd periodogram často najde P/2.",
               "Doubles the period – for eclipsing binaries the periodogram often finds P/2."),
    "div2": ("Zkrátí periodu na polovinu.", "Halves the period."),
    "show_model": ("Počet harmonických Fourierova modelu ve fázovém diagramu. Víc není vždy lépe – sledujte BIC a rezidua.",
                   "Number of Fourier harmonics in the phase model. More is not always better – watch BIC and residuals."),
    "ph_model": ("Fourier = součet harmonických (obecný tvar). Zákrytový = fyzikálně motivovaný model minim (karta Model zákrytů).",
                 "Fourier = sum of harmonics (general shape). Eclipsing = physically motivated minima model (EB model tab)."),
    "two_cycles": ("Zobrazí fázi 0–2, aby byl tvar kolem fáze 0/1 vidět vcelku.", "Shows phase 0–2 so the shape around phase 0/1 is continuous."),
    "fine_tune": ("Posuvník jemně mění periodu – sledujte, kdy se body jednotlivých cyklů nejlépe překryjí.",
                  "Slider fine-tunes the period – watch when points of different cycles overlap best."),
    "span": ("Rozsah posuvníku jemného ladění kolem aktuální periody.", "Range of the fine-tune slider around the current period."),
    "subtract_model": ("Zobrazí data minus model – pro hledání dalších period, skvrn nebo systematik.",
                       "Shows data minus model – to look for further periods, spots or systematics."),
    "show_resid": ("Pod diagramem zobrazí rezidua modelu.", "Shows model residuals below the diagram."),
    "resid_set": ("Uloží rezidua jako novou sadu, kterou lze dál analyzovat periodogramem.",
                  "Stores residuals as a new dataset that can be analysed further."),
    # ---------------------------------------------------------------- robustná analýza
    "run_robust": ("Spustí všechny zaškrtnuté metody, sloučí jejich kandidáty (včetně P/2 a 2P) a porovná je křížovou validací a BIC.",
                   "Runs all checked methods, merges their candidates (incl. P/2 and 2P) and compares them by cross-validation and BIC."),
    "c_harm": ("Počet harmonických zvolený pro kandidáta podle BIC.", "Number of harmonics chosen for the candidate by BIC."),
    "c_cv": ("Chyba předpovědi na vynechaných blocích dat (křížová validace). Nižší = lepší perioda.",
             "Prediction error on held-out data blocks (cross-validation). Lower = better period."),
    "c_dcv": ("O kolik procent je CV horší než nejlepší kandidát.", "How many percent worse the CV is than the best candidate."),
    "c_dbic": ("Rozdíl Bayesova informačního kritéria vůči nejlepšímu; > 10 = silně horší.",
               "Bayesian information criterion difference vs. the best; > 10 = strongly worse."),
    "c_votes": ("Kolik metod tuto periodu (nebo její násobek) našlo.", "How many methods found this period (or a multiple)."),
    "c_origin": ("Odkud kandidát pochází: přímo z metody, nebo jako P/2, 2P či alias.",
                 "Where the candidate comes from: directly from a method, or as P/2, 2P or an alias."),
    # ---------------------------------------------------------------- prewhitening
    "snr_stop": ("Hledání skončí, když další vrchol má poměr signál/šum menší než tato hodnota. Standard je 4 (Breger 1993).",
                 "Search stops when the next peak has S/N below this value. The standard is 4 (Breger 1993)."),
    "n_max": ("Maximální počet hledaných frekvencí.", "Maximum number of frequencies to find."),
    "harm_new": ("Kolik harmonických se fituje u každé nové frekvence.", "How many harmonics are fitted for each new frequency."),
    "f_next": ("Odečte dosavadní model a najde nejvyšší vrchol v reziduích.", "Subtracts the current model and finds the highest residual peak."),
    "f_auto": ("Opakuje 'Najít další', dokud SNR neklesne pod práh.", "Repeats 'Find next' until S/N drops below the threshold."),
    "f_refine": ("Nelineárně zpřesní všechny frekvence, amplitudy a fáze najednou.",
                 "Non-linear refinement of all frequencies, amplitudes and phases at once."),
    "c_snr": ("Amplituda / průměrná amplituda reziduí v okolí. > 4 = významná frekvence.",
              "Amplitude / mean residual amplitude nearby. > 4 = significant frequency."),
    "c_sigf": ("Chyba frekvence (Montgomery & O'Donoghue 1999).", "Frequency error (Montgomery & O'Donoghue 1999)."),
    "c_note": ("Kombinace nebo harmonická dříve nalezených frekvencí.", "Combination or harmonic of earlier frequencies."),
    # ---------------------------------------------------------------- model zákrytov
    "eb_profile": ("Tvar minima. Mikulášek (2015): ψ = 1 − {1 − exp[1 − cosh(φ/D)]}^Γ. NAV (Andronov 2012): lokální funkce s ostrou hranou zákrytu.",
                   "Minimum profile. Mikulášek (2015): ψ = 1 − {1 − exp[1 − cosh(φ/D)]}^Γ. NAV (Andronov 2012): local function with a sharp eclipse edge."),
    "eb_ncos": ("Členy cos(2πkφ) mimo zákryty: elipsoidální efekt (k = 2) a odraz (k = 1).",
                "cos(2πkφ) terms outside eclipses: ellipsoidal effect (k = 2) and reflection (k = 1)."),
    "eb_nsin": ("Členy sin(2πkφ): rozdílná maxima (O'Connellův efekt, skvrny).", "sin(2πkφ) terms: unequal maxima (O'Connell effect, spots)."),
    "eb_freeP": ("Fituje i periodu a T0 (jinak zůstanou z fázového diagramu).", "Fits period and T0 as well (otherwise kept from the phase diagram)."),
    "eb_ecc": ("Sekundární minimum nemusí být ve fázi 0.5 – pro excentrické dráhy.",
               "Secondary minimum need not be at phase 0.5 – for eccentric orbits."),
    "eb_same": ("Obě minima mají stejnou šířku a tvar (méně parametrů, stabilnější u mělkého sek. minima).",
                "Both minima share width and shape (fewer parameters, more stable for a shallow secondary)."),
    "eb_C": ("Parametr C Mikuláškova modelu: korekce tvaru dna minima (plochá/ostrá dna).",
             "C parameter of the Mikulášek model: corrects the minimum bottom shape (flat/sharp)."),
    "eb_robust": ("Huberovo převážení: odlehlé body dostanou menší váhu, fit je nezkreslí.",
                  "Huber reweighting: outliers get lower weight and do not bias the fit."),
    "eb_minima": ("Pro každý dobře pokrytý zákryt fituje jen jeho čas (tvar z modelu) – přesné časy minim pro O−C.",
                  "For each well-covered eclipse fits only its time (shape from the model) – precise minima times for O−C."),
    "eb_min_eph": ("Lineární efemerida z časů minim a její použití ve fázovém diagramu.", "Linear ephemeris from minima times, used in the phase diagram."),
    # ---------------------------------------------------------------- O−C
    "oc_eph": ("Referenční efemerida T0 + P·E, vůči které se počítá O−C.", "Reference ephemeris T0 + P·E against which O−C is computed."),
    "oc_phII": ("Očekávaná fáze sekundárních minim (0.5 pro kruhovou dráhu).", "Expected phase of secondary minima (0.5 for a circular orbit)."),
    "oc_lin": ("Oprava T0 a P – rovná čára v O−C.", "Correction of T0 and P – a straight line in O−C."),
    "oc_quad": ("Parabola v O−C = rovnoměrná změna periody (přenos hmoty, magnetická aktivita).",
                "Parabola in O−C = steady period change (mass transfer, magnetic activity)."),
    "oc_ltte": ("Světelný čas v dráze kolem třetího tělesa: periodická vlna v O−C (P3, e3, ω3, amplituda).",
                "Light-travel time in an orbit around a third body: periodic wave in O−C (P3, e3, ω3, amplitude)."),
    "oc_aps": ("Stáčení přímky apsid u excentrické dráhy: primární a sekundární O−C se rozbíhají v protifázi.",
               "Rotation of the apsidal line in an eccentric orbit: primary and secondary O−C diverge in antiphase."),
    "oc_incl": ("Sklon dráhy dvojhvězdy – vstupuje do přesného vztahu pro apsidální pohyb.",
                "Inclination of the binary orbit – enters the exact apsidal-motion relation."),
    "oc_m12": ("Součet hmot dvojhvězdy pro odhad minimální hmotnosti třetího tělesa.", "Total binary mass, for the minimum third-body mass."),
    "oc_compare": ("Fituje všechny modely a seřadí je podle BIC; složitější model musí zlepšit fit víc, než stojí jeho parametry.",
                   "Fits all models and ranks them by BIC; a complex model must improve the fit more than its parameters cost."),
    "oc_boot": ("Chyby parametrů z opakovaného fitu na převzorkovaných minimech.", "Parameter errors from repeated fits on resampled minima."),
    # ---------------------------------------------------------------- karta Hviezda
    "st_search": ("Hledá v katalozích VSX (AAVSO), SIMBAD, GCVS, Gaia DR3 a TIC. Potřebuje internet.",
                  "Searches VSX (AAVSO), SIMBAD, GCVS, Gaia DR3 and TIC catalogues. Needs internet."),
    "st_use_vsx": ("Nastaví periodu a epochu z VSX (nebo GCVS) do fázového diagramu.", "Sets period and epoch from VSX (or GCVS) in the phase diagram."),
    "st_use_gaia": ("Gaia DR3 má řídké měření; perioda zákrytových dvojhvězd bývá P/2 nebo alias – vždy ověřte.",
                    "Gaia DR3 is sparsely sampled; eclipsing-binary periods are often P/2 or an alias – always check."),
    "st_tess_list": ("Najde v archivu MAST světelné křivky TESS (SPOC, TESS-SPOC, QLP) pro souřadnice hvězdy.",
                     "Finds TESS light curves (SPOC, TESS-SPOC, QLP) in MAST for the star's coordinates."),
    "st_kep_list": ("Najde v MAST světelné křivky mise Kepler (2009–2013, PDCSAP) podle KIC; KIC se zjistí z TIC podle souřadnic, nebo ho zadejte.",
                    "Finds Kepler mission light curves (2009–2013, PDCSAP) in MAST by KIC; the KIC is taken from TIC by coordinates, or enter it."),
    "st_kep_lc": ("Long cadence = 29.4 min, celé čtvrtletí (~90 d) v jednom souboru; vhodné pro většinu proměnných.",
                  "Long cadence = 29.4 min, a whole quarter (~90 d) per file; fits most variables."),
    "st_kep_sc": ("Short cadence = 58.9 s, po měsících, jen u vybraných hvězd; ~44 000 bodů/měsíc – pro rychlé pulzace a přesné časy minim.",
                  "Short cadence = 58.9 s, monthly files, selected stars only; ~44,000 points/month – for fast pulsations and precise minima times."),
    "st_q0": ("Vynechá body s příznakem kvality. TESS: každý příznak. Kepler: jen opravdu špatné body (jako lightkurve „default“: korekce polohy, safe mode, desaturace, odlehlé body…); příznaky rolling band a kosmické záření označují ~35 % dobrých bodů, ty zůstanou.",
              "Skips flagged points. TESS: any flag. Kepler: only truly bad points (like lightkurve “default”: attitude tweaks, safe mode, desaturation, outliers…); rolling-band and cosmic-ray flags mark ~35% good points, which are kept."),
    "st_pipeline": ("SPOC = oficiální 2min/20s data; TESS-SPOC = FFI 10–30 min; QLP = MIT Quick-Look, i slabší hvězdy.",
                    "SPOC = official 2-min/20-s data; TESS-SPOC = FFI 10–30 min; QLP = MIT Quick-Look, also fainter stars."),
    "st_cadence": ("Interval mezi měřeními [s]. Kratší = lepší časy minim, ale víc bodů.", "Interval between points [s]. Shorter = better minima times, more points."),
    "st_best_only": ("Pro každý sektor vybere jeden produkt: SPOC 120 s > TESS-SPOC > QLP.", "Selects one product per sector: SPOC 120 s > TESS-SPOC > QLP."),
    "st_filters": ("Filtry ZTF: g (zelený), r (červený), i (blízké IR). Každý filtr je samostatná sada.",
                   "ZTF filters: g (green), r (red), i (near IR). Each filter becomes a separate set."),
    "st_radius": ("Poloměr hledání kolem souřadnic. ZTF ukládá každé pole zvlášť, proto může vzniknout víc sad.",
                  "Search radius around the coordinates. ZTF stores each field separately, so several sets may appear."),
    "st_ztf_get": ("Stáhne fotometrii ZTF z IRSA (jen body bez příznaků). Hvězdy jasnější než ~12.5 mag jsou saturované.",
                   "Downloads ZTF photometry from IRSA (unflagged points only). Stars brighter than ~12.5 mag are saturated."),
    "st_asassn_get": ("Stáhne data ASAS-SN Sky Patrol v2 (potřebuje balíček skypatrol). Filtry V a g jsou oddělené sady.",
                      "Downloads ASAS-SN Sky Patrol v2 data (needs the skypatrol package). V and g are separate sets."),
    "st_asassn_csv": ("Načte CSV stažené z webu ASAS-SN Sky Patrol.", "Loads a CSV downloaded from the ASAS-SN Sky Patrol website."),
    # ---------------------------------------------------------------- dialógy
    "time_system": ("JD/HJD/BJD a časová škála (UTC/TDB). Pro O−C a spojování přehlídek je správné BJD_TDB.",
                    "JD/HJD/BJD and time scale (UTC/TDB). BJD_TDB is correct for O−C and combining surveys."),
    "time_add": ("Konstanta přičtená k času (např. 2400000 pro zkrácené JD, 2457000 pro TESS BTJD).",
                 "Constant added to times (e.g. 2400000 for reduced JD, 2457000 for TESS BTJD)."),
    "gap": ("Trend se fituje zvlášť pro úseky oddělené mezerou delší než tato hodnota (např. orbity TESS).",
            "The trend is fitted separately for segments separated by a gap longer than this (e.g. TESS orbits)."),
    "window": ("Délka okna klouzavého mediánu. Musí být delší než zákryt/perioda, jinak odstraní i signál.",
               "Length of the running-median window. Must exceed the eclipse/period, otherwise the signal is removed too."),
    "kappa": ("Bod je odlehlý, pokud je dál než κ × robustní σ (MAD). 4–5 je bezpečné.", "A point is an outlier if further than κ × robust σ (MAD). 4–5 is safe."),
    "around_model": ("Odlehlé body vůči fázovému modelu – nepoškodí zákryty.", "Outliers relative to the phase model – does not cut eclipses."),
    "bin_width": ("Body v tomto časovém intervalu se zprůměrují do jednoho.", "Points within this time interval are averaged into one."),
    "degree": ("Stupeň polynomu nebo počet uzlů splajnu – nízký stupeň odstraní jen pomalý trend.",
               "Polynomial degree or spline knots – a low degree removes only slow trends."),
    # ---------------------------------------------------------------- rozklad
    "dc_allow_eb": ("Hledat zákrytové dvojhvězdy – i více s různými periodami (2+2, 2+1). Model Mikulášek/NAV v toku.",
                    "Search for eclipsing binaries – several with different periods (2+2, 2+1). Mikulášek/NAV model in flux."),
    "dc_allow_mode": ("Hledat pulzační módy jako jednotlivé sinusy (δ Sct, γ Dor, β Cep, SPB).",
                      "Search for pulsation modes as single sines (δ Sct, γ Dor, β Cep, SPB)."),
    "dc_allow_periodic": ("Nesinusový periodický signál = Fourierova řada (RR Lyr, Cefeidy, rotace se skvrnami, EW).",
                          "Non-sinusoidal periodic signal = Fourier series (RR Lyr, Cepheids, spotted rotation, EW)."),
    "dc_allow_bound": ("Nový pík se nejdřív testuje jako n·f_orb existující dvojhvězdy nebo kombinace n·f_i ± m·f_j (frekvence vázaná, fituje se jen amplituda a fáze) – méně falešných módů (OGLE, STAR SHADOW).",
                       "A new peak is first tested as n·f_orb of an existing binary or a combination n·f_i ± m·f_j (bound frequency, only amplitude and phase fitted) – fewer false modes (OGLE, STAR SHADOW)."),
    "dc_max": ("Horní mez počtu zložek; hledání skončí dřív, když žádný kandidát nesníží BIC nad práh.",
               "Upper limit on components; search stops earlier when no candidate lowers BIC above the threshold."),
    "dc_dbic": ("O kolik musí zložka snížit BIC (už korigovaný na červený šum). 10 = silný důkaz; menší = víc slabých zložek i falešných.",
                "How much a component must lower BIC (already red-noise corrected). 10 = strong evidence; lower = more weak and false components."),
    "dc_snr": ("Pík musí být aspoň tolikrát nad průměrnou amplitudou reziduí v okolí 1.5 c/d. Standard 4 (Breger), přísněji 5.",
               "The peak must exceed the mean residual amplitude within 1.5 c/d by this factor. Standard 4 (Breger), stricter 5."),
    "dc_fmax": ("Nejvyšší hledaná frekvence. 0 = min(Nyquist, 100 c/d). δ Sct v dvojhvězdách sahají do ~80 c/d.",
                "Highest frequency searched. 0 = min(Nyquist, 100 c/d). δ Sct in binaries reach ~80 c/d."),
    "dc_pmin": ("Nejkratší perioda zákrytové dvojhvězdy, kterou algoritmus zkusí.", "Shortest eclipsing-binary period tried."),
    "dc_pmax": ("Nejdelší perioda EB; 0 = polovina délky dat (aspoň dva zákryty).", "Longest EB period; 0 = half the data span (at least two eclipses)."),
    "dc_trend": ("Pomalý trend a nulová hladina se fitují zvlášť pro každý úsek a sadu (TESS orbity, noci, přístroje).",
                 "Slow trend and zero level are fitted separately per segment and set (TESS orbits, nights, instruments)."),
    "dc_gap": ("Mezera, která odděluje úseky pro trend a nulovou hladinu.", "Gap that separates segments for trend and zero level."),
    "oc_avg": ("Každé primární minimum se spáruje se sousedním sekundárním a fituje se jejich průměr (posunutý o P·φII/2). Skvrny posouvají obě minima opačně (Tran a kol. 2013), takže se v průměru vyruší; LTTE a změna periody posouvají obě stejně a zůstanou.",
               "Each primary minimum is paired with the adjacent secondary and their mean (shifted by P·φII/2) is fitted. Spots shift the two minima in opposite directions (Tran et al. 2013) and cancel in the mean; LTTE and period change shift both equally and remain."),
    "dc_shape": ("Hloubky minim a průběh mimo zákryt (O'Connellův jev) se fitují zvlášť pro každý úsek (orbita TESS ~13 d); šířky, fáze a perioda zůstávají společné. Přijme se jen, když to zlepší BIC. Zabrání tomu, aby se migrující skvrny rozložily na desítky falešných zložek blízko n·f_orb.",
                 "Minimum depths and out-of-eclipse variation (O'Connell effect) are fitted separately for each segment (TESS orbit ~13 d); widths, phase and period stay common. Accepted only if BIC improves. Prevents migrating spots from being split into dozens of false components near n·f_orb."),
    "dc_apsid": ("U excentrické dvojhvězdy se fáze sekundárního minima φII fituje zvlášť v každém sektoru (stáčení přímky apsid mezi sektory vzdálenými roky). Přijme se jen, když to zlepší BIC; výpis ukáže dφII po sektorech. Bez toho by se posun sekundárního minima rozložil na falešné módy nebo druhou EB.",
                 "For an eccentric binary the secondary minimum phase φII is fitted separately in each sector (apsidal motion between sectors years apart). Accepted only if BIC improves; the log lists dφII per sector. Otherwise the shifting secondary would be split into spurious modes or a second EB."),
    "dc_alias": ("V každém sektoru se EB nafituje zvlášť; z časů minim se spočítá počet cyklů mezi sektory. Pokud vychází jiný alias periody (u sektorů vzdálených roky se snadno splete o půl cyklu), EB se přefituje se správnou periodou.",
                 "The EB is fitted separately in each sector; cycle counts between sectors follow from the minimum times. If they imply a different period alias (sectors years apart are easily off by half a cycle), the EB is refitted with the correct period."),
    "dc_per_sector": ("Pro každý sektor (oddělený mezerou > 5 d) posun zákrytů a škála hloubky: LTTE, apsidy, změna sklonu v 2+2. Posuny jsou odchylky od lineární efemeridy.",
                      "Per sector (separated by > 5 d) an eclipse time shift and depth scale: LTTE, apsides, inclination change in 2+2. Shifts are deviations from the linear ephemeris."),
    "dc_coh": ("Složka s periodou ≥ 2 d se nafituje zvlášť v každém souvislém úseku (orbita TESS ≥ 3 d). Skutečná hvězda má všude stejnou fázi a podobnou amplitudu; systematika vázaná na orbitu družice ne – taková složka se vyřadí (log uvede škály po úsecích).",
               "A component with period ≥ 2 d is fitted separately in each continuous segment (TESS orbit ≥ 3 d). A real star keeps the same phase and similar amplitude; systematics tied to the spacecraft orbit do not – such a component is rejected (the log lists per-segment scales)."),
    "dc_knot": ("Spline: rozestup uzlů pozadí (zachytí změny pomalejší než ~2× tato hodnota). GP: nejkratší časová škála ρ – kratší děje (zákryty, pulzace) GP nepohltí. Pozor: skutečné pomalé proměny (rotace P ≳ 5 d) pohltí pozadí také.",
                "Spline: background knot spacing (absorbs changes slower than ~2× this value). GP: shortest time scale ρ – faster events (eclipses, pulsations) are not absorbed. Note: real slow variations (rotation P ≳ 5 d) are absorbed too."),
    "dc_red": ("Faktor β z binovaných reziduí (Pont et al. 2006): BIC se počítá s n/β² nezávislými body, jinak by při 10⁴ bodech TESS prošel i šum.",
               "Factor β from binned residuals (Pont et al. 2006): BIC uses n/β² independent points, otherwise noise would pass with 10⁴ TESS points."),
    "dc_joint": ("Na konci se všechny parametry všech zložek fitují najednou → přesnější periody a chyby z kovarianční matice.",
                 "At the end all parameters of all components are fitted together → better periods and errors from the covariance matrix."),
    "dc_prune": ("Po společném fitu se odstraní zložky, bez kterých se BIC nezhorší o víc než práh.",
                 "After the joint fit, components whose removal worsens BIC by less than the threshold are dropped."),
    "dc_seeds": ("Známé periody z literatury/VSX, které se vloží jako první: 'EB 2.7807; f 12.3; P 0.52' (EB = dvojhvězda [d], f = mód [c/d], P = periodický [d]).",
                 "Known periods from literature/VSX inserted first: 'EB 2.7807; f 12.3; P 0.52' (EB = binary [d], f = mode [c/d], P = periodic [d])."),
    "dc_run": ("Postupně přidává zložky (nejvíce snižující BIC), střídavě je dolaďuje (backfitting), pak společný fit a vyřazení nevýznamných.",
               "Adds components one by one (largest BIC drop), refits them in turn (backfitting), then a joint fit and pruning."),
    "dc_to_phase": ("Data minus všechny ostatní zložky a trend jako nová sada, s periodou vybrané zložky ve fázovém diagramu.",
                    "Data minus all other components and trend as a new set, phased with the selected component's period."),
    "dc_minima": ("Časy minim vybrané EB z izolovaných dat (bez druhé dvojhvězdy a pulzací) do karty O−C.",
                  "Minima times of the selected EB from isolated data (without the other binary and pulsations) to the O−C tab."),
    "dc_c_amp": ("Poloviční amplituda (sinusy) nebo hloubka primárního minima (EB) v promile relativního toku.",
                 "Semi-amplitude (sines) or primary-minimum depth (EB) in parts per thousand of relative flux."),
    "dc_c_class": ("Orientační typ podle tvaru a periody/frekvence (EA/EB/EW, δ Sct, γ Dor …), ne náhrada katalogu.",
                   "Indicative type from shape and period/frequency (EA/EB/EW, δ Sct, γ Dor …), not a catalogue substitute."),
    "normalize": ("Sjednotí nulové body sad, aby se křivky překrývaly bez posunu v Y. Medián = jako lightkurve; model = společná fázová křivka (jako Auto offsets ve STEP), správné i při různém pokrytí fáze.",
                  "Unifies zero points so curves overlap without Y offsets. Median = like lightkurve; model = common phased curve (like STEP Auto offsets), correct even with different phase coverage."),
    "nm_median": ("Posun každé sady tak, aby měla stejný medián jako referenční. Rychlé, ale zkreslené, když sada zachytí jinou část fáze (např. jen zákryt).",
                  "Shifts each set to the reference median. Fast, but biased when a set covers a different phase range (e.g. only an eclipse)."),
    "nm_model": ("Společný Fourierův model ve fázi (počet harmonických podle BIC) + posun každé sady, robustně (Huber).",
                 "Common phased Fourier model (harmonics by BIC) + an offset per set, robust (Huber)."),
    "nm_ref": ("Sada, která se nemění; ostatní se k ní posunou.", "The set that stays unchanged; others are shifted to it."),
    "nm_segments": ("Samostatný posun pro každý souvislý úsek (sektor TESS, noc) uvnitř sady.", "Separate offset for each continuous segment (TESS sector, night) within a set."),
    "nm_seg_gap": ("Mezera v datech, od které začíná nový úsek.", "Data gap that starts a new segment."),
    "nm_trend_mode": ("Společný model ve fázi + plynulý trend jasnosti v čase (kubický spline, uzly nejhustěji jednou za periodu, zvlášť pro každý úsek mezi mezerami). Opraví „plovoucí“ hladinu TESS u jasných hvězd i posuny sektorů; zákryty trend sníst nemůže.",
                 "Common phased model + smooth brightness trend in time (cubic spline, knots at most once per period, separately for each segment between gaps). Fixes the drifting TESS level of bright stars and sector offsets; the trend cannot eat the eclipses."),
    "nm_trend_step": ("Jak rychle se smí trend měnit. 0 = vybere BIC z 1, 1.5, 2, 3, 5 × P. Méně než 1 × P jen ručně a opatrně.",
                      "How fast the trend may change. 0 = chosen by BIC from 1, 1.5, 2, 3, 5 × P. Below 1 × P only manually and with care."),
    "nm_break_gap": ("V mezeře delší než tato hodnota může trend skočit (TESS: vypnutí motorků ~0.2 d, noci u pozemních dat).",
                     "In a gap longer than this the trend may jump (TESS momentum dumps ~0.2 d, nights in ground data)."),
    "ph_align": ("Jedním klikem zarovná všechny zahrnuté sady na společný model s trendem a škálou amplitudy v čase (bez dialogu). Zpět Ctrl+Z.",
                 "One click aligns all included sets to a common model with a trend and amplitude scale in time (no dialog). Undo Ctrl+Z."),
    "nm_scale": ("Odhadne i násobek amplitudy sady (jiný filtr, kontaminace) – jen když sada pokrývá dost fáze.",
                 "Also fits the set's amplitude factor (other filter, contamination) – only when the set covers enough phase."),
    "cpu_workers": ("Počet paralelních procesů pro periodogramy, permutace, bootstrap a rozklad. Výchozí = počet jader.",
                    "Number of parallel processes for periodograms, permutations, bootstrap and decomposition. Default = number of cores."),
    "st_auto_align": ("Po stažení posune nové sady na hladinu největší existující sady (podle modelu, je-li známa perioda).",
                      "After download, shifts new sets to the level of the largest existing set (by model if a period is known)."),
    "ph_spline": ("Periodický kubický spline s adaptivními uzly (hustěji v zákrytech), počet uzlů podle BIC s korekcí červeného šumu, robustní fit. Bez Gibbsova zvlnění Fourierovy řady.",
                  "Periodic cubic spline with adaptive knots (denser in eclipses), number of knots by BIC with red-noise correction, robust fit. No Gibbs ringing of a Fourier series."),
    "st_ps1_get": ("Pan-STARRS1 DR2 (g, r, i, z, y): málo bodů, ale dlouhá základna 2010–2014. Jasné hvězdy (< 13 mag) jsou saturované a vyřadí se.",
                   "Pan-STARRS1 DR2 (g, r, i, z, y): few points but a long 2010–2014 baseline. Bright stars (< 13 mag) are saturated and rejected."),
    "st_gaia_get": ("Gaia DR3 epochová fotometrie G, BP, RP (2014–2017), čas TCB převeden na BJD_TDB. Jen pro zdroje s has_epoch_photometry.",
                    "Gaia DR3 epoch photometry G, BP, RP (2014–2017), TCB time converted to BJD_TDB. Only sources with has_epoch_photometry."),
    "st_wasp_get": ("SuperWASP DR1 (2004–2008), detrendovaný tok (TAMFLUX2). Každá kamera jako samostatná sada – mají jiný nulový bod.",
                    "SuperWASP DR1 (2004–2008), detrended flux (TAMFLUX2). Each camera as a separate set – they have different zero points."),
    "st_cut_get": ("Výřez z plných snímků TESS (FFI) a vlastní apertura + pozadí. Pro hvězdy bez SPOC/QLP křivky nebo pro kontrolu kontaminace.",
                   "Cut-out from TESS full-frame images and own aperture + background. For stars without a SPOC/QLP curve or to check contamination."),
    "st_atlas_get": ("ATLAS forced photometry (c, o) od 2015. Úloha jde do fronty serveru; výsledek se stáhne a úloha smaže.",
                     "ATLAS forced photometry (c, o) since 2015. The task is queued on the server; the result is downloaded and the task deleted."),
    "st_atlas_login": ("Jednorázově z jména a hesla získá API token; heslo se neukládá.", "Gets the API token once from user name and password; the password is not stored."),
    "oc_varastro": ("Otevře hvězdu ve VarAstro (O−C Gate). Tabulku minim exportujte (CSV/Excel) a načtěte přes Import – sloupce i HJD/BJD se rozpoznají samy.",
                    "Opens the star in VarAstro (O−C Gate). Export the minima table (CSV/Excel) and load it via Import – columns and HJD/BJD are detected automatically."),
    "oc_predict": ("Časy budoucích minim podle efemeridy nebo celého modelu O−C, s chybou předpovědi a viditelností z vašeho místa (výška, Slunce, Měsíc).",
                   "Future minima from the ephemeris or the full O−C model, with prediction uncertainty and visibility from your site (altitude, Sun, Moon)."),
    "pr_use_oc": ("Předpověď z fitovaného modelu O−C včetně kvadratického členu, LTTE a apsidálního pohybu; chyba z kovariance fitu.",
                  "Prediction from the fitted O−C model including quadratic term, LTTE and apsidal motion; uncertainty from the fit covariance."),
    "pr_frac": ("Jaká část zákrytu (od 1. do 4. kontaktu) musí být za tmy a nad minimální výškou.", "Which part of the eclipse (1st to 4th contact) must be in darkness and above the minimum altitude."),
    "ph_segmodel": ("Model křivky zvlášť pro každý souvislý úsek dat (orbita TESS, noc). Rezidua pak ukazují jen šum, i když se tvar křivky mění (skvrny).",
                    "Light-curve model separately for each continuous data segment (TESS orbit, night). Residuals then show only noise even if the shape changes (spots)."),
    "ph_colors": ("Obarvení bodů: podle sady, podle úseku (odhalí změnu tvaru mezi orbitami/nocemi) nebo podle času.",
                  "Point colours: by set, by segment (reveals shape changes between orbits/nights) or by time."),
    "ph_shape_fix": ("Posun a škála amplitudy každého úseku vůči společnému modelu (jiná kontaminace, systematika). Skutečnou změnu tvaru hvězdy neodstraní.",
                     "Offset and amplitude scale of each segment against a common model (different contamination, systematics). Does not remove a real change of the star's shape."),
}

METHOD_TIPS = {
    "gls": ("Zobecněný Lomb-Scargle (Zechmeister & Kürster 2009): fit sinusovky (příp. harmonických) s váhami a posunem nuly. Univerzální první volba.",
            "Generalised Lomb-Scargle (Zechmeister & Kürster 2009): weighted sine (or harmonic) fit with floating mean. Universal first choice."),
    "gls_multi": ("GLS s n harmonickými (Fourierova řada): pro nesinusové křivky. Počet harmonických určuje pole Harmonické.",
                  "GLS with n harmonics (Fourier series): for non-sinusoidal curves. The Harmonics field sets n."),
    "anova": ("ANOVA (Schwarzenberg-Czerny 1996): multiharmonický fit hodnocený F-statistikou. Vhodná pro nesinusové křivky (RR Lyr, EB).",
              "ANOVA (Schwarzenberg-Czerny 1996): multi-harmonic fit scored by F statistic. Good for non-sinusoidal curves (RR Lyr, EB)."),
    "bgls": ("Bayesovský GLS (Mortier 2015): relativní pravděpodobnost period, vhodná pro porovnání vrcholů.",
             "Bayesian GLS (Mortier 2015): relative probability of periods, useful for comparing peaks."),
    "dft": ("Diskrétní Fourierova transformace (Deeming 1975): amplitudové spektrum, základ prewhiteningu pulzujících hvězd.",
            "Discrete Fourier transform (Deeming 1975): amplitude spectrum, basis of prewhitening for pulsators."),
    "pdm": ("Phase Dispersion Minimization (Stellingwerf 1978): hledá periodu s nejmenším rozptylem ve fázových binech. Nezávisí na tvaru křivky; minimum = lepší.",
            "Phase Dispersion Minimization (Stellingwerf 1978): period with the least scatter in phase bins. Shape-independent; minimum = better."),
    "aov": ("Analysis of Variance (Schwarzenberg-Czerny 1989): fázové biny + F-statistika. Citlivá na ostré zákryty.",
            "Analysis of Variance (Schwarzenberg-Czerny 1989): phase bins + F statistic. Sensitive to sharp eclipses."),
    "lk": ("Lafler-Kinman (1965): délka 'struny' bodů seřazených podle fáze. Bez binů, vhodná pro řídká data; minimum = lepší.",
           "Lafler-Kinman (1965): 'string length' of phase-sorted points. No bins, good for sparse data; minimum = better."),
    "bls": ("Box Least Squares (Kovács 2002): hledá krabicový pokles – tranzity a úzké zákryty (EA).",
            "Box Least Squares (Kovács 2002): searches for box-shaped dips – transits and narrow eclipses (EA)."),
    "clean": ("CLEAN (Roberts 1987): odečítá spektrální okno a tím potlačuje aliasy u nerovnoměrných dat ze země.",
              "CLEAN (Roberts 1987): deconvolves the spectral window, suppressing aliases in uneven ground-based data."),
}

PROFILE_TIPS = {
    "mik": ("Mikulášek (2015): hladký profil, parametry šířka D, tvar Γ a korekce C. Dobrý pro většinu oddělených i polodotykových dvojhvězd.",
            "Mikulášek (2015): smooth profile with width D, shape Γ and correction C. Good for most detached and semi-detached binaries."),
    "nav": ("NAV (Andronov 2012): zákryt má konečnou délku (ostrá hrana), vhodné pro oddělené EA s plochým maximem.",
            "NAV (Andronov 2012): eclipse of finite duration (sharp edge), suited to detached EA with flat maxima."),
}


def tip(key: str) -> str | None:
    v = TIPS.get(key)
    if v is None:
        return None
    return v[0] if language() == "cs" else v[1]


def _pick(v):
    return v[0] if language() == "cs" else v[1]


def install_tips(root):
    """Nastaví popisky všetkým widgetom pod root podľa ich textu (aktuálny jazyk)."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (QAbstractButton, QComboBox, QFormLayout, QGroupBox, QLabel,
                                   QTableWidget, QWidget)
    lang_i = 0 if language() == "cs" else 1
    rev = {}
    for k, v in T.items():
        if k in TIPS:
            rev.setdefault(v[lang_i].strip(), k)
    try:
        from .core import methods as M
        meth = {name: k for k, (name, *_r) in M.METHODS.items()}
    except Exception:
        meth = {}
    try:
        from .core import ebmodel as EB
        prof = {v[lang_i]: k for k, v in EB.PROFILES.items()}
        prof.update({v[0]: k for k, v in EB.PROFILES.items()})
    except Exception:
        prof = {}

    def text_of(w):
        if isinstance(w, (QLabel, QAbstractButton)):
            return w.text().replace("&", "").strip()
        if isinstance(w, QGroupBox):
            return w.title().strip()
        return None

    widgets = [root] + root.findChildren(QWidget)
    for w in widgets:
        txt = text_of(w)
        if txt:
            k = rev.get(txt)
            if k and not w.toolTip():
                w.setToolTip(tip(k))
            elif txt in meth and meth[txt] in METHOD_TIPS and isinstance(w, QAbstractButton):
                w.setToolTip(_pick(METHOD_TIPS[meth[txt]]))
        if isinstance(w, QComboBox):
            for i in range(w.count()):
                it = w.itemText(i); data = w.itemData(i)
                key = data if data in METHOD_TIPS else meth.get(it)
                if key in METHOD_TIPS:
                    w.setItemData(i, _pick(METHOD_TIPS[key]), Qt.ToolTipRole)
                elif (data if data in PROFILE_TIPS else prof.get(it)) in PROFILE_TIPS:
                    w.setItemData(i, _pick(PROFILE_TIPS[data if data in PROFILE_TIPS else prof[it]]), Qt.ToolTipRole)
        if isinstance(w, QTableWidget):
            for c in range(w.columnCount()):
                h = w.horizontalHeaderItem(c)
                if h is not None:
                    k = rev.get(h.text().strip())
                    if k:
                        h.setToolTip(tip(k))
    for fl in root.findChildren(QFormLayout):
        _form(fl, rev)


def _form(fl, rev):
    """V QFormLayout skopíruje popisok z labelu aj na pole vedľa neho."""
    from PySide6.QtWidgets import QFormLayout, QLabel
    for r in range(fl.rowCount()):
        li = fl.itemAt(r, QFormLayout.LabelRole); fi = fl.itemAt(r, QFormLayout.FieldRole)
        if li is None or fi is None or not isinstance(li.widget(), QLabel):
            continue
        k = rev.get(li.widget().text().replace("&", "").strip())
        if not k:
            continue
        t = tip(k)
        li.widget().setToolTip(t)
        fw = fi.widget()
        if fw is not None and not fw.toolTip():
            fw.setToolTip(t)
        elif fw is None and fi.layout() is not None:
            for j in range(fi.layout().count()):
                ww = fi.layout().itemAt(j).widget()
                if ww is not None and not ww.toolTip():
                    ww.setToolTip(t)
