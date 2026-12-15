"""Meme bank: lifecycle state machine (trial -> hot -> tired -> dead) and weighted draw."""
from __future__ import annotations

import json
import random
import time
from pathlib import Path

from . import defaults, store


def bank_path(home: Path) -> Path:
    return home / "meme_bank.jsonl"


def load(home: Path) -> list:
    return store.read_jsonl(bank_path(home))


def save(home: Path, items: list) -> None:
    tmp = bank_path(home).with_name("meme_bank.jsonl.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    import os
    os.replace(tmp, bank_path(home))


def _next_id(items: list) -> str:
    n = 0
    for it in items:
        try:
            n = max(n, int(str(it.get("id", "k_0")).split("_")[-1]))
        except ValueError:
            pass
    return "k_%d" % (n + 1)


def add(home: Path, text: str, tags: list | None = None, domain: str = "") -> dict:
    items = load(home)
    text = text.strip()[:200]
    for it in items:
        if it.get("text") == text:
            return it
    now = store.now_iso()
    it = {
        "id": _next_id(items), "text": text,
        "tags": tags or [], "domain": domain or "日常",
        "state": "trial", "uses": 0, "hits": 0, "misses": 0,
        "born": now, "lastUsed": "", "ttlDays": 30,
    }
    items.append(it)
    save(home, items)
    return it


def _alive(it: dict, now: float) -> bool:
    if it.get("state") == "dead":
        return False
    born = it.get("born") or ""
    last = it.get("lastUsed") or born
    ttl = float(it.get("ttlDays", 30)) * 86400
    try:
        ts = time.mktime(time.strptime(last[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        ts = now
    return (now - ts) < ttl


def tick(items: list, now: float | None = None) -> list:
    now = now or time.time()
    for it in items:
        if it.get("state") == "dead":
            continue
        if not _alive(it, now):
            it["state"] = "dead"
            continue
        uses = int(it.get("uses", 0))
        hits = int(it.get("hits", 0))
        misses = int(it.get("misses", 0))
        if it.get("state") in ("trial", "hot"):
            if uses >= 5 or misses >= 2:
                it["state"] = "tired"
            elif uses >= 2 and hits / max(uses, 1) >= 0.6:
                it["state"] = "hot"
        elif it.get("state") == "tired":
            if hits / max(uses, 1) >= 0.8 and misses == 0 and uses < 5:
                it["state"] = "hot"
    return items


def draw(home: Path, rng: random.Random | None = None, exclude: str | None = None) -> dict | None:
    """Pick one meme by weighted lottery; bump uses/lastUsed/state. Returns None if empty."""
    rng = rng or random.Random()
    items = load(home)
    if not items:
        return None
    now = time.time()
    tick(items, now)
    pool = [it for it in items if it.get("state") in ("trial", "hot") and _alive(it, now)]
    if exclude and len(pool) > 1:
        pool = [it for it in pool if it.get("id") != exclude]
    if not pool:
        save(home, items)
        return None
    weights = []
    for it in pool:
        base = 2.0 if it.get("state") == "hot" else 1.0
        novelty = 1.0 / (1.0 + int(it.get("uses", 0)))
        weights.append(base * novelty)
    pick = rng.choices(pool, weights=weights, k=1)[0]
    pick["uses"] = int(pick.get("uses", 0)) + 1
    pick["lastUsed"] = store.now_iso()
    tick(items, now)
    save(home, items)
    return pick


def feedback(home: Path, meme_id: str, good: bool) -> bool:
    items = load(home)
    for it in items:
        if it.get("id") == meme_id:
            if good:
                it["hits"] = int(it.get("hits", 0)) + 1
            else:
                it["misses"] = int(it.get("misses", 0)) + 1
            tick(items)
            save(home, items)
            return True
    return False


def fmt(it: dict) -> str:
    return "%s [%s/%s] %s (用%d 中%d 失%d)" % (
        it.get("id"), it.get("state"), it.get("domain"),
        it.get("text"), int(it.get("uses", 0)), int(it.get("hits", 0)), int(it.get("misses", 0)))


def seed_default(home: Path) -> None:
    path = bank_path(home)
    if path.exists() and path.stat().st_size > 0:
        return
    with open(path, "w", encoding="utf-8") as f:
        for i, m in enumerate(defaults.SEED_MEMES, 1):
            f.write(json.dumps({
                "id": "k_%d" % i, "text": m["text"], "tags": m["tags"],
                "domain": m["domain"], "state": "trial", "uses": 0, "hits": 0,
                "misses": 0, "born": store.now_iso(), "lastUsed": "", "ttlDays": 30,
            }, ensure_ascii=False) + "\n")
