# 12. Karta Rozklad

Karta **Rozklad** (F9) rozloží křivku na libovolnou kombinaci složek: víc zákrytových dvojhvězd (systémy 2+2, 2+1), pulzační módy, harmonické orbity a kombinace módů, nesinusové periodické signály, trend a nulové hladiny sad. Je to zobecnění postupu IJspeert a kol. (2024) na víc dvojhvězd, s prewhiteningem podle OGLE a Bregera.

<div class="why">

**Proč a kdy – karta Rozklad**

**Kdy:** soustavy 2+2 a 2+1, dvojhvězdy s pulzacemi (RZ Cas, KIC 10661783), dvojhvězdy s rotací skvrnité složky, a vždy, když Robustní analýza ohlásí druhý signál. **Proč ne Frekvence nebo rezidua ve fázi:** zákryt popsaný Fourierovou řadou potřebuje desítky harmonických, které „pohltí“ část pulzací a v reziduích po nich zůstane zvonění vypadající jako falešné frekvence. Rozklad popíše každou dvojhvězdu fyzikálním profilem a fituje všechny složky **současně**, takže se navzájem neovlivňují.

</div>


<figure><img src="img/E06_rozklad_s1cas.png"><figcaption>Obr. 12.1 – Rozklad S1 Cas (8 sektorů TESS QLP 2019–2024, 19 183 bodů, 67 s): dvě zákrytové dvojhvězdy EB1 = 1.09791402 d a EB2 = 0.99447465 d, periodický signál 5.2785 d a další slabé složky. Grafy: data s modelem v čase, fázový diagram vybrané složky (ostatní odečteny), amplitudové spektrum reziduí. Vpravo tabulka složek a průběh výpočtu.</figcaption></figure>

## 12.1 Ovládací prvky – hledané složky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Zákrytové dvojhvězdy (i více)** | zapnuto | Hledat EB – i víc s různými periodami (2+2, 2+1). Model Mikulášek/NAV v toku. |
| **Pulzační módy (sinusy)** | zapnuto | Hledat módy jako jednotlivé sinusy (δ Sct, γ Dor, β Cep, SPB). |
| **Nesinusové periodické signály** | zapnuto | Fourierova řada (RR Lyr, cefeidy, rotace se skvrnami, EW). |
| **Vázané harmonické a kombinace** | zapnuto | Nový pík se nejdřív testuje jako $n f_\mathrm{orb}$ existující EB nebo kombinace $n f_i \pm m f_j$ (frekvence vázaná, fituje se jen amplituda a fáze) – méně falešných módů. |
| **Max. zložek** | 15 | Horní mez počtu složek; hledání skončí dřív, když žádný kandidát nesníží BIC nad práh. |
| **Práh ΔBIC** | 10 | O kolik musí složka snížit BIC (korigovaný na červený šum). 10 = silný důkaz; menší = víc slabých i falešných složek. |
| **Práh S/N** | 4.0 | Pík musí být aspoň tolikrát nad průměrnou amplitudou reziduí v okolí 1.5 c/d. Přísněji 5. |
| **Max. frekvence [c/d] (0 = auto)** | 0 | Nejvyšší hledaná frekvence; 0 = min(Nyquist, 100 c/d). δ Sct ve dvojhvězdách sahají do ≈ 80 c/d. |
| **Min. perioda EB [d]** | 0.2 | Nejkratší perioda dvojhvězdy, kterou algoritmus zkusí. |
| **Max. perioda EB [d] (0 = ΔT/2)** | 0 | Nejdelší perioda EB; 0 = polovina délky dat (aspoň dva zákryty). |

<div class="why">

**Proč a kdy – hledané složky**

- **Vypnout typ složky,** o kterém víte, že v datech není (např. pulzace u čisté 2+2) – rozklad bude rychlejší a nenajde falešné složky toho typu.
- **Vázané harmonické a kombinace:** nechte zapnuté. Harmonická orbity nebo kombinace dvou módů není nový mód; bez vazby by se fitovala jako volný sinus a vypadala jako fyzikálně zajímavá frekvence.
- **Práh ΔBIC 10 a S/N 4:** dvojí pojistka – BIC hlídá, aby složka zlepšila model víc, než stojí její parametry, S/N aby pík vyčníval z místního šumu. Pro publikaci zpřísněte S/N na 5.
- **Max. frekvence 0 = auto:** δ Sct ve dvojhvězdách mají až ≈ 80 c/d; nastavte ručně jen při podezření na vyšší frekvence.
- **Min./Max. perioda EB:** omezte ji, když víte, v jakém rozsahu dvojhvězdu hledáte – zrychlí to hledání a vyloučí nesmyslné kandidáty.

</div>


## 12.2 Ovládací prvky – model a robustnost

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Trend po úsecích** | lineární | Pomalý trend a nulová hladina pro každý úsek a sadu: *jen nulová hladina*, *lineární*, *kvadratický*, *spline po úsecích (TESS)*, *Gaussův proces (celerite2)*. |
| **Uzly spline / min. škála GP [d]** | 2.5 | Spline: rozestup uzlů (zachytí změny pomalejší než ≈ 2× tato hodnota). GP: nejkratší časová škála ρ. Pozor: skutečné pomalé proměny (rotace P ≳ 5 d) pohltí pozadí také. |
| **Úsek končí mezerou > [d]** | 0.5 | Mezera oddělující úseky pro trend a hladinu. |
| **Profil minima** | Mikulášek (2015) | Profil zákrytů všech EB (kap. 10). |
| **EB: posun a hloubka po sektorech** | zapnuto | Pro každý sektor (mezera > 5 d) posun zákrytů a škála hloubky: LTTE, apsidy, změna sklonu ve 2+2. Posuny jsou odchylky od lineární efemeridy. |
| **EB: tvar minim po úsecích (skvrny)** | zapnuto | Hloubky a průběh mimo zákryt (O'Connell) zvlášť pro každý úsek; šířky, fáze a perioda společné. Přijme se, jen když zlepší BIC. |
| **EB: kontrola aliasu periody po sektorech** | zapnuto | EB se nafituje v každém sektoru zvlášť; z časů minim se spočítá počet cyklů mezi sektory. Jiný alias → přefitování se správnou periodou. |
| **EB: fáze sek. minima po sektorech (apsidy)** | zapnuto | φ<sub>II</sub> zvlášť v každém sektoru (stáčení apsid mezi sektory vzdálenými roky); přijme se, jen když zlepší BIC. |
| **Dlouhé periody: koherence po orbitách** | zapnuto | Složka s P ≥ 2 d se nafituje zvlášť v každé orbitě TESS; systematika vázaná na orbitu se vyřadí (12.5). |
| **Korekce červeného šumu** | zapnuto | BIC s $n/\beta^2$ nezávislými body (Pont a kol. 2006) – jinak by při 10⁴ bodech TESS prošel i šum. |
| **Robustní (potlačit odlehlé body)** | zapnuto | Huberovy váhy. |
| **Společný závěrečný fit** | zapnuto | Na konci se všechny parametry všech složek fitují najednou → přesnější periody a chyby z kovarianční matice. |
| **Vyřadit nevýznamné složky** | zapnuto | Po společném fitu odstraní složky, bez kterých se BIC nezhorší o víc než práh. |
| **Známé periody** | prázdné | Periody z literatury/VSX vložené jako první: `EB 2.7807; f 12.3; P 0.52` (EB = dvojhvězda [d], f = mód [c/d], P = periodický [d]). |
| **Přidat periodu z fáz. diagramu jako EB** | – | Doplní do pole „Známé periody“ aktuální periodu jako EB. |
| **Rozložit křivku** (F9) | – | Spustí rozklad (12.4). |

<div class="why">

**Proč a kdy – model a robustnost**

- **Trend po úsecích:** *lineární* stačí pro většinu dat. *Spline po úsecích* pro TESS s rampami. *Gaussův proces* pro složitý červený šum (granulace, nepravidelné skvrny). *Jen nulová hladina*, když chcete zachovat pomalé skutečné změny (rotace s dlouhou periodou) – každý pružnější trend je částečně pohltí.
- **EB: posun a hloubka po sektorech:** u 2+2 obíhají oba páry kolem společného těžiště a jejich minima se mezi sektory posouvají (LTTE). Bez této volby by se posun rozmazal do širšího profilu a perioda by byla zkreslená.
- **EB: tvar minim po úsecích:** skvrny mění hloubky a výšku maxim; přijme se jen, když to BIC opravdu vyžaduje.
- **Kontrola aliasu po sektorech:** mezi sektory vzdálenými roky je tisíce cyklů a perioda se snadno splete o cyklus; kontrola počtu cyklů z časů minim tomu zabrání (V0442 UMa).
- **Koherence po orbitách:** odstraní falešné dlouhé periody ze systematiky TESS (RZ Cas: falešné „EB“ 13.3 a 26.4 d).
- **Korekce červeného šumu:** bez ní by při desítkách tisíc bodů prošel jako „významná složka“ i šum.
- **Společný závěrečný fit + Vyřadit nevýznamné:** postupné hledání přidává složky jednu po druhé; teprve společný fit dá správné periody a chyby a odhalí složky, které jiná složka už vysvětlila.
- **Známé periody:** zadejte periody z literatury nebo VSX – rozklad začne správnou identifikací, je rychlejší a nesplete se o alias.

</div>


## 12.3 Výsledky a tlačítka

| Prvek | Co dělá |
|---|---|
| **Zložky** (tabulka) | Zložka (EB1, EB2, f1, P1, 4·P1 …), Typ (zákrytová, mód, periodický, harmonická orbity, kombinace), Perioda ± σ [d], Frekvence [c/d], Ampl. [ppt] (vůči toku celé soustavy), ΔBIC, SNR, Třída (orientačně: EB, δ Sct, γ Dor, rotace / ELL…), Pozn. |
| **Zložka → fázový diagram** | Data minus všechny ostatní složky a trend jako nová sada, s periodou vybrané složky ve fázovém diagramu (obr. 12.2). |
| **Minima EB → O−C** | Časy minim vybrané EB z izolovaných dat (bez druhé dvojhvězdy a pulzací) na kartu O−C. |
| **Rezidua jako nová sada** | Data minus celý model. |
| **Exportovat tabulku…** | Tabulka složek do CSV. |
| **Průběh a poznámky** | Souhrn (počet složek, rms, β, BIC), protokol kroků s ΔBIC a S/N, vyřazené složky a proč, efemeridy EB po sektorech (T<sub>min</sub>, lokální P, hloubky, φ<sub>II</sub>, O−C) – podklad pro LTTE a ETV. |
| grafy | Data + model v čase; fázový diagram vybrané složky; amplitudové spektrum reziduí s označenými frekvencemi. |

Rozklad se ukládá do projektu a po otevření se obnoví.

<div class="why">

**Proč Minima EB → O−C z rozkladu:** u 2+2 a u dvojhvězdy s pulzacemi by druhá složka posouvala a deformovala minima. Časy změřené na datech, ze kterých jsou ostatní složky odečtené, jsou čisté – a teprve z nich má smysl fitovat LTTE.

</div>


## 12.4 Model a algoritmus

<div class="easy">

**Jednoduše řečeno:** světlo všech hvězd v soustavě se sčítá. Program proto skládá model z kousků – dvojhvězda 1 + dvojhvězda 2 + pulzace + pomalý trend – a přidává další kousek jen tehdy, když opravdu zlepší popis dat víc, než stojí jeho parametry (BIC). Nakonec všechny kousky doladí najednou.

</div>

Světlo jednotlivých hvězd se sčítá, proto se model skládá v **relativním toku**, ne v magnitudách:

$$
\frac{F(t)}{\bar F} = 1 + \sum_j \mathrm{EB}_j(t) + \sum_i A_i\sin(2\pi f_i t + \phi_i) + \sum_k \mathrm P_k(t) + \mathrm{trend}_s(t)
$$

$\mathrm{EB}_j$ jsou modely zákrytů (kap. 10), sinusy pulzační módy, $\mathrm P_k$ nesinusové periodické signály (Fourierova řada), $\mathrm{trend}_s$ hladina a trend úseku $s$. Amplitudy jsou poměrem k toku celé soustavy: hloubka zákrytu každého páru je zředěná světlem ostatních hvězd. Převod magnitud: $F/\bar F = 10^{-0.4(m-\bar m)}$.

1. V reziduích se hledají píky (GLS) a zákryty (BLS). Pro každý pík se testují hypotézy: harmonická $n f_\mathrm{orb}$, kombinace $n f_i \pm m f_j$, volný sinus, nová EB s $P = 1/f$ nebo $2/f$ (i z 3. a 4. harmonické – excentrické EB), nesinusový signál, pružnější profil zákrytu. Přijme se největší pokles BIC.
2. BIC i práh jsou korigované na červený šum:
$$
\mathrm{BIC}_\beta = \frac{N}{\beta^2}\ln\frac{\mathrm{RSS}}{N} + k\ln\frac{N}{\beta^2}
$$
pro vysoké frekvence s $\beta(f)$ ze spektra v okolí píku; navíc S/N ≥ práh.
3. **Backfitting**: každá složka se znovu nafituje na data minus všechny ostatní, do ustálení.
4. Společný závěrečný fit všech parametrů (chyby z kovariance × β²) a vyřazení nevýznamných složek.

Kandidát EB s periodou těsně vedle existující EB se nepřijme; EB hlubší než rozsah dat nebo se zápornou hloubkou se odmítne (RR Lyr: falešná „EB“ 22.6 d s amplitudou 25 000 ppt).

## 12.5 Systematika TESS a aliasy

**Test koherence**: rampy a rozptýlené světlo vázané na orbitu družice (≈ 13.7 d) vytvářejí falešné dlouhé periody. Složka s P ≥ 2 d se nafituje zvlášť v každé orbitě; skutečná hvězda má všude stejnou fázi a škálu ≈ 1 (tolerance ±35 % a ±35°), systematika ne. RZ Cas: falešné „EB“ 13.3 a 26.4 d vyřazeny; umělá EB 11.3 d a rotace 6.2 d ponechány.

**Alias periody mezi vzdálenými sektory**: mezi sektory vzdálenými roky je tisíce cyklů a perioda se snadno splete o půl cyklu. Kontrola nafituje EB v každém sektoru zvlášť a z časů minim spočítá cykly. V0442 UMa: druhá dvojhvězda 1.3055705 d místo aliasu 1.304389 d, rms 7.7 → 5.1 mmag.

<figure><img src="img/E08_slozka_eb2.png"><figcaption>Obr. 12.2 – „Zložka → fázový diagram“ pro EB2 = 0.99447465 d: nová sada „EB2 (rozklad)“ obsahuje data bez EB1, periodického signálu a trendu. Druhá dvojhvězda, v původní křivce skrytá pod hlubšími zákryty EB1, je vidět čistě (spline model).</figcaption></figure>

<figure><img src="img/A16_rozklad.png"><figcaption>Obr. 12.3 – Rozklad XY Cet (1 sektor): jedna EB, harmonické orbity (zbytky tvaru zákrytu) a slabí kandidáti δ Sct na úrovni desetin ppt.</figcaption></figure>

<figure><img src="img/E09_s1cas_oc_eb2.png"><figcaption>Obr. 12.4 – „Minima EB → O−C“ pro EB2 systému S1 Cas a Porovnat modely: z izolovaných dat 130+ minim ve 4 skupinách (sektory 2019, 2022, 2024).</figcaption></figure>

<div class="warn"><b>Past – LTTE ze 4 skupin minim (obr. 12.4).</b> Porovnání modelů vybralo „lineární + LTTE“ s P₃ = 308 d, ale minima tvoří jen 4 skupiny oddělené stovkami dní; sinusovka s krátkou periodou jimi projde vždy (alias mezi skupinami). Skutečná vnější perioda S1 Cas je ≈ 6 let (Kolář a kol. 2025). Bez pokrytí aspoň jedné celé periody P₃ (11.10) berte LTTE jen jako náznak a doplňte starší minima z O−C Gate.</div>

## 12.6 Ověření

| Systém | Rozklad | Literatura |
|---|---|---|
| S1 Cas (2+2) | 1.09791402 d a 0.99447465 d | 1.0979165; 0.9944755 (Kolář a kol. 2025) |
| S1 Cam (2+2) | 2.0989896 d a 2.7062406 d | tamtéž |
| S3 Cas | 3.3430338 d s apsidami + 1.2667148 d + vlna 0.936302 d | vlna 0.93631 d |
| BU CMi (2+2, excentrické) | 2.93935 d a 3.26269 d, obě se stáčením apsid | – |
| KIC 10661783 | EB 1.2313636 d + δ Sct 28.1346; 22.3407; 27.8096; 25.9034 c/d | 28.135; 22.341; 27.810; 25.902 (Southworth a kol. 2011) |
| RZ Cas | EA + δ Sct 64.195 c/d | 64.1945 c/d |

<div class="note">Rozdíly period S1 Cas od článku (2.5·10⁻⁶ d u EB1) jsou větší než formální chyby, protože oba páry obíhají kolem společného těžiště (LTTE, P₃ ≈ 6 let) a jejich minima jsou v O−C v protifázi. Rozklad to zachytí posuny po sektorech („EB: posun a hloubka po sektorech“); vlastní LTTE fit patří na kartu O−C.</div>
