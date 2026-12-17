"""Sťahovanie svetelných kriviek z prehliadok: TESS (MAST: SPOC 2 min/20 s, TESS-SPOC a QLP z FFI),
ZTF (IRSA), ASAS-SN (Sky Patrol cez klienta pyasassn, alebo import CSV exportu).

Všetky časy sa prevedú na BJD_TDB (plný JD), aby sa dali spájať. TESS tok sa prevedie na magnitúdu
m = Tmag − 2.5·log10(F / medián F); chyba 1.0857·σF/F. Každý sektor / filter = samostatná sada
s vlastnou farbou (TESS odtiene modrej podľa sektora, ZTF g/r/i zelená/červená/hnedá, ASAS-SN V/g oranžová/žltá).
Stiahnuté súbory sa ukladajú do vyrovnávacej pamäte ~/.lca_cache.
"""
from __future__ import annotations

from ..i18n import tr as _tr

import csv
import io
import os
import re

import numpy as np

from .catalogs import http_get, mast_invoke
from . import timesys

CACHE = os.path.join(os.path.expanduser("~"), ".lca_cache")

TESS_COLORS = ["#29B6F6", "#4DD0E1", "#81D4FA", "#0288D1", "#26A69A", "#00ACC1", "#80DEEA", "#3949AB",
               "#7986CB", "#039BE5", "#26C6DA", "#5C6BC0"]
ZTF_COLORS = {"zg": "#66BB6A", "zr": "#EF5350", "zi": "#A1887F"}
ASASSN_COLORS = {"V": "#FFA726", "g": "#D4E157"}
PIPELINES = ("SPOC", "TESS-SPOC", "QLP")


def _cache_path(name):
    os.makedirs(CACHE, exist_ok=True)
    return os.path.join(CACHE, re.sub(r"[^A-Za-z0-9._-]", "_", name))


# ------------------------------------------------------------------ TESS
def tess_products(ra, dec, tic_id=None, radius_deg=0.003, pipelines=PIPELINES):
    """Zoznam dostupných svetelných kriviek TESS: list dict(sector, pipeline, exptime, uri, size)."""
    filters = [{"paramName": "obs_collection", "values": ["TESS", "HLSP"]},
               {"paramName": "dataproduct_type", "values": ["timeseries"]},
               {"paramName": "provenance_name", "values": list(pipelines)}]
    js = mast_invoke({"service": "Mast.Caom.Filtered.Position", "format": "json",
                      "params": {"columns": "obsid,obs_collection,provenance_name,target_name,sequence_number,t_exptime",
                                 "filters": filters, "position": f"{ra}, {dec}, {radius_deg}"}})
    obs = js.get("data") or []
    if tic_id:
        obs = [o for o in obs if str(o.get("target_name", "")).lstrip("0") == str(int(tic_id))]
    if not obs:
        return []
    meta = {str(o["obsid"]): o for o in obs}
    out = []
    ids = list(meta)
    for i in range(0, len(ids), 40):
        pj = mast_invoke({"service": "Mast.Caom.Products", "format": "json", "params": {"obsid": ",".join(ids[i:i + 40])}})
        for p in pj.get("data") or []:
            uri = p.get("dataURI") or ""
            fn = uri.rsplit("/", 1)[-1]
            o = meta.get(str(p.get("obsID"))) or meta.get(str(p.get("parent_obsid")))
            if o is None:
                continue
            prov = o["provenance_name"]
            if prov == "SPOC":
                if p.get("productSubGroupDescription") not in ("LC", "FAST-LC"):
                    continue
                exp = 20 if "fast-lc" in fn else 120
            elif prov == "TESS-SPOC":
                if not fn.endswith("_lc.fits"):
                    continue
                exp = int(round(o.get("t_exptime") or 0))
            elif prov == "QLP":
                if not fn.endswith("_llc.fits"):
                    continue
                exp = int(round(o.get("t_exptime") or 0))
            else:
                continue
            m = re.search(r"-s0*(\d+)", fn) or re.search(r"_s0*(\d+)", fn)
            sector = int(m.group(1)) if m else int(o.get("sequence_number") or 0)
            out.append({"sector": sector, "pipeline": prov, "exptime": exp, "uri": uri, "file": fn,
                        "size": int(p.get("size") or 0)})
    uniq = {(x["sector"], x["pipeline"], x["exptime"]): x for x in out}
    return sorted(uniq.values(), key=lambda x: (x["sector"], PIPELINES.index(x["pipeline"]), x["exptime"]))


def download_tess(prod, cb=None):
    path = _cache_path(prod["file"])
    if not os.path.exists(path) or os.path.getsize(path) < 2880:
        data = http_get("https://mast.stsci.edu/api/v0.1/Download/file", {"uri": prod["uri"]}, timeout=300)
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    return path


def read_tess_fits(path, flux="auto", quality_zero=True):
    """Načíta TESS LC FITS (SPOC/TESS-SPOC: PDCSAP_FLUX; QLP: KSPSAP_FLUX, alebo SAP_FLUX).
    Vracia (t_bjd, mag, err, info)."""
    from astropy.io import fits
    with fits.open(path, memmap=False) as h:
        hd0, hd1 = h[0].header, h[1].header
        d = h[1].data
        cols = d.columns.names
        if flux == "auto":
            # QLP do s55: KSPSAP_FLUX, od s56 (QLP v2 formát): DET_FLUX; SAP_FLUX len ako núdzová možnosť
            flux = next((c for c in ("PDCSAP_FLUX", "KSPSAP_FLUX", "DET_FLUX") if c in cols), "SAP_FLUX")
        f = np.array(d[flux], float)
        ecol = next((c for c in (flux + "_ERR", "KSPSAP_FLUX_ERR", "DET_FLUX_ERR") if c in cols), None)
        fe = np.array(d[ecol], float) if ecol else np.full(len(f), np.nan)
        t = np.array(d["TIME"], float) + float(hd1.get("BJDREFI", 2454833 if "KEPLERID" in hd0 else 2457000)) + float(hd1.get("BJDREFF", 0.0))
        qc = next((c for c in ("QUALITY", "SAP_QUALITY") if c in cols), None)
        q = np.array(d[qc], int) if qc else np.zeros(len(f), int)
        kepler = str(hd0.get("TELESCOP", "")).strip().upper() == "KEPLER" or "KEPLERID" in hd0
        info = {"sector": hd0.get("SECTOR"), "tmag": hd0.get("KEPMAG") if kepler else hd0.get("TESSMAG"),
                "tic": hd0.get("TICID") or hd0.get("OBJECT"), "flux_col": flux, "n_all": len(f),
                "mission": "Kepler" if kepler else "TESS", "quarter": hd0.get("QUARTER"), "kic": hd0.get("KEPLERID"),
                "exposure_s": cadence_s(hd1.get("TIMEDEL"), np.array(d["TIME"], float))}
    ok = np.isfinite(t) & np.isfinite(f) & (f > 0)
    if quality_zero:
        # Kepler: príznaky rolling band, kozmické žiarenie v kolaterále ap. označujú ~35 % dobrých bodov →
        # vynechajú sa len naozaj zlé body (maska „default“ ako lightkurve + impulzívne odľahlé body).
        # TESS (SPOC/TESS-SPOC/QLP): QUALITY == 0 (zlé body SPOC už majú PDCSAP = NaN; QLP 4096 = rozptýlené svetlo).
        ok &= (q & KEPLER_BAD) == 0 if info["mission"] == "Kepler" else q == 0
    t, f, fe = t[ok], f[ok], fe[ok]
    if len(f) == 0:
        return t, f, fe, info
    med = np.median(f)
    tm = info["tmag"] if isinstance(info["tmag"], (int, float)) and np.isfinite(info["tmag"]) else 0.0
    mag = tm - 2.5 * np.log10(f / med)
    err = 1.0857362 * fe / f
    if not np.isfinite(err).any():
        err = None
    info["n"] = len(t)
    return t, mag, err, info


# ------------------------------------------------------------------ Kepler
# AttitudeTweak|SafeMode|CoarsePoint|EarthPoint|Desat|ManualExclude|ImpulsiveOutlier|DetectorAnomaly|NoData|ThrusterFiring
KEPLER_BAD = 1 | 2 | 4 | 8 | 32 | 256 | 2048 | 16384 | 65536 | 1048576
KEPLER_COLORS = ["#AB47BC", "#CE93D8", "#8E24AA", "#BA68C8", "#7B1FA2", "#E1BEE7"]
# časové pečiatky súborov long cadence (kplrNNNNNNNNN-<stamp>_llc.fits) → štvrťrok Q0–Q17
KEPLER_LC_Q = {"2009131105131": 0, "2009166043257": 1, "2009259160929": 2, "2009350155506": 3,
               "2010078095331": 4, "2010174085026": 5, "2010265121752": 6, "2010355172524": 7,
               "2011073133259": 8, "2011177032512": 9, "2011271113734": 10, "2012004120508": 11,
               "2012088054726": 12, "2012179063303": 13, "2012277125453": 14, "2013011073258": 15,
               "2013098041711": 16, "2013131215648": 17}


def kic_from_tic(ra, dec):
    from .catalogs import tic
    r = tic(ra, dec)
    return (r or {}).get("kic") if r and "_error" not in r else None


def kepler_products(ra=None, dec=None, kic=None, short=True):
    """Zoznam svetelných kriviek Kepler (PDC, long 1800 s a short 60 s cadence) podľa KIC.
    KIC sa zistí z TIC (MAST), ak nie je zadané. Vracia list dict(quarter, cadence, exptime, uri, file, size, kic)."""
    if not kic:
        if ra is None or dec is None:
            return []
        kic = kic_from_tic(ra, dec)
        if not kic:
            return []
    kic = int(kic)
    js = mast_invoke({"service": "Mast.Caom.Filtered", "format": "json",
                      "params": {"columns": "obsid,obs_collection,target_name,t_exptime",
                                 "filters": [{"paramName": "obs_collection", "values": ["Kepler"]},
                                             {"paramName": "target_name", "values": [f"kplr{kic:09d}"]},
                                             {"paramName": "dataproduct_type", "values": ["timeseries"]}]}})
    obs = js.get("data") or []
    out = []
    prods = []
    ids = [str(o["obsid"]) for o in obs]
    for i in range(0, len(ids), 20):
        # MAST občas neodpovie (timeout) – 3 pokusy, potom chyba pre používateľa
        for attempt in range(3):
            try:
                pj = mast_invoke({"service": "Mast.Caom.Products", "format": "json",
                                  "params": {"obsid": ",".join(ids[i:i + 20])}}, timeout=120)
                break
            except (TimeoutError, OSError):
                if attempt == 2:
                    raise
        prods += pj.get("data") or []
    for p in prods:
        uri = p.get("dataURI") or ""
        fn = uri.rsplit("/", 1)[-1]
        m = re.match(r"kplr(\d{9})-(\d{13})_(llc|slc)\.fits$", fn)
        if not m or int(m.group(1)) != kic:
            continue
        cad = "LC" if m.group(3) == "llc" else "SC"
        if cad == "SC" and not short:
            continue
        q = KEPLER_LC_Q.get(m.group(2)) if cad == "LC" else None
        out.append({"quarter": q, "stamp": m.group(2), "cadence": cad, "exptime": 1800 if cad == "LC" else 60,
                    "uri": uri, "file": fn, "size": int(p.get("size") or 0), "kic": kic})
    uniq = {x["file"]: x for x in out}
    res = sorted(uniq.values(), key=lambda x: (x["stamp"], x["cadence"]))
    # pečiatka = koniec spracovaného úseku → SC mesiac patrí k najbližšiemu nasledujúcemu LC štvrťroku
    lc = sorted(KEPLER_LC_Q.items())
    for x in res:
        if x["quarter"] is None:
            nxt = [q for st, q in lc if st >= x["stamp"]]
            x["quarter"] = nxt[0] if nxt else 17
    return res


def download_kepler(prod, cb=None):
    return download_tess(prod, cb)


# ------------------------------------------------------------------ ZTF
def ztf(ra, dec, radius_arcsec=1.5, bands=("g", "r", "i")):
    """ZTF DR (IRSA): dict kľúč (filter, oid) -> (t_bjd, mag, err, info). Len catflags == 0."""
    raw = http_get("https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves",
                   {"POS": f"CIRCLE {ra} {dec} {radius_arcsec / 3600.0}", "BANDNAME": ",".join(bands),
                    "FORMAT": "csv", "BAD_CATFLAGS_MASK": 32768}, timeout=180)
    return parse_ztf_csv(raw.decode("utf-8", "replace"), ra, dec)


def parse_ztf_csv(text, ra, dec):
    rows = list(csv.DictReader(io.StringIO(text)))
    groups = {}
    for r in rows:
        try:
            if int(r.get("catflags") or 0) != 0:
                continue
            key = (r["filtercode"], r["oid"])
            groups.setdefault(key, []).append((float(r["mjd"]), float(r["mag"]), float(r["magerr"])))
        except (KeyError, ValueError):
            continue
    out = {}
    for (fc, oid), v in groups.items():
        a = np.array(v)
        if len(a) < 5:
            continue
        t = timesys.convert(a[:, 0], "MJD_UTC", "BJD_TDB", ra, dec)
        out[(fc, oid)] = (t, a[:, 1], a[:, 2], {"filter": fc, "oid": oid, "n": len(a)})
    return out


# ------------------------------------------------------------------ ASAS-SN
def asassn_available():
    try:
        import pyasassn  # noqa: F401
        return True
    except Exception:          # noqa: BLE001
        return False


def asassn(ra, dec, radius_arcsec=10.0):
    """ASAS-SN Sky Patrol v2 cez oficiálneho klienta (pip install skypatrol). dict filter -> (t, mag, err, info)."""
    from pyasassn.client import SkyPatrolClient
    client = SkyPatrolClient()
    lcs = client.cone_search(ra_deg=ra, dec_deg=dec, radius=radius_arcsec / 3600.0, catalog="master_list", download=True)
    df = lcs.data
    return _asassn_groups({c: df[c].to_numpy() for c in df.columns}, ra, dec, time_col="jd", filt_col="phot_filter")


def parse_asassn_csv(text, ra, dec):
    """CSV export zo Sky Patrol v1 (HJD, mag, mag_err, Filter, Camera) alebo v2 (jd, mag, mag_err, phot_filter, quality)."""
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
    rd = csv.DictReader(io.StringIO("\n".join(lines)))
    rows = list(rd)
    if not rows:
        return {}
    cols = {c.lower().strip(): c for c in rows[0].keys()}
    tc = cols.get("hjd") or cols.get("jd")
    fc = cols.get("filter") or cols.get("phot_filter")
    mc, ec = cols.get("mag"), cols.get("mag_err")
    qc = cols.get("quality")
    data = {"t": [], "mag": [], "err": [], "f": [], "q": []}
    for r in rows:
        m = str(r.get(mc, "")).strip()
        if not m or m.startswith(">") or m.startswith("<") or m == "99.99":
            continue
        try:
            data["t"].append(float(r[tc])); data["mag"].append(float(m)); data["err"].append(float(r[ec]))
        except (TypeError, ValueError):
            continue
        data["f"].append(str(r.get(fc, "V")).strip() if fc else "V")
        data["q"].append(str(r.get(qc, "G")).strip() if qc else "G")
    arr = {k: np.array(v) for k, v in data.items()}
    return _asassn_groups({"jd": arr["t"], "mag": arr["mag"], "mag_err": arr["err"], "phot_filter": arr["f"],
                           "quality": arr["q"]}, ra, dec, time_col="jd", filt_col="phot_filter",
                          system="HJD_UTC" if cols.get("hjd") else "HJD_UTC")


def _asassn_groups(d, ra, dec, time_col="jd", filt_col="phot_filter", system="HJD_UTC"):
    t = np.asarray(d[time_col], float); mag = np.asarray(d["mag"], float); err = np.asarray(d["mag_err"], float)
    flt = np.asarray(d.get(filt_col, np.full(len(t), "V"))).astype(str)
    q = np.asarray(d.get("quality", np.full(len(t), "G"))).astype(str)
    ok = np.isfinite(t) & np.isfinite(mag) & np.isfinite(err) & (err > 0) & (err < 0.3) & (mag < 30) & (q == "G")
    out = {}
    for f in np.unique(flt[ok]):
        m = ok & (flt == f)
        if m.sum() < 5:
            continue
        tb = timesys.convert(t[m], system, "BJD_TDB", ra, dec) if ra is not None else t[m]
        out[f] = (tb, mag[m], err[m], {"filter": f, "n": int(m.sum())})
    return out


# ================================================================== ďalšie prehliadky (v0.9)
PS1_COLORS = {"g": "#43A047", "r": "#E53935", "i": "#8D6E63", "z": "#7E57C2", "y": "#BDBDBD"}
GAIA_COLORS = {"G": "#FFEE58", "BP": "#42A5F5", "RP": "#EF5350"}
ATLAS_COLORS = {"c": "#26C6DA", "o": "#FF7043"}
WASP_COLORS = ["#AB47BC", "#BA68C8", "#CE93D8", "#8E24AA", "#9575CD", "#7E57C2", "#B39DDB", "#673AB7"]


def _ang_sep_deg(ra1, dec1, ra2, dec2):
    r = np.radians
    c = (np.sin(r(dec1)) * np.sin(r(dec2)) + np.cos(r(dec1)) * np.cos(r(dec2)) * np.cos(r(ra1 - ra2)))
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


# ------------------------------------------------------------------ Pan-STARRS DR2
PS1_FILTERS = {1: "g", 2: "r", 3: "i", 4: "z", 5: "y"}


def panstarrs(ra, dec, radius_arcsec=1.5):
    """Pan-STARRS1 DR2 detekcie (MAST Catalogs). dict filter -> (t_bjd, mag, err, info).
    Ak je v kruhu viac objektov, berie sa najbližší s najviac detekciami. obsTime = MJD (TAI)."""
    raw = http_get("https://catalogs.mast.stsci.edu/api/v0.1/panstarrs/dr2/detection.csv",
                   {"ra": ra, "dec": dec, "radius": radius_arcsec / 3600.0, "pagesize": 50000,
                    "columns": "[objID,obsTime,filterID,psfFlux,psfFluxErr,psfQfPerfect,infoFlag,infoFlag2,ra,dec]"},
                   timeout=180)
    return parse_panstarrs_csv(raw.decode("utf-8", "replace"), ra, dec)


def parse_panstarrs_csv(text, ra, dec):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        return {}
    by_obj = {}
    for r in rows:
        try:
            by_obj.setdefault(r["objID"], []).append(r)
        except KeyError:
            continue
    # najbližší objekt (vážene počtom detekcií – zlomky zdvojených objektov PS1 majú málo bodov)
    def score(item):
        rs = item[1]
        d = np.median([_ang_sep_deg(float(x["ra"]), float(x["dec"]), ra, dec) for x in rs]) * 3600
        return d - 0.02 * len(rs)
    obj, rs = min(by_obj.items(), key=score)
    t, mg, er, fl = [], [], [], []
    for r in rs:
        try:
            f = float(r["psfFlux"]); fe = float(r["psfFluxErr"]); q = float(r.get("psfQfPerfect") or 1)
            flag = int(r.get("infoFlag") or 0)
        except ValueError:
            continue
        # psfFlux v Jy; nevhodné: nekladný tok, zlá PSF (QfPerfect < 0.9), saturácia/defekty (bity 0x1000, 0x2000 v infoFlag)
        if not (f > 0 and fe > 0) or q < 0.9 or flag & (0x1000 | 0x2000):
            continue
        t.append(float(r["obsTime"]) - 37.0 / 86400.0)       # TAI → UTC
        mg.append(-2.5 * np.log10(f / 3631.0)); er.append(1.0857362 * fe / f)
        fl.append(PS1_FILTERS.get(int(r["filterID"]), "?"))
    t, mg, er, fl = map(np.asarray, (t, mg, er, fl))
    out = {}
    for f in ("g", "r", "i", "z", "y"):
        m = fl == f
        if m.sum() < 3:
            continue
        tb = timesys.convert(t[m], "MJD_UTC", "BJD_TDB", ra, dec)
        o = np.argsort(tb)
        out[f] = (tb[o], mg[m][o], er[m][o], {"filter": f, "objID": obj, "n": int(m.sum())})
    return out


# ------------------------------------------------------------------ Gaia DR3 epoch photometry
def gaia_source(ra, dec, radius_arcsec=2.0):
    """Najbližší zdroj Gaia DR3 s epochovou fotometriou: (source_id, G) alebo None."""
    q = (f"SELECT TOP 5 source_id, phot_g_mean_mag, has_epoch_photometry, "
         f"DISTANCE(POINT(ra,dec),POINT({ra},{dec})) AS d FROM gaiadr3.gaia_source "
         f"WHERE 1=CONTAINS(POINT(ra,dec),CIRCLE({ra},{dec},{radius_arcsec / 3600.0})) ORDER BY d")
    raw = http_get("https://gea.esac.esa.int/tap-server/tap/sync",
                   data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q}, timeout=120)
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))):
        if str(r.get("has_epoch_photometry", "")).lower() in ("true", "1", "t"):
            return int(r["source_id"]), float(r["phot_g_mean_mag"] or "nan")
    return None


def gaia_epoch(ra, dec, source_id=None):
    """Gaia DR3 epochová fotometria G, BP, RP. dict pásmo -> (t_bjd_tdb, mag, err, info)."""
    if source_id is None:
        s = gaia_source(ra, dec)
        if s is None:
            return {}
        source_id = s[0]
    path = _cache_path(f"gaia_dr3_{source_id}_epoch.csv")
    if not os.path.exists(path) or os.path.getsize(path) < 100:
        raw = None
        for attempt in range(3):            # server Gaia občas vráti 500 / spojenie zavrie – skúsiť znova
            try:
                raw = http_get("https://gea.esac.esa.int/data-server/data",
                               {"RETRIEVAL_TYPE": "EPOCH_PHOTOMETRY", "ID": f"Gaia DR3 {source_id}", "FORMAT": "CSV",
                                "DATA_STRUCTURE": "DATAMODEL_GAIA", "RELEASE": "Gaia DR3"}, timeout=400)
                break
            except Exception:  # noqa: BLE001
                if attempt == 2:
                    raise
        with open(path, "wb") as f:
            f.write(raw)
    with open(path, encoding="utf-8", errors="replace") as f:
        return parse_gaia_epoch_csv(f.read(), ra, dec)


def _tuple_arr(s, dtype=float):
    s = str(s).strip().strip('"').strip("()[]")
    if not s:
        return np.zeros(0, dtype)
    out = []
    for x in s.split(","):
        x = x.strip()
        if dtype is bool:
            out.append(x.lower() in ("true", "1", "t"))
        else:
            try:
                out.append(float(x))
            except ValueError:
                out.append(np.nan)
    return np.asarray(out, dtype)


def parse_gaia_epoch_csv(text, ra=None, dec=None):
    """CSV Gaia DR3 (DATAMODEL_GAIA: jeden riadok = zdroj, polia v zátvorkách) alebo
    tabuľka po prechodoch (stĺpec band, time, mag). Čas = BJD(TCB) − 2455197.5 → BJD_TDB."""
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
    rd = list(csv.DictReader(io.StringIO("\n".join(lines))))
    if not rd:
        return {}
    out = {}
    r0 = rd[0]
    bands = {"G": ("g_transit_time", "g_transit_mag", "g_transit_flux_over_error", "variability_flag_g_reject"),
             "BP": ("bp_obs_time", "bp_mag", "bp_flux_over_error", "variability_flag_bp_reject"),
             "RP": ("rp_obs_time", "rp_mag", "rp_flux_over_error", "variability_flag_rp_reject")}
    if "g_transit_time" in r0:
        for b, (tc, mc, sc, rc) in bands.items():
            t = _tuple_arr(r0.get(tc)); m = _tuple_arr(r0.get(mc)); snr = _tuple_arr(r0.get(sc))
            rej = _tuple_arr(r0.get(rc), bool) if r0.get(rc) else np.zeros(len(t), bool)
            n = min(len(t), len(m), len(snr))
            t, m, snr = t[:n], m[:n], snr[:n]
            rej = rej[:n] if len(rej) >= n else np.zeros(n, bool)
            _gaia_band(out, b, t, m, snr, rej, r0.get("source_id"))
    elif "band" in r0:                                   # starší formát INDIVIDUAL
        for b in ("G", "BP", "RP"):
            rs = [r for r in rd if r.get("band") == b]
            t = np.array([float(r["time"] or "nan") for r in rs]); m = np.array([float(r["mag"] or "nan") for r in rs])
            snr = np.array([float(r.get("flux_over_error") or "nan") for r in rs])
            rej = np.array([str(r.get("rejected_by_variability", "")).lower() == "true" for r in rs])
            _gaia_band(out, b, t, m, snr, rej, rs[0].get("source_id") if rs else None)
    return out


def _gaia_band(out, b, t, m, snr, rej, sid):
    ok = np.isfinite(t) & np.isfinite(m) & np.isfinite(snr) & (snr > 0) & ~rej
    if ok.sum() < 3:
        return
    from astropy.time import Time
    jd_tcb = t[ok] + 2455197.5
    tdb = Time(jd_tcb, format="jd", scale="tcb").tdb.jd
    err = 1.0857362 / snr[ok]
    o = np.argsort(tdb)
    out[b] = (tdb[o], m[ok][o], err[o], {"filter": b, "source_id": sid, "n": int(ok.sum())})


# ------------------------------------------------------------------ SuperWASP DR1 (NASA Exoplanet Archive)
WASP_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"


def superwasp_list(ra, dec, radius_arcsec=15.0):
    """Zdroje SuperWASP DR1 v okolí: list dict(sourceid, tile, sep, npts, mag), najbližší prvý."""
    r = radius_arcsec / 3600.0
    cosd = max(np.cos(np.radians(dec)), 1e-3)
    q = (f"select sourceid,tile,ra,dec,npts,wasp_mag from superwasptimeseries where "
         f"ra between {ra - r / cosd} and {ra + r / cosd} and dec between {dec - r} and {dec + r}")
    raw = http_get(WASP_TAP, data={"query": q, "format": "csv"}, timeout=120)
    out = []
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))):
        try:
            sep = float(_ang_sep_deg(float(row["ra"]), float(row["dec"]), ra, dec)) * 3600
        except (KeyError, ValueError):
            continue
        if sep <= radius_arcsec:
            out.append({"sourceid": row["sourceid"], "tile": row["tile"], "sep": sep,
                        "npts": int(float(row["npts"] or 0)), "mag": float(row["wasp_mag"] or "nan")})
    return sorted(out, key=lambda x: x["sep"])


def superwasp(ra, dec, radius_arcsec=15.0, detrended=True, split_camera=True):
    """Svetelná krivka SuperWASP najbližšieho zdroja. dict kľúč -> (t_bjd, mag, err, info).
    Kľúč = kamera (každá kamera má vlastný nulový bod → samostatná sada na normalizáciu)."""
    lst = superwasp_list(ra, dec, radius_arcsec)
    if not lst:
        return {}
    s = lst[0]
    fn = s["sourceid"] + ".fits"
    path = _cache_path("wasp_" + fn)
    if not os.path.exists(path) or os.path.getsize(path) < 2880:
        url = ("https://exoplanetarchive.ipac.caltech.edu/data/ETSS/SuperWASP/FITS/DR1/"
               f"{s['tile']}/" + urllib_quote(fn))
        data = http_get(url, timeout=300)
        with open(path, "wb") as f:
            f.write(data)
    return read_superwasp_fits(path, ra, dec, detrended, split_camera)


def urllib_quote(s):
    import urllib.parse
    return urllib.parse.quote(s)


def read_superwasp_fits(path, ra=None, dec=None, detrended=True, split_camera=True):
    """TMID = (HJD − JD_REF)·86400 s, HJD v UTC; tok v µVega: mag = 15 − 2.5 log10(F)."""
    from astropy.io import fits
    with fits.open(path, memmap=False) as h:
        hd = h[0].header; d = h[1].data
        jdref = float(hd.get("JD_REF", 2453005.5))
        ra = ra if ra is not None else float(hd.get("RA_OBJ", 0))
        dec = dec if dec is not None else float(hd.get("DEC_OBJ", 0))
        col = "TAMFLUX2" if detrended and "TAMFLUX2" in d.columns.names else "FLUX2"
        t = jdref + np.asarray(d["TMID"], float) / 86400.0
        f = np.asarray(d[col], float); fe = np.asarray(d[col + "_ERR"], float)
        img = np.asarray(d["IMAGEID"]).astype(str)
        name = str(hd.get("OBJNAME", os.path.basename(path)))
    ok = np.isfinite(t) & np.isfinite(f) & (f > 0) & np.isfinite(fe) & (fe > 0)
    mag = 15.0 - 2.5 * np.log10(np.where(ok, f, 1.0)); err = 1.0857362 * fe / np.where(ok, f, 1.0)
    ok &= err < 0.3
    # len extrémne odľahlé body (> 2.5 mag od mediánu kamery) – hlboké zákryty EA musia zostať
    cam = np.array([s[:3] for s in img]) if split_camera else np.full(len(t), "all")
    out = {}
    for c in np.unique(cam[ok]):
        m = ok & (cam == c)
        if m.sum() < 20:
            continue
        m &= np.abs(mag - np.median(mag[m])) < 2.5
        tb = timesys.convert(t[m], "HJD_UTC", "BJD_TDB", ra, dec)
        out[c] = (tb, mag[m], err[m], {"camera": c, "object": name, "flux_col": col, "n": int(m.sum())})
    return out


# ------------------------------------------------------------------ ATLAS forced photometry
ATLAS_URL = "https://fallingstar-data.com/forcedphot"


def atlas_token(username, password):
    """Jednorazové získanie API tokenu (heslo sa neukladá)."""
    import json
    raw = http_get(ATLAS_URL + "/api-token-auth/", data={"username": username, "password": password}, timeout=60)
    return json.loads(raw.decode())["token"]


def _atlas_req(url, token, method="GET", data=None, timeout=120):
    import json
    import urllib.error
    import urllib.parse
    import urllib.request
    from .catalogs import UA
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method,
                                 headers={"Authorization": f"Token {token}", "Accept": "application/json",
                                          "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read()
            return r.status, (json.loads(txt) if txt[:1] in (b"{", b"[") else txt), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


def atlas(ra, dec, token, mjd_min=None, cb=None, max_wait=3600, sleep=None):
    """Fronta ATLAS forced photometry: zaradí úlohu, čaká na výsledok, stiahne a zmaže úlohu.
    dict filter -> (t_bjd, mag, err, info). cb(frakcia) – volá sa počas čakania."""
    import time
    sleep = sleep or time.sleep
    data = {"ra": ra, "dec": dec, "use_reduced": False}
    if mjd_min is not None:
        data["mjd_min"] = mjd_min
    task = None
    t_start = time.time()
    while task is None:
        st, js, hd = _atlas_req(ATLAS_URL + "/queue/", token, "POST", data)
        if st == 201:
            task = js["url"]
        elif st == 429:
            sleep(int(str(hd.get("Retry-After", "10")).strip() or 10))
        else:
            raise RuntimeError(f"ATLAS: HTTP {st} {str(js)[:200]}")
        if time.time() - t_start > max_wait:
            raise TimeoutError("ATLAS: fronta neodpovedá")
    result = None
    while result is None:
        st, js, hd = _atlas_req(task, token)
        if st == 200 and isinstance(js, dict):
            if js.get("finishtimestamp"):
                if js.get("error_msg"):
                    _atlas_req(task, token, "DELETE")
                    raise RuntimeError("ATLAS: " + str(js["error_msg"]))
                result = js["result_url"]; break
        if cb:
            cb(min(0.9, (time.time() - t_start) / max_wait))
        if time.time() - t_start > max_wait:
            raise TimeoutError("ATLAS: úloha sa nedokončila včas (je stále vo fronte na serveri)")
        ra_ = str(hd.get("Retry-After", "")).strip()
        sleep(int(ra_) if ra_.isdigit() else 10)
    st, txt, _ = _atlas_req(result, token, timeout=300)
    if st != 200:
        raise RuntimeError(f"ATLAS: výsledok HTTP {st}")
    _atlas_req(task, token, "DELETE")
    text = txt.decode("utf-8", "replace") if isinstance(txt, bytes) else str(txt)
    return parse_atlas(text, ra, dec)


def parse_atlas(text, ra, dec, max_err=0.2, min_snr=5.0):
    """Výstup ATLAS forced photometry (###MJD m dm uJy duJy F err chi/N ...). Filtre c (cyan) a o (orange).
    Odstránené: err ≠ 0 (zlý fit), záporný/nízky S/N tok, dm > max_err, chi/N > 10."""
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return {}
    hdr = lines[0].lstrip("#").split()
    idx = {h: i for i, h in enumerate(hdr)}
    need = ("MJD", "m", "dm", "uJy", "duJy", "F")
    if not all(k in idx for k in need):
        raise ValueError(_tr("e_atlas_fmt"))
    rows = {k: [] for k in ("t", "m", "e", "f")}
    for l in lines[1:]:
        p = l.split()
        if len(p) < len(hdr):
            continue
        try:
            fl = float(p[idx["uJy"]]); dfl = float(p[idx["duJy"]])
            if "err" in idx and int(float(p[idx["err"]])) != 0:
                continue
            if "chi/N" in idx and float(p[idx["chi/N"]]) > 10:
                continue
            if not (fl > 0 and dfl > 0 and fl / dfl >= min_snr):
                continue
            m = 23.9 - 2.5 * np.log10(fl); e = 1.0857362 * dfl / fl
            if e > max_err:
                continue
            rows["t"].append(float(p[idx["MJD"]])); rows["m"].append(m); rows["e"].append(e); rows["f"].append(p[idx["F"]])
        except ValueError:
            continue
    t, m, e, f = (np.asarray(rows[k]) for k in ("t", "m", "e", "f"))
    out = {}
    for b in np.unique(f):
        s = f == b
        if s.sum() < 5:
            continue
        tb = timesys.convert(t[s], "MJD_UTC", "BJD_TDB", ra, dec)
        o = np.argsort(tb)
        out[str(b)] = (tb[o], m[s][o], e[s][o], {"filter": str(b), "n": int(s.sum())})
    return out


def cadence_s(timedel_d=None, time_d=None):
    """Doba jedného bodu [s]: TIMEDEL z hlavičky FITS (kadencia v dňoch), inak medián rozdielov časov.
    Pri TESS a Kepler sa snímky (2 s, 6 s) sčítavajú počas celej kadencie, takže okno, cez ktoré je
    bod priemerom svetla, je kadencia. None, ak sa nedá určiť."""
    try:
        v = float(timedel_d)
        if np.isfinite(v) and v > 0:
            return round(v * 86400.0, 3)
    except (TypeError, ValueError):
        pass
    if time_d is not None:
        dt = np.diff(np.asarray(time_d, float)[np.isfinite(time_d)])
        dt = dt[dt > 0]
        if len(dt) >= 3:
            return round(float(np.median(dt)) * 86400.0, 3)
    return None


C_KM_S = 299792.458


def tess_target_time(time_btjd, timecorr_d, ra, dec, bjdref=2457000.0):
    """BJD_TDB hviezdy z časov FFI / TESScut. TIME v FFI je barycentrický čas pre jeden pevný smer
    v obraze, nie pre hviezdu (Handberg a kol. 2021, AJ 162, 170, kap. 3.3); stĺpec TIMECORR je
    korekcia, ktorá sa k času na palube pripočítala. Čas na palube t_sc = TIME − TIMECORR; čas
    hviezdy = t_sc + r·n/c, r = barycentrická poloha stredu Zeme (astropy), n = smer k hviezde.
    Poloha TESS voči Zemi (do ~60 R_Z) sa zanedbáva: chyba ≤ 1.3 s."""
    from astropy import units as u
    from astropy.coordinates import get_body_barycentric
    from astropy.time import Time
    t_sc = np.asarray(time_btjd, float) - np.asarray(timecorr_d, float) + float(bjdref)
    r = get_body_barycentric("earth", Time(t_sc, format="jd", scale="tdb")).xyz.to_value(u.km).T
    a, d = np.radians(float(ra)), np.radians(float(dec))
    n = np.array([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)])
    return t_sc + (r @ n) / C_KM_S / 86400.0


# ------------------------------------------------------------------ TESSCut (vlastná fotometria z FFI)
def tesscut_sectors(ra, dec):
    import json
    raw = http_get("https://mast.stsci.edu/tesscut/api/v0.1/sector", {"ra": ra, "dec": dec, "radius": "1m"}, timeout=60)
    js = json.loads(raw.decode())
    return sorted({int(r["sector"]) for r in js.get("results", [])})


def tesscut_download(ra, dec, sector, size=15):
    import zipfile
    path = _cache_path(f"tesscut_{ra:.5f}_{dec:+.5f}_s{sector}_{size}.zip")
    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        data = http_get("https://mast.stsci.edu/tesscut/api/v0.1/astrocut",
                        {"ra": ra, "dec": dec, "y": size, "x": size, "sector": sector}, timeout=600)
        with open(path + ".part", "wb") as f:
            f.write(data)
        os.replace(path + ".part", path)
    out = []
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.endswith(".fits"):
                fp = _cache_path(os.path.basename(n))
                if not os.path.exists(fp):
                    with open(fp, "wb") as f:
                        f.write(z.read(n))
                out.append(fp)
    return out


def tesscut_photometry(path, ra=None, dec=None, ap_sigma=3.0, quality_zero=True):
    """Apertúrna fotometria z výrezu FFI: apertúra = súvislá oblasť okolo cieľa nad prahom
    (medián obrazu + ap_sigma·σ), pozadie = medián pixelov mimo hviezd v každom snímku.
    Vracia (t_bjd, mag, err, info). Pre jasné hviezdy a nekontaminované polia.
    Čas: BJD_TDB hviezdy (tess_target_time) – TIME výrezu platí pre iný smer v obraze a líši sa
    o sekundy až desiatky sekúnd. Bez stĺpca TIMECORR ostane TIME a info["time_note"] to povie."""
    from astropy.io import fits
    from scipy import ndimage
    with fits.open(path, memmap=False) as h:
        d = h[1].data; hd0 = h[0].header; hd1 = h[1].header
        flux = np.asarray(d["FLUX"], float)                      # (n, ny, nx)
        ferr = np.asarray(d["FLUX_ERR"], float) if "FLUX_ERR" in d.columns.names else None
        bjdref = float(hd1.get("BJDREFI", 2457000)) + float(hd1.get("BJDREFF", 0.0))
        time = np.asarray(d["TIME"], float)
        t = time + bjdref
        tc = np.asarray(d["TIMECORR"], float) if "TIMECORR" in d.columns.names else None
        rt = ra if ra is not None else hd0.get("RA_OBJ")
        dt_ = dec if dec is not None else hd0.get("DEC_OBJ")
        if tc is not None and rt is not None and dt_ is not None:
            ok_t = np.isfinite(time) & np.isfinite(tc)
            t = np.full(len(time), np.nan)
            t[ok_t] = tess_target_time(time[ok_t], tc[ok_t], rt, dt_, bjdref)
            shift = (t[ok_t] - (time[ok_t] + bjdref)) * 86400.0
            time_note = (f"time of the target (TIMECORR): {shift.min():+.1f} to {shift.max():+.1f} s"
                         if len(shift) else "time of the target (TIMECORR)")
        else:
            time_note = "TIME as given (no TIMECORR or coordinates): off by up to tens of seconds"
        q = np.asarray(d["QUALITY"], int) if "QUALITY" in d.columns.names else np.zeros(len(t), int)
        sector = hd0.get("SECTOR")
        exposure_s = cadence_s(hd1.get("TIMEDEL"), time - tc if tc is not None else time)
        try:
            from astropy.wcs import WCS
            w = WCS(h[2].header)
            cx, cy = w.all_world2pix([[ra, dec]], 0)[0] if ra is not None else (None, None)
        except Exception:  # noqa: BLE001
            cx = cy = None
    good = np.isfinite(t) & np.isfinite(flux.reshape(len(t), -1)).any(axis=1)
    if quality_zero:
        good &= q == 0
    img = np.nanmedian(flux[good], axis=0)
    ny, nx = img.shape
    if cx is None or not (0 <= cx < nx and 0 <= cy < ny):
        cx, cy = (nx - 1) / 2, (ny - 1) / 2
    ix, iy = int(round(cx)), int(round(cy))
    med = np.nanmedian(img); sig = 1.4826 * np.nanmedian(np.abs(img - med))
    mask = img > med + ap_sigma * sig
    lab, _ = ndimage.label(mask)
    # oblasť obsahujúca cieľ (alebo najbližší jasný pixel), max. 3 px od stredu
    target = lab[iy, ix]
    if target == 0:
        yy, xx = np.nonzero(mask)
        if len(yy):
            k = np.argmin((yy - cy) ** 2 + (xx - cx) ** 2)
            if (yy[k] - cy) ** 2 + (xx[k] - cx) ** 2 <= 9:
                target = lab[yy[k], xx[k]]
    ap = lab == target if target else np.zeros_like(mask)
    if ap.sum() == 0:
        yy, xx = np.mgrid[:ny, :nx]
        ap = (yy - cy) ** 2 + (xx - cx) ** 2 <= 4
    # obmedziť na pixely s ≥ 5 % maxima (bez dlhých krídel suseda)
    ap &= img >= 0.05 * np.nanmax(img[ap])
    bkg_mask = ~ndimage.binary_dilation(mask, iterations=2)
    if bkg_mask.sum() < 10:
        bkg_mask = img < np.nanpercentile(img, 30)
    bkg = np.nanmedian(flux[:, bkg_mask], axis=1)
    f = np.nansum(flux[:, ap], axis=1) - ap.sum() * bkg
    if ferr is not None:
        fe = np.sqrt(np.nansum(ferr[:, ap] ** 2, axis=1))
    else:
        fe = np.full(len(f), np.nan)
    ok = good & np.isfinite(f) & (f > 0)
    t, f, fe = t[ok], f[ok], fe[ok]
    info = {"sector": sector, "n_ap": int(ap.sum()), "n": int(len(t)), "exposure_s": exposure_s,
            "time_note": time_note}
    if len(f) == 0:
        return t, f, fe, info
    mag = -2.5 * np.log10(f / np.median(f)) + 10.0
    err = 1.0857362 * fe / f
    return t, mag, (err if np.isfinite(err).any() else None), info
