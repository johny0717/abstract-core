"""Create the data directory and seed all files (idempotent)."""
from __future__ import annotations

from pathlib import Path

from . import config, defaults, meme, profile, state, store


def init(home: Path) -> Path:
    home.mkdir(parents=True, exist_ok=True)

    cfg_path = home / "config.json"
    if not cfg_path.exists():
        config.save_config(home, defaults.DEFAULT_CONFIG)

    st_path = home / "state.json"
    if not st_path.exists():
        state.save_state(home, defaults.DEFAULT_STATE)

    prof_path = home / "profile.json"
    if not prof_path.exists():
        profile.save_profile(home, {"shards": [], "updated": store.now_iso()})
    if not (home / "profile.md").exists():
        store.write_text(home / "profile.md", defaults.PROFILE_MD_HEADER)

    if not (home / "sources.json").exists():
        store.write_json(home / "sources.json", {})
    if not (home / "sessions_index.jsonl").exists():
        (home / "sessions_index.jsonl").touch()

    persona = home / "persona_v1.md"
    if not persona.exists():
        store.write_text(persona, defaults.PERSONA_V1)

    meme.seed_default(home)

    if not (home / "review.jsonl").exists():
        (home / "review.jsonl").touch()
    if not (home / "collection.md").exists():
        store.write_text(home / "collection.md", defaults.COLLECTION_HEADER + "\n")

    if not (home / "characters.json").exists():
        store.write_json(home / "characters.json", [dict(c) for c in defaults.RP_CHARACTERS])

    # copy the shipped eval set if the repo layout is present
    seed_eval = Path(__file__).resolve().parent.parent / "tasks" / "eval_20.jsonl"
    eval_dst = home / "tasks" / "eval_20.jsonl"
    if seed_eval.exists() and not eval_dst.exists():
        eval_dst.parent.mkdir(parents=True, exist_ok=True)
        eval_dst.write_text(seed_eval.read_text(encoding="utf-8"), encoding="utf-8")

    return home


def ensure(home: Path) -> Path:
    if not (home / "config.json").exists():
        return init(home)
    return home
