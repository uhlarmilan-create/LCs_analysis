# LCs_analysis – Příručka uživatele (Handbook)

Verze programu 1.0.0-beta · prosinec 2026 · česká verze. Vzorce jsou v LaTeXu mezi `$…$` / `$$…$$` (zobrazí je např. Typora, Obsidian, VS Code, GitHub).


# 1. Úvod

**LCs_analysis** je desktopový program pro analýzu světelných křivek proměnných hvězd. Načte vaše vlastní měření i data z přehlídek (TESS, Kepler, ZTF, ASAS-SN, Gaia, SuperWASP, Pan-STARRS, ATLAS), najde periodu, sestaví fázový diagram, nafituje fyzikálně motivovaný model zákrytové dvojhvězdy, změří časy minim s realistickou chybou, sestaví diagram O−C a rozloží složitou křivku na složky (dvě zákrytové dvojhvězdy, pulzace, trend).

Příručka je psaná pro dva typy čtenářů:

- **pozorovatel‑amatér** najde u každé karty obrázek okna s reálnými daty, popis **každého tlačítka, pole a zaškrtávacího políčka** a doporučený postup;
- **profesionál** najde u každé metody matematickou formulaci, předpoklady, odkazy na literaturu a ukázky na hvězdách, na kterých byl program ověřován.

## 1.1 Zásady programu

1. **Data se nikdy nemažou potichu.** Body se jen *deaktivují* (zůstávají šedé), každá úprava jde vrátit (Ctrl+Z) a historie úprav je vidět (Ctrl+H).
2. **Výsledek má vždy chybu** a ta chyba má být realistická, ne jen formální. Proto program používá bootstrap, korekci na červený šum (faktor β) a kalibraci na umělých datech.
3. **Více metod, jedno rozhodnutí.** Periodu hledá několika nezávislými metodami a mezi kandidáty rozhoduje křížová validace a informační kritérium BIC.
4. **Fyzikální modely místo desítek harmonických.** Zákrytová dvojhvězda se popisuje modelem minim (Mikulášek 2015), O−C modelem světelného času nebo stáčení apsid.
5. **Čas je vždy BJD_TDB**, pokud nezvolíte jinak; převody jsou automatické.

## 1.2 Instalace a spuštění

Program je napsaný v Pythonu (PySide6 + pyqtgraph). Potřebné balíčky jsou v souboru `requirements.txt`:

```
pip install -r requirements.txt
python main.py
```

| Složka / soubor | Obsah |
|---|---|
| `main.py` | spouštěcí soubor |
| `lca/core/` | výpočty (metody period, modely, O−C, rozklad, přehlídky) |
| `lca/gui/` | okna a karty |
| `tests/` | automatické testy (146 testů) |
| `docs/` | tato příručka |
| `~/.lca_cache/` | mezipaměť stažených dat z přehlídek (lze smazat) |

Nastavení (jazyk, počet jader CPU, poslední složky, token ATLAS, poloha pozorovatele) si program pamatuje sám mezi spuštěními.

## 1.3 Doporučený pracovní postup

| Krok | Karta | Co uděláte | Kapitola |
|---|---|---|---|
| 1 | Hvězda | najdete hvězdu v katalozích, stáhnete data z přehlídek | 4 |
| 2 | Data | prohlédnete měření, odstraníte trend a odlehlé body, sjednotíte sady | 5 |
| 3 | Robustní analýza (F6) | najdete periodu několika metodami najednou | 8 |
| 4 | Fázový diagram | zkontrolujete periodu, zvolíte model křivky | 7 |
| 5 | Model zákrytů (F7) | nafitujete model dvojhvězdy, změříte časy minim | 10 |
| 6 | O−C (F8) | sestavíte diagram O−C, nafitujete změnu periody, LTTE nebo apsidy | 11 |
| 7 | Rozklad (F9) | u složitých systémů rozložíte křivku na složky | 12 |
| 8 | Soubor → Report (Ctrl+R) | uložíte výsledky | 14 |

Kroky 3–6 udělá najednou tlačítko **⚡ Spustit automaticky** na kartě Přehled (kapitola 3).

**Začínáte s proměnnými hvězdami?** Přečtěte si nejdřív kapitolu **Z. Základy pro začátečníky** (pojmy jako fáze, perioda, minimum, O−C, magnituda, BJD vysvětlené jednoduchými slovy) a pak projděte kapitolu **K. Krok za krokem: první hvězda** – kompletní analýzu jedné dvojhvězdy klik po kliku. Zelené rámečky **Jednoduše řečeno** v dalších kapitolách shrnují matematické části bez vzorců.

Pro pozorování jedné noci ze Země (výstup fotometrického programu, např. VYVAR) je zkratka karta **Pole / noc** (kapitola 13): zpracuje všechny hvězdy ze složky najednou.

## 1.4 Klávesové zkratky

| Zkratka | Akce |
|---|---|
| <kbd>Ctrl+N</kbd> / <kbd>Ctrl+O</kbd> / <kbd>Ctrl+S</kbd> | nový / otevřít / uložit projekt |
| <kbd>Ctrl+I</kbd> | importovat data ze souboru |
| <kbd>Ctrl+F</kbd> | vyhledat hvězdu v katalozích |
| <kbd>Ctrl+K</kbd> (nebo <kbd>Ctrl+Shift+P</kbd>) | paleta příkazů |
| <kbd>Ctrl+Z</kbd> / <kbd>Ctrl+Y</kbd> (<kbd>Ctrl+Shift+Z</kbd>) | zpět / znovu |
| <kbd>Ctrl+H</kbd> | panel Historie úprav |
| <kbd>Ctrl+Shift+I</kbd> | panel Inspektor bodu |
| <kbd>Ctrl+R</kbd> | HTML report hvězdy |
| <kbd>F5</kbd> | periodogram zvolenou metodou |
| <kbd>F6</kbd> | robustní analýza periody |
| <kbd>F7</kbd> | fit modelu zákrytů |
| <kbd>F8</kbd> | fit O−C |
| <kbd>F9</kbd> | rozklad křivky |
| <kbd>Ctrl+Q</kbd> | konec |

## 1.5 Konvence v příručce

- **Tučně** jsou názvy tlačítek, polí a karet tak, jak je vidíte v programu.
- Tabulky „Ovládací prvky“ mají sloupce *Prvek* (popisek v programu), *Výchozí* (hodnota po spuštění) a *Co dělá*.
- Frekvence se udává v cyklech za den (c/d), perioda ve dnech (d), časy minim v BJD_TDB, O−C v minutách.
- Všechny obrázky jsou skutečná okna programu verze 0.19 s reálnými daty (TESS, VYVAR).

- Fialové rámečky **Proč a kdy** u každé karty a funkce vysvětlují, *k čemu* funkce slouží, *kdy* ji použít, *proč* program dělá výpočet právě takto a ne jinak a kdy je lepší sáhnout po jiné funkci.



# Z. Základy pro začátečníky

Tato kapitola je pro vás, pokud s proměnnými hvězdami začínáte. Vysvětluje jednoduchými slovy všechny pojmy, které program a další kapitoly používají – bez vzorců, s příklady. Zkušený pozorovatel ji může přeskočit. Když v příručce narazíte na neznámé slovo, najdete ho tady nebo ve Slovníku (kap. 16.1).

## Z.1 Proměnná hvězda a světelná křivka

**Proměnná hvězda** je hvězda, jejíž jasnost se v čase mění. Příčiny jsou různé:

- **zákrytová dvojhvězda** – dvě hvězdy obíhají kolem sebe a z našeho pohledu se pravidelně zakrývají. Když jedna hvězda zakryje část druhé, přichází k nám méně světla a hvězda zeslábne. Samy hvězdy se nemění, jen geometrie;
- **pulzující hvězda** – hvězda se rytmicky nafukuje a smršťuje a mění se její teplota (δ Scuti, RR Lyrae, cefeidy);
- **rotující hvězda se skvrnami** – tmavé skvrny na povrchu se otáčením hvězdy střídavě ukazují a schovávají.

**Světelná křivka** je graf jasnosti v závislosti na čase. Vodorovná osa je čas, svislá jasnost. Každé měření (jeden snímek, jedna expozice) je v grafu jeden **bod**. Světelná křivka je základní „surovina“ všeho, co program dělá.

<figure><img src="handbook_img/A03_data_xycet.png"><figcaption>Obr. Z.1 – Světelná křivka zákrytové dvojhvězdy XY Cet z družice TESS. Každá tečka je jedno měření. Hluboké poklesy jsou zákryty – okamžiky, kdy jedna hvězda zakrývá druhou.</figcaption></figure>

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

<figure><img src="handbook_img/A08_faze_fourier.png"><figcaption>Obr. Z.2 – Fázový diagram XY Cet se správnou periodou 2.7807 d: všechna měření z 27 dní leží na jedné křivce. Hluboké minimum ve fázi 0 je primární, mělčí ve fázi 0.5 sekundární.</figcaption></figure>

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


# K. Krok za krokem: první hvězda

Tato kapitola vás provede celou analýzou zákrytové dvojhvězdy od prázdného programu až po hotové okamžiky minim. Nepotřebujete vlastní data – použijeme volně dostupná měření družice TESS. Každý krok říká **co udělat**, **co uvidíte** a **jak výsledek poznat jako správný**. Na konci je stejný postup pro vaši vlastní noc z dalekohledu.

Hvězda: **XY Cet** – zákrytová dvojhvězda typu Algol (EA) v souhvězdí Velryby s periodou 2.78 d. Je vhodná pro začátek: má hluboká, dobře viditelná minima.

## K.1 Spuštění a nový projekt

1. Spusťte program (kap. 1.2). Otevře se karta **Přehled**.
2. Pokud je otevřený jiný projekt, zvolte **Soubor → Nový projekt** (Ctrl+N).

Co uvidíte: prázdný Přehled s doporučením „Načtěte data“. Projekt je „složka“, do které se ukládají data i všechny výsledky jedné hvězdy.

## K.2 Najít hvězdu v katalozích

1. Přejděte na kartu **Hvězda**.
2. Do pole **Název** napište `XY Cet`.
3. Klikněte **Vyhledat v katalozích** (potřebujete internet).

Co uvidíte: v tabulce **Údaje z katalogů** typ proměnnosti EA, periodu 2.7807 d z VSX, souřadnice a další údaje (obr. 4.1). Program si zapamatoval souřadnice – bez nich by nešlo stáhnout data ani přepočítat čas.

**Jak poznat, že je to správně:** typ a perioda odpovídají tomu, co o hvězdě víte; souřadnice jsou vyplněné v panelu Hvězda vlevo.

## K.3 Stáhnout data z TESS

1. Na stejné kartě klikněte **Najít sektory TESS**. Za chvíli se objeví seznam dostupných měření (obr. 4.2).
2. Nechte zaškrtnuté **Jen kvalitní body (QUALITY = 0)**.
3. Pro první pokus stačí jeden sektor: zaškrtněte jen **sektor 31, TESS‑SPOC**. (Později můžete kliknout **Vybrat nejlepší pro každý sektor** a stáhnout všechny.)
4. Klikněte **Stáhnout vybrané sektory**.

Co uvidíte: vlevo v panelu **Sady pozorování** nový řádek „XY Cet TESS s31 TESS‑SPOC 600s“ s 3243 body. Na kartě **Data** světelnou křivku s pravidelnými hlubokými poklesy (obr. Z.1) – to jsou zákryty.

**Jak poznat, že je to správně:** poklesy jsou zhruba pravidelné, střídají se hlubší a mělčí. Uprostřed sektoru je mezera (družice posílá data na Zem) – to je normální.

## K.4 Prohlédnout data

Na kartě **Data**:

1. Kolečkem myši přibližte jeden zákryt. Body mají být souvislé a bez velkých skoků.
2. Zapněte **Chyby** – uvidíte velikost chyby každého bodu.
3. U dat z TESS nic dalšího dělat nemusíte: čas je už v BJD<sub>TDB</sub> a hladina je sjednocená.

U vlastních pozemních dat byste teď zkontrolovali časový systém, odstranili trend (extinkci) a odlehlé body (kap. 5).

## K.5 Najít periodu

1. Stiskněte **F6** (nebo karta **Robustní analýza** → **Spustit robustní analýzu**). Výpočet trvá desítky sekund.
2. Podívejte se na tabulku **Kandidáti** a do okna **Zdůvodnění a varování** (obr. 8.1).

Co uvidíte: několik metod našlo periodu kolem 1.39 d, ale program zvolil **2.7805 d** a v zdůvodnění píše proč: katalogový typ EA a tvar křivky. 1.39 d je **polovina** skutečné periody – nejčastější past u zákrytových dvojhvězd (kap. Z.7).

3. Klikněte **Použít periodu**.

**Jak poznat, že je to správně:** ve třech malých grafech dole má prostřední (P) dvě různě hluboká minima, levý (P/2) má „rozdvojené“ dno, pravý (2P) má čtyři minima.

## K.6 Zkontrolovat fázový diagram

1. Přejděte na kartu **Fázový diagram**.
2. Klikněte **T0 = minimum světla** – hlavní minimum se posune do fáze 0.
3. Zapněte **Dva cykly**, aby bylo minimum vidět celé.

Co uvidíte: všechna měření leží na jedné ostré křivce s hlubokým minimem ve fázi 0 a mělčím ve fázi 0.5 (obr. 7.1).

4. Pro kontrolu klikněte **P ÷ 2**: minima se překryjí a dno se „rozdvojí“ (obr. 7.2). Klikněte **P × 2** a vraťte se.

**Jak poznat, že je to správně:** křivka je ostrá, sekundární minimum je kolem fáze 0.5 (kruhová dráha). Rozmazaná křivka = špatná perioda.

## K.7 Nafitovat model zákrytů a změřit minima

1. Přejděte na kartu **Model zákrytů**.
2. Nechte výchozí nastavení (profil Mikulášek, 2 členy cos, 1 člen sin, všechna zaškrtávátka podle obrázku) a klikněte **Fitovat model** (F7).
3. Klikněte **Časy minim z modelu**.

<figure><img src="handbook_img/A13_model_zakrytu.png"><figcaption>Obr. K.1 – Karta Model zákrytů pro XY Cet po nafitování: vlevo nastavení, uprostřed data s modelem (bílá čára), rezidua a O−C jednotlivých minim, vpravo parametry modelu a tabulka minim.</figcaption></figure>

Co uvidíte:

- v okně **Parametry modelu**: periodu 2.78059 ± 0.00006 d, hloubky minim 0.65 a 0.55 mag, fázi sekundárního minima 0.4999 (tedy kruhová dráha), trvání zákrytu asi 6 hodin;
- v tabulce **Minima** 17 okamžiků minim s chybami (sloupec σ) a O−C v minutách.

**Jak to číst:** chyby minim jsou desetiny minuty – tak přesně TESS čas minima změří. Jedno minimum (E = 3) má O−C −7.7 min a jen 29 bodů: leží na okraji dat a je méně spolehlivé. Na kartě O−C se automaticky vyřadí.

4. Klikněte **Použít P, T0 a model ve fáz. diagramu** – fázový diagram teď používá přesnější periodu z modelu.

## K.8 Sestavit diagram O−C

1. Přejděte na kartu **O−C**.
2. Klikněte **Převzít z fázového diagramu** (nastaví efemeridu T0 a P).
3. Klikněte **Přidat z modelu zákrytů** – do tabulky se vloží 17 minim.
4. Klikněte **Porovnat modely (BIC)**.

Co uvidíte: body O−C leží kolem nuly, s jedním šedým (automaticky vyřazeným) bodem. Program vybere **lineární efemeridu** – z jednoho sektoru (27 dní) se změna periody ani třetí těleso zjistit nedá (kap. 11.10).

**Co dál:** stáhněte další sektory TESS (K.3), přidejte starší minima z O−C Gate (**Importovat ze souboru…**) nebo vlastní pozorování. Teprve s minimy z několika let ukáže O−C, zda se v soustavě něco děje – příklad s apsidami Y Cyg je na obr. 11.1.

## K.9 Uložit a zdokumentovat

1. **Soubor → Uložit projekt** (Ctrl+S) – uloží vše, příště pokračujete tam, kde jste skončili.
2. **Soubor → Report hvězdy (HTML)** (Ctrl+R) – jeden soubor se všemi grafy a čísly, který můžete poslat kolegovi nebo vytisknout do PDF.
3. Na kartě O−C **Exportovat O−C…** – tabulka minim pro databázi (O−C Gate, VarAstro).

<div class="ex"><b>Zkratka:</b> kroky K.5 až K.8 udělá najednou tlačítko <b>⚡ Spustit automaticky</b> na kartě Přehled (kap. 3.2). Pro začátek ale doporučujeme projít je ručně – pochopíte, co program dělá, a poznáte, kdy automatickému výsledku nevěřit.</div>

<figure><img src="handbook_img/A17_prehled_xycet.png"><figcaption>Obr. K.2 – Přehled po krocích K.2–K.6: karty Hvězda, Data, Periodogram a Fázový diagram jsou „hotovo“, doporučený další krok je nafitovat model zákrytů.</figcaption></figure>

## K.10 Vaše vlastní noc z dalekohledu

Pozorovali jste minimum dvojhvězdy a fotometrický program (např. VYVAR) vám dal textový soubor s časem, magnitudou a chybou. Postup:

1. **Soubor → Nový projekt**, na kartě **Hvězda** vyhledejte hvězdu (kvůli souřadnicím a efemeridě).
2. **Soubor → Importovat data…** a vyberte soubor. V dialogu (obr. 5.2) zkontrolujte hlavně **Časový systém** – musí odpovídat tomu, co zapsal váš program (VYVAR: BJD<sub>TDB</sub>, program ho pozná sám). Dole v **Načtené hodnoty** zkontrolujte, že čas, jasnost a chyba jsou ve správných sloupcích.
3. Na kartě **Data** si prohlédněte noc. Odlehlé body (mrak, letadlo) označte tažením s klávesou Shift – deaktivují se.
4. Na kartě **Hvězda** klikněte **Použít periodu a epochu z VSX/GCVS** (nebo zadejte efemeridu ručně na kartě O−C do polí T0 a P). Pak na kartě **O−C** klikněte **Převzít z fázového diagramu** a **Minima z nocí…**.
5. V dialogu uvidíte nalezené minimum, jeho čas, chybu v minutách a stav (obr. 11.2). Stav **úplné** = minimum má obě větve a metody se shodují. **Neúplné** (jen jedna větev, okraj noci) do O−C nepatří – změřený čas by byl posunutý.
6. Klikněte **Přidat všechna spolehlivá do O−C** a výsledek exportujte.

<figure><img src="handbook_img/C04_minima_noc.png" style="max-width:820px"><figcaption>Obr. K.3 – Dialog Minima z nocí pro BO CVn (noc 23./24. 4. 2026): jedno úplné minimum s chybou 0.4 min, změřené pěti metodami.</figcaption></figure>

Když pozorujete celé pole hvězd najednou, použijte místo toho kartu **Pole / noc** (kap. 13): zpracuje všechny soubory ze složky jedním kliknutím.

## K.11 Nejčastější chyby začátečníků

| Problém | Příčina | Řešení |
|---|---|---|
| Fázový diagram je rozmazaný | špatná perioda | Robustní analýza (F6), zkuste P × 2 a P ÷ 2 |
| Obě minima se ve fázi překrývají, dno je „dvojité“ | perioda je poloviční | **P × 2** |
| O−C má roční vlnu nebo skok mezi sadami | míchání časových systémů (JD a BJD) | při importu nastavte správný **Časový systém**, převeďte na BJD<sub>TDB</sub> (kap. 5.3) |
| Sady na sebe ve fázi nenavazují | různé nulové body | **Normalizovat / zarovnat sady…** (kap. 5.7) |
| O−C vůči katalogu je desítky minut | stará katalogová efemerida | spočítejte vlastní efemeridu z dat (kap. 11) |
| Minimum z noci má velkou chybu nebo je „pochybné“ | neúplné minimum, trend v noci | pozorujte celé minimum i kus před a po něm; zkontrolujte srovnávací hvězdu |
| Fit modelu dává zápornou hloubku | excentrická dráha s pevnou fází 0.5 | zapněte **Volná fáze sek. minima** |
| Výpočet trvá dlouho | desítky tisíc bodů | **Binování…** na 5–10 min (kap. 5.6) |


# 2. Okno programu a společné ovládání

<figure><img src="handbook_img/A08_faze_fourier.png"><figcaption>Obr. 2.1 – Hlavní okno: vlevo panel <b>Sady pozorování</b>, nahoře nabídka a řada karet, uprostřed aktivní karta (zde Fázový diagram hvězdy XY Cet z TESS, sektor 31).</figcaption></figure>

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

<figure><img src="handbook_img/D02_vlastnosti.png" style="max-width:420px"><figcaption>Obr. 2.2 – Vlastnosti sady.</figcaption></figure>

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

<figure><img src="handbook_img/B10_historie.png"><figcaption>Obr. 2.3 – Panel Historie úprav (vpravo) s porovnáním: šedé body = stav před odstraněním trendu, barevné = po něm. Tabulka pod časovou osou ukazuje změnu rozptylu.</figcaption></figure>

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

<figure><img src="handbook_img/B11_inspektor.png"><figcaption>Obr. 2.4 – Inspektor bodu po kliknutí na bod v minimu Y Cyg.</figcaption></figure>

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

<figure><img src="handbook_img/B12_paleta.png" style="max-width:640px"><figcaption>Obr. 2.5 – Paleta příkazů po napsání „minima“.</figcaption></figure>

Napište část názvu příkazu, bez diakritiky, česky nebo anglicky („minima“, „vsx“, „report“, „detrend“). Paleta prohledá všechny položky nabídky, karty i tlačítka (přes 160 příkazů), seřadí je podle shody a naposledy použité dá nahoru. Šipky ↑↓ vybírají, **Enter** spustí, **Esc** zavře. Řádek dole ukazuje počet nalezených příkazů.

## 2.7 Návody na kartách

Je‑li zapnuto Zobrazení → **Zobrazovat návody na kartách**, má každá karta nahoře modrý pruh s jednou větou, k čemu karta slouží. Tlačítko **Co zde mohu dělat** rozbalí seznam výpočtů a typický postup; **Skrýt** pruh zavře.


# 3. Karta Přehled

Karta Přehled je „rozcestník“ projektu: ukazuje, co už je hotové, doporučí další krok a umí provést celou standardní analýzu zákrytové dvojhvězdy jedním tlačítkem.

<figure><img src="handbook_img/B01_prehled_auto.png"><figcaption>Obr. 3.1 – Přehled po automatickém postupu pro Y Cyg (5 sektorů TESS): souhrn periody, modelu zákrytů, počtu minim a nejlepšího modelu O−C.</figcaption></figure>

## 3.1 Části karty

| Prvek | Co dělá |
|---|---|
| Nadpis a podtitul | Jméno hvězdy; typ proměnnosti z katalogu, katalogová perioda, aktuální perioda, počet sad a aktivních bodů. |
| **Doporučený další krok** + **Přejít** | Podle stavu projektu navrhne, co udělat dál (načíst data → najít periodu → model → minima → O−C) a tlačítko otevře příslušnou kartu. |
| **hledat periodu znovu** | Nezaškrtnuto: automatický postup použije už nastavenou periodu (rychlejší, když jste ji ověřili). Zaškrtnuto: perioda se vždy hledá znovu robustní analýzou. Bez nastavené periody se hledá vždy. |
| **⚡ Spustit automaticky** | Spustí řetězec perioda → model zákrytů → časy minim → porovnání modelů O−C (viz 3.2). Průběh a souhrn se vypisují pod tlačítkem. |
| **Postup práce** (7 karet) | Hvězda a přehlídky, Data, Periodogram, Fázový diagram, Model zákrytů, O−C, Rozklad. Každá karta ukazuje stav („zatím ne“, „čeká na periodu“, „hotovo“, počet minim…) a tlačítko **Otevřít**. |
| **Co všechno program umí** | Stručný seznam všech výpočtů programu. |

## 3.2 Automatický postup

Tlačítko **⚡ Spustit automaticky** provede tři kroky, které by jinak znamenaly asi dvacet kliknutí:

1. **Perioda** – robustní analýza (kap. 8) se všemi zaškrtnutými metodami; vybere se kandidát s nejlepší křížovou validací a použije se ve fázovém diagramu.
2. **Model zákrytů** – je‑li hvězda podle katalogu nebo podle tvaru křivky zákrytová, nafituje se model Mikulášek (kap. 10) a změří se časy všech dobře pokrytých minim. Pokud křivka zákrytová není, postup skončí ve fázovém diagramu.
3. **O−C** – efemerida se převezme z fázového diagramu, minima se vloží do tabulky O−C, porovnají se modely (lineární, kvadratický, LTTE, apsidy) podle BIC, vyřadí se odlehlá minima a provede se test stability (kap. 11).

Souhrn na konci obsahuje periodu s chybou, hloubky minim, fázi sekundárního minima a e·cos ω, počet minim, nejlepší model O−C s parametry, počet vyřazených minim a výsledek testu stability.

<div class="ex"><b>Příklad – Y Cyg.</b> 5 sektorů TESS binovaných po 10 min, automatický postup trvá asi 100 s. Výsledek: perioda 2.9963 d, excentrická dráha (φ<sub>II</sub> ≠ 0.5), nejlepší model O−C = stáčení apsid s U = 46.2 ± 2.2 let a e = 0.142 ± 0.006 (70 minim, 10 odlehlých vyřazeno automaticky), stabilní vůči vynechání kteréhokoli sektoru (z<sub>max</sub> = 2.5). Literatura (Harmanec a kol. 2014): U = 47.8 let, e = 0.14508.</div>

<div class="warn">Automatický postup je dobrý start, ne konečný výsledek. Vždy zkontrolujte fázový diagram, tabulku minim a graf O−C, zejména u hvězd s neúplným pokrytím nebo skvrnami.</div>

<div class="why">

**Proč a kdy – automatický postup**

- **Proč existuje:** standardní analýza zákrytové dvojhvězdy má pevné pořadí – bez periody nejde model, bez modelu nejsou přesné časy minim, bez minim není O−C. Ručně je to asi 20 kroků, ve kterých se snadno udělá chyba (např. se zapomene zkontrolovat P vs 2P). Tlačítko je udělá ve správném pořadí a se stejnými pravidly pokaždé, takže výsledky různých hvězd jsou srovnatelné.
- **Kdy ho použít:** nová zákrytová hvězda s daty z družice (TESS, Kepler) nebo s dlouhou řadou z přehlídek – jako první rychlý výsledek a kontrola, jestli má smysl jít do hloubky.
- **Kdy ne:** jedna pozemní noc (použijte **Minima z nocí**, kap. 11.3, nebo kartu **Pole / noc**); pulzující hvězda bez zákrytů (karta **Frekvence**); soustava 2+2 nebo dvojhvězda s pulzacemi (karta **Rozklad**) – automatický postup počítá s jednou dvojhvězdou.
- **„hledat periodu znovu“:** zaškrtněte po přidání nových dat (nový sektor může periodu zpřesnit nebo odhalit alias). Nechte vypnuté, když jste periodu ověřili ručně – jinak by ji automatický postup přepsal svým kandidátem.

</div>

## 3.3 Který nástroj kdy

Program často nabízí pro podobný úkol víc cest. Tabulka říká, kterou zvolit a proč.

| Co chcete | Použijte | Proč právě toto |
|---|---|---|
| najít periodu neznámé hvězdy | **Robustní analýza** (F6) | Jeden periodogram ukáže nejvyšší pík, ale u dvojhvězd je to často P/2 a u pozemních dat alias. Robustní analýza spustí víc metod, přidá P/2 a 2P a rozhodne křížovou validací. |
| vyzkoušet konkrétní metodu, ověřit pík, spočítat FAP | **Periodogram** | Plná kontrola nad jednou metodou a jejími parametry, graf celého spektra, permutační test. |
| vizuálně ověřit periodu, doladit ji, zvolit tvar modelu | **Fázový diagram** | Oko pozná rozmazané minimum nebo rozdílná sudá a lichá minima rychleji než statistika. |
| přesné časy minim z TESS/Kepleru | **Model zákrytů → Časy minim z modelu** | Šablona využije celý profil zákrytu a stejný tvar pro všechna minima – chyba bývá výrazně menší než u jednotlivého minima měřeného KvW. |
| čas minima z jedné pozemní noci | **O−C → Minima z nocí…** | Z jedné noci nejde spolehlivě postavit model; dialog změří minimum 4–5 nezávislými metodami a dá realistickou chybu. |
| celé pole hvězd z jedné noci (VYVAR) | **Pole / noc** | Zpracuje desítky souborů najednou a během noci hlídá nové. |
| změna periody, třetí těleso, stáčení apsid | **O−C → Porovnat modely (BIC)** | Rozhodne statisticky, který fyzikální model data podporují, místo hádání podle oka. |
| víc pulzačních frekvencí bez zákrytů | **Frekvence** | Klasický prewhitening (Period04), rychlý a přehledný. |
| dvojhvězda s pulzacemi, 2+2, 2+1 | **Rozklad** | Zákryty popíše fyzikálním profilem místo desítek harmonických, které by „ukradly“ výkon pulzacím. |
| odeslat minima do databáze, předat data | **Export O−C**, **protokoly**, **CSV** | Každý formát pro jiného příjemce (kap. 14). |
| dynamika násobné soustavy | **SWINGERsim** | Analytické LTTE neumí precesi ani změnu sklonu; N‑body simulace ano. |



# 4. Karta Hvězda a přehlídky

Karta **Hvězda** spojuje identifikaci hvězdy v katalozích se stažením fotometrie z velkých přehlídek. Výsledkem jsou souřadnice (nutné pro převod času), typ proměnnosti, katalogová perioda a sady dat převedené do BJD<sub>TDB</sub>.

<div class="why">

**Proč a kdy – karta Hvězda**

Hvězdu vyhledejte **vždy jako první**, i když máte vlastní data. Program z katalogů potřebuje tři věci: **souřadnice** (bez nich nejde převod času na BJD<sub>TDB</sub> ani stažení dat z přehlídek), **typ proměnnosti** (rozhoduje mezi P a 2P, kap. 8.4, a o tom, zda se nabídne fit apsid) a **katalogovou periodu** (nezávislá kontrola vašeho výsledku).

</div>


<figure><img src="handbook_img/A01_hvezda_hledani.png"><figcaption>Obr. 4.1 – Karta Hvězda po vyhledání XY Cet: vlevo vyhledávání a přehlídky, vpravo tabulka „Údaje z katalogů“ (VSX, Gaia DR3, TIC) a odkazy na webové databáze.</figcaption></figure>

## 4.1 Vyhledání hvězdy

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Název** | prázdné | Označení hvězdy (`XY Cet`, `BO CVn`, `TIC 123456`, `KIC 8410637`). Uloží se do projektu a použije pro vyhledávání. |
| **nebo souřadnice** | prázdné | RA a Dec v šestinásobném tvaru (`02 59 33.5 +03 31 03`) nebo ve stupních (`44.8897 3.5176`). Má přednost před názvem, když jméno katalogy neznají. |
| **Vyhledat v katalozích** (Ctrl+F) | – | Paralelně se zeptá katalogů VSX, SIMBAD, GCVS, Gaia DR3 a TIC; výsledky vypíše do tabulky **Údaje z katalogů**, doplní souřadnice do panelu Hvězda a typ proměnnosti do projektu. Potřebuje internet. |
| **Údaje z katalogů** (tabulka) | – | Sloupce Katalog – Parametr – Hodnota. Typ proměnnosti, perioda, epocha, rozsah jasnosti, trvání zákrytu (% P), spektrum, Gaia klasifikace a její pravděpodobnost, TESS magnituda a kontaminace apertury (TIC). |
| **Použít periodu a epochu z VSX/GCVS** | – | Nastaví P a T0 z VSX (není‑li, z GCVS) do fázového diagramu. |
| **Použít periodu z Gaia DR3** | – | Nastaví periodu z Gaia. Gaia má řídká měření: u zákrytových dvojhvězd často uvádí P/2 nebo alias, vždy ověřte. |
| **Odkazy** | – | Otevřou hvězdu v prohlížeči: SIMBAD, VSX, AAVSO, O−C Gate (VarAstro), ADS, VizieR, Aladin, ESASky, MAST, ZTF/SNAD, ASAS‑SN. |
| **Stažené sady automaticky zarovnat (bez posunu v Y)** | zapnuto | Po stažení posune nové sady na nulový bod největší existující sady (podle společného modelu, je‑li známa perioda; jinak mediánem) – viz 5.6 Normalizace. |

| Katalog | Co dodá |
|---|---|
| VSX (AAVSO) | typ proměnnosti, perioda, epocha, rozsah, trvání zákrytu v % P |
| GCVS | totéž z Obecného katalogu proměnných hvězd |
| SIMBAD | souřadnice, typ objektu, spektrum |
| Gaia DR3 | příznak proměnnosti, klasifikace a její skóre, perioda EB / pulzací |
| TIC | TESS magnituda, kontaminace apertury okolními hvězdami |

<div class="warn">Katalogové efemeridy bývají staré. Příklad: efemerida BO CVn z VSX dává dnes O−C ≈ +42 min. Pro O−C vždy počítejte vlastní efemeridu z dat (kap. 11).</div>

<div class="why">

**Proč a kdy – vyhledání**

- **Název nebo souřadnice:** souřadnice zadejte, když jméno katalogy neznají (nová proměnná, označení z vašeho programu) nebo když je v okolí víc hvězd a chcete mít jistotu, že jde o tu správnou.
- **Proč víc katalogů najednou:** každý katalog má něco jiného – VSX nejlepší typ a efemeridu, Gaia nezávislou klasifikaci, TIC kontaminaci apertury TESS. Rozpory mezi nimi (jiný typ, poloviční perioda) jsou samy o sobě užitečná informace.
- **Použít periodu z VSX/GCVS:** jako *start* pro fázový diagram, když nechcete hledat periodu od nuly. Pro O−C a předpovědi ji nepoužívejte – katalogové efemeridy bývají desítky let staré (BO CVn: O−C +42 min).
- **Použít periodu z Gaia:** jen když jiný katalog periodu nemá. Gaia měří hvězdu řídce a nepravidelně, u zákrytových dvojhvězd často dává P/2.
- **Kontaminace z TIC:** vysvětlí, proč je hloubka zákrytu v TESS menší než ze Země a proč se v reziduích může objevit cizí perioda. Při kontaminaci > 10 % zvažte TESSCut s menší aperturou.
- **Automatické zarovnání stažených sad:** nechte zapnuté. Sektory a filtry mají jiný nulový bod; bez zarovnání by se křivky ve fázi nepřekrývaly a periodogram by viděl skoky mezi sadami jako signál.

</div>


## 4.2 TESS

<figure><img src="handbook_img/A02_hvezda_tess_seznam.png"><figcaption>Obr. 4.2 – Seznam produktů TESS pro XY Cet. Zaškrtnutý je jen sektor 31, TESS‑SPOC (600 s).</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Najít sektory TESS** | – | Vyhledá v archivu MAST všechny světelné křivky pro souřadnice hvězdy: SPOC (20 s, 120 s), TESS‑SPOC (z plných snímků FFI, 200–1800 s) a QLP. |
| **Jen kvalitní body (QUALITY = 0)** | zapnuto | Vynechá body s jakýmkoli příznakem kvality (TESS), u Keplera jen opravdu špatné body (viz 4.3). |
| tabulka **Stáhnout / Sektor / Zpracování / Kadence / Velikost** | – | Zaškrtnutím ve sloupci Stáhnout vyberete produkty ke stažení. |
| **Vybrat nejlepší pro každý sektor** | – | Pro každý sektor nechá zaškrtnutý jen jeden produkt v pořadí SPOC 120 s > TESS‑SPOC > QLP. |
| **Stáhnout vybrané sektory** | – | Stáhne soubory FITS (mezipaměť `~/.lca_cache`), každý sektor = samostatná sada. |

Tok PDCSAP (QLP: KSPSAP, od sektoru 56 DET_FLUX) se převede na magnitudu vztaženou k TESS magnitudě z TIC

$$
m_i = T_{\mathrm{mag}} - 2.5\,\log_{10}\!\left(\frac{F_i}{\operatorname{median}(F)}\right),\qquad
\sigma_{m,i} = \frac{2.5}{\ln 10}\,\frac{\sigma_{F,i}}{F_i}\approx 1.0857\,\frac{\sigma_{F,i}}{F_i}
$$

a čas BTJD na BJD<sub>TDB</sub> = BTJD + 2 457 000.

Co je dobré o TESS vědět:

- pixel má 21″, v apertuře bývají i sousední hvězdy (kontaminace z TIC). Hloubka zákrytu je pak menší a v reziduích se může objevit cizí perioda;
- orbita družice trvá ≈ 13.7 d; na jejích okrajích bývají rampy a rozptýlené světlo, které vytvoří falešné dlouhé periody (proto test koherence v Rozkladu, kap. 12).

<div class="why">

**Proč a kdy – TESS**

- **Které zpracování vybrat:** *SPOC 120 s (20 s)* je nejlepší – krátká kadence dává nejpřesnější časy minim a pipeline je nejlépe kalibrovaná. *TESS‑SPOC* (FFI, 200–1800 s) pro hvězdy, které neměly 2min kadenci. *QLP* až jako poslední – má vlastní detrending, který může potlačit dlouhé signály (rotace, dlouhé zákryty), a jiný nulový bod.
- **Proč „Vybrat nejlepší pro každý sektor“:** stejný sektor ve dvou zpracováních jsou **táž měření dvakrát**. Do O−C by se dostalo totéž minimum dvakrát, dostalo by dvojnásobnou váhu a chyby fitu by vyšly falešně malé.
- **Proč QUALITY = 0 zapnuto:** body s příznakem (rozptýlené světlo, momentum dump, kosmické záření) mají systematické chyby, které se tváří jako hvězda. Vypněte jen tehdy, když vám chybí body uprostřed důležitého minima a jste ochotni je zkontrolovat ručně.
- **Proč převod na magnitudu přes T<sub>mag</sub>:** aby měly různé sektory a zpracování přibližně stejnou hladinu a dalo se je kombinovat s pozemními daty v magnitudách.

</div>


## 4.3 Kepler

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Najít data Kepler** | – | Najde v MAST křivky mise Kepler (2009–2013, PDCSAP) podle KIC. KIC se zjistí z TIC podle souřadnic, nebo ho zadejte do pole **KIC**. |
| tabulka **Stáhnout / Čtvrtletí / Kadence / Velikost** | – | Výběr čtvrtletí (long cadence) nebo měsíců (short cadence). |
| **Stáhnout vybrané** | – | Stáhne zaškrtnuté soubory. |
| **Vše long cadence** | – | Zaškrtne všechna čtvrtletí s kadencí 29.4 min (≈ 90 d na soubor) – vhodné pro většinu proměnných. |
| **Vše short cadence** | – | Zaškrtne všechny měsíce s kadencí 58.9 s (≈ 44 000 bodů za měsíc) – pro rychlé pulzace a přesné časy minim. |

Maska kvality u Keplera je stejná jako výchozí maska balíčku *lightkurve*: zahodí korekce polohy, safe mode, desaturace a odlehlé body, ale ponechá příznaky rolling band a kosmického záření, které by jinak vyřadily asi 35 % dobrých bodů. Nad 200 000 bodů se pro hledání periody automaticky binuje (výsledek to uvede).

<div class="why">

**Proč a kdy – Kepler**

- **Long cadence (29.4 min)** stačí pro dvojhvězdy s periodou nad ≈ 1 d a pro rotaci. Nyquistova frekvence je ≈ 24.5 c/d.
- **Short cadence (58.9 s)** potřebujete pro δ Sct a jiné rychlé pulzace (nad ≈ 24 c/d by v long cadence vyšly jako alias) a pro přesné časy krátkých zákrytů (zákryt trvající 2 h má v long cadence jen 4 body).
- **Proč ne vždy short cadence:** 20× víc bodů = mnohem pomalejší výpočty a většinou nebyla k dispozici pro všechna čtvrtletí.
- **Proč vlastní maska kvality:** striktní q = 0 by zahodilo asi 35 % dobrých bodů (příznaky rolling band, kosmické záření na okolních pixelech). Program zahazuje jen body, které jsou opravdu špatné.

</div>


## 4.4 ZTF, ASAS‑SN a další přehlídky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **ZTF – Filtry g, r, i** | g, r zapnuto | Které filtry stáhnout; každý filtr (a každé pole ZTF) je samostatná sada. |
| **Poloměr hledání [″]** | 1.5 | Poloměr kolem souřadnic hvězdy (0.5–10″). Větší poloměr najde víc polí, ale i sousední hvězdy. |
| **Stáhnout ZTF** | – | Stáhne fotometrii ZTF z IRSA, jen body bez příznaků (catflags = 0). Hvězdy jasnější než ≈ 12.5 mag jsou saturované. |
| **Stáhnout ASAS‑SN (Sky Patrol)** | – | Stáhne data ASAS‑SN Sky Patrol v2 (vyžaduje `pip install skypatrol`). Filtry V a g jsou oddělené sady. |
| **Importovat CSV z ASAS‑SN…** | – | Načte CSV stažené ručně z webu asas-sn.osu.edu. |
| **Pan‑STARRS** | – | Pan‑STARRS1 DR2 (g, r, i, z, y): málo bodů, základna 2010–2014; hvězdy jasnější než ≈ 13 mag se vyřadí (saturace). |
| **Gaia DR3 epochy** | – | Epochová fotometrie G, BP, RP (2014–2017); čas TCB se převede na BJD<sub>TDB</sub>. Jen pro zdroje s epochovou fotometrií. |
| **SuperWASP** | – | SuperWASP DR1 (2004–2008), detrendovaný tok; každá kamera je samostatná sada (jiný nulový bod). |
| **TESSCut (FFI)** – sektory, velikost výřezu [px], **Stáhnout a změřit** | prázdné = všechny, 15 px | Výřez z plných snímků TESS a vlastní aperturní fotometrie s odečtením pozadí. Pro hvězdy bez křivky SPOC/QLP nebo pro kontrolu kontaminace. Čas se přepočte na BJD<sub>TDB</sub> hvězdy (viz níže). |
| **ATLAS** – API token, **Získat token…** | – | Token pro ATLAS forced photometry. „Získat token…“ ho jednorázově vytvoří ze jména a hesla; heslo se neukládá. |
| **Stáhnout ATLAS (fronta, může trvat minuty)** | – | Odešle úlohu do fronty serveru ATLAS (filtry c, o, od roku 2015), počká na výsledek, stáhne ho a úlohu smaže. |
| **Načíst soubor ATLAS…** | – | Načte výsledek ATLAS stažený ručně. |

<div class="why">

**Proč a kdy – pozemní přehlídky**

- **K čemu jsou:** dlouhá časová základna. TESS dá přesná data na 27 dní, ZTF, ASAS‑SN, ATLAS a SuperWASP roky až desetiletí. Perioda z deseti let je o řády přesnější a minima z let 2004–2020 prodlouží O−C, takže je vidět změna periody nebo třetí těleso.
- **Slabina:** řídká data (1 bod za noc) mají silné aliasy ±1 c/d a nehodí se na časy jednotlivých minim. Použijte je k určení periody a pro O−C přes sezónní minima (model zákrytů na datech jedné sezóny).
- **Proč každý filtr a kamera zvlášť:** každý má jiný nulový bod i jinou hloubku zákrytu (barva složek). Normalizace (5.7) je pak zarovná.
- **Poloměr 1.5″:** malý schválně – ZTF má úhlové rozlišení ≈ 2″ a větší poloměr by přimíchal sousední hvězdy. Zvětšete jen když hvězda nic nevrátí (vysoký vlastní pohyb).
- **Saturace:** jasné hvězdy (ZTF < 12.5 mag, Pan‑STARRS < 13 mag) mají zkreslené hloubky – raději je vynechejte, než aby zkazily periodu.
- **TESSCut:** když hvězda nemá křivku SPOC ani QLP, nebo když máte podezření na kontaminaci (můžete zmenšit výřez a ověřit, zda se signál nepřesouvá na sousední hvězdu).
- **Čas TESSCut:** sloupec TIME plných snímků je barycentrický čas pro jeden pevný směr v obraze, ne pro hvězdu (Handberg et al. 2021, AJ 162, 170, kap. 3.3); rozdíl je sekundy až desítky sekund a mění se se sektorem i během roku, takže v O−C by vypadal jako změna časování. Program proto čas opraví: $t_\mathrm{sc} = \mathrm{TIME} - \mathrm{TIMECORR}$ je čas na palubě a čas hvězdy je $t_\mathrm{sc} + \mathbf r\cdot\hat{\mathbf n}/c$, kde $\mathbf r$ je barycentrická poloha středu Země (astropy) a $\hat{\mathbf n}$ směr ke hvězdě. Poloha TESS vůči Zemi (do ≈ 60 poloměrů Země) se zanedbává, chyba je nejvýš 1.3 s. Historie sady ukáže rozsah opravy (např. „+21.0 to +44.8 s“); bez sloupce TIMECORR zůstane TIME a historie na to upozorní. Křivky SPOC 2 min a 20 s mají čas pro hvězdu už z pipeline.
- **ATLAS:** slabší hvězdy (do ≈ 18 mag) a základna od roku 2015; fronta je pomalá, proto jako doplněk.

</div>


Časy ze všech přehlídek se převádějí do jednoho systému: BJD<sub>TDB</sub>, nebo do systému sad, které už jsou v projektu.

<div class="note">Řídká pozemní data (ZTF má desítky bodů za sezónu) potřebují jiný frekvenční rozsah než TESS. Tlačítko <b>Auto rozsah</b> na kartě Periodogram ho určí z typické kadence (kap. 6).</div>

<div class="ex"><b>Příklad – XY Cet.</b> Vyhledání najde ve VSX typ EA, P = 2.7807 d a v TIC kontaminaci apertury. Najít sektory TESS vrátí sektory 4 a 31 v několika zpracováních; sektor 31 má jen TESS‑SPOC (600 s). Po stažení vznikne jedna sada s 3243 body (obr. 4.3).</div>

<figure><img src="handbook_img/A03_data_xycet.png"><figcaption>Obr. 4.3 – XY Cet, TESS s31 TESS‑SPOC po stažení (karta Data). Hlavní zákryty ≈ 0.65 mag; druhá orbita sektoru má mírně jinou hladinu (systematika zpracování).</figcaption></figure>


# 5. Data: import, graf a úpravy

Dobrá analýza začíná u správně načtených dat: ve správném časovém systému, se známou chybou každého bodu a bez systematických chyb, které by se tvářily jako hvězda.

<figure><img src="handbook_img/B02_data_ycyg.png"><figcaption>Obr. 5.1 – Karta Data: Y Cyg, pět sektorů TESS (s15, s41, s55, s75, s82) binovaných po 10 min. Každá sada má svou barvu (vlevo panel Sady pozorování), časová osa je BJD<sub>TDB</sub> − 2458000.</figcaption></figure>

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

<figure><img src="handbook_img/D01_import.png" style="max-width:820px"><figcaption>Obr. 5.2 – Dialog importu pro soubor z VYVARu (BO CVn, 23. 4. 2026). Program sám rozpoznal formát, 66 řádků hlavičky, sloupce, časový systém BJD<sub>TDB</sub>, filtr a pozorovatele. Vpravo dole je kontrola prvních načtených hodnot.</figcaption></figure>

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

<figure><img src="handbook_img/D06_cas.png" style="max-width:380px"><figcaption>Obr. 5.3 – Převod časového systému: sada je v HJD (UTC), cíl BJD<sub>TDB</sub>.</figcaption></figure>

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

<figure><img src="handbook_img/D03_detrend.png" style="max-width:460px"><figcaption>Obr. 5.4 – Dialog Odstranit trend: lineární polynom na všechny sady.</figcaption></figure>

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

<figure><img src="handbook_img/D04_odlehle.png" style="max-width:330px"><figcaption>Obr. 5.5 – Dialog Odlehlé body.</figcaption></figure>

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

<figure><img src="handbook_img/D05_binning.png" style="max-width:260px"><figcaption>Obr. 5.6 – Dialog Binování.</figcaption></figure>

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

<figure><img src="handbook_img/D07_normalizace.png" style="max-width:480px"><figcaption>Obr. 5.7 – Dialog Normalizovat / zarovnat sady.</figcaption></figure>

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

<figure><img src="handbook_img/D08_zarovnani_trend.png"><figcaption>Obr. 5.9 – AH Cep, TESS SPOC s84 + s85: nahoře před zarovnáním (hladina „plave“, oběhy v pásech, varování pod grafem), dole po tlačítku Zarovnat sady (model + trend + škála v čase).</figcaption></figure>

<div class="ex"><b>Příklad – BO CVn, jedna noc z VYVARu.</b> Soubor se 123 body (60 s, filtr Clear) se načte s rozpoznaným BJD<sub>TDB</sub>; trend ani normalizace nejsou potřeba, minimum je celé uprostřed noci (obr. 5.8).</div>

<figure><img src="handbook_img/C03_data_bocvn.png"><figcaption>Obr. 5.8 – BO CVn, noc 23./24. 4. 2026 (VYVAR), po otevření hvězdy z karty Pole / noc.</figcaption></figure>


# 6. Karta Periodogram

Periodogram je funkce frekvence, která říká, jak dobře data složená s danou periodou dávají hladkou křivku. Každá metoda má jinou představu o „hladké křivce“, a proto jiné slabiny. Karta Periodogram spouští **jednu** metodu (F5); když si nejste jisti, použijte Robustní analýzu (kap. 8), která jich spustí víc a rozhodne statisticky.

<figure><img src="handbook_img/A05_periodogram_gls4.png"><figcaption>Obr. 6.1 – GLS periodogram XY Cet (TESS s31). Nejvyšší pík 0.720 c/d odpovídá P/2 = 1.389 d; program to podle katalogového typu (EA) rozpoznal a do fázového diagramu nastavil 2P = 2.7777 d (zpráva pod grafem). Vodorovné čáry = hladiny FAP 10 %, 5 %, 1 %.</figcaption></figure>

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

<figure><img src="handbook_img/A07_periodogram_pdm.png"><figcaption>Obr. 6.2 – PDM pro XY Cet: minimum Θ leží přímo na skutečné periodě 2.78 d (0.36 c/d), protože PDM nepředpokládá sinus.</figcaption></figure>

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

<figure><img src="handbook_img/A06_periodogram_okno.png"><figcaption>Obr. 6.3 – Zapnuté Spektrální okno (druhá křivka) pro XY Cet. Pík okna u 1/13.7 c/d (orbita TESS) vytváří postranní píky vedle každého vrcholu.</figcaption></figure>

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

<figure><img src="handbook_img/E01_periodogram_fap.png"><figcaption>Obr. 6.4 – GLS multiharm. (4 harmonické) pro XY Cet po stisknutí Bootstrap chyba: nejvyšší pík je nyní na skutečné periodě 2.78 d a chyby σ<sub>P</sub> jsou v řádku pod grafem.</figcaption></figure>

<figure><img src="handbook_img/E01b_fap_okno.png" style="max-width:420px"><figcaption>Obr. 6.5 – Výsledek permutačního testu (200 permutací).</figcaption></figure>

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

<figure><img src="handbook_img/E02_periodogram_sxphe.png"><figcaption>Obr. 6.6 – SX Phe (TESS s29), GLS do 80 c/d: hlavní mód f<sub>1</sub> = 18.19 c/d, jeho harmonické a druhý mód.</figcaption></figure>


# 7. Karta Fázový diagram

Fázový diagram „složí“ všechna měření do jednoho cyklu. Je to hlavní kontrola každé periody: se správnou periodou leží body všech cyklů na jedné ostré křivce, se špatnou se rozmažou.

Fáze a číslo cyklu (epocha) každého bodu:

$$
\varphi_i = \operatorname{frac}\!\left(\frac{t_i - T_0}{P}\right)\in[0,1),\qquad E_i = \left\lfloor\frac{t_i - T_0}{P}\right\rfloor
$$

$T_0$ je okamžik primárního minima (u zákrytových dvojhvězd) nebo maxima (u pulzátorů).

<figure><img src="handbook_img/A08_faze_fourier.png"><figcaption>Obr. 7.1 – XY Cet, P = 2.780727 d, T0 nastaveno tlačítkem „T0 = minimum světla“, Fourierův model s 8 harmonickými (bílá čára). Dole graf reziduí: u ostrých zákrytů Fourierova řada „zvoní“ (vlnky v reziduích u minim) – lepší je spline nebo zákrytový model.</figcaption></figure>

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

<figure><img src="handbook_img/A09_faze_polovina.png"><figcaption>Obr. 7.2 – Stejná data s P ÷ 2 = 1.39 d: primární a sekundární minimum se překrývají – rozdílné hloubky dávají „dvě vrstvy“ dna. Takto vypadá nejčastější chyba u zákrytových dvojhvězd.</figcaption></figure>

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

<figure><img src="handbook_img/A10_faze_spline.png"><figcaption>Obr. 7.3 – XY Cet se Spline (adaptivní): model sleduje ostrá minima bez zvonění.</figcaption></figure>

<figure><img src="handbook_img/A11_faze_rezidua.png"><figcaption>Obr. 7.4 – Zapnuté „Odečíst model (rezidua)“: zbývá šum a systematika sektoru (pomalé vlny), žádná další perioda.</figcaption></figure>

<figure><img src="handbook_img/A15_faze_eb_model.png"><figcaption>Obr. 7.5 – Model „Zákrytový“ převzatý z karty Model zákrytů (kap. 10).</figcaption></figure>

<div class="why">

**Proč adaptivní uzly:** rovnoměrné uzly musí být husté všude, aby zachytily úzký zákryt – a pak mezi zákryty modelují šum. Hustota uzlů podle křivosti dává stejnou přesnost s polovinou parametrů (XY Cet: 0.94 vs 2.5 mmag). Penalizace druhých diferencí brání kmitání mezi uzly, BIC volí jejich počet.

</div>


## 7.4 Měnící se tvar křivky a barvy

<figure><img src="handbook_img/B05_faze_barvy.png"><figcaption>Obr. 7.6 – Y Cyg, 5 sektorů TESS, barvy „podle úseku“. Sekundární minimum (fáze ≈ 0.56) se mezi sektory posouvá – to je stáčení přímky apsid (kap. 11). Jeden společný model s pevnou fází minima to nemůže popsat.</figcaption></figure>

MN Boo (TESS s77): dvě orbity s různou hloubkou sekundárního minima (+0.048 → +0.003 mag), shodně v SPOC, TESS‑SPOC i QLP – skutečná změna hvězdy (skvrny), ne chyba dat. V takovém případě použijte **Barvy: podle úseku** a **Model po úsecích**; jeden společný model by zkreslil T0 i hloubky.

<div class="ex"><b>Postup pro novou periodu.</b> 1) Klikněte na pík v Periodogramu nebo „Použít periodu“ v Robustní analýze. 2) <b>T0 = minimum světla</b>. 3) Zkuste <b>P × 2</b>: liší‑li se sudá a lichá minima, je delší perioda správná. 4) Posuvníkem jemného ladění zaostřete minimum. 5) Barvami podle úseku zkontrolujte, že se tvar nemění.</div>


# 8. Karta Robustní analýza

Robustní analýza (F6) odpovídá na otázku „která perioda je správná“, ne „kde je nejvyšší pík“. Spustí víc metod, ke každému kandidátovi přidá P/2 a 2P a rozhodne podle toho, jak dobře model s danou periodou **předpovídá data, která neviděl**.

<figure><img src="handbook_img/A12_robustni.png"><figcaption>Obr. 8.1 – Robustní analýza XY Cet: šest metod dalo P/2 ≈ 1.39 d, program zvolil 2P = 2.780507 d a v okně Zdůvodnění vysvětluje proč (katalogový typ, tvar křivky, zákryty). Dole fázové diagramy pro P/2, P a 2P vedle sebe.</figcaption></figure>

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

<figure><img src="handbook_img/B06_robustni_ycyg.png"><figcaption>Obr. 8.2 – Y Cyg (5 sektorů): robustní analýza v rámci automatického postupu.</figcaption></figure>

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


# 9. Karta Frekvence (prewhitening)

Karta hledá víc současných periodických signálů: pulzační módy δ Sct a SX Phe, rotaci, harmonické a kombinace. Postup vychází z metodiky Lenz & Breger (2005, Period04).

<div class="why">

**Proč a kdy – karta Frekvence**

**Kdy:** pulzující hvězdy bez zákrytů (δ Sct, SX Phe, γ Dor, β Cep), multiperiodické signály, rychlá kontrola reziduí. **Kdy ne:** dvojhvězda s pulzacemi nebo 2+2 – tam použijte **Rozklad** (kap. 12). Zákryty by se zde musely popsat desítkami harmonických, které zaberou místo pro skutečné frekvence a vytvoří falešné kombinace.

</div>


<figure><img src="handbook_img/E03_frekvence_sxphe.png"><figcaption>Obr. 9.1 – SX Phe, TESS s29 (14 977 bodů, po odstranění pomalého trendu polynomem 3. stupně po orbitách). Automatické hledání našlo 10 frekvencí: módy f1 = 18.193560 c/d a f3 = 23.379297 c/d, ostatní jsou harmonické a kombinace (sloupec Pozn.). Uprostřed spektrum reziduí s čarou 4 × šum (červeně čárkovaně), svislé čáry = nalezené frekvence; dole rezidua v čase.</figcaption></figure>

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

<figure><img src="handbook_img/E04_faze_mod.png"><figcaption>Obr. 9.2 – „Fáze vybrané“ pro f3 = 23.379 c/d: ostatních 9 frekvencí je odečteno (zaškrtávátko „odečíst ostatní frekvence (f3)“ pod diagramem), zbývá čistý tvar druhého módu s amplitudou 0.033 mag.</figcaption></figure>

<div class="ex"><b>Příklad – SX Phe.</b> Literatura (Daszyńska‑Daszkiewicz a kol. 2020): f1 = 18.193565 c/d, f2 = 23.379324 c/d. Program: 18.193560 ± 0.000027 a 23.379297 ± 0.000113 c/d – shoda v rámci 1σ. Dále 2f1, f1+f3, f3−f1, 3f1, 2f1−f3, 2f1+f3, 4f1, 3f1+f3.</div>

Pro pulzace v zákrytové dvojhvězdě (RZ Cas, 64.195 c/d) je lepší karta Rozklad (kap. 12), která zákryty popisuje fyzikálním modelem místo desítek harmonických.


# 10. Karta Model zákrytů

Karta **Model zákrytů** (F7) popisuje křivku zákrytové dvojhvězdy několika parametry s fyzikálním významem místo desítek harmonických. XY Cet: 15 parametrů místo 58 u Fourierovy řady se stejným rms. Model je **fenomenologický**: neobsahuje poloměry, teploty ani sklon dráhy (na to slouží programy jako PHOEBE nebo ellc), ale jeho parametry s nimi souvisejí a hlavně dávají přesné časy minim.

<div class="why">

**Proč fenomenologický model, a ne Fourier ani fyzikální model:** Fourierova řada potřebuje na ostré zákryty desítky parametrů a zvoní. Fyzikální model (PHOEBE, ellc) potřebuje radiální rychlosti a dlouhé výpočty, a pro časy minim nepřináší nic navíc. Fenomenologický model má jen to, co je z fotometrie měřitelné (čas, hloubka, šířka, tvar, fáze sekundárního minima), proto je stabilní, rychlý a dává nejpřesnější časy minim a e·cos ω.

</div>


<figure><img src="handbook_img/A14_model_minima.png"><figcaption>Obr. 10.1 – XY Cet po „Fitovat model“ a „Časy minim z modelu“: nahoře data ve fázi s modelem (bílá), uprostřed rezidua (systematika jedné orbity TESS kolem fáze −0.1), dole O−C 17 změřených minim vůči efemeridě modelu; vpravo parametry a tabulka minim.</figcaption></figure>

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

<figure><img src="handbook_img/B07_model_ycyg.png"><figcaption>Obr. 10.2 – Y Cyg (5 sektorů): excentrická dráha, φ<sub>II</sub> = 0.559, e·cos ω = +0.093. O−C minim ukazuje rozbíhání primárních a sekundárních minim – stáčení přímky apsid.</figcaption></figure>

<div class="ex"><b>Příklad – XY Cet (obr. 10.1).</b> Mikulášek, 2 cos + 1 sin člen: P = 2.78059257 ± 0.00005656 d, T0 = 2459147.660265, φ<sub>II</sub> = 0.49990 ± 0.00011 (kruhová dráha), hloubky 0.655 / 0.551 mag, trvání 5.99 / 6.39 h, 364 potlačených odlehlých bodů (systematika jedné orbity). 17 minim, efemerida z minim P = 2.78069 ± 0.00003 d. Minimum E = 3 (O−C −7.7 min, σ 2.4 min, jen 29 bodů) je na okraji orbity – na kartě O−C se automaticky vyřadí.</div>


# 11. Karta O−C

Diagram O−C (Observed minus Calculated) porovnává naměřené okamžiky minim s předpovědí lineární efemeridy. Je to nejcitlivější nástroj na změny periody, třetí těleso a stáčení apsid: posun o minutu je pozorovatelný i u hvězdy, jejíž jasnost se změní jen o setiny magnitudy.

<figure><img src="handbook_img/B09_oc_detail.png"><figcaption>Obr. 11.1 – Karta O−C pro Y Cyg (80 minim z 5 sektorů TESS) po automatickém postupu. Primární minima modře, sekundární oranžově, vyřazená šedě; křivky = nejlepší model (lineární + apsidální pohyb). Pod grafem rezidua a detail minima E = 1.0 (data a model zákrytu posunutý na změřený čas). Vpravo porovnání modelů, parametry a tabulka minim.</figcaption></figure>

## 11.1 Základní vztahy

$$
C(E) = T_0 + P\,E,\qquad (O-C)_i = T_i - \bigl(T_0 + P\,E_i\bigr)
$$

E je číslo cyklu: primární minima celá čísla, sekundární $E + \varphi_{II}$ (v tabulce .5).

| Tvar O−C | Fyzikální význam |
|---|---|
| přímka se sklonem | špatná perioda v efemeridě |
| parabola | stálá změna periody (přenos hmoty, ztráta momentu hybnosti) |
| periodická vlna, p a s ve fázi | světelný čas – třetí těleso (LTTE) |
| p a s v protifázi, plynule se mění | stáčení přímky apsid (excentrická dráha) |
| p a s v protifázi, nepravidelně | skvrny posouvající minima |
| rozptyl větší než chyby | podhodnocené chyby nebo červený šum |

## 11.2 Ovládací prvky – efemerida a minima

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **T0** | – | Referenční epocha (primární minimum) v systému dat. |
| **P [d]** | – | Referenční perioda. |
| **Fáze sek. minima** | 0.5 | Očekávaná fáze sekundárních minim (0.5 kruhová dráha; z modelu zákrytů se převezme). |
| **Převzít z fázového diagramu** | – | Nastaví T0, P (a φ<sub>II</sub> z modelu zákrytů) podle fázového diagramu. |
| **Přidat z modelu zákrytů** | – | Vloží časy minim změřené na kartě Model zákrytů (zdroj „model:název sady“). |
| **Importovat ze souboru…** | – | Načte tabulku minim (TXT/CSV/Excel export z O−C Gate, VarAstro, vlastní soubory). Rozpozná sloupce čas, chyba, typ, pozorovatel, filtr, metoda i HJD/BJD; HJD převede na systém dat. |
| **Vložit text…** | – | Okno pro vložení minim ze schránky: řádek „čas [chyba] [p/s]“, rozpozná `±`, `+-`, `TminHJD=`, I/II, 1/2, zkrácené JD 5xxxx. |
| **Zapnout/vypnout** | – | Přepne vybraná minima (nepoužitá jsou šedá). Totéž dvojklik na bod v grafu. |
| **Přepnout p/s** | – | Prohodí typ vybraných minim primární ↔ sekundární. |
| **Typy podle fáze** | – | Určí typ všech minim podle fáze vůči efemeridě (blíž k 0 = p, blíž k φ<sub>II</sub> = s). |
| **Odebrat vybraná** | – | Smaže vybrané řádky (Ctrl+Z vrátí). |
| **Vymazat vše** | – | Smaže celou tabulku minim. |
| **VarAstro / O−C Gate** | – | Otevře hvězdu ve VarAstro (O−C Gate) v prohlížeči. Tabulku tam exportujte a načtěte přes Import. |
| **Předpověď minim…** | – | Dialog předpovědi (11.9). |
| **Minima z nocí…** | – | Dialog minim z pozemních nocí (11.3). |
| **SWINGERsim (export / model)…** | – | Propojení se simulátorem SWINGERsim (kap. 14.5). |
| **Zdroj** (rozbalovací seznam) + **Zapnout/vypnout zdroj** | – | Zdroj minima = datová sada (sektor TESS, soubor, import). Celý zdroj se zapne/vypne jedním klikem – např. když je jeden sektor podezřelý. |

<div class="why">

**Proč a kdy – efemerida a minima**

- **Proč vlastní efemerida (Převzít z fázového diagramu):** O−C měří odchylky od efemeridy. Se starou katalogovou efemeridou dominuje O−C sklon (špatná perioda) a jemné efekty v něm zaniknou.
- **Fáze sek. minima:** u excentrické dráhy leží sekundární minima mimo 0.5; se správnou hodnotou jsou p a s v O−C na stejné úrovni a lze je fitovat společně.
- **Importovat ze souboru / Vložit text:** starší minima z O−C Gate, VarAstro nebo literatury prodlouží časovou základnu z měsíců na desetiletí. Teprve pak je vidět změna periody, LTTE nebo stáčení apsid.
- **Typy podle fáze:** importovaná minima mají často chybné nebo chybějící označení p/s. Po nastavení efemeridy je určí jednotně.
- **Zdroj – zapnout/vypnout:** rychlý test, zda výsledek nezávisí na jednom sektoru nebo pozorovateli. Když se model po vypnutí jednoho zdroje výrazně změní, je ten zdroj podezřelý (srovnejte s testem stability, 11.8).

</div>


## 11.3 Minima z jedné noci (pozemní pozorování)

<div class="easy">

**Jednoduše řečeno:** pro jednu noc nemá program šablonu ze stovek cyklů, a tak změří minimum několika nezávislými způsoby (např. hledá osu souměrnosti minima, prokládá křivku parabolou nebo tvarem zákrytu). Výsledný čas je vážený průměr metod (přesnější metoda má větší váhu) a chyba zahrnuje i to, jak moc se metody mezi sebou liší.

</div>

**Minima z nocí…** (i v menu Analýza): v každé noci (mezera > 0.25 d) program najde minima a vyřadí neúplná – jen jedna větev, minimum na okraji noci, mezera v jádře, málo bodů. Úplné minimum změří čtyřmi až pěti nezávislými metodami.

<figure><img src="handbook_img/C04_minima_noc.png"><figcaption>Obr. 11.2 – Minima z nocí: BO CVn 23./24. 4. 2026 (VYVAR, 123 bodů). Vlevo tabulka, vpravo minimum s fitem a žlutě okno měření; dole výpis jednotlivých metod. Výsledek T = 2461154.404656 ± 0.000279 d (± 0.40 min).</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| tabulka | #, Sada, T min, σ [min], p/s, O−C [min] vůči efemeridě karty O−C, N bodů, Hloubka, Rozptyl metod [min], Stav (úplné / pochybné / neúplné – jen jedna větev / na okraji noci / mezera / málo bodů). Klik na řádek = detail. |
| **Najít a změřit znovu** | Znovu projde všechny zahrnuté sady (např. po deaktivaci bodů). |
| **Přidat vybrané do O−C** | Vybrané řádky do tabulky minim karty O−C. |
| **Přidat všechna spolehlivá do O−C** | Všechna úplná minima (pochybná ne). |
| **Exportovat…** | Tabulka do CSV/TXT. |
| **Zavřít** | Zavře dialog. |

| Metoda | Princip | Chyba |
|---|---|---|
| KvW (Kwee & van Woerden 1956) | symetrie větví | vzorec KvW |
| bisektor | medián středů tětiv ve 20–80 % hloubky (vyhlazená křivka) | bootstrap |
| symetrický polynom (Andronov 2005) | $m = a_0 + a_2x^2 + a_4x^4\ (+a_6x^6\dots)$, $x = t - T$, stupeň podle BIC | kovariance × $\sqrt{\chi^2_\nu}$ |
| Mikuláškův profil (2006/2015) | $m = A_0 + A\,\psi\bigl((t-T)/D;\Gamma,C\bigr) + b(t-\bar t)$, trend podle BIC | kovariance |
| šablona modelu zákrytů | posun + hladina + trend (je‑li model) | kovariance |

**Kwee–van Woerden**: pro zkusmý čas T se křivka překlopí kolem T a sečtou se čtverce rozdílů obou větví,

$$
S(T) = \sum_{k}\bigl[m(T+\Delta_k) - m(T-\Delta_k)\bigr]^2 .
$$

Ve skutečném minimu jsou větve symetrické a S je nejmenší. Parabola $S(T) = AT^2 + BT + C$ dá

$$
T_\mathrm{min} = -\frac{B}{2A},\qquad \sigma^2_\mathrm{KvW} = \frac{4AC - B^2}{4A^2\,(Z - 1)},\quad Z = N/4 .
$$

**Výsledný čas** je vážený průměr úspěšných metod s vahami $1/\sigma_k^2$ (σ<sub>k</sub> z bootstrapu metody), **chyba**

$$
\sigma = \sqrt{\bigl(\sigma_\mathrm{boot}\cdot\beta\cdot 1.6\bigr)^2 + \sigma_\mathrm{metod}^2}
$$

- $\sigma_\mathrm{boot}$ – blokový bootstrap reziduí vůči hladké křivce (Legendreův polynom, stupeň podle BIC); bloky zachovávají korelaci sousedních bodů,
- β – faktor červeného šumu (8.2),
- 1.6 – kalibrace na umělých minimech (EA/EW, šum 0.005–0.02 mag, červený šum τ = 10 min, 2 % odlehlých bodů): skutečný rozptyl / bootstrap = 1.0–2.1,
- $\sigma_\mathrm{boot}$ je rozptyl váženého průměru v bootstrapu (ne jednotlivých metod),
- $\sigma_\mathrm{metod}$ – rozptyl mezi metodami nad rámec bootstrapu (systematika tvaru, trendu, okna).

Každá sada se měří ve svých jednotkách (magnitudy nebo tok) – projekt může míchat obojí.

Proč ne jen KvW: na umělých minimech byly chyby KvW podhodnocené 1.3–2× (ve shodě s Mikulášek a kol. 2006 a Deeg 2021). Minima, kde se metody neshodují (rozptyl > 6σ nebo chyba > 5 % okna), se označí **pochybná**.

<div class="warn"><b>Extinkce a trend:</b> lineární trend 0.02–0.08 mag za noc posune minimum EW o 1.5–5 min. Symetrický polynom s trendem to neřeší (posun a trend jsou u parabolického dna degenerované), proto program jen vypíše, o kolik by čas posunul Mikuláškův fit s trendem (BO CVn: +1.60 min). Velká hodnota = zkontrolujte diferenciální fotometrii (srovnávací hvězdy podobné barvy).</div>

<div class="why">

**Proč a kdy – minima z nocí**

- **Kdy:** pozemní pozorování, kde máte jednotlivé noci a nemáte (nebo nechcete použít) model celé křivky.
- **Proč víc metod a vážený průměr:** každá metoda je citlivá na něco jiného – KvW na nesymetrické pokrytí, polynom na tvar dna, Mikulášek na trend. Metoda, která selže (bootstrap ji nezvládne), z průměru vypadne; rozptyl metod je přímým měřítkem systematické chyby.
- **Proč automatické vyřazení neúplných minim:** minimum s jednou větví nebo na okraji noci dá čas posunutý o minuty, a to i s malou formální chybou. Takové minimum do O−C nepatří.
- **Přidat všechna spolehlivá vs vybraná:** „všechna spolehlivá“ pro běžnou práci; vybraná, když chcete pochybná minima projít ručně (detail řádku).

</div>


## 11.4 Model O−C – volby

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **kvadratický člen (změna periody)** | vypnuto | Přidá $Q E^2$ (11.5). |
| **LTTE – třetí těleso (Irwin 1952)** | vypnuto | Přidá světelný čas v dráze kolem třetího tělesa (11.6). |
| **apsidální pohyb** | vypnuto | Stáčení přímky apsid excentrické dráhy (11.7). U EW, EB, ELL a P < 1 d se nenabízí. |
| **Fitovat průměr p+s (potlačí skvrny)** | vypnuto | Každé primární minimum se spáruje se sousedním sekundárním a fituje se jejich průměr (11.8). |
| **Automaticky vyřadit odlehlá minima** | zapnuto | Po fitu vyřadí minima s reziduem > 5 × MAD a > 3σ (nejvýš 20 %), viz 11.8. |
| **Sklon dráhy i [°] (apsid.)** | 90 | Sklon dráhy dvojhvězdy – vstupuje do přesného vztahu pro apsidální pohyb. |
| **m1 + m2 [M☉] (pro m3 min)** | 2.0 | Součet hmot dvojhvězdy pro minimální hmotnost třetího tělesa. |
| **Fitovat O−C** (F8) | – | Nafituje model podle zaškrtnutých voleb. |
| **Porovnat modely (BIC)** | – | Nafituje všechny smysluplné kombinace a seřadí je podle BIC (11.8); zobrazí nejlepší. |
| **Bootstrap chyb** | – | Chyby parametrů z opakovaného fitu na převzorkovaných minimech. |
| **Nová efemerida → fáz. diagram** | – | Lineární část modelu (T0, P) použije ve fázovém diagramu a v efemeridě karty. |
| **Exportovat O−C…** | – | Tabulka T, σ, typ, E, O−C, reziduum, zdroj, použito. |
| **Parametry modelu** (text) | – | Porovnání modelů, parametry s chybami, odvozené veličiny, vyřazená minima, test stability. |
| **Minima** (tabulka) | – | T min, σ [d], p/s, E, O−C [min], Zdroj, Použít (✓ / prázdné / „auto“ = vyřazeno automaticky). Klik = detail minima. |
| graf | – | Klik na bod = detail zákrytu dole a výběr jeho bodů v grafech Data a Fáze; dvojklik = zapnout/vypnout. Fialově model SWINGERsim, zeleně průměry p+s. |

<div class="why">

**Proč a kdy – volby modelu O−C**

- **Proč nezačínat složitým modelem:** LTTE má 5 parametrů navíc a do málo minim se „vejde“ vždycky. Začněte **Porovnat modely (BIC)** – BIC zaplatí za každý parametr a vybere nejjednodušší model, který data opravdu vyžadují.
- **Kvadratický člen:** když O−C tvoří parabolu přes několik sezón (přenos hmoty, magnetické brzdění).
- **LTTE:** když je vlna a primární i sekundární minima jdou spolu. Jen při pokrytí aspoň jedné celé periody P₃ (11.10).
- **Apsidální pohyb:** když jdou p a s minima proti sobě a dráha je excentrická (φ<sub>II</sub> ≠ 0.5). U kontaktních a krátkoperiodických systémů se nenabízí, protože jejich dráha je kruhová.
- **Fitovat průměr p+s:** u EW a RS CVn se skvrnami, které rozhazují p a s minima opačně; průměr skvrny vyruší a nechá LTTE i změnu periody.
- **Automaticky vyřadit odlehlá minima:** zapnuté, protože jedno minimum z okraje orbity TESS může posunout celý fit. Vypněte, když máte málo minim (< 10) a každé je cenné – posuďte je ručně.
- **Sklon i:** výchozích 90° stačí pro většinu zákrytových systémů (zákryty jsou jen při i blízko 90°). Známou hodnotu z literatury zadejte u excentrických systémů s nižším sklonem.
- **m1 + m2:** ovlivní jen vypočtenou minimální hmotnost třetího tělesa, ne samotný fit.
- **Bootstrap chyb:** při malém počtu minim a u nelineárních modelů (LTTE, apsidy), kde kovarianční chyby bývají podhodnocené.
- **Nová efemerida → fáz. diagram:** po fitu, aby fázový diagram, předpověď i další minima používaly nejlepší efemeridu.

</div>


## 11.5 Lineární a kvadratická efemerida

<div class="easy">

**Jednoduše řečeno:** když se perioda pomalu a rovnoměrně zkracuje nebo prodlužuje, minima se od jízdního řádu vzdalují stále rychleji a body O−C tvoří oblouk (parabolu). Z jejího zakřivení se spočítá, o kolik sekund za rok se perioda mění.

</div>

$$
T(E) = T_0 + P\,E + Q\,E^2,\qquad \frac{\mathrm dP}{\mathrm dE} = 2Q,\qquad \dot P = \frac{2Q}{P}
$$

Epocha je $E = n$ pro primární a $E = n + \varphi_\mathrm{II}$ pro sekundární minimum, kde φ<sub>II</sub> je **Fáze sek. minima** z ovládacích prvků (u excentrické dráhy ≠ 0.5). Platí to pro lineární, kvadratický i LTTE model; s modelem apsidálního pohybu je posun sekundárních minim jeho součástí (11.7). Graf O−C kreslí sekundární minima vůči $T_0 + P(n + 0.5)$, takže u excentrické dráhy leží o $(\varphi_\mathrm{II} - 0.5)P$ výš nebo níž než primární – model O−C to respektuje. (Do verze 0.19 počítal fit bez apsid sekundární minima vždy na fázi 0.5: při φ<sub>II</sub> = 0.45 a P = 2 d vyšlo T0 o 72 min vedle.)

Kvadratický člen = stálá změna periody. U polodělených systémů s konzervativním přenosem hmoty platí $\dot P/P = 3\dot m_1 (m_1 - m_2)/(m_1 m_2)$.

## 11.6 Světelný čas – třetí těleso (LTTE)

<div class="easy">

**Jednoduše řečeno:** když kolem dvojhvězdy obíhá třetí hvězda, dvojhvězda se k nám periodicky přibližuje a vzdaluje. Když je dál, světlo zákrytu k nám letí déle a minimum „přijde pozdě“; když je blíž, „přijde dřív“. V O−C vznikne vlna s periodou oběhu třetího tělesa. Z výšky vlny (K, v sekundách) a její periody se odhadne hmotnost třetí hvězdy.

</div>

Zákrytový pár obíhá se třetím tělesem kolem společného těžiště. Když je pár dál od nás, světlo zákrytu cestuje déle a minimum přijde později (Irwin 1952):

$$
\Delta T = K\left[\frac{1 - e_3^2}{1 + e_3\cos\nu}\,\sin(\nu + \omega_3) + e_3\sin\omega_3\right],\qquad K = \frac{a_{12}\sin i_3}{c}
$$

Parametry P₃, T₃ (průchod periastrem), e₃, ω₃, K. Pravou anomálii ν program počítá z Keplerovy rovnice

$$
M = \frac{2\pi}{P_3}(t - T_3) = \mathcal E - e_3\sin\mathcal E,\qquad \tan\frac{\nu}{2} = \sqrt{\frac{1+e_3}{1-e_3}}\,\tan\frac{\mathcal E}{2}.
$$

Z K a P₃ plyne **funkce hmotnosti** a minimální hmotnost třetího tělesa (pro m₁ + m₂ z pole na kartě, $i_3 = 90°$):

$$
f(m_3) = \frac{(a_{12}\sin i_3)^3}{P_3^2} = \frac{m_3^3\sin^3 i_3}{(m_1 + m_2 + m_3)^2}\quad[M_\odot,\ \mathrm{AU},\ \mathrm{rok}]
$$

LTTE posouvá primární i sekundární minima stejně. K jeho prokázání je potřeba pokrýt aspoň jednu celou periodu P₃. Fit používá víc startů, e₃ ≤ 0.95; skončí‑li e₃ na hranici, program upozorní (málo epoch).

## 11.7 Stáčení přímky apsid

<div class="easy">

**Jednoduše řečeno:** protáhlá (eliptická) dráha dvojhvězdy se v prostoru pomalu otáčí, jako když se točí elipsa nakreslená na talíři. Podle toho, jak je elipsa natočená k nám, přichází primární minimum dřív a sekundární později, nebo naopak. V O−C proto jdou primární a sekundární minima proti sobě. Doba jednoho otočení je perioda apsid U (u Y Cyg asi 47 let).

</div>

V excentrické dráze se přímka apsid otáčí (slapová deformace hvězd a obecná relativita), $\omega = \omega_0 + \dot\omega E$. Primární a sekundární minima se proto pohybují proti sobě. Program počítá polohu konjunkce přesně (ne jako řadu v e):

$$
T_j = T_0 + P_s\left[E + \frac{j-1}{2}\right] + \frac{P_a}{2\pi}\bigl(M_j - \nu_j\bigr),\qquad P_a = \frac{P_s}{1 - \dot\omega/2\pi},\qquad U = \frac{2\pi\,P_s}{\dot\omega}
$$

(j = 1 primární, 2 sekundární; $\nu_j$ pravá anomálie v konjunkci – 90° − ω a 270° − ω pro i = 90°, pro i < 90° numericky minimum projektované vzdálenosti; $M_j$ odpovídající střední anomálie). Odpovídá Giménez & García‑Pelayo (1983), kteří totéž rozvíjejí do 5. řádu v e. Parametry: e, ω₀, ω̇ (≥ 0), anomalistická perioda P<sub>a</sub>, perioda apsid U.

Fit apsid má mnoho lokálních minim. Program zkouší 12 hodnot ω₀ × 3 hodnoty e × 7 hodnot ω̇ a předchozí řešení.

## 11.8 Fit, porovnání modelů, odlehlá minima, stabilita, skvrny

<div class="easy">

**Jednoduše řečeno:** program vybere nejjednodušší model, který data opravdu potřebují (podle BIC), zahodí minima, která zjevně nepatří, a nakonec si ověří, že výsledek nezávisí na jedné skupině minim: postupně každou skupinu vynechá a dívá se, jestli se výsledek výrazně změní.

</div>

- Vážené nelineární nejmenší čtverce (váhy 1/σ²), více startů, chyby z kovariance. Při $\chi^2_\nu > 1$ se chyby zvětší $\sqrt{\chi^2_\nu}$ a text to uvede.
- **Porovnat modely (BIC)**: lineární, + kvadratický, + LTTE, + apsidy a kombinace. Model bez podpory v datech se nenabízí (kvadratický při < 3 skupinách minim, LTTE při < 4). ΔBIC se přepočítá se zvětšenými chybami, je‑li $\chi^2_\nu \gg 1$:
$$
\mathrm{BIC} = \chi^2 + k\ln N,\qquad \mathrm{AICc} = \chi^2 + 2k + \frac{2k(k+1)}{N-k-1}
$$
- **Chyby odvozených veličin** (f(m₃), m₃, U, Ṗ) Monte Carlem z kovariance.
- **T0 se posune na primární minimum**, pokud model zákrytů prohodil minima.

**Automatické vyřazení odlehlých minim**: postupně se vyřadí minimum s reziduem $> 5\cdot 1.4826\,\mathrm{MAD}$ a zároveň $> 3\sigma$, nejvýše 20 % minim. V tabulce zůstanou šedá s „auto“; dvojklik je vrátí.

**Test stability po skupinách**: minima se rozdělí do skupin (sektor, sezóna: mezera > 30 d). Fit se zopakuje bez každé skupiny a změna parametru se porovná s její očekávanou chybou:

$$
z = \frac{\lvert\theta_{-g} - \theta\rvert}{\sqrt{\sigma^2_{-g} - \sigma^2}}
$$

z > 3.5 → varování, že výsledek táhne jedna skupina. Kalibrace: čistý šum z<sub>max</sub> ≤ 2.3; posun jedné skupiny o 3 min → z = 3.8–5.1.

**Skvrny a průměr p+s**: skvrny posouvají primární a sekundární minimum opačně (Tran a kol. 2013). Program počítá korelaci O−C p a s (po odstranění trendu v každé skupině). **Fitovat průměr p+s** fituje průměry párů – skvrny se vyruší, LTTE a změna periody zůstanou (MN Boo: rozptyl 1.05 → 0.37 min).


<div class="why">

**Proč test stability a korelace p/s:** O−C s minimy z několika sektorů je náchylné na to, že jeden sektor (jiné zpracování, systematika) „táhne“ celý model – parametry pak vypadají přesně, ale jsou špatně. Test stability to odhalí bez ručního zkoušení. Korelace p/s rozliší skvrny (záporná korelace) od skutečných změn dráhy; při silné záporné korelaci použijte **Fitovat průměr p+s**.

</div>

<div class="ex"><b>Příklad – Y Cyg (obr. 11.1).</b> Porovnání modelů: lineární + apsidy ΔBIC = 0 (k = 5, rms 3.76 min), + LTTE ΔBIC = 21, lineární 55 (rms 137 min). Parametry: e = 0.1424 ± 0.0060, ω₀ = 25.95° ± 2.31°, ω̇ = 0.0639 ± 0.0032 °/cyklus, U = 46.2 let, P<sub>s</sub> = 2.996328117 ± 0.000001486 d, P<sub>a</sub> = 2.99686006 d. 10 minim vyřazeno automaticky (okraje orbit). Test stability: z<sub>max</sub> = 2.5 → stabilní. Korelace p/s r = −0.04 → bez skvrn. Literatura (Harmanec a kol. 2014): e = 0.14508, U = 47.8 let – shoda v rámci chyb z jen 5 sektorů TESS (≈ 11 % periody apsid).</div>

## 11.9 Předpověď minim

<figure><img src="handbook_img/B13_predpoved.png"><figcaption>Obr. 11.3 – Předpověď minim Y Cyg na červenec 2027 z celého modelu O−C (apsidy) pro pozorovací místo 48.15° N, 17.11° E: 4 pozorovatelná primární minima, chyba předpovědi 1.8–1.9 min.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Od** | dnes | První den předpovědi. |
| **Počet dní** | 60 | Délka intervalu (1–3650). |
| **Trvání zákrytu** | z modelu | Celé trvání minima v hodinách (z modelu zákrytů; jinak zadejte – např. z VSX „D“ v % P). |
| **primární / sekundární** | obě | Která minima předpovídat. |
| **Použít model O−C (změna periody, LTTE, apsidy)** | vypnuto | Předpověď z celého nafitovaného modelu (jen po fitu O−C), jinak lineární efemerida. Chyba z kovariance fitu. |
| **Místo, Zem. šířka, Zem. délka (+ východ), Nadm. výška** | 48.15°, 17.11°, 150 m | Pozorovací stanoviště (pamatuje se). |
| **Slunce pod** | −12° | Kdy je dost tma (−12° nautický, −18° astronomický soumrak). |
| **Hvězda nad** | 20° | Minimální výška hvězdy nad obzorem. |
| **Min. pozorovatelný podíl zákrytu** | 0.5 | Jaká část trvání zákrytu musí padnout do tmy a nad obzor. |
| **Min. vzdálenost od Měsíce** | 0° | Vyřadí minima příliš blízko Měsíci. |
| **Spočítat** | – | Spočítá předpověď. |
| **Export CSV…** | – | Uloží tabulku. |
| **Ukázat i nepozorovatelná** | vypnuto | Zobrazí i minima ve dne / pod obzorem (šedě). |
| tabulka | – | Typ, E, místní čas minima (včetně letního času), UTC, pozorovatelný interval (místní), výška hvězdy v minimu, výška Slunce, vzdálenost a osvětlení Měsíce, podíl zákrytu za tmy, σ [min] předpovědi, T min v systému dat. |

Chyba předpovědi lineární efemeridy:

$$
\sigma_T(E) = \sqrt{\sigma_{T_0}^2 + E^2\sigma_P^2 + 2E\,\mathrm{cov}(T_0,P)}
$$

roste s počtem cyklů od dat; u kvadratického modelu rychleji (člen $E^4\sigma_Q^2$).

<div class="why">

**Proč a kdy – předpověď**

- **Použít model O−C:** u stáčení apsid se p a s minima rozcházejí a lineární efemerida by jedno z nich minula o desítky minut; u LTTE podobně. Nepoužívejte ho, když model není daty dobře podložen – extrapolace kvadratického členu nebo LTTE mimo pokrytí rychle ztrácí přesnost (chyba roste s E², resp. E⁴).
- **Slunce pod −12°:** pro jasné hvězdy a CCD stačí nautický soumrak; pro slabé hvězdy nastavte −18°.
- **Min. pozorovatelný podíl 0.5:** minimálně polovina zákrytu zaručí, že je vidět samotné minimum. Pro přesný čas minima (KvW potřebuje obě větve) nastavte 1.0 – celé minimum a kousek mimo zákryt na obou stranách.
- **Vzdálenost od Měsíce:** pro slabé hvězdy (pozadí oblohy); u jasných hvězd ji nechte 0.
- **Proč chyba předpovědi:** ukáže, jestli efemeridě ještě věřit – předpověď ± 20 min znamená začít pozorovat dřív.

</div>


## 11.10 Kolik dat je potřeba

- lineární efemerida: 2 minima vzdálená mnoho cyklů,
- změna periody: aspoň 3 skupiny minim (sezóny) rozložené přes roky,
- LTTE: aspoň 4 skupiny a pokrytí celé periody P₃,
- apsidy: excentrická dráha, p i s minima, pokrytí ≈ 10 % periody apsid.

Jeden sektor TESS (≈ 25 d) na LTTE ani apsidy nestačí. Doplňte starší minima z O−C Gate nebo vlastní pozemní pozorování: jediné pozemní minimum GH CVn rozhodne mezi lineární a kvadratickou efemeridou z TESS.


# 12. Karta Rozklad

Karta **Rozklad** (F9) rozloží křivku na libovolnou kombinaci složek: víc zákrytových dvojhvězd (systémy 2+2, 2+1), pulzační módy, harmonické orbity a kombinace módů, nesinusové periodické signály, trend a nulové hladiny sad. Je to zobecnění postupu IJspeert a kol. (2024) na víc dvojhvězd, s prewhiteningem podle OGLE a Bregera.

<div class="why">

**Proč a kdy – karta Rozklad**

**Kdy:** soustavy 2+2 a 2+1, dvojhvězdy s pulzacemi (RZ Cas, KIC 10661783), dvojhvězdy s rotací skvrnité složky, a vždy, když Robustní analýza ohlásí druhý signál. **Proč ne Frekvence nebo rezidua ve fázi:** zákryt popsaný Fourierovou řadou potřebuje desítky harmonických, které „pohltí“ část pulzací a v reziduích po nich zůstane zvonění vypadající jako falešné frekvence. Rozklad popíše každou dvojhvězdu fyzikálním profilem a fituje všechny složky **současně**, takže se navzájem neovlivňují.

</div>


<figure><img src="handbook_img/E06_rozklad_s1cas.png"><figcaption>Obr. 12.1 – Rozklad S1 Cas (8 sektorů TESS QLP 2019–2024, 19 183 bodů, 67 s): dvě zákrytové dvojhvězdy EB1 = 1.09791402 d a EB2 = 0.99447465 d, periodický signál 5.2785 d a další slabé složky. Grafy: data s modelem v čase, fázový diagram vybrané složky (ostatní odečteny), amplitudové spektrum reziduí. Vpravo tabulka složek a průběh výpočtu.</figcaption></figure>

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

<figure><img src="handbook_img/E08_slozka_eb2.png"><figcaption>Obr. 12.2 – „Zložka → fázový diagram“ pro EB2 = 0.99447465 d: nová sada „EB2 (rozklad)“ obsahuje data bez EB1, periodického signálu a trendu. Druhá dvojhvězda, v původní křivce skrytá pod hlubšími zákryty EB1, je vidět čistě (spline model).</figcaption></figure>

<figure><img src="handbook_img/A16_rozklad.png"><figcaption>Obr. 12.3 – Rozklad XY Cet (1 sektor): jedna EB, harmonické orbity (zbytky tvaru zákrytu) a slabí kandidáti δ Sct na úrovni desetin ppt.</figcaption></figure>

<figure><img src="handbook_img/E09_s1cas_oc_eb2.png"><figcaption>Obr. 12.4 – „Minima EB → O−C“ pro EB2 systému S1 Cas a Porovnat modely: z izolovaných dat 130+ minim ve 4 skupinách (sektory 2019, 2022, 2024).</figcaption></figure>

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


# 13. Karta Pole / noc

Při pozorování pole změří fotometrický program (např. VYVAR) křivky desítek hvězd najednou. Karta **Pole / noc** je zpracuje všechny: každá hvězda dostane kartu s mini křivkou, minimem s chybou a O−C vůči efemeridě VSX.

<figure><img src="handbook_img/C01_pole.png"><figcaption>Obr. 13.1 – Pole BO CVn, noc 23./24. 4. 2026 (VYVAR, 9 hvězd, 60 s, bez filtru). Zelený rámeček = úplné minimum, oranžový = pochybné nebo neúplné. Žlutá čára = změřené minimum, šedá čárkovaná = odhad neúplného minima.</figcaption></figure>

## 13.1 Ovládací prvky

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Složka křivek** + **Vybrat…** | – | Složka s křivkami jedné noci (např. `…\lightcurves_reports\varastro`). Jeden soubor `.txt`, `.dat` nebo `.csv` = jedna hvězda. |
| **Zpracovat vše** | – | Znovu spočítá minima všech křivek ve složce (na pozadí, metodami z kap. 11.3). |
| **Sledovat složku** | vypnuto | Nové nebo přepsané soubory se zpracují automaticky 4 s po poslední změně (13.3). |
| **O−C vůči VSX** | zapnuto | Pro každou hvězdu se z VSX stáhne efemerida a určí se p/s, číslo cyklu E a O−C. Dotazy se pamatují. |
| **Zobrazit** | všechny hvězdy | Filtr karet: *všechny hvězdy*, *s minimem*, *bez minima*, *chyby*. |
| **hledat hvězdu…** | – | Zobrazí jen karty, jejichž jméno obsahuje text (bez ohledu na velikost písmen). |
| **Exportovat…** | – | Minima celého pole do textového souboru: hvězda, typ, T<sub>min</sub>, σ, p/s, O−C, E, N, soubor. |
| řádek stavu | – | Počet hvězd, kolik má minimum, čas posledního zpracování. |
| **Otevřít** (na kartě) | – | Založí projekt hvězdy (při jiné otevřené hvězdě se zeptá na uložení), přidá křivku jako sadu a nastaví periodu a epochu z VSX. |
| **→ O−C** (na kartě) | – | Přidá úplná minima do tabulky O−C otevřeného projektu (jen stejná hvězda). |

<div class="why">

**Proč a kdy – karta Pole / noc**

- **Kdy:** po každé noci, kdy fotometrický program (VYVAR) změřil celé pole. Místo otevírání desítek souborů jeden po druhém uvidíte během minuty, které hvězdy prošly minimem a zda je úplné.
- **Sledovat složku:** během pozorování – víte, kdy je minimum úplné a můžete přejít na jiný objekt. Prodleva 4 s zajišťuje, že program nečte soubor, který se ještě zapisuje.
- **O−C vůči VSX:** rychlé určení p/s a čísla cyklu a hrubá kontrola. Pro publikaci a analýzu O−C použijte vlastní aktuální efemeridu (BO CVn: VSX +42 min, TESS +0.9 min).
- **Otevřít:** u pochybných minim nebo hvězd, které chcete zpracovat do hloubky (fázový diagram, model, O−C).
- **Karta vs dialog Minima z celého pole:** karta pro přehled a sledování v noci, dialog pro kontrolu detailů jednotlivých minim a export.

</div>


## 13.2 Karty hvězd

| Barva rámečku | Význam |
|---|---|
| zelená | úplné minimum, metody se shodují |
| oranžová | minimum pochybné (metody se neshodují) nebo neúplné (jedna větev, okraj noci) |
| šedá | bez minima (hvězda se v noci nedostala do zákrytu) |
| červená | soubor nejde načíst |

Karta ukazuje jméno a typ (z hlavičky souboru), odznak **nové** u souborů zpracovaných při posledním běhu, mini křivku noci, čas minima ± chyba v minutách, p/s a O−C vůči VSX, počet bodů N.

<figure><img src="handbook_img/C02_pole_filtr.png"><figcaption>Obr. 13.2 – Zobrazit: „s minimem“ – jen hvězdy s úplným minimem.</figcaption></figure>

## 13.3 Sledování složky během noci

Volba **Sledovat složku**: program hlídá složku a každý nový nebo přepsaný soubor zpracuje 4 s po poslední změně (aby VYVAR stihl soubor dopsat). Přepočítávají se jen změněné soubory; smazaný soubor zmizí z karet. Běží‑li jiný výpočet, zpracování počká. Stav sledování zůstává i při změně jazyka nebo projektu. Typická noc: VYVAR průběžně zapisuje křivky, vy sledujete, která hvězda právě prochází minimem a zda už je úplné.

## 13.4 Minima z celého pole (dialog)

**Analýza → Minima z celého pole (složka křivek)…** dělá totéž co karta, ale v tabulce s detailem každého minima – vhodné pro kontrolu a export.

<figure><img src="handbook_img/C05_minima_pole.png"><figcaption>Obr. 13.3 – Minima z celého pole: 12 kandidátů minim v 9 souborech, 6 úplných. Vybraný řádek BO CVn: data, fit a okno měření; dole výpis metod a O−C vůči VSX (+42.2 min – zastaralá efemerida VSX).</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| tabulka | #, Hvězda, Typ, T min (~ = jen odhad neúplného minima), σ [min], p/s, O−C VSX [min], E, N, Hloubka, Rozptyl metod [min], Stav. Šedé řádky = neúplná minima. Klik = detail. |
| **O−C vůči VSX** | Zapne dotazy na efemeridu VSX. |
| **Vybrat složku a spočítat…** | Vybere složku a zpracuje všechny soubory. |
| **Přidat vybrané do O−C** | Vybraná minima do tabulky O−C otevřeného projektu. |
| **Exportovat…** | Tabulka do souboru. |
| **Zavřít** | Zavře dialog. |

<div class="ex"><b>Příklad – pole BO CVn.</b> BO CVn 2461154.40466 ± 0.40 min (s), FY CVn .45968 ± 3.48 min, GH CVn .39272 ± 3.09 min, FW CVn .37537 ± 1.60 min; ASASSN‑V J135757 a CSS J140918 pochybné; FU CVn, FZ CVn, NSVS 5096293 neúplné (okraj noci). Vůči efemeridě VSX má BO CVn O−C +42 min, vůči efemeridě z TESS (sektory 16–77) jen +0.9 min – pro O−C vždy používejte co nejaktuálnější efemeridu.</div>


# 14. Projekt, export, report a SWINGERsim

## 14.1 Projekt (.lcaproj)

| Akce | Menu | Zkratka |
|---|---|---|
| Nový projekt | Soubor → Nový projekt | Ctrl+N |
| Otevřít | Soubor → Otevřít projekt… | Ctrl+O |
| Uložit / Uložit jako | Soubor → Uložit projekt / Uložit projekt jako… | Ctrl+S |

Projekt je jeden textový soubor JSON s příponou `.lcaproj`. Obsahuje **všechny sady** (původní časy a hodnoty, chyby, příznak aktivní/neaktivní každého bodu, posuny, barvy, filtr, pozorovatele, historii úprav sady), **údaje o hvězdě** (jméno, RA/Dec, katalogová efemerida, typ), periodu a T0, model fáze, tabulku minim O−C a výsledek rozkladu. Body se nikdy nemažou, jen deaktivují (kromě tlačítka Smazat), takže lze cokoli vrátit. Historie Ctrl+Z žije jen v paměti; uložený projekt je vždy „aktuální stav“.

<div class="why">

**Proč a kdy – který výstup zvolit**

| Výstup | Kdy | Proč |
|---|---|---|
| Projekt `.lcaproj` | vždy, když chcete pokračovat | Jediný formát, který zachová vše – i neaktivní body, posuny a nastavení. Je to textový JSON, čitelný i za deset let. |
| Export aktivních dat (CSV) | předání křivky jinému programu nebo kolegovi | Jen očištěná data ve finálním časovém systému, bez nutnosti mít LCs_analysis. |
| Protokoly STEP/SILICUPS | práce v těchto programech | Jejich formát hlavičky, jeden soubor na sadu. |
| Report HTML | dokumentace, sdílení, archiv k publikaci | Jeden soubor se všemi grafy a čísly, otevře se kdekoli bez programu. |
| Export O−C / minim | odeslání do O−C Gate, VarAstro, článku | Tabulka časů s chybami a typy – to, co databáze chtějí. |
| SWINGERsim | dynamický model násobné soustavy | Viz 14.5. |

</div>


## 14.2 Export aktivních dat

**Soubor → Exportovat aktivní data (CSV)…** zapíše jen aktivní body zahrnutých sad s efektivním časem a hodnotou (po posunech, trendu a převodu času) a časovým systémem v hlavičce. Pro předání očištěné křivky, archiv k publikaci nebo vlastní skript.

## 14.3 Protokoly pro STEP a SILICUPS

**Soubor → Exportovat sady jako protokoly (STEP/SILICUPS)…** zeptá se na složku a pro každou sadu vytvoří textový soubor s hlavičkou

```
# Unit: mag
# Time system: BJD_TDB
# Filter: Clear
2461154.31234  12.3456  0.0042
```

Jeden soubor slouží oběma programům (SILICUPS hlavičku s `#` ignoruje).

## 14.4 HTML report hvězdy (Ctrl+R)

**Soubor → Report hvězdy (HTML)…** vytvoří jediný samostatný soubor (obrázky vložené, nepotřebuje internet) a otevře ho v prohlížeči. Obsahuje: souhrn (perioda, typ, počet bodů, rozsah, počet minim), hvězdu, tabulku sad a graf světelné křivky, periodu a fázový diagram s modelem, parametry modelu zákrytů, graf O−C s modelem a parametry, tabulku minim a historii úprav. Do PDF: v prohlížeči Ctrl+P → Uložit jako PDF.

<figure><img src="handbook_img/F01_report.png" style="max-width:700px"><figcaption>Obr. 14.1 – Začátek HTML reportu Y Cyg.</figcaption></figure>

## 14.5 SWINGERsim: export a zpětné načtení modelu

SWINGERsim je N‑body simulátor násobných hvězdných soustav (trojhvězdy, 2+2). Na rozdíl od analytického LTTE počítá skutečnou gravitační dynamiku: precesi dráhy vnitřního páru, změny sklonu (a tedy hloubky zákrytů), dynamické rušení třetím tělesem. **Kde:** karta O−C → SWINGERsim (export / model)…, nebo Soubor → SWINGERsim.

<figure><img src="handbook_img/B14_swinger.png" style="max-width:520px"><figcaption>Obr. 14.2 – Dialog Propojení se SWINGERsim.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Složka** + **…** | – | Kam se soubory zapíšou. |
| **Název souborů** | jméno hvězdy | Základ názvů souborů. |
| **Pár (dvojhvězda)** | A | Označení páru v SWINGERsim (A, B). |
| **Přidat minima do existující tabulky (druhý pár 2+2)** | vypnuto | Minima se připíší k existujícímu souboru minim (druhý pár kvadrupletu z jiného projektu nebo z Rozkladu). Kostra YAML se pak napíše pro oba páry: křivky a excentricita prvního páru z dřívější kostry zůstanou. |
| **Exportovat i světelnou křivku** | zapnuto | Zapíše soubory `lc_…csv` – jeden na každý filtr a expozici (viz níže). |
| **Binování křivky [min]** | 0 | Spojí vždy $n$ = šířka/expozice sousedních bodů bez mezery do jednoho (stejné váhy, neúplné skupiny vypadnou). 0 = bez binování. Sady s neznámou expozicí se nebinují. |
| **Jen okna kolem minim ± (fáze, 0 = vše)** | 0 | Vypustí mimozákrytové části (např. 0.05 = ±0.05 fáze kolem p i s). |
| **Vytvořit kostru konfigurace fit YAML** | zapnuto | Zapíše `…_fit.yaml` – jen když vznikla tabulka minim (bez ní ji SWINGERsim nepřečte). |
| **Perioda druhého páru (2+2, 0 = trojhvězda)** | 0 | Nenulová = kostra pro 2+2. |
| **Exportovat** | – | Zapíše soubory a vypíše souhrn: počet minim, každý soubor křivky s filtrem, expozicí a `n_sub`, vynechané sady a sady s neznámou expozicí. |
| **Načíst model SWINGERsim do O−C…** | – | Načte výsledek simulátoru (jen páru zvoleného v poli **Pár**), převede jeho časy z BJD<sub>TDB</sub> do časového systému sad a zobrazí ho v grafu O−C fialově. |
| **Zavřít** | – | Zavře dialog. |

| Soubor | Obsah | Formát |
|---|---|---|
| `minima_<název>.csv` | tabulka minim (fit.minima) | `pair,type,time,sigma,source,method` + `# time_system: …` (BJD<sub>TDB</sub>, pokud jdou časy převést) |
| `lc_…_<filtr>_<E>min.csv` | světelná křivka (fit.lc), jeden soubor na filtr a expozici $E$; celé jméno `lc_<název>_<pár>_<filtr>_<E>min.csv` | `time,flux,sigma,segment`, čas BJD<sub>TDB</sub>, tok normovaný mediánem každé sady, segment = sada |
| `<název>_fit.yaml` | kostra konfigurace | topologie, `run.t_max_yr`, dráhy, odkazy na soubory (každá křivka se svým `band`, `exposure_min`, `n_sub`), stage1, zakomentovaný blok stage2 |

Sloupec `method` říká, jak čas minima vznikl: `LCA:night:kvw+mik…` (minimum z jedné noci – vážený průměr uvedených metod), `LCA:eb-model` (model zákrytů), `LCA:p+s mean` (průměr primárního a sekundárního), `LCA:<metoda>` ze sloupce importované tabulky, jinak `LCs_analysis`. Minima musí mít stejný časový systém jako zahrnuté sady; když se sady liší (např. BJD<sub>TDB</sub> a HJD), dialog tabulku minim ani konfiguraci nezapíše a vyzve k převodu (Úpravy → Převod časového systému…).

**Časový systém.** Časy minim se při zápisu převedou na BJD<sub>TDB</sub>, kdykoli to jde (HJD<sub>UTC</sub> a JD<sub>UTC</sub> potřebují souřadnice hvězdy, BTJD je jen posun). Do `fit.time_system` kostry jde vždy systém z hlavičky zapsané tabulky, takže SWINGERsim časy nepřevádí podruhé. Bez souřadnic zůstanou HJD<sub>UTC</sub> nebo JD<sub>UTC</sub> a SWINGERsim pak potřebuje `fit.coordinates`. (Do verze 0.19 dostala kostra u dat v HJD se souřadnicemi `time_system: HJD_UTC` k časům už převedeným na BJD; SWINGERsim je převedl podruhé a minima byla o 69 s posunutá.)

### Filtry a expozice křivek

Jeden záznam `fit.lc` v SWINGERsim má **jeden filtr** a **jednu dobu expozice** `exposure_min`, přes kterou SWINGERsim model rozmaže (průměr `n_sub` bodů modelu v expozici). Proto se sady zapisují do souborů podle dvojice (filtr, expozice).

| Filtr sady | Filtr SWINGERsim |
|---|---|
| `TESS`, `T` | `TESS` |
| `U`, `B`, `V` (velká písmena) | `U`, `B`, `V` (Johnson) |
| `R`, `Rc`, `I`, `Ic` | `R`, `I` (Cousins) |
| `G`, `BP`, `RP` ze zdroje Gaia | `Gaia_G`, `Gaia_BP`, `Gaia_RP` |
| Kepler `Kp` (nebo zdroj Kepler) | `Kepler` |
| `g r i z y` ze zdroje Pan‑STARRS, `PS1_g` … | `PS_g` … `PS_y` |
| `u g r i z` ze zdroje SDSS, `SDSS_u` … | `SDSS_u` … `SDSS_z` |
| ostatní (ZTF, ASAS‑SN `g`, ATLAS `c o`, bez filtru `CV`, malá písmena bez zdroje) | sada se **vynechá** – SWINGERsim tento filtr nezná |

Malá písmena `u g r i z y` jsou filtry Sloan nebo Pan‑STARRS jen u dat z těchto přehlídek; ZTF a ASAS‑SN mají jiné propustnosti, a proto se nepřevádějí. Filtry Kepler, SDSS a Pan‑STARRS zná SWINGERsim od zavedení modelových atmosfér MIST; v kostře YAML je řádek `# stellar_model: {atmosphere: mist}`, který je zapne (doporučeno pro hvězdy různých teplot).

**Expozice bodu** je doba, přes kterou je jeden bod průměrem světla. U TESS a Kepler ji program vyplní sám z hlavičky FITS (`TIMEDEL`, kadence: snímky 2 s / 6 s se sčítají po celou kadenci): SPOC 120 s nebo 20 s, FFI 1800, 600 nebo 200 s, Kepler LC 1765.5 s. U vlastních dat a ostatních přehlídek je neznámá – zadejte ji ve **Vlastnostech sady** (kap. 2). Neznámá expozice se zapíše jako 0 (model bez rozmazání) a dialog na to upozorní.

**Binování se známým oknem.** Průměr $n$ sousedních expozic bez mezery je průměr světla od začátku první do konce poslední expozice, tedy přes okno

$$
W = (t_n - t_1) + E,
$$

kde $E$ je expozice a $t_1, t_n$ časy prvního a posledního bodu skupiny; u TESS a Kepler (expozice = kadence) přesně $W = nE$. Proto se body spojují s **rovnými vahami** (vážený průměr by okno zdeformoval) a jen celé skupiny $n = \mathrm{round}(\text{šířka}/E)$ bodů bez mezery (rozdíl časů > 1.5 kadence = mezera). Čas binovaného bodu je průměr časů skupiny = střed okna. Do YAML jde `exposure_min` = $W$ (medián skupin) a

$$
n_\mathrm{sub} = \min\bigl(15,\ \max(1,\ \lceil W / 2\ \mathrm{min}\rceil)\bigr),
$$

tj. body modelu nejvýš 2 min od sebe (15 je horní mez SWINGERsim). Chyba binovaného bodu je

$$
\sigma = \max\Bigl(\sqrt{\textstyle\sum\sigma_i^2}/n,\ s/\sqrt n\Bigr),\qquad s^2 = \frac{\sum_i r_i^2}{n - k - 1},
$$

kde $r_i$ jsou odchylky bodů skupiny od přímky ($k = 1$, 4–5 bodů) nebo paraboly ($k = 2$, od 6 bodů) v čase; u 2–3 bodů platí jen formální chyby. Druhý člen chrání před podhodnocenými formálními chybami (červený šum, rozptyl navíc), ale nezapočítá sklon a zakřivení větve zákrytu – ty nejsou šum. (Do verze 0.19 byl $s$ rozptyl kolem průměru: ve větvích zákrytu tak vycházela chyba až 4.4× větší než formální a body větví, které nesou informaci o čase, měly ve fitu asi 20× menší váhu.)

Magnitudy se převádějí na normovaný tok

$$
F_i = 10^{-0.4\,(m_i - \tilde m)},\qquad \sigma_{F,i} = 0.4\ln 10\;F_i\,\sigma_{m,i}\approx 0.921\,F_i\,\sigma_{m,i}
$$

($\tilde m$ medián magnitud sady). Bez chyb se šum odhadne z rozptylu sousedních bodů $1.4826\,\mathrm{MAD}(\Delta m)/\sqrt2$. Minima bez chyby SWINGERsim vynechá (σ ≤ 0) – dialog upozorní.

Kostra YAML: 1 pár → `topology: custom`, `hierarchy: {out: [A, m3], A: [m1, m2]}`; 2 páry → `topology: "2+2"`. Perioda vnitřního páru z efemeridy, excentricita z fitu O−C exportovaného páru (e > 0 → do stage1 i `apsidal`; patří páru zvolenému v poli **Pár**), P₃ z fitu LTTE (jinak 1000 d s TODO). **Hmotnosti jsou zástupné (1.0, TODO)** – doplňte je před `swingersim fit`. Souřadnice jdou do `fit.coordinates`.

`swingersim fit` bez dalšího běží **stage 1** (analytické O−C každého páru) a fituje jen minima. Světelné křivky (`fit.lc`) a společný N‑body model použije až **stage 2**. Kostra proto obsahuje zakomentovaný blok

```yaml
  # stage2:
  #   bjd_t0: 2458799.0             # BJD_TDB of t = 0, before the first minimum and light-curve point
  #   anchor: true
  #   free: [orbits.A.P, orbits.A.M0, orbits.out.P, orbits.out.e, orbits.out.omega, orbits.out.M0]
```

s `bjd_t0` den před prvním minimem nebo bodem křivky, a řádek `run: {t_max_yr: …}` – konec N‑body integrace (po posledním minimu a předpovědích), který stage 2 vyžaduje. Po doplnění hmotností a odkomentování bloku běží `swingersim fit <soubor>` jako stage 2. Seznam volných parametrů je jen výchozí návrh; jeho volbu, kotvení a další kroky popisuje příručka SWINGERsim (kapitola *Stage 2: the joint N‑body model*).

Zpětné načtení čte `stage1_oc.csv` (model = time − residual_d), `stage2_residuals.csv` (model_bjd), `stage1_predictions.csv` (time_bjd_tdb) i `stage2_predictions.csv` (bjd_tdb); jiné tabulky SWINGERsim (astrometrie, radiální rychlosti) odmítne – nemají sloupce `pair` a `type`. Časy modelu jsou v BJD<sub>TDB</sub> a před zobrazením se převedou do časového systému sad (jinak by u dat v HJD ležel model o ~1 min vedle). Ověření řetězce: umělá trojhvězda s P₃ = 1500 d a LTTE 518 s → SWINGERsim stage1 dal P₃ = 1499.5 ± 1.6 d, K = 516.6 s. Ověření verze 1.0.0‑beta: umělá zákrytová dvojhvězda s LTTE (TESS 2 min, dva sektory) → minima z modelu zákrytů −1.3 ± 6.8 s proti skutečným časům (udaná chyba 8 s); export → SWINGERsim stage 1 → `stage1_oc.csv` a `stage1_predictions.csv` zpět do O−C se shodou 0.0 s; odkomentovaná kostra spustí stage 2.

Ověření expozice (v0.19.1): křivka soustavy 2+2 z příkladů SWINGERsim, spočtená jako 2min body (sada TESS 120 s) a 10min body (FFI 600 s), exportovaná s binováním 10 min. SWINGERsim s `exposure_min: 10`, `n_sub: 5` z exportu se s daty shoduje do 4.4·10⁻⁶ relativního toku (s `n_sub` 15 do 4·10⁻⁷); model bez rozmazání se liší až o 1.5·10⁻⁴ (hloubka zákrytu 3 %).

<div class="why">

**Proč a kdy – SWINGERsim**

- **Kdy:** když analytické LTTE nestačí – třetí těleso blízko (poměr P₃/P malý, dynamické rušení), mění se hloubka zákrytů (precese a změna sklonu), nebo jde o 2+2, kde oba páry obíhají kolem společného těžiště.
- **Proč binování a „jen okna kolem minim“:** N‑body fit je náročný; mimozákrytové části nesou málo informace o časování. Vypuštěním a binováním se fit zrychlí řádově bez ztráty přesnosti – pokud model zná okno bodu, proto binování skupin se známou expozicí.
- **Proč jeden soubor na filtr a expozici:** hloubka zákrytu závisí na filtru (barvy složek) a tvar minima na expozici. Model s jinou expozicí, než mají data, zkreslí sklon a poloměry; 30min body FFI brané jako okamžité zplošťují minima.
- **Proč kostra YAML s TODO:** hmotnosti z fotometrie určit nejde. Program je nevymýšlí – musíte je doplnit z literatury nebo spektroskopie.
- **Načíst model zpět:** porovnáte N‑body model s naměřeným O−C v jednom grafu, včetně předpovědi do budoucna.

</div>


## 14.6 Ostatní nastavení

| Prvek | Kde | Co dělá |
|---|---|---|
| **Počet jader CPU…** | Analýza | Kolik procesů používají paralelní výpočty (robustní analýza, bootstrap, rozklad). Výchozí = všechna jádra (lze přepsat i proměnnou prostředí LCA_WORKERS); 1 = bez paralelizace. |
| **Jazyk** (Čeština / English) | Zobrazení | Přepne celé rozhraní; projekt i výsledky zůstanou. |
| **Zobrazovat návody na kartách** | Zobrazení | Zapne/vypne modré panely s návodem nahoře na kartách. |
| **O aplikaci** | Nápověda | Verze programu. |

<div class="why">

**Počet jader:** výchozí „všechna“ je nejrychlejší. Snižte ho, když chcete na počítači během dlouhého výpočtu (rozklad, bootstrap) pracovat na něčem jiném, nebo když dochází paměť.

</div>


## 14.7 Doporučený postup pro publikaci minim

1. Změřte minima (kap. 10–11, nebo Pole / noc v kap. 13) a zkontrolujte vyřazená.
2. Uložte projekt (Ctrl+S) – archiv všeho včetně neaktivních bodů.
3. Ctrl+R – HTML report jako dokumentace.
4. Export O−C nebo protokoly – pro odeslání do O−C Gate / VarAstro.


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


# 16. Slovník, zkratky, literatura a řešení problémů

## 16.1 Slovník pojmů

| Pojem | Vysvětlení |
| --- | --- |
| **Alias** | Falešný vrchol periodogramu vzniklý vzorkováním (denní 1 c/d, mezi sektory TESS, roční). Rozdíl frekvencí = frekvence vrcholu spektrálního okna. |
| **Amplituda** | Velikost změny jasnosti (u sinusovky polovina rozdílu maximum–minimum). Viz kap. Z.5. |
| **Apsidy, stáčení apsid** | Rotace přímky apsid excentrické dráhy (relativita + slapové deformace). Projeví se protiběžným O−C primárních a sekundárních minim s periodou U. |
| **β (beta) faktor** | Korekce na červený (korelovaný) šum: poměr skutečného rozptylu binovaných reziduí k očekávanému pro bílý šum (Pont 2006). Násobí chyby. |
| **BIC** | Bayesovské informační kritérium, N ln(RSS/N) + k ln N. Model s nižším BIC je lepší; ΔBIC > 10 je silný doklad. Penalizuje počet parametrů. |
| **Binování** | Zprůměrování sousedních bodů do jednoho (bin = časový úsek). Sníží šum, rozmaže rychlé změny. |
| **Bisektor** | Střed úsečky spojující body stejné výšky na sestupné a vzestupné větvi minima. Pro symetrické minimum svislý. |
| **BJD_TDB** | Barycentrické juliánské datum v čase TDB. Standard pro časování (Eastman 2010). Liší se od HJD_UTC až o ≈ 1 min. |
| **Bootstrap (blokový)** | Odhad chyby opakovaným převzorkováním reziduí po blocích, aby se zachovala jejich korelace. |
| **c/d** | Cyklů za den, jednotka frekvence (f = 1/P). |
| **Červený / bílý šum** | Bílý šum: náhodné odchylky nezávislé bod od bodu, průměrováním klesá. Červený: pomalé souvislé odchylky (mraky, skvrny, přístroj), průměrováním neklesá; měří se faktorem β. |
| **Cross-validace (CV)** | Model se fituje na části dat a testuje na zbytku (u nás 5 časových bloků). Brání přefitování. |
| **Detrend** | Odstranění pomalé změny (polynom, spline, GP) nesouvisející s proměnností hvězdy. |
| **e cos ω** | Projekce excentricity; určuje posun sek. minima: φII − 0.5 ≈ (2/π) e cos ω. |
| **EA / EB / EW** | Algol (ostré minima, konstantní mimo zákryt) / β Lyr (spojitá změna, různé hloubky) / W UMa (kontaktní, téměř stejná minima). |
| **Efemerida** | Předpis pro čas minima: T = T0 + P·E (lineární), případně s dalšími členy. |
| **Epocha E** | Pořadové číslo cyklu od T0. Sekundární minimum má E + 0.5 (nebo + φII). |
| **Excentricita e** | Protáhlost dráhy: 0 = kruh, blízko 1 = velmi protáhlá elipsa. Projeví se posunem sekundárního minima z fáze 0.5. |
| **Extinkce** | Zeslabení světla v zemské atmosféře; roste, když hvězda klesá k obzoru. V noci vytváří trend. |
| **FAP** | False Alarm Probability: pravděpodobnost, že tak silný vrchol vznikne z čistého šumu. |
| **Fáze φ** | Zlomková část (t − T0)/P, 0 až 1. |
| **Fázový diagram** | Graf jasnosti podle fáze – všechna měření poskládaná do jednoho cyklu. Hlavní kontrola periody. |
| **Fit (proložení)** | Hledání parametrů modelu, při kterých model nejlépe sedí na data (nejmenší čtverce). |
| **Frekvence f** | Počet cyklů za den, f = 1/P, jednotka c/d. |
| **GLS** | Zobecněný Lomb–Scargle (Zechmeister & Kürster 2009): fit sinusovky s konstantou a vahami. |
| **Harmonické** | Násobky základní frekvence (2f, 3f…), popisují nesinusový tvar křivky. |
| **Hloubka minima** | O kolik magnitud (nebo jaký podíl toku) hvězda v zákrytu zeslábne. |
| **JD, HJD** | Juliánské datum (dny od roku 4713 př. n. l.); HJD = čas vztažený ke středu Slunce v UTC. |
| **Kadence** | Interval mezi dvěma po sobě jdoucími měřeními (TESS 2 min, 10 min…). |
| **Kontaminace** | Světlo sousedních hvězd v měřicí apertuře; zmenšuje hloubku zákrytů. |
| **KvW** | Metoda Kwee & van Woerden (1956) pro čas minima ze symetrie větví. |
| **LTTE / LiTE** | Light-travel time effect: zpoždění světla při oběhu dvojhvězdy kolem těžiště s třetím tělesem (Irwin 1952). |
| **MAD** | Medián absolutních odchylek; robustní míra rozptylu, σ ≈ 1.4826·MAD. |
| **Magnituda** | Logaritmická míra jasnosti; větší číslo = slabší hvězda. 1 mag ≈ 2.5× jiný tok, 5 mag = 100×. mmag = tisícina magnitudy. |
| **Medián** | Prostřední hodnota seřazených čísel; na rozdíl od průměru odolná vůči odlehlým bodům. |
| **Mikulášekův model** | Fenomenologický profil zákrytu (Mikulášek 2015) s parametry šířky, hloubky a špičatosti. |
| **Minimum primární / sekundární** | Hlubší zákryt (zakryta teplejší hvězda) / mělčí zákryt (zakryta chladnější hvězda). |
| **Model** | Matematický popis tvaru křivky s parametry (Fourierova řada, profil zákrytu, spline). |
| **NAV** | „New Algol Variable“ profil zákrytu (Andronov 2012). |
| **Nejmenší čtverce** | Metoda fitu: minimalizuje součet čtverců odchylek dat od modelu (s vahami 1/σ²). |
| **Normalizace (zarovnání)** | Sjednocení nulových bodů různých sad, aby na sebe křivky navazovaly. |
| **Nulový bod** | Hladina (posun) měření jedné sady; liší se mezi přístroji, filtry, nocemi a sektory. |
| **Nyquistova frekvence** | Nejvyšší frekvence, kterou lze z daného vzorkování zjistit: polovina počtu měření za den. |
| **O−C** | Observed minus Calculated: rozdíl změřeného a předpovězeného času minima. |
| **Odlehlý bod** | Měření zjevně mimo ostatní (mrak, kosmické záření). Program ho deaktivuje, nemaže. |
| **PDM** | Phase Dispersion Minimization (Stellingwerf 1978): perioda s nejmenším rozptylem ve fázovém diagramu. |
| **Perioda P** | Doba jednoho cyklu změn jasnosti (u dvojhvězdy doba oběhu), ve dnech. |
| **Periodogram** | Graf, který pro každou zkoušenou frekvenci ukazuje, jak dobře s ní data dávají hladkou křivku. Vrchol = kandidát periody. |
| **ppt** | Parts per thousand – tisícina toku (promile); 1 ppt ≈ 1.086 mmag. |
| **Přefitování** | Model s příliš mnoha parametry, který kopíruje i šum; dobře sedí, ale špatně předpovídá. |
| **Prewhitening (předbělení)** | Postupné odečítání nalezených frekvencí a hledání dalších ve zbytku. |
| **Rayleighovo kritérium** | Dvě frekvence lze rozlišit, liší-li se aspoň o 1/T (T = délka dat); prakticky 1.5/T. |
| **Rezidua** | Data minus model. |
| **S/N** | Poměr amplitudy vrcholu k lokálnímu šumu v periodogramu reziduí; S/N ≥ 4 pro skutečný mód (Breger 1993). |
| **Sada (dataset)** | Skupina měření jednoho zdroje / noci / filtru / sektoru se společným nulovým bodem. |
| **Sektor TESS** | ≈ 27 denní úsek pozorování TESS, dva oběhy družice s mezerou uprostřed. |
| **σ (sigma)** | Chyba (nejistota) měření nebo výsledku; skutečná hodnota leží s pravděpodobností ≈ 68 % v intervalu ±1σ. |
| **Spektrální okno** | Periodogram samotného vzorkování; ukazuje, kde budou aliasy. |
| **Spline (periodický)** | Po částech kubický polynom navazující na sebe hladce; u nás s adaptivními uzly. |
| **Srovnávací hvězda** | Hvězda stálé jasnosti v zorném poli, vůči které se měří proměnná (diferenciální fotometrie). |
| **Světelná křivka** | Graf jasnosti hvězdy v závislosti na čase. |
| **T0** | Referenční okamžik (epocha) – čas jednoho primárního minima, od kterého se počítají cykly. |
| **Trend** | Pomalá změna jasnosti nepocházející z hvězdy (extinkce, přístroj); odstraňuje se odečtením polynomu. |
| **U** | Perioda stáčení apsid (roky). |
| **Zákrytová dvojhvězda** | Dvě hvězdy obíhající kolem sebe tak, že se z našeho pohledu vzájemně zakrývají. |
| **2+2** | Kvadruplet: dvě dvojhvězdy obíhající kolem společného těžiště. |

## 16.2 Zkratky přehlídek a katalogů

| Zkratka | Význam |
| --- | --- |
| TESS, SPOC, TESS-SPOC, QLP | družice TESS a její zpracování (2 min / FFI / Quick-Look Pipeline) |
| Kepler LC / SC | Kepler long cadence 30 min / short cadence 1 min |
| ZTF | Zwicky Transient Facility (g, r, i), data IRSA |
| ASAS-SN | All-Sky Automated Survey for Supernovae (V, g), Sky Patrol |
| Gaia DR3 | epochová fotometrie G, BP, RP |
| VSX | AAVSO Variable Star Index (typ, perioda, epocha) |
| GCVS | Obecný katalog proměnných hvězd |
| SIMBAD, VizieR | databáze CDS Štrasburk |
| O−C Gate, VarAstro | databáze minim ČAS / B.R.N.O. (var.astro.cz) |
| VYVAR | Milanova fotometrická pipeline (výstup = křivky jedné noci) |

## 16.3 Literatura

**Hledání period**

- Lafler J., Kinman T. D. (1965), ApJS 11, 216: metoda LK.
- Deeming T. J. (1975), Ap&SS 36, 137: Fourierova analýza nerovnoměrných dat, spektrální okno.
- Stellingwerf R. F. (1978), ApJ 224, 953: PDM.
- Roberts D. H., Lehár J., Dreher J. W. (1987), AJ 93, 968: CLEAN.
- Schwarzenberg-Czerny A. (1989), MNRAS 241, 153: AoV.
- Schwarzenberg-Czerny A. (1991), MNRAS 253, 198: chyby period, korelovaná rezidua.
- Schwarzenberg-Czerny A. (1996), ApJ 460, L107: multiharmonická AoV / ANOVA.
- Kovács G., Zucker S., Mazeh T. (2002), A&A 391, 369: BLS.
- Zechmeister M., Kürster M. (2009), A&A 496, 577: GLS.
- Baluev R. V. (2008), MNRAS 385, 1279: FAP periodogramu.
- Mortier A. et al. (2015), A&A 573, A101: BGLS.

**Frekvenční analýza**

- Breger M. et al. (1993), A&A 271, 482: kritérium S/N ≥ 4.
- Montgomery M. H., O'Donoghue D. (1999), DSSN 13, 28: chyby frekvence, amplitudy a fáze.
- Lenz P., Breger M. (2005), CoAst 146, 53: Period04.

**Zákrytové dvojhvězdy a minima**

- Kwee K. K., van Woerden H. (1956), BAN 12, 327: časy minim.
- Andronov I. L. (2012), Astrophysics 55, 536: profil NAV.
- Mikulášek Z. (2015), A&A 584, A8: fenomenologický model křivek zákrytových dvojhvězd.
- Deeg H. J. (2021), Galaxies 9, 1: časování minim, přesnost metod.
- IJspeert L. W. et al. (2024), A&A: STAR SHADOW, analýza EB + pulzací.
- Southworth J. (2011), MNRAS 417, 2166: modelování EB z družicových dat.

**O−C, LTTE, apsidy**

- Irwin J. B. (1952), ApJ 116, 211: LTTE.
- Giménez A., García-Pelayo J. M. (1983), Ap&SS 92, 203: stáčení apsid.
- Harmanec P. et al. (2014), A&A 563, A120: Y Cyg.
- Kolář J. et al. (2025), MNRAS: kvadruplety 2+2 (S1 Cas, S3 Cas, S1 Cam).

**Šum a čas**

- Pont F., Zucker S., Queloz D. (2006), MNRAS 373, 231: červený šum, β.
- Winn J. N. et al. (2008), ApJ 683, 1076: β v časování tranzitů.
- Eastman J., Siverd R., Gaudi B. S. (2010), PASP 122, 935: BJD_TDB.

**Pulzace a další**

- Daszyńska-Daszkiewicz J. et al. (2020): pulzující složky dvojhvězd.
- Tran K. et al. (2013), ApJ 774, 81: anti-korelované O−C kontaktních dvojhvězd jako podpis skvrn.

## 16.4 Řešení problémů (FAQ)

**Periodogram ukazuje polovinu periody.** Typické pro EB/EW. Zapněte více harmonických (≥ 4), podívejte se na fázový diagram při 2P, nebo použijte Robustní analýzu, která P vs 2P rozhoduje sama (kap. 3–4).

**Vrchol přesně na 1 c/d nebo jeho okolí.** Denní alias pozemských dat. Zkontrolujte spektrální okno; skutečná frekvence je ta, která dává nejmenší rezidua ve fázovém diagramu.

**Fázový diagram je „rozmazaný“ jen v jedné sadě.** Nulový bod sady je posunutý: použijte Normalizaci sad (zarovnání mediánem nebo modelem, kap. 5.7).

**Data z TESS mají pomalé vlny 10–20 d.** Často systematika (rozptýlené světlo, ohřev). Test koherence po orbitách je odhalí; případně detrend po úsecích. Pozor: spline/GP pohltí i skutečnou rotaci.

**O−C má obrovský rozptyl (stovky minut).** T0 nejspíš padlo na sekundární minimum nebo je perioda o alias vedle. Program T0 zarovná automaticky; zkontrolujte typ p/s.

**Fit apsid nebo LTTE dává nesmyslnou periodu.** Málo dat nebo lokální minimum. Na LTTE potřebujete aspoň jeden celý oběh a ≥ 4 skupiny minim, na apsidy dost dlouhou řadu. Podívejte se na test stability a ΔBIC.

**Minimum z noci je označeno jako neúplné.** Chybí jedna větev, minimum je u okraje noci nebo je v jádru mezera. Takové minimum nelze spolehlivě změřit; program je vyřadí záměrně.

**Import zobrazuje divný časový systém.** Zkontrolujte hlavičku souboru (BJD_TDB, HJD, JD). Bez hlavičky nastavte systém ručně v náhledu importu; pro převod jsou nutné souřadnice hvězdy.

**VSX / SIMBAD nefunguje.** Výpadky serverů CDS a AAVSO se stávají. Program zkouší zrcadla a zálohu přes MAST; jinak zkuste později.

**Program je pomalý na Kepleru.** Zapněte více jader (Analýza → Počet jader), binování nad 200 tis. bodů je automatické.

**Omylem jsem smazal / deaktivoval body.** Ctrl+Z, nebo Ctrl+H a návrat do libovolného kroku. Úpravy → Obnovit sadu vrátí původní data.

**V terminálu se objevuje „Failed to create a precise timer“.** Neškodná hláška Qt, od v0.16.1 je filtrovaná.


