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

<figure><img src="img/F01_report.png" style="max-width:700px"><figcaption>Obr. 14.1 – Začátek HTML reportu Y Cyg.</figcaption></figure>

## 14.5 SWINGERsim: export a zpětné načtení modelu

SWINGERsim je N‑body simulátor násobných hvězdných soustav (trojhvězdy, 2+2). Na rozdíl od analytického LTTE počítá skutečnou gravitační dynamiku: precesi dráhy vnitřního páru, změny sklonu (a tedy hloubky zákrytů), dynamické rušení třetím tělesem. **Kde:** karta O−C → SWINGERsim (export / model)…, nebo Soubor → SWINGERsim.

<figure><img src="img/B14_swinger.png" style="max-width:520px"><figcaption>Obr. 14.2 – Dialog Propojení se SWINGERsim.</figcaption></figure>

| Prvek | Výchozí | Co dělá |
|---|---|---|
| **Složka** + **…** | – | Kam se soubory zapíšou. |
| **Název souborů** | jméno hvězdy | Základ názvů souborů. |
| **Pár (dvojhvězda)** | A | Označení páru v SWINGERsim (A, B). |
| **Přidat minima do existující tabulky (druhý pár 2+2)** | vypnuto | Minima se připíší k existujícímu souboru minim (druhý pár kvadrupletu z jiného projektu nebo z Rozkladu). |
| **Exportovat i světelnou křivku** | zapnuto | Zapíše i soubor `lc_…csv`. |
| **Binování křivky [min]** | 0 | Vážené průměry v koších (0 = bez binování). |
| **Jen okna kolem minim ± (fáze, 0 = vše)** | 0 | Vypustí mimozákrytové části (např. 0.05 = ±0.05 fáze kolem p i s). |
| **Vytvořit kostru konfigurace fit YAML** | zapnuto | Zapíše `…_fit.yaml`. |
| **Perioda druhého páru (2+2, 0 = trojhvězda)** | 0 | Nenulová = kostra pro 2+2. |
| **Exportovat** | – | Zapíše soubory a vypíše souhrn (počet minim, bodů, varování). |
| **Načíst model SWINGERsim do O−C…** | – | Načte výsledek simulátoru a zobrazí ho v grafu O−C fialově. |
| **Zavřít** | – | Zavře dialog. |

| Soubor | Obsah | Formát |
|---|---|---|
| `minima_<název>.csv` | tabulka minim (fit.minima) | `pair,type,time,sigma,source,method` + `# time_system: BJD_TDB` |
| `lc_<název>_<pár>.csv` | světelná křivka (fit.lc) | `time,flux,sigma,segment`, čas BJD<sub>TDB</sub>, tok normovaný mediánem |
| `<název>_fit.yaml` | kostra konfigurace | topologie, dráhy, odkazy na soubory, stage1 |

Magnitudy se převádějí na normovaný tok

$$
F_i = 10^{-0.4\,(m_i - \tilde m)},\qquad \sigma_{F,i} = 0.4\ln 10\;F_i\,\sigma_{m,i}\approx 0.921\,F_i\,\sigma_{m,i}
$$

($\tilde m$ medián magnitud sady). Bez chyb se šum odhadne z rozptylu sousedních bodů $1.4826\,\mathrm{MAD}(\Delta m)/\sqrt2$. Minima bez chyby SWINGERsim vynechá (σ ≤ 0) – dialog upozorní.

Kostra YAML: 1 pár → `topology: custom`, `hierarchy: {out: [A, m3], A: [m1, m2]}`; 2 páry → `topology: "2+2"`. Perioda vnitřního páru z efemeridy, excentricita z modelu zákrytů (e > 0 → do stage1 i `apsidal`), P₃ z fitu LTTE (jinak 1000 d s TODO). **Hmotnosti jsou zástupné (1.0, TODO)** – doplňte je před `swingersim fit`. Souřadnice jdou do `fit.coordinates`.

Zpětné načtení čte `stage1_oc.csv` (model = time − residual_d), `stage2_residuals.csv` (model_bjd) i `*_predictions.csv` (bjd_tdb). Ověření řetězce: umělá trojhvězda s P₃ = 1500 d a LTTE 518 s → SWINGERsim stage1 dal P₃ = 1499.5 ± 1.6 d, K = 516.6 s.

<div class="why">

**Proč a kdy – SWINGERsim**

- **Kdy:** když analytické LTTE nestačí – třetí těleso blízko (poměr P₃/P malý, dynamické rušení), mění se hloubka zákrytů (precese a změna sklonu), nebo jde o 2+2, kde oba páry obíhají kolem společného těžiště.
- **Proč binování a „jen okna kolem minim“:** N‑body fit je náročný; mimozákrytové části nesou málo informace o časování. Vypuštěním a binováním se fit zrychlí řádově bez ztráty přesnosti.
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
