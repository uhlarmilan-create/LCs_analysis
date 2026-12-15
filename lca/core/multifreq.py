"""Viacfrekvenčná analýza (prewhitening) v štýle Period04.

Model:  y(t) = c + Σ_i Σ_{h=1..H_i} [a_ih sin(2π h f_i τ) + b_ih cos(2π h f_i τ)],  τ = t − t_ref
- lineárny fit pri pevných frekvenciách (váhy 1/σ²),
- nelineárny fit všetkých frekvencií naraz (scipy least_squares), chyby z kovariančnej matice
  škálovanej reziduálnym χ²,
- analytické chyby Montgomery & O'Donoghue (1999),
- SNR podľa Breger a kol. (1993): amplitúda / priemerná amplitúda reziduálneho DFT v okolí,
- rozpoznanie kombinačných frekvencií n·f_i + m·f_j.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np
from scipy.optimize import least_squares
from .period import cov_from_jac


@dataclass
class Term:
    frequency: float
    n_harm: int = 1
    sigma_f: Optional[float] = None
    amplitudes: list = field(default_factory=list)   # polamplitúdy harmonických
    phases: list = field(default_factory=list)       # fázy (0..1) harmonických, sin konvencia
    sigma_amp: Optional[float] = None
    snr: Optional[float] = None
    note: str = ""
    fixed: bool = False

    @property
    def period(self):
        return 1.0 / self.frequency


@dataclass
class FitResult:
    terms: list
    offset: float
    t_ref: float
    rms: float
    n: int
    baseline: float
    residuals: np.ndarray
    bic: float
    chi2_red: Optional[float] = None

    def model(self, t, exclude: Optional[int] = None):
        tau = np.asarray(t, float) - self.t_ref
        m = np.full(len(tau), self.offset)
        for i, tm in enumerate(self.terms):
            if i == exclude:
                continue
            for h, (A, ph) in enumerate(zip(tm.amplitudes, tm.phases), start=1):
                m += A * np.sin(2 * np.pi * (h * tm.frequency * tau + ph))
        return m


def _design(tau, freqs, harms):
    """Stĺpce [1, sin(2πhf τ), cos(2πhf τ) …]. Vyššie harmonické rekurziou z^h (z = e^{i2πfτ}) –
    jedno komplexné exp na frekvenciu namiesto 2H trigonometrických funkcií."""
    n = len(tau)
    X = np.empty((n, 1 + 2 * int(sum(harms))))
    X[:, 0] = 1.0
    j = 1
    for f, H in zip(freqs, harms):
        z = np.exp(2j * np.pi * f * tau)
        p = z.copy()
        for h in range(1, H + 1):
            if h > 1:
                p *= z
                if h % 16 == 0:              # proti hromadeniu zaokrúhlenia
                    p = np.exp(2j * np.pi * h * f * tau)
            X[:, j] = p.imag; X[:, j + 1] = p.real
            j += 2
    return X


def _linear(tau, y, w, freqs, harms):
    X = _design(tau, freqs, harms)
    if w is not None:
        c, *_ = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)
    else:
        c, *_ = np.linalg.lstsq(X, y, rcond=None)
    return c, X @ c


def fit(t, y, e=None, freqs=(), harms=None, nonlinear=True, fixed=None):
    """Fit všetkých frekvencií naraz. fixed[i] = True drží frekvenciu i pevnú."""
    t = np.asarray(t, float); y = np.asarray(y, float)
    freqs = list(map(float, freqs)); harms = list(harms or [1] * len(freqs))
    fixed = list(fixed or [False] * len(freqs))
    t_ref = float(np.round(np.mean(t), 1)); tau = t - t_ref
    w = None if e is None else 1.0 / np.asarray(e, float)
    c, _ = _linear(tau, y, w, freqs, harms)
    free = [i for i in range(len(freqs)) if not fixed[i]]
    cov_f = {}
    if nonlinear and freqs and free:
        def unpack(p):
            ff = list(freqs)
            for k, i in enumerate(free):
                ff[i] = p[k]
            return ff, p[len(free):]

        def resid(p):
            ff, cc = unpack(p)
            r = _design(tau, ff, harms) @ cc - y
            return r * w if w is not None else r
        # analytický Jacobián: ∂/∂f [a·sin φ_h + b·cos φ_h] = 2πhτ (a·cos φ_h − b·sin φ_h); ∂/∂c = X.
        # Numerický by potreboval (počet parametrov) vyhodnotení matice na krok – pri Kepleri
        # (6·10⁴ bodov × 100 harmonických) minúty na jeden kandidát.
        col0 = np.cumsum([1] + [2 * H for H in harms])[:-1]

        def jac(p):
            ff, cc = unpack(p)
            X = _design(tau, ff, harms)
            J = np.empty((len(tau), len(free) + X.shape[1]))
            for k, i in enumerate(free):
                j0 = col0[i]; d = np.zeros(len(tau))
                for h in range(1, harms[i] + 1):
                    js, jc = j0 + 2 * (h - 1), j0 + 2 * (h - 1) + 1
                    d += h * (cc[js] * X[:, jc] - cc[jc] * X[:, js])
                J[:, k] = 2 * np.pi * tau * d
            J[:, len(free):] = X
            return J * w[:, None] if w is not None else J
        p0 = np.concatenate([[freqs[i] for i in free], c])
        sol = least_squares(resid, p0, jac=jac, method="lm", x_scale="jac", max_nfev=200 * len(p0))
        ff, cc = unpack(sol.x)
        T = t.max() - t.min()
        # prijmi len ak sa frekvencie nepohli o viac ako 1/T (inak ostáva lineárne riešenie)
        if all(abs(ff[i] - freqs[i]) < 1.0 / T for i in free):
            freqs, c = ff, cc
            J = sol.jac
            dof = max(len(y) - len(sol.x), 1)
            s2 = np.sum(sol.fun ** 2) / dof
            try:
                cov = cov_from_jac(J, s2)
                for k, i in enumerate(free):
                    cov_f[i] = float(np.sqrt(cov[k, k]))
            except np.linalg.LinAlgError:
                pass
    model = _design(tau, freqs, harms) @ c
    res = y - model
    n = len(y); npar = len(c) + len(free)
    rms = float(np.sqrt(np.mean(res ** 2)))
    bic = float(n * np.log(np.sum(res ** 2) / n) + npar * np.log(n))
    chi2r = None if e is None else float(np.sum((res / e) ** 2) / max(n - npar, 1))
    T = float(t.max() - t.min())
    terms = []
    k = 1
    sig_a = float(np.sqrt(2.0 / n) * np.std(res, ddof=1))   # M&O'D 1999
    for i, (f, H) in enumerate(zip(freqs, harms)):
        amps, phs = [], []
        for h in range(H):
            a, b = c[k], c[k + 1]; k += 2
            amps.append(float(np.hypot(a, b)))
            phs.append(float(np.mod(np.arctan2(b, a) / (2 * np.pi), 1.0)))
        A1 = amps[0] if amps else 0.0
        sf_mo = float(np.sqrt(6.0 / n) * np.std(res, ddof=1) / (np.pi * T * A1)) if A1 > 0 and T > 0 else None
        terms.append(Term(frequency=float(f), n_harm=H, amplitudes=amps, phases=phs,
                          sigma_f=cov_f.get(i, sf_mo), sigma_amp=sig_a, fixed=fixed[i]))
    fr = FitResult(terms=terms, offset=float(c[0]), t_ref=t_ref, rms=rms, n=n, baseline=T,
                   residuals=res, bic=bic, chi2_red=chi2r)
    return fr


def residual_amplitude_spectrum(t, res, fmax, oversample=5.0, fmin=0.0):
    """Amplitúdové spektrum reziduí. Pre veľké dáta rýchla metóda Press & Rybicki (1989) cez
    astropy (A = √(4·P_psd/N), zhoda s DFT ~1 %); inak presná DFT."""
    from .methods import dft_amplitude
    from .period import frequency_grid
    tau = t - np.floor(t.min())
    f = frequency_grid(tau, max(fmin, 1e-6), fmax, oversample)
    r = np.asarray(res, float) - np.mean(res)
    if len(f) * len(tau) > 2e8:
        from astropy.timeseries import LombScargle
        p = LombScargle(tau, r, fit_mean=False, center_data=True, normalization="psd").power(f, method="fast")
        return f, np.sqrt(np.maximum(4.0 * p / len(tau), 0.0))
    return f, dft_amplitude(tau, r, f)


def snr(term_amp, f0, freq, amp_res, box=None, T=None):
    """SNR = A / priemerná amplitúda reziduálneho spektra v okne ±box okolo f0 (Breger 1993: box 1–2 c/d)."""
    if box is None:
        box = 1.0 if T is None else max(1.0, 20.0 / T)
    m = np.abs(freq - f0) <= box
    if m.sum() < 5:
        return None
    noise = np.mean(amp_res[m])
    return float(term_amp / noise) if noise > 0 else None


def combination_label(f, base, T, nmax=3, nharm=60, numbers=None):
    """Popis typu 'f1+f2', '2f1', '32f1'. numbers – čísla základných frekvencií v tabuľke
    (inak 1, 2, …); popis tak odkazuje na riadky tabuľky, nie na poradie nezávislých frekvencií.
    Harmonické n·f_i (aj vysoké n) s tesnou toleranciou 0.2/T (chyba rastie s n),
    kombinácie n·f_i ± m·f_j (|n|,|m| <= nmax) s toleranciou 0.5/T."""
    tol_h = 0.2 / T
    tol_c = 0.5 / T
    num = list(numbers) if numbers is not None else list(range(1, len(base) + 1))
    best_h = None
    for i, fi in enumerate(base):
        if fi <= 0:
            continue
        n = int(round(f / fi))
        if 2 <= n <= nharm:
            d = abs(f - n * fi)
            if d < max(tol_h, 1e-12) and (best_h is None or d < best_h[0]):
                best_h = (d, f"{n}f{num[i]}")
    if best_h:
        return best_h[1]
    best = None
    for i, fi in enumerate(base):
        for n in range(-nmax, nmax + 1):
            if n == 0:
                continue
            for j, fj in enumerate(base):
                if j <= i:
                    continue
                for m in range(-nmax, nmax + 1):
                    if m == 0:
                        continue
                    d = abs(f - (n * fi + m * fj))
                    if d < tol_c:
                        lab = (f"{n}" if abs(n) != 1 else ("-" if n < 0 else "")) + f"f{num[i]}" + \
                              ("+" if m > 0 else "-") + (f"{abs(m)}" if abs(m) != 1 else "") + f"f{num[j]}"
                        key = (abs(n) + abs(m), d)
                        if best is None or key < best[0]:
                            best = (key, lab)
    return best[1] if best else ""


def next_frequency(t, res, e, fmin, fmax, oversample=10.0, method="gls", exclude=()):
    """Najsilnejšia frekvencia v rezíduách (GLS alebo DFT). exclude – už nájdené frekvencie: pík bližšie
    než 1.5/T (Loumos & Deeming 1978) sa preskočí – dve nerozlíšené frekvencie dávajú degenerovaný fit
    s obrovskými opačnými amplitúdami (SX Phe: 2 × 0.179 c/d, ±1.8 mag)."""
    from . import methods
    r = methods.run(method, t, res, e, fmin, fmax, oversample, n_peaks=20)
    T = float(np.ptp(t)) or 1.0
    ex = [abs(x) for x in exclude]
    ok = [pk.frequency for pk in (r.peaks or []) if all(abs(pk.frequency - x) >= 1.5 / T for x in ex)]
    r.candidates = ok
    if ok:
        return ok[0], r
    if not ex:
        return r.best_frequency, r
    return float("nan"), r


def prewhiten(t, y, e, fmin, fmax, n_max=10, snr_stop=4.0, oversample=10.0, harms=1, cb=None,
              start=(), start_harms=None):
    """Iteratívny prewhitening: nájdi najsilnejší pík v rezíduách, pridaj, refituj všetko naraz.
    Končí po n_max nových frekvenciách alebo keď SNR novej frekvencie < snr_stop."""
    freqs = list(start); H = list(start_harms) if start_harms else [harms] * len(freqs)
    fr = fit(t, y, e, freqs, H) if freqs else None
    for it in range(n_max):
        res = y - (fr.model(t) if fr else np.mean(y))
        fnew, rr = next_frequency(t, res, e, fmin, fmax, oversample, exclude=freqs)
        if not np.isfinite(fnew):
            break
        # Najvyšší pík nemusí mať najvyššie SNR (červený šum na nízkych frekvenciách): skúsi sa až 5
        # najvyšších píkov a berie sa prvý s SNR ≥ prah; koniec až keď ho nemá žiaden (SX Phe: pík 0.46 c/d
        # so SNR 3.3 by inak zastavil hľadanie pred 3f1+f3 = 77.96 c/d so SNR 30).
        trial = None
        cands = getattr(rr, "candidates", None) or [fnew]
        if len(cands) > 1:            # predbežné SNR z reziduálneho spektra – odfiltruje píky červeného šumu
            fs0, a0 = residual_amplitude_spectrum(t, res, fmax, 5.0, fmin)
            box = max(1.0, 20.0 / max(float(np.ptp(t)), 1e-9))

            def est(fc):
                m = np.abs(fs0 - fc) <= box
                return float(np.interp(fc, fs0, a0) / max(np.mean(a0[m]), 1e-300)) if m.sum() >= 5 else 1e9
            good = [fc for fc in cands if est(fc) >= 0.8 * snr_stop]
            cands = good or cands[:1]
        for fc in cands[:5]:
            tr_ = fit(t, y, e, freqs + [fc], H + [harms])
            fs, amp = residual_amplitude_spectrum(t, tr_.residuals, fmax, 5.0, fmin)
            s = snr(tr_.terms[-1].amplitudes[0], tr_.terms[-1].frequency, fs, amp, T=tr_.baseline)
            tr_.terms[-1].snr = s
            if s is None or s >= snr_stop:
                trial = tr_
                break
        if trial is None:
            break
        freqs = [tm.frequency for tm in trial.terms]; H = [tm.n_harm for tm in trial.terms]
        fr = trial
        if cb is not None and cb((it + 1) / n_max) is False:
            break
    if fr is not None:
        annotate(fr, t, fmax, fmin)
    return fr


def annotate(fr, t, fmax, fmin=0.0):
    """Doplní SNR a označenie kombinácií pre všetky členy."""
    fs, amp = residual_amplitude_spectrum(t, fr.residuals, fmax, 5.0, fmin)
    base, nums = [], []
    for i, tm in enumerate(fr.terms):
        tm.snr = snr(tm.amplitudes[0], tm.frequency, fs, amp, T=fr.baseline)
        lab = combination_label(tm.frequency, base, fr.baseline, numbers=nums) if base else ""
        tm.note = lab
        if not lab:
            base.append(tm.frequency); nums.append(i + 1)
    return fr
