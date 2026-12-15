"""v0.14.3 – časy miním z asymetrickej šablóny (bisektor) a vyradenie čiastočných miním pri medzere."""
import numpy as np
from lca.core import ebmodel as EM


def _synthetic_fit():
    rng = np.random.default_rng(3)
    P, T0 = 2.9963, 2458713.0
    t = np.arange(T0 - 1, T0 + 26, 2 / 1440)
    ph = ((t - T0) / P) % 1
    y = 0.55 * np.exp(-0.5 * (np.minimum(ph, 1 - ph) / 0.012) ** 2) \
        + 0.5 * np.exp(-0.5 * ((ph - 0.56) / 0.013) ** 2) + rng.normal(0, 1e-3, t.size)
    fr = EM.fit(t, y, None, P=P, T0=T0, kind="mag")
    # mimozákrytová časť (odraz, elipsoidálny efekt) okolo sekundárneho minima pri φII ≠ 0.5 nie je
    # symetrická – posúva skutočné minimum voči stredu profilu (ako pri Y Cyg)
    for k, v in (("a1", -0.004), ("a2", 0.004), ("b1", 0.004)):
        fr.values[fr.names.index(k)] = v
    y2 = fr.model(t) + rng.normal(0, 5e-4, t.size)
    return t, y2, fr


def _bisector(t, y, tc, half):
    m = np.abs(t - tc) < half
    tt, yy = t[m], y[m]
    j = np.argmax(yy); base = 0.5 * (yy[0] + yy[-1]); out = []
    for f in np.linspace(0.3, 0.9, 13):
        lvl = base + f * (yy[j] - base)
        L = tt[:j][yy[:j] < lvl]; R = tt[j:][yy[j:] < lvl]
        if len(L) and len(R):
            out.append(0.5 * (L.max() + R.min()))
    return np.median(out)


def test_secondary_time_matches_bisector():
    t, y, fr = _synthetic_fit()
    tg = np.arange(t.min(), t.max(), 5 / 86400)
    yg = fr.model(tg)
    mins = EM.minima_times(t, y, None, fr)
    sec = [m for m in mins if m.kind == "s"]
    assert len(sec) >= 5
    half = fr.summary()["dur2_h"] / 48
    diffs = [(m.time - _bisector(tg, yg, m.time, half)) * 1440 for m in sec]
    assert np.max(np.abs(diffs)) < 0.1, diffs


def test_partial_minimum_in_gap_rejected():
    t, y, fr = _synthetic_fit()
    full = EM.minima_times(t, y, None, fr)
    target = full[3]
    half = (fr.summary()["dur1_h"] if target.kind == "p" else fr.summary()["dur2_h"]) / 48
    keep = ~((t > target.time - 0.3 * half) & (t < target.time + 0.6 * half))   # výpadok cez dno a vetvu
    part = EM.minima_times(t[keep], y[keep], None, fr)
    assert all(abs(m.time - target.time) > 0.5 for m in part)
    assert len(part) == len(full) - 1
