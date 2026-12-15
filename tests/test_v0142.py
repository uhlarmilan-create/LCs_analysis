"""v0.14.2: Kepler (sťahovanie, maska kvality), dlhé súvislé dáta (rýchlosť, pamäť), dlhoperiodické
zákrytové dvojhviezdy s krátkymi zákrytmi (KIC 8410637, HD 181068), BLS trvania, voľba harmonických."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import consensus as C, events as EV, methods as M, multifreq as MF, surveys as S  # noqa: E402


def _long_eb(rng, P=97.3, dur=1.6, depth=0.05, T=600.0, cad=0.0204, red=0.004):
    """Krátke zákryty dlhoperiodickej EB + červený šum (pomalé zmeny ~ dni) + skoky po „štvrťrokoch“."""
    t = np.arange(0, T, cad)
    t = t[(t % 90.0) > 1.0]                          # medzery 1 d každých 90 d
    ph = np.mod((t - 13.7) / P + 0.5, 1.0) - 0.5
    y = depth * np.clip(1 - (np.abs(ph * P) / (dur / 2)) ** 2, 0, None)
    ph2 = np.mod((t - 13.7) / P - 0.37 + 0.5, 1.0) - 0.5            # sekundárny (excentrická dráha)
    y += 0.4 * depth * np.clip(1 - (np.abs(ph2 * P) / (dur / 2)) ** 2, 0, None)
    # červený šum: náhodná prechádzka vyhladená, + sínusy rotácie/systematiky
    rw = np.cumsum(rng.normal(0, 1, len(t)))
    rw = (rw - np.convolve(rw, np.ones(2001) / 2001, mode="same")) * red / 30
    y += rw + 0.006 * np.sin(2 * np.pi * t / 41.0) + 0.003 * (np.floor(t / 90.0) % 2)
    y += rng.normal(0, 0.0004, len(t))
    return 2455000.0 + t, y + 10.0


def test_eclipse_events_long_period():
    rng = np.random.default_rng(3)
    t, y = _long_eb(rng)
    r = EV.eclipse_period(t, y, "mag")
    assert r is not None
    assert abs(r.period - 97.3) < 0.05
    assert r.n_prim >= 5 and r.phase_sec is not None and abs(r.phase_sec - 0.37) < 0.02


def test_eclipse_events_none_for_pulsator():
    rng = np.random.default_rng(4)
    t = np.arange(0, 100, 0.0204)
    y = 0.05 * np.sin(2 * np.pi * t / 0.37) + rng.normal(0, 0.001, len(t))
    assert EV.eclipse_period(t, y, "mag") is None


def test_eclipse_period_wins_over_systematics():
    rng = np.random.default_rng(5)
    t, y = _long_eb(rng, cad=0.04)
    r = C.analyze(t, y, None, "mag", methods=("gls", "pdm"))
    assert abs(r.best.period - 97.3) < 0.1, r.best.period


def test_bls_auto_durations_long_period():
    """Mriežka trvaní po oktávach: 2-dňový zákryt pri P = 60 d (pevná mriežka podľa najkratšej periódy by mala ~0.05 d)."""
    rng = np.random.default_rng(6)
    t = np.arange(0, 400, 0.0204)
    y = 0.02 * (np.abs(np.mod(t - 5.0 + 30, 60.0) - 30) < 1.0) + rng.normal(0, 0.002, len(t))
    f = np.geomspace(1 / 100, 1 / 0.5, 20000)       # BLS potrebuje jemnú mriežku (δf < trvanie·f/(3T))
    pw = M.bls_power(t, y, None, f, "mag")
    assert abs(1 / f[np.argmax(pw)] - 60.0) < 0.5


def test_two_stage_grid_continuous_long():
    """Súvislé dlhé dáta bez veľkých medzier → umelé úseky pre hrubú mriežku (inak plná mriežka)."""
    rng = np.random.default_rng(7)
    t = np.arange(0, 700, 0.03)
    y = 0.01 * np.sin(2 * np.pi * t / 3.217) + rng.normal(0, 0.003, len(t))
    ts = M.two_stage_grid("pdm", t, y, None, 1 / 700, 16.0, 10.0, "min", nbins=10, ncovers=2)
    assert ts is not None
    f, st, info = ts
    assert info["n_fine"] + info["n_coarse"] < info["n_full"] / 2
    assert abs(1 / f[np.argmin(st)] - 3.217) < 0.01


def test_multifreq_analytic_jacobian():
    rng = np.random.default_rng(8)
    t = np.sort(rng.uniform(0, 300, 6000))
    f0 = 1 / 7.3
    y = sum(0.01 / h * np.sin(2 * np.pi * h * f0 * t + h) for h in range(1, 9)) + 0.003 * np.sin(2 * np.pi * 2.71 * t)
    y += rng.normal(0, 5e-4, len(t))
    fr = MF.fit(t, y, None, [f0 * (1 + 2e-4), 2.7102], [8, 1])
    assert abs(fr.terms[0].frequency - f0) < 2e-6 and abs(fr.terms[1].frequency - 2.71) < 2e-5
    assert fr.terms[0].sigma_f and fr.terms[0].sigma_f < 1e-5


def test_best_harmonics_refines_frequency_first():
    """KOI-54-like: ostrý periodický pík, frekvencia z periodogramu mierne mimo → bez spresnenia
    BIC zvolí málo harmonických (vyššie sa za dlhú základňu rozfázujú)."""
    rng = np.random.default_rng(9)
    P = 41.8
    t = np.arange(0, 700, 0.05)
    ph = np.mod(t / P, 1.0) - 0.5
    y = 0.007 * np.exp(-0.5 * (ph * P / 0.25) ** 2) + rng.normal(0, 3e-4, len(t))
    k, fr = C.best_harmonics(t, y, None, 1 / P * (1 + 3e-4), 25.0, 80)
    assert abs(1 / fr.terms[0].frequency - P) < 0.002
    assert k >= 40


def test_window_peaks_fft_matches_dft():
    t = np.arange(0, 800, 0.0204)
    t = t[(t % 1.0) < 0.6]                           # denný rytmus → okno pri 1 c/d
    wp = C.window_peaks(t, 24.0)
    assert any(abs(p.frequency - 1.0) < 0.002 for p in wp)
    for p in wp:
        exact = abs(np.exp(2j * np.pi * p.frequency * (t - np.floor(t.min()))).mean())
        assert abs(p.power - exact) < 0.02


def test_kepler_fits_quality_mask(tmp_path):
    from astropy.io import fits
    n = 200
    t = np.arange(n) * 0.0204
    q = np.zeros(n, np.int32)
    q[10:60] = 131072          # rolling band – dobré body
    q[60:70] = 128             # kozmické žiarenie v apertúre (Kepler bit 128 ≠ TESS ManualExclude)
    q[70:75] = 32              # desaturácia – zlé
    q[75:78] = 2048            # impulzívny odľahlý bod – zlé
    flux = np.full(n, 1000.0)
    cols = [fits.Column("TIME", "D", array=t), fits.Column("PDCSAP_FLUX", "E", array=flux),
            fits.Column("PDCSAP_FLUX_ERR", "E", array=np.full(n, 1.0)), fits.Column("SAP_QUALITY", "J", array=q)]
    h0 = fits.PrimaryHDU(); h0.header["TELESCOP"] = "Kepler"; h0.header["KEPLERID"] = 8112039
    h0.header["KEPMAG"] = 12.3; h0.header["QUARTER"] = 5
    h1 = fits.BinTableHDU.from_columns(cols); h1.header["BJDREFI"] = 2454833; h1.header["BJDREFF"] = 0.0
    p = tmp_path / "kplr008112039-2010174085026_llc.fits"
    fits.HDUList([h0, h1]).writeto(p)
    tt, m, e, info = S.read_tess_fits(str(p))
    assert info["mission"] == "Kepler" and info["quarter"] == 5
    assert len(tt) == n - 8
    assert abs(tt[0] - 2454833.0) < 1e-9 and abs(np.median(m) - 12.3) < 1e-6


def test_kepler_products_parsing(monkeypatch):
    calls = []

    def fake(req, *a, **k):
        calls.append(req["service"])
        if req["service"] == "Mast.Caom.Filtered":
            return {"data": [{"obsid": 1, "obs_collection": "Kepler", "target_name": "kplr008112039"}]}
        return {"data": [
            {"dataURI": "mast:KEPLER/url/kplr008112039-2010174085026_llc.fits", "size": 469440},
            {"dataURI": "mast:KEPLER/url/kplr008112039-2009322144938_slc.fits", "size": 4440960},
            {"dataURI": "mast:KEPLER/url/kplr008112039-2010174085026_lpd-targ.fits.gz", "size": 1},
            {"dataURI": "mast:KEPLER/url/kplr000000001-2010174085026_llc.fits", "size": 1}]}
    monkeypatch.setattr(S, "mast_invoke", fake)
    pr = S.kepler_products(kic=8112039)
    assert [(p["cadence"], p["quarter"]) for p in pr] == [("SC", 3), ("LC", 5)]
