"""Údaje o hviezde z katalógov: VSX (AAVSO), SIMBAD, GCVS (VizieR), Gaia DR3 (vrátane klasifikácie
premennosti a zákrytových dvojhviezd), TIC (TESS Input Catalog). Len štandardná knižnica + JSON/CSV.

Každá funkcia vracia slovník (alebo None) a nikdy nespadne na sieťovej chybe – chyba sa vráti
v kľúči "_error", aby GUI vedelo ukázať, čo nevyšlo.
"""
from __future__ import annotations

import csv
import io
import json
import math
import urllib.parse
import urllib.request

UA = "LCs_analysis (variable star light-curve analysis)"
TIMEOUT = 40


def http_get(url, params=None, data=None, timeout=TIMEOUT):
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    body = urllib.parse.urlencode(data).encode() if isinstance(data, dict) else data
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# zrkadlá: pri výpadku hlavného servera (CDS mal v r. 2026 dlhšie výpadky, VSX občas 502) sa skúsi ďalší
SIMBAD_TAP = ("https://simbad.cds.unistra.fr/simbad/sim-tap/sync",
              "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync")
VIZIER_ASU = ("https://vizier.cds.unistra.fr/viz-bin/asu-tsv",
              "https://vizier.cfa.harvard.edu/viz-bin/asu-tsv")
VSX_API = ("https://vsx.aavso.org/index.php",
           "https://www.aavso.org/vsx/index.php")


def _transient(e):
    """Chyba, pri ktorej má zmysel skúsiť znova alebo zrkadlo (výpadok, preťaženie, timeout).
    404 sa berie tiež: CDS pri výpadku vracia stránku „Page unavailable“ s kódom 404."""
    import urllib.error
    if isinstance(e, urllib.error.HTTPError):
        return e.code in (404, 408, 429, 500, 502, 503, 504)
    return isinstance(e, (urllib.error.URLError, TimeoutError, ConnectionError, OSError))


def http_get_any(urls, params=None, data=None, timeout=TIMEOUT, retries=1, pause=2.0):
    """http_get postupne na zrkadlá; pri prechodnej chybe 1 opakovanie na tom istom serveri.
    Ak zlyhajú všetky, vyhodí chybu hlavného servera (tá je pre používateľa najzrozumiteľnejšia)."""
    import time
    first = None
    for u in urls:
        for k in range(retries + 1):
            try:
                return http_get(u, params, data, timeout)
            except Exception as e:  # noqa: BLE001
                first = first or e
                if not _transient(e):
                    raise
                if k < retries:
                    time.sleep(pause)
    raise first


def friendly_error(service, e):
    """Zrozumiteľný text chyby pre tabuľku katalógov (CZ/EN podľa jazyka aplikácie)."""
    import urllib.error
    from ..i18n import tr
    if isinstance(e, urllib.error.HTTPError):
        if e.code == 404:
            why = tr("cat_err_404")
        elif e.code >= 500:
            why = tr("cat_err_5xx", c=e.code)
        else:
            why = f"HTTP {e.code}"
    elif isinstance(e, (TimeoutError,)) or "timed out" in str(e):
        why = tr("cat_err_timeout")
    elif isinstance(e, urllib.error.URLError):
        why = tr("cat_err_net", e=getattr(e, "reason", e))
    else:
        why = str(e)
    return f"{service}: {why}"


def resolve_name(name):
    """Súradnice z mena cez MAST (resolver SIMBAD/NED s vyrovnávacou pamäťou MAST) – záloha,
    keď SIMBAD aj VSX nie sú dostupné. Vracia dict(name, ra, dec, otype, resolver) alebo None."""
    try:
        js = mast_invoke({"service": "Mast.Name.Lookup", "params": {"input": name, "format": "json"}})
        rc = (js or {}).get("resolvedCoordinate") or []
        if not rc:
            return None
        r = rc[0]
        return {"name": r.get("canonicalName"), "ra": _f(r.get("ra")), "dec": _f(r.get("decl")),
                "otype": r.get("objectType"), "resolver": f"MAST ({r.get('resolver', '')})"}
    except Exception as e:  # noqa: BLE001
        return {"_error": friendly_error("MAST", e)}


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ súradnice
def parse_ra(s):
    """RA v stupňoch z 'hh mm ss.s', 'hh:mm:ss' alebo stupňov."""
    s = str(s).strip().replace(":", " ").replace("h", " ").replace("m", " ").replace("s", " ")
    p = s.split()
    if len(p) >= 2:
        h, m = float(p[0]), float(p[1]); sec = float(p[2]) if len(p) > 2 else 0.0
        return 15.0 * (h + m / 60 + sec / 3600)
    return float(p[0])


def parse_dec(s):
    s = str(s).strip().replace(":", " ").replace("°", " ").replace("'", " ").replace('"', " ").replace("d", " ")
    p = s.split()
    if len(p) >= 2:
        sign = -1.0 if p[0].startswith("-") else 1.0
        d, m = abs(float(p[0])), float(p[1]); sec = float(p[2]) if len(p) > 2 else 0.0
        return sign * (d + m / 60 + sec / 3600)
    return float(p[0])


def fmt_ra(ra):
    h = ra / 15.0; hh = int(h); mm = int((h - hh) * 60); ss = ((h - hh) * 60 - mm) * 60
    return f"{hh:02d} {mm:02d} {ss:05.2f}"


def fmt_dec(dec):
    sgn = "-" if dec < 0 else "+"; d = abs(dec); dd = int(d); mm = int((d - dd) * 60); ss = ((d - dd) * 60 - mm) * 60
    return f"{sgn}{dd:02d} {mm:02d} {ss:04.1f}"


# ------------------------------------------------------------------ VSX
def vsx(name=None, ra=None, dec=None, radius_deg=0.01):
    """AAVSO VSX: názov, typ premennosti, perióda, epocha, rozsah jasnosti, spektrum."""
    try:
        if name:
            raw = http_get_any(VSX_API, {"view": "api.object", "ident": name, "format": "json"})
            o = json.loads(raw).get("VSXObject")
        else:
            raw = http_get_any(VSX_API,
                               {"view": "api.list", "ra": ra, "dec": dec, "radius": radius_deg, "format": "json"})
            lst = json.loads(raw).get("VSXObjects", {}).get("VSXObject", [])
            o = lst[0] if lst else None
        if not o:
            return None
        return {"name": o.get("Name"), "auid": o.get("AUID"), "ra": _f(o.get("RA2000")), "dec": _f(o.get("Declination2000")),
                "type": o.get("VariabilityType"), "period": _f(o.get("Period")), "epoch": _f(o.get("Epoch")),
                "max": o.get("MaxMag"), "min": o.get("MinMag"), "sptype": o.get("SpectralType"),
                "ecl_dur": o.get("EclipseDuration"), "oid": o.get("OID"), "const": o.get("Constellation")}
    except Exception as e:                       # noqa: BLE001
        return {"_error": friendly_error("VSX", e)}


# ------------------------------------------------------------------ SIMBAD (TAP)
def simbad(name=None, ra=None, dec=None, radius_deg=0.003):
    try:
        if name:
            nm = name.replace("'", "''")
            where = f"b.oid IN (SELECT oidref FROM ident WHERE id = '{nm}')"
        else:
            where = f"1=CONTAINS(POINT('ICRS', b.ra, b.dec), CIRCLE('ICRS', {ra}, {dec}, {radius_deg}))"
        q = ("SELECT TOP 1 b.main_id, b.ra, b.dec, b.otype, b.sp_type, b.plx_value, b.rvz_radvel, "
             "(SELECT TOP 1 f.flux FROM flux f WHERE f.oidref = b.oid AND f.filter = 'V') AS vmag, "
             "(SELECT TOP 1 f.flux FROM flux f WHERE f.oidref = b.oid AND f.filter = 'B') AS bmag "
             f"FROM basic b WHERE {where}")
        raw = http_get_any(SIMBAD_TAP, {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json", "QUERY": q})
        js = json.loads(raw)
        if not js.get("data"):
            return None
        cols = [c["name"] for c in js["metadata"]]
        r = dict(zip(cols, js["data"][0]))
        out = {"main_id": r.get("main_id"), "ra": _f(r.get("ra")), "dec": _f(r.get("dec")), "otype": r.get("otype"),
               "sptype": r.get("sp_type"), "plx": _f(r.get("plx_value")), "rv": _f(r.get("rvz_radvel")),
               "V": _f(r.get("vmag")), "B": _f(r.get("bmag"))}
        # identifikátory (HD, HIP, TYC, Gaia, TIC ...)
        mid = str(out["main_id"]).replace("'", "''")
        raw = http_get_any(SIMBAD_TAP,
                           {"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json",
                        "QUERY": f"SELECT i2.id FROM ident i1 JOIN ident i2 ON i1.oidref = i2.oidref WHERE i1.id = '{mid}'"})
        out["ids"] = [row[0] for row in json.loads(raw).get("data", [])]
        return out
    except Exception as e:                       # noqa: BLE001
        return {"_error": friendly_error("SIMBAD", e)}


# ------------------------------------------------------------------ VizieR (GCVS)
def gcvs(ra, dec, radius_arcsec=30):
    try:
        raw = http_get_any(VIZIER_ASU,
                       {"-source": "B/gcvs/gcvs_cat", "-c": f"{ra} {dec:+}", "-c.rs": radius_arcsec,
                        "-out": "GCVS,VarType,magMax,Min1,Min2,Epoch,Period,SpType", "-out.max": 1})
        lines = [l for l in raw.decode("utf-8", "replace").splitlines() if l and not l.startswith("#")]
        if len(lines) < 3:
            return None
        hdr = lines[0].split("\t"); vals = lines[2].split("\t")    # 1. riadok mená, 2. jednotky/oddelovač
        d = {h.strip(): v.strip() for h, v in zip(hdr, vals)}
        return {"name": d.get("GCVS"), "type": d.get("VarType"), "max": d.get("magMax"), "min1": d.get("Min1"),
                "min2": d.get("Min2"), "epoch": _f(d.get("Epoch")), "period": _f(d.get("Period")), "sptype": d.get("SpType")}
    except Exception as e:                       # noqa: BLE001
        return {"_error": friendly_error("GCVS/VizieR", e)}


# ------------------------------------------------------------------ Gaia DR3 (ESA TAP)
def _gaia_tap(q):
    raw = http_get("https://gea.esac.esa.int/tap-server/tap/sync",
                   data={"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "csv", "QUERY": q})
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))))


def gaia(ra, dec, radius_deg=0.0015):
    """Najbližší zdroj Gaia DR3 + astrofyzikálne parametre + klasifikácia premennosti + EB riešenie."""
    try:
        rows = _gaia_tap(
            "SELECT TOP 1 source_id, ra, dec, phot_g_mean_mag, bp_rp, parallax, parallax_error, ruwe, "
            "phot_variable_flag, pmra, pmdec, radial_velocity, "
            f"DISTANCE(POINT(ra, dec), POINT({ra}, {dec})) AS dist "
            "FROM gaiadr3.gaia_source WHERE 1 = CONTAINS(POINT(ra, dec), "
            f"CIRCLE({ra}, {dec}, {radius_deg})) ORDER BY phot_g_mean_mag ASC")
        if not rows:
            return None
        g = rows[0]; sid = g["source_id"]
        out = {"source_id": sid, "G": _f(g["phot_g_mean_mag"]), "bp_rp": _f(g["bp_rp"]), "plx": _f(g["parallax"]),
               "plx_err": _f(g["parallax_error"]), "ruwe": _f(g["ruwe"]), "var_flag": g["phot_variable_flag"],
               "rv": _f(g["radial_velocity"]), "ra": _f(g["ra"]), "dec": _f(g["dec"]),
               "sep_arcsec": (_f(g["dist"]) or 0) * 3600}
        if out["plx"] and out["plx"] > 0:
            out["dist_pc"] = 1000.0 / out["plx"]
            if out["G"] is not None:
                out["M_G"] = out["G"] + 5 * math.log10(out["plx"] / 100.0)
        ap = _gaia_tap("SELECT teff_gspphot, logg_gspphot, distance_gspphot, radius_flame, mass_flame, lum_flame "
                       f"FROM gaiadr3.astrophysical_parameters WHERE source_id = {sid}")
        if ap:
            a = ap[0]
            out.update(teff=_f(a["teff_gspphot"]), logg=_f(a["logg_gspphot"]), dist_gsp=_f(a["distance_gspphot"]),
                       radius=_f(a["radius_flame"]), mass=_f(a["mass_flame"]), lum=_f(a["lum_flame"]))
        if out["var_flag"] == "VARIABLE":
            vc = _gaia_tap("SELECT best_class_name, best_class_score FROM gaiadr3.vari_classifier_result "
                           f"WHERE source_id = {sid}")
            if vc:
                out["vari_class"] = vc[0]["best_class_name"]; out["vari_score"] = _f(vc[0]["best_class_score"])
            eb = _gaia_tap("SELECT frequency, frequency_error, model_type, derived_primary_ecl_depth, "
                           "derived_secondary_ecl_depth FROM gaiadr3.vari_eclipsing_binary "
                           f"WHERE source_id = {sid}")
            if eb and _f(eb[0]["frequency"]):
                f = _f(eb[0]["frequency"])
                out["eb_period"] = 1.0 / f
                out["eb_model"] = eb[0]["model_type"]
            for tab, col in (("vari_rrlyrae", "pf"), ("vari_cepheid", "pf")):
                if out.get("vari_class", "").startswith("RR" if tab == "vari_rrlyrae" else "CEP"):
                    r = _gaia_tap(f"SELECT {col} FROM gaiadr3.{tab} WHERE source_id = {sid}")
                    if r and _f(r[0][col]):
                        out["puls_period"] = _f(r[0][col])
        return out
    except Exception as e:                       # noqa: BLE001
        return {"_error": friendly_error("Gaia", e)}


# ------------------------------------------------------------------ TIC (MAST)
def mast_invoke(request: dict, max_wait=45.0, timeout=90):
    """MAST API: kým dotaz beží, vracia status EXECUTING bez dát → opakovať (ako astroquery)."""
    import time
    t0 = time.time()
    while True:
        raw = http_get("https://mast.stsci.edu/api/v0/invoke", data={"request": json.dumps(request)}, timeout=timeout)
        js = json.loads(raw)
        if js.get("status") != "EXECUTING" or time.time() - t0 > max_wait:
            return js
        time.sleep(2.0)


def tic(ra, dec, radius_deg=0.003):
    try:
        js = mast_invoke({"service": "Mast.Catalogs.Tic.Cone", "format": "json",
                          "params": {"ra": ra, "dec": dec, "radius": radius_deg}}, max_wait=20.0, timeout=25)
        rows = js.get("data") or []
        if not rows:
            return {"_error": "TIC: MAST " + str(js.get("status", "?"))} if js.get("status") != "COMPLETE" else None

        def sep(r):
            return math.hypot((r["ra"] - ra) * math.cos(math.radians(dec)), r["dec"] - dec)
        r = min((x for x in rows if x.get("Tmag") is not None), key=lambda x: (sep(x) * 3600 > 5, x["Tmag"]), default=rows[0])
        return {"tic": int(r["ID"]), "Tmag": _f(r.get("Tmag")), "Vmag": _f(r.get("Vmag")), "Teff": _f(r.get("Teff")),
                "rad": _f(r.get("rad")), "mass": _f(r.get("mass")), "d": _f(r.get("d")), "gaia": r.get("GAIA"),
                "contratio": _f(r.get("contratio")), "sep_arcsec": sep(r) * 3600,
                "kic": int(r["KIC"]) if str(r.get("KIC") or "").strip().isdigit() else None}
    except Exception as e:                       # noqa: BLE001
        return {"_error": friendly_error("TIC", e)}


# ------------------------------------------------------------------ odkazy
def links(name, ra, dec):
    """Odkazy do webových databáz (otvoria sa v prehliadači)."""
    q = urllib.parse.quote_plus(name or "")
    out = []
    if name:
        out.append(("SIMBAD", f"https://simbad.cds.unistra.fr/simbad/sim-id?Ident={q}"))
        out.append(("VSX", f"https://vsx.aavso.org/index.php?view=results.get&ident={q}"))
        out.append(("AAVSO LCG", f"https://apps.aavso.org/lcg/plot?auid=&starName={q}"))
        out.append(("O−C Gate", f"https://var.astro.cz/ocgate/?lang=en&star={q}"))
        out.append(("ADS", f"https://ui.adsabs.harvard.edu/search/q=object%3A%22{q}%22"))
    if ra is not None and dec is not None:
        c = f"{ra:.6f}%20{dec:+.6f}"
        out += [
            ("VizieR", f"https://vizier.cds.unistra.fr/viz-bin/VizieR-4?-c={c}&-c.rs=10"),
            ("Aladin Lite", f"https://aladin.cds.unistra.fr/AladinLite/?target={c}&fov=0.1"),
            ("Gaia (ESASky)", f"https://sky.esa.int/esasky/?target={ra:.6f}%20{dec:+.6f}&hips=DSS2%20color&fov=0.1"),
            ("MAST (TESS)", f"https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html?searchQuery={ra:.6f}%2C{dec:.6f}"),
            ("ZTF (SNAD)", f"https://ztf.snad.space/search/{ra:.6f}%20{dec:.6f}/3"),
            ("ASAS-SN Sky Patrol", "https://asas-sn.osu.edu/"),
            ("TESS WTV", f"https://heasarc.gsfc.nasa.gov/cgi-bin/tess/webtess/wtv.py?Entry={ra:.6f}%2C{dec:.6f}"),
        ]
    return out
