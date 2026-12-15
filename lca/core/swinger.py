"""Export pre SWINGERsim (N-body simulátor násobných systémov, M. Uhlár): časy miním (fit.minima),
svetelné krivky (fit.lc) a kostra konfigurácie fit YAML. Formáty podľa SWINGERsim User Guide
(kap. Configuration, tab. 59–61): minimá = CSV `pair,type,time,sigma,source,method` s hlavičkou
`# time_system: ...`; krivka = CSV `time,flux,sigma,segment` (BJD_TDB, normovaný tok)."""
from __future__ import annotations

import math
import os
import re

import numpy as np

from . import timesys

ACCEPTED_TS = ("BJD_TDB", "HJD_UTC", "JD_UTC")      # časové systémy, ktoré SWINGERsim prečíta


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


def write_minima(path, mins, pair="A", time_system="BJD_TDB", ra=None, dec=None, star="", append=False):
    """Zapíše použité minimá (MinTime.use) ako tabuľku fit.minima. append=True pridá riadky do
    existujúceho súboru (napr. pár B z iného projektu). Vracia (počet zapísaných, počet bez chyby)."""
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
            fh.write(f"{_clean(pair)},{'s' if m.kind == 's' else 'p'},{tt:.7f},{s:.7f},"
                     f"{_clean(m.source or 'LCs_analysis')},LCs_analysis\n")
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


def _bin(t, f, s, width_d):
    if width_d <= 0 or len(t) < 3:
        return t, f, s
    k = np.floor((t - t[0]) / width_d).astype(int)
    out_t, out_f, out_s = [], [], []
    for j in np.unique(k):
        sel = k == j
        w = 1 / s[sel] ** 2
        out_t.append(np.sum(w * t[sel]) / w.sum())
        out_f.append(np.sum(w * f[sel]) / w.sum())
        # chyba priemeru, ale nie menšia ako rozptyl v koši / √n
        n = sel.sum()
        sc = np.std(f[sel], ddof=1) / math.sqrt(n) if n > 2 else 0.0
        out_s.append(max(1 / math.sqrt(w.sum()), sc))
    return np.array(out_t), np.array(out_f), np.array(out_s)


def write_lc(path, project, bin_min=0.0, P=None, T0=None, phII=0.5, half_window=0.0):
    """Zahrnuté sady ako fit.lc (time BJD_TDB, flux, sigma, segment = sada). bin_min > 0 binuje;
    half_window > 0 (fáza) a efemerida = len okná okolo primárnych a sekundárnych miním.
    Vracia (počet bodov, počet segmentov)."""
    st = project.star
    rows = []
    segs = 0
    for d in project.datasets:
        if not d.include:
            continue
        t, f, s = _flux(d)
        ok = np.isfinite(t) & np.isfinite(f) & np.isfinite(s) & (s > 0)
        t, f, s = t[ok], f[ok], s[ok]
        if P and T0 is not None and half_window > 0:
            ph = ((t - T0) / P) % 1.0
            dp = np.minimum(np.minimum(ph, 1 - ph), np.abs(ph - phII))
            keep = dp <= half_window
            t, f, s = t[keep], f[keep], s[keep]
        if not len(t):
            continue
        o = np.argsort(t); t, f, s = t[o], f[o], s[o]
        t, f, s = _bin(t, f, s, bin_min / 1440.0)
        t, _ts = to_bjd(t, d.time_system, st.ra_deg, st.dec_deg)
        if _ts != "BJD_TDB":
            raise ValueError(f"{d.name}: light curves must be BJD_TDB (set the star coordinates)")
        segs += 1
        seg = _clean(d.name)[:40]
        rows += [(a, b, c, seg) for a, b, c in zip(t, f, s)]
    if not rows:
        raise ValueError("no light-curve points")
    rows.sort(key=lambda r: r[0])
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# light curve{' of ' + st.name if st.name else ''} exported by LCs_analysis; time BJD_TDB, "
                 f"flux normalised (median of each set = 1)"
                 f"{f', binned {bin_min:g} min' if bin_min > 0 else ''}"
                 f"{f', windows +-{half_window:g} phase around minima' if half_window > 0 else ''}\n")
        fh.write("time,flux,sigma,segment\n")
        for a, b, c, g in rows:
            fh.write(f"{a:.7f},{b:.7f},{c:.7f},{g}\n")
    return len(rows), segs


def write_config(path, star, pairs, minima_file, lc_file=None, P3=None, e=None, time_system="BJD_TDB",
                 exposure_min=0.0, band="TESS"):
    """Kostra konfigurácie SWINGERsim (`swingersim fit`). pairs = {meno: perióda}; 1 pár → custom trojhviezda
    {out: [A, m3]}, 2 páry → 2+2. Hmotnosti a vonkajšia dráha sú zástupné hodnoty na doplnenie."""
    names = list(pairs)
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
    L.append("orbits:")
    for n in names:
        ee = f", e: {e:.4f}" if (e is not None and n == names[0] and e > 0) else ""
        L.append(f"  {n}: {{P: {pairs[n]:.8f}{ee}, i: 88.0}}")
    L.append(f"  out: {{P: {P3:.1f}, e: 0.2}}" + ("" if P3 != 1000.0 else "   # TODO outer period [d]"))
    L += ["fit:", f"  minima: {os.path.basename(minima_file)}", f"  time_system: {time_system}"]
    if star.ra_deg is not None and star.dec_deg is not None:
        L.append(f"  coordinates: {{ra_deg: {star.ra_deg:.6f}, dec_deg: {star.dec_deg:.6f}}}")
    if lc_file:
        L += ["  lc:", f"    - {{file: {os.path.basename(lc_file)}, band: {band}, exposure_min: {exposure_min:g}}}"]
    L += ["  stage1:", "    pairs: {" + ", ".join(
        f"{n}: [lite{', apsidal' if (e and e > 0 and n == names[0]) else ''}]" for n in names) + "}"]
    if len(names) == 2:
        L.append("    shared_outer: true")
    L += ["  output:", "    dir: output/fit", "    tables: [csv]", "    plots: [oc, oc_components]",
          "    predict: {years: 2, pairs: [" + ", ".join(names) + "]}", ""]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(L))
    return path


def read_model(path):
    """Výsledok SWINGERsim späť do O−C ako časy miním modelu (BJD_TDB). Číta stage1_oc.csv
    (time − residual_d), stage2_residuals.csv (model_bjd) aj stage2_predictions.csv (bjd_tdb).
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
        else:
            raise ValueError(f"{path}: not a SWINGERsim O-C / residual / prediction table")
        if np.isfinite(t):
            out.append((t, kind, pair, pred))
    return out
