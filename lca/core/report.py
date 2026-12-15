"""Report hviezdy jedným klikom: samostatný HTML súbor (grafy vložené ako PNG) so všetkým, čo
projekt o hviezde zistil – katalóg, dáta, perióda, model zákrytov, O−C a jeho model, zdroje.
Svetlý štýl na tlač a do článku; otvorí sa v prehliadači, tlač do PDF z prehliadača."""
from __future__ import annotations

import base64
import datetime as _dt
import html
import io as _io

import numpy as np

from . import oc

CSS = """body{font-family:Segoe UI,Helvetica,Arial,sans-serif;max-width:980px;margin:24px auto;color:#1d2530;line-height:1.45}
h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 8px;border-bottom:1px solid #d8dee6;padding-bottom:4px}
.sub{color:#5b6775;font-size:13px}table{border-collapse:collapse;font-size:13px;margin:6px 0}
td,th{border:1px solid #d8dee6;padding:3px 8px;text-align:left}th{background:#f2f5f8}
td.n{text-align:right;font-variant-numeric:tabular-nums}img{max-width:100%;border:1px solid #e3e8ee;margin:6px 0}
.kpi{display:inline-block;margin:6px 16px 6px 0;padding:8px 12px;background:#f2f5f8;border-radius:8px}
.kpi b{display:block;font-size:18px}.note{color:#5b6775;font-size:12px}pre{font-size:12px;background:#f7f9fb;padding:8px}
@media print{body{margin:0}h2{page-break-after:avoid}img{page-break-inside:avoid}}"""


def _png(fig) -> str:
    buf = _io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    import matplotlib.pyplot as plt
    plt.close(fig)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def _fmt(v, e=None, nd=6):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "–"
    if v != 0 and abs(v) < 1e-3:
        return f"{v:.3e}" + (f" ± {e:.2e}" if e is not None and np.isfinite(e) and e > 0 else "")
    if e is None or not np.isfinite(e) or e <= 0:
        return f"{v:.{nd}f}"
    d = max(0, min(10, int(-np.floor(np.log10(e))) + 1))
    return f"{v:.{d}f} ± {e:.{d}f}"


def _table(rows, head=None):
    h = "<table>"
    if head:
        h += "<tr>" + "".join(f"<th>{html.escape(str(x))}</th>" for x in head) + "</tr>"
    for r in rows:
        h += "<tr>" + "".join(
            f"<td class='n'>{html.escape(str(x))}</td>" if isinstance(x, (int, float, np.floating)) or
            (isinstance(x, str) and x[:1] in "+-0123456789" and x[1:2] in "0123456789. ") else
            f"<td>{html.escape(str(x))}</td>" for x in r) + "</tr>"
    return h + "</table>"


def build(project, eb_fit=None, oc_state=None, ts_label="", tr=lambda k, **kw: k, version="") -> str:
    """HTML reportu. oc_state = dict(mins, T0, P, ph, fit, m12) z karty O−C (alebo None)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    st = project.star; an = project.analysis
    name = st.name or tr("rep_unnamed")
    t, y, e, idx = project.combined(only_active=True)
    kind = project.value_kind()
    mag = kind == "mag"
    P = None; T0 = None
    if eb_fit is not None:
        P, T0 = eb_fit.period, eb_fit.t0
    elif an.period:
        P, T0 = an.period, an.t0
    out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(name)} – LCs_analysis</title>"
           f"<style>{CSS}</style></head><body>"]
    out.append(f"<h1>{html.escape(name)}</h1><div class='sub'>{tr('rep_made')} LCs_analysis {html.escape(version)} · "
               f"{_dt.datetime.now().strftime('%Y-%m-%d %H:%M')} · {tr('rep_ts')}: {html.escape(ts_label or '?')}</div>")
    # --- KPI
    k = []
    if P:
        k.append((tr("rep_period"), f"{P:.7f} d"))
    if st.var_type:
        k.append((tr("rep_type"), st.var_type))
    if len(t):
        k.append((tr("rep_points"), f"{len(t)}"))
        k.append((tr("rep_span"), f"{np.ptp(t):.1f} d"))
    if oc_state and oc_state.get("mins"):
        k.append((tr("rep_minima"), f"{sum(m.use for m in oc_state['mins'])}"))
    out.append("".join(f"<div class='kpi'>{html.escape(a)}<b>{html.escape(b)}</b></div>" for a, b in k))
    # --- hviezda
    rows = []
    if st.ra_deg is not None:
        rows.append(("RA / Dec [deg]", f"{st.ra_deg:.6f} / {st.dec_deg:+.6f}"))
    if st.catalog_period:
        rows.append((tr("rep_cat_p"), f"{st.catalog_period}"))
    if st.catalog_epoch:
        rows.append((tr("rep_cat_t0"), f"{st.catalog_epoch}"))
    for key in ("vsx", "simbad", "gaia", "tic"):
        v = (st.info or {}).get(key)
        if isinstance(v, dict) and "_error" not in v:
            short = ", ".join(f"{a}={b}" for a, b in list(v.items())[:6] if b not in (None, ""))
            rows.append((key.upper(), short[:160]))
    if rows:
        out.append(f"<h2>{tr('rep_star')}</h2>" + _table(rows))
    # --- dáta
    rows = []
    for d in project.datasets:
        m = d.active if d.active is not None else np.ones(d.n, bool)
        tt = d.t_eff[m]
        rows.append((d.name, d.source or "", d.band or "", d.observer or "", d.time_system, int(m.sum()),
                     f"{tt.min():.4f}" if len(tt) else "", f"{tt.max():.4f}" if len(tt) else "",
                     "✓" if d.include else "–"))
    if rows:
        out.append(f"<h2>{tr('rep_data')}</h2>" + _table(rows, [tr("rep_set"), tr("rep_source"), tr("rep_band"),
                                                              tr("rep_observer"), tr("rep_ts"), "N", "t₁", "t₂", tr("rep_used")]))
    if len(t):
        fig, ax = plt.subplots(figsize=(9.5, 2.8))
        for j in np.unique(idx):
            s = idx == j
            ax.plot(t[s], y[s], ".", ms=1.5, label=project.datasets[j].name)
        if mag:
            ax.invert_yaxis()
        ax.set_xlabel(f"{tr('rep_time')} [{ts_label}]"); ax.set_ylabel(tr("rep_mag") if mag else tr("rep_flux"))
        if len(np.unique(idx)) <= 8:
            ax.legend(fontsize=7, markerscale=6, loc="best")
        out.append(f"<img src='{_png(fig)}'>")
    # --- perióda a fázový diagram
    if P and len(t):
        out.append(f"<h2>{tr('rep_phase')}</h2>")
        rows = [(tr("rep_period"), f"{P:.8f} d"), ("T0", f"{T0:.6f}")]
        if an.method:
            rows.append((tr("rep_method"), an.method))
        out.append(_table(rows))
        ph = ((t - T0) / P + 0.25) % 1.0 - 0.25
        fig, ax = plt.subplots(figsize=(9.5, 3.4))
        ax.plot(ph, y, ".", ms=1.5, color="#3b7dd8", alpha=0.6)
        if eb_fit is not None:
            xx = np.linspace(-0.25, 0.75, 1500)
            ax.plot(xx, eb_fit.model(T0 + xx * P), "-", color="#c0392b", lw=1.4, label=tr("rep_model"))
            ax.legend(fontsize=8)
        if mag:
            ax.invert_yaxis()
        ax.set_xlabel(tr("rep_phasex")); ax.set_ylabel(tr("rep_mag") if mag else tr("rep_flux"))
        out.append(f"<img src='{_png(fig)}'>")
    if eb_fit is not None:
        s = eb_fit.summary()
        rows = [("P [d]", _fmt(s["P"], s["sP"], 8)), ("T0", _fmt(s["T0"], s["sT0"], 6)),
                ("φII", _fmt(s["phII"], s["sphII"], 5)), ("e·cos ω ≈", f"{s['ecosw']:.5f}"),
                ("A1 / A2", f"{s['A1']:.4f} / {s['A2']:.4f}"),
                (tr("rep_dur"), f"{s['dur1_h']:.2f} / {s['dur2_h']:.2f} h"),
                ("rms", f"{s['rms']:.5f}"), ("N / BIC", f"{s['n']} / {s['bic']:.1f}")]
        out.append(f"<h3>{tr('rep_eb')}</h3>" + _table(rows))
    # --- O−C
    if oc_state and oc_state.get("mins") and oc_state.get("P", 0) > 0:
        mins = oc_state["mins"]; T0o, Po, pho = oc_state["T0"], oc_state["P"], oc_state.get("ph", 0.5)
        n, E, dd = oc.oc_values(mins, T0o, Po, pho)
        out.append(f"<h2>O−C</h2><div class='note'>{tr('rep_oc_eph')}: T0 = {T0o:.6f}, P = {Po:.8f} d</div>")
        fig, ax = plt.subplots(figsize=(9.5, 3.4))
        use = np.array([m.use for m in mins]); s_ = np.array([m.kind == "s" for m in mins])
        sig = np.array([m.sigma for m in mins])
        for mask, col, lab in ((use & ~s_, "#1f77b4", "p"), (use & s_, "#e67e22", "s"), (~use, "#aaaaaa", tr("rep_excl"))):
            if mask.any():
                ax.errorbar(E[mask], dd[mask] * 1440, yerr=np.where(sig[mask] > 0, sig[mask] * 1440, 0), fmt="o",
                            ms=3, color=col, lw=0.8, label=lab)
        fit = oc_state.get("fit")
        if fit is not None:
            lo, hi = float(E.min()) - 1, float(E.max()) + 1
            for ks, col in ((False, "#2c3e50"), (True, "#d35400")):
                if ks and not s_.any():
                    continue
                x, yy = oc.model_curve(fit, T0o, Po, lo, hi, ks)
                ax.plot(x, yy * 1440, "-", color=col, lw=1.2)
        ax.axhline(0, color="#999", lw=0.6)
        ax.set_xlabel(tr("rep_epoch")); ax.set_ylabel("O − C [min]"); ax.legend(fontsize=8)
        out.append(f"<img src='{_png(fig)}'>")
        if fit is not None:
            try:
                d = fit.derived(oc_state.get("m12", 2.0))
                errs = {}
                try:
                    errs = oc.derived_errors(fit, oc_state.get("m12", 2.0))
                except Exception:  # noqa: BLE001
                    pass
                rows = [(k_, _fmt(float(v), errs.get(k_) if isinstance(errs, dict) else None, 6))
                        for k_, v in d.items() if np.isscalar(v) and np.isfinite(v)]
                mname = " + ".join(["lin"] + [n for n, f_ in (("quad", fit.model.quad), ("LTTE", fit.model.ltte),
                                                              ("apsid.", fit.model.apsidal)) if f_])
                out.append(f"<h3>{tr('rep_oc_model')}: {html.escape(mname)}</h3>"
                           + _table(rows) + f"<div class='note'>rms = {fit.rms * 1440:.2f} min, χ²ᵣ = {fit.chi2_red:.2f}, "
                           f"N = {fit.n}, BIC = {fit.bic:.1f}</div>")
            except Exception:  # noqa: BLE001
                pass
        rows = [(f"{m.time:.6f}", f"{m.sigma * 1440:.2f}" if m.sigma > 0 else "–", m.kind, f"{E[i]:.1f}",
                 f"{dd[i] * 1440:+.2f}", m.source, "✓" if m.use else "–") for i, m in enumerate(mins)]
        out.append(f"<details><summary>{tr('rep_min_table')} ({len(rows)})</summary>"
                   + _table(rows, ["T min", "σ [min]", "p/s", "E", "O−C [min]", tr("rep_source"), tr("rep_used")])
                   + "</details>")
    # --- história úprav
    hist = [(d.name, "; ".join(d.history[-6:])) for d in project.datasets if d.history]
    if hist:
        out.append(f"<h2>{tr('rep_history')}</h2>" + _table(hist))
    out.append(f"<p class='note'>{tr('rep_foot')}</p></body></html>")
    return "\n".join(out)
