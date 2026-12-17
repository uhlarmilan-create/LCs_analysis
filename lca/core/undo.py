"""História úprav projektu: Späť / Znova, časová os a porovnanie pred/po.

Každý krok je snímka stavu sád (polia + nastavenia) a zoznamu miním O−C. Polia, ktoré sa medzi
krokmi nezmenili, sa zdieľajú (len na čítanie), takže aj dlhé rady (Kepler, TESS 2 min) zaberú
v pamäti len to, čo sa naozaj zmenilo. Uchováva sa najviac LIMIT krokov a BUDGET_MB megabajtov.
"""
from __future__ import annotations

import copy
import time
from dataclasses import dataclass, field

import numpy as np

from .model import Dataset

ARRAYS = ("t", "y", "e", "active", "t_raw", "y_raw", "e_raw")
SCALARS = ("name", "time_system", "value_kind", "band", "observer", "source", "color", "include",
           "time_offset", "value_offset", "exposure_s")
LIMIT = 40
BUDGET_MB = 400.0


@dataclass
class Step:
    label: str
    sets: list                      # [dict] – polia (len na čítanie) + skaláry + história
    minima: list                    # [dict] (MinTime.as_dict)
    period: float | None = None
    t0: float | None = None
    when: float = field(default_factory=time.time)

    def n_active(self):
        return sum(int(s["active"].sum()) for s in self.sets if s["include"])

    def nbytes(self, seen):
        n = 0
        for s in self.sets:
            for k in ARRAYS:
                a = s[k]
                if a is not None and id(a) not in seen:
                    seen.add(id(a)); n += a.nbytes
        return n


def _frozen(a, prev):
    """Kópia poľa len na čítanie; ak sa rovná poľu z predchádzajúcej snímky, použije sa to isté."""
    if a is None:
        return None
    if prev is not None and prev.shape == a.shape and prev.dtype == a.dtype and np.array_equal(prev, a):
        return prev
    c = np.array(a, copy=True); c.flags.writeable = False
    return c


def snapshot(project, minima, label="", period=None, t0=None, prev: Step | None = None) -> Step:
    by_name = {}
    if prev is not None:
        for s in prev.sets:
            by_name.setdefault(s["name"], s)
    sets = []
    for d in project.datasets:
        p = by_name.get(d.name)
        s = {k: getattr(d, k) for k in SCALARS}
        for k in ARRAYS:
            s[k] = _frozen(getattr(d, k), None if p is None else p.get(k))
        s["history"] = list(d.history)
        sets.append(s)
    return Step(label, sets, copy.deepcopy(list(minima or [])), period, t0)


def restore(step: Step) -> list:
    """Nové objekty Dataset zo snímky (polia sa kopírujú – úpravy ich menia na mieste)."""
    out = []
    for s in step.sets:
        kw = {k: s[k] for k in SCALARS}
        d = Dataset(t=np.array(s["t"]), y=np.array(s["y"]), e=None if s["e"] is None else np.array(s["e"]),
                    active=np.array(s["active"]), t_raw=np.array(s["t_raw"]), y_raw=np.array(s["y_raw"]),
                    e_raw=None if s["e_raw"] is None else np.array(s["e_raw"]), **kw)
        d.history = list(s["history"])
        out.append(d)
    return out


def _same(a: Step, b: Step) -> bool:
    if len(a.sets) != len(b.sets) or a.minima != b.minima:
        return False
    for x, y in zip(a.sets, b.sets):
        for k in SCALARS:
            if x[k] != y[k]:
                return False
        for k in ARRAYS:
            if x[k] is not y[k]:
                if x[k] is None or y[k] is None or x[k].shape != y[k].shape or not np.array_equal(x[k], y[k]):
                    return False
    return True


def describe(prev: Step | None, cur: Step, tr=lambda k, **kw: k) -> str:
    """Krátky popis zmeny medzi dvoma snímkami (z histórie sád, pridaných/odobraných sád, miním)."""
    if prev is None:
        return tr("un_start")
    parts = []
    old = {s["name"]: s for s in prev.sets}
    new = {s["name"]: s for s in cur.sets}
    for n in new:
        if n not in old:
            parts.append("+ " + n)
    for n in old:
        if n not in new:
            parts.append("− " + n)
    for n, s in new.items():
        o = old.get(n)
        if o is None:
            continue
        h = s["history"][len(o["history"]):] if s["history"][:len(o["history"])] == o["history"] else s["history"][-1:]
        if h:
            parts.append(f"{n}: {h[-1]}" + (f" (+{len(h) - 1})" if len(h) > 1 else ""))
        elif o["include"] != s["include"]:
            parts.append(f"{n}: " + tr("un_incl" if s["include"] else "un_excl"))
        elif int(o["active"].sum()) != int(s["active"].sum()):
            parts.append(f"{n}: {int(s['active'].sum())}/{len(s['active'])}")
    if prev.minima != cur.minima:
        parts.append(tr("un_minima", n=len(cur.minima), u=sum(1 for m in cur.minima if m.get("use", True))))
    return "; ".join(parts[:3]) + (" …" if len(parts) > 3 else "") if parts else tr("un_edit")


class History:
    def __init__(self, limit=LIMIT, budget_mb=BUDGET_MB, tr=lambda k, **kw: k):
        self.limit, self.budget = limit, budget_mb * 1e6
        self.tr = tr
        self.steps: list[Step] = []
        self.pos = -1

    # --------------------------------------------------------------- stav
    @property
    def current(self):
        return self.steps[self.pos] if 0 <= self.pos < len(self.steps) else None

    def can_undo(self):
        return self.pos > 0

    def can_redo(self):
        return 0 <= self.pos < len(self.steps) - 1

    def nbytes(self):
        seen = set()
        return sum(s.nbytes(seen) for s in self.steps)

    # --------------------------------------------------------------- zmeny
    def reset(self, project, minima=None, period=None, t0=None):
        self.steps = [snapshot(project, minima, "", period, t0)]
        self.steps[0].label = self.tr("un_start")
        self.pos = 0

    def push(self, project, minima=None, period=None, t0=None, label=None) -> bool:
        """Zapíše nový krok (ak sa stav zmenil). Kroky „Znova“ za aktuálnou pozíciou sa zahodia."""
        cur = self.current
        st = snapshot(project, minima, "", period, t0, prev=cur)
        if cur is not None and _same(cur, st):
            cur.period, cur.t0 = period, t0
            return False
        st.label = label or describe(cur, st, self.tr)
        del self.steps[self.pos + 1:]
        self.steps.append(st); self.pos = len(self.steps) - 1
        self._trim()
        return True

    def _trim(self):
        while len(self.steps) > self.limit or (len(self.steps) > 2 and self.nbytes() > self.budget):
            self.steps.pop(0); self.pos -= 1

    def undo(self):
        if self.can_undo():
            self.pos -= 1
            return self.current
        return None

    def redo(self):
        if self.can_redo():
            self.pos += 1
            return self.current
        return None

    def goto(self, i):
        if 0 <= i < len(self.steps):
            self.pos = i
            return self.current
        return None


def compare(a: Step, b: Step) -> list:
    """Porovnanie dvoch snímok po sadách: [(meno, n_a, n_b, σ_a, σ_b, posun)] – σ = rozptyl bod-k-bodu
    (robustný, MAD rozdielov / √2), posun = medián rozdielu jasnosti v rovnakých bodoch."""
    out = []
    old = {s["name"]: s for s in a.sets}
    for s in b.sets:
        o = old.get(s["name"])

        def p2p(x):
            if x is None or not x["include"]:
                return np.nan
            y = (x["y"] + x["value_offset"])[x["active"]]
            if len(y) < 5:
                return np.nan
            dy = np.diff(y)
            return float(1.4826 * np.median(np.abs(dy - np.median(dy))) / np.sqrt(2))
        shift = np.nan
        if o is not None and len(o["y"]) == len(s["y"]):
            m = o["active"] & s["active"]
            if m.any():
                shift = float(np.median((s["y"] + s["value_offset"])[m] - (o["y"] + o["value_offset"])[m]))
        out.append((s["name"], int(o["active"].sum()) if o is not None else 0, int(s["active"].sum()),
                    p2p(o), p2p(s), shift))
    for n, o in old.items():
        if n not in {s["name"] for s in b.sets}:
            out.append((n, int(o["active"].sum()), 0, np.nan, np.nan, np.nan))
    return out
