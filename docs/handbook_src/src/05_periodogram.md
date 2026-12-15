# 6. Karta Periodogram

Periodogram je funkce frekvence, která říká, jak dobře data složená s danou periodou dávají hladkou křivku. Každá metoda má jinou představu o „hladké křivce“, a proto jiné slabiny. Karta Periodogram spouští **jednu** metodu (F5); když si nejste jisti, použijte Robustní analýzu (kap. 8), která jich spustí víc a rozhodne statisticky.

<figure><img src="img/A05_periodogram_gls4.png"><figcaption>Obr. 6.1 – GLS periodogram XY Cet (TESS s31). Nejvyšší pík 0.720 c/d odpovídá P/2 = 1.389 d; program to podle katalogového typu (EA) rozpoznal a do fázového diagramu nastavil 2P = 2.7777 d (zpráva pod grafem). Vodorovné čáry = hladiny FAP 10 %, 5 %, 1 %.</figcaption></figure>

## 6.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Metoda** | GLS | Jedna z deseti metod (tab. 6.2). Najetím myší na položku se zobrazí popis. Podle metody se ukážou jen její parametry. |
| **Min. frekvence [c/d]** | 0.05 | Nejnižší zkoumaná frekvence $f_\mathrm{min}$ = 1/nejdelší perioda. Nemá být menší než ≈ 1/T (T = délka dat). |
| **Max. frekvence [c/d]** | 10 | Nejvyšší frekvence. Rozumné maximum je asi polovina hustoty měření (Nyquist); TESS 2 min až 360 c/d. |
| **Převzorkování** | 10 | Kolikrát jemnější krok než 1/T (vzorec 6.1). 5–10 stačí. |
| **Harmonické** *(GLS multiharm., ANOVA)* | 2 | Počet harmonických v modelu. 1 = sinus. Zákrytové dvojhvězdy potřebují 2–4, jinak vyjde P/2. |
| **Biny** *(PDM, AoV)* | 10 | Počet fázových binů. Málo = hrubý tvar, mnoho = šum. Pro úzké zákryty víc (20–50). |
| **Překryvy** *(PDM)* | 2 | Počet vzájemně posunutých sad binů („covers“); zlepší stabilitu bez zmenšení binů. |
| **Iterace CLEAN** *(CLEAN)* | 200 | Kolik kroků CLEAN odečte vrchol spektrálního okna. |
| **Zisk (gain)** *(CLEAN)* | 0.5 | Jaká část nejvyššího vrcholu se odečte v jednom kroku (0.1–0.5; menší = stabilnější). |
| **Vážit chybami** | zapnuto | Body s menší chybou mají váhu $w_i = 1/\sigma_i^2$. Vypněte, pokud chyby nejsou spolehlivé (např. různé přístroje s podhodnocenými chybami). |
| **Spektrální okno** | vypnuto | Kreslí navíc periodogram samotného rozložení časů (6.4). |
| **Auto rozsah** | – | Nastaví $f_\mathrm{min}$ a $f_\mathrm{max}$ podle délky dat a typické kadence (ne mediánu mezer – ZTF by jinak ztratilo periody kratší než 4 d). |
| **Vypočítat** (F5) | – | Spočítá periodogram vybranou metodou. Průběh ukazuje stavový řádek; tlačítko vedle něj výpočet zruší. |
| **Významnost (permutace)…** | 200 permutací | Zeptá se na počet permutací a spočítá FAP permutačním testem (6.6). |
| **Bootstrap chyba** | 200 opakování | Chyba periody bootstrapem (6.5). |
| **Nejsilnější píky** (tabulka) | – | Frekvence, perioda a výkon nejvyšších vrcholů. **Klik na řádek** nastaví tuto periodu ve fázovém diagramu. |
| Řádek pod grafem | – | Nejlepší frekvence a perioda s chybou, amplituda, FAP, počet bodů N, délka dat T; poznámka o automatické volbě 2P; chyby σ<sub>P</sub> třemi metodami (LSQ / M&O'D, S‑C 1991, bootstrap). |

<div class="why">

**Proč a kdy – karta Periodogram**

- **Periodogram vs Robustní analýza:** Periodogram je *nástroj na kontrolu a zkoumání* – jedna metoda, celé spektrum, vlastní parametry. Rozhodnutí „která perioda je správná“ nechte Robustní analýze (F6), která porovná víc metod a P/2, 2P.
- **Kterou metodu kdy:** GLS pro sinusové křivky (pulzace, rotace, EW). Pro úzké zákryty (EA, zákryt trvá jen pár procent periody) dá sinus slabý pík – použijte **BLS** nebo **PDM/AoV**, které tvar nepředepisují. Pro řídká pozemní data s aliasy **CLEAN**, pro málo bodů **Lafler–Kinman**.
- **Proč Harmonické 2–4 pro dvojhvězdy:** dvě minima za oběh potřebují aspoň 2 harmonické, jinak model „vidí“ jen P/2.
- **Proč Vážit chybami:** noc s 3× větším šumem má mít 9× menší váhu. Vypněte, když chyby nejsou srovnatelné (různé přístroje, některé sady s podhodnocenými chybami) – jinak jedna sada s „optimistickými“ chybami přehluší ostatní.
- **Proč převzorkování 10:** šířka píku je ≈ 1/T. S menším krokem byste mohli vrchol přeskočit a dostat špatnou periodu; větší převzorkování jen zpomalí výpočet.
- **Proč Auto rozsah podle kadence a ne podle mediánu mezer:** ZTF měří jednou za noc, ale někdy i víckrát za noc. Medián mezer (1 d) by omezil hledání na periody nad 2 d a ztratili byste všechny kontaktní dvojhvězdy.

</div>


## 6.2 Frekvenční mřížka

Program pracuje ve frekvenci $f = 1/P$ (cykly za den, c/d). Krok mřížky

$$
\delta f = \frac{1}{\text{převzorkování}\cdot T}
$$

Šířka píku je ≈ 1/T; převzorkování 10 zaručí, že vrchol nepřeskočíte. Nejlepší píky se pak zpřesní jemnou mřížkou.

U dlouhých řad s mezerami (sektory TESS vzdálené roky) by plná mřížka měla miliony bodů. Metody PDM, AoV, LK, DFT, BGLS, ANOVA a BLS proto hledají **dvoustupňově**: hrubě po souvislých blocích (nekoherentní součet = obálka bez aliasového hřebene), potom plnou mřížkou jen kolem kandidátů. Výsledek je stejný, čas 10–60 s místo desítek minut.

## 6.3 Metody

<div class="easy">

**Jednoduše řečeno:** všechny metody dělají totéž: zkoušejí jednu periodu za druhou a měří, jak „hezká“ vyjde křivka. Liší se jen tím, co považují za hezké – GLS hledá křivku podobnou sinusovce, PDM křivku s co nejmenším rozptylem bodů, BLS krátký obdélníkový pokles. Vzorce níže přesně popisují, co která metoda počítá; pro použití stačí tabulka výše.

</div>

| Metoda | Princip | Nejlepší pro | Slabina |
|---|---|---|---|
| GLS (Zechmeister & Kürster 2009) | sinus + konstanta, váhy 1/σ² | pulzace blízké sinusu, rotace | u EB dá P/2 |
| GLS multiharm. | Fourierova řada s n harmonickými | EB, RR Lyr | víc harmonických = falešné subharmonické |
| ANOVA (Schwarzenberg‑Czerny 1996) | F‑statistika multiharm. modelu | ostré křivky, řídká data | pomalejší |
| BGLS (Mortier a kol. 2015) | bayesovská relativní pravděpodobnost | porovnání výšky píků | jen sinus |
| DFT (Deeming 1975) | amplitudové spektrum | rychlý přehled, amplitudy | bez vah |
| PDM (Stellingwerf 1978) | rozptyl ve fázových binech | libovolný tvar | falešná minima na vysokých f |
| AoV (Schwarzenberg‑Czerny 1989) | analýza rozptylu v binech | libovolný tvar | totéž |
| Lafler–Kinman (1965) | délka „struny“ ve fázi | málo bodů, ostré zákryty | citlivá na šum |
| BLS (Kovács a kol. 2002) | obdélníkový pokles | tranzity, úzké zákryty EA | jen poklesy |
| CLEAN (Roberts a kol. 1987) | dekonvoluce spektrálního okna | řídká data s aliasy | bez vah, bez FAP |

### GLS – zobecněný Lombův–Scargleův periodogram

Pro každou frekvenci se váženými nejmenšími čtverci nafituje sinus s konstantou a periodogram je poměrné zlepšení χ² oproti samotné konstantě:

$$
y(t) = c + a\cos 2\pi f t + b\sin 2\pi f t,\qquad
p(f) = \frac{\chi^2_0 - \chi^2(f)}{\chi^2_0},\qquad \chi^2 = \sum_i \frac{(y_i - y(t_i))^2}{\sigma_i^2}
$$

$p = 1$ znamená, že sinus vysvětlí vše. Multiharmonická verze má v modelu $\sum_{k=1}^{n}\left[a_k\cos 2\pi k f t + b_k\sin 2\pi k f t\right]$.

<div class="note"><b>Fyzika:</b> zákrytová dvojhvězda se dvěma podobnými minimy má nejsilnější sinusovou složku na <b>dvojnásobné frekvenci</b> (dvě minima za oběh). GLS proto u EW a EB dává P/2: XY Cet 1.389 d místo 2.7807 d (obr. 6.1). Program to ví – v robustní analýze testuje 2P a na kartě Periodogram nastaví 2P, když katalog uvádí zákrytový typ.</div>

### PDM, AoV, Lafler–Kinman – metody bez modelu

Data se složí do fáze a měří se, jak moc jsou body v každé fázi rozházené. Tvar křivky není předepsaný, takže fungují i pro ostré zákryty.

$$
\text{PDM:}\quad \Theta = \frac{s^2}{\sigma^2},\qquad s^2 = \frac{\sum_{j=1}^{M} (n_j - 1)\,s_j^2}{\sum_j n_j - M}
$$

($s_j^2$ rozptyl v binu j, $n_j$ počet bodů v binu, $M$ počet binů, $\sigma^2$ celkový rozptyl; perioda = **minimum** Θ.)

$$
\text{AoV:}\quad \Theta = \frac{\sum_j n_j(\bar y_j - \bar y)^2/(r-1)}{\sum_j\sum_{i\in j} (y_{i} - \bar y_j)^2/(N-r)}
\qquad
\text{LK:}\quad \theta = \frac{\sum_i (y_{i+1} - y_i)^2}{\sum_i (y_i - \bar y)^2}
$$

(AoV: r binů, maximum = perioda; LK: body seřazené podle fáze, minimum = perioda.) Na vysokých frekvencích (perioda srovnatelná s kadencí) dávají tyto metody falešná minima – body v jednom binu jsou pak sousední měření z téže noci. Program proto horní frekvenci omezí na 0.1/Δt (LK 0.05/Δt) a vypíše poznámku.

<figure><img src="img/A07_periodogram_pdm.png"><figcaption>Obr. 6.2 – PDM pro XY Cet: minimum Θ leží přímo na skutečné periodě 2.78 d (0.36 c/d), protože PDM nepředpokládá sinus.</figcaption></figure>

### ANOVA, BGLS, DFT

$$
\text{ANOVA:}\quad \Theta = \frac{N - 2n - 1}{2n}\cdot\frac{p}{1 - p}
$$

kde $p$ je redukce χ² multiharmonickým modelem s $n$ harmonickými. Θ má Fisherovo–Snedecorovo rozdělení $F(2n, N-2n-1)$, takže výšky píků jsou srovnatelné. BGLS dává logaritmus relativní pravděpodobnosti (maximum = 0): pík o 2 nižší je 10² = 100× méně pravděpodobný. DFT je klasické amplitudové spektrum

$$
A(f) = \frac{2}{N}\left|\sum_{i=1}^{N} (y_i-\bar y)\,e^{-2\pi i f t_i}\right|
$$

– ukazuje amplitudu v magnitudách, ne kvalitu fitu.

### BLS – zákryty a tranzity

Model je obdélníkový pokles hloubky δ a relativní délky q. Pro každou periodu se zkoušejí trvání z geometrické řady (krok ≤ 1.6×, ztráta S/N pod ≈ 6 %), volená po oktávách periody. Mírou je

$$
\mathrm{SR}(f) = \max_{q,\varphi_0}\sqrt{\frac{s^2}{r\,(1-r)}},\qquad s = \sum_{i\in\text{pokles}} w_i\,(y_i-\bar y),\ r = \sum_{i\in\text{pokles}} w_i
$$

BLS spolehlivě najde úzký zákryt EA nebo tranzit exoplanety (Kepler‑10 b: 0.8374895 d, literatura 0.8374907 d).

### CLEAN

Spektrum řídkých dat je konvolucí skutečného spektra se spektrálním oknem (6.4). CLEAN iterativně najde nejvyšší pík, odečte jeho okno vynásobené ziskem (gain) a opakuje (Iterace CLEAN). Aliasy zmizí, zůstane „čisté“ spektrum.

## 6.4 Spektrální okno a aliasy

$$
W(f) = \left|\frac{1}{N}\sum_{i=1}^{N} e^{-2\pi i f t_i}\right|
$$

Okno je periodogram „dat“, která obsahují jen rozložení časů pozorování. Každý pík okna vytvoří u skutečné frekvence $f_0$ kopie $f_0 \pm f_\text{okna}$. Pozemní data: okno 1 c/d (noci) → aliasy $f_0 \pm 1, \pm 2$ c/d; roční okno 1/365 c/d. TESS: okno 1/13.7 d (orbita) a mezery mezi sektory.

<figure><img src="img/A06_periodogram_okno.png"><figcaption>Obr. 6.3 – Zapnuté Spektrální okno (druhá křivka) pro XY Cet. Pík okna u 1/13.7 c/d (orbita TESS) vytváří postranní píky vedle každého vrcholu.</figcaption></figure>

<div class="why">

**Proč a kdy – spektrální okno**

Zapněte ho u každých pozemních dat a vždy, když máte podezření na alias. Pík, který je i v okně (1 c/d, 1/13.7 d u TESS), je vlastnost rozvrhu pozorování, ne hvězdy. Když jsou dva píky vzdálené přesně o frekvenci okna, jeden z nich je alias – rozhodne fázový diagram (správný má menší rozptyl) nebo data z jiného místa či přístroje.

</div>


## 6.5 Nejistota periody

<div class="easy">

**Jednoduše řečeno:** každá perioda je změřena s nějakou nepřesností. Čím delší je časový úsek dat, čím víc je bodů a čím větší je změna jasnosti vůči šumu, tím je perioda přesnější. Data o délce 1 rok dají periodu asi 10× přesněji než data o délce 1 měsíc.

</div>

Chyba periody z chyby frekvence: $\sigma_P = \sigma_f / f^2 = P^2\,\sigma_f$. Program uvádí tyto odhady:

1. **Montgomery & O'Donoghue (1999)** pro sinus s amplitudou $A$, šumem $\sigma_N$ a $N$ body na základně $T$:
$$
\sigma_f = \frac{\sqrt{6}\,\sigma_N}{\pi\,\sqrt{N}\,A\,T}
$$
2. **LSQ** – kovariance nelineárního fitu Fourierovou řadou (až 6 harmonických) škálovaná rezidui. Pro sinus dává totéž jako M&O'D, pro zákryty a RR Lyr je realističtější.
3. **S‑C 1991** (Schwarzenberg‑Czerny) – poloviční šířka píku v hloubce MNPL pod vrcholem (MNPL = průměrná úroveň šumu mimo silné píky).
4. **Bootstrap** (tlačítko **Bootstrap chyba**) – 200× náhodný výběr bodů s opakováním, pro každý se najde vrchol v okolí $f_0 \pm 2/T$, chyba = směrodatná odchylka vrcholů. Zachytí i ne‑gaussovský šum.

<div class="warn">Všechny tyto chyby předpokládají bílý šum. Při červeném šumu (skvrny, systematika) jsou podhodnocené; robustnější je chyba periody z O−C (kap. 11).</div>

<div class="why">

**Proč a kdy – kterou chybu periody uvést**

- **M&O'D** platí jen pro sinus a bílý šum – rychlá orientace.
- **LSQ** pro nesinusové křivky (zákryty, RR Lyr) – započítá tvar.
- **Bootstrap** když šum není gaussovský nebo máte málo bodů.
- Do publikace uvádějte **největší** z rozumných odhadů (konzervativně). U zákrytových dvojhvězd je nejlepší perioda a chyba z **modelu zákrytů** nebo z **O−C** – XY Cet: robustní analýza σP = 0.015 d, model zákrytů 0.0000566 d.

</div>


## 6.6 Významnost píku (FAP)

<div class="easy">

**Jednoduše řečeno:** FAP odpovídá na otázku „mohl by tak vysoký vrchol vzniknout jen náhodou ze šumu?“. FAP 1 % = jedna šance ze sta. Čím menší, tím je jistější, že vrchol není náhoda – ale neříká, jestli jde o správnou periodu, nebo o alias.

</div>

- **Analytická FAP** pro GLS (Baluev 2008): čáry 10 %, 5 % a 1 % v grafu. FAP = pravděpodobnost, že čistý šum vytvoří někde v rozsahu stejně vysoký pík:
$$
\mathrm{FAP}(z) \approx 1-\bigl(1-e^{-z}\bigr)^{M_\mathrm{eff}} + \tau(z)
$$
kde $M_\mathrm{eff}$ je efektivní počet nezávislých frekvencí a $\tau$ Baluevova korekce na „šířku“ rozsahu.
- **Permutační test** (tlačítko **Významnost (permutace)…**): jasnosti se náhodně promíchají mezi časy (zachová se rozložení hodnot i časů, zničí se perioda) a periodogram se spočítá znovu. FAP<sub>1</sub> = podíl permutací, jejichž nejvyšší pík <b>kdekoli v rozsahu</b> je vyšší než skutečný pík (odpovídá na otázku „mohl by šum vytvořit takový pík někde?“); FAP<sub>2</sub> = podíl permutací s vyšší hodnotou <b>na téže frekvenci</b> $f_0$ (známá perioda z katalogu). Výsledek se ukáže v okně s chybou $\sqrt{\mathrm{FAP}(1-\mathrm{FAP})/n}$ a rozlišením 1/n (n = počet permutací).

<figure><img src="img/E01_periodogram_fap.png"><figcaption>Obr. 6.4 – GLS multiharm. (4 harmonické) pro XY Cet po stisknutí Bootstrap chyba: nejvyšší pík je nyní na skutečné periodě 2.78 d a chyby σ<sub>P</sub> jsou v řádku pod grafem.</figcaption></figure>

<figure><img src="img/E01b_fap_okno.png" style="max-width:420px"><figcaption>Obr. 6.5 – Výsledek permutačního testu (200 permutací).</figcaption></figure>

<div class="note">Nízká FAP říká „tohle není bílý šum“, ne „tohle je správná perioda“. Alias, P/2 i systematika TESS mají FAP prakticky nulovou.</div>

<div class="why">

**Proč a kdy – FAP**

- **Analytická FAP** stačí pro GLS a bílý šum.
- **Permutační test** použijte u metod, které analytickou FAP nemají (PDM, AoV, BLS), a u malých nebo nepravidelných dat, kde analytický vzorec neplatí.
- **FAP<sub>1</sub> vs FAP<sub>2</sub>:** FAP<sub>1</sub> („kdekoli“) když periodu hledáte naslepo – započítá, že jste zkoušeli tisíce frekvencí. FAP<sub>2</sub> („na téže frekvenci“) když ověřujete **předem známou** periodu z katalogu – tam se nehledalo, takže stačí slabší signál.

</div>


## 6.7 Praktické rady

- Začněte robustní analýzou (F6), periodogram používejte na kontrolu a pro konkrétní metodu.
- Porovnejte metodu s modelem (GLS) a bez modelu (PDM): AG Ari dá GLS 0.982 d, PDM 1.964 d – správně je 1.963 d (EB), GLS našlo polovinu.
- KOI‑54 (Kepler): samotný GLS dá P/4 = 10.45 d, robustní analýza 41.8048 d (literatura 41.805 d).
- Pulzující hvězdy (SX Phe, δ Sct) mají frekvence desítky c/d: zvyšte Max. frekvenci (obr. 6.6).

<figure><img src="img/E02_periodogram_sxphe.png"><figcaption>Obr. 6.6 – SX Phe (TESS s29), GLS do 80 c/d: hlavní mód f<sub>1</sub> = 18.19 c/d, jeho harmonické a druhý mód.</figcaption></figure>
