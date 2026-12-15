"""Je to zákrytová (alebo elipsoidálna) dvojhviezda s periódou 2P, keď periodogram ukazuje P?

Periodogramy (GLS, PDM, …) pri dvojhviezdach s podobnými minimami vždy nájdu polovičnú periódu.
Krížová validácia to nerozsúdi, keď sa tvar krivky mení v čase (škvrny – O'Connellov efekt, zmena
hĺbok miním u kontaktných systémov W UMa): rozdiel miním má v rôznych úsekoch iné znamienko a model 2P
natrénovaný na iných úsekoch potom predpovedá horšie. Preto rozhodujú tri nezávislé indície:

1. Test striedania (po úsekoch): v každom súvislom úseku (sektor/orbita TESS, noc) sa porovná model
   s periódou 2P a P (rovnaká hladká báza, BIC s korekciou červeného šumu β). Ak 2P vyhráva v
   úsekoch zreteľne, nepárne harmonické 2P sú reálne – minimá (alebo maximá) sa striedajú.
   Znamienko rozdielu sa smie medzi úsekmi meniť (škvrny), dôležité je, že rozdiel je významný.
2. Tvar pri P: zákrytové/elipsoidálne krivky trávia viac času pri maxime než pri minime
   (úzke minimá, široké maximá) – podiel fázy s tokom nad strednou hladinou > 0,5.
   Sínusové pulzácie majú ~0,5, RR Lyr / Cefeidy (ostré maximum) < 0,5.
3. Katalóg: typ z VSX/GCVS (EA, EB, EW, E, ELL, …) – ak je hviezda známa zákrytová, očakávame 2P.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .stats import safe_beta as _beta, segment_indices


def segments(t, gap=0.5):
    return segment_indices(t, gap)

def is_eb_type(vtype) -> bool:
    """Typ premennosti z katalógu (VSX/GCVS) zodpovedá dvojhviezde so 2 minimami za periódu."""
    if not vtype:
        return False
    s = str(vtype).upper().replace(" ", "")
    for part in s.replace("|", "+").replace(",", "+").split("+"):
        p = part.strip(":").strip()
        if p.startswith(("EA", "EB", "EW", "ELL", "EC", "ED", "ESD")) or p in ("E", "E:"):
            return True
    return False


def _fourier_X(t, P, k):
    ph = 2 * np.pi * np.asarray(t, float) / P
    cols = [np.ones(len(t))]
    for h in range(1, k + 1):
        cols += [np.cos(h * ph), np.sin(h * ph)]
    return np.column_stack(cols)


@dataclass
class EBEvidence:
    P_short: float
    seg_dbic: list = field(default_factory=list)     # ΔBIC(2P − P) po úsekoch (záporné = 2P lepšie)
    seg_dmin: list = field(default_factory=list)     # rozdiel hĺbok miním v úseku (jednotky dát)
    seg_dmax: list = field(default_factory=list)     # rozdiel výšok maxím (O'Connell)
    n_sig: int = 0                                   # počet úsekov s významným striedaním
    n_seg: int = 0
    frac_bright: float = 0.5                         # podiel fázy nad strednou hladinou (pri P)
    catalog_eb: bool = False
    shape_changes: bool = False                      # rozdiel miním mení znamienko/veľkosť medzi úsekmi
    prefer_double: bool = False
    reasons: list = field(default_factory=list)


def eb_evidence(t, y, P_short, kind="mag", var_type=None, k_short=None, gap=0.5, min_cycles=1.5) -> EBEvidence:
    """Indície, že skutočná perióda je 2·P_short (pozri popis modulu)."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok]
    ev = EBEvidence(P_short=float(P_short), catalog_eb=is_eb_type(var_type))
    P2 = 2.0 * P_short
    # tok (pre tvarový test); jas v mag → tok
    flux = 10 ** (-0.4 * (y - np.median(y))) if kind == "mag" else y / np.median(y)
    k1 = int(k_short or 4)
    # --- 1. test striedania po úsekoch
    for idx in segments(t, gap):
        ts, ys = t[idx], y[idx]
        if len(ts) < 8 * k1 + 10 or np.ptp(ts) < min_cycles * P2:
            continue
        ev.n_seg += 1
        X1 = _fourier_X(ts - ts[0], P_short, k1)
        X2 = _fourier_X(ts - ts[0], P2, 2 * k1)
        c1, *_ = np.linalg.lstsq(X1, ys, rcond=None); r1 = ys - X1 @ c1
        c2, *_ = np.linalg.lstsq(X2, ys, rcond=None); r2 = ys - X2 @ c2
        beta = _beta(ts, r2)
        n = len(ts); neff = max(n / beta ** 2, X2.shape[1] + 2)
        bic1 = neff * np.log(np.sum(r1 ** 2) / n) + X1.shape[1] * np.log(neff)
        bic2 = neff * np.log(np.sum(r2 ** 2) / n) + X2.shape[1] * np.log(neff)
        d = float(bic2 - bic1)
        ev.seg_dbic.append(d)
        # hĺbky miním a výšky maxím v rámci úseku (model 2P)
        ph = np.linspace(0, 1, 2000, endpoint=False)
        m2 = _fourier_X(ph * P2, P2, 2 * k1) @ c2
        sgn = 1.0 if kind == "mag" else -1.0          # minimum svetla = max mag
        mm = sgn * m2
        i1 = int(np.argmax(mm)); i2 = (i1 + 1000) % 2000
        w = 250
        win2 = [(i2 + j) % 2000 for j in range(-w, w)]
        i2 = win2[int(np.argmax(mm[win2]))]
        ev.seg_dmin.append(float(sgn * (m2[i1] - m2[i2])))
        j1 = (i1 + 500) % 2000; j2 = (i1 + 1500) % 2000
        wj1 = [(j1 + j) % 2000 for j in range(-w, w)]; wj2 = [(j2 + j) % 2000 for j in range(-w, w)]
        a1 = wj1[int(np.argmin(mm[wj1]))]; a2 = wj2[int(np.argmin(mm[wj2]))]
        ev.seg_dmax.append(float(sgn * (m2[a1] - m2[a2])))
        if d < -10:
            ev.n_sig += 1
    if len(ev.seg_dmin) >= 2:
        def changes(v):
            v = np.asarray(v)
            big = np.max(np.abs(v))
            return bool(big > 0.003 and (np.ptp(v) > 0.3 * big or np.any(np.sign(v) != np.sign(v[0]))))
        ev.shape_changes = changes(ev.seg_dmin) or changes(ev.seg_dmax)
    # --- 2. tvar pri P_short (celé dáta)
    try:
        Xs = _fourier_X(t - t[0], P_short, k1)
        cs, *_ = np.linalg.lstsq(Xs, flux, rcond=None)
        ph = np.linspace(0, 1, 4000, endpoint=False)
        fm = _fourier_X(ph * P_short, P_short, k1) @ cs
        mid = 0.5 * (fm.max() + fm.min())
        ev.frac_bright = float(np.mean(fm > mid))
    except Exception:  # noqa: BLE001
        pass
    # --- rozhodnutie
    alt = ev.n_seg > 0 and ev.n_sig >= max(1, int(np.ceil(0.5 * ev.n_seg)))
    shape = ev.frac_bright > 0.54
    if ev.catalog_eb:
        ev.reasons.append("catalog")
    if alt:
        ev.reasons.append("alternation")
    if shape:
        ev.reasons.append("shape")
    ev.prefer_double = ev.catalog_eb or alt or (shape and ev.n_seg == 0)
    if shape and not alt and not ev.catalog_eb and ev.n_seg > 0:
        # tvar EW, ale bez striedania: dvojhviezda s rovnakými zložkami je stále 2P (W UMa) – mierne prednosť
        ev.prefer_double = True
    return ev


def n_minima(t, y, P, kind="mag", k=6, prominence=0.03):
    """Počet výrazných miním svetla za jednu periódu P v hladkom Fourierovom modeli (k harmonických).
    Dvojhviezda pri správnej perióde má 2 minimá (pri veľmi slabom sekundárnom 1)."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    ok = np.isfinite(t) & np.isfinite(y)
    t, y = t[ok], y[ok]
    from .spline import fit_spline
    if len(t) > 20000:                                    # stačí podvzorka
        sel = np.linspace(0, len(t) - 1, 20000).astype(int); t, y = t[sel], y[sel]
    f = fit_spline(t, y, None, P, red_noise=False)        # spline: bez zvlnenia pri úzkych zákrytoch
    ph = np.linspace(0, 1, 2000, endpoint=False)
    m = f.phase_curve(ph)
    dim = m if kind == "mag" else -m                       # väčšie = slabšie
    amp = np.ptp(dim)
    if not amp > 0:
        return 0
    # prah prominencie: relatívny (3 % amplitúdy) a zároveň nad šumom fázovej krivky
    # (σ rezíduí / √(bodov na ~2 % fázy)); predtým pevných 10 % prehliadlo plytké sekundárne
    # minimum Algolov (A2/A1 ≈ 0.05–0.1) a perióda sa zbytočne zdvojila
    r = y - f(t)
    s_r = 1.4826 * float(np.median(np.abs(r - np.median(r))))
    noise = 5.0 * s_r / np.sqrt(max(len(t) / 50.0, 1.0))
    thr = max(prominence * amp, noise)
    mins = []
    for i in range(len(dim)):
        if dim[i] >= dim[i - 1] and dim[i] > dim[(i + 1) % len(dim)]:
            # prominencia: pokles k najbližšiemu maximu svetla na oboch stranách v okne ±0.25 fázy
            w = 500
            left = dim[[(i - j) % len(dim) for j in range(1, w)]].min()
            right = dim[[(i + j) % len(dim) for j in range(1, w)]].min()
            if dim[i] - max(left, right) > thr:
                mins.append((float(dim[i]), ph[i]))
    # minimá bližšie než 0.15 fázy sú jedno rozštiepené minimum (rozmazanie fázy pri dlhej
    # riedkej rade, preloženie primárneho a sekundárneho pri P/2), nie dve minimá dvojhviezdy
    mins.sort(reverse=True)
    kept = []
    for d_, p_ in mins:
        if all(min(abs(p_ - q), 1 - abs(p_ - q)) >= 0.15 for _, q in kept):
            kept.append((d_, p_))
    return len(kept)


def suggest_period(t, y, P, kind="mag", var_type=None):
    """Perióda, ktorú odporučiť po periodograme: P, alebo 2P ak ide o dvojhviezdu nájdenú na P/2.
    Vracia (perióda, EBEvidence | None)."""
    try:
        if n_minima(t, y, P, kind) >= 2:
            return P, None                     # už má dve minimá za periódu → orbitálna perióda
        ev = eb_evidence(t, y, P, kind, var_type)
        return (2 * P if ev.prefer_double else P), ev
    except Exception:  # noqa: BLE001
        return P, None
