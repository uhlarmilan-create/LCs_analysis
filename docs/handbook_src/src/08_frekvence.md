# 9. Karta Frekvence (prewhitening)

Karta hledá víc současných periodických signálů: pulzační módy δ Sct a SX Phe, rotaci, harmonické a kombinace. Postup vychází z metodiky Lenz & Breger (2005, Period04).

<div class="why">

**Proč a kdy – karta Frekvence**

**Kdy:** pulzující hvězdy bez zákrytů (δ Sct, SX Phe, γ Dor, β Cep), multiperiodické signály, rychlá kontrola reziduí. **Kdy ne:** dvojhvězda s pulzacemi nebo 2+2 – tam použijte **Rozklad** (kap. 12). Zákryty by se zde musely popsat desítkami harmonických, které zaberou místo pro skutečné frekvence a vytvoří falešné kombinace.

</div>


<figure><img src="img/E03_frekvence_sxphe.png"><figcaption>Obr. 9.1 – SX Phe, TESS s29 (14 977 bodů, po odstranění pomalého trendu polynomem 3. stupně po orbitách). Automatické hledání našlo 10 frekvencí: módy f1 = 18.193560 c/d a f3 = 23.379297 c/d, ostatní jsou harmonické a kombinace (sloupec Pozn.). Uprostřed spektrum reziduí s čarou 4 × šum (červeně čárkovaně), svislé čáry = nalezené frekvence; dole rezidua v čase.</figcaption></figure>

## 9.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Stop při SNR <** | 4.0 | Hledání skončí, když další vrchol má poměr signál/šum menší než tato hodnota. Standard je 4 (Breger a kol. 1993). |
| **Max. frekvencí** | 10 | Horní mez počtu hledaných frekvencí. |
| **Harmonické nové frekvence** | 1 | Kolik harmonických se fituje u každé nové frekvence (1 = sinus; 2–4 pro nesinusové signály). |
| **Přidat aktuální periodu** | – | Vloží periodu z fázového diagramu (s počtem harmonických modelu) – typicky orbitální periodu dvojhvězdy před hledáním pulzací. |
| **Najít další** | – | Odečte dosavadní model a najde nejvyšší vrchol v reziduích; pak všechno nafituje znovu. |
| **Automaticky** | – | Opakuje „Najít další“, dokud SNR neklesne pod práh nebo není dosaženo Max. frekvencí. |
| **Zpřesnit vše (nelin. fit)** | – | Nelineárně zpřesní všechny frekvence, amplitudy a fáze najednou. |
| **Fáze vybrané (ostatní odečteny)** | – | Fázový diagram s periodou vybraného řádku, z dat jsou odečteny všechny ostatní frekvence (obr. 9.2). |
| **Odebrat vybranou** | – | Odstraní vybranou frekvenci z modelu a zbytek nafituje znovu. |
| **Vymazat vše** | – | Smaže všechny frekvence. |
| **Rezidua jako nová sada** | – | Uloží data minus celý model jako novou sadu. |
| tabulka | – | # (f1, f2 …), frekvence [c/d], perioda [d], σf, počet harmonických, amplituda (mag nebo relativní tok), fáze (v cyklech), SNR, Pozn. (`2f1`, `f1+f3`, `-f1+f3` …). |
| spodní řádek | – | N bodů, rms reziduí, BIC celého modelu. |

<div class="why">

**Proč a kdy – jednotlivé prvky**

- **Stop při SNR < 4:** mezinárodní standard (Breger a kol. 1993), výsledky jsou srovnatelné s literaturou. U TESS s desítkami tisíc bodů a červeným šumem je bezpečnější **5** (méně falešných frekvencí). Nižší práh jen pro průzkum – takové frekvence nepublikujte bez dalšího ověření.
- **Max. frekvencí:** pojistka proti nekonečnému hledání v šumu; zvyšte u bohatých pulzátorů.
- **Harmonické nové frekvence = 1:** harmonické a kombinace program najde jako další řádky a sám je označí (`2f1`, `f1+f2`) – vidíte tak, co je mód a co ne. 2–4 jen pro výrazně nesinusové signály (RR Lyr), aby jejich harmonické nevyčerpaly limit frekvencí.
- **Přidat aktuální periodu:** u zákrytové nebo elipsoidální hvězdy vložte orbitu jako první; jinak by se orbita a její harmonické objevily jako f1, f2… a zaplnily seznam.
- **Najít další vs Automaticky:** krok po kroku, když chcete po každé frekvenci zkontrolovat fázi a reziduum; automaticky pro rychlý výsledek.
- **Zpřesnit vše:** po ručních zásazích (odebrání frekvence) a vždy před publikací – všechny parametry fitované společně dávají správné chyby.
- **Odebrat vybranou:** frekvence, která je systematikou (orbita TESS, 1 c/d u pozemních dat) nebo nevěrohodná.
- **Fáze vybrané:** ověření, že frekvence je skutečná – po odečtení ostatních musí dát čistou křivku.

</div>


## 9.2 Princip

<div class="easy">

**Jednoduše řečeno:** najdi nejsilnější periodu, odečti ji z dat, ve zbytku najdi další nejsilnější, odečti ji… až zůstane jen šum. Tak se z jedné složité křivky postupně „vyloupnou“ všechny pulzační frekvence.

</div>

Model je součet sinusovek (každá frekvence případně s harmonickými):

$$
y(t) = c + \sum_{i=1}^{n}\sum_{k=1}^{h_i} A_{ik}\,\sin\!\bigl(2\pi k f_i (t - t_0) + \phi_{ik}\bigr)
$$

1. V reziduích (data − dosavadní model) se najde nejvyšší pík amplitudového spektra.
2. Nová frekvence se přidá a **všechny frekvence, amplitudy a fáze se nafitují znovu najednou** (nelineární nejmenší čtverce). Pouhé odečítání jedné sinusovky po druhé by chyby kumulovalo.
3. Opakuje se, dokud má nový pík S/N ≥ práh, nebo do zadaného počtu.

## 9.3 S/N a šum

<div class="easy">

**Jednoduše řečeno:** S/N říká, kolikrát je vrchol vyšší než okolní „tráva“ šumu v grafu. Vrchol 4× vyšší než tráva je skoro jistě skutečný.

</div>

$$
\mathrm{S/N} = \frac{A_i}{\bigl\langle A_\mathrm{res}(f)\bigr\rangle_{f\in[f_i-\Delta,\ f_i+\Delta]}},\qquad \Delta = \max\!\left(1\ \mathrm{c/d},\ \frac{20}{T}\right)
$$

Šum je průměrná amplituda spektra reziduí v okolí frekvence. Hranice 4 odpovídá zhruba 99.9% jistotě u bílého šumu. Nejvyšší pík nemusí mít nejvyšší S/N: na nízkých frekvencích bývá červený šum. Program proto zkusí až 5 nejvyšších píků a vezme první, který práh splňuje. Dvě frekvence bližší než ≈ 1.5/T nelze rozlišit (Rayleighovo kritérium); takové dvojice se přeskočí.

<div class="warn">Pomalé systematiky (rampy TESS) mají na nízkých frekvencích velké amplitudy, ale malé S/N, a mohou hledání zastavit předčasně. U SX Phe bez odstranění trendu skončilo hledání po 4 frekvencích; po <b>Odstranit trend…</b> (polynom 3. stupně, mezera 1 d) našlo všech 10 (obr. 9.1). Pro pulzace s periodou kratší než ≈ 1 d je takový trend bezpečný.</div>

## 9.4 Harmonické a kombinace

U každé nalezené frekvence program zkusí, zda nejde o harmonickou $n f_i$ (tolerance 0.2/T) nebo kombinaci $n f_i \pm m f_j$ (|n|, |m| ≤ 3, tolerance 0.5/T). Popis odkazuje na čísla řádků tabulky. Fyzikálně: harmonické znamenají nesinusový tvar (zákryty, RR Lyr), kombinace vznikají nelineární odezvou hvězdného povrchu na dva módy zároveň – **nejsou to nové módy**.

## 9.5 Chyby

Chyby frekvencí, amplitud a fází z kovarianční matice nelineárního fitu; pro izolovanou sinusovku se rovnají vzorcům Montgomery & O'Donoghue (1999):

$$
\sigma_A = \sqrt{\frac{2}{N}}\,\sigma_N,\qquad \sigma_\phi = \frac{\sigma_A}{2\pi A}\ [\text{cykly}],\qquad \sigma_f = \frac{\sqrt{6}\,\sigma_N}{\pi\sqrt{N}\,A\,T}
$$

($\sigma_N$ = rms reziduí, $T$ = délka dat.) Při červeném šumu jsou chyby podhodnocené.

<figure><img src="img/E04_faze_mod.png"><figcaption>Obr. 9.2 – „Fáze vybrané“ pro f3 = 23.379 c/d: ostatních 9 frekvencí je odečteno (zaškrtávátko „odečíst ostatní frekvence (f3)“ pod diagramem), zbývá čistý tvar druhého módu s amplitudou 0.033 mag.</figcaption></figure>

<div class="ex"><b>Příklad – SX Phe.</b> Literatura (Daszyńska‑Daszkiewicz a kol. 2020): f1 = 18.193565 c/d, f2 = 23.379324 c/d. Program: 18.193560 ± 0.000027 a 23.379297 ± 0.000113 c/d – shoda v rámci 1σ. Dále 2f1, f1+f3, f3−f1, 3f1, 2f1−f3, 2f1+f3, 4f1, 3f1+f3.</div>

Pro pulzace v zákrytové dvojhvězdě (RZ Cas, 64.195 c/d) je lepší karta Rozklad (kap. 12), která zákryty popisuje fyzikálním modelem místo desítek harmonických.
