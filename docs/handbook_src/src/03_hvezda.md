# 4. Karta Hvězda a přehlídky

Karta **Hvězda** spojuje identifikaci hvězdy v katalozích se stažením fotometrie z velkých přehlídek. Výsledkem jsou souřadnice (nutné pro převod času), typ proměnnosti, katalogová perioda a sady dat převedené do BJD<sub>TDB</sub>.

<div class="why">

**Proč a kdy – karta Hvězda**

Hvězdu vyhledejte **vždy jako první**, i když máte vlastní data. Program z katalogů potřebuje tři věci: **souřadnice** (bez nich nejde převod času na BJD<sub>TDB</sub> ani stažení dat z přehlídek), **typ proměnnosti** (rozhoduje mezi P a 2P, kap. 8.4, a o tom, zda se nabídne fit apsid) a **katalogovou periodu** (nezávislá kontrola vašeho výsledku).

</div>


<figure><img src="img/A01_hvezda_hledani.png"><figcaption>Obr. 4.1 – Karta Hvězda po vyhledání XY Cet: vlevo vyhledávání a přehlídky, vpravo tabulka „Údaje z katalogů“ (VSX, Gaia DR3, TIC) a odkazy na webové databáze.</figcaption></figure>

## 4.1 Vyhledání hvězdy

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Název** | prázdné | Označení hvězdy (`XY Cet`, `BO CVn`, `TIC 123456`, `KIC 8410637`). Uloží se do projektu a použije pro vyhledávání. |
| **nebo souřadnice** | prázdné | RA a Dec v šestinásobném tvaru (`02 59 33.5 +03 31 03`) nebo ve stupních (`44.8897 3.5176`). Má přednost před názvem, když jméno katalogy neznají. |
| **Vyhledat v katalozích** (Ctrl+F) | – | Paralelně se zeptá katalogů VSX, SIMBAD, GCVS, Gaia DR3 a TIC; výsledky vypíše do tabulky **Údaje z katalogů**, doplní souřadnice do panelu Hvězda a typ proměnnosti do projektu. Potřebuje internet. |
| **Údaje z katalogů** (tabulka) | – | Sloupce Katalog – Parametr – Hodnota. Typ proměnnosti, perioda, epocha, rozsah jasnosti, trvání zákrytu (% P), spektrum, Gaia klasifikace a její pravděpodobnost, TESS magnituda a kontaminace apertury (TIC). |
| **Použít periodu a epochu z VSX/GCVS** | – | Nastaví P a T0 z VSX (není‑li, z GCVS) do fázového diagramu. |
| **Použít periodu z Gaia DR3** | – | Nastaví periodu z Gaia. Gaia má řídká měření: u zákrytových dvojhvězd často uvádí P/2 nebo alias, vždy ověřte. |
| **Odkazy** | – | Otevřou hvězdu v prohlížeči: SIMBAD, VSX, AAVSO, O−C Gate (VarAstro), ADS, VizieR, Aladin, ESASky, MAST, ZTF/SNAD, ASAS‑SN. |
| **Stažené sady automaticky zarovnat (bez posunu v Y)** | zapnuto | Po stažení posune nové sady na nulový bod největší existující sady (podle společného modelu, je‑li známa perioda; jinak mediánem) – viz 5.6 Normalizace. |

| Katalog | Co dodá |
|---|---|
| VSX (AAVSO) | typ proměnnosti, perioda, epocha, rozsah, trvání zákrytu v % P |
| GCVS | totéž z Obecného katalogu proměnných hvězd |
| SIMBAD | souřadnice, typ objektu, spektrum |
| Gaia DR3 | příznak proměnnosti, klasifikace a její skóre, perioda EB / pulzací |
| TIC | TESS magnituda, kontaminace apertury okolními hvězdami |

<div class="warn">Katalogové efemeridy bývají staré. Příklad: efemerida BO CVn z VSX dává dnes O−C ≈ +42 min. Pro O−C vždy počítejte vlastní efemeridu z dat (kap. 11).</div>

<div class="why">

**Proč a kdy – vyhledání**

- **Název nebo souřadnice:** souřadnice zadejte, když jméno katalogy neznají (nová proměnná, označení z vašeho programu) nebo když je v okolí víc hvězd a chcete mít jistotu, že jde o tu správnou.
- **Proč víc katalogů najednou:** každý katalog má něco jiného – VSX nejlepší typ a efemeridu, Gaia nezávislou klasifikaci, TIC kontaminaci apertury TESS. Rozpory mezi nimi (jiný typ, poloviční perioda) jsou samy o sobě užitečná informace.
- **Použít periodu z VSX/GCVS:** jako *start* pro fázový diagram, když nechcete hledat periodu od nuly. Pro O−C a předpovědi ji nepoužívejte – katalogové efemeridy bývají desítky let staré (BO CVn: O−C +42 min).
- **Použít periodu z Gaia:** jen když jiný katalog periodu nemá. Gaia měří hvězdu řídce a nepravidelně, u zákrytových dvojhvězd často dává P/2.
- **Kontaminace z TIC:** vysvětlí, proč je hloubka zákrytu v TESS menší než ze Země a proč se v reziduích může objevit cizí perioda. Při kontaminaci > 10 % zvažte TESSCut s menší aperturou.
- **Automatické zarovnání stažených sad:** nechte zapnuté. Sektory a filtry mají jiný nulový bod; bez zarovnání by se křivky ve fázi nepřekrývaly a periodogram by viděl skoky mezi sadami jako signál.

</div>


## 4.2 TESS

<figure><img src="img/A02_hvezda_tess_seznam.png"><figcaption>Obr. 4.2 – Seznam produktů TESS pro XY Cet. Zaškrtnutý je jen sektor 31, TESS‑SPOC (600 s).</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Najít sektory TESS** | – | Vyhledá v archivu MAST všechny světelné křivky pro souřadnice hvězdy: SPOC (20 s, 120 s), TESS‑SPOC (z plných snímků FFI, 200–1800 s) a QLP. |
| **Jen kvalitní body (QUALITY = 0)** | zapnuto | Vynechá body s jakýmkoli příznakem kvality (TESS), u Keplera jen opravdu špatné body (viz 4.3). |
| tabulka **Stáhnout / Sektor / Zpracování / Kadence / Velikost** | – | Zaškrtnutím ve sloupci Stáhnout vyberete produkty ke stažení. |
| **Vybrat nejlepší pro každý sektor** | – | Pro každý sektor nechá zaškrtnutý jen jeden produkt v pořadí SPOC 120 s > TESS‑SPOC > QLP. |
| **Stáhnout vybrané sektory** | – | Stáhne soubory FITS (mezipaměť `~/.lca_cache`), každý sektor = samostatná sada. |

Tok PDCSAP (QLP: KSPSAP, od sektoru 56 DET_FLUX) se převede na magnitudu vztaženou k TESS magnitudě z TIC

$$
m_i = T_{\mathrm{mag}} - 2.5\,\log_{10}\!\left(\frac{F_i}{\operatorname{median}(F)}\right),\qquad
\sigma_{m,i} = \frac{2.5}{\ln 10}\,\frac{\sigma_{F,i}}{F_i}\approx 1.0857\,\frac{\sigma_{F,i}}{F_i}
$$

a čas BTJD na BJD<sub>TDB</sub> = BTJD + 2 457 000.

Co je dobré o TESS vědět:

- pixel má 21″, v apertuře bývají i sousední hvězdy (kontaminace z TIC). Hloubka zákrytu je pak menší a v reziduích se může objevit cizí perioda;
- orbita družice trvá ≈ 13.7 d; na jejích okrajích bývají rampy a rozptýlené světlo, které vytvoří falešné dlouhé periody (proto test koherence v Rozkladu, kap. 12).

<div class="why">

**Proč a kdy – TESS**

- **Které zpracování vybrat:** *SPOC 120 s (20 s)* je nejlepší – krátká kadence dává nejpřesnější časy minim a pipeline je nejlépe kalibrovaná. *TESS‑SPOC* (FFI, 200–1800 s) pro hvězdy, které neměly 2min kadenci. *QLP* až jako poslední – má vlastní detrending, který může potlačit dlouhé signály (rotace, dlouhé zákryty), a jiný nulový bod.
- **Proč „Vybrat nejlepší pro každý sektor“:** stejný sektor ve dvou zpracováních jsou **táž měření dvakrát**. Do O−C by se dostalo totéž minimum dvakrát, dostalo by dvojnásobnou váhu a chyby fitu by vyšly falešně malé.
- **Proč QUALITY = 0 zapnuto:** body s příznakem (rozptýlené světlo, momentum dump, kosmické záření) mají systematické chyby, které se tváří jako hvězda. Vypněte jen tehdy, když vám chybí body uprostřed důležitého minima a jste ochotni je zkontrolovat ručně.
- **Proč převod na magnitudu přes T<sub>mag</sub>:** aby měly různé sektory a zpracování přibližně stejnou hladinu a dalo se je kombinovat s pozemními daty v magnitudách.

</div>


## 4.3 Kepler

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Najít data Kepler** | – | Najde v MAST křivky mise Kepler (2009–2013, PDCSAP) podle KIC. KIC se zjistí z TIC podle souřadnic, nebo ho zadejte do pole **KIC**. |
| tabulka **Stáhnout / Čtvrtletí / Kadence / Velikost** | – | Výběr čtvrtletí (long cadence) nebo měsíců (short cadence). |
| **Stáhnout vybrané** | – | Stáhne zaškrtnuté soubory. |
| **Vše long cadence** | – | Zaškrtne všechna čtvrtletí s kadencí 29.4 min (≈ 90 d na soubor) – vhodné pro většinu proměnných. |
| **Vše short cadence** | – | Zaškrtne všechny měsíce s kadencí 58.9 s (≈ 44 000 bodů za měsíc) – pro rychlé pulzace a přesné časy minim. |

Maska kvality u Keplera je stejná jako výchozí maska balíčku *lightkurve*: zahodí korekce polohy, safe mode, desaturace a odlehlé body, ale ponechá příznaky rolling band a kosmického záření, které by jinak vyřadily asi 35 % dobrých bodů. Nad 200 000 bodů se pro hledání periody automaticky binuje (výsledek to uvede).

<div class="why">

**Proč a kdy – Kepler**

- **Long cadence (29.4 min)** stačí pro dvojhvězdy s periodou nad ≈ 1 d a pro rotaci. Nyquistova frekvence je ≈ 24.5 c/d.
- **Short cadence (58.9 s)** potřebujete pro δ Sct a jiné rychlé pulzace (nad ≈ 24 c/d by v long cadence vyšly jako alias) a pro přesné časy krátkých zákrytů (zákryt trvající 2 h má v long cadence jen 4 body).
- **Proč ne vždy short cadence:** 20× víc bodů = mnohem pomalejší výpočty a většinou nebyla k dispozici pro všechna čtvrtletí.
- **Proč vlastní maska kvality:** striktní q = 0 by zahodilo asi 35 % dobrých bodů (příznaky rolling band, kosmické záření na okolních pixelech). Program zahazuje jen body, které jsou opravdu špatné.

</div>


## 4.4 ZTF, ASAS‑SN a další přehlídky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **ZTF – Filtry g, r, i** | g, r zapnuto | Které filtry stáhnout; každý filtr (a každé pole ZTF) je samostatná sada. |
| **Poloměr hledání [″]** | 1.5 | Poloměr kolem souřadnic hvězdy (0.5–10″). Větší poloměr najde víc polí, ale i sousední hvězdy. |
| **Stáhnout ZTF** | – | Stáhne fotometrii ZTF z IRSA, jen body bez příznaků (catflags = 0). Hvězdy jasnější než ≈ 12.5 mag jsou saturované. |
| **Stáhnout ASAS‑SN (Sky Patrol)** | – | Stáhne data ASAS‑SN Sky Patrol v2 (vyžaduje `pip install skypatrol`). Filtry V a g jsou oddělené sady. |
| **Importovat CSV z ASAS‑SN…** | – | Načte CSV stažené ručně z webu asas-sn.osu.edu. |
| **Pan‑STARRS** | – | Pan‑STARRS1 DR2 (g, r, i, z, y): málo bodů, základna 2010–2014; hvězdy jasnější než ≈ 13 mag se vyřadí (saturace). |
| **Gaia DR3 epochy** | – | Epochová fotometrie G, BP, RP (2014–2017); čas TCB se převede na BJD<sub>TDB</sub>. Jen pro zdroje s epochovou fotometrií. |
| **SuperWASP** | – | SuperWASP DR1 (2004–2008), detrendovaný tok; každá kamera je samostatná sada (jiný nulový bod). |
| **TESSCut (FFI)** – sektory, velikost výřezu [px], **Stáhnout a změřit** | prázdné = všechny, 15 px | Výřez z plných snímků TESS a vlastní aperturní fotometrie s odečtením pozadí. Pro hvězdy bez křivky SPOC/QLP nebo pro kontrolu kontaminace. Čas se přepočte na BJD<sub>TDB</sub> hvězdy (viz níže). |
| **ATLAS** – API token, **Získat token…** | – | Token pro ATLAS forced photometry. „Získat token…“ ho jednorázově vytvoří ze jména a hesla; heslo se neukládá. |
| **Stáhnout ATLAS (fronta, může trvat minuty)** | – | Odešle úlohu do fronty serveru ATLAS (filtry c, o, od roku 2015), počká na výsledek, stáhne ho a úlohu smaže. |
| **Načíst soubor ATLAS…** | – | Načte výsledek ATLAS stažený ručně. |

<div class="why">

**Proč a kdy – pozemní přehlídky**

- **K čemu jsou:** dlouhá časová základna. TESS dá přesná data na 27 dní, ZTF, ASAS‑SN, ATLAS a SuperWASP roky až desetiletí. Perioda z deseti let je o řády přesnější a minima z let 2004–2020 prodlouží O−C, takže je vidět změna periody nebo třetí těleso.
- **Slabina:** řídká data (1 bod za noc) mají silné aliasy ±1 c/d a nehodí se na časy jednotlivých minim. Použijte je k určení periody a pro O−C přes sezónní minima (model zákrytů na datech jedné sezóny).
- **Proč každý filtr a kamera zvlášť:** každý má jiný nulový bod i jinou hloubku zákrytu (barva složek). Normalizace (5.7) je pak zarovná.
- **Poloměr 1.5″:** malý schválně – ZTF má úhlové rozlišení ≈ 2″ a větší poloměr by přimíchal sousední hvězdy. Zvětšete jen když hvězda nic nevrátí (vysoký vlastní pohyb).
- **Saturace:** jasné hvězdy (ZTF < 12.5 mag, Pan‑STARRS < 13 mag) mají zkreslené hloubky – raději je vynechejte, než aby zkazily periodu.
- **TESSCut:** když hvězda nemá křivku SPOC ani QLP, nebo když máte podezření na kontaminaci (můžete zmenšit výřez a ověřit, zda se signál nepřesouvá na sousední hvězdu).
- **Čas TESSCut:** sloupec TIME plných snímků je barycentrický čas pro jeden pevný směr v obraze, ne pro hvězdu (Handberg et al. 2021, AJ 162, 170, kap. 3.3); rozdíl je sekundy až desítky sekund a mění se se sektorem i během roku, takže v O−C by vypadal jako změna časování. Program proto čas opraví: $t_\mathrm{sc} = \mathrm{TIME} - \mathrm{TIMECORR}$ je čas na palubě a čas hvězdy je $t_\mathrm{sc} + \mathbf r\cdot\hat{\mathbf n}/c$, kde $\mathbf r$ je barycentrická poloha středu Země (astropy) a $\hat{\mathbf n}$ směr ke hvězdě. Poloha TESS vůči Zemi (do ≈ 60 poloměrů Země) se zanedbává, chyba je nejvýš 1.3 s. Historie sady ukáže rozsah opravy (např. „+21.0 to +44.8 s“); bez sloupce TIMECORR zůstane TIME a historie na to upozorní. Křivky SPOC 2 min a 20 s mají čas pro hvězdu už z pipeline.
- **ATLAS:** slabší hvězdy (do ≈ 18 mag) a základna od roku 2015; fronta je pomalá, proto jako doplněk.

</div>


Časy ze všech přehlídek se převádějí do jednoho systému: BJD<sub>TDB</sub>, nebo do systému sad, které už jsou v projektu.

<div class="note">Řídká pozemní data (ZTF má desítky bodů za sezónu) potřebují jiný frekvenční rozsah než TESS. Tlačítko <b>Auto rozsah</b> na kartě Periodogram ho určí z typické kadence (kap. 6).</div>

<div class="ex"><b>Příklad – XY Cet.</b> Vyhledání najde ve VSX typ EA, P = 2.7807 d a v TIC kontaminaci apertury. Najít sektory TESS vrátí sektory 4 a 31 v několika zpracováních; sektor 31 má jen TESS‑SPOC (600 s). Po stažení vznikne jedna sada s 3243 body (obr. 4.3).</div>

<figure><img src="img/A03_data_xycet.png"><figcaption>Obr. 4.3 – XY Cet, TESS s31 TESS‑SPOC po stažení (karta Data). Hlavní zákryty ≈ 0.65 mag; druhá orbita sektoru má mírně jinou hladinu (systematika zpracování).</figcaption></figure>
