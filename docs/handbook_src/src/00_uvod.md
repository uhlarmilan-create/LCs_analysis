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

