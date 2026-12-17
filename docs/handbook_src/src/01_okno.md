# 2. Okno programu a společné ovládání

<figure><img src="img/A08_faze_fourier.png"><figcaption>Obr. 2.1 – Hlavní okno: vlevo panel <b>Sady pozorování</b>, nahoře nabídka a řada karet, uprostřed aktivní karta (zde Fázový diagram hvězdy XY Cet z TESS, sektor 31).</figcaption></figure>

Okno má čtyři části:

1. **Nabídka** (Soubor, Úpravy, Analýza, Hvězda, Zobrazení, Nápověda) – všechny příkazy programu na jednom místě.
2. **Panel Sady pozorování** vlevo – údaje o hvězdě a seznam načtených datových sad. Panel jde přesunout, odpojit (tlačítko vpravo nahoře) nebo zavřít; znovu ho otevřete přes Zobrazení.
3. **Karty** – Přehled, Hvězda, Data, Periodogram, Fázový diagram, Robustní analýza, Frekvence (prewhitening), Model zákrytů, O−C, Rozklad, Pole / noc. Každé kartě je věnována vlastní kapitola.
4. **Stavový řádek** dole – průběh výpočtu (ukazatel a tlačítko Zrušit), výsledky posledního kroku.

Dlouhé výpočty běží na pozadí; okno přitom reaguje a výpočet lze zrušit. Výpočty, které se dají rozdělit (permutace, PDM, BGLS, bootstrap), běží paralelně na více jádrech procesoru.

## 2.1 Nabídka

| Nabídka | Položka | Zkratka | Co dělá |
|---|---|---|---|
| Soubor | Nový projekt | Ctrl+N | Zavře aktuální projekt (zeptá se na uložení) a začne prázdný. |
| | Otevřít projekt… | Ctrl+O | Načte projekt `.lcaproj` se všemi sadami, nastavením a minimy. |
| | Uložit projekt / Uložit projekt jako… | Ctrl+S | Uloží projekt do souboru `.lcaproj` (JSON). |
| | Importovat data… | Ctrl+I | Načte textový soubor nebo CSV s měřeními (dialog Import, kap. 5.2). |
| | Exportovat aktivní data (CSV)… | | Zapíše aktivní body zapnutých sad (už s posuny a převody) do CSV. |
| | Exportovat sady jako protokoly (STEP/SILICUPS)… | | Každou sadu uloží jako textový soubor s hlavičkou `# Unit`, `# Time system`, `# Filter`. |
| | Report hvězdy (HTML)… | Ctrl+R | Samostatný HTML report s grafy a tabulkami (kap. 14). |
| | SWINGERsim (export / model)… | | Export minim a křivky pro N‑body simulátor SWINGERsim (kap. 14). |
| | Konec | Ctrl+Q | Ukončí program. |
| Úpravy | Zpět / Znovu | Ctrl+Z / Ctrl+Y | Vrátí / zopakuje poslední úpravu dat nebo tabulky minim (až 40 kroků). |
| | Historie úprav | Ctrl+H | Otevře panel s časovou osou úprav (kap. 2.4). |
| | Inspektor bodu | Ctrl+Shift+I | Otevře panel s údaji o bodu, na který kliknete (kap. 2.5). |
| | Odstranit trend… / Odlehlé body… / Binování… / Převod časového systému… / Normalizovat / zarovnat sady… | | Úpravy dat, stejné jako tlačítka na kartě Data (kap. 5). |
| | Aktivovat všechny body sady | | Zruší deaktivaci všech bodů vybrané sady. |
| | Obnovit původní data sady | | Vrátí sadu do stavu po importu (zruší detrend, posuny i smazání). |
| Analýza | Spočítat periodogram (zvolená metoda) | F5 | Spustí metodu zvolenou na kartě Periodogram. |
| | Významnost (permutace)… | | Permutační test FAP (kap. 6.6). |
| | Bootstrap chyba | | Chyba periody bootstrapem (kap. 6.5). |
| | Spustit robustní analýzu | F6 | Kap. 8. |
| | Frekvence: automatické hledání | | Automatický prewhitening (kap. 9). |
| | Model zákrytů: fitovat / časy minim | F7 | Kap. 10. |
| | O−C: fitovat | F8 | Kap. 11. |
| | Předpověď minim… | | Kap. 11.9. |
| | Rozklad: rozložit křivku | F9 | Kap. 12. |
| | Minima z nocí… | | Minima z pozemních nocí aktuálního projektu (kap. 11.3). |
| | Minima z celého pole (složka křivek)… | | Minima všech hvězd ve složce (kap. 13). |
| | Počet jader CPU… | | Kolik jader procesoru smí program používat (1 až počet jader). Uloží se. |
| Hvězda | Vyhledat v katalozích | Ctrl+F | Kap. 4. |
| | Použít periodu a epochu z VSX/GCVS | | Přenese katalogovou efemeridu do fázového diagramu. |
| | Najít sektory TESS / Stáhnout vybrané sektory / Stáhnout ZTF | | Zkratky tlačítek karty Hvězda. |
| Zobrazení | Paleta příkazů… | Ctrl+K | Kap. 2.6. |
| | Jazyk → Čeština / English | | Přepne jazyk rozhraní okamžitě, data zůstanou. |
| | Zobrazovat návody na kartách | | Zapne/vypne modré pruhy s nápovědou nahoře na kartách („Co zde mohu dělat“). |
| Nápověda | O aplikaci | | Verze programu a použité knihovny. |

## 2.2 Panel Sady pozorování

**Sada** (dataset) je skupina měření se společným nulovým bodem: jeden sektor TESS, jedna noc, jeden filtr jednoho pozorovatele. Program drží každou sadu zvlášť, protože různé sady mají různý nulový bod, šum i časový systém.

| Prvek | Co dělá |
|---|---|
| **Název** (hvězda) | Označení hvězdy; používá se pro hledání v katalozích a v reportu. |
| **RA (h m s nebo °)**, **Dec (° ' " nebo °)** | Souřadnice J2000. Přijímá sexagesimální (`02 59 33.5`) i desetinný zápis (`44.8897`). Jsou nutné pro převod JD → HJD/BJD a pro stahování z přehlídek. |
| Tabulka, sloupec **Použít** | Zaškrtnutá sada vstupuje do všech výpočtů; odškrtnutá zůstane v projektu, ale je ignorována (rychlé porovnání „se sadou / bez ní“). |
| sloupec **Název** | Název sady v barvě, kterou má v grafech. |
| sloupec **Body** | Aktivní / všechny body (např. 3243/3243). |
| sloupec **Filtr** | Fotometrický filtr (TESS, V, g, Clear…). |
| sloupec **Čas** | Časový systém sady (BJD_TDB, HJD, JD_UTC…). |
| sloupec **Δjas** | Posun jasnosti sady (po normalizaci nebo ručním zadání). |
| **Importovat data…** | Stejné jako Soubor → Importovat data (Ctrl+I). |
| **Vlastnosti…** (nebo dvojklik na řádek) | Otevře dialog vlastností sady (níže). |
| **Odebrat sadu** | Odstraní sadu z projektu (lze vrátit Ctrl+Z). |

### Dialog Vlastnosti sady

<figure><img src="img/D02_vlastnosti.png" style="max-width:420px"><figcaption>Obr. 2.2 – Vlastnosti sady.</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| **Název sady** | Libovolný popis (objeví se v legendě, reportu, tabulce minim jako „zdroj“). |
| **Filtr** | Fotometrický filtr; podle něj se např. odhaduje škála amplitudy při normalizaci. |
| **Pozorovatel** | Jméno nebo kód pozorovatele (přenáší se do exportů minim). |
| **Δt [d]** | Posun času celé sady. Použijte jen při známé chybě časové značky (např. nesprávně nastavené hodiny). |
| **Δjas** | Posun jasnosti celé sady (mag nebo tok). Ruční alternativa k normalizaci. |
| **Expozice bodu [s]** | Doba, přes kterou je jeden bod průměrem světla. U TESS a Kepler se vyplní sama (kadence z FITS), jinak 0 = neznámá. Používá ji export pro SWINGERsim (kap. 14.5) – model křivky se jí rozmaže. Binovaná sada ji ztrácí (okno bodu není známé). |
| **Jasnost** | `magnituda` nebo `tok` – jak program sadu interpretuje. U toku platí, že větší = jasnější; u magnitud opačně (osa grafu se otočí). |
| **Barva** | Barva bodů sady ve všech grafech (kliknutím se otevře výběr barvy). |
| Spodní řádek | Časový systém a počet bodů sady (jen informace). |

## 2.3 Ovládání grafů

Karty Data a Fázový diagram mají nad grafem stejnou lištu nástrojů. Ostatní grafy (periodogram, O−C, model) se ovládají jen myší.

| Prvek | Co dělá |
|---|---|
| **Posun** | Režim posouvání: tažení levým tlačítkem posouvá graf, kolečko mění měřítko (zoom kolem kurzoru). |
| **Zoom** | Tažením obdélníku přiblížíte vybranou oblast. |
| **Výběr** | Tažením obdélníku přidáte body do výběru (žluté kroužky). Výběr je společný pro všechny grafy: body vybrané ve fázi jsou vybrané i v čase. |
| **Celý graf** | Zruší zoom a ukáže všechna data. |
| **Deaktivovat** | Vybrané body vyřadí z výpočtů. V grafu zůstanou jako šedé křížky. |
| **Aktivovat** | Vybrané body znovu zahrne do výpočtů. |
| **Smazat** | Vybrané body odstraní ze sady úplně (vrátit lze jen Ctrl+Z nebo „Obnovit původní data sady“). |
| **Zrušit výběr** | Odznačí body bez změny dat. |
| **Chyby** | Zobrazí chybové úsečky bodů (u velkých dat zpomaluje kreslení). |
| Shift + tažení | Okamžitě deaktivuje body v obdélníku (bez výběru). |
| Ctrl + tažení | Okamžitě aktivuje body v obdélníku. |
| Klik na bod | Ukáže bod v Inspektoru (kap. 2.5). |
| Pravé tlačítko | Kontextová nabídka pyqtgraph: export grafu jako obrázek (PNG, SVG) nebo data (CSV), nastavení os. |

<div class="note">Deaktivace je bezpečnější než mazání: bod zůstane v projektu a kdykoli ho lze vrátit. Mazat má smysl jen zjevně chybná data (např. body se zápornou chybou).</div>

## 2.4 Historie úprav (Ctrl+H)

<figure><img src="img/B10_historie.png"><figcaption>Obr. 2.3 – Panel Historie úprav (vpravo) s porovnáním: šedé body = stav před odstraněním trendu, barevné = po něm. Tabulka pod časovou osou ukazuje změnu rozptylu.</figcaption></figure>

Každá změna dat (deaktivace, smazání, detrend, normalizace, binování, převod času, nová sada) i tabulky minim O−C se uloží jako krok. Uchová se až 40 kroků; nezměněná pole se mezi kroky sdílejí, takže historie i u dat z Kepleru zabere jen málo paměti (limit 400 MB).

| Prvek | Co dělá |
|---|---|
| Časová osa (seznam) | Kroky s časem a popisem, aktuální stav je zvýrazněný. Dvojklik = návrat do kroku. |
| **Vrátit sem** | Vrátí data i minima do vybraného kroku. Kroky „dopředu“ zůstávají, takže se lze vrátit zpět (Ctrl+Y). |
| **Porovnat** | Zobrazí vybraný krok šedými body pod aktuálními daty v grafu Data i Fáze a vyplní tabulku porovnání. |
| **Bez porovnání** | Skryje šedé body. |
| Tabulka porovnání | Pro každou sadu: počet bodů před/po, rozptyl bod‑k‑bodu σ před/po a medián změny jasnosti Δ. |

Rozptyl bod‑k‑bodu je robustní odhad šumu, který nezávisí na pomalé proměnnosti hvězdy:

$$\sigma_{\text{p2p}} = \frac{1.4826}{\sqrt 2}\;\operatorname{median}\left|\Delta y_i - \operatorname{median}(\Delta y)\right|, \qquad \Delta y_i = y_{i+1}-y_i .$$

Když úprava sníží σ_p2p, odstranila šum; když se změní hlavně Δ, posunula hladinu.

## 2.5 Inspektor bodu (Ctrl+Shift+I)

<figure><img src="img/B11_inspektor.png"><figcaption>Obr. 2.4 – Inspektor bodu po kliknutí na bod v minimu Y Cyg.</figcaption></figure>

Klikněte na libovolný bod v grafu Data nebo Fáze. Panel ukáže:

| Údaj | Význam |
|---|---|
| Sada, index | ze které sady bod pochází a jeho pořadí |
| Čas, BJD_TDB | čas v systému sady a přepočtený do BJD_TDB |
| Jasnost ± chyba | naměřená hodnota (s posunem sady) |
| Fáze, epocha E | poloha v aktuální efemeridě |
| Reziduum | data − model fázového diagramu, i v násobcích chyby (σ) – rychle odhalí odlehlý bod |
| Nejbližší minimum | nejbližší minimum v tabulce O−C a vzdálenost od něj |
| Stav | aktivní / neaktivní, ve výběru |
| Úpravy sady | historie úprav dané sady |

| Tlačítko | Co dělá |
|---|---|
| **Aktivní ⇄** | Přepne bod mezi aktivním a neaktivním (lze vrátit Ctrl+Z). |
| **Do výběru** | Přidá bod do výběru nebo ho z něj odebere. |
| **Přiblížit** | Přiblíží graf Data na ±0.3 d kolem bodu (např. celé minimum). |

## 2.6 Paleta příkazů (Ctrl+K)

<figure><img src="img/B12_paleta.png" style="max-width:640px"><figcaption>Obr. 2.5 – Paleta příkazů po napsání „minima“.</figcaption></figure>

Napište část názvu příkazu, bez diakritiky, česky nebo anglicky („minima“, „vsx“, „report“, „detrend“). Paleta prohledá všechny položky nabídky, karty i tlačítka (přes 160 příkazů), seřadí je podle shody a naposledy použité dá nahoru. Šipky ↑↓ vybírají, **Enter** spustí, **Esc** zavře. Řádek dole ukazuje počet nalezených příkazů.

## 2.7 Návody na kartách

Je‑li zapnuto Zobrazení → **Zobrazovat návody na kartách**, má každá karta nahoře modrý pruh s jednou větou, k čemu karta slouží. Tlačítko **Co zde mohu dělat** rozbalí seznam výpočtů a typický postup; **Skrýt** pruh zavře.
