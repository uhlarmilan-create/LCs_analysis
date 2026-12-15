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


def to_mag(y, kind):
    y = np.asarray(y, float)
    if kind == "mag":
        return y
    return -2.5 * np.log10(np.maximum(y, 1e-30))


def choose_reference(ns, names=None):
    """Referencia = sada s najviac bodmi (typicky TESS)."""
    return int(np.argmax(ns))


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


def model_align(t_list, y_list, e_list, period, ref=None, per_segment=False, gap=0.5, scale=False,
                nharm=None, kmax=40, robust=True, n_iter=4, basis="auto"):
    """Posuny sád (a úsekov) voči spoločnému fázovému modelu s periódou `period`.
    y_list v magnitúdach. Vracia Alignment; referenčná sada má posun 0 a škálu 1."""
    n_sets = len(y_list)
    ns = [len(y) for y in y_list]
    ref = choose_reference(ns) if ref is None else ref
    t = np.concatenate(t_list); y = np.concatenate(y_list)
    si = np.concatenate([np.full(n, i) for i, n in enumerate(ns)])
    if e_list is not None and all(e is not None for e in e_list):
        e = np.concatenate(e_list); w0 = 1.0 / np.maximum(e, 1e-6) ** 2
    else:
        w0 = np.ones(len(t))
    w0 = w0 / np.mean(w0)
    # skupiny posunov: sada alebo (sada, úsek); referenčná sada = jedna skupina bez posunu
    grp = np.zeros(len(t), int); labels = []
    k = 0
    for i in range(n_sets):
        m = si == i
        if per_segment:
            seg = _segments(t[m], gap)
            g = np.empty(m.sum(), int)
            for s in np.unique(seg):
                g[seg == s] = k; labels.append((i, int(s))); k += 1
            grp[m] = g
        else:
            grp[m] = k; labels.append((i, -1)); k += 1
    ref_groups = [j for j, (i, _) in enumerate(labels) if i == ref]
    ref_g = max(ref_groups, key=lambda j: int(np.sum(grp == j)))
    G = np.zeros((len(t), k)); G[np.arange(len(t)), grp] = 1.0
    G = np.delete(G, ref_g, axis=1)           # referencia nesie absolútnu hladinu (konštanta)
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

    def npar(H):
        return (H - 1 if kind == "spline" else 2 * H) + G.shape[1] + 1

    sc = np.ones(k)                            # škála amplitúdy pre každú skupinu (sada / úsek)

    def solve(H, w):
        Fm = fourier(H) * sc[grp][:, None]
        X = np.column_stack([np.ones(len(t)), G, Fm])
        sw = np.sqrt(w)
        c, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
        return c, X, Fm

    w = w0.copy()
    kind = "fourier"
    if nharm is None:                          # zložitosť (a typ bázy) podľa BIC
        cands = []
        for kind in (("fourier", "spline") if basis == "auto" else (basis,)):
            grid = range(1, kmax + 1) if kind == "fourier" else (6, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64)
            best = None
            for H in grid:
                if npar(H) > len(t) // 4:
                    break
                c, X, _ = solve(H, w)
                r = y - X @ c
                bic = len(t) * np.log(np.sum(w * r ** 2) / len(t)) + npar(H) * np.log(len(t))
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
    for it in range(n_iter):
        c, X, Fm = solve(nharm, w)
        if scale and k > 1:
            base = fourier(nharm) @ c[1 + G.shape[1]:]
            sig = float(np.sqrt(np.average((y - X @ c) ** 2, weights=w)))
            for g in range(k):
                m = grp == g
                if g == ref_g or m.sum() < n_min:
                    continue
                b = base[m]
                # škála len ak skupina pokrýva dosť zmeny jasnosti (inak je neurčená)
                if np.std(b) < 5 * sig / np.sqrt(m.sum()) or np.ptp(b) < 0.2 * np.ptp(base):
                    sc[g] = 1.0; continue
                Xi = np.column_stack([np.ones(m.sum()), b]); swi = np.sqrt(w[m])
                ci, *_ = np.linalg.lstsq(Xi * swi[:, None], y[m] * swi, rcond=None)
                sc[g] = float(np.clip(ci[-1], 0.2, 5.0))
            c, X, Fm = solve(nharm, w)
        r = y - X @ c
        if robust:
            w = w0 * _huber(r)
    goff = np.zeros(k)
    goff[np.arange(k) != ref_g] = c[1:1 + G.shape[1]]
    offs = []; scs = []; sc_pts = []
    for i in range(n_sets):
        m = si == i
        offs.append(-goff[grp[m]])            # posun, ktorý treba PRIPOČÍTAŤ k dátam sady
        sc_pts.append(sc[grp[m]].copy())
        scs.append(float(np.median(sc[grp[m]])) if m.any() else 1.0)
    notes = []
    if T / period < 1.5:
        notes.append("málo cyklov – posuny môžu byť nespoľahlivé")
    return Alignment(offsets=offs, scales=scs, scale_pts=sc_pts, ref=ref, nharm=int(nharm), basis=kind,
                     level=float(c[0]),            # stred škálovania: y = c0 + posun + škála·tvar
                     rms=float(np.sqrt(np.average(r ** 2, weights=w))), notes=notes)


def apply_scale(y_mag, offset, scale, ref_level):
    """Dáta sady po posune a (voliteľne) prepočte amplitúdy na škálu referencie."""
    yy = y_mag + offset
    if np.all(np.asarray(scale) == 1.0):
        return yy
    return ref_level + (yy - ref_level) / scale
