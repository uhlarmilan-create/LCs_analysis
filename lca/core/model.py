"""Dátový model: projekt -> hviezda -> datasety (sady pozorovaní).

Princípy:
- pôvodné hodnoty (t_raw, y_raw, e_raw) sa nikdy neprepisujú, úpravy sa dajú vrátiť,
- body sa nemažú, iba deaktivujú (active = False),
- posuny v čase a jasnosti sa držia zvlášť (time_offset, value_offset).
"""
from __future__ import annotations

from ..i18n import tr as _tr

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

TIME_SYSTEMS = ("JD_UTC", "HJD_UTC", "BJD_TDB", "BTJD", "MJD_UTC", "RJD_UTC")

PALETTE = ["#4FC3F7", "#FFB74D", "#81C784", "#E57373", "#BA68C8",
           "#FFF176", "#4DB6AC", "#F06292", "#A1887F", "#90A4AE"]


@dataclass
class Dataset:
    name: str
    t: np.ndarray                      # čas (plný JD v systéme time_system)
    y: np.ndarray                      # jasnosť (mag alebo tok)
    e: Optional[np.ndarray] = None     # chyba jasnosti
    time_system: str = "JD_UTC"
    value_kind: str = "mag"
    band: str = ""
    observer: str = ""
    source: str = ""
    color: str = PALETTE[0]
    include: bool = True               # či sada vstupuje do analýzy
    time_offset: float = 0.0
    value_offset: float = 0.0
    active: np.ndarray = None          # bool maska aktívnych bodov
    history: list = field(default_factory=list)   # popis vykonaných úprav
    # pôvodné hodnoty pre "Obnoviť pôvodné"
    t_raw: np.ndarray = None
    y_raw: np.ndarray = None
    e_raw: Optional[np.ndarray] = None
    # doba integrácie jedného bodu [s] (TESS/Kepler: kadencia z FITS, TIMEDEL); None = neznáma.
    # SWINGERsim ňou rozmazáva model (exposure_min); binovaná sada ju už nemá (okno nie je známe).
    exposure_s: Optional[float] = None

    def __post_init__(self):
        self.t = np.asarray(self.t, dtype=float)
        self.y = np.asarray(self.y, dtype=float)
        if self.e is not None:
            self.e = np.asarray(self.e, dtype=float)
            if not np.any(np.isfinite(self.e) & (self.e > 0)):
                self.e = None
        if len(self.t) != len(self.y):
            raise ValueError(_tr("e_len_y"))
        if self.e is not None and len(self.e) != len(self.t):
            raise ValueError(_tr("e_len_e"))
        ok = np.isfinite(self.t) & np.isfinite(self.y)
        if not ok.all():
            self.t, self.y = self.t[ok], self.y[ok]
            if self.e is not None:
                self.e = self.e[ok]
        order = np.argsort(self.t, kind="stable")
        self.t, self.y = self.t[order], self.y[order]
        if self.e is not None:
            self.e = self.e[order]
            bad = ~np.isfinite(self.e) | (self.e <= 0)
            if bad.any():  # chýbajúce chyby -> medián dostupných
                self.e[bad] = np.median(self.e[~bad])
        if self.active is None or len(self.active) != len(self.t):
            self.active = np.ones(len(self.t), dtype=bool)
        else:
            self.active = np.asarray(self.active, dtype=bool)[order] if len(self.active) == len(order) else np.ones(len(self.t), bool)
        if self.t_raw is None:
            self.t_raw = self.t.copy()
            self.y_raw = self.y.copy()
            self.e_raw = None if self.e is None else self.e.copy()

    # --- odvodené hodnoty -------------------------------------------------
    @property
    def n(self) -> int:
        return len(self.t)

    @property
    def n_active(self) -> int:
        return int(self.active.sum())

    @property
    def has_errors(self) -> bool:
        return self.e is not None

    @property
    def t_eff(self) -> np.ndarray:
        return self.t + self.time_offset

    @property
    def y_eff(self) -> np.ndarray:
        return self.y + self.value_offset

    def restore_original(self):
        self.t = self.t_raw.copy()
        self.y = self.y_raw.copy()
        self.e = None if self.e_raw is None else self.e_raw.copy()
        self.active = np.ones(len(self.t), dtype=bool)
        self.time_offset = 0.0
        self.value_offset = 0.0
        self.history.append("obnovené pôvodné dáta")


@dataclass
class Star:
    name: str = ""
    ra_deg: Optional[float] = None
    dec_deg: Optional[float] = None
    var_type: str = ""
    catalog_period: Optional[float] = None
    catalog_epoch: Optional[float] = None
    info: dict = field(default_factory=dict)      # údaje z katalógov (VSX, SIMBAD, Gaia, TIC ...)


@dataclass
class AnalysisState:
    """Posledný výsledok analýzy, aby sa dal uložiť do projektu."""
    period: Optional[float] = None
    t0: Optional[float] = None
    method: str = ""
    fmin: Optional[float] = None
    fmax: Optional[float] = None
    oversample: float = 10.0
    nterms: int = 1
    minima: list = field(default_factory=list)       # časy miním pre O−C (dict t, s, k, src, use)
    oc_t0: Optional[float] = None
    oc_p: Optional[float] = None
    oc_phII: float = 0.5
    decomp: Optional[dict] = None                     # uložený výsledok rozkladu (decompose.to_dict)


@dataclass
class Project:
    star: Star = field(default_factory=Star)
    datasets: list = field(default_factory=list)
    analysis: AnalysisState = field(default_factory=AnalysisState)
    path: Optional[str] = None
    modified: bool = False

    def next_color(self) -> str:
        return PALETTE[len(self.datasets) % len(PALETTE)]

    def add(self, ds: Dataset):
        if not ds.color or ds.color == PALETTE[0] and self.datasets:
            ds.color = self.next_color()
        self.datasets.append(ds)
        self.modified = True

    def value_kind(self) -> str:
        kinds = {d.value_kind for d in self.datasets if d.include}
        return kinds.pop() if len(kinds) == 1 else ("mag" if not kinds else "mixed")

    def combined(self, only_active: bool = True):
        """Spojené dáta všetkých zahrnutých sád: (t, y, e alebo None, index_sady)."""
        ts, ys, es, ids = [], [], [], []
        all_err = True
        for i, d in enumerate(self.datasets):
            if not d.include:
                continue
            m = d.active if only_active else np.ones(d.n, bool)
            ts.append(d.t_eff[m]); ys.append(d.y_eff[m]); ids.append(np.full(m.sum(), i))
            if d.e is None:
                all_err = False
                es.append(np.full(m.sum(), np.nan))
            else:
                es.append(d.e[m])
        if not ts:
            return np.array([]), np.array([]), None, np.array([], int)
        t = np.concatenate(ts); y = np.concatenate(ys); e = np.concatenate(es); idx = np.concatenate(ids)
        o = np.argsort(t, kind="stable")
        return t[o], y[o], (e[o] if all_err else None), idx[o]
