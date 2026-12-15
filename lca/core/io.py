"""Import a export pozorovaní.

Podporované:
- vlastný textový/CSV formát s výberom stĺpcov (automatický odhad oddeľovača, hlavičky a stĺpcov),
- AAVSO CSV z webu (Data Download / VSX API: JD, Magnitude, Uncertainty, Band, Observer Code, Fainter Than...),
- AAVSO Extended Format report (#TYPE=EXTENDED).
"""
from __future__ import annotations

from ..i18n import tr as _tr

import csv
import re
import io
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from .model import Dataset
from .timesys import guess_system


def read_lines(path: str, max_lines: Optional[int] = None) -> list[str]:
    for enc in ("utf-8-sig", "cp1250", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                if max_lines is None:
                    return f.read().splitlines()
                return [next(f).rstrip("\n\r") for _ in range(max_lines)]
        except StopIteration:
            with open(path, "r", encoding=enc) as f:
                return f.read().splitlines()
        except UnicodeDecodeError:
            continue
    raise ValueError(_tr("e_encoding"))


def _is_number(s: str) -> bool:
    try:
        float(s.replace(",", ".") if s.count(",") == 1 and "." not in s else s)
        return True
    except ValueError:
        return False


def detect_delimiter(lines: list[str]) -> str:
    sample = [l for l in lines if l.strip() and not l.lstrip().startswith(("#", ";", "%"))][:50]
    if not sample:
        return "whitespace"
    for d, name in (("\t", "tab"), (";", "semicolon"), (",", "comma")):
        counts = [l.count(d) for l in sample[-20:]]
        if counts and min(counts) > 0 and len(set(counts)) == 1:
            return name
    return "whitespace"


_DELIMS = {"whitespace": None, "tab": "\t", "semicolon": ";", "comma": ","}


def split_line(line: str, delimiter: str) -> list[str]:
    d = _DELIMS[delimiter]
    if d is None:
        return line.split()
    return [c.strip().strip('"') for c in next(csv.reader([line], delimiter=d))]


def detect_header_rows(lines: list[str], delimiter: str) -> int:
    """Počet riadkov na začiatku, ktoré nie sú číselné dáta."""
    for i, l in enumerate(lines[:200]):
        if not l.strip() or l.lstrip().startswith(("#", ";", "%")):
            continue
        cells = split_line(l, delimiter)
        nums = sum(_is_number(c) for c in cells)
        if cells and nums >= max(2, len(cells) // 2):
            return i
    return 0


@dataclass
class ImportSpec:
    delimiter: str = "whitespace"
    skip_rows: int = 0
    col_time: int = 0
    col_value: int = 1
    col_error: Optional[int] = 2
    decimal_comma: bool = False
    time_system: str = "JD_UTC"
    value_kind: str = "mag"
    time_add: float = 0.0          # konštanta pripočítaná k času (napr. 2400000)
    flux_to_mag: bool = False      # tok -> magnitúda (-2.5 log10)
    name: str = ""
    band: str = ""
    observer: str = ""
    header_names: list = field(default_factory=list)
    var_type: str = ""             # typ premennej z hlavičky (VYVAR: 'Type: EW')


def parse_table(lines: list[str], spec: ImportSpec) -> pd.DataFrame:
    rows = []
    for l in lines[spec.skip_rows:]:
        if not l.strip() or l.lstrip().startswith(("#", ";", "%")):
            continue
        cells = split_line(l, spec.delimiter)
        if spec.decimal_comma:
            cells = [c.replace(",", ".") for c in cells]
        rows.append(cells)
    if not rows:
        return pd.DataFrame()
    width = max(len(r) for r in rows)
    rows = [r + [""] * (width - len(r)) for r in rows]
    df = pd.DataFrame(rows)
    return df.apply(pd.to_numeric, errors="coerce")


_DEC_COMMA = re.compile(r"^[-+]?\d+,\d+(?:[eE][-+]?\d+)?$")


def _decimal_comma(lines: list[str], delimiter: str) -> bool:
    """Desatinná čiarka: väčšina buniek dátových riadkov má tvar 123,456 (český/slovenský Excel)."""
    sample = [l for l in lines if l.strip() and not l.lstrip().startswith(("#", ";", "%"))][-30:]
    cells = [c for l in sample for c in split_line(l, delimiter)]
    return bool(cells) and sum(bool(_DEC_COMMA.match(c.strip())) for c in cells) >= 0.5 * len(cells)


_TS_WORDS = (("BJD_TDB", "BJD_TDB"), ("BJD-TDB", "BJD_TDB"), ("BJD(TDB)", "BJD_TDB"), ("BJD", "BJD_TDB"),
             ("HJD", "HJD_UTC"), ("BTJD", "BTJD"), ("MJD", "MJD_UTC"), ("JD", "JD_UTC"))


def _ts_from_text(txt: str):
    u = txt.upper()
    for w, ts in _TS_WORDS:
        if re.search(r"(?<![A-Z])" + re.escape(w) + r"(?![A-Z])", u):
            return ts
    return None


def header_meta(lines: list[str]) -> dict:
    """Metadáta z hlavičky (komentáre #): časový systém podľa názvu stĺpca alebo riadku 'Time:', hviezda,
    filter, pozorovateľ, typ premennej. Formát VYVAR (export pre VarAstro) a podobné:
    '# Star: BO CVn | Type: EW | ...', '# Setup: ... | Filter: NoFilter', '# ... | Observer: X', '# BJD_TDB mag err'."""
    out = {}
    head = []
    for l in lines[:400]:
        st = l.strip()
        if not st:
            continue
        if st.startswith(("#", ";", "%")):
            head.append(st.lstrip("#;% ").strip())
            continue
        cells = st.replace(",", " ").replace(";", " ").split()
        if cells and _is_number(cells[0]):
            break
        head.append(st)                       # nečíselná hlavička bez '#'
    if not head:
        return out
    # názov stĺpca času: posledný riadok hlavičky, ktorý vyzerá ako zoznam stĺpcov
    for h in reversed(head):
        toks = h.split()
        if 2 <= len(toks) <= 12 and all(len(t) < 25 for t in toks):
            ts = _ts_from_text(toks[0])
            if ts:
                out["time_system"] = ts
                break
    for h in head:
        if "time_system" not in out and re.match(r"(?i)(time(\s*system|\s*scale|sys)?|timesys)\s*[:=]", h):
            ts = _ts_from_text(re.split(r"[:=]", h, maxsplit=1)[1][:40])
            if ts:
                out["time_system"] = ts
        for part in h.split("|"):
            m = re.match(r"\s*(Star|Object|Target|Observer|Filter|Band|Type)\s*[:=]\s*(.+?)\s*$", part, re.I)
            if m:
                k = m.group(1).lower(); v = m.group(2).strip()
                if k in ("star", "object", "target"):
                    out.setdefault("name", v)
                elif k == "observer":
                    out.setdefault("observer", v)
                elif k in ("filter", "band"):
                    out.setdefault("band", v)
                elif k == "type":
                    out.setdefault("var_type", v)
    return out


def guess_spec(lines: list[str]) -> ImportSpec:
    spec = ImportSpec()
    spec.delimiter = detect_delimiter(lines)
    if spec.delimiter == "comma":
        # „2459419,993 7,377“ – čiarky sú desatinné, oddeľovač sú medzery
        if _decimal_comma(lines, "whitespace"):
            spec.delimiter = "whitespace"
    if spec.delimiter != "comma" and _decimal_comma(lines, spec.delimiter):
        spec.decimal_comma = True
    spec.skip_rows = detect_header_rows(lines, spec.delimiter)
    if spec.skip_rows > 0:
        hdr = [l for l in lines[:spec.skip_rows] if l.strip() and not l.lstrip().startswith("#")]
        if hdr:
            spec.header_names = split_line(hdr[-1], spec.delimiter)
    df = parse_table(lines[:400] if spec.skip_rows < 400 else lines, spec)
    if df.empty:
        return spec
    numeric = [c for c in df.columns if df[c].notna().mean() > 0.9]
    # čas = prvý stĺpec s veľkými, väčšinou rastúcimi hodnotami
    tcol = None
    for c in numeric:
        v = df[c].dropna().values
        if len(v) > 2 and np.nanmedian(v) > 100 and np.mean(np.diff(v) >= 0) > 0.8:
            tcol = c
            break
    if tcol is None and numeric:
        tcol = numeric[0]
    rest = [c for c in numeric if c != tcol]
    spec.col_time = int(tcol) if tcol is not None else 0
    spec.col_value = int(rest[0]) if rest else 1
    spec.col_error = None
    if len(rest) > 1:
        v = df[rest[1]].dropna().values
        yv = df[rest[0]].dropna().values
        if len(v) and np.all(v >= 0) and np.nanmedian(v) < 0.5 * (np.nanstd(yv) + np.nanmedian(np.abs(yv))):
            spec.col_error = int(rest[1])
    spec.time_system = guess_system(df[spec.col_time].dropna().values)
    meta = header_meta(lines)
    tv = float(np.nanmedian(df[spec.col_time].dropna().values))
    ts = meta.get("time_system")
    # systém z hlavičky platí, ak sedí s veľkosťou čísel (BJD/HJD/JD ~2.4e6, MJD ~5e4, BTJD ~1e3–1e4)
    if ts and ((ts in ("BJD_TDB", "HJD_UTC", "JD_UTC") and tv > 2.0e6) or (ts == "MJD_UTC" and 1e4 < tv < 1e5)
               or (ts == "BTJD" and 1e2 < tv < 1e4)):
        spec.time_system = ts
    spec.name = meta.get("name", spec.name)
    spec.band = meta.get("band", spec.band)
    spec.observer = meta.get("observer", spec.observer)
    spec.var_type = meta.get("var_type", "")
    return spec


def build_dataset(lines: list[str], spec: ImportSpec, source: str = "") -> Dataset:
    df = parse_table(lines, spec)
    if df.empty:
        raise ValueError(_tr("e_nodata"))
    t = df[spec.col_time].values.astype(float) + spec.time_add
    y = df[spec.col_value].values.astype(float)
    e = df[spec.col_error].values.astype(float) if spec.col_error is not None and spec.col_error in df else None
    kind = spec.value_kind
    if spec.flux_to_mag:
        good = y > 0
        if e is not None:
            e = np.where(good, 2.5 / np.log(10) * e / np.where(good, y, 1), np.nan)
        y = np.where(good, -2.5 * np.log10(np.where(good, y, 1)), np.nan)
        kind = "mag"
    return Dataset(name=spec.name or source, t=t, y=y, e=e, time_system=spec.time_system,
                   value_kind=kind, band=spec.band, observer=spec.observer, source=source)


# --- AAVSO -----------------------------------------------------------------

def is_aavso_csv(lines: list[str]) -> bool:
    head = lines[0].lower() if lines else ""
    return "jd" in head and "magnitude" in head and "band" in head


def read_aavso_csv(text_or_lines, star: str = "", source: str = "AAVSO") -> list[Dataset]:
    """AAVSO CSV -> jedna sada na každé pásmo. Odhady 'slabší než' (<) sa vynechajú."""
    text = "\n".join(text_or_lines) if isinstance(text_or_lines, list) else text_or_lines
    df = pd.read_csv(io.StringIO(text), dtype=str)
    cols = {c.lower().strip(): c for c in df.columns}
    jd = pd.to_numeric(df[cols["jd"]], errors="coerce")
    mag_raw = df[cols["magnitude"]].astype(str).str.strip()
    fainter = mag_raw.str.startswith("<")
    if "fainter than" in cols:
        fainter |= df[cols["fainter than"]].astype(str).str.strip().isin(["1", "true", "True"])
    mag = pd.to_numeric(mag_raw.str.lstrip("<"), errors="coerce")
    err = pd.to_numeric(df[cols["uncertainty"]], errors="coerce") if "uncertainty" in cols else pd.Series(np.nan, index=df.index)
    band = df[cols["band"]].astype(str).str.strip()
    obs = df[cols["observer code"]].astype(str) if "observer code" in cols else pd.Series("", index=df.index)
    ok = jd.notna() & mag.notna() & ~fainter
    out = []
    for b in sorted(band[ok].unique()):
        m = ok & (band == b)
        e = err[m].values.astype(float)
        out.append(Dataset(name=f"{star} {b}".strip(), t=jd[m].values, y=mag[m].values,
                           e=e if np.isfinite(e).any() else None, time_system="JD_UTC",
                           value_kind="mag", band=b,
                           observer=",".join(sorted(set(obs[m])))[:200], source=source))
    return out


def read_aavso_extended(lines: list[str], source: str = "AAVSO extended") -> list[Dataset]:
    """AAVSO Extended Format: #TYPE=EXTENDED, #DATE=JD|HJD, riadky
    STARID,DATE,MAG,MERR,FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,AMASS,GROUP,CHART,NOTES"""
    delim, date_sys, obscode = ",", "JD_UTC", ""
    recs = []
    for l in lines:
        s = l.strip()
        if not s:
            continue
        if s.startswith("#"):
            k, _, v = s[1:].partition("=")
            k = k.strip().upper(); v = v.strip()
            if k == "DELIM":
                delim = {"comma": ",", "tab": "\t"}.get(v.lower(), v[:1] or ",")
            elif k == "DATE":
                date_sys = "HJD_UTC" if v.upper() == "HJD" else "JD_UTC"
            elif k == "OBSCODE":
                obscode = v
            continue
        p = [c.strip() for c in s.split(delim)]
        if len(p) >= 5:
            recs.append(p)
    groups: dict = {}
    for p in recs:
        try:
            t = float(p[1]); m = float(p[2].lstrip("<"))
        except ValueError:
            continue
        if p[2].startswith("<"):
            continue
        try:
            e = float(p[3])
        except ValueError:
            e = np.nan
        groups.setdefault((p[0], p[4]), []).append((t, m, e))
    out = []
    for (star, filt), v in groups.items():
        a = np.array(v)
        out.append(Dataset(name=f"{star} {filt}", t=a[:, 0], y=a[:, 1],
                           e=a[:, 2] if np.isfinite(a[:, 2]).any() else None,
                           time_system=date_sys, value_kind="mag", band=filt,
                           observer=obscode, source=source))
    return out


def is_aavso_extended(lines: list[str]) -> bool:
    return any(l.strip().upper().startswith("#TYPE=EXTENDED") for l in lines[:20])


def export_protocols(folder: str, project, star: str = "") -> list[str]:
    """Každú zahrnutú sadu (aktívne body) uloží ako textový protokol „čas mag chyba“ s hlavičkou, ktorú
    prijme STEP (Unit, Time system, Filter) aj SILICUPS (riadky dát začínajú číslom). Vracia cesty."""
    import os
    import re as _re
    out = []
    for d in project.datasets:
        if not d.include:
            continue
        m = d.active if d.active is not None else np.ones(d.n, bool)
        t, y = d.t_eff[m], d.y_eff[m]
        e = d.e[m] if d.e is not None else np.full(m.sum(), np.nan)
        unit = "mag" if d.value_kind == "mag" else "flux"
        base = _re.sub(r"[^A-Za-z0-9_.+-]+", "_", f"{star}_{d.name}" if star and _re.sub(r"[^a-z0-9]", "", star.lower()) not in _re.sub(r"[^a-z0-9]", "", d.name.lower()) else (d.name or star)).strip("_") or "set"
        path = os.path.join(folder, base + ".txt")
        k = 1
        while path in out:
            k += 1; path = os.path.join(folder, f"{base}_{k}.txt")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            if star:
                fh.write(f"# Object: {star}\n")
            fh.write(f"# Filter: {d.band or 'Clear'}\n")
            fh.write(f"# Time system: {d.time_system}\n")
            fh.write(f"# Unit: {unit}\n")
            if d.observer:
                fh.write(f"# Observer: {d.observer}\n")
            fh.write("# Columns: time value error\n")
            for a, b, c in zip(t, y, e):
                fh.write(f"{a:.6f} {b:.5f} {c:.5f}\n" if np.isfinite(c) else f"{a:.6f} {b:.5f}\n")
        out.append(path)
    return out


def export_csv(path: str, project) -> int:
    t, y, e, idx = project.combined(only_active=True)
    names = [project.datasets[i].name for i in idx]
    df = pd.DataFrame({"time": t, "value": y, "error": e if e is not None else np.nan, "dataset": names})
    df.to_csv(path, index=False, float_format="%.8f")
    return len(df)
