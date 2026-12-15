# 3. Karta Přehled

Karta Přehled je „rozcestník“ projektu: ukazuje, co už je hotové, doporučí další krok a umí provést celou standardní analýzu zákrytové dvojhvězdy jedním tlačítkem.

<figure><img src="img/B01_prehled_auto.png"><figcaption>Obr. 3.1 – Přehled po automatickém postupu pro Y Cyg (5 sektorů TESS): souhrn periody, modelu zákrytů, počtu minim a nejlepšího modelu O−C.</figcaption></figure>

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

