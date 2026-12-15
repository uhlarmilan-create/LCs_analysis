"""Jednotlivé zákryty (poklesy) v hustých dátach a perióda z ich časov.

Dlhoperiodické zákrytové dvojhviezdy (KIC 8410637: P = 408 d, zákryt 2.2 d, 3–4 zákryty za 4 roky
Keplera) majú zákryty len v nepatrnej časti dát. Fourierove metódy, PDM aj krížová validácia
v robustnej analýze potom „vysvetlia“ hlavne systematiku (štvrťročné skoky, rotácia, oscilácie
červeného obra) a perióda zákrytov sa stratí. Zákryty sú však samy osebe najjednoznačnejšie
časové značky: stačí ich nájsť a hľadať najdlhšiu periódu, na ktorej mriežke ležia všetky,
pričom v epochách s dátami žiadny zákryt nechýba.

Postup:
1. po úsekoch (medzera > 0.5 d) odstránenie pomalých zmien kĺzavým mediánom (okno W ≥ 2.5×
   najdlhší očakávaný zákryt, medián pokles nevidí, ak trvá < W/2);
2. body nad n·σ (σ = 1.4826·MAD) s aspoň min_pts po sebe = udalosť; udalosti pri okraji úseku
   (tepelné nábehy po medzerách) sa vynechajú;
3. perióda: kandidáti Δt/n z dvojíc udalostí; platná je perióda, pri ktorej udalosti tvoria
   najviac 2 fázové skupiny (primárne + sekundárne) a v žiadnej pokrytej epoche zákryt nechýba;
   vyberie sa najdlhšia platná (kratšia by predpovedala zákryty, ktoré v dátach nie sú).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import median_filter


@dataclass
class Dip:
    t: float           # stred (vážený hĺbkou)
    depth: float       # v jednotkách dát (mag alebo rel. tok)
    dur: float         # trvanie nad prahom [d]
    snr: float         # hĺbka / σ
    edge: bool = False # pri okraji úseku (možný nábeh) – do mriežky sa nepoužije, ale epocha nechýba


@dataclass
class EventPeriod:
    period: float
    t0: float
    n_prim: int
    n_sec: int
    phase_sec: float | None
    depth_prim: float
    depth_sec: float | None
    dur: float
    snr: float
    covered_missing: int
    ambiguous_half: bool          # P/2 nevylúčené (predpovedané epochy bez dát)
    dips: list = field(default_factory=list)
    sigma_p: float | None = None


def _segments(t, gap):
    cut = np.where(np.diff(t) > gap)[0] + 1
    return list(zip(np.r_[0, cut], np.r_[cut, len(t)]))


def find_dips(t, y, kind="mag", window=6.0, nsig=5.0, min_pts=3, gap=0.5, edge=0.5):
    """Poklesy jasnosti v hustých dátach (kadencia < ~0.05 d). Vracia (list Dip, σ, cadence)."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    o = np.argsort(t); t, y = t[o], y[o]
    s = y if kind == "mag" else -y                    # pokles → kladné s
    if len(t) < 50:
        return [], np.nan, np.nan
    dt = float(np.median(np.diff(t)))
    if not (dt > 0 and dt < 0.05):
        return [], np.nan, dt
    r = np.full(len(t), np.nan)
    segs = _segments(t, gap)
    for a, b in segs:
        n = b - a
        if n < 20:
            continue
        k = int(min(n, max(5, round(window / dt))))
        k += 1 - k % 2
        base = median_filter(s[a:b], size=k, mode="nearest")
        # pri okrajoch úseku skrátené okno (bez dopĺňania krajnou hodnotou – zákryt tesne pred
        # medzerou by inak tvoril väčšinu okna a zmizol by v mediáne)
        h = k // 2
        ss = s[a:b]
        for j in list(range(min(h, n))) + list(range(max(n - h, h), n)):
            base[j] = np.median(ss[max(0, j - h):min(n, j + h + 1)])
        r[a:b] = ss - base
    ok = np.isfinite(r)
    if ok.sum() < 50:
        return [], np.nan, dt
    sig = 1.4826 * float(np.median(np.abs(r[ok] - np.median(r[ok]))))
    if not sig > 0:
        return [], sig, dt
    flag = ok & (r > nsig * sig)
    dips = []
    for a, b in segs:
        if b - a < 20:
            continue
        ta, tb = t[a], t[b - 1]
        idx = np.where(flag[a:b])[0] + a
        if len(idx) == 0:
            continue
        # skupiny (dovolený 1 chýbajúci bod)
        brk = np.where(np.diff(idx) > 2)[0] + 1
        for g in np.split(idx, brk):
            if len(g) < min_pts:
                continue
            t1, t2 = t[g[0]], t[g[-1]]
            at_edge = t1 - ta < edge or tb - t2 < edge
            m = slice(g[0], g[-1] + 1)
            rr = np.clip(r[m], 0, None)
            if rr.sum() <= 0:
                continue
            tc = float(np.sum(rr * t[m]) / rr.sum())
            dep = float(np.max(median_filter(r[m], size=min(3, len(rr)))))
            dips.append(Dip(tc, dep, float(t2 - t1 + dt), dep / sig, at_edge))
    return dips, sig, dt


def _covered(t, tc, half, dt, frac=0.7):
    """Je okolie ±half okolo tc pokryté dátami (aspoň frac očakávaných bodov, aj na oboch stranách)?"""
    i0, i1 = np.searchsorted(t, [tc - half, tc + half])
    n = i1 - i0
    if n < max(3, frac * 2 * half / dt):
        return False
    tm = t[i0:i1]
    return bool(tm.min() < tc - 0.3 * half and tm.max() > tc + 0.3 * half)


def event_period(t, dips, dt, pmin=0.2, max_events=40):
    """Najdlhšia perióda, na mriežke ktorej leží každý zákryt (≤ 2 fázové skupiny) a v pokrytých
    epochách žiadny nechýba. None, ak sú menej než 2 zákryty jednej skupiny."""
    t = np.sort(np.asarray(t, float))
    if len(dips) < 2:
        return None
    # len výrazné zákryty: S/N ≥ ¼ najsilnejšieho a trvanie ≥ ⅓ jeho trvania (krátke 5σ poklesy
    # sú šum / kozmické žiarenie; slabé sa do mriežky nevyžadujú)
    edge_t = np.array([d.t for d in dips if d.edge])
    dips = [d for d in dips if not d.edge]
    if len(dips) < 2:
        return None
    top = max(dips, key=lambda d: d.snr)
    dips = [d for d in dips if d.snr >= max(0.25 * top.snr, 6.0) and d.dur >= top.dur / 3]
    if len(dips) < 2 or len(dips) > max_events:
        # veľa zákrytov = krátka perióda → tú nájdu Fourierove metódy spoľahlivejšie
        return None
    dips = sorted(dips, key=lambda d: d.t)
    tc = np.array([d.t for d in dips]); dep = np.array([d.depth for d in dips])
    dur = float(np.median([d.dur for d in dips]))
    tol = max(0.5 * dur, 2 * dt)
    span = t[-1] - t[0]
    ref = int(np.argmax(dep))
    cands = set()
    for j in range(len(tc)):
        d = abs(tc[j] - tc[ref])
        for n in range(1, 2000):
            P = d / n
            if P < max(pmin, 3 * dur):
                break
            cands.add(round(P, 6))
    best = None; fallback = None
    for P in sorted(cands, reverse=True):
        ph = np.mod((tc - tc[ref]) / P + 0.5, 1.0) - 0.5            # fáza voči najhlbšiemu
        tol_ph = tol / P
        groups = []                                                # stredy fázových skupín
        lab = np.empty(len(tc), int)
        for k, p in enumerate(ph):
            for gi, g in enumerate(groups):
                dd = abs(np.mod(p - g + 0.5, 1.0) - 0.5)
                if dd < tol_ph:
                    lab[k] = gi; break
            else:
                groups.append(p); lab[k] = len(groups) - 1
        if len(groups) > 2:
            continue
        twin = False
        if len(groups) == 2:
            d0 = dep[lab == 0]; d1 = dep[lab == 1]
            sep = abs(np.mod(groups[1] - groups[0] + 0.5, 1.0) - 0.5)
            same = 0.8 < np.median(d1) / np.median(d0) < 1.25
            # dve rovnako hlboké skupiny v polovici fázy = jedna skupina pri P/2 (dvojčatá) → nie tu
            if abs(sep - 0.5) < 2 * tol_ph and same:
                continue
            # rovnako hlboké skupiny mimo polovice fázy: väčšinou k-násobok skutočnej periódy
            # (KIC 8410637: 3×408 d so „sekundárnym“ zákrytom vo fáze 2/3) → len ako náhradné riešenie
            twin = same
        # pokrytie: v žiadnej pokrytej epoche nesmie zákryt chýbať
        missing = 0; covered = 0; uncovered_half = False
        for gi, g in enumerate(groups):
            k0 = int(np.floor((t[0] - tc[ref]) / P - g)) - 1
            k1 = int(np.ceil((t[-1] - tc[ref]) / P - g)) + 1
            for kk in range(k0, k1 + 1):
                tp = tc[ref] + (kk + g) * P
                if tp < t[0] or tp > t[-1]:
                    continue
                has = np.any(np.abs(tc[lab == gi] - tp) < tol) or (len(edge_t) and np.any(np.abs(edge_t - tp) < 2 * tol))
                if has:
                    covered += 1
                    continue
                if _covered(t, tp, max(dur, 3 * dt), dt):
                    covered += 1; missing += 1
        if missing:
            continue
        # P/2: sú epochy v polovici fázy pokryté a bez zákrytu? (inak ostáva nejednoznačné)
        if len(groups) == 1:
            for kk in range(int((t[0] - tc[ref]) / P) - 1, int((t[-1] - tc[ref]) / P) + 2):
                tp = tc[ref] + (kk + 0.5) * P
                if t[0] <= tp <= t[-1] and not _covered(t, tp, max(dur, 3 * dt), dt):
                    uncovered_half = True
                elif t[0] <= tp <= t[-1]:
                    uncovered_half = False; break
        prim = lab == lab[ref]
        if prim.sum() < 2:
            continue
        # spresnenie: lineárna efemerida z primárnych zákrytov
        E = np.round((tc[prim] - tc[ref]) / P)
        sP = None
        if len(np.unique(E)) >= 2:
            A = np.vstack([np.ones(prim.sum()), E]).T
            (T0, P1), *_ = np.linalg.lstsq(A, tc[prim], rcond=None)
            if prim.sum() >= 3:
                res = tc[prim] - A @ np.array([T0, P1])
                s2 = max(np.sum(res ** 2) / (prim.sum() - 2), (dt / 2) ** 2)
                sP = float(np.sqrt(s2 * np.linalg.inv(A.T @ A)[1, 1]))
            else:
                sP = float(dt / abs(E[-1] - E[0]))
        else:
            T0, P1 = tc[ref], P
        sec = ~prim
        best = EventPeriod(period=float(P1), t0=float(T0), n_prim=int(prim.sum()), n_sec=int(sec.sum()),
                           phase_sec=(float(np.mod(np.angle(np.mean(np.exp(2j * np.pi * (tc[sec] - T0) / P1))) / (2 * np.pi), 1.0))
                                      if sec.any() else None),
                           depth_prim=float(np.median(dep[prim])),
                           depth_sec=(float(np.median(dep[sec])) if sec.any() else None),
                           dur=dur, snr=float(np.median([d.snr for d, p in zip(dips, prim) if p])),
                           covered_missing=0, ambiguous_half=bool(uncovered_half), dips=list(dips), sigma_p=sP)
        if twin:
            fallback = fallback or best; best = None
            continue
        break
    best = best or fallback
    if best is None or span < best.period:
        return None
    return best


def eclipse_period(t, y, kind="mag", nsig=5.0, window=6.0):
    """Skratka: zákryty + perióda (alebo None)."""
    t = np.asarray(t, float); o = np.argsort(t)
    dips, sig, dt = find_dips(t[o], np.asarray(y, float)[o], kind, window=window, nsig=nsig)
    if len(dips) < 2:
        return None
    return event_period(t[o], dips, dt)
