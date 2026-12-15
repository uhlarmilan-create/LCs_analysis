"""v0.14: chyby nájdené hĺbkovým testom na hviezdach z literatúry (Kolář+2025 S1/S3 Cas, S1 Cam; Y Cyg;
SX Phe; RZ Cas) a GUI testom každého tlačidla."""
import os
import sys
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import decompose as D, io, methods as M, multifreq as MF, preprocess as PP  # noqa: E402


def test_decimal_comma_semicolon_csv():
    lines = ["JD;mag;err", "2459419,9931;7,3771;0,0021", "2459419,9945;7,3790;0,0020", "2459419,9959;7,3802;0,0022"]
    spec = io.guess_spec(lines)
    assert spec.decimal_comma
    df = io.parse_table(lines, spec)
    assert abs(float(df.iloc[0, 1]) - 7.3771) < 1e-9


def test_decimal_comma_whitespace():
    lines = ["2459419,9931 7,3771", "2459419,9945 7,3790", "2459419,9959 7,3802"]
    spec = io.guess_spec(lines)
    assert spec.delimiter == "whitespace" and spec.decimal_comma


def _eb_binned(rng, cad=10 / 1440, sig=0.0003):
    t = np.arange(0, 25, cad) + 2459000.0
    ph = ((t - t[0]) / 2.99633) % 1
    y = 7.38 + 0.6 * np.exp(-0.5 * (np.minimum(ph, 1 - ph) / 0.018) ** 2) \
        + 0.5 * np.exp(-0.5 * ((ph - 0.57) / 0.02) ** 2) + rng.normal(0, sig, len(t))
    return t, y


def test_outliers_binned_eclipses():
    """Binované presné dáta (Y Cyg 10 min): dná a kontakty zákrytov nesmú byť odľahlé body."""
    rng = np.random.default_rng(3)
    t, y = _eb_binned(rng)
    idx = rng.choice(len(t), 40, replace=False)
    yo = y.copy(); yo[idx] += rng.choice([-1, 1], 40) * 0.02
    o = PP.find_outliers(t, yo, np.ones(len(t), bool), "running", 0.1, 4.0, 3)
    assert o[idx].sum() >= 38
    assert (o.sum() - o[idx].sum()) < 0.015 * len(t)


def test_prewhiten_labels_and_exclude():
    rng = np.random.default_rng(1)
    t = np.arange(0, 27, 2 / 1440)
    f1, f2 = 18.193565, 23.37928
    y = 0.136 * np.sin(2 * np.pi * f1 * t) + 0.033 * np.sin(2 * np.pi * f2 * t + 1) \
        + 0.02 * np.sin(2 * np.pi * 2 * f1 * t + 0.3) + 0.01 * np.sin(2 * np.pi * (f1 + f2) * t) + rng.normal(0, 0.005, len(t))
    fr = MF.prewhiten(t, y, None, 0.5, 60, n_max=6, snr_stop=4.0)
    fs = np.sort([c.frequency for c in fr.terms])[:6] if hasattr(fr, "terms") else None
    freqs = [float(x) for x in (fs if fs is not None else fr.frequencies)]
    for f in (f1, f2, 2 * f1, f1 + f2):
        assert min(abs(np.array(freqs) - f)) < 1e-3, (f, freqs)
    df = np.diff(np.sort(freqs))
    assert df.min() > 1.5 / 27 * 0.99           # žiadne nerozlíšené dvojice


def test_harm_match_guard():
    eb_fake = SimpleNamespace(kind="eb", frequency=1 / 13.3)
    assert D._harm_match(64.19464, [eb_fake], 0.04) is None
    eb = SimpleNamespace(kind="eb", frequency=1 / 1.19525)
    m = D._harm_match(2 / 1.19525 + 0.001, [eb], 0.01)
    assert m is not None and m[1] == 2


def test_weights_nan_and_mixed():
    w = D._weights(np.array([0.001, np.nan, 0.0, 0.002, np.inf]), 5)
    assert np.all(np.isfinite(w)) and np.all(w > 0)
    assert np.allclose(D._weights(None, 4), 1)


def test_lk_cap():
    t = np.arange(0, 25, 2 / 1440)
    assert M.safe_fmax(t, 100, "lk") < M.safe_fmax(t, 100, "pdm")


def test_eb_wave_k():
    """EB s rovnakými minimami a prevládajúcou 4. harmonickou = vlna P/4 (S3 Cas 0.93631 d)."""
    rng = np.random.default_rng(5)
    t = np.arange(0, 54, 10 / 1440)
    P = 3.74524
    y = 0.002 * np.sin(2 * np.pi * 4 * t / P) + rng.normal(0, 0.0005, len(t))
    c = D.fit_eb(t, y, np.ones(len(t)), P, 0.0, fast=True)
    k = D._eb_wave_k(c)
    if D._eb_distinct(c):        # fit môže vyjsť s rôznymi minimami – potom pravidlo nemá zasiahnuť
        assert k == 0
    else:
        assert k == 4
    # skutočná EB s rovnakými minimami nie je vlna
    ph = (t / 2.0) % 1
    ye = -0.05 * (np.exp(-0.5 * (np.minimum(ph, 1 - ph) / 0.03) ** 2) + np.exp(-0.5 * ((ph - 0.5) / 0.03) ** 2))
    ce = D.fit_eb(t, ye + rng.normal(0, 0.0005, len(t)), np.ones(len(t)), 2.0, 0.0, fast=True)
    assert D._eb_wave_k(ce) == 0


def test_robust_set_offsets():
    """Dve sady s posunom nulového bodu: robustná analýza ho nesmie brať ako signál."""
    from lca.core import consensus as C
    rng = np.random.default_rng(2)
    t1 = np.arange(0, 20, 10 / 1440); t2 = t1 + 700.0
    def eb(t):
        ph = (t / 2.99633) % 1
        return 0.6 * np.exp(-0.5 * (np.minimum(ph, 1 - ph) / 0.02) ** 2) + 0.45 * np.exp(-0.5 * ((ph - 0.57) / 0.02) ** 2)
    t = np.concatenate([t1, t2]); g = np.r_[np.zeros(len(t1)), np.ones(len(t2))]
    y = eb(t) + 0.05 * g + rng.normal(0, 0.002, len(t))
    ya, off = C.align_groups(y, g)
    assert len(off) == 1 and abs(abs(off[0]) - 0.05) < 0.01
    r = C.analyze(t, y, None, "mag", 0.05, 10.0, methods=("gls", "pdm"), groups=g)
    assert abs(r.best.period / 2.99633 - 1) < 1e-3


def test_periodic_grid_two_sectors():
    """Nesínusový signál z dvoch sektorov ~2 roky od seba: perióda z mriežky, nie zo zlého zuba hrebeňa aliasov."""
    rng = np.random.default_rng(4)
    t = np.concatenate([np.arange(0, 25, 10 / 1440), np.arange(700, 725, 10 / 1440)])
    ph = (t / 2.99633) % 1
    y = -(0.4 * np.exp(-0.5 * (np.minimum(ph, 1 - ph) / 0.02) ** 2) + 0.3 * np.exp(-0.5 * ((ph - 0.57) / 0.02) ** 2))
    y += rng.normal(0, 0.002, len(t))
    c = D.fit_periodic(t, y, np.ones(len(t)), 2 / (2 / 2.99633 + 0.004))
    assert abs(c.period / 2.99633 - 1) < 2e-4


# ---- v0.14.1: dlhoperiodické zložky zo systematiky TESS
def _orbits(cad=30 / 1440):
    return np.concatenate([np.arange(k * 13.7 + 0.3, k * 13.7 + 12.9, cad) for k in range(4)])


def _syst(t, rng):
    y = np.zeros(len(t)); lab = np.floor(t / 13.7).astype(int)
    for k in np.unique(lab):
        m = lab == k; tt = t[m] - t[m].min()
        y[m] = rng.normal(0, 0.003) * np.exp(-tt / rng.uniform(0.5, 2)) + rng.normal(0, 0.002) * (tt / 13) ** 2 \
            + rng.normal(0, 0.0015) * np.sin(2 * np.pi * tt / rng.uniform(6, 12) + rng.uniform(0, 6))
    return y


def _dip(t, P, T0, w, d1, d2, ph2=0.5):
    ph = ((t - T0) / P) % 1
    return -(d1 * np.exp(-0.5 * (np.minimum(ph, 1 - ph) / w) ** 2) + d2 * np.exp(-0.5 * ((ph - ph2) / w) ** 2))


def test_coherence_rejects_orbit_systematics_keeps_long_eb():
    rng = np.random.default_rng(11)
    t = _orbits()
    F = 1 + rng.normal(0, 0.0008, len(t)) + _syst(t, rng) + _dip(t, 1.7, 0.4, 0.02, 0.15, 0.08) \
        + _dip(t, 11.3, 3.1, 0.006, 0.05, 0.03, 0.43)
    dec = D.decompose(t, F, None, "flux", None, D.Settings(max_components=8))
    long_ = [c for c in dec.components if c.period > 2.0 and c.kind != "harm"]
    assert len(long_) == 1 and long_[0].kind == "eb" and abs(long_[0].period - 11.3) < 0.05


def test_spline_background_design():
    t = np.r_[np.arange(0, 13, 0.01), np.arange(14, 27, 0.01)]
    seg = (t > 13.5).astype(int); si = np.zeros(len(t), int)
    B = D._baseline_design(t, si, seg, -1, 2.5)
    assert B.shape[1] > 10
    y = 0.01 * np.sin(2 * np.pi * t / 9.0)               # pomalá systematika
    c, *_ = np.linalg.lstsq(B, y, rcond=None)
    assert np.std(y - B @ c) < 2e-4
    y2 = -0.1 * np.exp(-0.5 * (((t % 1.7) - 0.85) / 0.03) ** 2)   # zákryty spline nepohltí
    c2, *_ = np.linalg.lstsq(B, y2, rcond=None)
    assert np.std(y2 - B @ c2) > 0.8 * np.std(y2)


def test_gp_background_optional():
    import pytest
    pytest.importorskip("celerite2")
    rng = np.random.default_rng(3)
    t = np.sort(rng.uniform(0, 40, 4000)); r = 0.004 * np.sin(t / 2.5) + rng.normal(0, 0.001, len(t))
    mu, p, k = D._gp_mean(t, r, np.ones(len(t)), 0.001, 1.5)
    assert np.std(r - mu) < 0.0013 and k > 2
