# LCs_analysis – vývojový denník (changelog, SK)

Desktopová aplikácia (PySide6 + pyqtgraph) na analýzu svetelných kriviek premenných hviezd.
Fáza 0: základ, import, sady pozorovaní, úpravy dát, GLS periodogram a fázový diagram.
Fáza 1: robustné hľadanie periódy (10 metód, konsenzus P / P/2 / 2P), neistoty, významnosť,
jemné ladenie periódy, rezíduá a viacfrekvenčná analýza (prewhitening).

## Inštalácia a spustenie (Windows)

```
cd C:\ASTRO\python\LCs_analysis
pip install -r requirements.txt
python main.py
```

Pôvodné verzie (`main_lca*.py`) ostávajú bez zmeny, záloha je v `_zaloha_2026-12-10\`.

## Čo vie

- **Import** (Súbor → Importovať dáta, aj viac súborov naraz): vlastný text/CSV s náhľadom,
  automatický odhad oddeľovača, hlavičky a stĺpcov, desatinná čiarka, prevod toku na magnitúdu;
  AAVSO CSV (jedna sada na filter, odhady „slabší než“ sa vynechajú); AAVSO Extended report.
- **Sady pozorovaní**: farba, filter, pozorovateľ, posun v čase a jasnosti, zapnutie/vypnutie sady,
  história úprav. Body sa nemažú, iba deaktivujú (Shift+ťahanie = deaktivovať, Ctrl+ťahanie = aktivovať,
  funguje v okne Dáta aj vo fázovom diagrame). Pôvodné dáta sa dajú obnoviť.
- **Úpravy**: odstránenie trendu (polynóm, spline, aj zvlášť pre úseky oddelené medzerou – napr. orbity TESS),
  odľahlé body (okolo bežiaceho mediánu alebo okolo fázového modelu, prah v robustných σ),
  binning do novej sady, prevod časového systému JD/HJD/BJD_TDB/BTJD/MJD/RJD (treba RA a Dec hviezdy).
- **Periodogram GLS**: váhy z chýb, 1–10 harmonických (pre zákrytové dvojhviezdy), automatický rozsah
  a mriežka (krok 1/(prevzorkovanie·T)), čiary FAP 1/5/10 %, tabuľka 20 najsilnejších píkov,
  neistota periódy (Montgomery & O'Donoghue 1999), amplitúda. Výpočet beží na pozadí.
- **Fázový diagram**: perióda a epocha T0, tlačidlá P×2 a P÷2, T0 = minimum svetla z Fourierovho modelu,
  model s voliteľným počtom harmonických, jeden alebo dva cykly. Klik do periodogramu alebo do tabuľky
  píkov prefázuje.
- **Projekt** (.lcaproj): uloží dáta, úpravy, aktívne body, hviezdu aj poslednú periódu a T0.
- **CZ/EN** (Zobrazení → Jazyk), tmavý vzhľad.

## Fáza 1 – robustné metódy

- **Periodogram – výber metódy**: GLS, GLS multiharmonický, ANOVA (Schwarzenberg-Czerny 1996), BGLS (Mortier 2015),
  DFT (Deeming), PDM (Stellingwerf 1978, biny + covers), AoV (Schwarzenberg-Czerny 1989), Lafler-Kinman,
  BLS (zákryty/tranzity), CLEAN (Roberts et al. 1987). Spektrálne okno ako druhá krivka.
  Pre PDM/AoV/LK sa horná frekvencia obmedzí na 0.1/Δt (inak falošné minimá z kadencie) – vypíše sa poznámka.
- **Neistota periódy** tromi spôsobmi: LSQ (kovariancia nelineárneho Fourierovho fitu; pre sínus = M&O'D 1999),
  šírka píku na úrovni MNPL (Schwarzenberg-Czerny 1991, ako Peranso) a bootstrap.
- **Významnosť**: permutačný test (Fisherova randomizácia) FAP1/FAP2 ako v Peranse.
- **Robustná analýza** (karta): spustí vybrané metódy, ku každému kandidátovi pridá P/2 a 2P, počet harmonických
  určí BIC, rozhodne krížová validácia po časových blokoch (odolná voči červenému šumu), pravidlo jednoduchosti.
  Ukáže tabuľku metód, kandidátov (CV RMS, ΔCV, ΔBIC, hlasy), fázové diagramy P/2, P, 2P,
  parametre (P ± σ, T0 minima, amplitúda, max/min, hĺbky minim, fáza sek. minima) a zdôvodnenie.
- **Fázový diagram**: posuvník na jemné ladenie periódy (rozsah ±0.001 % až ±5 %), graf rezíduí pod diagramom,
  „Odčítať model“, „Rezíduá ako nová sada“ (ďalšie hľadanie periódy v rezíduách).
- **Frekvencie (prewhitening)** ako Period04: pridať aktuálnu periódu (s harmonickými), nájsť ďalšiu, automaticky do SNR < 4,
  simultánny nelineárny fit všetkých frekvencií, chyby, SNR (Breger 1993), označenie harmonických a kombinácií
  (2f1, 32f1, f1+f2), spektrum rezíduí s čiarou 4× šum, fázový diagram jednej frekvencie s odčítanými ostatnými.

Overenie: XY Cet 2.780727 ± 0.000015 d (literatúra 2.78071392 d), AG Ari 1.96296 ± 0.00015 d (1.963115 d).

## Model zákrytov (fenomenologický)

Karta **Model zákrytů** popisuje krivku zákrytovej dvojhviezdy niekoľkými parametrami s fyzikálnym významom
namiesto desiatok harmonických:

- profil minima **Mikulášek (2015, A&A 584, A8)**: ψ = (1 + C·φ²/D²)·{1 − {1 − exp[1 − cosh(φ/D)]}^Γ},
  alebo **NAV – Andronov (2012)**: V(z) = (1 − |z|^β)^{3/2};
- primárne a sekundárne minimum s vlastnou hĺbkou, šírkou a tvarom, voľná fáza sekundárneho minima (excentricita),
  kosínusové členy (elipsoidálny efekt, odraz) a sínusové (O'Connellov efekt);
- fit aj periódy a T0 (nelineárne najmenšie štvorce, voliteľne robustne – potlačenie odľahlých bodov), chyby z kovariancie;
- porovnanie s Fourierom: koľko harmonických by bolo treba na rovnaké rms (XY Cet: 13–15 parametrov namiesto ~70);
- **časy jednotlivých miním** (tvar pevný, fit posunu pre každý zákryt), graf O−C, efemerída z miním, export;
- vo fázovom diagrame prepínač Model: Fourier / Zákrytový – zákrytový model sleduje posuvník periódy.

Pozn.: SILICUPS (V. Přibík, otvorený kód) je správa a zobrazenie kriviek s ručne zadávanými minimami, O−C
a predpoveďami miním; fit modelu neobsahuje. Odtiaľ je inšpirácia pre O−C a export miním.

## O−C: zmena periódy, tretie teleso, apsidálny pohyb

Karta **O−C**:
- minimá z modelu zákrytov, zo súboru alebo vložené ako text (riadok: čas [chyba] [p/s]; rozpozná aj `±`, `+-`,
  `TminHJD=`, I/II, 1/2, skrátené JD 5xxxx), zapínanie/vypínanie, prepnutie p/s, typy podľa fázy; ukladajú sa do projektu;
- modely (ľubovoľná kombinácia): lineárna efemerída, kvadratický člen (dP/dt), **LTTE** – svetelný čas v trojnom
  systéme (Irwin 1952: P3, T3, e3, ω3, a12·sin i/c, funkcia hmotnosti, minimálna m3), **apsidálny pohyb**
  (presná poloha konjunkcie na excentrickej dráhe, ekvivalent Giménez & García-Pelayo 1983: e, ω0, dω/dE, Pa, U;
  voliteľný sklon i);
- vážený nelineárny fit s viacerými štartmi, chyby z kovariancie, bootstrap, **porovnanie modelov cez BIC**;
- graf O−C (primárne / sekundárne) s krivkou modelu a rezíduami, nová efemerída do fázového diagramu, export.

Na reálne LTTE a apsidálny pohyb treba minimá z dlhého obdobia (roky): viac sektorov TESS, staršie minimá z literatúry
alebo databázy O−C Gate. Jeden sektor TESS (~25 d) na to nestačí.

## Fáza 3 – hviezda, prehliadky, nástroje grafu, popisky

**Karta Hvězda / Star**: vyhľadanie podľa názvu alebo súradníc v VSX (AAVSO), SIMBAD, GCVS, Gaia DR3
(parametre, klasifikácia, periódy) a TIC. Údaje sa ukladajú do projektu. Tlačidlá prevezmú periódu a epochu
z VSX/GCVS alebo periódu z Gaia (pozor: Gaia pri zákrytových dvojhviezdach často dáva P/2 alebo alias).
Odkazy do SIMBAD, VSX, AAVSO, O−C Gate, ADS, VizieR, Aladin, ESASky, MAST, ZTF/SNAD, ASAS-SN.

**Prehliadky** (čas sa prevádza na BJD_TDB, každý sektor/filter je samostatná sada s vlastnou farbou):
- TESS z MAST: SPOC (20 s/120 s), TESS-SPOC (FFI), QLP; tlačidlo „najlepší pre každý sektor“, voliteľne len QUALITY = 0.
  Tok PDCSAP (QLP: KSPSAP) sa prevedie na magnitúdu podľa TESS mag z hlavičky. Súbory sa ukladajú do `~/.lca_cache`.
- ZTF z IRSA: filtre g, r, i, len body bez príznakov (catflags = 0). Hviezdy jasnejšie než ~12.5 mag sú saturované.
- ASAS-SN Sky Patrol v2: priame sťahovanie potrebuje `pip install skypatrol` (port 9006), inak import CSV z webu.

**Nástroje grafu** (karty Data a Fázový diagram): Posun / Zoom / Výber, Celý graf, Deaktivovať, Aktivovať,
Zmazať, Zrušiť výber. Vybrané body majú žlté krúžky, neaktívne sú sivé krížiky. Shift+ťahanie a Ctrl+ťahanie
fungujú v každom režime. Zmazanie sa dá vrátiť len cez „Obnoviť pôvodné dáta“.

**Popisky**: každé pole, metóda (aj položky zoznamu metód), profil minima a hlavička tabuľky má tooltip v CZ/EN
(`lca/tips.py`).

Online test katalógov: `LCA_ONLINE=1 python -m pytest tests/test_faza3.py`.

## Rozklad krivky na zložky (karta Rozklad / Decomposition)

Rozloží krivku na ľubovoľnú kombináciu: viac zákrytových dvojhviezd (2+2, 2+1), pulzačné módy,
harmonické orbity a kombinácie módov, nesínusové periodické signály, trend a nulové hladiny sád.
Model sa skladá v relatívnom toku (svetlo zložiek sa sčítava). Postup je zovšeobecnenie STAR SHADOW
(IJspeert et al. 2024) na viac dvojhviezd + prewhitening podľa OGLE/Breger:

1. V rezíduách sa hľadajú píky (GLS) a zákryty (BLS). Pre každý pík sa testujú hypotézy: harmonická n·f_orb
   existujúcej dvojhviezdy, kombinácia n·f_i ± m·f_j, voľný sínus, nová EB s P = 1/f alebo 2/f, nesínusový
   periodický signál, pružnejší profil zákrytu (NAV, parameter C). Prijme sa najväčší pokles BIC.
2. BIC aj prah sú korigované na červený šum (β z binovaných rezíduí); S/N ≥ 4 v okne 1.5 c/d.
3. Backfitting (každá zložka sa refituje na dáta mínus ostatné) do ustálenia, Huberove váhy.
4. EB: posun zákrytov a škála hĺbky po sektoroch (LTTE, zmena sklonu v 2+2); škála amplitúdy pre každú sadu (filter).
5. Spoločný záverečný fit všetkých parametrov (chyby z kovariancie × β²) a vyradenie nevýznamných zložiek.

Tlačidlá: zložka → fázový diagram (dáta mínus všetko ostatné ako nová sada), minimá EB → O−C,
rezíduá ako nová sada, export tabuľky. Známe periódy sa dajú zadať vopred (`EB 2.7807; f 12.3; P 0.52`).
Testy na umelých krivkách: `tests/test_decompose.py` (1 EB, 2+2, EB + δ Sct, viacmódový pulzátor
s kombináciami, LTTE po sektoroch, iný filter, zadaná perióda, čistý červený šum = 0 zložiek).

## Normalizácia sád a viac jadier (v0.8)

**Úpravy → Normalizovať / zarovnať sady…** zjednotí nulové body, aby sa krivky z rôznych zdrojov
(TESS, ZTF, ASAS-SN, vlastné merania) prekrývali bez posunu v osi Y:

- *Medián* – ako `lightkurve` (`normalize()` delí mediánom, `stitch()` normalizuje každú krivku zvlášť).
  Rýchle, ale skreslené, ak sada pokrýva len časť fázy (napr. iba zákryt).
- *Podľa spoločného modelu* – ako „Auto offsets“ v programe STEP: spoločná fázová Fourierova krivka
  (počet harmonických podľa BIC) + posun pre každú sadu, robustne (Huber). Potrebuje periódu.
- voliteľne posun *po úsekoch* (sektor, noc) a *škála amplitúdy* (iný filter) – len pri dostatočnom pokrytí fázy.
- Karta Hviezda: stiahnuté sady sa automaticky zarovnajú na najväčšiu existujúcu sadu (dá sa vypnúť).

**Analýza → Počet jadier CPU…**: periodogramy (BGLS, DFT, PDM, AoV, LK, BLS, CLEAN, okno), permutačný test,
bootstrap, robustná analýza a kandidáti rozkladu bežia v procesoch (ProcessPool). Malé úlohy idú sériovo
(réžia procesov by ich spomalila). Merané na 4 jadrách: BGLS 3,3×, PDM 2–2,8×, permutácie 4×.
Rozklad zrýchľuje len čiastočne (backfitting je postupný).

## v0.9 – spline, ďalšie prehliadky, minimá z VarAstro, predpovede

- **Periodický spline** (Fázový diagram → model „Spline“): kubický B-spline na kružnici s *adaptívnymi uzlami*
  (hustota ∝ |f''|^(1/3) – veľa uzlov v zákrytoch, málo v maxime), počet uzlov podľa BIC s korekciou
  červeného šumu, P-spline penalizácia a Huberove váhy. XY Cet: 48 uzlov rms 0,94 mmag; rovnomerné uzly
  2,5 mmag; Fourier 40 harmonických (81 parametrov) 1,06 mmag. Normalizácia sád si bázu (Fourier/spline)
  vyberá podľa BIC sama.
- **Prehliadky** (karta Hviezda → Ďalšie prehliadky): Pan-STARRS1 DR2 (g r i z y, jasné hviezdy saturované),
  Gaia DR3 epochová fotometria (G, BP, RP; TCB → BJD_TDB), SuperWASP DR1 (každá kamera samostatná sada),
  TESSCut (vlastná apertúrna fotometria z FFI pre ľubovoľný sektor), ATLAS forced photometry (potrebný účet
  zdarma; token sa uloží, heslo nie; alebo načítanie stiahnutého súboru).
- **Minimá z VarAstro / O−C Gate**: tlačidlo otvorí hviezdu na var.astro.cz, export tabuľky (CSV/Excel) sa načíta
  cez Import – stĺpce (čas, chyba, typ, pozorovateľ, filter, metóda) aj HJD/BJD sa rozpoznajú, HJD sa prevedie
  na systém dát. VarAstro nemá verejné API, preto cez export.
- **Predpoveď miním** (O−C → Predpoveď miním): z lineárnej efemeridy alebo celého modelu O−C (kvadr. člen, LTTE,
  apsidy) s chybou predpovede z kovariancie fitu; pozorovateľnosť z miesta (výška hviezdy, Slnko, Mesiac,
  podiel zákrytu za tmy), miestny čas počítača vrátane letného času, export CSV.

## v0.10 – dvojhviezdy (P vs 2P), meniaci sa tvar krivky, nové UX

- **2P pre dvojhviezdy** (`core/ebtest.py`): periodogram aj robustná analýza pri EW/EB nájdu polovicu.
  Program teraz rozhoduje podľa troch nezávislých indícií: typ z VSX/GCVS/Gaia, *striedanie miním/maxím
  po úsekoch dát* (znamienko sa smie meniť – škvrny) a tvar krivky (úzke minimá, široké maximá).
  Pulzácie (sínus, RR Lyr) sa nezdvojujú. Ak model pri P už má 2 minimá, perióda sa nemení.
- **Meniaci sa tvar** (príklad MN Boo, TESS s77): dve orbity s rôznou hĺbkou sekundárneho minima
  (+0,048 → +0,003 mag) – zhodne v SPOC, TESS-SPOC aj QLP, teda skutočná zmena hviezdy (škvrny), nie chyba dát.
  Fázový diagram: farby podľa sady / úseku / času, *Model po úsekoch*, upozornenie so zarovnaním úsekov
  (posun + škála amplitúdy po úsekoch – aj v rámci jednej sady).
- „Dva cykly“ sú predvolene vypnuté a nastavenie sa pamätá.
- **UX**: úvodná karta Přehled (stav projektu, odporúčaný ďalší krok, postup práce, čo všetko program vie),
  nad každou kartou panel „Co zde mohu dělat“ (dá sa skryť, Zobrazení → návody), nový tmavý vzhľad.

## v0.11 – robustný test na MN Boo a V0442 UMa (viacročné dáta TESS), opravy

- **Rýchlosť pri dlhých radoch s medzerami** (sektory TESS o 2–4 roky, ~50 000 bodov): PDM, AoV, LK, DFT, BGLS,
  ANOVA a BLS hľadajú dvojstupňovo – hrubo po blokoch dát (nekoherentný súčet = obálka bez aliasového hrebeňa),
  potom plnou mriežkou len okolo kandidátov. Predtým > 15 min na metódu, teraz 10–60 s, výsledok rovnaký.
  Karta Frekvencie (spektrum reziduí) a robustná analýza (spektrálne okno) už nezamŕzajú.
  Permutačný test má rozpočet výpočtu a GLS počíta cez NFFT.
- **Rozklad**: odhad T0 fázoval od JD 0 – malá chyba periódy rozmazala profil a EB vychádzala zle.
  Kandidáti v jednom kroku majú spoločný odhad červeného šumu β; poloha píku sa spresňuje.
  MN Boo: EB P = 0.387704 d hneď v 1. kroku. V0442 UMa: nájde dve zákrytové dvojhviezdy (0.227712 d a ~1.304 d).
- **Druhý signál v rezíduách**: robustná analýza ohlási ďalší periodický signál (napr. 2. dvojhviezda 2+2,
  pulzácie, blízka hviezda v apertúre) a odkáže na Rozklad.
- **O−C**: test škvŕn (antikorelácia O−C primárnych a sekundárnych miním, Tran a kol. 2013), ΔBIC prepočítané
  so zväčšenými chybami pri χ²r ≫ 1, pri EW/EB/ELL sa apsidálny pohyb neponúka (kruhová dráha).
  Fit O−C z menu prevezme minimá z modelu zákrytov, ak je tabuľka prázdna. Perióda apsíd U = 360°·Ps/ω̇.
- **Menu**: Analýza obsahuje všetky výpočty (F5 periodogram, F6 robustná, F7 model zákrytov, F8 O−C, F9 rozklad),
  nové menu Hvězda; karta Data má tlačidlá úprav. Chybové hlášky sú v češtine/angličtine.
- Vyhľadanie hviezdy beží paralelne (VSX, SIMBAD, GCVS, Gaia, TIC) a TIC čaká max. ~25 s.

## v0.12 – rozklad: tvar EB po úsekoch, kontrola aliasu, rýchlosť; O−C z priemeru p+s

- **Tvar zákrytov po úsekoch** (Rozklad, voľba „EB: tvar minim po úsecích“): hĺbky miním a priebeh mimo zákrytov
  (O'Connellov jav) sa fitujú zvlášť pre každú orbitu TESS (~13 d), šírky, fáza a perióda ostávajú spoločné.
  Prijme sa len pri zlepšení BIC. MN Boo (škvrny): namiesto 15 zložiek (desiatky bočných píkov okolo f_orb)
  ostane EB + harmonická orbity + niekoľko slabých signálov, ktoré sú v tabuľke označené „≈ n·f(EB): škvrny?“.
  V grafe zložky sa kreslí krivka každého úseku (od modrej po oranžovú podľa času).
- **Kontrola aliasu periódy** (voľba „EB: kontrola aliasu periody po sektorech“): EB sa nafituje v každom sektore
  zvlášť, z časov miním sa spočítajú cykly medzi sektormi. Pri sektoroch vzdialených roky sa perióda ľahko pomýli
  o pol cyklu (primárne a sekundárne minimum zamenené) – vtedy sa EB prefituje so správnou periódou.
  V0442 UMa: druhá dvojhviezda má P = **1.3055705 d** (predtým chybný alias 1.304389 d), hĺbky 0.28 a 0.15
  v relatívnom toku, rms rozkladu 7.7 → 5.1 mmag a zmizli falošné zložky (nepárne harmonické 1/1.3056 d).
  Výpis obsahuje efemeridy po sektoroch (T_min, lokálna P, hĺbky, φII, O−C) – podklad pre LTTE/ETV v 2+2.
- **Rýchlosť rozkladu**: kandidáti EB sa fitujú rýchlym režimom, krivky zložiek sa ukladajú do pamäte, harmonické
  sa počítajú rekurenciou, BLS na hrubších binoch. MN Boo (47 000 bodov) 259 s → ~120 s, V0442 UMa ~60 s.
- Kandidát EB s periódou tesne vedľa existujúcej EB sa neprijme (bočný pík zmeny tvaru, nie nová dvojhviezda);
  pružnejší profil s nefyzikálnymi zápornými hĺbkami sa odmietne.
- **O−C z priemeru p+s** (karta O−C, „Fitovat průměr p+s“): každé primárne minimum sa spáruje so susedným
  sekundárnym, fituje sa ich priemer. Škvrny posúvajú obe minimá opačne a v priemere sa vyrušia, LTTE a zmena
  periódy ostanú. MN Boo: rozptyl O−C 1.05 → 0.37 min. Priemery sú v grafe zelené.

## v0.13 – overenie na umelých krivkách, hviezdach z literatúry a ZTF; stáčanie apsíd

Overené: 48 umelých kriviek (TESS, pozemné, ZTF; EA/EW/sínus/RR), hviezdy so známymi výsledkami
(AI Vel, W UMa, XY Cet, V346 Cen, RR Lyr, BU CMi), reálne ZTF (AC CVn, AT CVn, AG CVn, LINEAR 3533792,
CSS_J122541.6+352314) a okrajové prípady (málo bodov, konštantné dáta, zrušenie výpočtu).

- **Riedke dáta (ZTF, pozemné)**: rozsah frekvencií sa určuje z typickej kadencie, nie z mediánu medzier.
  Predtým bol pri ZTF max. 0.3 c/d a periódy kratšie než ~4 d sa nenašli vôbec (0 z 16 → 16 z 16).
- **Subharmonická 3P–6P** zo stringových metód sa nahradí kratšou periódou, ak je rovnako dobrá.
- **Algol s plytkým sekundárnym minimom** (A2/A1 ≈ 0.08) sa už zbytočne nezdvojí; rozštiepené minimum
  pri dlhej riedkej rade sa nepočíta ako dve minimá (ZTF algol mal predtým polovičnú periódu).
- **Excentrická EB** (V346 Cen): kandidát EB aj z 3. a 4. harmonickej najsilnejšieho píku – predtým rozklad
  EB nenašiel vôbec, teraz P = 6.32201 d, φII = 0.652. Harmonické orbity už nemajú obrovské opačné amplitúdy
  (kosínus kolineárny s modelom EB je pevne 0).
- **Stáčanie priamky apsíd** (Rozklad, ≥ 2 sektory, excentrická EB): fáza sekundárneho minima φII sa fituje
  zvlášť v každom sektore, prijme sa len pri zlepšení BIC; výpis ukazuje dφII po sektoroch. Umelá krivka:
  predtým 1 EB + 12 falošných módov, teraz 1 EB s presnou periódou a rms = šum. Voľba „EB: fáze sek. minima
  po sektorech (apsidy)“.
- **2+2 s excentrickými dráhami (BU CMi, TESS s34 + s61)**: predtým 2 EB, z toho jedna na dvojnásobnej perióde,
  falošná EB 1.18 d a 6 módov, rms 16.8 ppt. Teraz presne dve EB: P_A = 2.93935 d, P_B = 3.26269 d, obe so
  stáčaním apsíd (dφII ±0.002 a ±0.022 medzi sektormi), rms 5.9 ppt. Pomohli: kontrola P/2 pre EB s rovnakými
  minimami presne vo fáze 0.5, vyradenie druhej EB s tou istou periódou, odmietnutie EB hlbšej než rozsah dát.
- Nefyzikálna EB s hĺbkou nad rozsah dát sa odmietne (RR Lyr: falošná „EB“ 22.6 d s amplitúdou 25 000 ppt;
  BU CMi: „EB“ 11.76 d hlboká 47 % pri rozsahu dát 30 %).
- Málo bodov (< 10, resp. < 30 pre model EB) → zrozumiteľná hláška namiesto chyby scipy.
- **Rozklad sa ukladá do projektu** (.lcaproj) a po otvorení sa obnoví (krivky sa prepočítajú z dát).
- O−C: excentricita z LTTE fitu je obmedzená na e ≤ 0.95.
- v0.13.1 (code review): spoločné pomocné funkcie (Huberove váhy, červený šum β, úseky, binovanie) zlúčené
  do `lca/core/stats.py` – predtým 2–3 kópie v rôznych moduloch; odstránený nepoužívaný kód a importy.

- v0.13.2: katalógy pri výpadku servera – opakovanie, zrkadlá (SIMBAD a VizieR na CfA Harvard, VSX aj cez
  www.aavso.org/vsx), zrozumiteľná hláška (dočasne nedostupný / mimo prevádzky / timeout). Ak SIMBAD aj VSX
  nedajú súradnice, meno sa vyrieši cez MAST (riadok „MAST“ v tabuľke) a Gaia, TIC aj sektory TESS fungujú ďalej.

- v0.13.3 (MN Boo, všetky 4 sektory TESS): O−C – ak T0 efemeridy patrilo sekundárnemu minimu (model zákrytov
  prehodil minimá), minimá dostali zlé čísla cyklov a lineárny fit mal rms 276 min a z toho nezmyselné LTTE
  (m3 = 1000 M☉). T0 sa teraz automaticky posunie na primárne minimum (rms 1.0 min). Porovnanie modelov
  vynecháva apsidy pri P < 1 d (kruhová dráha), LTTE pri < 4 skupinách miním a kvadratický člen pri < 3
  skupinách (nie sú podložené). Model zákrytov vysvetlí fenomenologické hĺbky pri EW a pásy v rezíduách.

## v0.14 – hĺbkový test všetkých funkcií na hviezdach z literatúry

Overené na dátach TESS hviezd s publikovanými výsledkami: S1 Cas, S3 Cas, S1 Cam (dvojito zákrytové
štvorhviezdy, Kolář a kol. 2025, MNRAS), Y Cyg (stáčanie apsíd, Harmanec a kol. 2014), SX Phe (Daszyńska-
Daszkiewicz a kol. 2020), RZ Cas (EA s δ Sct pulzáciou 64.2 c/d). GUI test klikne na každé tlačidlo,
prepínač a položku menu (207 krokov).

- **Rozklad 2+2**: S1 Cas P_A = 1.0979141, P_B = 0.9944747 d (článok 1.0979165, 0.9944755); S1 Cam 2.0989896
  a 2.7062406 d; S3 Cas 3.3430338 d so stáčaním apsíd (dφII +0.029 → −0.008) a 1.2667148 d + vlna 0.936302 d
  (článok 0.93631 d). Predtým: pád SVD pri chýbajúcich chybách, pár B ako „periodický“ signál P/2, vlna S3 Cas
  ako falošná EB 3.745 d (= 4 × 0.936 d), falošné EB 13–94 d zo systematiky na okrajoch orbít TESS.
- **δ Sct v zákrytovej dvojhviezde** (RZ Cas): mód 64.195 c/d sa predtým zahodil (červený šum β odhadnutý
  na nízkych frekvenciách) alebo vyhlásil za 853. harmonickú falošnej EB. Teraz β(f) zo spektra okolo
  frekvencie a píky vyberané aj podľa lokálneho S/N.
- **Prewhitening** (SX Phe): f1 = 18.193565, f2 = 23.379324 c/d a kombinácie so správnymi číslami riadkov;
  nerozlíšené dvojice (< 1.5/T) sa preskočia, slabý pík červeného šumu už nezastaví hľadanie.
- **Konsenzus**: pulzátor s harmonickými už nekončí na 2P (pravidlo jednoduchosti 4P → 2P → P).
  Lafler–Kinman obmedzený na 0.05/Δt (predtým uviazol na hornej hranici).
- **Robustná analýza so sadami s rôznym nulovým bodom** (dva sektory bez normalizácie): predtým Y Cyg
  1.4843 d, teraz sa nulové body pre hľadanie zarovnajú mediánom (poznámka vo výsledku) → 2.99640 d.
- **Rozklad s vypnutými EB**: zákrytová krivka sa opíše periodickým signálom (aj 2P, frekvencia z mriežky
  χ² pri dátach z rokov vzdialených sektorov); predtým nenašiel nič.
- **Odľahlé body**: medián susedov + lokálna parabola + podlaha zo strmosti krivky – dná a kontakty zákrytov
  pri binovaných dátach už nie sú odľahlé (Y Cyg 10 min: 9 % → 3 % falošných, umelé zákryty 0.5 %);
  pri > 3 % označených bodov hláška s odporúčaním metódy „model“.
- **TESS QLP od sektora 56**: tok DET_FLUX (predtým surový SAP_FLUX bez chýb).
- **Import**: automaticky rozpozná desatinnú čiarku (aj „;“ CSV z Excelu).
- Model zákrytov: varovanie pri zápornej hĺbke minima (napr. vypnutá excentricita pri Y Cyg).
- O−C: poznámka, keď LTTE fit skončí na hranici e3 ≈ 0.95 (málo epoch – nepodložené).
- Zmazanie odvodenej sady (binovanie, rezíduá), ktorá vypla pôvodné sady, ich znova zahrnie.

- **v0.14.1 – dlhoperiodické zložky zo systematiky TESS** (rampy a rozptýlené svetlo viazané na orbitu
  družice ~13.7 d; pri 1–3 sektoroch ich BIC neodlíši od signálu):
  - *Test koherencie po orbitách* (predvolene zapnutý, „Dlouhé periody: koherence po orbitách“): zložka
    s P ≥ 2 d sa nafituje zvlášť v každej súvislej orbite; skutočná hviezda má všade rovnakú fázu a škálu
    ≈ 1, systematika nie (RZ Cas: falošné „EB“ 13.3, 26.4 d so škálami 0.0–1.5 vyradené; umelá EB 11.3 d
    a rotácia 6.2 d ponechané). S1 Cas: periodický 5.278 d je koherentný 5 rokov → skutočný signál.
  - *Trend „spline po úsecích (TESS)“*: kubický spline s uzlami každých 2.5 d. Odstráni systematiku, ale aj
    skutočné pomalé premeny (rotácia P ≳ 5 d) – len voliteľne.
  - *Trend „Gaussův proces (celerite2)“*: hladina úsekov + GP s časovou škálou ρ ≥ 1.5 d (zapína sa až po
    prvej zložke, aby nepohltil zákryty). Rovnaké obmedzenie ako spline; vyžaduje `pip install celerite2`.
  - Opravené: vyradená zložka sa mohla vracať v každom kroku; tá istá harmonická sa mohla pridať viackrát.

- **v0.14.2 – Kepler, veľké dáta, dlhoperiodické zákrytové dvojhviezdy** (test na hviezdach z Keplera
  s výsledkami z literatúry a porovnanie s PyAstronomy GLS, astropy BLS a STAR SHADOW):
  - *Kepler v karte Hvězda*: „Najít data Kepler“ podľa KIC (z TIC podľa súradníc, alebo zadať), long cadence
    (29.4 min, po štvrťrokoch) aj short cadence (58.9 s, po mesiacoch), stiahnutie do sád.
  - *Maska kvality Kepler*: predtým sa zahadzovalo ~35 % dobrých bodov (príznaky rolling band, kozmické
    žiarenie); teraz len naozaj zlé body ako lightkurve „default“. TESS bez zmeny.
  - *Rýchlosť a pamäť pri dlhých súvislých dátach* (Kepler 4 roky, 65 tis. bodov): robustná analýza
    z > 12 min na ~2 min (dvojstupňová mriežka aj bez medzier, analytický Jacobián vo fite harmonických,
    počet harmonických volený na binovaných dátach), pamäť 2.1 → 0.45 GB (spektrálne okno cez FFT).
    Nad 200 tis. bodov (Kepler SC 1.4 mil.) sa na hľadanie periódy automaticky binuje (správa v poznámkach).
  - *Počet harmonických sa volí až so spresnenou frekvenciou* – KOI-54 dávalo 2P = 83.6 d, teraz 41.8048 d.
  - *Jednotlivé zákryty* (nový modul events): dlhoperiodické EB s krátkymi zákrytmi v šume (KIC 8410637:
    P = 408 d, zákryt 2.2 d; HD 181068: 45.5 d, 1 %) robustná analýza predtým nenašla – vyhrala systematika.
    Teraz sa nájdu jednotlivé poklesy, perióda z ich časov (najdlhšia, pri ktorej žiadny zákryt v dátach
    nechýba) a ak Fourierov model najlepšej periódy zákryty nevysvetľuje, platí perióda zo zákrytov.
  - *BLS*: trvania zákrytu sa volia po oktávach periódy (predtým len 0.04–0.05 d podľa najkratšej periódy).

Výsledky Kepler: KOI-54 41.8048 ± 0.0001 d (lit. 41.805; PyAstronomy GLS dá P/4 = 10.45 d);
KIC 8410637 408.324 d (lit. 408.3); HD 181068 45.469 ± 0.002 d + vnútorný pár v rezíduách 0.90568 d
(lit. 0.90567); KIC 10661783 rozklad Q6 SC: EB 1.2313636 d + δ Sct 28.1346, 22.3407, 27.8096, 25.9034 c/d
(Southworth+2011: 28.135, 22.341, 27.810, 25.902); V1154 Cyg 4.925459 d (lit. 4.925454); Kepler-10 b
BLS 0.8374895 d (lit. 0.8374907), v SC dátach (1.4 mil. bodov) aj ako signál v rezíduách.

Výsledky O−C: Y Cyg z 5 sektorov TESS (5.3 r ≈ 10 % apsidálnej periódy) – od v0.15 e = 0.145 ± 0.002,
U = 47.1 ± 1.1 r (literatúra 0.14508, 47.8 r), stabilné pri vynechaní ktoréhokoľvek sektora. Hodnoty
„U = 54–61 r“ z v0.14.3 boli lokálne minimum fitu (málo štartov), nie nestabilita dát – pozri v0.15. S1 Cas – O−C oboch párov v protifáze,
zhodné s LiTE z článku (P3 ≈ 6 r).

- **v0.14.3 – porovnanie so STEP 5.01 a SILICUPS (Y Cyg, TESS s15/41/55/75/82)**:
  - *Časy sekundárnych miním* sa merali posunom celej šablóny vrátane mimozákrytovej časti; pri φII ≠ 0.5
    (excentrická dráha) je táto časť okolo sekundárneho minima nesymetrická a čas vychádzal o ~0.5 min
    neskôr než metódou bisektora/KvW a v STEP. Teraz sa k posunu pripočíta bisektor šablóny (30–90 % hĺbky):
    primárne aj sekundárne minimá sa zhodujú s bisektorom aj STEP v priemere do 0.1 min.
  - *Čiastočné minimá*: zákryt s medzerou v dátach v jadre (±0.6 polovice trvania) sa už neberie – takéto
    časy boli posunuté o 3–25 min (STEP ich označí „Review“).

## v0.15 – robustnosť O−C a jedno tlačidlo na celý postup

- **Fit apsidálneho pohybu našiel lokálne minimum** (8×3 štarty): Y Cyg z TESS dával U = 54–61 r pri
  χ²r 16–20; globálne riešenie má U = 47 r pri χ²r 11. Teraz 12 hodnôt ω0 × 3 hodnoty e × 7 hodnôt ω̇ a pri
  opakovaných fitoch aj predchádzajúce riešenie. **ω̇ ≥ 0** (stáčanie apsíd je vždy v smere obehu) –
  inak mal fit zrkadlové riešenie ω → −ω, ω̇ → −ω̇ (Y Cyg: U = −46.6 r).
- **Automatické vyradenie odľahlých miním** (prepínač, predvolene zapnutý): po fite sa postupne vyradí
  minimum s rezíduom > 5× robustný rozptyl (1.4826·MAD) a zároveň > 3σ, najviac 20 % miním. V tabuľke
  ostanú sivé s označením „auto“, pri ďalšom fite sa rozhodne znova; dvojklik na bod ich vráti.
- **Test stability po skupinách miním** (sektor, sezóna – medzera > 30 d) sa spúšťa po každom fite:
  fit bez každej skupiny a z = |θ₋g − θ| / √(σ²₋g − σ²) (zmena oproti jej očakávanej chybe pri vnorených
  odhadoch, Cookova vzdialenosť po skupinách). z > 3.5 → varovanie, že výsledok ťahá jedna skupina.
  Kalibrácia: čistý šum z_max ≤ 2.3 (12 realizácií), posun jednej skupiny o 3 min → z 3.8–5.1.
- Chyby parametrov sú pri χ²r > 1 zväčšené √χ²r – teraz to text výsledku aj uvádza.
- **Test škvŕn** (antikorelácia O−C p a s) odstraňuje trend p a s zvlášť v každej skupine – apsidálny pohyb
  posúva p a s proti sebe a dával falošné „škvrny“ (Y Cyg r = −0.94 → −0.04).
- **Zdroj minima = sada dát** (napr. „model:TESS s41“); celý zdroj sa zapne/vypne jedným klikom.
- **Klik na bod O−C** (alebo riadok tabuľky) ukáže dáta okolo minima a model zákrytu posunutý na nameraný
  čas – hneď vidno čiastočné minimum, medzeru či systematiku. Dvojklik minimum zapne/vypne.
- **Přehled → „⚡ Spustit automaticky“**: perióda (robustná analýza) → model zákrytov → časy miním →
  porovnanie modelov O−C s vyradením odľahlých miním a testom stability, na konci krátky súhrn.
  Y Cyg (5 sektorov, binované 10 min): 97 s, U = 46.3 r, stabilné.

## v0.16.1 – celé pole naraz, spolupráca so STEP

- **Analýza → Minimá z celého poľa (priečinok kriviek)…**: vyberiete priečinok (napr. výstup VYVAR, jeden súbor = jedna hviezda),
  program načíta všetky krivky aj s hlavičkou (hviezda, typ, časový systém), zmeria minimá piatimi metódami a voliteľne
  vypočíta O−C, epochu a p/s voči efemeríde z VSX. Export tabuľky do txt. STEP na to potrebuje každú hviezdu zvlášť
  (SIMBAD → objekt → protokol → fit) a hľadá minimum len okolo predpovede z katalógovej efemeridy.
- **Súbor → Exportovať sady ako protokoly (STEP/SILICUPS)…**: textové súbory s hlavičkou `# Unit`, `# Time system`, `# Filter`,
  ktoré STEP načíta priamo (súbor z VYVAR STEP odmietne: „Unsupported or missing Unit metadata“).
- Import číta aj hlavičky `Time system:` / `Band:` (protokoly STEP).
- Oprava: Mikulášekov profil s trendom mohol na celej noci „utiecť“ (trend vysvetlil jednu vetvu, minimum na kraji);
  čas je teraz ohraničený na stred okna a riešenie na hranici sa zahodí.
- Porovnanie so STEP 5.01 (noc 23.4.2026, Mikulášekov model v STEP, celá noc): BO CVn +0.93 min, FY CVn +0.60 min,
  GH CVn +1.11 min oproti nám – v rámci chýb; STEP uvádza len formálne chyby a pri GH CVn nehlási parameter c na hranici.

## v0.16 – minimá z jednej noci (pozemné pozorovania)

- **Import VYVAR / VarAstro**: časový systém sa berie z hlavičky (stĺpec `BJD_TDB`, `HJD`…, riadok
  „Time:“) – predtým sa podľa veľkosti čísel hádalo JD_UTC. Z hlavičky sa doplní aj hviezda, filter,
  pozorovateľ a typ premennej.
- **O−C → „Minima z nocí…“**: v každej noci sa nájdu minimá, neúplné sa vyradia (jedna vetva, okraj noci,
  medzera v jadre) a čas sa zmeria piatimi metódami: Kwee–van Woerden, bisektor (vyhladená krivka),
  symetrický polynóm (stupeň podľa BIC), Mikulášekov profil (trend podľa BIC) a šablóna modelu zákrytov.
  Chyba = blokový bootstrap rezíduí voči hladkej krivke × β (červený šum) × 1.6 (kalibrácia na umelých
  minimách) ⊕ rozptyl metód. Minimá s nezhodou metód sa označia „pochybné“ a automaticky sa do O−C nepridajú.
- Umelé minimá (EA/EW, šum 0.005–0.02 mag, červený šum, odľahlé body) ukázali: chyby KvW sú podhodnotené
  ~1.3–2× (zhoda s Mikulášek a kol. 2006); **lineárny trend** (extinkcia, 0.02–0.08 mag za noc) posunie čas
  minima EW o 1.5–5 min – symetrický polynóm s trendom to nerieši (degenerácia, rms 10–17 min), program preto
  ukáže, o koľko by čas posunul fit s trendom.
- Overenie na noci 23.4.2026 (pole BO CVn, 9 hviezd): úplné minimá BO CVn, FY CVn, GH CVn, FW CVn; neúplné
  (FZ CVn, NSVS 5096293, FU CVn) vyradené. Voči efemeride z TESS (s16–s77): BO CVn O−C +0.9 min
  (σ 0.3 min, všetkých 5 metód +0.7…+1.7), FY CVn +0.8 ± 3.3 min; GH CVn leží medzi lineárnou (−9.5 min)
  a kvadratickou (+8.4 min) extrapoláciou z TESS – jedno pozemné minimum rozhodne o zmene periódy.

## Testy

```
python -m pytest tests      (alebo python tests\test_core.py a python tests\test_faza1.py)
```

Overuje GLS proti nezávislej implementácii (Zechmeister & Kürster 2009), nájdenie frekvencie a jej chyby
na syntetických dátach, P vs P/2 pri zákrytovej dvojhviezde, časové prevody (HJD vs BJD ≈ 69 s ± 4 s,
spätné prevody), detrend, outliery, binning, import formátov a uloženie projektu.

`test_oc.py`: čítanie miním, apsidálny posun proti presnému vzťahu Sterne (1939), LTTE pre kruhovú dráhu,
obnovenie parametrov LTTE a apsidálneho pohybu zo syntetických miním, výber modelu cez BIC.

`test_ebmodel.py`: vzorce profilov, obnovenie parametrov zo syntetickej krivky, časy miním s vloženým O−C,
XY Cet (perióda a φ_II = 0.5).

`test_faza1.py`: PDM, AoV, Lafler-Kinman a ANOVA proti priamym výpočtom podľa článkov, nájdenie frekvencie
všetkými metódami, BLS, chyby periódy proti Monte Carlo, permutačný FAP (signál vs šum), prewhitening
troch frekvencií, popisy harmonických a periódy XY Cet a AG Ari proti literatúre (ak sú dáta v priečinku).

## Štruktúra

```
main.py              spustenie
lca/core/            výpočty bez GUI (model, io, timesys, preprocess, period, project_io,
                     methods, multifreq, consensus, significance, ebmodel, oc)
lca/gui/             okná (main_window, tabs, ebtab, octab, dialogs, plots, theme)
lca/i18n.py          preklady CZ/EN
tests/               testy jadra
```

## v0.17.0 – paleta príkazov, HTML report, SWINGERsim
- **Ctrl+K** (alebo Ctrl+Shift+P): paleta príkazov – napíš časť názvu (bez diakritiky, CZ aj EN), Enter spustí. Hľadá v menu, kartách aj tlačidlách; posledné príkazy sú navrchu.
- **Ctrl+R** (Súbor → Report hviezdy): samostatný HTML súbor (krivka, fázový diagram + model EB, O−C + model, odvodené parametre s chybami, tabuľka miním, história dát). Dá sa poslať mailom alebo vytlačiť do PDF.
- **SWINGERsim** (karta O−C alebo Súbor → „SWINGERsim (export / model)…“): export `minima_<názov>.csv` (pair,type,time,sigma,source,method; BJD_TDB), `lc_<názov>_<pár>.csv` (time,flux,sigma,segment; voliteľne binovanie a len okolie zákrytov) a kostra `<názov>_fit.yaml` (trojhviezda = custom hierarchia, 2+2 = preset). Hmotnosti v YAML sú TODO – doplniť pred `swingersim fit`. Výsledky `stage1_oc.csv`, `stage2_residuals.csv` alebo `*_predictions.csv` sa dajú načítať späť a zobrazia sa v O−C fialovou farbou.
- Grafy s > 30 000 bodmi sa kreslia s prerieďovaním (peak) – plynulé aj pri Kepler/TESS 2-min dátach.

## v0.19.0 – Späť/Znova, inšpektor, spoločný výber, pracovisko poľa/noci
- **Ctrl+Z / Ctrl+Y** (Úpravy → Späť/Znova): vracia všetky úpravy dát (deaktivácia, mazanie, detrend, normalizácia, binning, sady) aj tabuľku miním O−C. Až 40 krokov; nezmenené polia sa medzi krokmi zdieľajú, takže to šetrí pamäť aj pri Kepler/TESS.
- **Ctrl+H** História úprav: časová os krokov, dvojklik = návrat do stavu (dá sa znova dopredu). **Porovnať** ukáže vybraný krok sivými bodmi pod aktuálnymi dátami (Dáta aj Fáza) + tabuľku N / σ bod-k-bodu / posun pred a po.
- **Inšpektor bodu** (klik na bod v grafe Dáta alebo Fáza, Ctrl+Shift+I): čas, BJD_TDB, fáza a epocha, reziduum voči modelu (aj v σ), najbližšie minimum O−C, história sady; tlačidlá Aktívny ⇄, Do výberu, Priblížiť.
- **Spoločný výber**: výber v Dátach a vo Fáze je ten istý; minimá O−C, okolo ktorých sú vybrané body, sa v O−C zvýraznia žltým krúžkom a v tabuľke. Klik na minimum v O−C označí jeho body v Dátach a vo Fáze (dajú sa hneď deaktivovať).
- **Karta Pole / noc**: priečinok kriviek jednej noci (napr. VYVAR varastro) → karta pre každú hviezdu (mini krivka, minimum ± σ, O−C voči VSX, farba stavu). **Sledovať priečinok**: nové alebo prepísané súbory sa spracujú automaticky 4 s po poslednej zmene. Na karte: Otvoriť (hviezda ako projekt) a → O−C. Filtrovanie, hľadanie, export miním celého poľa.

## v0.19.1 – prepojenie so SWINGERsim: čas TESSCut, expozícia, predpovede, metóda miním
- **Čas TESSCut = čas hviezdy.** TIME výrezov z plných snímkov je barycentrický čas pre jeden pevný smer v obraze (Handberg a kol. 2021, AJ 162, 170, kap. 3.3), nie pre hviezdu – rozdiel sekundy až desiatky sekúnd, mení sa so sektorom aj počas roka. Teraz t = TIME − TIMECORR + r·n/c (r = barycentrická poloha stredu Zeme, astropy; poloha TESS voči Zemi zanedbaná, chyba ≤ 1.3 s). História sady ukáže rozsah opravy; bez stĺpca TIMECORR čas ostane a história to povie. Overenie: zhoda s astropy `light_travel_time` na 1 ms a so SWINGERsim `tesscut.bjd_at_target` na 0 s; pre hviezdu 7.2° od referenčného smeru oprava +21.0 až +44.8 s.
- **Expozícia bodu** (Vlastnosti sady, uložená v projekte, Späť/Znova): TESS, Kepler a TESSCut ju dostanú z FITS (TIMEDEL = kadencia), inak 0 = neznáma. Starší projekt sa načíta s neznámou expozíciou.
- **Export SWINGERsim – jeden súbor fit.lc na (filter, expozícia)**: `lc_<názov>_<pár>_<filter>_<expozícia>min.csv`, v YAML každý so svojím `band`, `exposure_min` a `n_sub` (body modelu najviac 2 min od seba, 1–15). Predtým išlo všetko do jedného súboru s `exposure_min` = šírka binu (bez binovania 0, aj pri 30-min FFI) a s filtrom TESS. Filtre: TESS, U B V, R/Rc, I/Ic, Gaia G/BP/RP; ostatné (Kepler Kp, ZTF, Sloan, ASAS-SN g, ATLAS) sa vynechajú s hlásením. Sady s neznámou expozíciou: 0 + upozornenie.
- **Binovanie pre SWINGERsim so známym oknom**: n = šírka/expozícia susedných bodov bez medzery, rovnaké váhy, neúplné skupiny vypadnú; okno = (t_n − t_1) + expozícia (TESS: presne n·expozícia). Overenie na krivke 2+2 zo SWINGERsim (2-min a 10-min body, binovanie 10 min): model s exportovaným `exposure_min` 10, `n_sub` 5 sa zhoduje s dátami do 4.4e-6 (bez rozmazania až 1.5e-4).
- **Predpovede stage 1** (`stage1_predictions.csv`, stĺpec `time_bjd_tdb`) sa dajú načítať späť do O−C (predtým chyba „not a SWINGERsim … table“).
- **Stĺpec `method` v tabuľke miním**: `LCA:night:kvw+mik…` (minimum z noci, vážený priemer metód), `LCA:eb-model`, `LCA:p+s mean`, metóda zo stĺpca importovanej tabuľky; inak `LCs_analysis`. Metóda sa ukladá do projektu (kľúč `m`).
- Pri zahrnutých sadách s rôznymi časovými systémami dialóg SWINGERsim tabuľku miním nezapíše a vyzve na prevod (predtým chyba „time system ?“).
- Testy: `tests/test_v0191.py` (čas výrezu proti astropy, výrez s TIMECORR aj bez neho, kadencia z FITS, filtre, binovanie s presným oknom na analytickej krivke, súbory podľa filtra a expozície, YAML, projekt a Späť/Znova, predpovede stage 1, metóda miním, GUI dialógy v režime offscreen).

## v0.19.2 – zarovnanie sád so spoločným modelom a trendom v čase
- **Problém (AH Cep, TESS SPOC s84+s85):** pri jasnej (saturovanej) hviezde hladina „pláva“ medzi vypínaniami motorčekov (momentum dumps, medzery ~0.2 d) až o 0.1 mag a v medzere skočí. Vo fázovom diagrame ležal každý obeh o kus vyššie alebo nižšie (~30 pásov). Posun sady ani úseku to neopravil (rms 25.4 → 25.3 mmag).
- **Nový režim `normalize.model_align(..., trend="auto" | dni, break_gap=0.1)`:** spoločný fázový model (Fourier/spline podľa BIC) + hladký trend Δm(t) = kubický B-spline v čase, zvlášť pre každý úsek medzi medzerami > break_gap (v medzere smie trend skočiť). Uzly štandardne nie hustejšie než raz za periódu (ručne najmenej 0.5 P): periodický kubický spline s uzlom raz za periódu je len konštanta, takže trend nemôže zjesť zákryty. Rozostup uzlov podľa BIC z {1, 1.5, 2, 3, 5} × P alebo len posun úseku; pri ≥ 10 cykloch aj 0.5 a 0.75 P (uzly v úsekoch nie sú zladené s fázou, spoločný model z mnohých cyklov – hĺbka minima AH Cep 0.282–0.284 mag pre 0.3–1 P). Pri > 15 000 bodoch sa model vyberá na preriedených dátach, konečný fit na všetkých. So škálou je aj amplitúda plynulá funkcia času a(t) (B-spline, uzly ≥ 2 P, priemer 1 v referenčnej sade; úsek bez pokrytia fázy má 1): aditívna chyba pozadia / únik toku mení v mag aj hĺbku zákrytov.
- **Výsledok AH Cep:** s84+s85 rms 25.4 → 4.3 mmag (BIC zvolí uzly 0.5 P = 0.89 d), so škálou 3.5 mmag a sedia aj minimá (pred momentum dump je hĺbka až o 8 % menšia), všetky obehy na jednej krivke. Šesť sektorov (s57–s85) s P = 1.77474 d: rms 21.8 → 4.9 mmag. S periódou 1.774582 d (z dvoch sektorov) sa minimá rozídu – trend mení len hladinu, perióda musí byť presná. XY Cet: trend takmer nulový (rozpätie 3.7 mmag, varovanie sa neukáže).
- **GUI:** tlačidlo **Zarovnat sady** vo fázovom diagrame (jedno kliknutie, bez dialógu, Ctrl+Z); v dialógu Normalizovat / zarovnat sady nová voľba „Společný model + plynulý trend v čase“ (predvolená, ak je perióda), rozostup uzlov [× P] a medzera pre skok. Nové varovanie pod fázovým diagramom, keď hladina medzi cyklami pláva viac než dovoľuje šum (`normalize.level_drift`, prah 3 mmag); tlačidlo pri varovaní teraz robí model + trend + škálu.
- Oprava: kľúč textu `nm_gap` bol v i18n dvakrát – stav minima „medzera v jadre“ v okne Minimá z nocí sa zobrazoval ako „Mezera mezi úseky [d]“. Kľúč dialógu normalizácie je teraz `nm_seg_gap`.
- Handbook CZ: kap. 5.7 (trend v čase, vzorec, prečo uzly ≥ P, príklad AH Cep), kap. 7 (tlačidlá Zarovnat sady a Zarovnat (model + trend)).
- Tlačidlo Zarovnat sady aj varovanie používajú trend + škálu; v dialógu je škála predvolene zapnutá, ak je perióda.
- Testy: `tests/test_normalize.py` (+5: plynulá zmena amplitúdy, drift ako TESS so skokmi v medzerách – oprava aj zachovaná hĺbka zákrytu, čisté dáta bez zmeny, detekcia pásov, pozemné noci = posun noci).

## v1.0.0-beta – opravy z prehliadky kódu, filtre Kepler, SDSS a Pan-STARRS pre SWINGERsim
Prvá verzia 1.0 (beta): prehliadka kódu so zameraním na časy miním a prepojenie so SWINGERsim; každá oprava má test (`tests/test_v100.py`, 9 testov) a overenie na umelej zákrytovej dvojhviezde s treťou hviezdou (minimá z modelu −1.3 ± 6.8 s proti skutočným časom pri udanej chybe 8 s; export → SWINGERsim stage 1 → načítanie späť so zhodou 0.0 s; odkomentovaná kostra spustí stage 2).

**Opravy**
- **Časový systém kostry SWINGERsim (dôležité):** pri dátach v HJD<sub>UTC</sub>/JD<sub>UTC</sub> so súradnicami sa minimá zapísali v BJD<sub>TDB</sub>, ale kostra YAML dostala `time_system: HJD_UTC` – SWINGERsim ich previedol druhý raz a minimá boli o 69 s posunuté. Teraz ide do `fit.time_system` systém z hlavičky zapísanej tabuľky (`swinger.file_time_system`). Bez zapísanej tabuľky miním (zmiešané časové systémy) sa kostra nezapíše.
- **Chyba binovaného bodu pre SWINGERsim (dôležité):** poistka proti podhodnoteným chybám počítala rozptyl bodov okolo priemeru binu, takže zahrnula sklon vetvy zákrytu – vo vetvách bola chyba 4.4× väčšia než formálna (váha ~20× menšia), na dne 1.4×. Teraz rozptyl okolo priamky (4–5 bodov) alebo paraboly (od 6) v bine; podhodnotené chyby zachytí ďalej (`swinger._bin_scatter`).
- **O−C excentrickej dráhy:** fit bez apsidálneho modelu (lineárny, kvadratický, LTTE) kládol sekundárne minimá vždy na fázu 0.5. Pri φ<sub>II</sub> = 0.45 vyšlo T0 o 72 min vedľa a rms 72 min. Teraz E = n + φ<sub>II</sub> pre sekundárne minimá (`OCModel.phII`, nastaví fit); predpoveď (`predict.Ephemeris`) posun nepridáva druhý raz; bootstrap používa ten istý model.
- **Obnoviť pôvodné po prevode času:** prevod času previedol len časy, nie uložené pôvodné – obnovenie vrátilo časy v starom systéme s menom nového (HJD → BTJD: o 2 457 000 d vedľa). Teraz sa prevádzajú aj pôvodné časy.
- **Model SWINGERsim v O−C:** časy modelu (BJD<sub>TDB</sub>) sa prevedú do časového systému sád (pri HJD bol model o ~1 min vedľa); načíta sa len pár zvolený v poli Pár (predtým pri chýbajúcom páre model iného páru); tabuľky bez stĺpcov `pair` a `type` (astrometria, radiálne rýchlosti) sa odmietnu.
- **Kostra YAML:** zakomentovaný blok `stage2` (`bjd_t0` deň pred prvým minimom alebo bodom, `anchor`, návrh `free`) a riadok `run: {t_max_yr: …}` – krivky `fit.lc` použije až stage 2, `swingersim fit` bez neho beží len stage 1. Excentricita z fitu O−C patrí exportovanému páru (predtým vždy páru A). Pri prípojení druhého páru (append) ostanú v kostre krivky a excentricita prvého páru.
- **Minimá z nocí:** každá sada sa meria vo svojich jednotkách (mag alebo tok); pri projekte s oboma sa magnitúdové sady predtým merali obrátene.
- Text `nm_trend` bol v i18n dvakrát (od v0.19.2): okno Minimá z nocí ukazovalo pri stave „vliv trendu“ text dialógu normalizácie. Kľúč dialógu je teraz `nm_trend_mode`; test kontroluje jedinečnosť všetkých kľúčov i18n a tips.
- Hlásenie po exporte už nespomína WSL a pripomína, že krivky použije až stage 2.
- Popis v `minimum.py` a v príručke (11.3): výsledný čas minima z noci je vážený priemer metód, nie medián.

**Filtre Kepler, SDSS a Pan-STARRS pre SWINGERsim**
- SWINGERsim pozná nové filtre (modelové atmosféry MIST, `stellar_model.atmosphere`): `Kepler`, `SDSS_u` … `SDSS_z`, `PS_g` … `PS_y`. Export ich teraz zapisuje namiesto vynechania: Kepler `Kp` (alebo zdroj Kepler) → `Kepler`; `g r i z y` zo zdroja Pan-STARRS → `PS_*`; `u g r i z` zo zdroja SDSS (alebo názvy `SDSS_g`, `PS1_z`) → `SDSS_*`, `PS_*`. Malé písmená bez takého zdroja (ZTF, ASAS-SN) sa ďalej vynechávajú.
- Kostra YAML má riadok `# stellar_model: {atmosphere: mist}` (atmosféry MIST namiesto čierneho telesa, odporúčané pre hviezdy rôznych teplôt).
- Vyžaduje SWINGERsim s modelovými atmosférami (kapitola *Model atmospheres*); starší SWINGERsim filtre Kepler, SDSS a PS odmietne.
- Testy: `tests/test_v0191.py` rozšírené (mapovanie filtrov, súbor Kepler 29,425 min s n_sub 15).
- Testy `test_palette_score` a `test_thin_big_plot` (`tests/test_v017.py`) sa bez PySide6 preskočia (`pytest.importorskip`), ako ostatné testy GUI; predtým v prostredí bez GUI (napr. `.venv` SWINGERsimu) zlyhali s `ModuleNotFoundError`.
