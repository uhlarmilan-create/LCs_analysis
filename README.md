# LCs_analysis

**Desktop application for analysing light curves of variable stars** – period search, phase diagrams,
eclipsing‑binary models, times of minima and O−C diagrams, with data from your own telescope or from
TESS, Kepler, ZTF, ASAS‑SN and other surveys.

Version **1.0.0-beta** · Python · PySide6 (Qt) + pyqtgraph · user interface in **Czech and English** · [MIT License](LICENSE)

📘 **User handbook (Czech):** [PDF](docs/LCs_analysis_Handbook_CZ.pdf) ·
[HTML (single file, download and open)](docs/LCs_analysis_Handbook_CZ.html) ·
[Markdown (readable on GitHub)](docs/LCs_analysis_Handbook_CZ.md)

*[Česky níže ↓](#česky)*

![Overview tab with the automatic workflow](docs/handbook_img/B01_prehled_auto.png)

---

## What it does

| Area | Features |
|---|---|
| **Data** | Import of text/CSV, AAVSO and AAVSO Extended files; observation sets with colour, filter and offsets; detrending (polynomial, spline, per segment), outliers in robust σ, binning, normalisation and alignment of sets; time systems JD / HJD / BJD_TDB / BTJD / MJD. Points are never deleted silently – only deactivated, with full **Undo/Redo (Ctrl+Z/Y)** and **edit history (Ctrl+H)**. |
| **Catalogues & surveys** | Star lookup in VSX, GCVS, SIMBAD, Gaia; download of TESS, Kepler, ZTF, ASAS‑SN, Gaia, SuperWASP, Pan‑STARRS and ATLAS light curves (local cache in `~/.lca_cache/`). |
| **Period search** | GLS (single and multi‑harmonic), ANOVA, BGLS, DFT, PDM, AoV, Lafler‑Kinman, BLS, CLEAN; spectral window, FAP, period uncertainty (least squares, peak width, bootstrap), permutation significance test. |
| **Robust analysis (F6)** | Runs several methods at once, tests P/2, P and 2P, chooses the number of harmonics with BIC and decides by block cross‑validation. |
| **Phase diagram** | Fine period slider, Fourier / spline / eclipse model, residuals, “residuals as a new set”. |
| **Frequencies** | Prewhitening in the style of Period04: simultaneous non‑linear fit, SNR, harmonics and combinations. |
| **Eclipse model (F7)** | Phenomenological eclipsing‑binary model (Mikulášek 2015), fit of P and T0, times of minima with realistic errors (bootstrap, red‑noise β factor). |
| **O−C (F8)** | Linear and quadratic ephemeris, light‑time effect (Irwin), apsidal motion (exact Kepler solution), BIC model comparison, bootstrap; predictions of minima. |
| **Decomposition (F9)** | Splits complex systems into components (2+2 quadruples, eclipsing binary + pulsations). |
| **Field / night** | Processes a whole folder of one night of ground‑based photometry (e.g. VYVAR output), one card per star with minimum and O−C; can watch the folder for new files. |
| **Output** | Project files `.lcaproj`, HTML star report (Ctrl+R), export to SWINGERsim (minima, light curves per passband and exposure, skeleton fit YAML; model and predictions loaded back into the O−C), command palette (Ctrl+K). |

## Installation

Requires **Python 3.10 or newer**.

```bash
git clone https://github.com/uhlarmilan-create/LCs_analysis.git
cd LCs_analysis
pip install -r requirements.txt
python main.py
```

`celerite2` is optional (Gaussian‑process background in the Decomposition tab). The language is switched in
*View → Language*. A project file can be opened directly: `python main.py star.lcaproj`.

## Recommended workflow

1. **Star** – find the star in catalogues and download survey data.
2. **Data** – inspect, detrend, remove outliers, align sets.
3. **Robust analysis (F6)** – find the period.
4. **Phase diagram** – check the period and choose the light‑curve model.
5. **Eclipse model (F7)** – fit the binary model and measure times of minima.
6. **O−C (F8)** – fit period change, LTTE or apsidal motion.
7. **Report (Ctrl+R)** – save the results.

Steps 3–6 can be run in one go with **⚡ Run automatically** on the Overview tab.

## Keyboard shortcuts

| Shortcut | Action |
|---|---|
| Ctrl+N / Ctrl+O / Ctrl+S | new / open / save project |
| Ctrl+I | import data |
| Ctrl+F | find star in catalogues |
| Ctrl+K | command palette |
| Ctrl+Z / Ctrl+Y | undo / redo |
| Ctrl+H | edit history |
| Ctrl+Shift+I | point inspector |
| Ctrl+R | HTML report |
| F5 / F6 / F7 / F8 / F9 | periodogram / robust analysis / eclipse model / O−C fit / decomposition |

## Repository layout

```
main.py                 start the application
lca/core/               computations without GUI (periods, models, O−C, decomposition, surveys, …)
lca/gui/                windows and tabs
lca/i18n.py, tips.py    Czech / English texts and tooltips
tests/                  automated tests (pytest)
docs/                   user handbook (PDF, HTML, Markdown) and its images
docs/handbook_src/      handbook sources (Markdown chapters + Node.js build with KaTeX)
CHANGELOG.md            development log (Slovak)
```

## Tests

```bash
python -m pytest tests
```

The tests check the methods against independent implementations and published formulas, recover
parameters from synthetic light curves and minima, and verify time conversions. Tests that need
example TESS data files are skipped when the files are not present.

---

## Česky

**LCs_analysis** je desktopový program pro analýzu světelných křivek proměnných hvězd. Načte vlastní
měření i data z přehlídek (TESS, Kepler, ZTF, ASAS‑SN, Gaia, SuperWASP, Pan‑STARRS, ATLAS), najde periodu
několika nezávislými metodami, sestaví fázový diagram, nafituje model zákrytové dvojhvězdy, změří časy minim
s realistickou chybou, sestaví diagram O−C (změna periody, světelný čas, stáčení apsid) a rozloží složité
systémy na složky. Ovládání je česky i anglicky.

**Instalace:** `pip install -r requirements.txt` a potom `python main.py` (Python 3.10+).

**Příručka:** podrobný český návod pro začátečníky i profesionály – každá karta, tlačítko a pole,
vzorce, příklady na reálných hvězdách a slovník:
[PDF](docs/LCs_analysis_Handbook_CZ.pdf) · [HTML](docs/LCs_analysis_Handbook_CZ.html) ·
[Markdown](docs/LCs_analysis_Handbook_CZ.md).

Zásady programu:
1. Data se nikdy nemažou potichu – body se jen deaktivují a každá úprava jde vrátit.
2. Výsledek má vždy realistickou chybu (bootstrap, korekce na červený šum).
3. Více metod, jedno rozhodnutí (křížová validace a BIC).
4. Fyzikální modely místo desítek harmonických.
5. Čas je vždy BJD_TDB, převody jsou automatické.

## License

Open source under the [MIT License](LICENSE) – free to use, modify and share.
Open source pod licencí MIT – volně k použití, úpravám i šíření.

## Author

Milan ([@uhlarmilan-create](https://github.com/uhlarmilan-create))
