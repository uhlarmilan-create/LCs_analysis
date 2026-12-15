"""v0.12: tvar EB po úsekoch (škvrny), kontrola aliasu periódy cez efemeridy po sektoroch,
O−C z priemeru primárneho a sekundárneho minima, rýchle pomocné funkcie rozkladu."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lca.core import decompose as D, ebmodel as EB, oc  # noqa: E402

CAD = 10 / 1440


def tess_sector(t0):
    """Jeden sektor TESS: dve orbity po 12.5 d oddelené medzerou 1 d."""
    return np.concatenate([np.arange(t0, t0 + 12.5, CAD), np.arange(t0 + 13.5, t0 + 26.0, CAD)])


def eb_flux(t, P, T0, A1, A2, Dw=0.03, oconnell=0.0):
    th = (t - T0) / P
    wr = lambda x: x - np.round(x)  # noqa: E731
    return (-A1 * EB.psi_mik(wr(th), Dw, 1.0) - A2 * EB.psi_mik(wr(th - 0.5), Dw, 1.0)
            + oconnell * np.sin(2 * np.pi * th))


def to_mag(F):
    return -2.5 * np.log10(F)


# ------------------------------------------------------------------ pomocné funkcie
def test_fdesign_recurrence():
    tau = np.linspace(-900, 900, 20001)
    X = D._fdesign(tau, 7.31, 20)
    ref = np.column_stack([f(2 * np.pi * h * 7.31 * tau) for h in range(1, 21) for f in (np.sin, np.cos)])
    assert np.abs(X - ref).max() < 1e-8


def test_curve_cache_consistent():
    rng = np.random.default_rng(3)
    t = tess_sector(2459000.0)
    y = 0.01 * np.sin(2 * np.pi * 3.1 * t) + rng.normal(0, 1e-3, len(t))
    st = D.Settings()
    S = D._State(t, 1 + y, np.ones(len(t)), np.zeros(len(t), int), np.zeros(len(t), int),
                 np.ones((len(t), 1)), st)
    c = D.fit_mode(t, y, np.ones(len(t)), 3.1)
    S.comps.append(c)
    a = S.total().copy()
    c.coef[0] *= 2.0                       # zmena parametra na mieste → pamäť sa nesmie použiť
    b = S.total()
    assert not np.allclose(a, b)
    assert np.allclose(b, c.curve(t))


def test_eb_physical():
    t = tess_sector(2459000.0)
    F = 1 + eb_flux(t, 1.7, 2459000.3, 0.2, 0.1)
    c = D.fit_eb(t, F - 1, np.ones(len(t)), 1.7)
    assert D._eb_physical(c)
    c.eb.values[c.eb.names.index("A1")] = -0.3
    assert not D._eb_physical(c)


# ------------------------------------------------------------------ tvar po úsekoch
def test_sector_shape_spots():
    """EW so škvrnou: hĺbka sekundárneho minima a O'Connellov jav sa menia po orbitách TESS.
    Bez tvaru po úsekoch by rozklad pridal falošné zložky blízko n·f_orb."""
    rng = np.random.default_rng(5)
    t = np.concatenate([tess_sector(2459000.0), tess_sector(2459060.0)])
    P, T0 = 0.38770, 2459000.11
    seg = D.segments(t, 0.5)
    a2 = np.array([0.050, 0.040, 0.030, 0.046])[seg]
    oc_ = np.array([0.004, -0.002, 0.000, 0.005])[seg]
    F = 1 + eb_flux(t, P, T0, 0.060, 0.0, Dw=0.12) + rng.normal(0, 8e-4, len(t))
    th = (t - T0) / P
    F += -a2 * EB.psi_mik(th - 0.5 - np.round(th - 0.5), 0.12, 1.0) + oc_ * np.sin(2 * np.pi * th)
    dec = D.decompose(t, to_mag(F), np.full(len(t), 9e-4), "mag", settings=D.Settings(max_components=6))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1 and abs(ebs[0].period - P) < 1e-5
    assert len(ebs[0].sec_lin) == 4
    # hĺbka sekundárneho minima (voči kvadratúre) po úsekoch zodpovedá zadaniu
    c = ebs[0]
    ph = np.array([0.0, 0.25, 0.5, 0.75])
    X, _ = c.lin_X(c.t0 + ph * c.period)
    for g, a2_true in zip(sorted(c.sec_lin), [0.050, 0.040, 0.030, 0.046]):
        m = X @ c.sec_lin[g]
        depth2 = 0.5 * (m[1] + m[3]) - m[2]
        true2 = a2_true * (1 - EB.psi_mik(0.25, 0.12, 1.0))
        assert abs(depth2 - true2) < 0.004, (g, depth2, true2)
    near = [c for c in dec.components if c.kind in ("mode", "periodic") and abs(c.frequency - 1 / P) < 0.2]
    assert not near, [c.period for c in near]
    assert dec.rms < 1.2e-3


def test_sector_shape_rejected_when_constant():
    rng = np.random.default_rng(6)
    t = np.concatenate([tess_sector(2459000.0), tess_sector(2459060.0)])
    F = 1 + eb_flux(t, 2.1, 2459000.5, 0.2, 0.07) + rng.normal(0, 1e-3, len(t))
    dec = D.decompose(t, to_mag(F), np.full(len(t), 1e-3), "mag", settings=D.Settings(max_components=4))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1 and not ebs[0].sec_lin
    assert any("nezlepší BIC" in s for s in dec.log)


# ------------------------------------------------------------------ alias periódy
def test_chain_cycles():
    P, T0 = 1.3055705, 2458883.4713
    rows = []
    for k, (E, eP) in enumerate(((0, 1e-5), (543, 1e-5), (1102, 1e-4))):
        rows.append({"sector": k, "T0": T0 + E * P, "eT0": 1e-4, "P": P + 3e-6 * (k - 1), "eP": eP,
                     "A1": 0.27, "A2": 0.14, "phII": 0.5})
    ch = D.chain_cycles(rows)
    assert ch["E"] == [0.0, 543.0, 1102.0]
    assert abs(ch["P"] - P) < 1e-6 and not ch["ambiguous"]
    rows[1]["A2"] = 0.26                    # podobné minimá → polcykly možné → nejednoznačné
    assert D.chain_cycles(rows)["ambiguous"]


def test_alias_corrected_in_decomposition():
    """Tri sektory vzdialené ~2 roky, EB s nerovnakými minimami. Zadaná perióda je o pol cyklu
    medzi sektormi vedľa (P² / (2·ΔT)) – kontrola aliasu ju musí opraviť."""
    rng = np.random.default_rng(7)
    t = np.concatenate([tess_sector(2458870.0), tess_sector(2459580.0), tess_sector(2460310.0)])
    P, T0 = 1.3055705, 2458883.4713
    F = 1 + eb_flux(t, P, T0, 0.27, 0.14, Dw=0.035) + rng.normal(0, 2e-3, len(t))
    Pwrong = 1.304394
    dec = D.decompose(t, to_mag(F), np.full(len(t), 2e-3), "mag",
                      settings=D.Settings(max_components=2, seeds=[("eb", Pwrong)]))
    ebs = [c for c in dec.components if c.kind == "eb"]
    assert len(ebs) == 1
    assert abs(ebs[0].period - P) < 5e-6, ebs[0].period
    assert any("alias opravený" in s for s in dec.log)
    assert len(ebs[0].sec_eph) == 3


# ------------------------------------------------------------------ O−C z priemeru p+s
def test_mean_ps_cancels_spots():
    rng = np.random.default_rng(8)
    P, T0, phII = 0.3877, 2459000.0, 0.5
    n = np.arange(0, 400)
    ltte = 0.0008 * np.sin(2 * np.pi * n * P / 300.0)           # spoločný posun (tretie teleso)
    spot = 0.0006 * np.sin(2 * np.pi * n * P / 25.0)            # škvrna: opačný posun p a s
    mins = []
    for k in n:
        if k % 7 == 3:
            continue                                            # chýbajúce primárne
        mins.append(oc.MinTime(T0 + k * P + ltte[k] + spot[k] + rng.normal(0, 5e-5), 5e-5, "p"))
        if k % 11 != 5:
            mins.append(oc.MinTime(T0 + (k + phII) * P + ltte[k] - spot[k] + rng.normal(0, 5e-5), 5e-5, "s"))
    av = oc.mean_ps(mins, T0, P, phII)
    assert all(m.kind == "p" and m.source == "p+s" for m in av)
    assert 280 < len(av) < 345
    _n, E, d = oc.oc_values(av, T0, P, phII)
    k = np.round(E).astype(int)
    assert np.std(d - ltte[k]) < 1e-4                            # škvrna zmizla, LTTE ostalo
    _n2, E2, d2 = oc.oc_values([m for m in mins if m.kind == "p"], T0, P, phII)
    assert np.std(d2 - ltte[np.round(E2).astype(int)]) > 3e-4
    assert abs(av[0].sigma - 0.5 * np.hypot(5e-5, 5e-5)) < 1e-9
    r, npair = oc.spot_signature(mins, T0, P, phII)
    assert r < -0.3 and npair > 200          # LTTE pridáva kladnú koreláciu


def test_mean_ps_eccentric_phase():
    P, T0, phII = 2.0, 2459000.0, 0.43
    mins = [oc.MinTime(T0 + k * P, 1e-4, "p") for k in range(10)] + \
        [oc.MinTime(T0 + (k + phII) * P, 1e-4, "s") for k in range(10)]
    av = oc.mean_ps(mins, T0, P, phII)
    assert len(av) == 10
    assert np.allclose([m.time for m in av], [T0 + k * P for k in range(10)], atol=1e-9)
