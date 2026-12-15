# Z. Základy pro začátečníky

Tato kapitola je pro vás, pokud s proměnnými hvězdami začínáte. Vysvětluje jednoduchými slovy všechny pojmy, které program a další kapitoly používají – bez vzorců, s příklady. Zkušený pozorovatel ji může přeskočit. Když v příručce narazíte na neznámé slovo, najdete ho tady nebo ve Slovníku (kap. 16.1).

## Z.1 Proměnná hvězda a světelná křivka

**Proměnná hvězda** je hvězda, jejíž jasnost se v čase mění. Příčiny jsou různé:

- **zákrytová dvojhvězda** – dvě hvězdy obíhají kolem sebe a z našeho pohledu se pravidelně zakrývají. Když jedna hvězda zakryje část druhé, přichází k nám méně světla a hvězda zeslábne. Samy hvězdy se nemění, jen geometrie;
- **pulzující hvězda** – hvězda se rytmicky nafukuje a smršťuje a mění se její teplota (δ Scuti, RR Lyrae, cefeidy);
- **rotující hvězda se skvrnami** – tmavé skvrny na povrchu se otáčením hvězdy střídavě ukazují a schovávají.

**Světelná křivka** je graf jasnosti v závislosti na čase. Vodorovná osa je čas, svislá jasnost. Každé měření (jeden snímek, jedna expozice) je v grafu jeden **bod**. Světelná křivka je základní „surovina“ všeho, co program dělá.

<figure><img src="img/A03_data_xycet.png"><figcaption>Obr. Z.1 – Světelná křivka zákrytové dvojhvězdy XY Cet z družice TESS. Každá tečka je jedno měření. Hluboké poklesy jsou zákryty – okamžiky, kdy jedna hvězda zakrývá druhou.</figcaption></figure>

## Z.2 Magnituda a tok

Jasnost se udává dvěma způsoby:

- **Magnituda (mag)** – tradiční astronomická stupnice. **Pozor: čím větší číslo, tím slabší hvězda.** Hvězda 12 mag je slabší než hvězda 10 mag. Rozdíl 1 mag znamená asi 2.5× méně světla, rozdíl 5 mag přesně 100×. Proto program kreslí osu jasnosti v magnitudách **obráceně** – nahoře je jasněji, zákryt jde dolů, jak to vidíte očima.
- **Tok (flux)** – prosté množství světla. Větší číslo = jasnější. Družice (TESS, Kepler) měří tok; program ho umí převést na magnitudy a naopak. Často se tok udává **relativně** (1.0 = průměrná jasnost, 0.9 = o 10 % méně).

Malé změny se v magnitudách udávají v **mmag** (milimagnitudách, tisícinách magnitudy). 0.01 mag = 10 mmag ≈ 1 % změna světla. Amplitudy v toku se udávají v **ppt** (promile, tisíciny toku).

## Z.3 Chyba měření σ

Žádné měření není přesné. **Chyba σ** (sigma) říká, o kolik se měření typicky liší od skutečné hodnoty. Když je jasnost 12.345 ± 0.005 mag, skutečná hodnota leží asi ve dvou třetinách případů mezi 12.340 a 12.350.

Proč na tom záleží: program dává přesnějším měřením **větší váhu**. Noc s chybou 0.003 mag má mnohem větší vliv na výsledek než noc s chybou 0.02 mag. Proto je důležité, aby chyby byly realistické – když jsou podhodnocené (příliš malé), program výsledkům věří víc, než by měl.

Výsledky programu mají také chybu: „perioda 2.78059 ± 0.00006 d“ znamená, že skutečná perioda je téměř jistě v rozsahu několika σ kolem této hodnoty. Rozdíl dvou čísel menší než 2–3σ se považuje za **shodu**.

## Z.4 Čas: JD, HJD, BJD

Astronomové nepočítají čas v kalendářních datech, ale ve dnech od jednoho pevného okamžiku. **Juliánské datum (JD)** je počet dní od roku 4713 př. n. l. Například 23. 4. 2026 v půlnoci UTC je JD 2461153.5. Výhoda: rozdíl dvou časů je prosté odečtení, žádné měsíce ani přestupné roky.

Problém: Země obíhá kolem Slunce. Když je Země na straně dráhy blíž ke hvězdě, světlo k nám dorazí až o 8 minut dřív, než když je na opačné straně. Kdybychom měřili čas „na Zemi“, minima by během roku „ujížděla“ tam a zpět. Proto se čas přepočítává na okamžik, kdy by světlo dorazilo do pevného bodu:

- **HJD** – do středu Slunce (starší standard),
- **BJD<sub>TDB</sub>** – do těžiště Sluneční soustavy a v rovnoměrné časové škále (dnešní standard, používají ho TESS, Kepler i databáze).

Pro začátečníka stačí: **všechno mějte v BJD<sub>TDB</sub>** a při importu vlastních dat zkontrolujte, v jakém systému jsou (kap. 5.2). Data z družic program převede sám.

## Z.5 Perioda, frekvence, cyklus

**Perioda P** je doba, za kterou se změna jasnosti opakuje – u dvojhvězdy doba jednoho oběhu. Udává se ve **dnech** (XY Cet: 2.78 d). **Frekvence f = 1/P** říká, kolikrát za den se změna zopakuje, v jednotkách **c/d** (cyklů za den). Perioda 0.5 d = frekvence 2 c/d. Program uvnitř počítá ve frekvencích, protože se v nich snáz hledá.

**Cyklus** je jedno opakování. **Číslo cyklu E** (epocha) je pořadové číslo cyklu od zvoleného začátku: E = 0 je výchozí minimum, E = 100 je minimum o 100 oběhů později.

**Amplituda** je velikost změny jasnosti – u pulzací rozdíl mezi střední hodnotou a maximem, u zákrytů se mluví o **hloubce minima** (o kolik magnitud hvězda v zákrytu zeslábne).

## Z.6 Fáze a fázový diagram

Když znáte periodu, můžete všechna měření „poskládat“ do jednoho cyklu. **Fáze** říká, v které části cyklu měření leží: 0 = začátek (u dvojhvězdy hlavní minimum), 0.5 = polovina, 1 = konec (a zároveň začátek dalšího cyklu). Měření ze 3. a z 300. cyklu ve stejné fázi patří na stejné místo křivky.

**Fázový diagram** je graf jasnosti v závislosti na fázi. Je to nejdůležitější kontrola periody:

- se **správnou** periodou leží body ze všech cyklů na jedné ostré křivce,
- se **špatnou** periodou se rozmažou, protože body z různých cyklů padnou na různá místa.

<figure><img src="img/A08_faze_fourier.png"><figcaption>Obr. Z.2 – Fázový diagram XY Cet se správnou periodou 2.7807 d: všechna měření z 27 dní leží na jedné křivce. Hluboké minimum ve fázi 0 je primární, mělčí ve fázi 0.5 sekundární.</figcaption></figure>

## Z.7 Zákrytové dvojhvězdy a jejich minima

Během jednoho oběhu nastanou **dva zákryty**:

- **primární minimum** (hlubší) – zakryta je teplejší hvězda (s vyšší povrchovou jasností),
- **sekundární minimum** (mělčí) – zakryta je chladnější hvězda.

U **kruhové dráhy** je sekundární minimum přesně v polovině mezi primárními (fáze 0.5). U **excentrické** (protáhlé, eliptické) dráhy je posunuté – a právě z toho program pozná, že dráha je excentrická.

Typy zákrytových dvojhvězd podle tvaru křivky (označení z katalogů):

| Typ | Vzhled křivky | Co to znamená |
|---|---|---|
| **EA** (typ Algol) | mimo zákryty jasnost skoro stálá, zákryty krátké a ostré | hvězdy jsou daleko od sebe, kulaté |
| **EB** (typ β Lyrae) | jasnost se mění plynule, minima různě hluboká | hvězdy jsou blízko, slapy je protahují |
| **EW** (typ W UMa) | plynulé změny, obě minima skoro stejně hluboká, perioda pod 1 d | hvězdy se dotýkají (kontaktní dvojhvězda) |

**Pozor na nejčastější past:** u EW jsou obě minima skoro stejná, a proto programy na hledání period často najdou **polovinu** skutečné periody (P/2) – vidí dvě minima za oběh a myslí si, že je to jeden cyklus. LCs_analysis to kontroluje automaticky (kap. 8.4), ale vždy se podívejte na fázový diagram s dvojnásobnou periodou.

## Z.8 Efemerida, minimum a O−C

**Okamžik minima** (T<sub>min</sub>) je čas, kdy je hvězda v zákrytu nejslabší. Měří se s přesností na minuty až sekundy.

**Efemerida** je „jízdní řád“ dvojhvězdy – vzorec, který předpovídá, kdy nastane minimum:

> T(E) = T0 + P · E

T0 je čas jednoho zvoleného minima, P perioda, E číslo cyklu. Když je T0 = 2459147.66 a P = 2.78 d, minimum o 10 cyklů později nastane v 2459147.66 + 27.8 = 2459175.46.

**O−C** (čti „O mínus C“, *Observed minus Calculated*) je rozdíl mezi **pozorovaným** časem minima a časem **vypočteným** z efemeridy. Udává se v minutách. Když je O−C = +3 min, minimum přišlo o 3 minuty později, než říká jízdní řád.

**Diagram O−C** je graf O−C v závislosti na čísle cyklu nebo čase. Je to nejcitlivější detektor změn v soustavě:

- body leží na vodorovné čáře kolem nuly → efemerida je správná, nic se neděje;
- body leží na šikmé přímce → perioda v efemeridě je trochu špatně;
- body tvoří oblouk (parabolu) → perioda se postupně mění (hvězdy si předávají hmotu);
- body tvoří vlnu → soustava má pravděpodobně **třetí těleso**: dvojhvězda obíhá kolem něj a světlo k nám jednou letí déle, jindy kratší dobu (**LTTE** – efekt doby šíření světla);
- primární a sekundární minima se pohybují proti sobě → **stáčení přímky apsid** – protáhlá dráha se pomalu otáčí v prostoru.

Proto je měření okamžiků minim tak cenné: z minut posunu se dá zjistit, že kolem dvojhvězdy obíhá neviditelná třetí hvězda.

## Z.9 Periodogram – jak program hledá periodu

Periodu neznámé hvězdy nelze „vidět“ v datech, zvlášť když jsou v nich mezery. **Periodogram** to řeší hrubou silou: zkusí tisíce period a pro každou spočítá, jak dobře data poskládaná s touto periodou dávají hladkou křivku. Výsledkem je graf „kvalita“ podle frekvence – **vrchol (pík)** ukazuje nejpravděpodobnější periodu.

Různé metody (GLS, PDM, BLS…) měří „kvalitu“ různě – jedna předpokládá sinusovku, jiná nepředpokládá nic, jiná hledá krátké poklesy. Proto někdy dávají různé odpovědi a program je porovnává (Robustní analýza, kap. 8).

**Alias** je falešný vrchol, který vznikne z rozvrhu pozorování, ne z hvězdy. Typický příklad: ze Země pozorujete jen v noci, tedy s „rytmem“ 1 den. V periodogramu pak vedle skutečné frekvence f vyskočí falešné vrcholy na f + 1 a f − 1 c/d. Proto se kontroluje **spektrální okno** – periodogram samotného rozvrhu pozorování (kap. 6.4).

## Z.10 Model, fit a rezidua

**Model** je matematický popis tvaru křivky – například součet sinusovek, nebo tvar zákrytu s parametry „hloubka“, „šířka“ a „čas minima“.

**Fit** (proložení) znamená najít takové hodnoty parametrů, aby model co nejlépe seděl na data. Program používá metodu **nejmenších čtverců**: hledá parametry, pro které je součet čtverců odchylek bodů od modelu nejmenší (s vahami podle chyb σ). Výsledkem fitu jsou hodnoty parametrů a jejich chyby.

**Rezidua** jsou to, co zbude, když od dat odečtete model: data − model. Jsou nesmírně užitečná:

- když model sedí, rezidua jsou jen náhodný šum kolem nuly;
- když v reziduích zůstane vlna nebo pokles, model něco nevysvětlil – třeba druhou periodu, skvrny nebo pulzace.

**Harmonické** jsou sinusovky s dvojnásobnou, trojnásobnou… frekvencí. Součtem několika harmonických lze popsat jakýkoli opakující se tvar (Fourierova řada). Ostré zákryty jich potřebují hodně, hladké křivky málo.

## Z.11 Šum, odlehlé body, trend

- **Šum** jsou náhodné odchylky měření (atmosféra, elektronika, počet fotonů). **Bílý šum** je nezávislý bod od bodu – průměrováním mizí. **Červený šum** jsou pomalé, souvislé odchylky (oblačnost, skvrny, pomalé chyby přístroje) – sousední body se odchylují stejným směrem a průměrováním nezmizí. Červený šum je zrádný: výsledky pak vypadají přesnější, než jsou. Program ho měří faktorem **β** (β = 1 bílý šum, β = 2 znamená, že skutečné chyby jsou 2× větší).
- **Odlehlý bod** (outlier) je měření zjevně mimo ostatní – kosmické záření, letadlo, mrak. Program ho nemaže, jen **deaktivuje** (nepoužije ve výpočtu, ale můžete ho vrátit).
- **Trend** je pomalá změna jasnosti, která nepochází od hvězdy – například když hvězda během noci klesá k obzoru a prochází víc atmosférou (**extinkce**). Trend se odstraňuje proložením přímky nebo paraboly a jejím odečtením.
- **Binování** je zprůměrování několika sousedních bodů do jednoho. Sníží šum a zrychlí výpočty, ale rozmaže rychlé změny.
- **Nulový bod** je „hladina“ měření. Různé noci, přístroje nebo sektory TESS mají různou hladinu, a proto se musí **zarovnat** (normalizovat), aby na sebe navazovaly.

## Z.12 Statistika výsledků jednoduše

Program často rozhoduje, který ze dvou výsledků je lepší. Používá k tomu tyto nástroje:

- **BIC** (Bayesovské informační kritérium) – číslo, které hodnotí model: odměňuje, jak dobře sedí na data, a **trestá** za každý parametr navíc. Model se složitějším popisem vždycky sedí o kousek lépe – BIC říká, jestli to zlepšení stojí za to. **Menší BIC = lepší model.** Rozdíl ΔBIC > 10 je přesvědčivý.
- **Přefitování** – model s příliš mnoha parametry „kopíruje“ i šum. Na datech vypadá skvěle, ale nové pozorování nepředpoví.
- **Křížová validace** (CV) – obrana proti přefitování: program schová část dat, nafituje model na zbytek a zkontroluje, jak dobře předpoví schovanou část. Kdo dobře předpovídá, ten opravdu popisuje hvězdu.
- **S/N** (signál/šum) – kolikrát je signál větší než šum kolem něj. S/N ≥ 4 se považuje za skutečný signál.
- **FAP** (pravděpodobnost falešného poplachu) – jak pravděpodobné je, že by tak velký vrchol vznikl jen z náhodného šumu. FAP 0.001 = jedna šance z tisíce. Malá FAP ale neznamená, že je perioda správná – i alias má malou FAP.
- **Bootstrap** – způsob, jak odhadnout chybu: program stokrát náhodně „přemíchá“ data, pokaždé spočítá výsledek a podívá se, jak moc se výsledky liší.
- **Medián** – prostřední hodnota seřazených čísel. Na rozdíl od průměru ho jeden odlehlý bod nezkazí. **MAD** je obdobně odolná míra rozptylu.

## Z.13 Odkud se berou data

- **Vlastní pozorování** – CCD kamera a dalekohled; fotometrický program (např. VYVAR) z každého snímku změří jasnost proměnné vůči **srovnávací hvězdě** a zapíše soubor „čas, jasnost, chyba“. Jedna noc = několik hodin, typicky jedno minimum.
- **TESS** – družice NASA, snímá každou oblast oblohy asi 27 dní (**sektor**) s kadencí 20 s až 30 min. Výborná pro časy minim, ale jen několik týdnů najednou. Pixel je velký (21″), takže do měření může přispívat i sousední hvězda (**kontaminace**).
- **Kepler** – družice, která 4 roky nepřetržitě sledovala jedno pole v Labuti a Lyře.
- **Pozemní přehlídky** (ZTF, ASAS‑SN, ATLAS, SuperWASP…) – měří celou oblohu, ale jen jednou za noc nebo méně. Mají dlouhou časovou základnu (roky), ale málo bodů v jednom zákrytu.
- **Kadence** je interval mezi měřeními (TESS 2 min = měření každé 2 minuty).
- **Katalogy** (VSX, GCVS, SIMBAD, Gaia) – databáze, kde najdete typ proměnné, katalogovou periodu a souřadnice. **O−C Gate a VarAstro** jsou databáze okamžiků minim od pozorovatelů z celého světa.

## Z.14 Co program dělá a v jakém pořadí

Celou analýzu zákrytové dvojhvězdy lze shrnout do šesti otázek. Každou řeší jedna karta programu:

1. **Která hvězda to je?** – karta Hvězda: souřadnice, typ, katalogová perioda (kap. 4).
2. **Jsou data v pořádku?** – karta Data: čas, chyby, trend, odlehlé body (kap. 5).
3. **Jaká je perioda?** – Robustní analýza a Periodogram (kap. 6, 8).
4. **Sedí perioda?** – Fázový diagram (kap. 7).
5. **Kdy přesně nastala minima?** – Model zákrytů, Minima z nocí (kap. 10, 11.3).
6. **Mění se něco v soustavě?** – O−C (kap. 11).

Konkrétní postup s obrázky ukazuje následující kapitola **Krok za krokem: první hvězda**.
