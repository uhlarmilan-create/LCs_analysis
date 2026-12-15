# 16. Slovník, zkratky, literatura a řešení problémů

## 16.1 Slovník pojmů

| Pojem | Vysvětlení |
| --- | --- |
| **Alias** | Falešný vrchol periodogramu vzniklý vzorkováním (denní 1 c/d, mezi sektory TESS, roční). Rozdíl frekvencí = frekvence vrcholu spektrálního okna. |
| **Amplituda** | Velikost změny jasnosti (u sinusovky polovina rozdílu maximum–minimum). Viz kap. Z.5. |
| **Apsidy, stáčení apsid** | Rotace přímky apsid excentrické dráhy (relativita + slapové deformace). Projeví se protiběžným O−C primárních a sekundárních minim s periodou U. |
| **β (beta) faktor** | Korekce na červený (korelovaný) šum: poměr skutečného rozptylu binovaných reziduí k očekávanému pro bílý šum (Pont 2006). Násobí chyby. |
| **BIC** | Bayesovské informační kritérium, N ln(RSS/N) + k ln N. Model s nižším BIC je lepší; ΔBIC > 10 je silný doklad. Penalizuje počet parametrů. |
| **Binování** | Zprůměrování sousedních bodů do jednoho (bin = časový úsek). Sníží šum, rozmaže rychlé změny. |
| **Bisektor** | Střed úsečky spojující body stejné výšky na sestupné a vzestupné větvi minima. Pro symetrické minimum svislý. |
| **BJD_TDB** | Barycentrické juliánské datum v čase TDB. Standard pro časování (Eastman 2010). Liší se od HJD_UTC až o ≈ 1 min. |
| **Bootstrap (blokový)** | Odhad chyby opakovaným převzorkováním reziduí po blocích, aby se zachovala jejich korelace. |
| **c/d** | Cyklů za den, jednotka frekvence (f = 1/P). |
| **Červený / bílý šum** | Bílý šum: náhodné odchylky nezávislé bod od bodu, průměrováním klesá. Červený: pomalé souvislé odchylky (mraky, skvrny, přístroj), průměrováním neklesá; měří se faktorem β. |
| **Cross-validace (CV)** | Model se fituje na části dat a testuje na zbytku (u nás 5 časových bloků). Brání přefitování. |
| **Detrend** | Odstranění pomalé změny (polynom, spline, GP) nesouvisející s proměnností hvězdy. |
| **e cos ω** | Projekce excentricity; určuje posun sek. minima: φII − 0.5 ≈ (2/π) e cos ω. |
| **EA / EB / EW** | Algol (ostré minima, konstantní mimo zákryt) / β Lyr (spojitá změna, různé hloubky) / W UMa (kontaktní, téměř stejná minima). |
| **Efemerida** | Předpis pro čas minima: T = T0 + P·E (lineární), případně s dalšími členy. |
| **Epocha E** | Pořadové číslo cyklu od T0. Sekundární minimum má E + 0.5 (nebo + φII). |
| **Excentricita e** | Protáhlost dráhy: 0 = kruh, blízko 1 = velmi protáhlá elipsa. Projeví se posunem sekundárního minima z fáze 0.5. |
| **Extinkce** | Zeslabení světla v zemské atmosféře; roste, když hvězda klesá k obzoru. V noci vytváří trend. |
| **FAP** | False Alarm Probability: pravděpodobnost, že tak silný vrchol vznikne z čistého šumu. |
| **Fáze φ** | Zlomková část (t − T0)/P, 0 až 1. |
| **Fázový diagram** | Graf jasnosti podle fáze – všechna měření poskládaná do jednoho cyklu. Hlavní kontrola periody. |
| **Fit (proložení)** | Hledání parametrů modelu, při kterých model nejlépe sedí na data (nejmenší čtverce). |
| **Frekvence f** | Počet cyklů za den, f = 1/P, jednotka c/d. |
| **GLS** | Zobecněný Lomb–Scargle (Zechmeister & Kürster 2009): fit sinusovky s konstantou a vahami. |
| **Harmonické** | Násobky základní frekvence (2f, 3f…), popisují nesinusový tvar křivky. |
| **Hloubka minima** | O kolik magnitud (nebo jaký podíl toku) hvězda v zákrytu zeslábne. |
| **JD, HJD** | Juliánské datum (dny od roku 4713 př. n. l.); HJD = čas vztažený ke středu Slunce v UTC. |
| **Kadence** | Interval mezi dvěma po sobě jdoucími měřeními (TESS 2 min, 10 min…). |
| **Kontaminace** | Světlo sousedních hvězd v měřicí apertuře; zmenšuje hloubku zákrytů. |
| **KvW** | Metoda Kwee & van Woerden (1956) pro čas minima ze symetrie větví. |
| **LTTE / LiTE** | Light-travel time effect: zpoždění světla při oběhu dvojhvězdy kolem těžiště s třetím tělesem (Irwin 1952). |
| **MAD** | Medián absolutních odchylek; robustní míra rozptylu, σ ≈ 1.4826·MAD. |
| **Magnituda** | Logaritmická míra jasnosti; větší číslo = slabší hvězda. 1 mag ≈ 2.5× jiný tok, 5 mag = 100×. mmag = tisícina magnitudy. |
| **Medián** | Prostřední hodnota seřazených čísel; na rozdíl od průměru odolná vůči odlehlým bodům. |
| **Mikulášekův model** | Fenomenologický profil zákrytu (Mikulášek 2015) s parametry šířky, hloubky a špičatosti. |
| **Minimum primární / sekundární** | Hlubší zákryt (zakryta teplejší hvězda) / mělčí zákryt (zakryta chladnější hvězda). |
| **Model** | Matematický popis tvaru křivky s parametry (Fourierova řada, profil zákrytu, spline). |
| **NAV** | „New Algol Variable“ profil zákrytu (Andronov 2012). |
| **Nejmenší čtverce** | Metoda fitu: minimalizuje součet čtverců odchylek dat od modelu (s vahami 1/σ²). |
| **Normalizace (zarovnání)** | Sjednocení nulových bodů různých sad, aby na sebe křivky navazovaly. |
| **Nulový bod** | Hladina (posun) měření jedné sady; liší se mezi přístroji, filtry, nocemi a sektory. |
| **Nyquistova frekvence** | Nejvyšší frekvence, kterou lze z daného vzorkování zjistit: polovina počtu měření za den. |
| **O−C** | Observed minus Calculated: rozdíl změřeného a předpovězeného času minima. |
| **Odlehlý bod** | Měření zjevně mimo ostatní (mrak, kosmické záření). Program ho deaktivuje, nemaže. |
| **PDM** | Phase Dispersion Minimization (Stellingwerf 1978): perioda s nejmenším rozptylem ve fázovém diagramu. |
| **Perioda P** | Doba jednoho cyklu změn jasnosti (u dvojhvězdy doba oběhu), ve dnech. |
| **Periodogram** | Graf, který pro každou zkoušenou frekvenci ukazuje, jak dobře s ní data dávají hladkou křivku. Vrchol = kandidát periody. |
| **ppt** | Parts per thousand – tisícina toku (promile); 1 ppt ≈ 1.086 mmag. |
| **Přefitování** | Model s příliš mnoha parametry, který kopíruje i šum; dobře sedí, ale špatně předpovídá. |
| **Prewhitening (předbělení)** | Postupné odečítání nalezených frekvencí a hledání dalších ve zbytku. |
| **Rayleighovo kritérium** | Dvě frekvence lze rozlišit, liší-li se aspoň o 1/T (T = délka dat); prakticky 1.5/T. |
| **Rezidua** | Data minus model. |
| **S/N** | Poměr amplitudy vrcholu k lokálnímu šumu v periodogramu reziduí; S/N ≥ 4 pro skutečný mód (Breger 1993). |
| **Sada (dataset)** | Skupina měření jednoho zdroje / noci / filtru / sektoru se společným nulovým bodem. |
| **Sektor TESS** | ≈ 27 denní úsek pozorování TESS, dva oběhy družice s mezerou uprostřed. |
| **σ (sigma)** | Chyba (nejistota) měření nebo výsledku; skutečná hodnota leží s pravděpodobností ≈ 68 % v intervalu ±1σ. |
| **Spektrální okno** | Periodogram samotného vzorkování; ukazuje, kde budou aliasy. |
| **Spline (periodický)** | Po částech kubický polynom navazující na sebe hladce; u nás s adaptivními uzly. |
| **Srovnávací hvězda** | Hvězda stálé jasnosti v zorném poli, vůči které se měří proměnná (diferenciální fotometrie). |
| **Světelná křivka** | Graf jasnosti hvězdy v závislosti na čase. |
| **T0** | Referenční okamžik (epocha) – čas jednoho primárního minima, od kterého se počítají cykly. |
| **Trend** | Pomalá změna jasnosti nepocházející z hvězdy (extinkce, přístroj); odstraňuje se odečtením polynomu. |
| **U** | Perioda stáčení apsid (roky). |
| **Zákrytová dvojhvězda** | Dvě hvězdy obíhající kolem sebe tak, že se z našeho pohledu vzájemně zakrývají. |
| **2+2** | Kvadruplet: dvě dvojhvězdy obíhající kolem společného těžiště. |

## 16.2 Zkratky přehlídek a katalogů

| Zkratka | Význam |
| --- | --- |
| TESS, SPOC, TESS-SPOC, QLP | družice TESS a její zpracování (2 min / FFI / Quick-Look Pipeline) |
| Kepler LC / SC | Kepler long cadence 30 min / short cadence 1 min |
| ZTF | Zwicky Transient Facility (g, r, i), data IRSA |
| ASAS-SN | All-Sky Automated Survey for Supernovae (V, g), Sky Patrol |
| Gaia DR3 | epochová fotometrie G, BP, RP |
| VSX | AAVSO Variable Star Index (typ, perioda, epocha) |
| GCVS | Obecný katalog proměnných hvězd |
| SIMBAD, VizieR | databáze CDS Štrasburk |
| O−C Gate, VarAstro | databáze minim ČAS / B.R.N.O. (var.astro.cz) |
| VYVAR | Milanova fotometrická pipeline (výstup = křivky jedné noci) |

## 16.3 Literatura

**Hledání period**

- Lafler J., Kinman T. D. (1965), ApJS 11, 216: metoda LK.
- Deeming T. J. (1975), Ap&SS 36, 137: Fourierova analýza nerovnoměrných dat, spektrální okno.
- Stellingwerf R. F. (1978), ApJ 224, 953: PDM.
- Roberts D. H., Lehár J., Dreher J. W. (1987), AJ 93, 968: CLEAN.
- Schwarzenberg-Czerny A. (1989), MNRAS 241, 153: AoV.
- Schwarzenberg-Czerny A. (1991), MNRAS 253, 198: chyby period, korelovaná rezidua.
- Schwarzenberg-Czerny A. (1996), ApJ 460, L107: multiharmonická AoV / ANOVA.
- Kovács G., Zucker S., Mazeh T. (2002), A&A 391, 369: BLS.
- Zechmeister M., Kürster M. (2009), A&A 496, 577: GLS.
- Baluev R. V. (2008), MNRAS 385, 1279: FAP periodogramu.
- Mortier A. et al. (2015), A&A 573, A101: BGLS.

**Frekvenční analýza**

- Breger M. et al. (1993), A&A 271, 482: kritérium S/N ≥ 4.
- Montgomery M. H., O'Donoghue D. (1999), DSSN 13, 28: chyby frekvence, amplitudy a fáze.
- Lenz P., Breger M. (2005), CoAst 146, 53: Period04.

**Zákrytové dvojhvězdy a minima**

- Kwee K. K., van Woerden H. (1956), BAN 12, 327: časy minim.
- Andronov I. L. (2012), Astrophysics 55, 536: profil NAV.
- Mikulášek Z. (2015), A&A 584, A8: fenomenologický model křivek zákrytových dvojhvězd.
- Deeg H. J. (2021), Galaxies 9, 1: časování minim, přesnost metod.
- IJspeert L. W. et al. (2024), A&A: STAR SHADOW, analýza EB + pulzací.
- Southworth J. (2011), MNRAS 417, 2166: modelování EB z družicových dat.

**O−C, LTTE, apsidy**

- Irwin J. B. (1952), ApJ 116, 211: LTTE.
- Giménez A., García-Pelayo J. M. (1983), Ap&SS 92, 203: stáčení apsid.
- Harmanec P. et al. (2014), A&A 563, A120: Y Cyg.
- Kolář J. et al. (2025), MNRAS: kvadruplety 2+2 (S1 Cas, S3 Cas, S1 Cam).

**Šum a čas**

- Pont F., Zucker S., Queloz D. (2006), MNRAS 373, 231: červený šum, β.
- Winn J. N. et al. (2008), ApJ 683, 1076: β v časování tranzitů.
- Eastman J., Siverd R., Gaudi B. S. (2010), PASP 122, 935: BJD_TDB.

**Pulzace a další**

- Daszyńska-Daszkiewicz J. et al. (2020): pulzující složky dvojhvězd.
- Tran K. et al. (2013), ApJ 774, 81: anti-korelované O−C kontaktních dvojhvězd jako podpis skvrn.

## 16.4 Řešení problémů (FAQ)

**Periodogram ukazuje polovinu periody.** Typické pro EB/EW. Zapněte více harmonických (≥ 4), podívejte se na fázový diagram při 2P, nebo použijte Robustní analýzu, která P vs 2P rozhoduje sama (kap. 3–4).

**Vrchol přesně na 1 c/d nebo jeho okolí.** Denní alias pozemských dat. Zkontrolujte spektrální okno; skutečná frekvence je ta, která dává nejmenší rezidua ve fázovém diagramu.

**Fázový diagram je „rozmazaný“ jen v jedné sadě.** Nulový bod sady je posunutý: použijte Normalizaci sad (zarovnání mediánem nebo modelem, kap. 5.7).

**Data z TESS mají pomalé vlny 10–20 d.** Často systematika (rozptýlené světlo, ohřev). Test koherence po orbitách je odhalí; případně detrend po úsecích. Pozor: spline/GP pohltí i skutečnou rotaci.

**O−C má obrovský rozptyl (stovky minut).** T0 nejspíš padlo na sekundární minimum nebo je perioda o alias vedle. Program T0 zarovná automaticky; zkontrolujte typ p/s.

**Fit apsid nebo LTTE dává nesmyslnou periodu.** Málo dat nebo lokální minimum. Na LTTE potřebujete aspoň jeden celý oběh a ≥ 4 skupiny minim, na apsidy dost dlouhou řadu. Podívejte se na test stability a ΔBIC.

**Minimum z noci je označeno jako neúplné.** Chybí jedna větev, minimum je u okraje noci nebo je v jádru mezera. Takové minimum nelze spolehlivě změřit; program je vyřadí záměrně.

**Import zobrazuje divný časový systém.** Zkontrolujte hlavičku souboru (BJD_TDB, HJD, JD). Bez hlavičky nastavte systém ručně v náhledu importu; pro převod jsou nutné souřadnice hvězdy.

**VSX / SIMBAD nefunguje.** Výpadky serverů CDS a AAVSO se stávají. Program zkouší zrcadla a zálohu přes MAST; jinak zkuste později.

**Program je pomalý na Kepleru.** Zapněte více jader (Analýza → Počet jader), binování nad 200 tis. bodů je automatické.

**Omylem jsem smazal / deaktivoval body.** Ctrl+Z, nebo Ctrl+H a návrat do libovolného kroku. Úpravy → Obnovit sadu vrátí původní data.

**V terminálu se objevuje „Failed to create a precise timer“.** Neškodná hláška Qt, od v0.16.1 je filtrovaná.
