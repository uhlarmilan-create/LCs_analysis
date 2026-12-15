"""Predpoveď miním zákrytových dvojhviezd a ich pozorovateľnosti z daného miesta.

Efemerída: lineárna (T0, P, fáza sekundárneho minima) alebo celý model O−C (kvadratický člen, LTTE,
apsidálny pohyb) – predpoveď potom zahŕňa aj zmenu periódy a tretie teleso. Chyba predpovede sa šíri
z kovariancie fitu O−C (gradient modelu podľa parametrov), takže je vidno, kedy už efemerída nestačí.

Pozorovateľnosť: pre každé minimum sa prejde interval [T − D/2, T + D/2] (D = trvanie zákrytu)
a počíta sa výška hviezdy, výška Slnka, vzdialenosť a osvetlenie Mesiaca. Minimum je
  * „celé“ – celý zákryt je za tmy a nad minimálnou výškou,
  * „čiastočné“ – aspoň samotné minimum (alebo podiel ≥ min_frac),
a výsledok je zoradený podľa kvality (podiel pozorovateľného zákrytu, výška).
Časy: model O−C je v systéme dát (typicky BJD_TDB) – na UTC sa prevádza presne (barycentrická korekcia).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from . import oc, timesys


@dataclass
class Site:
    name: str = ""
    lat: float = 48.15        # stupne (+ sever)
    lon: float = 17.11        # stupne (+ východ)
    height: float = 150.0     # m


@dataclass
class Constraints:
    sun_alt: float = -12.0          # Slnko pod (°) – nautický súmrak
    min_alt: float = 20.0           # hviezda nad (°)
    min_frac: float = 0.5           # min. podiel zákrytu pozorovateľný
    moon_sep: float = 0.0           # min. vzdialenosť od Mesiaca (°), 0 = nekontrolovať
    kinds: tuple = ("p", "s")


@dataclass
class Prediction:
    kind: str
    epoch: float
    t_min: float               # v systéme efemeridy
    sigma: float               # 1σ chyba predpovede [d]
    jd_utc: float
    alt: float                 # výška hviezdy v minime
    sun_alt: float
    moon_sep: float
    moon_illum: float
    frac: float                # podiel zákrytu za tmy a nad min. výškou
    full: bool
    t_start_utc: float = np.nan
    t_end_utc: float = np.nan
    notes: list = field(default_factory=list)


class Ephemeris:
    """T(E, typ) z lineárnej efemeridy alebo z fitu O−C; sigma(E) z kovariancie."""

    def __init__(self, T0, P, phII=0.5, fit: Optional[oc.OCFit] = None):
        self.T0, self.P, self.phII, self.fit = float(T0), float(P), float(phII), fit

    def times(self, n, s):
        n = np.asarray(n, float); s = np.asarray(s, bool)
        if self.fit is None:
            return self.T0 + self.P * (n + self.phII * s)
        t_lin = self.T0 + self.P * (n + 0.5 * s)
        T = oc.evaluate(self.fit.model, self.fit.p(), n, s, t_lin)
        if not self.fit.model.apsidal and abs(self.phII - 0.5) > 1e-9:
            T = T + self.P * (self.phII - 0.5) * s
        return T

    def sigma(self, n, s):
        n = np.asarray(n, float); s = np.asarray(s, bool)
        f = self.fit
        if f is None or f.cov is None or not np.all(np.isfinite(f.cov)):
            return np.full(len(n), np.nan)
        x0 = np.asarray(f.values, float)
        t_lin = self.T0 + self.P * (n + 0.5 * s)
        G = np.empty((len(n), len(x0)))
        for j in range(len(x0)):
            h = max(abs(x0[j]) * 1e-7, 1e-10) if f.names[j] != "T0" else 1e-6
            xp = x0.copy(); xm = x0.copy(); xp[j] += h; xm[j] -= h
            Tp = oc.evaluate(f.model, dict(zip(f.names, xp)), n, s, t_lin)
            Tm = oc.evaluate(f.model, dict(zip(f.names, xm)), n, s, t_lin)
            G[:, j] = (Tp - Tm) / (2 * h)
        var = np.einsum("ij,jk,ik->i", G, f.cov, G)
        return np.sqrt(np.clip(var, 0, None))


def minima_in_range(eph: Ephemeris, t_from, t_to, kinds=("p", "s")):
    """Všetky minima s časom v [t_from, t_to] (v systéme efemeridy): (E, s, T)."""
    n0 = int(np.floor((t_from - eph.T0) / eph.P)) - 2
    n1 = int(np.ceil((t_to - eph.T0) / eph.P)) + 2
    nn = np.arange(n0, n1 + 1)
    out = []
    for k in kinds:
        s = np.full(len(nn), k == "s")
        T = eph.times(nn, s)
        m = (T >= t_from) & (T <= t_to)
        out += [(float(e), k == "s", float(t)) for e, t in zip(nn[m], T[m])]
    return sorted(out, key=lambda x: x[2])


def _altaz(jd_utc, site: Site, ra, dec):
    timesys._setup_astropy()
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body, get_sun
    from astropy.time import Time
    import astropy.units as u
    loc = EarthLocation(lat=site.lat * u.deg, lon=site.lon * u.deg, height=site.height * u.m)
    t = Time(np.asarray(jd_utc, float), format="jd", scale="utc")
    fr = AltAz(obstime=t, location=loc)
    import warnings
    star = SkyCoord(ra * u.deg, dec * u.deg)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        alt = star.transform_to(fr).alt.deg
        sun = get_sun(t)
        sun_alt = sun.transform_to(fr).alt.deg
        moon = get_body("moon", t, loc)
        sep = moon.separation(star).deg
        elong = moon.separation(sun).deg
    illum = 0.5 * (1 - np.cos(np.radians(elong)))
    return alt, sun_alt, sep, illum


def predict(eph: Ephemeris, t_from, t_to, site: Site, ra, dec, duration, time_system="BJD_TDB",
            cons: Constraints = Constraints(), n_samp=25, keep_all=False, cb=None):
    """Zoznam predpovedí (Prediction) v intervale [t_from, t_to] (v systéme efemeridy).
    duration = trvanie zákrytu [d] (prvý–posledný kontakt). keep_all=True vráti aj nepozorovateľné."""
    mins = minima_in_range(eph, t_from, t_to, cons.kinds)
    if not mins:
        return []
    E = np.array([m[0] for m in mins]); S = np.array([m[1] for m in mins]); T = np.array([m[2] for m in mins])
    sig = eph.sigma(E, S)
    jd = timesys.convert(T, time_system, "JD_UTC", ra, dec) if time_system != "JD_UTC" else T.copy()
    # vzorky cez zákryt (rovnaký posun UTC−BJD v rámci zákrytu)
    off = np.linspace(-0.5, 0.5, n_samp) * duration
    grid = (jd[:, None] + off[None, :]).ravel()
    out = []
    step = 4000
    res = [np.empty(len(grid)) for _ in range(4)]
    for a in range(0, len(grid), step):
        r = _altaz(grid[a:a + step], site, ra, dec)
        for k in range(4):
            res[k][a:a + step] = r[k]
        if cb:
            cb(min(1.0, (a + step) / len(grid)))
    alt, sun_alt, sep, illum = (x.reshape(len(T), n_samp) for x in res)
    ok = (alt >= cons.min_alt) & (sun_alt <= cons.sun_alt)
    if cons.moon_sep > 0:
        ok &= sep >= cons.moon_sep
    mid = n_samp // 2
    for i in range(len(T)):
        frac = float(ok[i].mean())
        full = bool(ok[i].all())
        if not keep_all and not (ok[i, mid] and frac >= cons.min_frac):
            continue
        idx = np.nonzero(ok[i])[0]
        ts = jd[i] + off[idx[0]] if len(idx) else np.nan
        te = jd[i] + off[idx[-1]] if len(idx) else np.nan
        notes = []
        if np.isfinite(sig[i]) and sig[i] > 0.1 * duration:
            notes.append("sigma_large")
        out.append(Prediction(kind="s" if S[i] else "p", epoch=float(E[i] + 0.5 * S[i]), t_min=float(T[i]),
                              sigma=float(sig[i]), jd_utc=float(jd[i]), alt=float(alt[i, mid]),
                              sun_alt=float(sun_alt[i, mid]), moon_sep=float(sep[i, mid]),
                              moon_illum=float(illum[i, mid]), frac=frac, full=full,
                              t_start_utc=float(ts), t_end_utc=float(te), notes=notes))
    return out


def jd_to_iso(jd):
    from astropy.time import Time
    return Time(jd, format="jd", scale="utc").iso[:16]


def eclipse_duration_from_model(fr, P):
    """Trvanie zákrytu [d] z fenomenologického modelu EB (ebmodel), ak ho vie odhadnúť; inak None."""
    try:   # priamo z profilu minima (bez členov cos/sin mimo zákrytu, ktoré predlžovali odhad)
        s = fr.summary()
        dur = max(s["dur1_h"], s["dur2_h"]) / 24.0
        if np.isfinite(dur) and 0 < dur < 0.5 * P:
            return float(dur)
    except Exception:  # noqa: BLE001
        pass
    try:
        ph = np.linspace(-0.5, 0.5, 20001)
        T0 = 0.0
        y = fr.model_with(ph * P, P, T0)
        base = np.median(y[np.abs(ph) > 0.35]) if np.any(np.abs(ph) > 0.35) else np.median(y)
        dep = y - base
        amp = np.max(np.abs(dep[np.abs(ph) < 0.15]))
        if not amp > 0:
            return None
        inside = np.abs(dep) > 0.02 * amp
        core = np.abs(ph) < 0.25
        w = ph[inside & core]
        if len(w) == 0:
            return None
        return float((w.max() - w.min()) * P)
    except Exception:  # noqa: BLE001
        return None
