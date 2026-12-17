"""Normalizácia a zjednotenie nulových bodov sád (prehliadky, rôzni pozorovatelia, rôzne noci).

Tri spôsoby (od najjednoduchšieho):
1. Medián (ako lightkurve `normalize()` / `stitch()`): každá sada (alebo každý úsek – TESS orbita,
   noc) sa posunie tak, aby mal rovnaký medián ako referenčná sada. Tok sa delí mediánom.
   Rýchle, ale skreslené, ak sady pokrývajú rôzne fázy (napr. jedna noc len v zákryte).
2. Spoločný model (ako „Auto offsets“ v programe STEP): pri známej perióde sa fituje JEDNA
   fázová krivka (Fourierov rad, počet harmonických podľa BIC) spolu s posunom pre každú sadu/úsek
   a voliteľne so škálou amplitúdy pre každú sadu (iný filter → iná amplitúda). Posuny sú potom
   nezávislé od pokrytia fázy. Robustne (Huberove váhy).
3. Kombinácia: najprv medián, potom model.
4. Spoločný model + TREND V ČASE (od v0.19.2): okrem posunov sa fituje hladký trend Δ(t) v magnitúdach
   (kubický B-spline v čase, uzly nie hustejšie než perióda, zvlášť pre každý úsek medzi medzerami –
   v medzere môže trend skočiť). Rieši systematiku TESS pri jasných (saturovaných) hviezdach, keď
   hladina „pláva“ medzi vypínaniami motorčekov (momentum dumps) a krivky jednotlivých obehov
   ležia vo fázovom diagrame nad sebou ako pásy (napr. AH Cep, SPOC s84–s85). Uzly s rozostupom
   ≥ P sú dôležité: periodický kubický spline s uzlom raz za periódu je len konštanta, takže trend
   nemôže „zjesť“ zákryty – tvar krivky nesie iba fázový model.
   So scale=True je aj škála amplitúdy plynulá funkcia času (uzly ≥ 2 P): aditívna chyba pozadia
   alebo únik toku z apertúry mení v magnitúdach nielen hladinu, ale aj hĺbku zákrytov.

Všetko sa počíta v magnitúdach; tokové sady sa prevedú na −2.5·log10 a posun sa vráti ako násobok.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from .stats import huber_weights as _huber, segment_labels as _segments


@dataclass
class Alignment:
    offsets: list                 # pre každú sadu: pole posunov po bodoch (mag) – pripočíta sa k y (mag)
    scales: list                  # škála amplitúdy pre každú sadu (1 = ako referencia)
    ref: int
    nharm: int = 0
    level: float = 0.0            # hladina modelu (mag) – stred pre škálovanie amplitúdy
    rms: float = 0.0
    notes: list = field(default_factory=list)
    basis: str = "fourier"        # 'fourier' | 'spline' (vybrané podľa BIC)
    scale_pts: list = field(default_factory=list)   # škála pre každý bod sady (po úsekoch)
    trend_step: float = 0.0       # rozostup uzlov trendu v čase [d] (0 = bez trendu)
    rms_before: float = 0.0       # rms okolo modelu bez trendu/posunov (na porovnanie)


def to_mag(y, kind):
    y = np.asarray(y, float)
    if kind == "mag":
        return y
    return -2.5 * np.log10(np.maximum(y, 1e-30))


def choose_reference(ns, names=None):
    """Referencia = sada s najviac bodmi (typicky TESS)."""
    return int(np.argmax(ns))


def trend_basis(t, step, break_gap=0.1, min_pts=20):
    """Matica hladkého trendu v čase: pre každý úsek (oddelený medzerou > break_gap) kubický B-spline
    s uzlami po ~step dňoch (aspoň 1 interval). Báza v každom úseku sčíta na 1 (obsahuje aj konštantu),
    takže medzi úsekmi môže trend skočiť. Krátke úseky (< min_pts bodov) dostanú len konštantu.
    Vracia (B, seg) – B má tvar (n, m)."""
    from scipy.interpolate import BSpline
    t = np.asarray(t, float)
    seg = _segments(t, break_gap)
    cols = []
    for g in np.unique(seg):
        m = seg == g
        tt = t[m]
        a, b = float(tt.min()), float(tt.max())
        nint = int(np.floor((b - a) / step)) if step > 0 else 0
        if m.sum() < min_pts or nint < 1 or not np.isfinite(step):
            c = np.zeros(len(t)); c[m] = 1.0; cols.append(c); continue
        inner = np.linspace(a, b, nint + 1)
        kn = np.concatenate([[a] * 3, inner, [b] * 3])
        x = np.clip(tt, a, np.nextafter(b, -np.inf))
        Bm = BSpline.design_matrix(x, kn, 3).toarray()
        Bm[tt >= b, :] = 0.0; Bm[tt >= b, -1] = 1.0
        blk = np.zeros((len(t), Bm.shape[1])); blk[m] = Bm
        cols.append(blk)
    B = np.column_stack(cols) if cols else np.zeros((len(t), 0))
    return B, seg


def median_align(t_list, y_list, ref=None, per_segment=False, gap=0.5):
    """Posuny (mag) tak, aby medián každej sady/úseku = medián referenčnej sady."""
    ns = [len(y) for y in y_list]
    ref = choose_reference(ns) if ref is None else ref
    m_ref = float(np.median(y_list[ref]))
    offs = []
    for t, y in zip(t_list, y_list):
        o = np.zeros(len(y))
        if per_segment:
            seg = _segments(np.asarray(t, float), gap)
            for g in np.unique(seg):
                m = seg == g
                o[m] = m_ref - np.median(y[m])
        else:
            o[:] = m_ref - np.median(y)
        offs.append(o)
    return Alignment(offsets=offs, scales=[1.0] * len(y_list), ref=ref)


MAX_SELECT = 15000                               # nad toľko bodov sa model vyberá na preriedených dátach
MIN_STEP = 0.5                                   # najmenší ručne zadaný rozostup uzlov trendu (× P)
TREND_STEPS = (1.0, 1.5, 2.0, 3.0, 5.0, np.inf)   # rozostupy uzlov trendu v násobkoch P pre trend="auto"
TREND_STEPS_SUB = (0.5, 0.75)                    # jemnejšie (rýchle nábehy pred momentum dump) – len pri ≥ SUB_MIN_CYCLES
SUB_MIN_CYCLES = 10                              # cykloch: spoločný model je určený z mnohých cyklov, trend ho nenapodobí


def model_align(t_list, y_list, e_list, period, ref=None, per_segment=False, gap=0.5, scale=False,
                nharm=None, kmax=40, robust=True, n_iter=4, basis="auto", trend=None, break_gap=0.1):
    """Posuny sád (a úsekov) voči spoločnému fázovému modelu s periódou `period`.
    y_list v magnitúdach. Vracia Alignment; referenčná sada má posun 0 a škálu 1.

    trend: None/0 = len konštantné posuny (sada alebo úsek);
           "auto" = hladký trend v čase, rozostup uzlov podľa BIC z TREND_STEPS·P;
           číslo = rozostup uzlov trendu v dňoch (menší než P sa zväčší na P).
    break_gap: pri trende – medzera [d], v ktorej môže trend skočiť (TESS momentum dump ~0.2 d)."""
    n_sets = len(y_list)
    ns = [len(y) for y in y_list]
    ref = choose_reference(ns) if ref is None else ref
    n_all = int(sum(ns))
    if n_all > MAX_SELECT and (nharm is None or trend == "auto"):
        # výber zložitosti modelu a rozostupu uzlov trendu na preriedených dátach (rýchlosť),
        # konečný fit na všetkých bodoch
        kk = int(np.ceil(n_all / MAX_SELECT))
        sub = model_align([np.asarray(x)[::kk] for x in t_list], [np.asarray(x)[::kk] for x in y_list],
                          None if e_list is None else [None if x is None else np.asarray(x)[::kk] for x in e_list],
                          period, ref, per_segment, gap, False, nharm, kmax, robust, 2, basis, trend, break_gap)
        nharm = sub.nharm; basis = sub.basis
        if trend == "auto":
            trend = sub.trend_step if sub.trend_step > 0 else np.inf
    t = np.concatenate(t_list); y = np.concatenate(y_list)
    si = np.concatenate([np.full(n, i) for i, n in enumerate(ns)])
    if e_list is not None and all(e is not None for e in e_list):
        e = np.concatenate(e_list); w0 = 1.0 / np.maximum(e, 1e-6) ** 2
    else:
        w0 = np.ones(len(t))
    w0 = w0 / np.mean(w0)
    use_trend = trend is not None and trend != 0 and trend is not False
    # skupiny (sada alebo (sada, úsek)) – pre posuny bez trendu a pre škálu amplitúdy
    grp = np.zeros(len(t), int); labels = []
    k = 0
    for i in range(n_sets):
        m = si == i
        if per_segment or use_trend:
            seg = _segments(t[m], break_gap if use_trend and not per_segment else gap)
            g = np.empty(m.sum(), int)
            for s_ in np.unique(seg):
                g[seg == s_] = k; labels.append((i, int(s_))); k += 1
            grp[m] = g
        else:
            grp[m] = k; labels.append((i, -1)); k += 1
    ref_groups = [j for j, (i, _) in enumerate(labels) if i == ref]
    ref_g = max(ref_groups, key=lambda j: int(np.sum(grp == j)))
    G = np.zeros((len(t), k)); G[np.arange(len(t)), grp] = 1.0
    G = np.delete(G, ref_g, axis=1)           # referencia nesie absolútnu hladinu (konštanta)
    is_ref = si == ref

    def lead_matrix(step):
        """Stĺpce pred fázovým modelom: [1, posuny skupín] alebo trendová báza (po sadách a úsekoch)."""
        if step is None:
            return np.column_stack([np.ones(len(t)), G])
        cols = []
        for i in range(n_sets):
            m = si == i
            if not m.any():
                continue
            Bi, _ = trend_basis(t[m], step, break_gap)
            blk = np.zeros((len(t), Bi.shape[1])); blk[m] = Bi
            cols.append(blk)
        return np.column_stack(cols)

    ph = 2 * np.pi * (t - t.min()) / period
    T = t.max() - t.min()
    n_min = max(8, int(0.02 * len(t)))

    phase01 = np.mod((t - t.min()) / period, 1.0)
    knots = {}

    def fourier(H):
        if kind == "spline":
            from .spline import periodic_basis, adaptive_knots
            if H not in knots:
                knots[H] = adaptive_knots(phase01, y - np.median(y), w0, H)
            return periodic_basis(phase01, knots[H])[:, 1:]     # bez 1 stĺpca (konštanta je v X)
        cols = []
        for h in range(1, H + 1):
            cols += [np.sin(h * ph), np.cos(h * ph)]
        return np.column_stack(cols) if cols else np.zeros((len(t), 0))

    L = lead_matrix(None)

    def npar(H):
        return (H - 1 if kind == "spline" else 2 * H) + L.shape[1]

    sc = np.ones(k)                            # škála amplitúdy pre každú skupinu (sada / úsek)
    spt = np.ones(len(t))                      # škála pre každý bod (pri trende: plynulá v čase)

    def solve(H, w):
        Fm = fourier(H) * spt[:, None]
        X = np.column_stack([L, Fm])
        sw = np.sqrt(w)
        c, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
        return c, X, Fm

    def bic_of(H, w):
        c, X, _ = solve(H, w)
        r = y - X @ c
        return len(t) * np.log(np.sum(w * r ** 2) / len(t)) + npar(H) * np.log(len(t))

    w = w0.copy()
    kind = "fourier"
    # rms okolo spoločného modelu len s posunmi sád (pre správu „pred / po“)
    step = None
    if use_trend:
        step = max(MIN_STEP * float(period), float(trend)) if trend != "auto" else float(period)
        L = lead_matrix(step)
    if nharm is None:                          # zložitosť (a typ bázy) podľa BIC
        cands = []
        for kind in (("fourier", "spline") if basis == "auto" else (basis,)):
            grid = range(1, kmax + 1) if kind == "fourier" else (6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64)
            best = None
            for H in grid:
                if npar(H) > len(t) // 4:
                    break
                bic = bic_of(H, w)
                if best is None or bic < best[0] - 2:
                    best = (bic, H)
                elif (kind == "fourier" and H > best[1] + 4) or (kind == "spline" and H > 2 * best[1]):
                    break
            if best:
                cands.append((best[0], kind, best[1]))
        if cands:
            _, kind, nharm = min(cands)
        else:
            kind, nharm = "fourier", 2
    else:
        kind = "spline" if basis == "spline" else "fourier"
    if use_trend and trend == "auto":          # rozostup uzlov trendu podľa BIC (s robustnými váhami)
        best = None
        n_cyc = T / period
        for f in ((TREND_STEPS_SUB + TREND_STEPS) if n_cyc >= SUB_MIN_CYCLES else TREND_STEPS):
            stp = f * period
            L = lead_matrix(stp)
            if npar(nharm) > len(t) // 4:
                continue
            c, X, _ = solve(nharm, w0)
            wr = w0 * _huber(y - X @ c) if robust else w0
            b = bic_of(nharm, wr)
            if best is None or b < best[0]:
                best = (b, stp)
        step = best[1] if best else np.inf
        L = lead_matrix(step)
    nlead = L.shape[1]
    S = None
    if scale and use_trend:                    # škála amplitúdy ako plynulá funkcia času (hrubšie uzly než trend)
        S = lead_matrix(max(float(step), 2.0 * period) if np.isfinite(step) else np.inf)
    for it in range(n_iter):
        c, X, Fm = solve(nharm, w)
        if S is not None:
            base = fourier(nharm) @ c[nlead:]
            sig = float(np.sqrt(np.average((y - X @ c) ** 2, weights=w)))
            ok = np.ones(len(t), bool)
            for g in range(k):                 # úsek bez dostatočného pokrytia fázy: škála 1 (inak neurčená)
                m = grp == g
                b = base[m]
                if m.sum() < n_min or np.std(b) < 5 * sig / np.sqrt(m.sum()) or np.ptp(b) < 0.2 * np.ptp(base):
                    ok[m] = False
            Sm = S * ok[:, None]
            Sm = Sm[:, np.abs(Sm).sum(axis=0) > 0]
            if Sm.shape[1]:
                X2 = np.column_stack([L, Sm * base[:, None], (~ok) * base])
                sw = np.sqrt(w)
                c2, *_ = np.linalg.lstsq(X2 * sw[:, None], y * sw, rcond=None)
                a = np.where(ok, Sm @ c2[nlead:nlead + Sm.shape[1]], c2[-1])
                a = np.clip(a, 0.5, 2.0)
                ra = is_ref & ok
                norm = float(np.average(a[ra], weights=w[ra])) if ra.any() else float(np.average(a, weights=w))
                spt = np.where(ok, a / norm, 1.0)
                sc = np.array([float(np.median(spt[grp == g])) if np.any(grp == g) else 1.0 for g in range(k)])
            c, X, Fm = solve(nharm, w)
        elif scale and k > 1:
            base = fourier(nharm) @ c[nlead:]
            sig = float(np.sqrt(np.average((y - X @ c) ** 2, weights=w)))
            for g in range(k):
                m = grp == g
                if g == ref_g or m.sum() < n_min:
                    continue
                b = base[m]
                # škála len ak skupina pokrýva dosť zmeny jasnosti (inak je neurčená)
                if np.std(b) < 5 * sig / np.sqrt(m.sum()) or np.ptp(b) < 0.2 * np.ptp(base):
                    sc[g] = 1.0; continue
                lead = L[m][:, np.abs(L[m]).sum(axis=0) > 0] if use_trend else np.ones((m.sum(), 1))
                Xi = np.column_stack([lead, b]); swi = np.sqrt(w[m])
                ci, *_ = np.linalg.lstsq(Xi * swi[:, None], y[m] * swi, rcond=None)
                sc[g] = float(np.clip(ci[-1], 0.2, 5.0))
            spt = sc[grp]
            c, X, Fm = solve(nharm, w)
        r = y - X @ c
        if robust:
            w = w0 * _huber(r)
    if use_trend:
        tr = L @ c[:nlead]                      # trend (vrátane hladín) pre každý bod
        level = float(np.average(tr[is_ref], weights=w[is_ref])) if is_ref.any() else float(np.median(tr))
        off_pts = -(tr - level)
    else:
        level = float(c[0])
        goff = np.zeros(k)
        goff[np.arange(k) != ref_g] = c[1:1 + G.shape[1]]
        off_pts = -goff[grp]
    offs = []; scs = []; sc_pts = []
    for i in range(n_sets):
        m = si == i
        offs.append(off_pts[m])               # posun, ktorý treba PRIPOČÍTAŤ k dátam sady
        sc_pts.append(spt[m].copy())
        scs.append(float(np.median(spt[m])) if m.any() else 1.0)
    notes = []
    if T / period < 1.5:
        notes.append("málo cyklov – posuny môžu byť nespoľahlivé")
    # rms pred zarovnaním: rovnaký fázový model, len jedna konštanta (na porovnanie v správe)
    rms_before = 0.0
    try:
        Fb = fourier(nharm)
        Xb = np.column_stack([np.ones(len(t)), Fb]); sw = np.sqrt(w0)
        cb, *_ = np.linalg.lstsq(Xb * sw[:, None], y * sw, rcond=None)
        rb = y - Xb @ cb
        rms_before = float(np.sqrt(np.average(rb ** 2, weights=w0 * _huber(rb))))
    except Exception:  # noqa: BLE001
        pass
    return Alignment(offsets=offs, scales=scs, scale_pts=sc_pts, ref=ref, nharm=int(nharm), basis=kind,
                     level=level,              # stred škálovania: y = level + posun + škála·tvar
                     rms=float(np.sqrt(np.average(r ** 2, weights=w))), notes=notes,
                     trend_step=float(step) if use_trend and step is not None and np.isfinite(step) else 0.0,
                     rms_before=rms_before)


def level_drift(t, y, period, max_pts=15000, min_cycles=4):
    """Odhad „plávania“ hladiny medzi cyklami: robustný rozptyl mediánov rezíduí jednotlivých cyklov okolo
    spoločného spline modelu (mag). 0, ak je cyklov málo. Slúži na upozornenie vo fázovom diagrame."""
    from .spline import fit_spline
    t = np.asarray(t, float); y = np.asarray(y, float)
    if len(t) < 200 or not period > 0:
        return 0.0
    kk = max(1, int(np.ceil(len(t) / max_pts)))
    t = t[::kk]; y = y[::kk]
    fj = fit_spline(t, y, None, period, red_noise=False)
    r = y - fj.model_with(t, period, fj.t0)
    cyc = np.floor((t - t.min()) / period).astype(np.int64)
    meds = []; errs = []
    for c in np.unique(cyc):
        m = cyc == c
        if m.sum() >= 20:
            meds.append(np.median(r[m])); errs.append(1.2533 * fj.rms / np.sqrt(m.sum()))
    if len(meds) < min_cycles:
        return 0.0
    meds = np.asarray(meds)
    spread = 1.4826 * float(np.median(np.abs(meds - np.median(meds))))
    return spread if spread > 4 * float(np.median(errs)) else 0.0


def apply_scale(y_mag, offset, scale, ref_level):
    """Dáta sady po posune a (voliteľne) prepočte amplitúdy na škálu referencie."""
    yy = y_mag + offset
    if np.all(np.asarray(scale) == 1.0):
        return yy
    return ref_level + (yy - ref_level) / scale
