# 7. Karta Fázový diagram

Fázový diagram „složí“ všechna měření do jednoho cyklu. Je to hlavní kontrola každé periody: se správnou periodou leží body všech cyklů na jedné ostré křivce, se špatnou se rozmažou.

Fáze a číslo cyklu (epocha) každého bodu:

$$
\varphi_i = \operatorname{frac}\!\left(\frac{t_i - T_0}{P}\right)\in[0,1),\qquad E_i = \left\lfloor\frac{t_i - T_0}{P}\right\rfloor
$$

$T_0$ je okamžik primárního minima (u zákrytových dvojhvězd) nebo maxima (u pulzátorů).

<figure><img src="img/A08_faze_fourier.png"><figcaption>Obr. 7.1 – XY Cet, P = 2.780727 d, T0 nastaveno tlačítkem „T0 = minimum světla“, Fourierův model s 8 harmonickými (bílá čára). Dole graf reziduí: u ostrých zákrytů Fourierova řada „zvoní“ (vlnky v reziduích u minim) – lepší je spline nebo zákrytový model.</figcaption></figure>

## 7.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Posun / Zoom / Výběr / Celý graf / Deaktivovat / Aktivovat / Smazat / Zrušit výběr** | – | Nástroje grafu, stejné jako na kartě Data (5.1). Výběr je společný s grafem Data a O−C. |
| **Perioda [d]** | 1.0 | Perioda použitá pro fázování. Mění se i z Periodogramu, Robustní analýzy, Modelu zákrytů a O−C. |
| **P × 2** | – | Zdvojnásobí periodu – u zákrytových dvojhvězd periodogram často najde P/2. |
| **P ÷ 2** | – | Zkrátí periodu na polovinu. |
| **Epocha T0** | 0 | Okamžik nulové fáze ve stejném časovém systému jako data. |
| **T0 = minimum světla** | – | Posune T0 na nejhlubší minimum aktuálního modelu (u magnitud na maximum hodnoty). Minimum pak leží ve fázi 0. |
| **Model** | Fourier | *Fourier* = součet harmonických (obecný tvar); *Zákrytový* = fyzikálně motivovaný model z karty Model zákrytů (kap. 10); *Spline (adaptivní)* = periodický spline s uzly zahuštěnými v minimech (7.3). |
| **Model (harmonické)** | 8 | Počet harmonických Fourierova modelu (0–60). Víc není vždy lépe – sledujte rezidua. 0 = bez modelu. |
| **Dva cykly** | vypnuto | Zobrazí fázi 0–2 (každý bod dvakrát), aby byl tvar kolem fáze 0/1 vidět vcelku. Nastavení se pamatuje. |
| **Chyby** | vypnuto | Chybové úsečky ±σ. |
| **Barvy** | podle sady | *podle sady* – barva sady z tabulky; *podle úseku* – každý souvislý úsek (orbita TESS, noc) jinou barvou; *podle času* – plynulý přechod od modré (nejstarší) po oranžovou (nejnovější). Hned vidíte, jestli se tvar křivky mění. |
| **Model po úsecích** | vypnuto | Model se počítá zvlášť pro každý souvislý úsek. Rezidua pak ukazují jen šum, i když se tvar mění (skvrny). Když se úseky liší víc, než dovoluje šum, program upozorní. |
| **Jemné ladění P** (posuvník) | uprostřed | Plynule mění periodu kolem výchozí hodnoty. Pomalu posouvejte a sledujte, kdy se rozmazané minimum zostří. |
| **rozsah** | ±0.01 % | Rozsah posuvníku: ±0.001 %, ±0.01 %, ±0.1 %, ±1 %, ±5 %. |
| **Odečíst model (rezidua)** | vypnuto | Zobrazí data minus model – pro hledání dalších period, skvrn nebo systematik. |
| **odečíst ostatní frekvence (…)** | skryté | Objeví se po „Fáze vybrané“ na kartě Frekvence nebo „Zložka → fázový diagram“ v Rozkladu: ve fázi je jen vybraná frekvence, ostatní jsou odečtené. Odškrtnutím se vrátí původní data. |
| **Graf reziduí** | zapnuto | Pod diagramem zobrazí rezidua modelu. |
| **Rezidua jako nová sada** | – | Uloží rezidua (data − model) jako novou sadu pro další periodogram. |
| **Zarovnat sady** | – | Jedním klikem zarovná všechny zahrnuté sady na společný model ve fázi **s plynulým trendem v čase a plynulou škálou amplitudy** (5.7). Křivky ze všech sektorů a oběhů pak leží na jedné čáře, i když hladina TESS „plave“. Bez dialogu, lze vrátit Ctrl+Z. |
| **Zarovnat (model + trend v čase)** | – | Objeví se u varování pod grafem, když se hladina nebo tvar mezi cykly či úseky liší víc, než dovoluje šum. Dělá totéž co *Zarovnat sady*. Skutečnou změnu tvaru hvězdy neodstraní. Lze vrátit Ctrl+Z. |
| Klik na bod | – | Otevře Inspektor bodu (fáze, E, reziduum, nejbližší minimum). |

<figure><img src="img/A09_faze_polovina.png"><figcaption>Obr. 7.2 – Stejná data s P ÷ 2 = 1.39 d: primární a sekundární minimum se překrývají – rozdílné hloubky dávají „dvě vrstvy“ dna. Takto vypadá nejčastější chyba u zákrytových dvojhvězd.</figcaption></figure>

<div class="why">

**Proč a kdy – fázový diagram**

- **Model – Fourier, Zákrytový, nebo Spline:** *Fourier* pro hladké křivky (pulzace, EW, rotace) – je lineární, rychlý a stabilní. *Spline (adaptivní)* pro oddělené dvojhvězdy (EA), kdy ještě nemáte model zákrytů: Fourier by potřeboval desítky harmonických a mezi zákryty by „zvonil“, spline dá uzly jen tam, kde se křivka mění. *Zákrytový* po nafitování modelu zákrytů – nejpřesnější T0 a rezidua bez zvonění.
- **Počet harmonických:** málo = v reziduích zůstane vlna, mnoho = model sleduje šum. Sledujte graf reziduí: správný počet je ten, od kterého rezidua přestanou mít tvar.
- **T0 = minimum světla:** O−C, efemeridy i databáze minim definují T0 jako primární minimum. Bez tohoto kroku by mohlo být jako primární označeno sekundární minimum.
- **P × 2 / P ÷ 2:** nejrychlejší test záměny periody – správná perioda má sudé a liché cykly na sobě, dvojnásobná ukáže dvě různá minima.
- **Dva cykly:** minimum ve fázi 0 je jinak rozdělené na levý a pravý okraj grafu.
- **Jemné ladění P:** pro vizuální kontrolu a výuku. Přesnou periodu dá fit (Model zákrytů, O−C), ne posuvník.
- **Barvy podle úseku / času:** odhalí, že se tvar mění (skvrny) nebo že se minimum postupně posouvá (špatná perioda, změna periody) – jedna barva by to skryla.
- **Model po úsecích:** jen když se tvar opravdu mění (skvrny, MN Boo). Jinak zbytečně zvyšuje počet parametrů a ztrácíte společnou informaci.
- **Zarovnat sady / Zarovnat (model + trend):** pro systematiku zpracování – jiná hladina orbity (XY Cet) nebo hladina, která „plave“ mezi vypínáními motorků TESS (AH Cep). Skutečnou změnu hvězdy tím neschovávejte; když varování zůstane i po zarovnání, hvězda se opravdu mění.
- **Rezidua jako nová sada:** pro hledání druhé periody. U dvojhvězdy s pulzacemi je ale lepší Rozklad – rezidua po Fourierově modelu zákrytů obsahují zbytky zvonění.

</div>


## 7.2 Fourierův model

<div class="easy">

**Jednoduše řečeno:** model křivky se skládá ze sinusovek s periodou P, P/2, P/3… (harmonických). Jejich součet může mít téměř jakýkoli tvar. Čím ostřejší křivka, tím víc harmonických je potřeba.

</div>

$$
M(\varphi) = a_0 + \sum_{k=1}^{n}\left[a_k\cos(2\pi k\varphi) + b_k\sin(2\pi k\varphi)\right]
$$

Koeficienty se počítají lineárními váženými nejmenšími čtverci. Fourierova řada je ideální pro hladké křivky (pulzace, EW, rotace). U ostrých zákrytů (EA) potřebuje desítky harmonických a mezi zákryty „zvoní“ (Gibbsův jev) – viz rezidua v obr. 7.1.

## 7.3 Periodický spline

Kubický B‑spline na kružnici (fáze 0 = 1) s **adaptivními uzly**: hustota uzlů je úměrná $\lvert M''(\varphi)\rvert^{1/3}$, takže je hodně uzlů v zákrytech a málo v maximech. Počet uzlů K se volí podle BIC s korekcí červeného šumu, k tomu penalizace druhých diferencí (P‑spline)

$$
\min_{c}\ \sum_i w_i\bigl(y_i - S(\varphi_i)\bigr)^2 + \lambda\sum_k (\Delta^2 c_k)^2
$$

a Huberovy váhy $w_i$ proti odlehlým bodům. XY Cet: spline se 48 uzly má rms 0.94 mmag, rovnoměrné uzly 2.5 mmag, Fourier se 40 harmonickými (81 parametrů) 1.06 mmag.

<figure><img src="img/A10_faze_spline.png"><figcaption>Obr. 7.3 – XY Cet se Spline (adaptivní): model sleduje ostrá minima bez zvonění.</figcaption></figure>

<figure><img src="img/A11_faze_rezidua.png"><figcaption>Obr. 7.4 – Zapnuté „Odečíst model (rezidua)“: zbývá šum a systematika sektoru (pomalé vlny), žádná další perioda.</figcaption></figure>

<figure><img src="img/A15_faze_eb_model.png"><figcaption>Obr. 7.5 – Model „Zákrytový“ převzatý z karty Model zákrytů (kap. 10).</figcaption></figure>

<div class="why">

**Proč adaptivní uzly:** rovnoměrné uzly musí být husté všude, aby zachytily úzký zákryt – a pak mezi zákryty modelují šum. Hustota uzlů podle křivosti dává stejnou přesnost s polovinou parametrů (XY Cet: 0.94 vs 2.5 mmag). Penalizace druhých diferencí brání kmitání mezi uzly, BIC volí jejich počet.

</div>


## 7.4 Měnící se tvar křivky a barvy

<figure><img src="img/B05_faze_barvy.png"><figcaption>Obr. 7.6 – Y Cyg, 5 sektorů TESS, barvy „podle úseku“. Sekundární minimum (fáze ≈ 0.56) se mezi sektory posouvá – to je stáčení přímky apsid (kap. 11). Jeden společný model s pevnou fází minima to nemůže popsat.</figcaption></figure>

MN Boo (TESS s77): dvě orbity s různou hloubkou sekundárního minima (+0.048 → +0.003 mag), shodně v SPOC, TESS‑SPOC i QLP – skutečná změna hvězdy (skvrny), ne chyba dat. V takovém případě použijte **Barvy: podle úseku** a **Model po úsecích**; jeden společný model by zkreslil T0 i hloubky.

<div class="ex"><b>Postup pro novou periodu.</b> 1) Klikněte na pík v Periodogramu nebo „Použít periodu“ v Robustní analýze. 2) <b>T0 = minimum světla</b>. 3) Zkuste <b>P × 2</b>: liší‑li se sudá a lichá minima, je delší perioda správná. 4) Posuvníkem jemného ladění zaostřete minimum. 5) Barvami podle úseku zkontrolujte, že se tvar nemění.</div>
