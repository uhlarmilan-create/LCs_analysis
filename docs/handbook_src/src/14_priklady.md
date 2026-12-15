# 15. Příklady z testování

Tato kapitola shrnuje skutečné případy, na kterých byl nástroj vyvíjen a ověřován (prosinec 2026). U každého je uvedeno: data, postup v programu, výsledek, srovnání s literaturou a hlavně **ponaučení**, tedy co se na příkladu dá naučit o metodě i o hvězdě. Příklady jsou seřazené od jednoduchých po složité.

## 15.1 Rychlý přehled

| Hvězda | Typ | Data | Náš výsledek | Literatura / reference |
| --- | --- | --- | --- | --- |
| XY Cet | EA + δ Sct? | TESS s31 | P = 2.780727 d | 2.7807 d |
| AG Ari | EA | TESS s42 | P = 1.96296 d | 1.9631 d |
| Y Cyg | EA, apsidy | TESS 5 sektorů | U = 46–47 r, e = 0.142–0.145 | 47.8 r, 0.14508 (Harmanec+2014) |
| S1 Cas | 2+2 | TESS | 1.0979141 / 0.9944747 d | 1.0979165 / 0.9944755 (Kolář+2025) |
| S3 Cas | 2+2 + vlna | TESS | 3.3430338, 1.2667148 d + 0.936302 d | 0.93631 d |
| S1 Cam | 2+2 | TESS | 2.0989896 / 2.7062406 d | Kolář+2025 |
| V0442 UMa | 2+2 (EW + EA) | TESS 4 sektory | 0.2277123 / 1.3055705 d | – |
| BU CMi | 2+2, obě apsidy | TESS s34+s61 | 2.93935 / 3.26269 d | – |
| MN Boo | EW se skvrnami | TESS 4 sektory | rozptyl O−C 1.05 → 0.37 min (průměr p+s) | – |
| SX Phe | SX Phe | TESS | f₁ 18.193565, f₂ 23.379324 c/d + 4 módy | – |
| RZ Cas | EA + δ Sct | TESS 2 sektory | 64.1945 c/d | – |
| KOI-54 | heartbeat | Kepler | 41.8048 d | 41.805 d |
| KIC 8410637 | EB s obrem | Kepler | 408.324 d | 408.3 d |
| HD 181068 | trojhvězda | Kepler | 45.469 + 0.90568 d | 45.47 / 0.906 d |
| V1154 Cyg | cefeida | Kepler | 4.925459 d | 4.9255 d |
| Kepler-10 b | tranzit | Kepler | 0.8374895 d | 0.837495 d |
| BO CVn pole | EW (noc ze Země) | VYVAR 23. 4. 2026 | O−C vs TESS +0.9 min (σ 0.3) | – |

## 15.2 XY Cet: první krok a past P vs 2P

**Data:** TESS sektor 31, normovaný tok, kadence 10 min, ≈ 25 dní.

**Co se stane:** klasický Lomb–Scargle / GLS se sinusovkou najde nejsilnější vrchol na **1.393 d**, tedy P/2. Zákrytová dvojhvězda má dvě minima za periodu, takže jedna sinusovka „vidí“ dvojnásobnou frekvenci. To byla i chyba původního programu.

**Jak to řeší nástroj:** GLS s 4 harmonickými, konsenzus metod (PDM, AoV, LK) a test P vs 2P (kap. 6 a 8) zvolí **P = 2.780727 d**. V Rozkladu (kap. 12) se za 21 s najde EB s profilem NAV a tři slabí kandidáti δ Sct (13.67, 20.86, 21.58 c/d, ≈ 0.25 ppt).

**Modely fáze:** 25 harmonických Fourierovy řady je matematicky v pořádku, ale fyzikálně nic neříká. Periodický spline s adaptivními uzly dá 48 uzlů a rms 0.94 mmag, Fourier se 40 harmonickými (81 parametrů) 1.06 mmag. Model zákrytů (Mikulášek 2015) dá parametry s fyzikálním smyslem (šířka, hloubka, tvar minim).

**Ponaučení:** u zákrytových proměnných nikdy nevěřte samotnému periodogramu se sinusovkou. Vždy zkontrolujte fázový diagram při P i 2P: liší‑li se hloubky lichých a sudých minim, je správně 2P.

## 15.3 AG Ari: dvě metody, dvě odpovědi

LS dal 0.982 d, PDM 1.964 d. PDM nepředpokládá tvar křivky, proto u algolu najde skutečnou periodu přímo. Konsenzus s CV po blocích vybral **1.96296 d**, Rozklad 1.96307 d. V datech je úsek odchýlených bodů (systematika TESS): ukázkový případ pro odstranění odlehlých bodů kolem fázového modelu (kap. 5.5).

## 15.4 Y Cyg: stáčení apsid a lokální minimum fitu

**Data:** 5 sektorů TESS, binováno 10 min. Excentrická dvojhvězda, sekundární minimum mimo fázi 0.5.

**Postup:** Přehled → „⚡ Spustit automaticky“ (perioda → model zákrytů → minima → srovnání modelů O−C), za ≈ 97 s.

**Výsledek a příběh:** první verze dávala z TESS samotného U = 54–61 r. Analýza ukázala, že to nebyla vlastnost dat, ale **lokální minimum** nelineárního fitu apsid (málo startovních bodů). Po zavedení více startů a podmínky ω̇ ≥ 0 (jinak existuje zrcadlové řešení U ≈ −46.6 r): **U = 47.1 ± 1.1 r, e = 0.145**, ve shodě s Harmanec et al. (2014): 47.8 r a 0.14508. Test stability (vynechání po skupinách, z < 3.5) potvrdil, že řešení nezávisí na jednom sektoru. Automatický postup v aktuální verzi (obr. 3.1, 11.1) dává U = 46.2 ± 2.2 r, e = 0.142 ± 0.006 se 70 použitými minimy a 10 vyřazenými – rozdíl proti 47.1 r je dán jiným výběrem minim a je v rámci chyb.

**Sekundární minima:** při ověřování se ukázalo, že časy sek. minim měly bias +0.5 min, protože mimozákrytová část šablony je pro φII ≠ 0.5 nesymetrická. Oprava: bisektor šablony; teď se časy shodují s nezávislou metodou bisektoru.

**Ponaučení:** u nelineárních modelů (apsidy, LTTE) hledejte vždy z více startů a ověřte stabilitu. Formální chyba ±1 r neznamená nic, je‑li řešení v nesprávném minimu.

## 15.5 S1 Cas, S3 Cas, S1 Cam: kvadrupletní systémy 2+2

Tyto hvězdy pocházejí z článku Kolář et al. (2025, MNRAS), jehož je Milan spoluautorem. V jedné křivce jsou dvě zákrytové dvojhvězdy.

- **S1 Cas:** 1.0979141 a 0.9944747 d (článek 1.0979165 / 0.9944755). O−C sektorů obou párů jsou v protifázi, jak to předpovídá LTTE vzájemného oběhu (P₃ ≈ 6 r). Volný fit LTTE ze 4 epoch ale nemá smysl, program na to upozorní. Periodický signál 5.278 d je koherentní přes 5 let, tedy pravděpodobně skutečný (rotace nebo kontaminující hvězda).
- **S3 Cas:** 3.3430338 d s apsidami (dφII +0.029 → −0.008) a 1.2667148 d, plus vlna 0.936302 d (článek 0.93631).
- **S1 Cam:** 2.0989896 a 2.7062406 d.

**Ponaučení:** rozklad v toku (ne v magnitudách) je nutný, protože světlo obou párů se sčítá. Fit tvaru po úsecích a kontrola aliasu mezi vzdálenými sektory zabrání chybnému počtu cyklů v mezeře.

## 15.6 V0442 UMa: alias o půl cyklu

2+2 s EW (P = 0.2277123 d) a EA (P = 1.3055705 d, hloubky 0.28 / 0.15 relativního toku). Starší hodnota 1.304389 d byla **alias** vzniklý chybným počtem cyklů mezi sektory vzdálenými ≈ 4 roky. Kontrola aliasu (efemeridy po sektorech + řetězení cyklů) to odhalí. O−C sektorů obou párů se zdají antikorelované, což je náznak LTTE, ale zatím jen náznak.

## 15.7 BU CMi: dvě excentrické dvojhvězdy

TESS s34 + s61: P_A = 2.93935 d, P_B = 3.26269 d, **obě se stáčením apsid** (dφII ±0.002 a ±0.022 mezi sektory). Rozklad s modelem apsid po sektorech snížil rms z 16.8 na 5.9 ppt. Ukázka, že ΔBIC test rozhodne, zda je změna polohy sek. minima statisticky významná.

## 15.8 MN Boo: skvrny místo třetího tělesa

EW, TESS s49, 50, 76, 77 (47 tis. bodů, 783 d).

1. **Měnící se tvar:** mezi dvěma oběhy TESS v s77 se hloubka sek. minima změnila z +0.048 na +0.003 mag, shodně v SPOC, TESS-SPOC i QLP, tedy skutečná změna hvězdy (skvrny), ne chyba dat. Program nabídne model po úsecích.
2. **O−C:** primární a sekundární minima jsou **antikorelovaná** (r = −0.77). To je podpis skvrny (posune jedno minimum dopředu, druhé dozadu), ne LTTE (to posune obě stejně). Fit průměru p+s snížil rozptyl z 1.05 na 0.37 min.
3. **Chyba T0:** dřívější O−C měl rms 276 min, protože T0 z fázového diagramu padlo na sekundární minimum. Program teď T0 zarovná automaticky.

**Ponaučení:** u EW vždy srovnávejte O−C primárních a sekundárních minim zvlášť. Antikorelace = skvrny.

## 15.9 SX Phe a RZ Cas: pulzace

- **SX Phe:** předbělení (prewhitening, kap. 9) dalo f₁ = 18.193565 c/d, f₂ = 23.379324 c/d a 4 další módy včetně kombinací. Pomocí S/N vůči lokálnímu šumu (Breger 1993: S/N ≥ 4) se oddělí skutečné módy od šumu.
- **RZ Cas:** algol s pulzující složkou δ Sct, 64.1945 c/d. Při 2 sektorech se zpočátku objevila falešná „EB“ 10.19 d a periodický signál 15 d ze systematiky TESS. Řešení: test koherence po oběžných drahách TESS (amplituda a fáze se musí shodovat mezi oběhy) a volitelně trend spline/GP.

## 15.10 Kepler: dlouhá a velká data

| Objekt | Co testuje | Výsledek |
| --- | --- | --- |
| KOI-54 | heartbeat, velmi úzký jev | 41.8048 d |
| KIC 8410637 | dlouhá perioda, málo zákrytů | 408.324 d (z jednotlivých zákrytů) |
| HD 181068 | trojhvězda, dvě škály | 45.469 + 0.90568 d |
| KIC 10661783 | rozklad EB + δ Sct | 14 frekvencí, shoda s literaturou (IJspeert 2024) |
| V1154 Cyg | cefeida | 4.925459 d |
| Kepler-10 b | tranzit 150 ppm | 0.8374895 d (BLS) |

Poučení z Kepleru: mírnější maska kvality (q == 0 zahazovalo 35 % dat), BLS s trváními po oktávách, automatické binování nad 200 tis. bodů a analytický Jacobián pro rychlost.

## 15.11 BO CVn a pole z jedné noci (VYVAR)

**Data:** Milanova noc 23. 4. 2026, 5 h, expozice 60 s, filtr Clear, 9 hvězd z pipeline VYVAR (BJD_TDB).

1. Import přečte z hlavičky hvězdu, typ i časový systém (dříve se hádalo JD_UTC, chyba až 1 min).
2. Minima z noci (kap. 11.3 a 13): pět metod (KvW, bisektor, symetrický polynom, Mikulášek, šablona), vyřazení neúplných minim, realistická chyba.
3. **Srovnání s TESS:** BO CVn O−C +0.9 min (σ 0.3), FY CVn +0.8 ± 3.3 min. GH CVn leží mezi lineární (−9.5) a kvadratickou (+8.4) extrapolací, tedy potřebuje víc dat.
4. **Kalibrace chyb na umělých minimech:** chyby KvW jsou podhodnocené 1.3–2×, trend 0.02–0.08 mag/noc posune minimum EW o 1.5–5 min. Proto náš součin bootstrap × β × 1.6.
5. Katalogové efemeridy jsou často staré: VSX dává pro BO CVn O−C +42 min.

## 15.12 Umělé křivky: proč jim můžeme věřit

Každá metoda byla nejdřív ověřena na **syntetických datech se známou pravdou**: EB s danými P, T0, e, ω; LTTE s danou P₃ a amplitudou; minima s trendem a červeným šumem. Teprve potom na reálných hvězdách. Příklady nálezů: řídká data (ZTF) měla omezené fmax ≈ 0.3 c/d; algol s mělkým sek. minimem se zdvojoval; excentrická V346 Cen nebyla nalezena, dokud se nezkoušeli kandidáti k/f₀; řetězec do SWINGERsim vrátil P₃ = 1499.5 ± 1.6 d místo 1500 d. Testovací sada má dnes 146 automatických testů.
