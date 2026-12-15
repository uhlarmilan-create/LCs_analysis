"""Paralelný výpočet na viacerých jadrách procesora.

Ťažké výpočty (periodogramy na veľkej mriežke frekvencií, permutačný test, bootstrap, kandidáti
pri rozklade krivky) sa delia na nezávislé úlohy a počítajú v samostatných procesoch
(ProcessPoolExecutor, metóda 'spawn' – funguje rovnako na Windows aj Linuxe). Pool sa vytvorí
raz a znova používa. V pracovných procesoch je paralelizmus vypnutý (žiadne vnorené pooly)
a knižnice BLAS bežia na 1 vlákne, aby sa jadrá „nebili“.

Počet jadier: nastavenie aplikácie, premenná prostredia LCA_WORKERS, inak os.cpu_count().
Pri chybe poolu sa výpočet automaticky dokončí sériovo.
"""
from __future__ import annotations

import os
import threading
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from typing import Callable, Optional

_POOL: Optional[ProcessPoolExecutor] = None
_POOL_N = 0
_N: Optional[int] = None
_LOCK = threading.Lock()
_BROKEN = False


def _in_worker():
    return os.environ.get("LCA_IN_WORKER") == "1"


def _init_worker():
    os.environ["LCA_IN_WORKER"] = "1"
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[v] = "1"
    try:
        from threadpoolctl import threadpool_limits
        threadpool_limits(1)
    except Exception:  # noqa: BLE001
        pass


def cpu_count() -> int:
    return max(1, os.cpu_count() or 1)


def workers() -> int:
    """Aktuálny počet procesov (1 = sériovo)."""
    if _in_worker() or _BROKEN:
        return 1
    if _N is not None:
        return _N
    env = os.environ.get("LCA_WORKERS")
    if env and env.isdigit():
        return max(1, int(env))
    return cpu_count()


def set_workers(n: Optional[int]):
    """Nastaví počet procesov (None = všetky jadrá). Existujúci pool sa pri zmene zruší."""
    global _N
    _N = None if n is None else max(1, int(n))
    if _POOL is not None and _POOL_N != workers():
        shutdown()


def _pool():
    global _POOL, _POOL_N
    n = workers()
    with _LOCK:
        if _POOL is None or _POOL_N != n:
            if _POOL is not None:
                _POOL.shutdown(wait=False, cancel_futures=True)
            import multiprocessing as mp
            _POOL = ProcessPoolExecutor(max_workers=n, mp_context=mp.get_context("spawn"),
                                        initializer=_init_worker)
            _POOL_N = n
        return _POOL


def shutdown():
    global _POOL
    with _LOCK:
        if _POOL is not None:
            _POOL.shutdown(wait=False, cancel_futures=True)
            _POOL = None


def pmap(fn: Callable, arglist: list, cb: Optional[Callable] = None, frac=(0.0, 1.0)) -> list:
    """[fn(*args) for args in arglist] paralelne, výsledky v pôvodnom poradí.
    fn musí byť funkcia na úrovni modulu (pickle). cb(podiel) → False zruší výpočet (InterruptedError)."""
    global _BROKEN
    n = len(arglist)
    a0, a1 = frac

    def prog(k):
        if cb is not None and cb(a0 + (a1 - a0) * k / max(n, 1)) is False:
            raise InterruptedError("zrušené")

    if n == 0:
        return []
    if workers() <= 1 or n == 1:
        out = []
        for k, args in enumerate(arglist):
            out.append(fn(*args)); prog(k + 1)
        return out
    try:
        pool = _pool()
        futs = {pool.submit(fn, *args): i for i, args in enumerate(arglist)}
    except Exception:  # noqa: BLE001 – pool sa nedá vytvoriť → sériovo
        _BROKEN = True
        return pmap(fn, arglist, cb, frac)
    res = [None] * n
    pending = set(futs)
    done_n = 0
    try:
        while pending:
            done, pending = wait(pending, timeout=0.25, return_when=FIRST_COMPLETED)
            for f in done:
                res[futs[f]] = f.result()
                done_n += 1
            prog(done_n)
    except InterruptedError:
        for f in pending:
            f.cancel()
        raise
    except Exception as ex:  # noqa: BLE001
        from concurrent.futures.process import BrokenProcessPool
        if isinstance(ex, BrokenProcessPool):
            _BROKEN = True; shutdown()
            return pmap(fn, arglist, cb, frac)
        raise
    return res


def split(n_items: int, n_parts: int):
    """Hranice (a, b) pre rozdelenie n_items na n_parts súvislých častí."""
    n_parts = max(1, min(n_parts, n_items))
    edges = [round(i * n_items / n_parts) for i in range(n_parts + 1)]
    return [(edges[i], edges[i + 1]) for i in range(n_parts) if edges[i + 1] > edges[i]]
