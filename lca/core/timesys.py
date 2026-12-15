"""Prevody časových systémov (JD/HJD/BJD/BTJD/MJD/RJD).

Uzol prevodov je geocentrický JD v UTC. Barycentrická a heliocentrická
korekcia sa počíta cez astropy (vstavaná efemerida ERFA, funguje offline),
čo zodpovedá definícii BJD_TDB podľa Eastman a kol. (2010).
Systémy s posunom:
  BTJD = BJD_TDB - 2457000   (TESS)
  MJD  = JD - 2400000.5
  RJD  = JD - 2400000        (zredukovaný JD)
"""
from __future__ import annotations

from ..i18n import tr as _tr

import numpy as np

_OFFSETS = {"BTJD": 2457000.0, "MJD_UTC": 2400000.5, "RJD_UTC": 2400000.0}


def _setup_astropy():
    from astropy.utils import iers
    iers.conf.auto_download = False      # žiadne sťahovanie počas výpočtu
    iers.conf.auto_max_age = None


def _coord(ra_deg, dec_deg):
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    if ra_deg is None or dec_deg is None:
        raise ValueError(_tr("e_coords"))
    return SkyCoord(ra_deg * u.deg, dec_deg * u.deg, frame="icrs")


def _ltt(jd_utc, coord, kind):
    """Svetelný čas k baryc./helioc. pre geocentrického pozorovateľa, v dňoch."""
    _setup_astropy()
    from astropy.time import Time
    from astropy.coordinates import EarthLocation
    import astropy.units as u
    loc = EarthLocation.from_geocentric(0 * u.m, 0 * u.m, 0 * u.m)
    t = Time(np.atleast_1d(jd_utc), format="jd", scale="utc", location=loc)
    return t.light_travel_time(coord, kind, ephemeris="builtin").to_value(u.day), t


def to_jd_utc(t, system, ra_deg=None, dec_deg=None):
    """Prevod z ľubovoľného systému na geocentrický JD(UTC)."""
    t = np.asarray(t, dtype=float)
    if system == "JD_UTC":
        return t.copy()
    if system in ("MJD_UTC", "RJD_UTC"):
        return t + _OFFSETS[system]
    if system in ("BJD_TDB", "BTJD"):
        bjd = t + (_OFFSETS["BTJD"] if system == "BTJD" else 0.0)
        coord = _coord(ra_deg, dec_deg)
        _setup_astropy()
        jd = bjd.copy()
        for _ in range(3):  # iterácia: jd_utc = bjd - ltt(jd) - (TDB-UTC)
            ltt, tt = _ltt(jd, coord, "barycentric")
            tdb_minus_utc = (tt.tdb.jd1 - tt.utc.jd1) + (tt.tdb.jd2 - tt.utc.jd2)
            jd = bjd - ltt - tdb_minus_utc
        return jd
    if system == "HJD_UTC":
        coord = _coord(ra_deg, dec_deg)
        jd = t.copy()
        for _ in range(3):
            ltt, _tt = _ltt(jd, coord, "heliocentric")
            jd = t - ltt
        return jd
    raise ValueError(_tr("e_timesys", s=system))


def from_jd_utc(jd, system, ra_deg=None, dec_deg=None):
    """Prevod z geocentrického JD(UTC) do cieľového systému."""
    jd = np.asarray(jd, dtype=float)
    if system == "JD_UTC":
        return jd.copy()
    if system in ("MJD_UTC", "RJD_UTC"):
        return jd - _OFFSETS[system]
    coord = _coord(ra_deg, dec_deg)
    if system in ("BJD_TDB", "BTJD"):
        ltt, tt = _ltt(jd, coord, "barycentric")
        tdb = tt.tdb
        bjd = (tdb.jd1 + tdb.jd2) + ltt
        return bjd - (_OFFSETS["BTJD"] if system == "BTJD" else 0.0)
    if system == "HJD_UTC":
        ltt, _ = _ltt(jd, coord, "heliocentric")
        return jd + ltt
    raise ValueError(_tr("e_timesys", s=system))


def convert(t, src, dst, ra_deg=None, dec_deg=None):
    if src == dst:
        return np.asarray(t, dtype=float).copy()
    # rýchla cesta bez súradníc pre čisté posuny
    if {src, dst} <= {"BJD_TDB", "BTJD"}:
        off = _OFFSETS["BTJD"]
        return np.asarray(t, float) + (off if src == "BTJD" else -off)
    return from_jd_utc(to_jd_utc(t, src, ra_deg, dec_deg), dst, ra_deg, dec_deg)


def guess_system(t) -> str:
    """Odhad systému podľa veľkosti čísel (iba návrh pre import)."""
    t = np.asarray(t, float)
    med = np.nanmedian(t)
    if med > 2.4e6:
        return "JD_UTC"
    if 4.0e4 < med < 1.0e5:
        return "MJD_UTC"
    if 1.0e3 < med < 1.0e4:
        return "BTJD"
    return "JD_UTC"


def parse_sexagesimal(text: str, is_ra: bool):
    """'02 15 30.5' / '2:15:30.5' / '33.875' -> stupne."""
    s = text.strip().replace(":", " ").replace("h", " ").replace("m", " ").replace("s", " ") \
        .replace("d", " ").replace("°", " ").replace("'", " ").replace('"', " ")
    parts = [p for p in s.split() if p]
    if not parts:
        return None
    if len(parts) == 1:
        v = float(parts[0])
        return v
    sign = -1.0 if parts[0].startswith("-") else 1.0
    vals = [abs(float(p)) for p in parts] + [0.0, 0.0]
    v = vals[0] + vals[1] / 60 + vals[2] / 3600
    v *= sign
    return v * 15.0 if is_ra else v
