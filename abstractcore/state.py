"""Runtime state: persistence, day rollover, streak, RNG."""
from __future__ import annotations

import copy
import random
import time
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


def state_path(home: Path) -> Path:
    return home / "state.json"


def load_state(home: Path) -> dict:
    raw = store.read_json(state_path(home), {})
    return _merge(defaults.DEFAULT_STATE, raw if isinstance(raw, dict) else {})


def save_state(home: Path, st: dict) -> None:
    store.write_json(state_path(home), st)


def grant(st: dict, aid: str) -> bool:
    """Grant an achievement once. Returns True if newly granted."""
    if aid not in defaults.ACHIEVEMENTS:
        return False
    bucket = st.setdefault("explore", {}).setdefault("achievements", [])
    if aid in bucket:
        return False
    bucket.append(aid)
    return True


def rng_for(st: dict) -> random.Random:
    seed = st.get("rng_seed")
    if seed is None:
        return random.Random()
    st["rng_counter"] = int(st.get("rng_counter", 0)) + 1
    return random.Random("%s:%s" % (seed, st["rng_counter"]))


def touch_day(st: dict) -> bool:
    """Daily rollover: reset daily counters, bump streak and xp."""
    day = store.today()
    d = st.setdefault("daily", {})
    if d.get("date") == day:
        return False
    prev = d.get("date", "")
    streak = st.setdefault("streak", {"days": 0, "best": 0, "last_day": ""})
    yesterday = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
    if prev == yesterday or streak.get("last_day") == yesterday:
        streak["days"] = int(streak.get("days", 0)) + 1
    else:
        streak["days"] = 1
    streak["best"] = max(int(streak.get("best", 0)), int(streak["days"]))
    streak["last_day"] = day
    d["date"] = day
    d["egg_used"] = 0
    d["blindbox_used"] = 0
    d["guess_used"] = 0
    d["challenge_used"] = 0
    d["sign"] = None
    d["challenge"] = None
    st["xp"] = int(st.get("xp", 0)) + 1
    st["level"] = min(9, 1 + int(st["xp"]) // 10)
    if int(streak["days"]) >= 7:
        grant(st, "streak7")
    return True
