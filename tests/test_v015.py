"""v0.15: robustnosť O−C – vyradenie odľahlých miním, test stability (jackknife po skupinách), ω̇ ≥ 0,
test škvŕn bez falošnej antikorelácie z apsíd, zdroj minima podľa sady."""
import numpy as np

from lca.core import oc

P0, T00 = 2.9963, 2458716.12
TRUE = {"T0": T00, "P": P0, "sqecos": np.sqrt(0.145) * np.cos(np.radians(28.0)),
        "sqesin": np.sqrt(0.145) * np.sin(np.radians(28.0)), "wdot": np.radians(0.0617)}


def _aps_mins(noise=0.5 / 1440, seed=3, outliers=()):
    rng = np.random.default_rng(seed)
    model = oc.OCModel(apsidal=True)
    starts = (0, 236, 362, 543, 607)                      # 5 „sektorov“ TESS, ~9 cyklov každý
    mins = []
    for g in starts:
        n = np.arange(g, g + 9, dtype=float)
        for kind in ("p", "s"):
            s = np.full(len(n), kind == "s")
            tl = T00 + P0 * (n + 0.5 * s)
            t = oc.evaluate(model, TRUE, n, s, tl) + rng.normal(0, noise, len(n))
            mins += [oc.MinTime(float(x), noise, kind, f"model:s{g}") for x in t]
    for k, dt in outliers:
        mins[k].time += dt
    mins.sort(key=lambda m: m.time)
    ph = np.median([((m.time - T00) / P0) % 1 for m in mins if m.kind == "s"])
    return mins, ph


def test_apsidal_fit_prograde_and_true_values():
    mins, ph = _aps_mins()
    f = oc.fit(mins, T00, P0, oc.OCModel(apsidal=True), ph)
    d = f.derived()
    assert f.p()["wdot"] >= 0
    assert abs(d["e"] - 0.145) < 0.005
    assert abs(d["U_yr"] - 360 * P0 / 0.0617 / 365.25) < 3.0


def test_fit_clean_removes_outliers_only():
    mins, ph = _aps_mins(outliers=((5, 12 / 1440), (40, -15 / 1440)))
    f, ex = oc.fit_clean(mins, T00, P0, oc.OCModel(apsidal=True), ph)
    assert len(ex) == 2
    res = [abs(oc.fit(mins, T00, P0, oc.OCModel(apsidal=True), ph).residuals[j]) for j in ex]
    assert min(res) > 5 / 1440
    assert all(mins[j].use for j in ex)                    # vstup sa nemení
    assert f.n == len(mins) - 2 and f.rms < 1.0 / 1440


def test_fit_clean_nothing_on_clean_data():
    mins, ph = _aps_mins()
    _f, ex = oc.fit_clean(mins, T00, P0, oc.OCModel(apsidal=True), ph)
    assert ex == []


def _quad_groups(seed, shift_min):
    rng = np.random.default_rng(seed); mins = []
    for g in (0, 120, 240, 360, 480):
        n = np.arange(g, g + 9.0)
        t = 2459000 + 1.5 * n + rng.normal(0, 0.5 / 1440, len(n))
        if g == 480:
            t += shift_min / 1440
        mins += [oc.MinTime(float(x), 0.5 / 1440, "p") for x in t]
    return mins


def test_stability_stable_apsidal():
    mins, ph = _aps_mins()
    f = oc.fit(mins, T00, P0, oc.OCModel(apsidal=True), ph)
    st = oc.stability(mins, T00, P0, oc.OCModel(apsidal=True), f, ph)
    assert len(st["groups"]) == 5 and "U_yr" in st["zmax"]
    assert st["unstable"] == [] and st["zmax"]["U_yr"] < 3.5


def test_stability_flags_single_group_driver():
    # čistá lineárna efemerida: kvadratický člen nie je ťahaný jednou skupinou
    for seed in range(4):
        m = _quad_groups(seed, 0.0)
        f = oc.fit(m, 2459000, 1.5, oc.OCModel(quad=True))
        assert oc.stability(m, 2459000, 1.5, oc.OCModel(quad=True), f)["unstable"] == []
    # posledná skupina posunutá o 3 min → dP/dt vzniká len z nej
    m = _quad_groups(0, 3.0)
    f = oc.fit(m, 2459000, 1.5, oc.OCModel(quad=True))
    st = oc.stability(m, 2459000, 1.5, oc.OCModel(quad=True), f)
    assert "dPdt_d_per_yr" in st["unstable"]
    assert st["zmax"]["dPdt_d_per_yr"] > 3.5


def test_stability_needs_three_groups():
    mins, ph = _aps_mins()
    two = [m for m, l in zip(mins, oc.group_labels(mins)) if l < 2]
    f = oc.fit(two, T00, P0, oc.OCModel(), ph)
    assert oc.stability(two, T00, P0, oc.OCModel(), f, ph) is None


def test_spot_signature_not_fooled_by_apsidal_motion():
    mins, ph = _aps_mins(noise=0.3 / 1440)
    r, n = oc.spot_signature(mins, T00, P0, ph)
    assert n >= 30 and not (r < -0.4)


def test_group_labels_and_source_for_time():
    ms = [oc.MinTime(t) for t in (10.0, 11.0, 100.0, 12.0, 300.0)]
    assert list(oc.group_labels(ms)) == [0, 0, 1, 0, 2]
    rng = [("TESS s15", 0.0, 27.0), ("TESS s41", 90.0, 117.0)]
    assert oc.source_for_time(5.0, rng, "x") == "TESS s15"
    assert oc.source_for_time(117.5, rng, "x") == "TESS s41"
    assert oc.source_for_time(60.0, rng, "x") == "x"


def test_mintime_auto_roundtrip():
    m = oc.MinTime(1.0, 0.1, "s", "a", False, True)
    d = m.as_dict()
    assert d["auto"] is True and oc.MinTime.from_dict(d).auto
    assert "auto" not in oc.MinTime(1.0).as_dict()
