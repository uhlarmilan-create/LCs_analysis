"""v0.9: periodický spline, ďalšie prehliadky (parsery), tabuľky miním, predpoveď miním."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lca.core import normalize as N  # noqa: E402
from lca.core import oc, predict as pr, spline as spl, surveys as S  # noqa: E402

P, T0 = 2.780714, 2459144.87908
RA, DEC = 44.88964, 3.51748


def eb_mag(t, d1=0.45, d2=0.25, w=0.02):
    ph = np.mod((t - T0) / P + 0.5, 1) - 0.5
    f = 1 - d1 * np.exp(-0.5 * (ph / w) ** 2) - d2 * np.exp(-0.5 * ((np.abs(ph) - 0.5) / w) ** 2)
    return -2.5 * np.log10(f)


# ------------------------------------------------------------------ spline
def test_spline_adaptive_beats_uniform_and_fourier():
    rng = np.random.default_rng(0)
    t = np.arange(T0, T0 + 25, 10 / 1440); y = eb_mag(t) + rng.normal(0, 0.001, len(t))
    f = spl.fit_spline(t, y, None, P, T0)
    u = spl.fit_spline(t, y, None, P, T0, K=f.K, adaptive=False)
    assert f.rms < 0.0015                 # takmer na úrovni šumu
    assert f.rms < 0.7 * u.rms            # adaptívne uzly sú lepšie pri rovnakom K
    from lca.core import period as per
    m, _ = per.fourier_fit(t, y, None, P, f.K // 2)   # rovnaký počet parametrov
    assert f.rms < np.sqrt(np.mean((y - m(t)) ** 2))


def test_spline_robust_and_period():
    rng = np.random.default_rng(1)
    t = np.sort(rng.uniform(T0, T0 + 60, 4000)); y = eb_mag(t) + rng.normal(0, 0.003, len(t))
    y[::97] += 0.5                          # odľahlé body
    f, _, _ = spl.refine_period(t, y, None, P * (1 + 3e-5), T0)
    assert abs(f.period - P) < 2e-5
    assert np.max(np.abs(f(t) - eb_mag(t))[np.abs(y - eb_mag(t)) < 0.1]) < 0.03


def test_spline_basis_partition_of_unity():
    ph = np.linspace(0, 1, 500, endpoint=False)
    B = spl.periodic_basis(ph, spl.adaptive_knots(ph, np.sin(2 * np.pi * ph), np.ones(500), 12))
    assert np.allclose(B.sum(axis=1), 1.0)
    assert np.allclose(spl.periodic_basis([0.0], np.arange(8) / 8), spl.periodic_basis([1.0 - 1e-12], np.arange(8) / 8), atol=1e-6)


def test_normalize_spline_basis():
    rng = np.random.default_rng(2)
    t1 = np.arange(T0, T0 + 25, 10 / 1440); y1 = eb_mag(t1) + rng.normal(0, 0.001, len(t1))
    t2 = np.arange(T0 + 300, T0 + 312, 0.004); y2 = eb_mag(t2) + 0.25 + rng.normal(0, 0.003, len(t2))
    A = N.model_align([t1, t2], [y1, y2], None, P, ref=0, basis="auto")
    assert A.basis == "spline"            # ostré zákryty → spline vyhrá BIC
    assert abs(np.mean(A.offsets[1]) + 0.25) < 0.003


# ------------------------------------------------------------------ prehliadky (offline parsery)
def test_parse_panstarrs():
    rows = ["objID,obsTime,filterID,psfFlux,psfFluxErr,psfQfPerfect,infoFlag,infoFlag2,ra,dec"]
    for i in range(10):
        rows.append(f"1,{56000 + i},2,{3631 * 10 ** (-0.4 * 15)},{3631 * 10 ** (-0.4 * 15) / 100},0.99,0,0,{RA},{DEC}")
        rows.append(f"2,{56000 + i},2,1e-6,1e-8,0.99,0,0,{RA + 0.0003},{DEC}")      # vzdialenejší objekt
    rows.append(f"1,56020,2,1e-3,1e-5,0.5,0,0,{RA},{DEC}")                           # zlá PSF
    r = S.parse_panstarrs_csv("\n".join(rows), RA, DEC)
    assert list(r) == ["r"] and len(r["r"][0]) == 10
    assert abs(np.median(r["r"][1]) - 15.0) < 1e-6 and abs(np.median(r["r"][2]) - 0.0108574) < 1e-5
    assert 2456000.49 < r["r"][0][0] < 2456000.51        # MJD → BJD (barycentrická korekcia ± 8 min)


def test_parse_gaia_epoch():
    tt = ", ".join(str(1700 + i * 10.123) for i in range(6))
    mg = ", ".join(str(9 + 0.01 * i) for i in range(6))
    snr = ", ".join("500" for _ in range(6))
    rej = ", ".join("false" if i != 2 else "true" for i in range(6))
    hdr = "source_id,g_transit_time,g_transit_mag,g_transit_flux_over_error,variability_flag_g_reject,bp_obs_time,bp_mag,bp_flux_over_error,rp_obs_time,rp_mag,rp_flux_over_error"
    row = f'1,"({tt})","({mg})","({snr})","({rej})","({tt})","({mg})","({snr})","({tt})","({mg})","({snr})"'
    r = S.parse_gaia_epoch_csv(hdr + "\n" + row)
    assert set(r) == {"G", "BP", "RP"} and len(r["G"][0]) == 5 and len(r["BP"][0]) == 6
    # TCB → TDB: rozdiel ~ desiatky sekúnd, nie viac
    assert 0 < (1700 + 2455197.5 - r["BP"][0][0]) * 86400 < 30


def test_parse_atlas():
    lines = ["###MJD          m      dm   uJy   duJy F err chi/N     RA       Dec        x        y     maj  min   phi  apfit mag5sig Sky   Obs"]
    for i in range(12):
        f = "o" if i % 2 else "c"
        lines.append(f"{59000 + i:.6f} 14.000 0.010 9120 90 {f} 0 1.1 {RA} {DEC} 100 100 2 2 0 -0.4 19 21 01a")
    lines.append(f"59100.0 14.0 0.01 -50 90 o 0 1.1 {RA} {DEC} 1 1 2 2 0 0 19 21 01a")     # záporný tok
    lines.append(f"59101.0 14.0 0.01 9000 90 o 1 1.1 {RA} {DEC} 1 1 2 2 0 0 19 21 01a")    # err flag
    r = S.parse_atlas("\n".join(lines), RA, DEC)
    assert set(r) == {"c", "o"} and len(r["o"][0]) == 6
    assert abs(r["c"][1][0] - (23.9 - 2.5 * np.log10(9120))) < 1e-9


def test_read_superwasp_fits(tmp_path):
    from astropy.io import fits
    n = 300
    tmid = (np.arange(n) * 600).astype(np.int32)
    cam = np.where(np.arange(n) < 200, "221", "143")
    img = np.array([c + "200605042114540" for c in cam])
    flux = 10 ** (-0.4 * (eb_mag(2453005.5 + tmid / 86400) + 12 - 15)) * np.where(cam == "221", 1.0, 1.05)
    cols = [fits.Column("TMID", "1J", array=tmid), fits.Column("FLUX2", "1E", array=flux),
            fits.Column("FLUX2_ERR", "1E", array=flux * 0.01), fits.Column("TAMFLUX2", "1E", array=flux),
            fits.Column("TAMFLUX2_ERR", "1E", array=flux * 0.01), fits.Column("IMAGEID", "18A", array=img)]
    h0 = fits.PrimaryHDU(); h0.header["JD_REF"] = 2453005.5; h0.header["OBJNAME"] = "1SWASP TEST"
    path = tmp_path / "w.fits"
    fits.HDUList([h0, fits.BinTableHDU.from_columns(cols)]).writeto(path)
    r = S.read_superwasp_fits(str(path), RA, DEC)
    assert set(r) == {"221", "143"}
    assert abs(np.median(r["221"][1]) - np.median(r["143"][1]) - 2.5 * np.log10(1.05)) < 0.01


def test_tesscut_photometry(tmp_path):
    from astropy.io import fits
    n, sz = 400, 13
    t = np.linspace(0, 20, n)
    amp = 10 ** (-0.4 * eb_mag(2457000 + t + 2000))
    yy, xx = np.mgrid[:sz, :sz]
    psf = np.exp(-0.5 * ((xx - 6) ** 2 + (yy - 6) ** 2) / 1.0 ** 2)
    rng = np.random.default_rng(3)
    cube = 5e4 * amp[:, None, None] * psf[None] + 300 + rng.normal(0, 5, (n, sz, sz))
    cols = [fits.Column("TIME", "D", array=t + 2000), fits.Column("FLUX", f"{sz * sz}E", dim=f"({sz},{sz})", array=cube),
            fits.Column("QUALITY", "J", array=np.zeros(n, np.int32))]
    h1 = fits.BinTableHDU.from_columns(cols); h1.header["BJDREFI"] = 2457000; h1.header["BJDREFF"] = 0.0
    h0 = fits.PrimaryHDU(); h0.header["SECTOR"] = 99
    path = tmp_path / "cut.fits"
    fits.HDUList([h0, h1]).writeto(path)
    tt, m, e, info = S.tesscut_photometry(str(path))
    true = eb_mag(tt)
    k = np.polyfit(true, m - np.median(m), 1)[0]
    assert 0.9 < k < 1.1 and info["n_ap"] >= 5


# ------------------------------------------------------------------ minimá z tabuliek
def test_minima_table_varastro():
    txt = "Min HJD;Error;Type;Filter;Observer;Method\n2458034.4511;0.0003;p;V;A;KvW\n58035.84;0.001;s;R;B;fit\n"
    ms, ts = oc.parse_minima_table(txt, "VarAstro")
    assert ts == "HJD_UTC" and len(ms) == 2 and ms[1].kind == "s" and ms[1].time == 2458035.84
    ms, ts = oc.parse_minima_table("BJD_TDB\terr\tkind\n2459144.87908\t0.0002\tII\n")
    assert ts == "BJD_TDB" and ms[0].kind == "s" and ms[0].sigma == 0.0002
    assert oc.parse_minima_table("2459144.8 0.001 p\n2459146.2 0.001 s\n") == ([], None)


# ------------------------------------------------------------------ predpoveď miním
def test_prediction_linear_and_sigma():
    rng = np.random.default_rng(4)
    E = np.arange(0, 400, 7)
    mins = [oc.MinTime(T0 + P * e + rng.normal(0, 0.0005), 0.0005, "p") for e in E]
    fit = oc.fit(mins, T0, P, oc.OCModel())
    eph = pr.Ephemeris(T0, P, 0.5, fit)
    lst = pr.minima_in_range(eph, T0 + 1000, T0 + 1030)
    assert len(lst) in (21, 22)                             # 30 d / P · 2 typy
    s_in = eph.sigma(np.array([200.0]), np.array([False]))[0]
    s_out = eph.sigma(np.array([2000.0]), np.array([False]))[0]
    assert 0 < s_in < s_out                                  # extrapolácia je neistejšia


def test_prediction_visibility():
    eph = pr.Ephemeris(T0, P)
    site = pr.Site("test", 48.15, 17.11, 150)
    res = pr.predict(eph, 2461385.0, 2461445.0, site, RA, DEC, 0.25, keep_all=True)
    assert len(res) == 43 or len(res) == 44
    alts = np.array([p.alt for p in res])
    assert alts.max() <= 90 - abs(48.15 - DEC) + 0.6       # max. výška pri kulminácii
    vis = [p for p in res if p.frac >= 0.5 and p.alt >= 20 and p.sun_alt <= -12]
    assert 0 < len(vis) < len(res)


@pytest.mark.skipif(os.environ.get("LCA_ONLINE") != "1", reason="online test (LCA_ONLINE=1)")
def test_online_new_surveys():
    r = S.superwasp(240.446272, -36.309683)
    assert "221" in r and len(r["221"][0]) > 5000
    assert 31 in S.tesscut_sectors(RA, DEC)


# ------------------------------------------------------------------ v0.9.1: dvojhviezdy P vs 2P, úseky
from lca.core import ebtest as EBT  # noqa: E402


def _ew(t, P=0.3877, d1=0.30, d2=0.25, seg_flip=None):
    ph = np.mod(t / P, 1.0)
    y = 0.5 * (d1 + d2) * 0.5 * (1 - np.cos(4 * np.pi * ph))      # dve minimá za periódu (tvar EW)
    y = y + 0.5 * (d1 - d2) * 0.5 * (1 + np.cos(2 * np.pi * ph)) * np.where(seg_flip is None, 1, seg_flip)
    return y + 0.03 * np.cos(4 * np.pi * ph) ** 4                 # užšie minimá, širšie maximá


def test_eb_type_and_suggest_double():
    assert EBT.is_eb_type("EW") and EBT.is_eb_type("EA/SD") and EBT.is_eb_type("E+DSCT")
    assert not EBT.is_eb_type("DSCT") and not EBT.is_eb_type("RRAB") and not EBT.is_eb_type("")
    rng = np.random.default_rng(5)
    t = np.concatenate([np.arange(0, 4.5, 2 / 1440), np.arange(24, 28, 2 / 1440)])
    flip = np.where(t < 10, 1.0, -0.2)                        # rozdiel miním sa mení (škvrny)
    y = _ew(t, seg_flip=flip) + rng.normal(0, 0.0007, len(t))
    P2, ev = EBT.suggest_period(t, y, 0.3877 / 2)
    assert abs(P2 - 0.3877) < 1e-6 and "alternation" in ev.reasons and ev.shape_changes
    P2, _ = EBT.suggest_period(t, y, 0.3877)                  # už orbitálna perióda → bez zmeny
    assert P2 == 0.3877


def test_pulsator_not_doubled():
    rng = np.random.default_rng(6)
    t = np.sort(rng.uniform(0, 27, 6000))
    y = 0.1 * np.sin(2 * np.pi * t / 0.3) + rng.normal(0, 0.002, len(t))
    assert EBT.suggest_period(t, y, 0.3)[0] == 0.3
    y = 0.1 * np.sin(2 * np.pi * t / 0.3) + rng.normal(0, 0.002, len(t))
    assert EBT.suggest_period(t, y, 0.3, var_type="DSCT")[0] == 0.3


def test_segment_offset_and_scale_single_set():
    rng = np.random.default_rng(7)
    t = np.concatenate([np.arange(T0, T0 + 5, 0.003), np.arange(T0 + 20, T0 + 25, 0.003)])
    s2 = t > T0 + 10
    y = eb_mag(t) * np.where(s2, 0.9, 1.0) + np.where(s2, 0.03, 0.0) + rng.normal(0, 0.001, len(t))
    A = N.model_align([t], [y], None, P, ref=0, per_segment=True, gap=2.0, scale=True)
    sc = A.scale_pts[0]
    assert abs(np.median(sc[s2]) - 0.9) < 0.02 and np.allclose(sc[~s2], 1.0)
    yc = N.apply_scale(y, A.offsets[0], sc, A.level)
    assert np.std(yc - eb_mag(t) - np.median(yc - eb_mag(t))) < 0.004
