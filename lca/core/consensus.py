"""Robustná analýza: viac nezávislých metód + rozhodnutie medzi P, 2P, P/2 podľa BIC.

Postup:
1. spustí zvolené metódy (rozsah frekvencií obmedzený safe_fmax kvôli falošným minimám),
2. kandidáti = top píky všetkých metód, zlúčené ak sa líšia menej ako 1/T,
3. ku každému kandidátovi pridá rodinu P/2, 2P (typické zámeny pri zákrytoch a RR Lyr),
4. každú periódu ohodnotí Fourierovým modelom s optimálnym počtom harmonických
   (počet podľa BIC, nelineárne spresnená frekvencia),
5. rozhoduje krížová validácia po časových blokoch (model sa fituje bez jedného bloku
   a predpovedá ho). Na rozdiel od BIC je odolná voči červenému šumu (škvrny, systematiky TESS),
   pri ktorom BIC uprednostňuje zbytočne dlhé periódy s množstvom harmonických.
   Ak sú dve periódy v pomere 1:2 do 1 % rovnako dobré, vyberie kratšiu (jednoduchší model).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from . import methods as M
from ..i18n import tr
from . import multifreq as mf
from .period import baseline, default_range, frequency_grid

DEFAULT_METHODS = ("gls", "gls_multi", "pdm", "aov", "lk", "bls", "clean")


@dataclass
class Candidate:
    period: float
    origin: str               # odkiaľ prišiel (metóda alebo 2×/½ iného)
    votes: int = 0
    methods: list = field(default_factory=list)
    n_harm: int = 0
    bic: float = np.inf
    rms: float = np.nan
    sigma_p: Optional[float] = None
    amplitude: float = np.nan
    delta_bic: float = np.nan
    cv_rms: float = np.inf
    delta_cv: float = np.nan      # o koľko % je CV chyba horšia ako najlepšia


@dataclass
class ConsensusResult:
    method_results: dict
    candidates: list
    best: Optional[Candidate]
    params: dict
    notes: list
    window_peaks: list
    eb: object = None            # EBEvidence (test 2P pre dvojhviezdy), ak sa robil


def best_harmonics(t, y, e, f, f_harm_max=25.0, kabs=80, nonlinear=True, _depth=0):
    """Počet harmonických s najnižším BIC pre frekvenciu f.

    Strop harmonických je daný FREKVENCIOU najvyššej harmonickej (f_harm_max), nie počtom –
    inak by porovnanie P a 2P nebolo férové (model pri 2P potrebuje 2× viac harmonických,
    aby opísal rovnako ostré zákryty)."""
    n = len(t)
    dt = np.median(np.diff(np.sort(t)))
    fh = min(f_harm_max, 0.5 / dt)
    kcap = int(max(1, min(kabs, fh / f, (n - 3) // 6)))
    best = None
    worse_in_row = 0
    for k in range(1, kcap + 1):
        fr = mf.fit(t, y, e, [f], [k], nonlinear=False)
        if best is None or fr.bic < best[1].bic:
            best = (k, fr); worse_in_row = 0
        else:
            worse_in_row += 1
            if worse_in_row >= 6:
                break
    k = best[0]
    if nonlinear:
        fr = mf.fit(t, y, e, [f], [k], nonlinear=True)
        if fr.bic <= best[1].bic:
            best = (k, fr)
        # frekvencia z periodogramu nie je presná: pri dlhej základni sa vyššie harmonické rozfázujú
        # a BIC zvolí priveľmi málo harmonických (KOI-54: 21 namiesto ~55 → vyhral falošný 2P).
        # Ak sa f posunula o viac než 0.05 cyklu najvyššej harmonickej za T, výber sa zopakuje.
        f1 = fr.terms[0].frequency; T = float(np.ptp(t))
        if abs(f1 - f) * T * max(k, 1) > 0.05 and kcap > 1 and _depth < 2:
            return best_harmonics(t, y, e, f1, f_harm_max, kabs, True, _depth + 1)
    return best


def _time_bin(t, y, e, width):
    from .stats import time_bin
    w = np.ones(len(t)) if e is None else 1.0 / np.asarray(e, float) ** 2
    tb, yb, sw = time_bin(t, y, w, width)
    if e is None:
        return tb, yb, None
    return tb, yb, 1.0 / np.sqrt(sw)


def _score_candidate(t, y, e, f, f_harm_max, kabs=80):
    """Harmonické podľa BIC + krížová validácia pre jednu frekvenciu (beží aj v pracovnom procese).
    Dlhé periódy na hustých dátach (Kepler: P = 42 d, 6·10⁴ bodov, až 80 harmonických): počet
    harmonických sa volí na dátach zbinovaných na ¼ periódy najvyššej možnej harmonickej (tvar sa
    nezmení), finálny fit a krížová validácia idú na spoločných dátach – porovnanie kandidátov ostáva férové."""
    fh = min(f_harm_max, kabs * f)
    w = 0.25 / fh
    if len(t) > 5000 and w > 3 * np.median(np.diff(np.sort(t))):
        tb, yb, eb_ = _time_bin(t, y, e, w)
        if len(tb) > 50:
            k, fb = best_harmonics(tb, yb, eb_, f, f_harm_max, kabs, nonlinear=True)
            fr = mf.fit(t, y, e, [fb.terms[0].frequency], [k], nonlinear=True)
            return k, fr, cv_rms(t, y, e, 1.0 / fr.terms[0].period, k)
    k, fr = best_harmonics(t, y, e, f, f_harm_max, kabs)
    return k, fr, cv_rms(t, y, e, 1.0 / fr.terms[0].period, k)


def _eclipse_check(t, y, e, best, cands, ecl, notes, T):
    """Vysvetľuje Fourierov model najlepšej periódy nájdené zákryty? Ak nie (zostane > 50 % hĺbky),
    perióda zo zákrytov má prednosť (KIC 8410637: CV preferovalo systematiku 204 d, zákryty 408.3 d)."""
    same = abs(best.period / ecl.period - 1) < 0.002
    ph = "—" if ecl.phase_sec is None else f"{ecl.phase_sec:.3f}"
    if same:
        notes.append(tr("cn_ecl_info", n1=ecl.n_prim, n2=ecl.n_sec, ph=ph, p=ecl.period))
        return best
    fr = mf.fit(t, y, e, [1.0 / best.period], [max(best.n_harm, 1)], nonlinear=False)
    res = fr.residuals
    left = []
    o = np.argsort(t); ts = t[o]
    for d in ecl.dips:
        i0, i1 = np.searchsorted(ts, [d.t - d.dur / 4, d.t + d.dur / 4])
        if i1 - i0 >= 2:
            left.append(np.median(res[o][i0:i1]))
    if not left:
        notes.append(tr("cn_ecl_info", n1=ecl.n_prim, n2=ecl.n_sec, ph=ph, p=ecl.period))
        return best
    r = float(np.median(np.abs(left)) / max(ecl.depth_prim, 1e-12))
    if r < 0.5:
        notes.append(tr("cn_ecl_info", n1=ecl.n_prim, n2=ecl.n_sec, ph=ph, p=ecl.period))
        return best
    c = min(cands, key=lambda c: abs(c.period / ecl.period - 1))
    if abs(c.period / ecl.period - 1) > max(0.002, ecl.period / T):
        c = Candidate(ecl.period, tr("cn_ecl_origin"), 1, [tr("cn_ecl_origin")])
        k, fr, cv = _score_candidate(t, y, e, 1.0 / ecl.period, 25.0)
        c.n_harm = k; c.bic = fr.bic; c.rms = fr.rms; c.cv_rms = cv
        c.amplitude = float(np.ptp(fr.model(fr.t_ref + np.linspace(0, ecl.period, 500))))
        cands.append(c)
    notes.append(tr("cn_ecl_override", n1=ecl.n_prim, n2=ecl.n_sec, d=ecl.depth_prim, w=ecl.dur,
                    pb=best.period, r=r, p=ecl.period))
    if ecl.ambiguous_half:
        notes.append(tr("cn_ecl_half"))
    # perióda z časov zákrytov je presnejšia než Fourierov fit s obmedzeným počtom harmonických
    c.period = ecl.period
    if ecl.sigma_p:
        c.sigma_p = ecl.sigma_p
    return c


def cv_rms(t, y, e, f, k, nblocks=5):
    """RMS chyba predpovede pri vynechaní každého z nblocks časových blokov."""
    o = np.argsort(t); t, y = t[o], y[o]; e = None if e is None else e[o]
    edges = np.linspace(t.min(), t.max() + 1e-9, nblocks + 1)
    err, cnt = 0.0, 0
    for i in range(nblocks):
        m = (t >= edges[i]) & (t < edges[i + 1])
        if m.sum() < 3 or (~m).sum() < 2 * k + 5:
            continue
        fr = mf.fit(t[~m], y[~m], None if e is None else e[~m], [f], [k], nonlinear=False)
        err += np.sum((y[m] - fr.model(t[m])) ** 2); cnt += int(m.sum())
    return float(np.sqrt(err / cnt)) if cnt else np.inf


def window_peaks(t, fmax, n=4):
    tau = t - np.floor(t.min()); T = baseline(tau)
    f = frequency_grid(tau, 0.5 / T, min(fmax, 3.0), 10)
    if len(tau) > 5000:
        # okno len do 3 c/d → časy stačí zbinovať po 0.01 d (rozmazanie < 3 % cyklu), váha = počet
        # počty bodov na pravidelnej mriežke → FFT (Kepler 4 roky: 60 s a 1.7 GB → < 1 s)
        k = np.floor(tau / 0.01).astype(np.int64)
        n_fft = 1 << int(np.ceil(np.log2(max(k.max() + 1, 10.0 * T / 0.01))))
        g = np.bincount(k, minlength=n_fft).astype(float)
        W = np.abs(np.fft.rfft(g)) / len(tau)
        fk = np.fft.rfftfreq(n_fft, 0.01)
        w = np.interp(f, fk, W)
    else:
        w = M.spectral_window(tau, f)
    from .period import find_peaks
    return [p for p in find_peaks(f, w, n, 1.0 / T) if p.power > 0.2]


def _run_method(m, t, y, e, fmin, fmax, oversample, kind, cb=None):
    """Jedna metóda pre robustnú analýzu; chyba sa vráti ako text (nie výnimka)."""
    try:
        return M.run(m, t, y, e, fmin, fmax, oversample, kind, nterms=3, cb=cb, n_peaks=5)
    except InterruptedError:
        raise
    except Exception as ex:  # noqa: BLE001
        return str(ex)


def align_groups(y, groups, kind="mag", tol=0.002):
    """Rozdielne nulové body sád (dva sektory TESS bez normalizácie, iný prístroj) robustná analýza nevidí ako
    posun, ale ako signál: Y Cyg s41 + s55 s posunom 0.05 mag → najlepšia „perióda“ 1.4843 d namiesto 2.9963 d.
    Vráti kópiu y s mediánom každej sady zarovnaným na najväčšiu sadu a zoznam posunov (prázdny, ak netreba)."""
    if groups is None:
        return y, []
    g = np.asarray(groups)
    u, cnt = np.unique(g, return_counts=True)
    if len(u) < 2 or len(g) != len(y):
        return y, []
    ref = np.median(y[g == u[np.argmax(cnt)]])
    scale = 1.0 if kind == "mag" else max(abs(ref), 1e-12)
    off = [float(ref - np.median(y[g == k])) for k in u]
    if max(abs(o) for o in off) < tol * scale:
        return y, []
    y = y.copy()
    for k, o in zip(u, off):
        y[g == k] += o
    return y, [o for o in off if o != 0.0]


BIG_N = 200_000          # nad toľko bodov robustná analýza binuje


def analyze(t, y, e=None, kind="mag", fmin=None, fmax=None, methods=DEFAULT_METHODS,
            oversample=10.0, f_harm_max=25.0, cb=None, var_type=None, groups=None):
    t = np.asarray(t, float); y = np.asarray(y, float)
    T = baseline(t)
    dfmin, _ = default_range(t)
    fmin = dfmin if fmin is None else fmin
    fmax = M.safe_fmax(t, fmax)
    notes = []
    y, off = align_groups(y, groups, kind)
    if off:
        notes.append("Nulové body sad se lišily – pro hledání periody srovnány mediánem (posuny "
                     + ", ".join(f"{o:+.4f}" for o in off[:6]) + "). Data se nemění; přesněji: Data → Normalizovat.")
    if len(t) > BIG_N:
        # Kepler short cadence 4 roky = 1.4·10⁶ bodov: metódy by bežali desiatky minút. Binovanie na ¼ periódy
        # najvyššej hľadanej frekvencie zníži amplitúdu pri fmax najviac o 10 %, pri nižších zanedbateľne.
        w = 0.25 / fmax
        dt = float(np.median(np.diff(np.sort(t))))
        if w > 1.5 * dt:
            n0 = len(t)
            t, y, e = _time_bin(t, y, e, w)
            T = baseline(t)
            notes.append(tr("cn_binned", n0=n0, n1=len(t), w=w * 1440, f=fmax))
    results = {}
    nm = len(methods) + 2
    from . import parallel
    args = []
    for m in methods:
        fm = min(fmax, 5.0) if m in ("bls", "clean") and fmax > 5.0 and fmin < 5.0 else fmax
        args.append((m, t, y, e, fmin, fm, oversample, kind))
    if parallel.workers() > 1 and len(methods) > 1 and len(t) >= 10000:
        # metódy naraz na viacerých jadrách (každá v jednom procese)
        res = parallel.pmap(_run_method, args, cb, frac=(0.0, len(methods) / nm))
    else:
        res = []
        for i, a in enumerate(args):
            def sub(frac, i=i):
                return None if cb is None else cb((i + frac) / nm)
            res.append(_run_method(*a, cb=sub))
    for m, r in zip(methods, res):
        if isinstance(r, str):
            notes.append(f"{M.METHODS[m][0]}: {r}")
        else:
            results[m] = r
    # kandidáti
    raw = []
    for m, r in results.items():
        for rank, p in enumerate(r.peaks[:3]):
            raw.append((p.frequency, m, rank))
    clusters = []
    for f, m, rank in sorted(raw, key=lambda x: x[2]):
        for c in clusters:
            if abs(c["f"] - f) < 1.0 / T:
                if rank == 0:
                    c["votes"] += 1
                c["methods"].append(M.METHODS[m][0] + ("" if rank == 0 else f" #{rank + 1}"))
                break
        else:
            clusters.append({"f": f, "votes": 1 if rank == 0 else 0, "methods": [M.METHODS[m][0] + ("" if rank == 0 else f" #{rank + 1}")]})
    clusters = sorted(clusters, key=lambda c: -c["votes"])[:6]
    cands: list[Candidate] = []

    def add(P, origin, votes=0, meths=()):
        if not (1.0 / fmax * 0.5 <= P <= 2 * T):
            return
        for c in cands:
            if abs(1 / c.period - 1 / P) < 1.0 / T:
                c.votes += votes; c.methods += list(meths)
                return
        cands.append(Candidate(P, origin, votes, list(meths)))
    for c in clusters:
        add(1.0 / c["f"], tr("cn_methods"), c["votes"], c["methods"])
    # jednotlivé zákryty v hustých dátach (dlhoperiodické EB, ktoré Fourier/PDM prehliadnu)
    ecl = None
    try:
        from .events import eclipse_period
        ecl = eclipse_period(t, y, kind)
    except Exception:  # noqa: BLE001
        ecl = None
    if ecl is not None:
        add(ecl.period, tr("cn_ecl_origin"), 1, [tr("cn_ecl_origin")])
    for c in list(cands):
        add(2 * c.period, f"2× {c.period:.5f}")
        add(c.period / 2, f"½× {c.period:.5f}")
    # hodnotenie
    # Hodnotenie kandidátov je lineárna algebra (BLAS už beží na všetkých jadrách). Pri veľkom počte bodov
    # (TESS 2 min) sa počíta na časovo binovaných dátach – binu ≤ 1/(4·f_harm_max), skreslenie amplitúdy < 5 %.
    tb, yb, eb_ = t, y, e
    if len(t) > 12000:
        tb, yb, eb_ = _time_bin(t, y, e, min(10.0 / 1440, 0.25 / f_harm_max))
    scored = []
    for i, c in enumerate(cands):
        if cb is not None and cb((len(methods) + (i + 1) / max(len(cands), 1)) / nm) is False:
            raise InterruptedError("zrušené")
        scored.append(_score_candidate(tb, yb, eb_, 1.0 / c.period, f_harm_max))
    for c, (k, fr, cv) in zip(cands, scored):
        c.n_harm = k; c.bic = fr.bic; c.rms = fr.rms
        c.period = fr.terms[0].period
        sf = fr.terms[0].sigma_f
        c.sigma_p = sf / fr.terms[0].frequency ** 2 if sf else None
        c.amplitude = float(np.ptp(fr.model(fr.t_ref + np.linspace(0, c.period, 500))))
        c.cv_rms = cv
    cands.sort(key=lambda c: c.cv_rms)
    best = cands[0] if cands else None
    if best:
        # pravidlo jednoduchosti: kratšia perióda v pomere 1:2, ak je do 1 % rovnako dobrá
        # opakovane, kým sa niečo mení: 4P → 2P → P (SX Phe: BLS dal 4P s najnižším CV, jeden krok
        # skončil na 2P, hoci P má nižšie CV aj BIC)
        changed = True
        while changed:
            changed = False
            for c in cands:
                if abs(best.period / c.period - 2) < 0.02 and c.cv_rms <= best.cv_rms * 1.01:
                    best = c; changed = True
                    break
        # celočíselný násobok (3P, 4P, 5P – subharmonická zo stringových metód): Fourierov rad pri f/k
        # s k-tou harmonickou opíše ten istý signál, CV ho môže tesne uprednostniť len vďaka šumu
        for c in sorted(cands, key=lambda c: c.period):
            k = best.period / c.period
            kr = round(k)
            if 3 <= kr <= 6 and abs(k - kr) < 0.01 * kr and c.cv_rms <= best.cv_rms * 1.02:
                best = c
                break
        # dvojhviezda? periodogramy aj CV preferujú P/2, keď sú minimá podobné alebo sa tvar mení v čase
        ev = None
        dbl = [c for c in cands if abs(c.period / best.period - 2) < 0.02]
        from .ebtest import eb_evidence, n_minima
        if dbl and n_minima(t, y, best.period, kind) < 2:
            try:
                ev = eb_evidence(t, y, best.period, kind, var_type, k_short=min(max(best.n_harm, 2), 8))
            except Exception:  # noqa: BLE001
                ev = None
            if ev is not None and ev.prefer_double:
                best = min(dbl, key=lambda c: c.bic)
                notes.append(tr("cn_eb_double", p=best.period,
                                why=", ".join(tr("cn_why_" + r) for r in ev.reasons)))
                if ev.shape_changes:
                    notes.append(tr("cn_shape_changes", d=", ".join(f"{x:+.3f}" for x in ev.seg_dmin)))
        if ecl is not None:
            best = _eclipse_check(t, y, e, best, cands, ecl, notes, T)
        cands.remove(best); cands.insert(0, best)
        for c in cands:
            c.delta_bic = c.bic - best.bic
            c.delta_cv = 100.0 * (c.cv_rms / best.cv_rms - 1.0)
    params = {}
    if best:
        params = describe(t, y, e, best, kind)
        # vysvetlenie rozhodnutia
        for c in cands[1:]:
            r = c.period / best.period
            if abs(r - 0.5) < 0.01 and ev is not None and ev.prefer_double and c.delta_cv < 0:
                continue                      # vysvetlené vyššie (tvar sa mení → CV zvýhodňuje P/2)
            if abs(r - 0.5) < 0.01 and c.delta_cv < 0:
                continue                      # perióda zo zákrytov (CV by bralo P/2 – vysvetlené vyššie)
            if abs(r - 0.5) < 0.01:
                notes.append(tr("cn_half", p=c.period, dcv=c.delta_cv, dbic=c.delta_bic))
            elif abs(r - 2) < 0.02:
                notes.append(tr("cn_double", p=c.period, dcv=c.delta_cv, dbic=c.delta_bic))
        firsts = [r.best_period for r in results.values() if r.peaks]
        n_half = sum(abs(p / best.period - 0.5) < 0.01 for p in firsts)
        if n_half:
            notes.append(tr("cn_nhalf", n=n_half))
    if best:
        try:
            rs = residual_signal(t, y, e, best.period, fmax)
            if rs is not None:
                notes.append(tr("cn_resid_signal", p=rs["P"], p2=2 * rs["P"], a=rs["amp"], snr=rs["snr"]))
                params["resid_signal"] = rs
        except Exception:  # noqa: BLE001
            pass
    wp = window_peaks(t, fmax)
    if best and wp:
        fb = 1 / best.period
        for c in cands[1:4]:
            for p in wp:
                if abs(abs(1 / c.period - fb) - p.frequency) < 1.5 / T:
                    notes.append(tr("cn_alias", p=c.period, f=p.frequency))
                    break
    if cb is not None:
        cb(1.0)
    return ConsensusResult(results, cands, best, params, notes, wp, ev if best else None)


def residual_signal(t, y, e, P, fmax, snr_min=15.0, nharm_max=12):
    """Ďalší periodický signál v rezíduách po odčítaní krivky s periódou P (spline, adaptívne uzly).
    Typicky 2. zákrytová dvojhviezda (2+2), pulzácie zložky alebo blízka premenná v apertúre.
    Vracia dict(P, amp, snr) alebo None. Harmonické a alias okná periódy P sa ignorujú.
    Prah S/N 15 (nie 4): rezíduá TESS majú červený šum (β ~ 4–5), lokálne S/N je preto nafúknuté."""
    from astropy.timeseries import LombScargle
    from .spline import fit_spline
    t = np.asarray(t, float); y = np.asarray(y, float)
    T = baseline(t)
    if T <= 0 or len(t) < 50:
        return None
    t0 = float(t[np.argmax(y)])
    r = y - fit_spline(t, y, e, P, t0)(t)
    tau = t - np.floor(t.min())
    fmax = min(fmax, 50.0)
    f = np.arange(1.0 / T, fmax, 1.0 / (5 * T))
    if len(f) > 2_000_000:
        f = np.linspace(1.0 / T, fmax, 2_000_000)
    p = LombScargle(tau, r - r.mean(), fit_mean=False, center_data=True, normalization="psd").power(f, method="fast")
    amp = np.sqrt(np.maximum(4 * p / len(t), 0))
    f0 = 1.0 / P
    mask = np.ones(len(f), bool)
    # harmonické hlavnej periódy + ich bočné laloky (zmena tvaru/amplitúdy v čase, škvrny: modulácia
    # na škálach > ~10 d) – to nie je nový signál
    excl = max(3.0 / T, 0.1)        # 0.1 c/d ≈ 1/(10 d): aj orbita TESS 13.7 d
    for k in range(1, nharm_max + 1):
        mask &= np.abs(f - k * f0) > excl
    mask &= f > 2.0 / T                         # pomalé trendy nie
    if not mask.any():
        return None
    i = int(np.argmax(np.where(mask, amp, -1)))
    box = max(1.0, 20.0 / T)
    near = (np.abs(f - f[i]) < box) & (np.abs(f - f[i]) > 3.0 / T)
    noise = float(np.median(amp[near])) if near.sum() > 10 else float(np.median(amp))
    snr = amp[i] / max(noise, 1e-12)
    if snr < snr_min:
        return None
    return {"P": float(1.0 / f[i]), "amp": float(amp[i]), "snr": float(snr)}


def describe(t, y, e, cand, kind="mag"):
    """Základné parametre krivky z modelu pri najlepšej perióde."""
    fr = mf.fit(t, y, e, [1 / cand.period], [cand.n_harm], nonlinear=False)
    P = cand.period
    ph = np.linspace(0, 1, 4001)
    tt = fr.t_ref + ph * P
    m = fr.model(tt)
    faint = m if kind == "mag" else -m       # väčšie = slabšie
    i1 = int(np.argmax(faint))
    t0 = float(tt[i1])
    # posun T0 k začiatku dát
    t0 = t0 + np.floor((t.min() - t0) / P) * P
    rel = np.mod(ph - ph[i1], 1.0)
    # sekundárne minimum: najslabší bod mimo okolia primárneho (|Δφ| > 0.2)
    mask = (rel > 0.2) & (rel < 0.8)
    out = {"P": P, "sigma_P": cand.sigma_p, "T0": t0, "n_harm": cand.n_harm,
           "amplitude": float(np.ptp(m)), "mean": float(fr.offset), "rms": fr.rms,
           "max_light": float(m.min() if kind == "mag" else m.max()),
           "min_light": float(m.max() if kind == "mag" else m.min()), "N": len(t),
           "T": float(baseline(t))}
    if mask.any():
        j = np.where(mask)[0][np.argmax(faint[mask])]
        # je to lokálne minimum svetla?
        if 0 < j < len(m) - 1 and faint[j] >= faint[j - 1] and faint[j] >= faint[j + 1]:
            base_level = float(np.percentile(faint, 10))
            out["depth_I"] = float(faint[i1] - base_level)
            out["depth_II"] = float(faint[j] - base_level)
            out["phase_II"] = float(rel[j])
    return out
