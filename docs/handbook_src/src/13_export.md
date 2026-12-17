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
| **Exportovat i světelnou křivku** | zapnuto | Zapíše soubory `lc_…csv` – jeden na každý filtr a expozici (viz níže). |
| **Binování křivky [min]** | 0 | Spojí vždy $n$ = šířka/expozice sousedních bodů bez mezery do jednoho (stejné váhy, neúplné skupiny vypadnou). 0 = bez binování. Sady s neznámou expozicí se nebinují. |
| **Jen okna kolem minim ± (fáze, 0 = vše)** | 0 | Vypustí mimozákrytové části (např. 0.05 = ±0.05 fáze kolem p i s). |
| **Vytvořit kostru konfigurace fit YAML** | zapnuto | Zapíše `…_fit.yaml`. |
| **Perioda druhého páru (2+2, 0 = trojhvězda)** | 0 | Nenulová = kostra pro 2+2. |
| **Exportovat** | – | Zapíše soubory a vypíše souhrn: počet minim, každý soubor křivky s filtrem, expozicí a `n_sub`, vynechané sady a sady s neznámou expozicí. |
| **Načíst model SWINGERsim do O−C…** | – | Načte výsledek simulátoru a zobrazí ho v grafu O−C fialově. |
| **Zavřít** | – | Zavře dialog. |

| Soubor | Obsah | Formát |
|---|---|---|
| `minima_<název>.csv` | tabulka minim (fit.minima) | `pair,type,time,sigma,source,method` + `# time_system: BJD_TDB` |
| `lc_…_<filtr>_<E>min.csv` | světelná křivka (fit.lc), jeden soubor na filtr a expozici $E$; celé jméno `lc_<název>_<pár>_<filtr>_<E>min.csv` | `time,flux,sigma,segment`, čas BJD<sub>TDB</sub>, tok normovaný mediánem každé sady, segment = sada |
| `<název>_fit.yaml` | kostra konfigurace | topologie, dráhy, odkazy na soubory (každá křivka se svým `band`, `exposure_min`, `n_sub`), stage1 |

Sloupec `method` říká, jak čas minima vznikl: `LCA:night:kvw+mik…` (minimum z jedné noci – vážený průměr uvedených metod), `LCA:eb-model` (model zákrytů), `LCA:p+s mean` (průměr primárního a sekundárního), `LCA:<metoda>` ze sloupce importované tabulky, jinak `LCs_analysis`. Minima musí mít stejný časový systém jako zahrnuté sady; když se sady liší (např. BJD<sub>TDB</sub> a HJD), dialog tabulku minim nezapíše a vyzve k převodu (Úpravy → Převod časového systému…).

### Filtry a expozice křivek

Jeden záznam `fit.lc` v SWINGERsim má **jeden filtr** a **jednu dobu expozice** `exposure_min`, přes kterou SWINGERsim model rozmaže (průměr `n_sub` bodů modelu v expozici). Proto se sady zapisují do souborů podle dvojice (filtr, expozice).

| Filtr sady | Filtr SWINGERsim |
|---|---|
| `TESS`, `T` | `TESS` |
| `U`, `B`, `V` (velká písmena) | `U`, `B`, `V` (Johnson) |
| `R`, `Rc`, `I`, `Ic` | `R`, `I` (Cousins) |
| `G`, `BP`, `RP` ze zdroje Gaia | `Gaia_G`, `Gaia_BP`, `Gaia_RP` |
| ostatní (Kepler `Kp`, ZTF, ASAS‑SN `g`, Sloan `u g r i z`, ATLAS `c o`, bez filtru `CV`) | sada se **vynechá** – SWINGERsim tento filtr nezná |

Malá písmena `u g r i z` jsou filtry Sloan, ne Johnson-Cousins, a proto se nepřevádějí.

**Expozice bodu** je doba, přes kterou je jeden bod průměrem světla. U TESS a Kepler ji program vyplní sám z hlavičky FITS (`TIMEDEL`, kadence: snímky 2 s / 6 s se sčítají po celou kadenci): SPOC 120 s nebo 20 s, FFI 1800, 600 nebo 200 s, Kepler LC 1765.5 s. U vlastních dat a ostatních přehlídek je neznámá – zadejte ji ve **Vlastnostech sady** (kap. 2). Neznámá expozice se zapíše jako 0 (model bez rozmazání) a dialog na to upozorní.

**Binování se známým oknem.** Průměr $n$ sousedních expozic bez mezery je průměr světla od začátku první do konce poslední expozice, tedy přes okno

$$
W = (t_n - t_1) + E,
$$

kde $E$ je expozice a $t_1, t_n$ časy prvního a posledního bodu skupiny; u TESS a Kepler (expozice = kadence) přesně $W = nE$. Proto se body spojují s **rovnými vahami** (vážený průměr by okno zdeformoval) a jen celé skupiny $n = \mathrm{round}(\text{šířka}/E)$ bodů bez mezery (rozdíl časů > 1.5 kadence = mezera). Čas binovaného bodu je průměr časů skupiny = střed okna. Do YAML jde `exposure_min` = $W$ (medián skupin) a

$$
n_\mathrm{sub} = \min\bigl(15,\ \max(1,\ \lceil W / 2\ \mathrm{min}\rceil)\bigr),
$$

tj. body modelu nejvýš 2 min od sebe (15 je horní mez SWINGERsim). Chyba binovaného bodu je $\max\bigl(\sqrt{\textstyle\sum\sigma_i^2}/n,\ s/\sqrt n\bigr)$, $s$ = rozptyl bodů ve skupině.

Magnitudy se převádějí na normovaný tok

$$
F_i = 10^{-0.4\,(m_i - \tilde m)},\qquad \sigma_{F,i} = 0.4\ln 10\;F_i\,\sigma_{m,i}\approx 0.921\,F_i\,\sigma_{m,i}
$$

($\tilde m$ medián magnitud sady). Bez chyb se šum odhadne z rozptylu sousedních bodů $1.4826\,\mathrm{MAD}(\Delta m)/\sqrt2$. Minima bez chyby SWINGERsim vynechá (σ ≤ 0) – dialog upozorní.

Kostra YAML: 1 pár → `topology: custom`, `hierarchy: {out: [A, m3], A: [m1, m2]}`; 2 páry → `topology: "2+2"`. Perioda vnitřního páru z efemeridy, excentricita z modelu zákrytů (e > 0 → do stage1 i `apsidal`), P₃ z fitu LTTE (jinak 1000 d s TODO). **Hmotnosti jsou zástupné (1.0, TODO)** – doplňte je před `swingersim fit`. Souřadnice jdou do `fit.coordinates`.

Zpětné načtení čte `stage1_oc.csv` (model = time − residual_d), `stage2_residuals.csv` (model_bjd), `stage1_predictions.csv` (time_bjd_tdb) i `stage2_predictions.csv` (bjd_tdb). Ověření řetězce: umělá trojhvězda s P₃ = 1500 d a LTTE 518 s → SWINGERsim stage1 dal P₃ = 1499.5 ± 1.6 d, K = 516.6 s.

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
