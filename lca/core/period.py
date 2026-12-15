"""Hľadanie periódy – fáza 0: (multi)harmonický generalizovaný Lomb-Scargle.

- GLS s chybami meraní (Zechmeister & Kürster 2009) cez astropy,
- nterms > 1 = viacharmonický model (nes. krivky, zákryty),
- automatická mriežka frekvencií: krok = 1 / (oversample * T),
- zoznam najsilnejších píkov, FAP (Baluev 2008, iba pre nterms=1),
- neistota frekvencie podľa Montgomery & O'Donoghue (1999),
- fáza vzhľadom na epochu T0.
Ďalšie metódy (PDM, AoV, PDC-E, BLS, CLEANest...) pribudnú vo fáze 1.
"""
from __future__ import annotations

from ..i18n import tr as _tr

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

MAX_GRID = 3_000_000


def baseline(t) -> float:
    return float(np.max(t) - np.min(t)) if len(t) > 1 else 0.0


def cadence(t):
    """Efektívny krok vzorkovania. Pri pravidelnom vzorkovaní (TESS, noci s CCD) medián rozostupov.
    Pri riedkych nepravidelných dátach (ZTF, ASAS-SN, Gaia, spojené prehliadky) medián (~dni) NIE JE
    obmedzením frekvencie – Nyquistova frekvencia pre nepravidelné vzorkovanie je oveľa vyššia
    (Eyer & Bartholdi 1999; VanderPlas 2018). Vtedy sa použije 10. percentil rozostupov
    (páry bodov v tú istú noc). Vracia (dt, pravidelné)."""
    dt = np.diff(np.sort(np.asarray(t, float)))
    dt = dt[dt > 1e-7]
    if len(dt) == 0:
        return 0.1, True
    med = float(np.median(dt))
    regular = np.mean(np.abs(dt - med) < 0.2 * med) > 0.5
    if regular:
        return med, True
    return float(max(np.percentile(dt, 10), 1e-4)), False


def default_range(t):
    """Rozumný rozsah: od 1/T (aspoň jeden cyklus) po pseudo-Nyquist (max. 50 c/d)."""
    T = baseline(t)
    fmin = max(1.0 / T, 1e-4) if T > 0 else 0.01
    dt, regular = cadence(t)
    nyq = 0.5 / dt
    if not regular:
        nyq = max(nyq, 10.0)              # riedke dáta: aspoň do 10 c/d (P ≥ 0.1 d), ak to dovolí mriežka
        n_lim = MAX_GRID / 12.0 * fmin   # pri oversample 10 ostane rezerva
        nyq = min(nyq, max(n_lim, 2.0))
    fmax = float(min(max(nyq, 2 * fmin), 50.0))
    return fmin, fmax


def frequency_grid(t, fmin, fmax, oversample=10.0):
    T = baseline(t)
    if T <= 0:
        raise ValueError(_tr("e_two_times"))
    if fmax <= fmin:
        raise ValueError(_tr("e_fmax_fmin"))
    df = 1.0 / (oversample * T)
    n = int(np.ceil((fmax - fmin) / df)) + 1
    if n > MAX_GRID:
        raise ValueError(_tr("e_grid", n=n, lim=MAX_GRID))
    return fmin + df * np.arange(n)


@dataclass
class Peak:
    frequency: float
    power: float

    @property
    def period(self):
        return 1.0 / self.frequency


@dataclass
class PeriodogramResult:
    method: str
    frequency: np.ndarray
    power: np.ndarray
    nterms: int
    peaks: list = field(default_factory=list)
    best_frequency: float = np.nan
    fap: Optional[float] = None
    sigma_f: Optional[float] = None
    amplitude: Optional[float] = None
    n_points: int = 0
    baseline: float = 0.0
    fap_levels: dict = field(default_factory=dict)

    @property
    def best_period(self):
        return 1.0 / self.best_frequency

    @property
    def sigma_p(self):
        if self.sigma_f is None:
            return None
        return self.sigma_f / self.best_frequency ** 2


def find_peaks(freq, power, n=20, min_sep=None):
    """Najsilnejšie lokálne maximá, oddelené aspoň min_sep (c/d)."""
    if len(power) < 3:
        return []
    i = np.where((power[1:-1] > power[:-2]) & (power[1:-1] >= power[2:]))[0] + 1
    i = i[np.argsort(power[i])[::-1]]
    out = []
    for k in i:
        if min_sep and any(abs(freq[k] - p.frequency) < min_sep for p in out):
            continue
        out.append(Peak(float(freq[k]), float(power[k])))
        if len(out) >= n:
            break
    return out


def _exact_power(ls, f):
    """Presný (nie aproximovaný) výpočet výkonu – na spresnenie píkov."""
    return ls.power(f, method="cython" if ls.nterms == 1 else "chi2")


def refine_peak(ls, f0, df, n=201):
    """Jemné spresnenie maxima v okolí f0 ± df."""
    f = np.linspace(f0 - df, f0 + df, n)
    f = f[f > 0]
    p = _exact_power(ls, f)
    return float(f[np.argmax(p)])


def gls(t, y, e=None, fmin=None, fmax=None, oversample=10.0, nterms=1, n_peaks=20):
    from astropy.timeseries import LombScargle
    t = np.asarray(t, float); y = np.asarray(y, float)
    if len(t) < 3 * nterms + 2:
        raise ValueError(_tr("e_few_harm"))
    dfmin, dfmax = default_range(t)
    fmin = dfmin if fmin is None else fmin
    fmax = dfmax if fmax is None else fmax
    freq = frequency_grid(t, fmin, fmax, oversample)
    tref = t - np.floor(t.min())       # menšie čísla = lepšia numerická presnosť
    ls = LombScargle(tref, y, e, nterms=nterms, fit_mean=True, center_data=True)
    method = "fast" if nterms == 1 else "fastchi2"
    power = ls.power(freq, method=method)
    T = baseline(t)
    peaks = find_peaks(freq, power, n_peaks, min_sep=1.0 / T)
    res = PeriodogramResult(method=("GLS" if nterms == 1 else f"GLS ({nterms} harm.)"),
                            frequency=freq, power=power, nterms=nterms, peaks=peaks,
                            n_points=len(t), baseline=T)
    if not peaks:
        return res
    step = 1.0 / (oversample * T)
    for pk in peaks:            # spresnenie všetkých píkov v okolí ± 1 kroku mriežky
        pk.frequency = refine_peak(ls, pk.frequency, step, 41)
        pk.power = float(_exact_power(ls, np.array([pk.frequency]))[0])
    peaks.sort(key=lambda p: -p.power)
    fbest = peaks[0].frequency
    res.best_frequency = fbest
    if nterms == 1:
        try:
            res.fap = float(ls.false_alarm_probability(peaks[0].power, minimum_frequency=fmin,
                                                       maximum_frequency=fmax, method="baluev"))
            for lvl in (0.1, 0.05, 0.01):
                res.fap_levels[lvl] = float(ls.false_alarm_level(lvl, minimum_frequency=fmin,
                                                                 maximum_frequency=fmax, method="baluev"))
        except Exception:
            pass
    # amplitúda (1. harmonická) a neistota frekvencie (Montgomery & O'Donoghue 1999)
    model = ls.model(tref, fbest)
    resid = y - model
    sig_n = float(np.std(resid, ddof=1))
    amp = sine_amplitude(tref, y, fbest)
    res.amplitude = amp
    if amp > 0 and T > 0:
        res.sigma_f = float(np.sqrt(6.0) * sig_n / (np.pi * np.sqrt(len(t)) * amp * T))
    return res


def sine_amplitude(t, y, f):
    """Polamplitúda najlepšej sínusovky pri frekvencii f (lineárne najmenšie štvorce)."""
    w = 2 * np.pi * f * t
    X = np.column_stack([np.ones_like(t), np.sin(w), np.cos(w)])
    c, *_ = np.linalg.lstsq(X, y, rcond=None)
    return float(np.hypot(c[1], c[2]))


def fourier_fit(t, y, e, period, nterms=2):
    """Lineárny Fourierov fit s danou periódou; vracia funkciu modelu a koeficienty."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    t0 = np.floor(t.min())

    def design(tt):
        ph = 2 * np.pi * (tt - t0) / period
        cols = [np.ones_like(tt)]
        for k in range(1, nterms + 1):
            cols += [np.sin(k * ph), np.cos(k * ph)]
        return np.column_stack(cols)

    X = design(t)
    w = None if e is None else 1.0 / np.asarray(e, float)
    if w is not None:
        c, *_ = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)
    else:
        c, *_ = np.linalg.lstsq(X, y, rcond=None)
    return (lambda tt: design(np.asarray(tt, float)) @ c), c


def phase(t, period, t0=0.0):
    return np.mod((np.asarray(t, float) - t0) / period, 1.0)


def epoch_of_extremum(t, y, e, period, kind="mag", nterms=4, find="min_light"):
    """Epocha T0 minima svetla z Fourierovho modelu (mag: maximum hodnoty, tok: minimum).
    Vráti čas najbližší začiatku dát."""
    model, _ = fourier_fit(t, y, e, period, nterms)
    tt = t.min() + np.linspace(0, period, 4001)
    m = model(tt)
    want_max_value = (kind == "mag") == (find == "min_light")
    return float(tt[np.argmax(m) if want_max_value else np.argmin(m)])


def cov_from_jac(J, s2=1.0):
    """Kovariančná matica (JᵀJ)⁻¹·s2 s normovaním stĺpcov – parametre s veľmi rôznymi mierkami
    (napr. P a T0) by inak pseudoinverzia orezala a chyby by vyšli nezmyselne malé."""
    J = np.asarray(J, float)
    cn = np.linalg.norm(J, axis=0); cn[cn == 0] = 1.0
    Js = J / cn
    return np.linalg.pinv(Js.T @ Js, rcond=1e-12) / np.outer(cn, cn) * s2
