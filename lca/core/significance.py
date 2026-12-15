"""Významnosť a neistoty periódy.

- permutačný test (Fisherova randomizácia, ako Peranso): jasnosti sa náhodne poprehadzujú
  medzi časmi, pre každú permutáciu sa spočíta periodogram.
    FAP1 = podiel permutácií, kde NIEKTORÁ frekvencia v rozsahu dosiahne štatistiku testovaného píku,
    FAP2 = podiel permutácií, kde to dosiahne štatistika PRI TEJ ISTEJ frekvencii,
  1σ = sqrt(p(1−p)/n).
- bootstrap chyba frekvencie: náhodný výber bodov s opakovaním, nové spresnenie maxima.
"""
from __future__ import annotations

from ..i18n import tr as _tr

import numpy as np

from . import methods as M
from . import parallel
from .period import frequency_grid, baseline


def _perm_batch(method, tr, y, e, kind, nterms, nbins, freq, f0, s0, sgn, seeds):
    """Dávka permutácií (beží v pracovnom procese). Vracia (hit1, hit2, n)."""
    h1 = h2 = 0
    for sd in seeds:
        o = np.random.default_rng(sd).permutation(len(y))
        yp = y[o]; ep = None if e is None else e[o]
        fn = M.stat_function(method, tr, yp, ep, kind, nterms, nbins)
        if method == "gls":
            # rýchla metóda Press & Rybicki (O(N log N)) na pravidelnej mriežke; presná pri f0 nižšie
            from astropy.timeseries import LombScargle
            st = sgn * LombScargle(tr, yp, ep, fit_mean=True, center_data=True).power(freq, method="fast")
        else:
            st = sgn * fn(freq)
        h1 += int(np.max(st) >= s0)
        h2 += int(sgn * float(fn(np.array([f0]))[0]) >= s0)
    return h1, h2, len(seeds)


def _boot_batch(method, tr, y, e, kind, nterms, nbins, ff, sgn, seeds):
    out = []
    for sd in seeds:
        idx = np.random.default_rng(sd).integers(0, len(y), len(y))
        idx.sort()
        fn = M.stat_function(method, tr[idx], y[idx], None if e is None else e[idx], kind, nterms, nbins)
        s = sgn * fn(ff)
        k = int(np.argmax(s))
        if 0 < k < len(ff) - 1:          # jemné spresnenie parabolou
            den = s[k - 1] - 2 * s[k] + s[k + 1]
            fk = ff[k] + (0.5 * (ff[1] - ff[0]) * (s[k - 1] - s[k + 1]) / den if den < 0 else 0)
        else:
            fk = ff[k]
        out.append(fk)
    return out


def _batches(n, seed, nb):
    seeds = np.random.SeedSequence(seed).generate_state(n).tolist()
    return [seeds[a:b] for a, b in parallel.split(n, nb)]


PERM_BUDGET = 5e10        # n_perm · n_freq · N (≈ pár minút na 4 jadrách)


def permutation_fap(method, t, y, e, f0, fmin, fmax, oversample=5.0, n_perm=200, kind="mag",
                    nterms=2, nbins=10, seed=1, cb=None):
    name, better, uses_err, _ = M.METHODS[method]
    tr = np.asarray(t, float) - np.floor(np.min(t)); y = np.asarray(y, float)
    e = None if (e is None or not uses_err) else np.asarray(e, float)
    if method == "clean":
        raise ValueError(_tr("e_perm_clean"))
    # rozpočet: veľké rady (napr. viac sektorov TESS cez roky) by počítali hodiny
    note = ""
    T = baseline(tr); N = len(tr)
    nf = int((fmax - fmin) * oversample * T) + 1
    cost_f = 0.02 if method == "gls" else 1.0        # GLS cez NFFT je ~50× lacnejšie
    if n_perm * nf * N * cost_f > PERM_BUDGET:
        n_new = int(max(20, PERM_BUDGET // max(nf * N * cost_f, 1)))
        if n_new < n_perm:
            note += f"n {n_perm} → {n_new}. "; n_perm = n_new
        while n_perm * nf * N * cost_f > PERM_BUDGET and oversample > 1.0:
            oversample = max(1.0, oversample / 2); nf = int((fmax - fmin) * oversample * T) + 1
            note += f"oversample → {oversample:g}. "
        if n_perm * nf * N * cost_f > PERM_BUDGET:
            raise ValueError(_tr("e_perm_big", N=N, nf=nf))
    freq = frequency_grid(tr, fmin, fmax, oversample)
    sgn = 1.0 if better == "max" else -1.0
    fn0 = M.stat_function(method, tr, y, e, kind, nterms, nbins)
    s0 = sgn * float(fn0(np.array([f0]))[0])
    if method == "bgls":
        raise ValueError(_tr("e_perm_bgls"))
    nb = max(1, min(n_perm, parallel.workers() * 4))
    res = parallel.pmap(_perm_batch, [(method, tr, y, e, kind, nterms, nbins, freq, f0, s0, sgn, sd)
                                      for sd in _batches(n_perm, seed, nb)], cb)
    hit1 = sum(r[0] for r in res); hit2 = sum(r[1] for r in res); n_perm = sum(r[2] for r in res)
    p1, p2 = hit1 / n_perm, hit2 / n_perm
    s1 = np.sqrt(max(p1 * (1 - p1), 1.0 / n_perm) / n_perm)
    s2 = np.sqrt(max(p2 * (1 - p2), 1.0 / n_perm) / n_perm)
    return {"FAP1": p1, "FAP1_err": s1, "FAP2": p2, "FAP2_err": s2, "n": n_perm,
            "limit": 1.0 / n_perm, "note": note.strip()}


def bootstrap_frequency(method, t, y, e, f0, n_boot=200, kind="mag", nterms=2, nbins=10,
                        seed=2, cb=None):
    """Bootstrap 1σ chyba frekvencie: pre každý výber sa nájde maximum v okolí f0 ± 2/T."""
    name, better, uses_err, _ = M.METHODS[method]
    if method in ("clean", "bgls"):
        method, better, uses_err = "gls", "max", True
    tr = np.asarray(t, float) - np.floor(np.min(t)); y = np.asarray(y, float)
    e = None if (e is None or not uses_err) else np.asarray(e, float)
    T = baseline(tr)
    ff = np.linspace(f0 - 2.0 / T, f0 + 2.0 / T, 161)
    ff = ff[ff > 0]
    sgn = 1.0 if better == "max" else -1.0
    nb = max(1, min(n_boot, parallel.workers() * 4))
    res = parallel.pmap(_boot_batch, [(method, tr, y, e, kind, nterms, nbins, ff, sgn, sd)
                                      for sd in _batches(n_boot, seed, nb)], cb)
    out = [f for r in res for f in r]
    out = np.array(out)
    return {"sigma_f": float(np.std(out, ddof=1)), "mean_f": float(np.mean(out)), "n": len(out),
            "sigma_p": float(np.std(1 / out, ddof=1))}
