# 5. Data: import, graf a úpravy

Dobrá analýza začíná u správně načtených dat: ve správném časovém systému, se známou chybou každého bodu a bez systematických chyb, které by se tvářily jako hvězda.

<figure><img src="img/B02_data_ycyg.png"><figcaption>Obr. 5.1 – Karta Data: Y Cyg, pět sektorů TESS (s15, s41, s55, s75, s82) binovaných po 10 min. Každá sada má svou barvu (vlevo panel Sady pozorování), časová osa je BJD<sub>TDB</sub> − 2458000.</figcaption></figure>

## 5.1 Karta Data

Nad grafem jsou nástroje grafu, které jsou stejné i na kartě Fázový diagram:

| Prvek | Co dělá |
|---|---|
| **Posun** | Režim myši: tažením posouváte graf, kolečkem měníte měřítko (obě osy; s Ctrl jen svisle). |
| **Zoom** | Tažením obdélníku přiblížíte vybranou oblast. |
| **Výběr** | Tažením obdélníku přidáte body do výběru (žluté kroužky). **Shift + tažení** body rovnou deaktivuje, **Ctrl + tažení** je aktivuje (funguje v každém režimu). |
| **Celý graf** | Zruší zoom a ukáže všechna data. |
| **Deaktivovat** | Vybrané body se přestanou používat ve výpočtech; v grafu zůstanou jako šedé křížky a jdou vrátit. |
| **Aktivovat** | Vybrané body znovu zahrne do výpočtů. |
| **Smazat** | Vybrané body odstraní ze sady (vrátit jde Ctrl+Z nebo **Obnovit původní data sady**). |
| **Zrušit výběr** | Zruší výběr bez změny dat. |
| **Chyby** | Zapnuto: kreslí chybové úsečky ±σ. U desetitisíců bodů TESS vypněte, graf bude rychlejší. |
| Klik na bod | Otevře **Inspektor bodu** (kap. 2.6). |

Pod grafem jsou tlačítka úprav (stejné položky jsou v menu **Úpravy**):

| Tlačítko | Co dělá | Viz |
|---|---|---|
| **Odstranit trend…** | Odečte polynom nebo spline (pomalé změny přístroje, extinkce). | 5.4 |
| **Odlehlé body…** | Najde a deaktivuje body vzdálené od klouzavého mediánu nebo od modelu. | 5.5 |
| **Binování…** | Zprůměruje body v časových binech do nové sady. | 5.6 |
| **Převod časového systému…** | Převede časy sady (nebo všech sad) do jiného systému. | 5.3 |
| **Normalizovat / zarovnat sady…** | Sjednotí nulové body sad, aby se křivky překrývaly. | 5.7 |
| **Aktivovat všechny body sady** | Vrátí do výpočtů všechny deaktivované body vybrané sady. | – |
| **Obnovit původní data sady** | Vrátí sadu do stavu po importu (čas, jasnost, chyby, všechny body aktivní). Úpravy zmizí. | – |

**Výběr je společný** pro graf Data, Fázový diagram i O−C: body vybrané ve fázi se zvýrazní i v čase, a minima O−C, v jejichž okolí leží vybrané body, dostanou žlutý kroužek. Klik na minimum v O−C naopak vybere jeho body v datech. Typické použití: ve fázovém diagramu vyberete podivnou skupinu bodů, v grafu Data uvidíte, že jde o jednu noc, a v O−C, že právě z ní je odlehlé minimum.

<div class="why">

**Proč a kdy – nástroje grafu**

- **Proč Deaktivovat a ne Smazat:** deaktivovaný bod se jen nepoužívá ve výpočtech, ale zůstane v projektu, je vidět v grafu a lze ho kdykoli vrátit. Při pozdější kontrole (nebo recenzi článku) tak víte, co a proč jste vyřadili. **Smazat** použijte jen pro zjevný nesmysl (chybně importovaný řádek, hlavička načtená jako data).
- **Proč je výběr společný pro Data, Fázi a O−C:** podivné body se nejlépe poznají ve fázi, jejich příčina (jedna noc, oblačnost, okraj orbity TESS) v čase a jejich důsledek (odlehlé minimum) v O−C. Propojení vám ušetří hledání.
- **Chyby vypnout:** u desítek tisíc bodů TESS zpomalují kreslení a zakrývají křivku; zapněte je, když posuzujete kvalitu jednotlivé noci.

</div>


## 5.2 Import

**Soubor → Importovat data… (Ctrl+I)** nebo tlačítko **Importovat data…** pod tabulkou sad. Lze vybrat více souborů najednou; každý soubor se stane jednou **sadou pozorování**. Před načtením se otevře dialog s náhledem.

<figure><img src="img/D01_import.png" style="max-width:820px"><figcaption>Obr. 5.2 – Dialog importu pro soubor z VYVARu (BO CVn, 23. 4. 2026). Program sám rozpoznal formát, 66 řádků hlavičky, sloupce, časový systém BJD<sub>TDB</sub>, filtr a pozorovatele. Vpravo dole je kontrola prvních načtených hodnot.</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| **Formát** | Vlastní (text/CSV), AAVSO (CSV z webu AAVSO, jedna sada na filtr), AAVSO Extended (hlavička, filtr, pozorovatel). Odhadne se z obsahu souboru. |
| **Oddělovač** | mezera/tab, čárka, středník…; odhadne se automaticky. |
| **Přeskočit řádků** | Počet řádků hlavičky na začátku souboru, které se nečtou. |
| **Desetinná čárka** | Čísla typu `9,6123` (CSV z Excelu v české lokalizaci). |
| **Sloupec čas / jasnost / chyba** | Pořadí sloupců (od 1). Chyba může chybět – pak se odhadne z rozptylu bod‑k‑bodu. |
| **Časový systém** | V jakém systému jsou časy v souboru (JD, HJD, BJD<sub>TDB</sub>, BTJD, MJD, RJD). Čte se z hlavičky (`BJD_TDB`, `Time:`, `Time system:`), jinak ho vyberte ručně – **nejdůležitější pole dialogu**. |
| **Přičíst k času** | Pro zkrácené časy, např. 2450000 + HJD. |
| **Jasnost** | magnituda nebo tok. |
| **Převést tok na magnitudu** | Aktivní u toku: převede m = −2.5 log<sub>10</sub>(F/medián F). |
| **Název sady, Filtr, Pozorovatel** | Popis sady (z hlavičky souboru, lze přepsat). |
| **Náhled souboru** | Prvních řádků souboru tak, jak jsou. |
| **Načtené hodnoty** | Jak program soubor pochopil (název, čas, jasnost, chyba) a celkový počet načtených řádků. Když čísla nesedí, změňte sloupce nebo oddělovač. |
| **OK / Cancel** | Načte / zruší. |

Rozpoznávané formáty: vlastní text/CSV, AAVSO CSV a Extended, VYVAR/VarAstro (časový systém ze sloupce nebo řádku `Time:`, hvězda, filtr, pozorovatel, typ proměnné), protokoly STEP (`# Unit`, `# Time system`, `# Filter`, `# Band`). Tabulky minim (O−C Gate, VarAstro) se načítají na kartě O−C (kap. 11).

<div class="warn">Proč na časovém systému záleží: když program považuje BJD<sub>TDB</sub> za JD<sub>UTC</sub>, je každý čas posunut až o ±8.3 min plus 69 s. Pro periodu to nevadí, pro O−C je to katastrofa.</div>

<div class="why">

**Proč a kdy – import**

- **Proč je každý soubor samostatná sada:** jiná noc, přístroj nebo filtr má jiný nulový bod, jiný trend a jinou kvalitu. Jako samostatnou sadu ji lze zvlášť zarovnat, zvlášť odstranit trend a v O−C ji poznáte jako zdroj minima (a celý zdroj vypnete, když je podezřelý).
- **Proč kontrolovat Časový systém:** chyba v časovém systému je jediná chyba, kterou později už nic neodhalí – data vypadají dobře, perioda vyjde, ale O−C je posunuté o minuty a s roční vlnou (Rømerovo zpoždění). Proto program systém čte z hlavičky a ukazuje ho na očích.
- **Proč chybí‑li chyba, odhadne se:** všechny výpočty váží body 1/σ². Bez chyb by noc se špatnou fotometrií měla stejnou váhu jako výborná noc.
- **Načtené hodnoty:** kontrolujte je vždy – posunutý sloupec (např. chyba místo jasnosti) se jinak projeví až nesmyslným periodogramem.

</div>


## 5.3 Časové systémy a převod

<div class="easy">

**Jednoduše řečeno:** Země během roku obíhá kolem Slunce, takže světlo od hvězdy k nám přichází jednou dřív, jindy později (až o 8 minut). Převod na BJD<sub>TDB</sub> „přesune“ každé měření do jednoho pevného bodu (těžiště Sluneční soustavy), aby časy z různých ročních období byly srovnatelné. Vzorec níže jen ukazuje, z jakých oprav se převod skládá – program ho počítá sám.

</div>

<figure><img src="img/D06_cas.png" style="max-width:380px"><figcaption>Obr. 5.3 – Převod časového systému: sada je v HJD (UTC), cíl BJD<sub>TDB</sub>.</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| první řádek | Současný systém vybrané sady → |
| **Cílový systém** | JD (UTC, geocentrický), HJD (UTC), BJD<sub>TDB</sub>, BTJD, MJD, RJD. |
| **Použít na: vybranou sadu / všechny sady** | Převede jen sadu vybranou v tabulce, nebo všechny zahrnuté sady. |

Převod potřebuje souřadnice hvězdy (panel Hvězda), protože heliocentrická a barycentrická korekce závisí na směru ke hvězdě. Počítá se knihovnou astropy (efemerida ERFA, funguje offline) podle definice Eastman a kol. (2010):

$$
\mathrm{BJD_{TDB}} = \mathrm{JD_{UTC}} + \underbrace{(\mathrm{TT}-\mathrm{UTC})}_{32.184\,\mathrm{s}\,+\,\text{přestupné s}} + \underbrace{(\mathrm{TDB}-\mathrm{TT})}_{\lesssim 1.7\,\mathrm{ms}} + \underbrace{\frac{\vec r_\oplus\cdot\hat n}{c}}_{\text{Rømerovo zpoždění}} + \dots
$$

- **Rømerovo zpoždění** $\vec r_\oplus\cdot\hat n/c$: světlo dorazí k Zemi dřív nebo později než k těžišti Sluneční soustavy, až o ±499 s podle polohy Země na dráze ($\vec r_\oplus$ = poloha Země vůči barycentru, $\hat n$ = jednotkový vektor ke hvězdě).
- **TT − UTC** = 32.184 s + přestupné sekundy, dnes 69.184 s.
- **HJD vs. BJD**: HJD vztahuje čas ke středu Slunce a ponechává UTC; těžiště Sluneční soustavy je až o ≈ 4 s jinde a k tomu 69 s z časové škály. Test programu: BJD<sub>TDB</sub> − HJD<sub>UTC</sub> ≈ 69 ± 4 s.
- Zkrácené systémy: BTJD = BJD<sub>TDB</sub> − 2457000, MJD = JD − 2400000.5, RJD = JD − 2400000.
- Převedou se i uložené původní časy sady, takže **Obnovit původní data sady** po převodu vrátí původní měření už v novém systému. (Do verze 0.19 vrátila časy ve starém systému, ale se jménem nového – například po převodu HJD → BTJD ležely časy o 2 457 000 d vedle.)

Doporučení: vše převádějte na **BJD<sub>TDB</sub>**. Data z přehlídek (TESS, Kepler, ZTF, Gaia) program převádí sám.

<div class="why">

**Proč a kdy – převod času**

- **Proč BJD<sub>TDB</sub>:** je to rovnoměrná časová škála vztažená k těžišti Sluneční soustavy – standard pro družice i pro O−C (Eastman a kol. 2010). HJD v UTC „skáče“ o přestupné sekundy a liší se od BJD o 69 s a až ±4 s podle polohy planet. Když spojíte minima v různých systémech, vznikne v O−C falešný skok nebo vlna.
- **Kdy převádět:** pozemní data v JD nebo HJD před spojením s TESS/Keplerem; importovaná minima z databází v HJD (karta O−C je převede sama).
- **Kdy ne:** data z přehlídek – program je už převedl; druhý převod by čas posunul podruhé.

</div>


## 5.4 Odstranění trendu

<figure><img src="img/D03_detrend.png" style="max-width:460px"><figcaption>Obr. 5.4 – Dialog Odstranit trend: lineární polynom na všechny sady.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Metoda** | polynom | *polynom* stupně n, nebo vyhlazovací *spline*. |
| **Stupeň** | 1 | Stupeň polynomu (0 = jen posun hladiny, 1 = přímka, 2 = parabola…). U spline určuje hladkost. |
| **Zvlášť pro úseky oddělené mezerou > [d]** | 0 (vypnuto) | Trend se fituje zvlášť pro každý úsek oddělený delší mezerou: orbity TESS (≈ 13.7 d → mezera 1 d), jednotlivé noci (mezera 0.3 d). |
| **Použít na** | vybranou sadu | Vybraná sada, nebo všechny zahrnuté sady. |

Pro úsek s časy $t_i$ se metodou nejmenších čtverců (jen aktivní body) najde polynom $p(t)=\sum_{k=0}^{n} c_k (t-\bar t)^k$ a pak

$$
m_i' = m_i - p(t_i) + \operatorname{median}(m) \quad\text{(magnitudy)},\qquad F_i' = F_i\,\frac{\operatorname{median}(F)}{p(t_i)}\quad\text{(tok)}.
$$

<div class="warn">Trend odstraní i skutečné pomalé změny hvězdy (rotace, dlouhá perioda, vlna O'Connellova jevu). Pro dvojhvězdu s periodou kratší než úsek je lineární trend po nocích bezpečný; pro hvězdu s periodou srovnatelnou s délkou úseku ne.</div>

<div class="why">

**Proč a kdy – odstranění trendu**

- **Kdy:** pozemní noc s extinkcí (srovnávací hvězda jiné barvy než proměnná), rampy na začátku orbit TESS, pomalé změny citlivosti; **před hledáním pulzací** (SX Phe: bez trendu se prewhitening zastavil po 4 frekvencích, s trendem našel všech 10).
- **Proč polynom nízkého stupně:** má málo parametrů, a proto „nesní“ skutečný signál kratší než úsek. Spline je pružnější, ale s hustými uzly odečte i zákryt nebo pulzaci.
- **Proč po úsecích (mezera):** každá noc a každá orbita TESS má svou systematiku. Jeden polynom přes celý sektor by ji nepopsal, polynom vysokého stupně by začal kopírovat hvězdu.
- **Kdy ne:** hvězdy s periodou srovnatelnou s délkou úseku (rotace, dlouhoperiodické EB, Mira) – trend by odstranil signál. Pro **časy minim z jedné noci** trend ručně neodstraňujte: dialog Minima z nocí posuzuje lineární trend sám (podle BIC) a ukáže, o kolik by posunul čas minima.

</div>


## 5.5 Odlehlé body

<figure><img src="img/D04_odlehle.png" style="max-width:330px"><figcaption>Obr. 5.5 – Dialog Odlehlé body.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Kolem klouzavého mediánu** | zapnuto | Reziduum každého bodu vůči mediánu sousedů v časovém okně, doplněné lokální parabolou a „podlahou“ ze strmosti křivky. Dna a kontakty zákrytů tak nejsou odlehlé, i když se v nich jasnost mění rychle. |
| **Kolem fázového modelu (známá perioda)** | – | Reziduum vůči Fourierovu modelu ve fázi (potřebuje periodu, aktivní jen po jejím nastavení). Přesnější u ostrých zákrytů. |
| **Okno klouzavého mediánu [d]** | 0.1 | Šířka okna. Musí být kratší než trvání zákrytu, ale obsahovat aspoň ~10 bodů. |
| **Práh [× robustní σ]** | 4.0 | Bod je odlehlý, když $\lvert r_i\rvert > \kappa\,\sigma_\mathrm{rob}$. |
| **Iterace** | 3 | Kolikrát se výpočet opakuje bez už vyřazených bodů. |
| **Použít na** | vybranou sadu | Vybraná nebo všechny sady. |

Robustní rozptyl z mediánové absolutní odchylky (MAD), který nezkreslí samotné odlehlé body:

$$
\sigma_\mathrm{rob} = 1.4826\cdot\operatorname{median}_i\bigl\lvert r_i - \operatorname{median}(r)\bigr\rvert
$$

(faktor 1.4826 dělá z MAD odhad σ pro normální rozdělení). Odlehlé body se jen **deaktivují**. Když je označeno víc než 3 % bodů, program upozorní a doporučí metodu „model“ – tolik odlehlých bodů většinou znamená, že metoda ořezává skutečný signál. Test: Y Cyg binovaný po 10 min, falešně označené body 9 % → 3 % díky lokální parabole.

<div class="why">

**Proč a kdy – odlehlé body**

- **Proč klouzavý medián:** nepotřebuje periodu, proto je vhodný jako první čištění surových dat. **Model ve fázi** použijte, jakmile periodu znáte: u ostrých zákrytů se medián nestihne přizpůsobit strmé větvi a mohl by ji označit za odlehlou.
- **Proč robustní σ (MAD) a ne obyčejná směrodatná odchylka:** odlehlé body samy zvětšují obyčejnou σ, takže by se „schovaly“. MAD na ně téměř nereaguje.
- **Proč práh 4 a ne 3:** při 10 000 bodech by práh 3σ čistě statisticky vyřadil asi 27 dobrých bodů, práh 4σ méně než 1.
- **Proč okno kratší než zákryt:** delší okno by medián „vyplnilo“ mimozákrytovou hladinou a dno zákrytu by vyšlo jako odlehlé.
- **Proč jen deaktivace a varování nad 3 %:** skutečných odlehlých bodů je obvykle méně než 1 %. Víc znamená, že metoda ořezává hvězdu – raději změňte okno nebo použijte model.

</div>


## 5.6 Binování

<figure><img src="img/D05_binning.png" style="max-width:260px"><figcaption>Obr. 5.6 – Dialog Binování.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Šířka binu [min]** | 10 | Délka časového binu. |
| **Min. bodů v binu** | 2 | Biny s menším počtem bodů se zahodí. |

Vytvoří **novou sadu** s váženými průměry v binech; původní sada se vypne (zůstane v projektu). Pro bin s body $m_j$ a chybami $\sigma_j$:

$$
\bar m = \frac{\sum_j m_j/\sigma_j^2}{\sum_j 1/\sigma_j^2},\qquad
\sigma_{\bar m} = \max\!\left(\Bigl(\sum_j \sigma_j^{-2}\Bigr)^{-1/2},\ \frac{s}{\sqrt{N}}\right)
$$

kde $s$ je rozptyl bodů v binu. Binování zrychlí výpočty u dlouhých řad (TESS 2 min → 10 min = 5× méně bodů) a sníží šum, ale rozmaže krátké děje: **bin musí být mnohem kratší než trvání zákrytu** (pravidlo: < 1/20 trvání).

<div class="why">

**Proč a kdy – binování**

- **Kdy:** dlouhé řady s krátkou kadencí (TESS 20 s / 120 s, Kepler SC), když jde o dvojhvězdu s periodou dní – výpočty budou 5–30× rychlejší a výsledek prakticky stejný.
- **Kdy ne:** rychlé pulzace (bin musí být mnohem kratší než perioda pulzace – δ Sct s periodou 30 min by 10min bin zničil), krátké zákryty, a před hledáním period v neznámé hvězdě.
- **Proč nová sada:** originál zůstane v projektu (jen vypnutý), takže se k němu můžete vrátit, třeba pro časy minim v plném rozlišení.
- **Proč chyba max(vážená, s/√N):** když jsou formální chyby podhodnocené, rozptyl bodů v binu ukáže skutečný šum. Brát větší z obou je konzervativní – bin nikdy nepředstírá větší přesnost, než data mají.

</div>


## 5.7 Normalizace a zarovnání sad

<div class="easy">

**Jednoduše řečeno:** každá noc nebo sektor může mít trochu jinou „nulu“ – celá křivka je posunutá nahoru nebo dolů. Program najde společný tvar křivky a každou sadu posune tak, aby na tento tvar co nejlépe pasovala.

</div>

<figure><img src="img/D07_normalizace.png" style="max-width:480px"><figcaption>Obr. 5.7 – Dialog Normalizovat / zarovnat sady.</figcaption></figure>

Různé přístroje, filtry a sektory TESS mají různé nulové body; bez zarovnání by se křivky ve fázi nepřekrývaly.

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Medián (posun hladiny, jako lightkurve)** | – | Každá sada se posune tak, aby měla stejný medián jako referenční. Rychlé, ale zkreslené, pokud sada pokrývá jen část fáze (např. jen zákryt). |
| **Podle společného modelu ve fázi (potřebuje periodu)** | – | Společná fázová křivka (Fourier nebo spline podle BIC) + posun každé sady, robustně (Huberovy váhy). Správné i při různém pokrytí fáze. |
| **Společný model + plynulý trend v čase** | zapnuto, je‑li perioda | Jako předchozí, ale místo jednoho posunu na sadu se fituje plynulý trend $\Delta m(t)$ (kubický spline v čase, zvlášť pro každý úsek mezi mezerami). Doporučeno pro TESS a víc sektorů. |
| **Rozestup uzlů trendu [× P]** | 0 = automaticky | Jak rychle se smí trend měnit. Automaticky vybere BIC z 1; 1,5; 2; 3; 5 × P (nebo jen posun úseku), při aspoň 10 cyklech i z 0,5 a 0,75 × P. Ručně nejméně 0,5 × P. |
| **Trend smí skočit v mezeře delší než [d]** | 0.1 | V mezeře delší než tato hodnota může hladina skočit (TESS: vypnutí motorků ~0,2 d; u pozemních dat každá noc). |
| **Referenční sada** | největší | Sada, jejíž hladina zůstane beze změny. |
| **Zvlášť pro každý úsek (sektor, noc)** | vypnuto | Posun se určí pro každý souvislý úsek zvlášť (noci s jinou extinkcí, orbity TESS). |
| **Mezera mezi úseky [d]** | 0.5 | Mezera, která odděluje úseky (jen pro režim bez trendu). |
| **Odhadnout i škálu amplitudy (jiný filtr)** | zapnuto, je‑li perioda | Kromě posunu i násobek amplitudy – jiný filtr nebo kontaminace má jinou hloubku zákrytu. Jen při dobrém pokrytí fáze. V režimu s trendem je škála plynulá v čase. |

Model pro bod $i$ sady $s$:

$$
m_i = a_s\,M(\varphi_i) + \Delta m_s + \varepsilon_i,\qquad \varphi_i = \operatorname{frac}\!\left(\frac{t_i - T_0}{P}\right)
$$

kde $M$ je společná fázová křivka, $a_s$ škála amplitudy (1 pro referenční sadu nebo bez volby škály) a $\Delta m_s$ posun sady. Parametry se hledají iterativně s Huberovými vahami $w_i = \min(1,\,3\sigma_\mathrm{rob}/\lvert r_i\rvert)$, takže jednotlivé špatné body výsledek nezkreslí. Stažená data z přehlídek se zarovnají na největší sadu automaticky (volba na kartě Hvězda).

**Trend v čase.** U jasných (saturovaných) hvězd v TESS SPOC hladina „plave“: mezi dvěma vypínáními motorků (momentum dumps, mezery ~0,2 d po 3–7 dnech) pomalu stoupá nebo klesá o několik setin magnitudy a v mezeře skočí. Ve fázovém diagramu pak každý oběh leží o kus výš nebo níž a křivky tvoří pásy – žádný posun celé sady ani sektoru to nespraví. Režim s trendem nahradí konstantu $\Delta m_s$ funkcí času:

$$
m_i = a(t_i)\,M(\varphi_i) + \sum_k c_{s,k}\,B_k(t_i) + \varepsilon_i ,
$$

kde $B_k$ jsou kubické B-spliny v čase s uzly po $h$ (obvykle $h \ge P$, viz níže), zvlášť pro každý úsek mezi mezerami delšími než zvolená hodnota (v mezeře smí trend skočit). Se zapnutou škálou amplitudy je i škála plynulá funkce času, $a(t) = \sum_k d_{s,k}\,B'_k(t)$ s řidšími uzly ($h' \ge 2P$), normovaná na průměr 1 v referenční sadě: chyba odečtení pozadí nebo únik toku z apertury mění v magnitudách nejen hladinu, ale i hloubku zákrytů. Úsek, který nepokrývá dost fáze, má škálu 1. Hladina referenční sady se zachová (vážený průměr jejího trendu = 0).

Proč uzly ne hustší než periodu: periodický kubický spline s uzlem jednou za periodu je jen konstanta (spojitost hodnoty, 1. a 2. derivace na hranicích periody vynutí nulové derivace). Trend proto nemůže napodobit zákryty ani jiný periodický signál – tvar křivky nese jen společný model $M$ a hloubky minim zůstanou zachované. Rozestup vybere BIC z $h \in \{1;\,1{,}5;\,2;\,3;\,5\}\,P$ nebo jen posun úseku. Když data pokrývají aspoň 10 cyklů, smí BIC vybrat i $h = 0{,}5\,P$ nebo $0{,}75\,P$ (rychlé náběhy před vypnutím motorků): uzly v jednotlivých úsecích nejsou sladěné s fází a společný model je určený z mnoha cyklů, takže trend tvar křivky nenapodobí – u AH Cep je hloubka sekundárního minima 0,282–0,284 mag pro $h$ od 0,3 do 1 $P$. U velkých souborů se výběr dělá na proředěných datech (nejvýš 15 000 bodů) a konečný fit na všech.


<div class="why">

**Proč a kdy – normalizace**

- **Kdy:** vždy, když kombinujete víc sad – sektory TESS, noci, různé přístroje nebo filtry.
- **Proč model ve fázi a ne medián:** medián závisí na tom, jakou část fáze sada pokrývá. Noc, která zachytila hlavně zákryt, má medián tmavší, a posun mediánem by ji zvedl – zákryt by byl mělčí a čas minima zkreslený. Společný model porovnává sady **ve stejné fázi**, takže na pokrytí nezáleží.
- **Kdy medián:** jen když ještě neznáte periodu (první náhled), nebo když každá sada pokrývá celou fázi mnohokrát (dlouhé sektory TESS).
- **Zvlášť pro každý úsek:** noci s jinou extinkcí, orbity TESS s jiným nulovým bodem.
- **Trend v čase:** když křivky jednotlivých oběhů leží ve fázi v pásech nad sebou (TESS SPOC u jasných hvězd, náběh na začátku orbity, víc sektorů za sebou). U pozemních nocí kratších než perioda je trend jen posun každé noci – výsledek je stejný jako „Zvlášť pro každý úsek“. Pozor: trend odstraní i skutečnou pomalou změnu jasnosti hvězdy (dlouhoperiodickou proměnnost třetí složky); tu hledejte v původních datech.
- **Zkontrolujte periodu po zarovnání:** u sektorů vzdálených roky musí být perioda přesná na ~10⁻⁵ d, jinak se minima rozjedou do stran (trend to nespraví, mění jen hladinu). Po zarovnání spusťte periodogram znovu – bez systematiky je perioda přesnější – a zarovnejte ještě jednou.
- **Škála amplitudy:** jen pro jiný filtr nebo jinou kontaminaci (QLP vs SPOC). Při slabém pokrytí fáze se posun a škála navzájem zastupují (degenerace) a výsledek je nestabilní – proto program škálu takového úseku nechá na 1. Skutečnou změnu hloubky zákrytu (třetí světlo, apsidy) škála schová – pro studium hloubky ji vypněte.

</div>

<div class="ex"><b>Příklad – AH Cep, TESS SPOC sektory 84 a 85.</b> Hvězda má T = 6,7 mag a je saturovaná; hladina mezi vypínáními motorků kolísá až o 0,1 mag. Se společným modelem a posunem sady zůstane rms 25 mmag a ve fázi je ~30 pásů nad sebou. Se společným modelem a trendem (BIC vybere uzly po 0,5 × P = 0,89 d) klesne rms na 4,3 mmag a všechny oběhy leží na jedné křivce; se škálou amplitudy v čase (před vypnutím motorků je hloubka zákrytu až o 8 % menší) 3,5 mmag a sedí i minima (obr. 5.9). Se všemi šesti sektory (s57, s58, s77, s78, s84, s85) dá trend s periodou 1,77474 d rms 4,9 mmag; s periodou 1,774582 d (určenou ze dvou sektorů) se minima rozjedou – perioda musí být přesná.</div>

<figure><img src="img/D08_zarovnani_trend.png"><figcaption>Obr. 5.9 – AH Cep, TESS SPOC s84 + s85: nahoře před zarovnáním (hladina „plave“, oběhy v pásech, varování pod grafem), dole po tlačítku Zarovnat sady (model + trend + škála v čase).</figcaption></figure>

<div class="ex"><b>Příklad – BO CVn, jedna noc z VYVARu.</b> Soubor se 123 body (60 s, filtr Clear) se načte s rozpoznaným BJD<sub>TDB</sub>; trend ani normalizace nejsou potřeba, minimum je celé uprostřed noci (obr. 5.8).</div>

<figure><img src="img/C03_data_bocvn.png"><figcaption>Obr. 5.8 – BO CVn, noc 23./24. 4. 2026 (VYVAR), po otevření hvězdy z karty Pole / noc.</figcaption></figure>
