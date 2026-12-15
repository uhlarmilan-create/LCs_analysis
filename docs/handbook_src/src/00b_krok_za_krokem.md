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

<figure><img src="img/A13_model_zakrytu.png"><figcaption>Obr. K.1 – Karta Model zákrytů pro XY Cet po nafitování: vlevo nastavení, uprostřed data s modelem (bílá čára), rezidua a O−C jednotlivých minim, vpravo parametry modelu a tabulka minim.</figcaption></figure>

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

<figure><img src="img/A17_prehled_xycet.png"><figcaption>Obr. K.2 – Přehled po krocích K.2–K.6: karty Hvězda, Data, Periodogram a Fázový diagram jsou „hotovo“, doporučený další krok je nafitovat model zákrytů.</figcaption></figure>

## K.10 Vaše vlastní noc z dalekohledu

Pozorovali jste minimum dvojhvězdy a fotometrický program (např. VYVAR) vám dal textový soubor s časem, magnitudou a chybou. Postup:

1. **Soubor → Nový projekt**, na kartě **Hvězda** vyhledejte hvězdu (kvůli souřadnicím a efemeridě).
2. **Soubor → Importovat data…** a vyberte soubor. V dialogu (obr. 5.2) zkontrolujte hlavně **Časový systém** – musí odpovídat tomu, co zapsal váš program (VYVAR: BJD<sub>TDB</sub>, program ho pozná sám). Dole v **Načtené hodnoty** zkontrolujte, že čas, jasnost a chyba jsou ve správných sloupcích.
3. Na kartě **Data** si prohlédněte noc. Odlehlé body (mrak, letadlo) označte tažením s klávesou Shift – deaktivují se.
4. Na kartě **Hvězda** klikněte **Použít periodu a epochu z VSX/GCVS** (nebo zadejte efemeridu ručně na kartě O−C do polí T0 a P). Pak na kartě **O−C** klikněte **Převzít z fázového diagramu** a **Minima z nocí…**.
5. V dialogu uvidíte nalezené minimum, jeho čas, chybu v minutách a stav (obr. 11.2). Stav **úplné** = minimum má obě větve a metody se shodují. **Neúplné** (jen jedna větev, okraj noci) do O−C nepatří – změřený čas by byl posunutý.
6. Klikněte **Přidat všechna spolehlivá do O−C** a výsledek exportujte.

<figure><img src="img/C04_minima_noc.png" style="max-width:820px"><figcaption>Obr. K.3 – Dialog Minima z nocí pro BO CVn (noc 23./24. 4. 2026): jedno úplné minimum s chybou 0.4 min, změřené pěti metodami.</figcaption></figure>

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
