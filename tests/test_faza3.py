"""Testy fázy 3 (offline): súradnice, čítanie ZTF / ASAS-SN CSV, TESS FITS, odkazy, farby sád.
Online test katalógov sa spustí len s premennou prostredia LCA_ONLINE=1."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import catalogs as cat, surveys as sv, timesys  # noqa: E402

RA, DEC = 41.42, -1.41   # XY Cet približne


def test_parse_coords():
    assert abs(cat.parse_ra("02 45 40.8") - (2 + 45 / 60 + 40.8 / 3600) * 15) < 1e-9
    assert abs(cat.parse_ra("41.42") - 41.42) < 1e-12
    assert abs(cat.parse_dec("-01 24 36") + (1 + 24 / 60 + 36 / 3600)) < 1e-9
    assert abs(cat.parse_dec("+03:00:00") - 3.0) < 1e-12
    assert cat.fmt_ra(cat.parse_ra("02 45 40.80")) == "02 45 40.80"
    assert cat.fmt_dec(cat.parse_dec("-01 24 36.0")) == "-01 24 36.0"


def test_ztf_csv():
    rows = ["oid,mjd,mag,magerr,filtercode,catflags"]
    for i in range(10):
        rows.append(f"111,{59000 + i},15.{i},0.01,zg,0")
        rows.append(f"222,{59000 + i},14.{i},0.01,zr,{0 if i < 8 else 4}")
    rows.append("333,59000,16,0.02,zi,0")          # skupina < 5 bodov sa zahodí
    out = sv.parse_ztf_csv("\n".join(rows), RA, DEC)
    assert set(out) == {("zg", "111"), ("zr", "222")}
    t, m, e, info = out[("zr", "222")]
    assert len(t) == 8 and info["filter"] == "zr"
    ref = timesys.convert(np.array([59000.0]), "MJD_UTC", "BJD_TDB", RA, DEC)[0]
    assert abs(t[0] - ref) < 1e-9 and 2459000 < t[0] < 2459001.1


def test_asassn_csv_v1_v2():
    v1 = ["HJD,UT Date,Camera,FWHM,Limit,mag,mag_err,flux(mJy),flux_err,Filter"]
    for i in range(8):
        v1.append(f"{2458000 + i}.5,x,bd,1.5,17,12.{i},0.02,1,0.1,V")
        v1.append(f"{2459000 + i}.5,x,bd,1.5,17,12.{i},0.03,1,0.1,g")
    v1.append("2458100.5,x,bd,1.5,17,>17.1,99.99,1,0.1,V")   # horná hranica sa vynechá
    out = sv.parse_asassn_csv("\n".join(v1), RA, DEC)
    assert set(out) == {"V", "g"} and out["V"][3]["n"] == 8
    v2 = ["jd,flux,flux_err,mag,mag_err,limit,fwhm,image_id,camera,quality,phot_filter"]
    for i in range(6):
        v2.append(f"{2459500 + i}.1,1,0.1,11.{i},0.02,17,1.5,a,bd,{'G' if i < 5 else 'B'},g")
    out = sv.parse_asassn_csv("\n".join(v2), RA, DEC)
    assert set(out) == {"g"} and out["g"][3]["n"] == 5


def test_read_tess_fits(tmp_path):
    from astropy.io import fits
    n = 200
    time = np.linspace(1410.0, 1420.0, n)
    flux = 1000.0 * (1 + 0.05 * np.sin(2 * np.pi * time / 2.78))
    q = np.zeros(n, int); q[5] = 512
    flux[7] = np.nan
    cols = [fits.Column(name="TIME", format="D", array=time),
            fits.Column(name="PDCSAP_FLUX", format="E", array=flux),
            fits.Column(name="PDCSAP_FLUX_ERR", format="E", array=np.full(n, 1.0)),
            fits.Column(name="SAP_FLUX", format="E", array=flux),
            fits.Column(name="QUALITY", format="J", array=q)]
    h0 = fits.PrimaryHDU(); h0.header["SECTOR"] = 4; h0.header["TESSMAG"] = 8.5; h0.header["TICID"] = 347545020
    h1 = fits.BinTableHDU.from_columns(cols); h1.header["BJDREFI"] = 2457000; h1.header["BJDREFF"] = 0.0
    p = tmp_path / "x_lc.fits"; fits.HDUList([h0, h1]).writeto(p)
    t, m, e, info = sv.read_tess_fits(str(p))
    assert info["sector"] == 4 and info["flux_col"] == "PDCSAP_FLUX" and len(t) == n - 2
    assert abs(t[0] - 2458410.0) < 1e-9
    assert abs(np.median(m) - 8.5) < 0.01                        # medián toku = TESS mag
    assert m[np.argmax(flux[np.isfinite(flux) & (q == 0)])] < 8.5  # jasnejšie = menšia magnitúda
    assert abs(e[0] - 1.0857362 / flux[0]) < 1e-6


def test_links_and_colors():
    L = cat.links("XY Cet", RA, DEC)
    assert len(L) >= 8 and all(u.startswith("https://") for _n, u in L)
    cs = sv.TESS_COLORS + list(sv.ZTF_COLORS.values()) + list(sv.ASASSN_COLORS.values())
    assert len(set(c.lower() for c in cs)) == len(cs)


@pytest.mark.skipif(os.environ.get("LCA_ONLINE") != "1", reason="online test (LCA_ONLINE=1)")
def test_online_vsx():
    r = cat.vsx(name="XY Cet")
    assert "_error" not in r and abs(float(r["period"]) - 2.7807) < 0.001
