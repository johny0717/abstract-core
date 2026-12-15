"""Config load/save with recursive defaults merge."""
from __future__ import annotations

import copy
from pathlib import Path

from . import defaults, store


def _merge(base, override):
    out = copy.deepcopy(base)
    if not isinstance(override, dict):
        return out
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def config_path(home: Path) -> Path:
    return home / "config.json"


def load_config(home: Path) -> dict:
    raw = store.read_json(config_path(home), {})
    return _merge(defaults.DEFAULT_CONFIG, raw if isinstance(raw, dict) else {})


def save_config(home: Path, cfg: dict) -> None:
    store.write_json(config_path(home), cfg)


def vector_from_cfg(cfg: dict) -> list:
    vals = cfg.get("absurdity", {}).get("values", {})
    return [int(vals.get(k, 0)) for k in defaults.DIMS]
