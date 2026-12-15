# 8. Karta Robustní analýza

Robustní analýza (F6) odpovídá na otázku „která perioda je správná“, ne „kde je nejvyšší pík“. Spustí víc metod, ke každému kandidátovi přidá P/2 a 2P a rozhodne podle toho, jak dobře model s danou periodou **předpovídá data, která neviděl**.

<figure><img src="img/A12_robustni.png"><figcaption>Obr. 8.1 – Robustní analýza XY Cet: šest metod dalo P/2 ≈ 1.39 d, program zvolil 2P = 2.780507 d a v okně Zdůvodnění vysvětluje proč (katalogový typ, tvar křivky, zákryty). Dole fázové diagramy pro P/2, P a 2P vedle sebe.</figcaption></figure>

## 8.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **GLS** | zapnuto | Zobecněný Lomb–Scargle (sinus s vahami) – univerzální první volba. |
| **GLS multiharm.** | zapnuto | GLS s n harmonickými (počet z karty Periodogram) pro nesinusové křivky. |
| **ANOVA (S‑C 1996)** | vypnuto | Multiharmonický fit hodnocený F‑statistikou – RR Lyr, EB. |
| **BGLS** | vypnuto | Bayesovská relativní pravděpodobnost period. |
| **DFT (Deeming)** | vypnuto | Amplitudové spektrum. |
| **PDM (Stellingwerf)** | zapnuto | Minimum rozptylu ve fázových binech – nezávisí na tvaru křivky. |
| **AoV (S‑C 1989)** | zapnuto | Fázové biny + F‑statistika; citlivá na ostré zákryty. |
| **Lafler‑Kinman** | zapnuto | Délka „struny“ bodů seřazených podle fáze; pro řídká data. |
| **BLS** | zapnuto | Krabicový pokles – tranzity a úzké zákryty (EA). |
| **CLEAN (Roberts 1987)** | zapnuto | Odečítá spektrální okno – potlačí aliasy pozemních dat. |
| **Spustit robustní analýzu** (F6) | – | Spustí zaškrtnuté metody, sloučí kandidáty (s P/2 a 2P) a porovná je křížovou validací a BIC (8.2). |
| **Použít periodu** | – | Přenese vybraného kandidáta (řádek v tabulce Kandidáti; jinak vítěze) do fázového diagramu včetně T0. |
| **Výsledky metod** (tabulka) | – | Metoda, její nejlepší perioda a chyba σ<sub>P</sub> podle Schwarzenberg‑Czerny (1991). |
| **Kandidáti** (tabulka) | – | Perioda, σP, optimální počet harmonických, CV RMS, ΔCV [%] vůči vítězi, ΔBIC, Hlasy (kolik metod kandidáta našlo), Původ (metody / P/2 / 2P / zákryty). Klik na řádek ukáže jeho fázový diagram. |
| **Parametry** | – | Perioda ± σ, frekvence, epocha minima světla T0, amplituda modelu, maximum a minimum světla, počet harmonických, RMS reziduí, N, T, hloubky minim I a II a fáze minima II. |
| **Zdůvodnění a varování** | – | Slovní vysvětlení volby (P vs 2P, změna tvaru křivky, zákryty, aliasy přes spektrální okno, píky okna, sady s jiným nulovým bodem…). |
| tři malé grafy | – | Fázové diagramy pro P/2, P a 2P vybraného kandidáta. |

<div class="why">

**Proč a kdy – výběr metod**

- **Proč víc metod:** každá metoda má jinou slabinu (tab. 6.3) – GLS dá u dvojhvězd P/2, PDM falešná minima na vysokých frekvencích, BLS vidí jen poklesy. Když se různé metody shodnou, je to silný signál. **Rozhoduje ale křížová validace, ne počet hlasů** – šest metod se může shodnout na stejném P/2.
- **Proč jsou ANOVA, BGLS a DFT vypnuté:** dávají téměř totéž co GLS (multiharm.), jen prodlouží výpočet. Zapněte je pro porovnání nebo když GLS selhává.
- **Kdy vypnout BLS a CLEAN:** u hladkých pulzátorů a TESS dat bez aliasů – zrychlíte výpočet bez ztráty.
- **Použít periodu:** pro fázový diagram a další kroky. Do publikace uvádějte periodu z Modelu zákrytů nebo O−C, která je o řády přesnější.
- **Proč tři malé grafy P/2, P, 2P:** konečné rozhodnutí je vždy vaše – oko na nich hned uvidí, jestli se sudá a lichá minima liší.

</div>


## 8.2 Postup

<div class="easy">

**Jednoduše řečeno:** program nejdřív sebere kandidáty ze všech metod, pak u každého zkusí i polovinu a dvojnásobek, ke každému sestaví model a nakonec zkontroluje, který model nejlépe **předpovídá** data, která při fitu neviděl. Vyhraje perioda, která hvězdu opravdu popisuje, ne ta, která jen nejlépe „obkreslí“ šum.

</div>

1. Spustí vybrané metody s bezpečným rozsahem frekvencí.
2. Kandidáti = nejvyšší píky všech metod; sloučí se, liší‑li se o méně než 1/T. Počítají se **hlasy**.
3. Ke každému kandidátovi se přidají P/2 a 2P – typické záměny u zákrytových dvojhvězd a RR Lyr.
4. Každá perioda dostane Fourierův model s optimálním počtem harmonických podle **BIC** a nelineárně zpřesněnou frekvenci.
5. Rozhoduje **křížová validace po časových blocích**.
6. **Pravidlo jednoduchosti**: jsou‑li dvě periody v poměru 1:2 do 1 % stejně dobré, vyhraje kratší (4P → 2P → P).
7. U dvojhvězd se zvlášť testuje 2P (8.4) a u dlouhoperiodických zákrytů jednotlivé poklesy (8.5).

### Počet harmonických a BIC

Bayesovské informační kritérium trestá každý parametr navíc:

$$
\mathrm{BIC} = N\ln\frac{\mathrm{RSS}}{N} + k\ln N,\qquad \mathrm{RSS} = \sum_i w_i\,\bigl(y_i - M(t_i)\bigr)^2
$$

($k$ počet parametrů, $N$ počet bodů). Nižší BIC = lepší; ΔBIC > 10 je velmi silný důkaz. Strop harmonických je dán **frekvencí** nejvyšší harmonické (25 c/d), ne jejich počtem – jinak by srovnání P a 2P nebylo férové (model 2P potřebuje dvakrát víc harmonických na stejně ostré zákryty).

### Proč křížová validace, a ne jen BIC

BIC předpokládá nezávislý (bílý) šum. Skutečné křivky mají **červený šum**: skvrny, systematiku TESS, změny atmosféry. Ten BIC „vysvětlí“ delší periodou s mnoha harmonickými. Křížová validace rozdělí data na 5 časových bloků, model nafituje bez jednoho bloku a měří, jak dobře vynechaný blok předpoví:

$$
\mathrm{CV\,RMS} = \sqrt{\frac{1}{N}\sum_{b=1}^{5}\sum_{i\in b}\left(y_i - \hat y_i^{(-b)}\right)^2},\qquad
\Delta\mathrm{CV} = 100\,\frac{\mathrm{CV}-\mathrm{CV_{best}}}{\mathrm{CV_{best}}}\ [\%]
$$

kde $\hat y_i^{(-b)}$ je předpověď modelu nafitovaného bez bloku $b$. Falešná perioda, která jen přizpůsobila šum, předpovídá špatně.

### Červený šum β

Rezidua se binují po šířkách od ≈ 5 kadencí po 0.3 d a porovná se rozptyl průměrů s očekáváním pro bílý šum (Pont a kol. 2006, Winn a kol. 2008):

$$
\beta = \operatorname{median}_w\ \frac{\sigma_\mathrm{bin}(w)}{\dfrac{\sigma_1}{\sqrt{n_w}}\sqrt{\dfrac{M_w}{M_w-1}}}\ \ge 1
$$

($\sigma_1$ rozptyl nebinovaných reziduí, $n_w$ bodů v binu, $M_w$ počet binů). β = 1 je bílý šum, β = 3 znamená, že skutečné chyby jsou 3× větší než formální. Chyby parametrů se násobí β a prahy BIC β².

## 8.3 Sady s různým nulovým bodem

Když jsou v datech sady s různým nulovým bodem (dva sektory bez normalizace), robustní analýza je pro hledání periody zarovná mediánem a uvede to v poznámkách. Y Cyg: bez zarovnání 1.4843 d, se zarovnáním 2.99640 d (správně).

<figure><img src="img/B06_robustni_ycyg.png"><figcaption>Obr. 8.2 – Y Cyg (5 sektorů): robustní analýza v rámci automatického postupu.</figcaption></figure>

## 8.4 Dvojhvězda: P nebo 2P?

Kontaktní dvojhvězda (EW) se stejně hlubokými minimy je v periodogramu k nerozeznání od pulzátoru s poloviční periodou. Program rozhoduje podle tří nezávislých indicií:

1. **Typ z katalogu** (VSX, GCVS, Gaia): EA, EB, EW, ELL.
2. **Střídání minim a maxim po úsecích dat**: v každém souvislém úseku se porovná model P/2 a 2P; liší‑li se sudá a lichá minima hloubkou nebo tvarem, je správně 2P. Znaménko rozdílu se smí mezi úseky měnit (skvrny přesouvají O'Connellův jev).
3. **Tvar křivky**: úzká minima a široká maxima jsou typické pro zákryty, opak pro pulzace.

Pulzace (sinus, RR Lyr) se nezdvojují. Algol s mělkým sekundárním minimem (poměr hloubek ≈ 0.08) se zbytečně nezdvojí.

<div class="ex"><b>Příklad – XY Cet (obr. 8.1).</b> Šest metod dalo P/2 ≈ 1.39 d a křížová validace mu dokonce dává o 4.6 % menší CV RMS – protože se tvar křivky mezi orbitami mění (rozdíl hloubek minim +0.026 a +0.099 mag) a jeden model 2P to neumí. Program přesto zvolí 2P = 2.7805 d podle katalogového typu a tvaru křivky a upozorní na změnu tvaru. Velká chyba σP = 0.015 d je důsledkem téže změny tvaru; přesnou periodu dá model zákrytů (kap. 10: 2.7805926 ± 0.0000566 d).</div>

<div class="why">

**Proč tři indicie a ne jen statistika:** u kontaktních dvojhvězd jsou primární a sekundární minimum skoro stejné a skvrny mezi orbitami mění jejich rozdíl – čistě statistické kritérium (CV) pak může preferovat P/2 (XY Cet). Typ z katalogu a tvar křivky jsou nezávislé informace, které tuto slabinu pokryjí. Když se indicie neshodnou, program to napíše do Zdůvodnění a varování – tehdy rozhodněte podle fázových diagramů.

</div>


## 8.5 Dlouhoperiodické zákryty a druhý signál

Zákryt trvající 2 dny s periodou 408 dní je v periodogramu skoro neviditelný. Program proto hledá **jednotlivé poklesy** (5σ pod okolím) a z jejich časů periodu (nejdelší, při které žádný zákryt v datech nechybí). Pokud Fourierův model nejlepší periody zákryty nevysvětluje, platí perioda ze zákrytů. KIC 8410637: 408.324 d (literatura 408.3 d), HD 181068: 45.469 d.

Po nalezení periody program prohledá rezidua; najde‑li další periodický signál s S/N ≥ 15 (druhá dvojhvězda v systému 2+2, pulzace, blízká hvězda v apertuře), ohlásí ho a odkáže na Rozklad (HD 181068: vnitřní pár 0.90568 d).
