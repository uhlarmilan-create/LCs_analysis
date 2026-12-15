# 13. Karta Pole / noc

Při pozorování pole změří fotometrický program (např. VYVAR) křivky desítek hvězd najednou. Karta **Pole / noc** je zpracuje všechny: každá hvězda dostane kartu s mini křivkou, minimem s chybou a O−C vůči efemeridě VSX.

<figure><img src="img/C01_pole.png"><figcaption>Obr. 13.1 – Pole BO CVn, noc 23./24. 4. 2026 (VYVAR, 9 hvězd, 60 s, bez filtru). Zelený rámeček = úplné minimum, oranžový = pochybné nebo neúplné. Žlutá čára = změřené minimum, šedá čárkovaná = odhad neúplného minima.</figcaption></figure>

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

<figure><img src="img/C02_pole_filtr.png"><figcaption>Obr. 13.2 – Zobrazit: „s minimem“ – jen hvězdy s úplným minimem.</figcaption></figure>

## 13.3 Sledování složky během noci

Volba **Sledovat složku**: program hlídá složku a každý nový nebo přepsaný soubor zpracuje 4 s po poslední změně (aby VYVAR stihl soubor dopsat). Přepočítávají se jen změněné soubory; smazaný soubor zmizí z karet. Běží‑li jiný výpočet, zpracování počká. Stav sledování zůstává i při změně jazyka nebo projektu. Typická noc: VYVAR průběžně zapisuje křivky, vy sledujete, která hvězda právě prochází minimem a zda už je úplné.

## 13.4 Minima z celého pole (dialog)

**Analýza → Minima z celého pole (složka křivek)…** dělá totéž co karta, ale v tabulce s detailem každého minima – vhodné pro kontrolu a export.

<figure><img src="img/C05_minima_pole.png"><figcaption>Obr. 13.3 – Minima z celého pole: 12 kandidátů minim v 9 souborech, 6 úplných. Vybraný řádek BO CVn: data, fit a okno měření; dole výpis metod a O−C vůči VSX (+42.2 min – zastaralá efemerida VSX).</figcaption></figure>

| Prvek | Co dělá |
|---|---|
| tabulka | #, Hvězda, Typ, T min (~ = jen odhad neúplného minima), σ [min], p/s, O−C VSX [min], E, N, Hloubka, Rozptyl metod [min], Stav. Šedé řádky = neúplná minima. Klik = detail. |
| **O−C vůči VSX** | Zapne dotazy na efemeridu VSX. |
| **Vybrat složku a spočítat…** | Vybere složku a zpracuje všechny soubory. |
| **Přidat vybrané do O−C** | Vybraná minima do tabulky O−C otevřeného projektu. |
| **Exportovat…** | Tabulka do souboru. |
| **Zavřít** | Zavře dialog. |

<div class="ex"><b>Příklad – pole BO CVn.</b> BO CVn 2461154.40466 ± 0.40 min (s), FY CVn .45968 ± 3.48 min, GH CVn .39272 ± 3.09 min, FW CVn .37537 ± 1.60 min; ASASSN‑V J135757 a CSS J140918 pochybné; FU CVn, FZ CVn, NSVS 5096293 neúplné (okraj noci). Vůči efemeridě VSX má BO CVn O−C +42 min, vůči efemeridě z TESS (sektory 16–77) jen +0.9 min – pro O−C vždy používejte co nejaktuálnější efemeridu.</div>
