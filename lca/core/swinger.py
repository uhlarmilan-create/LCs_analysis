"""Export pre SWINGERsim (N-body simulátor násobných systémov, M. Uhlár): časy miním (fit.minima),
svetelné krivky (fit.lc) a kostra konfigurácie fit YAML. Formáty podľa SWINGERsim User Guide
(kap. Configuration a Exchanging data with other programs): minimá = CSV `pair,type,time,sigma,source,method`
s hlavičkou `# time_system: ...`; krivka = CSV `time,flux,sigma,segment` (BJD_TDB, normovaný tok).

Jeden záznam fit.lc má jeden filter a jednu dobu expozície (exposure_min), ktorou SWINGERsim
rozmazáva model. Sady sa preto zapisujú do súborov podľa (filter, expozícia) – write_lcs."""
from __future__ import annotations

import math
import os
import re

import numpy as np

from . import timesys

ACCEPTED_TS = ("BJD_TDB", "HJD_UTC", "JD_UTC")      # časové systémy, ktoré SWINGERsim prečíta
SW_BANDS = ("U", "B", "V", "R", "I", "TESS", "Gaia_G", "Gaia_BP", "Gaia_RP", "Kepler",     # filtre SWINGERsim
            "SDSS_u", "SDSS_g", "SDSS_r", "SDSS_i", "SDSS_z", "PS_g", "PS_r", "PS_i", "PS_z", "PS_y")   # (R, I = Cousins)
SUB_STEP_MIN = 2.0          # najdlhší krok bodov modelu vo vnútri expozície [min] → n_sub


def sw_band(band, source=""):
    """Filter sady → filter SWINGERsim, alebo None (SWINGERsim ho nepozná). Jednopísmenové názvy
    rozlišujú veľkosť písmen: U B V R I = Johnson-Cousins; malé u g r i z y sú SDSS alebo Pan-STARRS len
    pri takom zdroji (inak ZTF, ASAS-SN … – iné filtre, SWINGERsim ich nemá). G / BP / RP sú Gaia len pri
    zdroji Gaia (alebo s predponou Gaia). Kp (Kepler) aj podľa zdroja Kepler. Filtre Kepler, SDSS
    a Pan-STARRS má SWINGERsim od zavedenia atmosfér MIST (stellar_model.atmosphere)."""
    b = str(band or "").strip()
    if b in ("U", "B", "V", "R", "I"):
        return b
    u = b.upper().replace(" ", "").replace("_", "").replace("-", "")
    if u in ("TESS", "T"):
        return "TESS"
    src = str(source or "").upper().replace(" ", "").replace("-", "")
    if u in ("KP", "KEPLER", "KEPLERKP") or (u in ("", "LC", "SC") and "KEPLER" in src):
        return "Kepler"
    for pre, name in (("SDSS", "SDSS_"), ("PS1", "PS_"), ("PS", "PS_"), ("PANSTARRS", "PS_")):
        if u.startswith(pre) and len(u) == len(pre) + 1:
            b = u[-1].lower()
            if b in ("ugriz" if name == "SDSS_" else "grizy"):
                return name + b
    if len(b) == 1 and b in "ugriz" and "SDSS" in src:
        return "SDSS_" + b
    if len(b) == 1 and b in "grizy" and ("PANSTARRS" in src or "PS1" in src):
        return "PS_" + b
    if u in ("RC", "RCOUSINS", "COUSINSR"):
        return "R"
    if u in ("IC", "ICOUSINS", "COUSINSI"):
        return "I"
    gaia = u.startswith("GAIA") or "GAIA" in str(source or "").upper()
    core = u[4:] if u.startswith("GAIA") else u
    if gaia:
        return {"G": "Gaia_G", "BP": "Gaia_BP", "GBP": "Gaia_BP", "RP": "Gaia_RP", "GRP": "Gaia_RP"}.get(core)
    return None


def n_sub_for(exposure_min):
    """Počet bodov modelu v jednej expozícii: krok ≤ SUB_STEP_MIN, 1 až 15 (limit SWINGERsim)."""
    return int(min(15, max(1, math.ceil(float(exposure_min) / SUB_STEP_MIN - 1e-9))))


def _clean(s: str) -> str:
    return re.sub(r"[,\s]+", "_", str(s)).strip("_") or "-"


def to_bjd(t, ts, ra=None, dec=None):
    """Časy → BJD_TDB. Vracia (časy, systém): ak prevod nejde (chýbajú súradnice), ostane pôvodný
    systém, pokiaľ ho SWINGERsim pozná (HJD_UTC, JD_UTC – prevedie si ho sám so súradnicami)."""
    t = np.asarray(t, float)
    if ts == "BJD_TDB":
        return t, ts
    try:
        return timesys.convert(t, ts, "BJD_TDB", ra, dec), "BJD_TDB"
    except Exception:  # noqa: BLE001
        if ts in ACCEPTED_TS:
            return t, ts
        raise ValueError(f"time system {ts}: needs coordinates for BJD_TDB")


def file_time_system(path):
    """Časový systém tabuľky miním z hlavičky `# time_system:` (None, ak chýba)."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("# time_system:"):
                return line.split(":", 1)[1].strip()
            if not line.startswith("#"):
                break
    return None


def write_minima(path, mins, pair="A", time_system="BJD_TDB", ra=None, dec=None, star="", append=False):
    """Zapíše použité minimá (MinTime.use) ako tabuľku fit.minima. append=True pridá riadky do
    existujúceho súboru (napr. pár B z iného projektu). Vracia (počet zapísaných, počet bez chyby).
    Časy sa prevedú na BJD_TDB, ak sa dá; systém v hlavičke (file_time_system) patrí do fit.time_system."""
    use = [m for m in mins if m.use and np.isfinite(m.time)]
    if not use:
        raise ValueError("no minima")
    t, ts = to_bjd([m.time for m in use], time_system, ra, dec)
    new = not (append and os.path.exists(path))
    if not new:
        with open(path, encoding="utf-8") as fh:
            old_ts = next((l.split(":", 1)[1].strip() for l in fh if l.startswith("# time_system:")), ts)
        if old_ts != ts:
            raise ValueError(f"{path}: time_system {old_ts} != {ts}")
    no_err = 0
    with open(path, "w" if new else "a", encoding="utf-8", newline="\n") as fh:
        if new:
            fh.write(f"# times of minima{' of ' + star if star else ''} exported by LCs_analysis\n")
            fh.write(f"# time_system: {ts}\n")
            if ra is not None and dec is not None:
                fh.write(f"# coordinates: {ra:.6f} {dec:+.6f}\n")
            fh.write("# sigma [d]; rows with sigma 0 have no error estimate (SWINGERsim leaves them out)\n")
            fh.write("pair,type,time,sigma,source,method\n")
        for m, tt in zip(use, t):
            s = float(m.sigma) if m.sigma and np.isfinite(m.sigma) else 0.0
            no_err += s <= 0
            met = getattr(m, "method", "") or ""
            fh.write(f"{_clean(pair)},{'s' if m.kind == 's' else 'p'},{tt:.7f},{s:.7f},"
                     f"{_clean(m.source or 'LCs_analysis')},{_clean('LCA:' + met) if met else 'LCs_analysis'}\n")
    return len(use), no_err


def _flux(d):
    """(t, flux, sigma) aktívnych bodov sady; magnitúdy → tok normovaný mediánom."""
    m = d.active if d.active is not None else np.ones(d.n, bool)
    t, y = d.t_eff[m], d.y_eff[m]
    e = d.e[m] if d.e is not None else None
    if d.value_kind == "mag":
        f = 10 ** (-0.4 * (y - np.nanmedian(y)))
        s = 0.4 * math.log(10) * f * e if e is not None else None
    else:
        med = np.nanmedian(y)
        f = y / med
        s = e / abs(med) if e is not None else None
    if s is None or not np.any(np.isfinite(s) & (s > 0)):
        # bez chýb: rozptyl susedných bodov (1.4826·MAD rozdielov / √2)
        dd = np.diff(f[np.isfinite(f)])
        sc = 1.4826 * np.median(np.abs(dd - np.median(dd))) / math.sqrt(2) if len(dd) > 5 else 1e-3
        s = np.full(len(f), max(sc, 1e-6))
    return t, f, s


def _exposure(d):
    """Doba bodu sady [s] alebo None."""
    try:
        v = float(getattr(d, "exposure_s", None))
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) and v > 0 else None


def _bin_scatter(t, f):
    """Chyba priemeru binu z rozptylu bodov okolo hladkej krivky v bine (priamka pri 4–5 bodoch, parabola
    od 6): sklon a zakrivenie vetvy zákrytu nie sú šum. Poistka proti podhodnoteným formálnym chybám;
    pri ≤ 3 bodoch 0 (len formálne chyby)."""
    n = len(t)
    deg = 2 if n >= 6 else (1 if n >= 4 else -1)
    if deg < 0:
        return 0.0
    x = (t - t.mean()) / max(float(np.ptp(t)), 1e-12)
    c = np.polyfit(x, f, deg)
    r = f - np.polyval(c, x)
    return float(math.sqrt(np.sum(r ** 2) / (n - deg - 1)) / math.sqrt(n))


def bin_for_model(t, f, s, exposure_s, width_s):
    """Binovanie, pri ktorom ostane známe okno bodu: po n = round(width/exposure) susedných bodoch bez
    medzery (Δt ≤ 1.5 kadencie), rovnaké váhy, neúplné skupiny sa vynechajú. Priemer n susedných
    expozícií je priemer svetla cez okno od začiatku prvej po koniec poslednej, t. j. dĺžky
    (t_n − t_1) + expozícia; pri TESS/Kepler (expozícia = kadencia) presne n·expozícia.
    Vážený priemer by toto okno zdeformoval. σ binu = max(formálna σ/n·√Σ, rozptyl okolo hladkej
    krivky v bine / √n) – _bin_scatter. Vracia (t, f, sigma, okno [s] = medián skupín)."""
    t = np.asarray(t, float); f = np.asarray(f, float); s = np.asarray(s, float)
    n = int(round(width_s / exposure_s)) if exposure_s > 0 else 1
    if n <= 1 or len(t) < n:
        return t, f, s, float(exposure_s)
    dt = np.diff(t)
    cad = float(np.median(dt[dt > 0])) if np.any(dt > 0) else exposure_s / 86400.0
    gap = dt > 1.5 * cad
    out_t, out_f, out_s, win = [], [], [], []
    i = 0
    while i + n <= len(t):
        if np.any(gap[i:i + n - 1]):
            i += int(np.argmax(gap[i:i + n - 1])) + 1      # začni za medzerou
            continue
        sl = slice(i, i + n)
        out_t.append(float(np.mean(t[sl]))); out_f.append(float(np.mean(f[sl])))
        sc = _bin_scatter(t[sl], f[sl])
        out_s.append(max(float(np.sqrt(np.sum(s[sl] ** 2))) / n, sc))
        win.append((t[i + n - 1] - t[i]) * 86400.0 + exposure_s)
        i += n
    if not out_t:
        return np.array([]), np.array([]), np.array([]), float(n * exposure_s)
    return np.array(out_t), np.array(out_f), np.array(out_s), float(np.median(win))


def _set_points(d, star, bin_min=0.0, P=None, T0=None, phII=0.5, half_window=0.0):
    """Body jednej sady pre fit.lc: (t BJD_TDB, flux, sigma, okno [s] alebo 0, poznámka)."""
    t, f, s = _flux(d)
    ok = np.isfinite(t) & np.isfinite(f) & np.isfinite(s) & (s > 0)
    t, f, s = t[ok], f[ok], s[ok]
    if P and T0 is not None and half_window > 0:
        ph = ((t - T0) / P) % 1.0
        dp = np.minimum(np.minimum(ph, 1 - ph), np.abs(ph - phII))
        keep = dp <= half_window
        t, f, s = t[keep], f[keep], s[keep]
    note = ""
    E = _exposure(d)
    if not len(t):
        return t, f, s, 0.0, note
    o = np.argsort(t); t, f, s = t[o], f[o], s[o]
    if E is None:
        win = 0.0
        note = "exposure unknown: written as 0" + (", not binned" if bin_min > 0 else "")
    elif bin_min > 0:
        t, f, s, win = bin_for_model(t, f, s, E, bin_min * 60.0)
    else:
        win = E
    if len(t):
        t, _ts = to_bjd(t, d.time_system, star.ra_deg, star.dec_deg)
        if _ts != "BJD_TDB":
            raise ValueError(f"{d.name}: light curves must be BJD_TDB (set the star coordinates)")
    return t, f, s, float(win), note


def _write_lc_file(path, rows, star_name, band=None, exposure_min=None, notes=()):
    rows = sorted(rows, key=lambda r: r[0])
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# light curve{' of ' + star_name if star_name else ''} exported by LCs_analysis; time BJD_TDB, "
                 f"flux normalised (median of each set = 1)\n")
        if band is not None:
            fh.write(f"# band: {band}; exposure (window of one point): {exposure_min:g} min\n")
        for nt in notes:
            fh.write(f"# {nt}\n")
        fh.write("time,flux,sigma,segment\n")
        for a, b, c, g in rows:
            fh.write(f"{a:.7f},{b:.7f},{c:.7f},{g}\n")


def write_lc(path, project, bin_min=0.0, P=None, T0=None, phII=0.5, half_window=0.0):
    """Všetky zahrnuté sady do jedného súboru fit.lc (bez ohľadu na filter a expozíciu – pre fit
    použite write_lcs). bin_min > 0 binuje sady so známou expozíciou (bin_for_model); half_window > 0
    (fáza) a efemerida = len okná okolo primárnych a sekundárnych miním. Vracia (počet bodov, segmentov)."""
    st = project.star
    rows = []
    segs = 0
    for d in project.datasets:
        if not d.include:
            continue
        t, f, s, _w, _n = _set_points(d, st, bin_min, P, T0, phII, half_window)
        if not len(t):
            continue
        segs += 1
        seg = _clean(d.name)[:40]
        rows += [(a, b, c, seg) for a, b, c in zip(t, f, s)]
    if not rows:
        raise ValueError("no light-curve points")
    _write_lc_file(path, rows, st.name)
    return len(rows), segs


def write_lcs(folder, base, pair, project, bin_min=0.0, P=None, T0=None, phII=0.5, half_window=0.0):
    """Zahrnuté sady ako súbory fit.lc, jeden na (filter SWINGERsim, okno bodu). Okno = expozícia sady,
    pri binovaní okno skupiny bodov (bin_for_model); neznáma expozícia → 0 (model bez rozmazania).
    Sady vo filtri, ktorý SWINGERsim nepozná, sa vynechajú. Vracia (záznamy, vynechané, poznámky):
    záznam = dict(file, band, exposure_min, n_sub, n, segments, sets); vynechané = [(sada, "band"|"empty",
    filter)]; poznámky = [(sada, "unknown"|"unknown_nobin")] – sady s neznámou expozíciou."""
    st = project.star
    groups, skipped, notes = {}, [], []
    for d in project.datasets:
        if not d.include:
            continue
        band = sw_band(d.band, d.source)
        if band is None:
            skipped.append((d.name, "band", d.band or "?"))
            continue
        t, f, s, win, note = _set_points(d, st, bin_min, P, T0, phII, half_window)
        if note:
            notes.append((d.name, "unknown_nobin" if "not binned" in note else "unknown"))
        if not len(t):
            skipped.append((d.name, "empty", d.band))
            continue
        exp_min = round(win / 60.0, 4)
        seg = _clean(d.name)[:40]
        g = groups.setdefault((band, exp_min), {"rows": [], "sets": [], "notes": []})
        g["rows"] += [(a, b, c, seg) for a, b, c in zip(t, f, s)]
        g["sets"].append(d.name)
        if note:
            g["notes"].append(f"{d.name}: {note}")
    entries = []
    for (band, exp_min), g in sorted(groups.items()):
        name = f"lc_{_clean(base)}_{_clean(pair)}_{band}_{exp_min:.4g}min.csv"
        path = os.path.join(folder, name)
        _write_lc_file(path, g["rows"], st.name, band, exp_min, g["notes"])
        entries.append({"file": path, "band": band, "exposure_min": exp_min, "n_sub": n_sub_for(exp_min),
                        "n": len(g["rows"]), "segments": len(g["sets"]), "sets": list(g["sets"])})
    return entries, skipped, notes


def _time_span(paths):
    """(najmenší, najväčší) čas zo stĺpca time tabuliek miním a kriviek, alebo (None, None)."""
    import csv
    best = last = None
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            lines = [l for l in fh if l.strip() and not l.startswith("#")]
        for r in csv.DictReader(lines):
            try:
                v = float(r.get("time") or "nan")
            except ValueError:
                continue
            if np.isfinite(v) and (best is None or v < best):
                best = v
            if np.isfinite(v) and (last is None or v > last):
                last = v
    return best, last


def read_skeleton(path):
    """Z kostry, ktorú zapísal write_config: záznamy lc a excentricity párov (pre append druhého páru)."""
    out = {"lc": [], "e": {}}
    if not os.path.exists(path):
        return out
    rx_lc = re.compile(r"^\s+- \{file: ([^,]+), band: ([^,]+), exposure_min: ([^,]+), n_sub: (\d+)\}")
    rx_e = re.compile(r"^  ([A-Za-z0-9_]+): \{P: [^,}]+, e: ([0-9.]+)")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = rx_lc.match(line)
            if m:
                out["lc"].append({"file": m.group(1).strip(), "band": m.group(2).strip(),
                                  "exposure_min": float(m.group(3)), "n_sub": int(m.group(4))})
            m = rx_e.match(line)
            if m and m.group(1) != "out":
                out["e"][m.group(1)] = float(m.group(2))
    return out


def write_config(path, star, pairs, minima_file, lc_file=None, P3=None, e=None, time_system="BJD_TDB",
                 exposure_min=0.0, band="TESS", lc=None, e_pair=None):
    """Kostra konfigurácie SWINGERsim (`swingersim fit`). pairs = {meno: perióda}; 1 pár → custom trojhviezda
    {out: [A, m3]}, 2 páry → 2+2. Hmotnosti a vonkajšia dráha sú zástupné hodnoty na doplnenie.
    lc = záznamy z write_lcs (každý so svojím filtrom, exposure_min a n_sub); inak jeden lc_file.
    e = excentricita páru e_pair (predvolene prvého), alebo dict {pár: e}. Krivky (fit.lc) použije až
    stage 2 – kostra preto obsahuje zakomentovaný blok stage2 s BJD t = 0 pred prvým bodom."""
    names = list(pairs)
    if isinstance(e, dict):
        ecc = {k: float(v) for k, v in e.items() if v is not None and v > 0}
    else:
        ecc = {(e_pair or names[0]): float(e)} if (e is not None and e > 0) else {}
    if len(names) not in (1, 2):
        raise ValueError("1 or 2 pairs")
    P3 = float(P3) if P3 else 1000.0
    L = [f"# SWINGERsim fit of {star.name or 'the system'} - skeleton exported by LCs_analysis.",
         "# Values marked TODO are placeholders: set masses (and the outer orbit if known) before fitting.",
         "#   swingersim fit <this file>"]
    if len(names) == 1:
        a = names[0]
        L += ["topology: custom", f"hierarchy: {{out: [{a}, m3], {a}: [m1, m2]}}",
              "masses: {m1: 1.0, m2: 1.0, m3: 1.0}   # TODO"]
    else:
        a, b = names
        if (a, b) != ("A", "B"):
            raise ValueError("2+2 needs pairs A and B")
        L += ['topology: "2+2"', "masses: {m1: 1.0, m2: 1.0, m3: 1.0, m4: 1.0}   # TODO"]
    L.append("# stellar_model: {atmosphere: mist}   # model atmospheres instead of black bodies (SWINGERsim, "
             "chapter Model atmospheres) - recommended for stars of different temperatures")
    t1, t2 = _time_span([os.fspath(minima_file)] + [os.fspath(x["file"]) for x in (lc or [])])
    t0 = math.floor(t1) - 1 if t1 is not None else None
    years = 2.0
    if t0 is not None:
        L.append(f"run: {{t_max_yr: {math.ceil((t2 - t0) / 365.25 + years + 0.5):d}}}   # end of the N-body "
                 "integration [yr] after t = 0 (stage 2): past the last minimum and the predictions")
    else:
        L.append("run: {t_max_yr: 10}   # TODO end of the N-body integration [yr] after t = 0 (stage 2)")
    L.append("orbits:")
    for n in names:
        ee = f", e: {ecc[n]:.4f}" if n in ecc else ""
        L.append(f"  {n}: {{P: {pairs[n]:.8f}{ee}, i: 88.0}}")
    L.append(f"  out: {{P: {P3:.1f}, e: 0.2}}" + ("" if P3 != 1000.0 else "   # TODO outer period [d]"))
    L += ["fit:", f"  minima: {os.path.basename(minima_file)}", f"  time_system: {time_system}"]
    if star.ra_deg is not None and star.dec_deg is not None:
        L.append(f"  coordinates: {{ra_deg: {star.ra_deg:.6f}, dec_deg: {star.dec_deg:.6f}}}")
    if lc is None and lc_file:
        lc = [{"file": lc_file, "band": band, "exposure_min": exposure_min, "n_sub": n_sub_for(exposure_min)}]
    if lc:
        L.append("  lc:")
        for x in lc:
            if x["band"] not in SW_BANDS:
                raise ValueError(f"band {x['band']} is not a SWINGERsim passband")
            L.append(f"    - {{file: {os.path.basename(x['file'])}, band: {x['band']}, "
                     f"exposure_min: {float(x['exposure_min']):g}, n_sub: {int(x['n_sub'])}}}")
    L += ["  stage1:", "    pairs: {" + ", ".join(
        f"{n}: [lite{', apsidal' if n in ecc else ''}]" for n in names) + "}"]
    if len(names) == 2:
        L.append("    shared_outer: true")
    t0 = f"{t0:.1f}" if t0 is not None else "TODO"
    free = ", ".join([f"orbits.{n}.P, orbits.{n}.M0" for n in names] +
                     ["orbits.out.P, orbits.out.e, orbits.out.omega, orbits.out.M0"])
    L += ["  # stage 1 (swingersim fit <file>) fits only the minima; the light curves of fit.lc and the joint",
          "  # N-body model need fit.stage2 (SWINGERsim User Guide, Stage 2: the joint N-body model):",
          "  # stage2:",
          f"  #   bjd_t0: {t0}             # BJD_TDB of t = 0, before the first minimum and light-curve point",
          "  #   anchor: true",
          f"  #   free: [{free}]"]
    L += ["  output:", "    dir: output/fit", "    tables: [csv]", "    plots: [oc, oc_components]",
          f"    predict: {{years: {years:g}, pairs: [" + ", ".join(names) + "]}", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))
    return path


def read_model(path):
    """Výsledok SWINGERsim späť do O−C ako časy miním modelu (BJD_TDB). Číta stage1_oc.csv
    (time − residual_d), stage2_residuals.csv (model_bjd), stage1_predictions.csv (time_bjd_tdb)
    aj stage2_predictions.csv (bjd_tdb). Tabuľka musí mať stĺpce pair a type (iné tabuľky SWINGERsim
    s bjd_tdb – astrometria, radiálne rýchlosti – nie sú minimá).
    Vracia zoznam (čas modelu, 'p'|'s', pár, je_predpoveď)."""
    import csv
    with open(path, encoding="utf-8") as fh:
        lines = [l for l in fh if l.strip() and not l.lstrip().startswith("#")]
    rows = [{k.strip().lower(): (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(lines)]
    if not rows:
        raise ValueError(f"{path}: empty")

    def num(r, k):
        try:
            return float(r[k])
        except (KeyError, ValueError):
            return float("nan")
    keys = rows[0].keys()
    if not ({"pair", "binary"} & set(keys)) or not ({"type", "kind"} & set(keys)):
        raise ValueError(f"{path}: not a SWINGERsim table of minima (columns pair and type)")
    out = []
    for r in rows:
        kind = (r.get("type") or r.get("kind") or "p").lower()
        kind = "s" if kind in ("s", "2", "secondary", "sec") else "p"
        pair = r.get("pair") or r.get("binary") or ""
        if "model_bjd" in keys:
            t, pred = num(r, "model_bjd"), False
        elif "residual_d" in keys and "time" in keys:
            t, pred = num(r, "time") - num(r, "residual_d"), False
        elif "bjd_tdb" in keys and "o_minus_model_min" not in keys:
            t, pred = num(r, "bjd_tdb"), True
        elif "time_bjd_tdb" in keys:
            t, pred = num(r, "time_bjd_tdb"), True
        else:
            raise ValueError(f"{path}: not a SWINGERsim O-C / residual / prediction table")
        if np.isfinite(t):
            out.append((t, kind, pair, pred))
    return out
