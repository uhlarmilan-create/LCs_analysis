"""v0.18: história úprav (Späť/Znova), porovnanie pred/po, zdieľanie polí v snímkach."""
import time

import numpy as np

from lca.core import undo
from lca.core.model import Dataset, Project


def _proj(n=1000):
    t = 2460000 + np.linspace(0, 10, n)
    p = Project()
    p.add(Dataset("A", t, 10 + 0.1 * np.sin(t * 7), np.full(n, 0.01)))
    return p


def test_undo_redo_roundtrip():
    p = _proj(); H = undo.History()
    H.reset(p, [])
    d = p.datasets[0]
    d.active[:100] = False; d.history.append("deaktivované: 100 b.")
    assert H.push(p, [])
    assert "deaktivované" in H.current.label
    d.y = d.y + 0.5; d.history.append("posun")
    H.push(p, [{"time": 1.0, "use": True}])
    assert "O−C" in H.current.label or "un_minima" in H.current.label
    st = H.undo(); p.datasets = undo.restore(st)
    assert p.datasets[0].n_active == 900 and np.allclose(p.datasets[0].y, d.y - 0.5)
    st = H.undo(); p.datasets = undo.restore(st)
    assert p.datasets[0].n_active == 1000
    p.datasets[0].active[:] = False            # úprava obnovenej sady nesmie zmeniť snímku
    assert H.current.sets[0]["active"].all()
    st = H.redo(); st = H.redo()
    assert st.minima == [{"time": 1.0, "use": True}] and not H.can_redo()


def test_no_change_no_step_and_truncate_redo():
    p = _proj(); H = undo.History(); H.reset(p)
    assert not H.push(p)
    p.datasets[0].active[0] = False; H.push(p)
    H.undo(); p.datasets = undo.restore(H.current)
    p.datasets[0].active[5] = False; H.push(p)
    assert len(H.steps) == 2 and not H.can_redo()


def test_arrays_shared_and_budget():
    p = _proj(400_000); H = undo.History(limit=40, budget_mb=40)
    H.reset(p)
    t0 = time.perf_counter()
    for k in range(10):
        p.datasets[0].active[k * 10:(k + 1) * 10] = False
        p.datasets[0].history.append(f"krok {k}")
        H.push(p)
    dt = time.perf_counter() - t0
    s = H.steps
    assert s[-1].sets[0]["t"] is s[1].sets[0]["t"]        # čas sa nemenil → zdieľané pole
    assert s[-1].sets[0]["y_raw"] is s[1].sets[0]["y_raw"]
    assert H.nbytes() < 40e6 and dt < 5.0
    for k in range(10):
        p.datasets[0].y = p.datasets[0].y + 0.001; p.datasets[0].history.append("y"); H.push(p)
    assert H.nbytes() <= 40e6                 # rozpočet pamäte drží
    assert len(H.steps) < 21


def test_compare_before_after():
    p = _proj(); H = undo.History(); H.reset(p)
    rng = np.random.default_rng(1)
    p.datasets[0].y = p.datasets[0].y + rng.normal(0, 0.02, p.datasets[0].n); H.push(p)
    rows = undo.compare(H.steps[0], H.steps[1])
    name, na, nb, sa, sb, sh = rows[0]
    assert name == "A" and na == nb == 1000 and sb > 3 * sa and abs(sh) < 0.005


def test_describe_added_removed_sets():
    p = _proj(); H = undo.History(); H.reset(p)
    p.add(Dataset("B", np.arange(10.0), np.ones(10))); H.push(p)
    assert H.current.label.startswith("+ B")
    del p.datasets[0]; H.push(p)
    assert "− A" in H.current.label
