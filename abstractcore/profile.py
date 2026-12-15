"""Archives: memory shards, decay, authorized-directory scanning, profile.md."""
from __future__ import annotations

import json
import math
import os
import re
import time
from pathlib import Path

from . import store

KEYWORD_CATEGORIES = {
    "围棋": ["围棋", "棋谱", "alphago", "定式"],
    "音乐/作曲": ["suno", "作曲", "钢琴", "乐理", "编曲", "和声", "曲式"],
    "AI/编程": ["dsh", "deepseek", "python", "代码", "提示词", "agent", "github"],
    "游戏": ["游戏", "mod", "存档", "unity", "rpg"],
    "学术/考研": ["考研", "论文", "文献", "复习"],
    "内容创作": ["小红书", "b站", "视频", "日报", "文案", "公众号"],
}

INTERJECTIONS = ["哈哈", "笑死", "离谱", "抽象", "草", "绷不住", "牛", "绝了"]

TABOO_MARKERS = ("雷点", "红线", "不要提", "别问", "禁止提及")

LIFE_MARKERS = ["熬夜", "加班", "通宵", "失眠"]

TEXT_EXT = {".jsonl", ".json", ".md", ".txt", ".log"}
MAX_FILE_BYTES = 4_000_000


def profile_path(home: Path) -> Path:
    return home / "profile.json"


def load_profile(home: Path) -> dict:
    raw = store.read_json(profile_path(home), None)
    if not isinstance(raw, dict):
        return {"shards": [], "updated": ""}
    if not isinstance(raw.get("shards"), list):
        raw["shards"] = []
    return raw


def save_profile(home: Path, prof: dict) -> None:
    prof["updated"] = store.now_iso()
    store.write_json(profile_path(home), prof)


def _read_any(path: Path) -> str:
    """Read a text-ish file, transparently handling .zstd on Python 3.14+."""
    try:
        size = path.stat().st_size
    except OSError:
        return ""
    if size > MAX_FILE_BYTES:
        return ""
    try:
        if path.suffix.lower() == ".zstd":
            data = path.read_bytes()
            try:
                from compression import zstd  # Python 3.14+
                raw = zstd.decompress(data)
            except Exception:
                try:
                    import zstandard  # optional third-party
                    raw = zstandard.ZstdDecompressor().decompress(data, max_output_size=MAX_FILE_BYTES)
                except Exception:
                    return ""
            return raw.decode("utf-8", "ignore")
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def decay(prof: dict, now_ts: float | None = None) -> None:
    """Apply exponential decay: w' = w * exp(-dt / halfLifeDays)."""
    now_ts = now_ts or time.time()
    for s in prof.get("shards", []):
        if s.get("pinned"):
            continue
        hl = float(s.get("halfLifeDays", 90) or 90)
        last = float(s.get("lastDecayTs", 0) or 0)
        if last <= 0:
            s["lastDecayTs"] = now_ts
            continue
        dt_days = max(0.0, (now_ts - last) / 86400.0)
        w = float(s.get("weight", 1.0)) * math.exp(-dt_days / hl)
        s["weight"] = round(max(0.0, w), 3)
        s["lastDecayTs"] = now_ts
    prof["shards"] = [s for s in prof.get("shards", []) if s.get("pinned") or float(s.get("weight", 1.0)) >= 0.15]


def _next_id(prof: dict) -> str:
    ids = [s.get("id", "") for s in prof.get("shards", [])]
    nums = [int(m.group(1)) for i in ids if (m := re.match(r"m_(\d+)$", i))]
    return "m_%03d" % ((max(nums) + 1) if nums else 1)


def add_shard(home: Path, fact: str, type_: str = "兴趣", source: str = "",
              half_life: float = 90.0, pinned: bool = False, confidence: float = 0.7) -> dict:
    prof = load_profile(home)
    decay(prof)
    fact = fact.strip()[:120]
    for s in prof["shards"]:
        if s.get("fact") == fact and s.get("type") == type_:
            s["weight"] = round(min(2.5, float(s.get("weight", 1.0)) + 0.5), 3)
            s["reinforcements"] = int(s.get("reinforcements", 1)) + 1
            s["confidence"] = round(min(1.0, float(s.get("confidence", 0.7)) + 0.05), 2)
            s["lastSeen"] = store.now_iso()
            if source:
                s["source"] = source
            save_profile(home, prof)
            return s
    shard = {
        "id": _next_id(prof),
        "type": type_,
        "fact": fact,
        "confidence": round(float(confidence), 2),
        "weight": 1.0,
        "halfLifeDays": 9999 if pinned else half_life,
        "pinned": bool(pinned),
        "source": source,
        "firstSeen": store.now_iso(),
        "lastSeen": store.now_iso(),
        "reinforcements": 1,
        "lastDecayTs": time.time(),
    }
    prof["shards"].append(shard)
    save_profile(home, prof)
    return shard


def _extract_scan_text(path: Path, raw: str) -> str:
    """For session JSONL: only keep short human-typed user text blocks, skipping
    injected system prompts and raw JSON structure."""
    name = path.name.lower()
    if not (name.endswith(".jsonl") or name.endswith(".jsonl.zstd")):
        return raw
    out = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("type") != "user/message":
            continue
        data = d.get("data") or {}
        if str(data.get("role", "")) not in ("user", ""):
            continue
        content = data.get("content")
        if not isinstance(content, list):
            continue
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                t = str(part.get("text", "")).strip()
                if 0 < len(t) <= 1500 and not t.startswith("你的"):
                    out.append(t)
    return "\n".join(out)


def _scan_text(text: str, source: str, prof: dict, hits: dict) -> None:
    low = text.lower()
    for cat, kws in KEYWORD_CATEGORIES.items():
        n = sum(low.count(k.lower()) for k in kws)
        if n:
            hits[cat] = hits.get(cat, 0) + n
    # taboos: only short human-readable lines, never raw JSON
    for line in text.splitlines():
        if any(m in line for m in TABOO_MARKERS):
            frag = line.strip()
            if 0 < len(frag) <= 60 and "{" not in frag and '"type"' not in frag:
                _upsert_in_memory(prof, "雷点", "雷点：" + frag, source, 9999, True, 0.8)
    # interjections
    for w in INTERJECTIONS:
        n = low.count(w.lower())
        if n >= 2:
            _upsert_in_memory(prof, "语言指纹", "口头禅：%s" % w, source, 180, False, 0.6)
    for w in LIFE_MARKERS:
        if w in text:
            _upsert_in_memory(prof, "临时状态", "最近可能%s" % w, source, 3, False, 0.5)


def _upsert_in_memory(prof: dict, type_: str, fact: str, source: str,
                      half_life: float, pinned: bool, confidence: float) -> None:
    for s in prof["shards"]:
        if s.get("fact") == fact and s.get("type") == type_:
            s["weight"] = round(min(2.5, float(s.get("weight", 1.0)) + 0.5), 3)
            s["reinforcements"] = int(s.get("reinforcements", 1)) + 1
            s["lastSeen"] = store.now_iso()
            return
    prof["shards"].append({
        "id": _next_id(prof), "type": type_, "fact": fact,
        "confidence": confidence, "weight": 1.0,
        "halfLifeDays": 9999 if pinned else half_life, "pinned": pinned,
        "source": source, "firstSeen": store.now_iso(), "lastSeen": store.now_iso(),
        "reinforcements": 1, "lastDecayTs": time.time(),
    })


def scan(home: Path, cfg: dict) -> dict:
    """Scan authorized dirs, upsert shards. Returns a summary dict."""
    prof = load_profile(home)
    decay(prof)
    sources = store.read_json(home / "sources.json", {}) or {}
    index_lines = []
    now = time.time()
    max_age = float(cfg.get("scan", {}).get("maxAgeDays", 90)) * 86400
    hits: dict = {}
    scanned = 0
    for raw_dir in cfg.get("allowedDirs", []):
        base = Path(raw_dir).expanduser()
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            name = path.name.lower()
            if not (path.suffix.lower() in TEXT_EXT or name.endswith(".zstd")):
                continue
            try:
                stt = path.stat()
            except OSError:
                continue
            if max_age and (now - stt.st_mtime) > max_age:
                continue
            key = str(path)
            prev = sources.get(key)
            if prev and prev.get("mtime") == stt.st_mtime and prev.get("size") == stt.st_size:
                continue
            text = _extract_scan_text(path, _read_any(path))
            if not text:
                continue
            scanned += 1
            if len(prof["shards"]) >= 80:
                break
            hits = {}
            _scan_text(text, key, prof, hits)
            for cat, n in hits.items():
                if n >= 2:
                    _upsert_in_memory(prof, "兴趣", "长期兴趣：%s" % cat, key, 90, False, min(0.9, 0.3 + n * 0.05))
            sources[key] = {"mtime": stt.st_mtime, "size": stt.st_size, "ts": store.now_iso()}
            index_lines.append({"path": key, "mtime": stt.st_mtime, "size": stt.st_size, "ts": store.now_iso()})
            if scanned >= 200:
                break
        if scanned >= 200:
            break
    store.write_json(home / "sources.json", sources)
    prof["updated"] = store.now_iso()
    save_profile(home, prof)
    for row in index_lines:
        store.append_jsonl(home / "sessions_index.jsonl", row)
    write_profile_md(home, prof)
    return {"scanned": scanned, "shards": len(prof["shards"])}


def top_shards(home: Path, limit: int = 8, include_pinned: bool = True) -> list:
    prof = load_profile(home)
    decay(prof)
    shards = [s for s in prof["shards"] if include_pinned or not s.get("pinned")]
    shards.sort(key=lambda s: (bool(s.get("pinned")), float(s.get("weight", 0)) * float(s.get("confidence", 0.5))), reverse=True)
    return shards[:limit]


def summary_lines(home: Path, limit: int = 8) -> list:
    out = []
    for s in top_shards(home, limit):
        out.append("- [%s] %s (权重%.1f)" % (s.get("type", "?"), s.get("fact", ""), float(s.get("weight", 1.0))))
    return out


def taboo_lines(home: Path) -> list:
    prof = load_profile(home)
    return [s.get("fact", "") for s in prof["shards"] if s.get("type") == "雷点"]


def write_profile_md(home: Path, prof: dict | None = None) -> str:
    prof = prof or load_profile(home)
    from . import defaults
    lines = [defaults.PROFILE_MD_HEADER]
    groups: dict = {}
    for s in prof.get("shards", []):
        groups.setdefault(s.get("type", "其他"), []).append(s)
    for typ, items in groups.items():
        lines.append("\n## %s\n" % typ)
        for s in items:
            lines.append("- `%s` %s｜权重 %.2f｜置信 %.2f｜来源 %s" % (
                s.get("id", "?"), s.get("fact", ""), float(s.get("weight", 1)),
                float(s.get("confidence", 0.5)), s.get("source", "")[:80]))
    text = "\n".join(lines) + "\n"
    store.write_text(home / "profile.md", text)
    return text


def forget(home: Path, sid: str) -> bool:
    prof = load_profile(home)
    before = len(prof["shards"])
    prof["shards"] = [s for s in prof["shards"] if s.get("id") != sid]
    save_profile(home, prof)
    write_profile_md(home, prof)
    return len(prof["shards"]) != before


def clear(home: Path) -> None:
    prof = {"shards": [], "updated": store.now_iso()}
    save_profile(home, prof)
    write_profile_md(home, prof)
    store.write_json(home / "sources.json", {})
