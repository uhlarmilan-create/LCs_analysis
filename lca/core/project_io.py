"""Uloženie a načítanie projektu (.lcaproj = JSON)."""
from __future__ import annotations

from ..i18n import tr as _tr

import json
from dataclasses import asdict

import numpy as np

from .model import AnalysisState, Dataset, Project, Star

FORMAT_VERSION = 1


def _arr(a):
    return None if a is None else [float(x) for x in a]


def save_project(project: Project, path: str):
    data = {
        "format": "LCs_analysis project", "version": FORMAT_VERSION,
        "star": asdict(project.star),
        "analysis": asdict(project.analysis),
        "datasets": [],
    }
    for d in project.datasets:
        data["datasets"].append({
            "name": d.name, "time_system": d.time_system, "value_kind": d.value_kind,
            "band": d.band, "observer": d.observer, "source": d.source, "color": d.color,
            "include": d.include, "time_offset": d.time_offset, "value_offset": d.value_offset,
            "history": d.history, "exposure_s": d.exposure_s,
            "t": _arr(d.t), "y": _arr(d.y), "e": _arr(d.e), "active": [bool(x) for x in d.active],
            "t_raw": _arr(d.t_raw), "y_raw": _arr(d.y_raw), "e_raw": _arr(d.e_raw),
        })
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    import os
    os.replace(tmp, path)          # atomický zápis – pri páde ostane starý súbor
    project.path = path
    project.modified = False


def load_project(path: str) -> Project:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if data.get("format") != "LCs_analysis project":
        raise ValueError(_tr("e_not_project"))
    p = Project(star=Star(**data.get("star", {})), analysis=AnalysisState(**data.get("analysis", {})))
    for r in data["datasets"]:
        d = Dataset(name=r["name"], t=np.array(r["t"]), y=np.array(r["y"]),
                    e=None if r["e"] is None else np.array(r["e"]),
                    time_system=r["time_system"], value_kind=r["value_kind"], band=r["band"],
                    observer=r["observer"], source=r["source"], color=r["color"],
                    include=r["include"], time_offset=r["time_offset"], value_offset=r["value_offset"],
                    active=np.array(r["active"], bool), history=list(r.get("history", [])),
                    t_raw=np.array(r["t_raw"]), y_raw=np.array(r["y_raw"]),
                    e_raw=None if r["e_raw"] is None else np.array(r["e_raw"]),
                    exposure_s=r.get("exposure_s"))     # starší projekt: kľúč chýba → neznáma
        p.datasets.append(d)
    p.path = path
    return p
