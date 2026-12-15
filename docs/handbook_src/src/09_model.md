# 10. Karta Model zákrytů

Karta **Model zákrytů** (F7) popisuje křivku zákrytové dvojhvězdy několika parametry s fyzikálním významem místo desítek harmonických. XY Cet: 15 parametrů místo 58 u Fourierovy řady se stejným rms. Model je **fenomenologický**: neobsahuje poloměry, teploty ani sklon dráhy (na to slouží programy jako PHOEBE nebo ellc), ale jeho parametry s nimi souvisejí a hlavně dávají přesné časy minim.

<div class="why">

**Proč fenomenologický model, a ne Fourier ani fyzikální model:** Fourierova řada potřebuje na ostré zákryty desítky parametrů a zvoní. Fyzikální model (PHOEBE, ellc) potřebuje radiální rychlosti a dlouhé výpočty, a pro časy minim nepřináší nic navíc. Fenomenologický model má jen to, co je z fotometrie měřitelné (čas, hloubka, šířka, tvar, fáze sekundárního minima), proto je stabilní, rychlý a dává nejpřesnější časy minim a e·cos ω.

</div>


<figure><img src="img/A14_model_minima.png"><figcaption>Obr. 10.1 – XY Cet po „Fitovat model“ a „Časy minim z modelu“: nahoře data ve fázi s modelem (bílá), uprostřed rezidua (systematika jedné orbity TESS kolem fáze −0.1), dole O−C 17 změřených minim vůči efemeridě modelu; vpravo parametry a tabulka minim.</figcaption></figure>

## 10.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Profil minima** | Mikulášek (2015) | Tvar jednoho minima: *Mikulášek (2015)* – hladký profil s parametry šířka D, špičatost Γ a korekce C; *NAV – Andronov (2012)* – lokální funkce s ostrou hranou zákrytu (pološířka w, tvar β). |
| **Členy cos (elipsoid., odraz)** | 2 | Počet členů $\cos 2\pi k\vartheta$ mimo zákryty (0–4): k = 1 jev odrazu, k = 2 elipsoidální jev. |
| **Členy sin (O'Connell)** | 1 | Počet členů $\sin 2\pi k\vartheta$ (0–2): rozdílná výška maxim (O'Connellův jev, skvrny). |
| **Fitovat i periodu** | zapnuto | Fituje i P a T0; vypnuto = zůstanou z fázového diagramu. |
| **Volná fáze sek. minima (excentricita)** | zapnuto | φ<sub>II</sub> je volný parametr (excentrická dráha); vypnuto = pevně 0.5. |
| **Stejný tvar obou minim** | vypnuto | Obě minima mají stejné D, Γ, C (méně parametrů, stabilnější u mělkého sekundárního minima). |
| **Korekce tvaru C** | zapnuto | Parametr C Mikuláškova profilu (ploché/ostré dno, „ramena“). |
| **Robustní (potlačit odlehlé body)** | zapnuto | Huberovo převážení – odlehlé body nezkreslí fit. |
| **Fitovat model** (F7) | – | Nafituje model na všechna aktivní data (startovní hodnoty z fázového diagramu). |
| **Použít P, T0 a model ve fáz. diagramu** | – | Přenese P a T0 a přepne fázový diagram na model „Zákrytový“. |
| **Časy minim z modelu** | – | Pro každý dobře pokrytý zákryt fituje jen jeho čas (10.4). |
| **Efemerida z minim → fáz. diagram** | – | Lineární efemerida z časů minim váženými nejmenšími čtverci a její použití ve fázovém diagramu. |
| **Exportovat minima…** | – | Uloží tabulku minim (CSV/TXT): čas, σ, typ, E, O−C, počet bodů. |
| **Parametry modelu** | – | Souhrn (10.3). |
| **Minima** (tabulka) | – | E (celé = primární, .5 = sekundární), p/s, T min, σ [d], O−C [min], N bodů v zákrytu. |
| grafy | – | Fázový diagram s modelem, rezidua, O−C minim (modře primární, oranžově sekundární). |

<div class="why">

**Proč a kdy – nastavení modelu**

- **Mikulášek vs NAV:** *Mikulášek* je výchozí – hladký profil, stabilní fit, vhodný pro EB, EW i částečné zákryty. *NAV* pro oddělené systémy (EA) s ostrým začátkem a koncem zákrytu a plochým dnem úplného zákrytu, kde hladký profil „zakulatí“ kontakty.
- **Členy cos = 2:** pokryje jev odrazu (k = 1) a elipsoidální jev (k = 2), které mají skoro všechny těsné dvojhvězdy. 0 pro široké oddělené EA s plochou mimozákrytovou částí (méně parametrů, stabilnější), 3–4 pro silně deformované EW.
- **Členy sin = 1:** O'Connellův jev (různá výška maxim) je u EW a RS CVn běžný. 0, když jsou maxima stejná.
- **Fitovat i periodu:** zapnuto pro data z jednoho zdroje. Vypněte, když máte přesnější efemeridu z dlouhého O−C – perioda z jednoho sektoru je méně přesná.
- **Volná fáze sek. minima:** zapnuto, protože u excentrické dráhy (Y Cyg) by pevná fáze 0.5 dala špatný model a zápornou hloubku. Vypněte u kontaktních (EW) a krátkoperiodických systémů, které musí mít kruhovou dráhu – ušetříte parametr.
- **Stejný tvar obou minim:** u mělkého sekundárního minima, které samo nemá dost signálu na vlastní šířku a tvar.
- **Korekce tvaru C:** vypněte, když fit nekonverguje nebo je málo dat.
- **Robustní:** nechte zapnuté – jeden špatný úsek (XY Cet: 364 bodů) by jinak posunul celý model.
- **Časy minim z modelu vs Minima z nocí:** pro data z družic a dlouhé řady šablona (využije tvar ze všech cyklů); pro jednotlivé pozemní noci dialog Minima z nocí (11.3).
- **Efemerida z minim:** chyba periody z rozptylu minim je realističtější než formální σP z fitu modelu, protože zahrne i červený šum.

</div>


## 10.2 Fyzika a matematický model

<div class="easy">

**Jednoduše řečeno:** model kreslí křivku dvojhvězdy z několika srozumitelných částí: rovná hladina, dvě „prohlubně“ (primární a sekundární zákryt) s danou hloubkou, šířkou a tvarem, a mírné vlnění mezi zákryty (protáhlé hvězdy, ozářená strana). Fit najde takové hloubky, šířky a časy, aby model co nejlépe seděl na data. Vzorce níže přesně popisují tvar prohlubně.

</div>

- **Primární minimum** – zakryta je hvězda s vyšší povrchovou jasností (teplejší); **sekundární** – chladnější. Poměr hloubek souvisí s poměrem povrchových jasností.
- **Šířka minima** souvisí s relativními poloměry $(R_1+R_2)/a$; **tvar** (ploché dno, špičaté minimum) s tím, zda je zákryt úplný, a s okrajovým ztemněním.
- **Fáze sekundárního minima** φ<sub>II</sub>: u kruhové dráhy 0.5. Odchylka je důkazem excentricity:
$$
e\cos\omega \approx \frac{\pi}{2}\left(\varphi_{II} - \frac12\right)
$$
- **Mimozákrytové změny**: elipsoidální jev (slapově protáhlé hvězdy, dvě vlny za oběh → $\cos 4\pi\vartheta$), jev odrazu (ozářená strana chladnější hvězdy → $\cos 2\pi\vartheta$), O'Connellův jev (různě vysoká maxima → $\sin 2\pi\vartheta$).

Model:

$$
y(t) = m_0 + s\bigl[A_1\,\psi(\varphi_1;D_1,\Gamma_1,C_1) + A_2\,\psi(\varphi_2;D_2,\Gamma_2,C_2)\bigr] + \sum_{k=1}^{n_c} a_k\cos 2\pi k\vartheta + \sum_{k=1}^{n_s} b_k\sin 2\pi k\vartheta
$$

$$
\vartheta = \frac{t-T_0}{P},\qquad \varphi_1 = \vartheta - \operatorname{round}(\vartheta),\qquad \varphi_2 = (\vartheta-\varphi_{II}) - \operatorname{round}(\vartheta-\varphi_{II})
$$

$s = +1$ pro magnitudy, $-1$ pro tok; $A_1, A_2$ jsou hloubky minim, $\psi$ profil minima (1 ve středu, 0 daleko od zákrytu).

**Profil Mikulášek (2015, A&A 584, A8):**

$$
\psi(\varphi) = \left(1 + C\,\frac{\varphi^2}{D^2}\right)\left\{1 - \Bigl[1 - \exp\bigl(1 - \cosh(\varphi/D)\bigr)\Bigr]^{\Gamma}\right\}
$$

D = šířka minima (ve fázi), Γ = špičatost (velké Γ → ploché dno úplného zákrytu), C = korekce tvaru. Profil je hladký a nemá ostré kontakty, proto je numericky stabilní.

**Profil NAV (Andronov 2012):**

$$
\psi(z) = \begin{cases}\bigl(1-\lvert z\rvert^{\beta}\bigr)^{3/2}, & \lvert z\rvert<1\\ 0, & \lvert z\rvert\ge 1\end{cases},\qquad z = \varphi/w
$$

w = pološířka zákrytu (ostrý začátek a konec), β = tvar. Hodí se pro oddělené systémy (EA) s jasně ohraničenými zákryty.

## 10.3 Fit a souhrn

- Nelineární nejmenší čtverce. Lineární parametry ($m_0, A_1, A_2, a_k, b_k$) se v každém kroku počítají přesně (variable projection), což fit zrychlí a stabilizuje.
- Robustně: Huberovy váhy $w_i=\min(1, 3\sigma_\mathrm{rob}/\lvert r_i\rvert)$.
- Chyby z kovarianční matice škálované rezidui: $\mathrm{Cov} = (J^\mathsf{T}WJ)^{-1}\,\chi^2_\nu$.

**Parametry modelu** obsahují: P ± σ, T0 (primární minimum), čas sekundárního minima, φ<sub>II</sub>, e·cos ω, hloubky I/II, šířky D I/II, tvary Γ I/II, FWHM (ve fázi), **trvání zákrytu [h]** (profil klesne na 1 % hloubky), rms / N / počet parametrů / BIC, srovnání s Fourierem (kolik harmonických by bylo potřeba na stejné rms), počet potlačených odlehlých bodů a po „Časy minim z modelu“ lineární efemeridu z minim.

<div class="warn"><b>Záporná hloubka</b> minima znamená, že model popisuje špatnou fázi (např. vypnutá excentricita u Y Cyg, kde φ<sub>II</sub> ≠ 0.5). U EW (kontaktní) jsou hloubky fenomenologické: mimozákrytové členy a profily se částečně zastupují. Chyby jsou formální – červený šum nezahrnují; porovnejte je s efemeridou z minim.</div>

## 10.4 Časy minim z modelu

<div class="easy">

**Jednoduše řečeno:** jakmile program zná přesný tvar zákrytu ze všech cyklů dohromady, „přikládá“ tuto šablonu ke každému jednotlivému zákrytu a posouvá ji v čase, dokud nesedí nejlépe. Posun = okamžik minima. Protože se využije celý tvar a ne jen pár bodů u dna, je čas velmi přesný.

</div>

Tvar se podrží pevný a pro každý zákryt pokrytý daty (alespoň 12 bodů, pokrytí ≥ 60 %) se fituje jen **posun v čase** $\Delta t$ a místní hladina $c$:

$$
\min_{\Delta t,\,c}\ \sum_{i\in\text{zákryt}} w_i\Bigl[y_i - c - M\bigl(t_i - \Delta t\bigr)\Bigr]^2,\qquad T_\mathrm{min} = T_\mathrm{model} + \Delta t
$$

(obdoba „virtuálních minim“ Mikuláška a kol.). Je to nejpřesnější metoda pro data z družic, protože využije celý profil. Dvě důležité opravy:

- K posunu šablony se přičítá **bisektor šablony** (30–90 % hloubky). Při φ<sub>II</sub> ≠ 0.5 je mimozákrytová část kolem sekundárního minima nesymetrická a čas by vycházel o ≈ 0.5 min později.
- **Částečná minima** s mezerou v jádře (±0.6 poloviční délky) se neberou – byla posunutá o 3–25 min.

Výsledná tabulka jde tlačítkem **Přidat z modelu zákrytů** na kartu O−C (kap. 11).

<figure><img src="img/B07_model_ycyg.png"><figcaption>Obr. 10.2 – Y Cyg (5 sektorů): excentrická dráha, φ<sub>II</sub> = 0.559, e·cos ω = +0.093. O−C minim ukazuje rozbíhání primárních a sekundárních minim – stáčení přímky apsid.</figcaption></figure>

<div class="ex"><b>Příklad – XY Cet (obr. 10.1).</b> Mikulášek, 2 cos + 1 sin člen: P = 2.78059257 ± 0.00005656 d, T0 = 2459147.660265, φ<sub>II</sub> = 0.49990 ± 0.00011 (kruhová dráha), hloubky 0.655 / 0.551 mag, trvání 5.99 / 6.39 h, 364 potlačených odlehlých bodů (systematika jedné orbity). 17 minim, efemerida z minim P = 2.78069 ± 0.00003 d. Minimum E = 3 (O−C −7.7 min, σ 2.4 min, jen 29 bodů) je na okraji orbity – na kartě O−C se automaticky vyřadí.</div>
