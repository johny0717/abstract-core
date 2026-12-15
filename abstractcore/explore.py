"""Curiosity layer: daily sign, blind box, guess game, challenge, collection, weekly report."""
from __future__ import annotations

import random
from pathlib import Path

from . import defaults, profile, state, store

KIND_WEIGHTS = {"金句卡": 30, "神秘碎片": 30, "临时皮肤": 20, "小挑战": 20}


def _day_rng(tag: str) -> random.Random:
    return random.Random("%s:%s" % (tag, store.today()))


def append_collection(home: Path, kind: str, text: str) -> None:
    path = home / "collection.md"
    if not path.exists():
        store.write_text(path, defaults.COLLECTION_HEADER + "\n")
    with open(path, "a", encoding="utf-8") as f:
        f.write("- %s · %s · %s\n" % (store.today(), kind, text))


def note_domain(st: dict, domain: str) -> None:
    doms = st.setdefault("explore", {}).setdefault("domains", [])
    if domain and domain not in doms:
        doms.append(domain)
        if len(doms) >= 10:
            state.grant(st, "domains10")


def daily_sign(home: Path, cfg: dict, st: dict) -> str:
    d = st.setdefault("daily", {})
    sign = d.get("sign")
    if not sign:
        r = _day_rng("sign")
        sign = {
            "date": store.today(),
            "theme": r.choice(defaults.THEMES),
            "domain": r.choice(defaults.DOMAINS),
            "word": r.choice(defaults.WORDS),
            "lucky": r.choice(defaults.LUCKIES),
        }
        sign["text"] = "今日主题：%s ｜ 幸运比喻域：%s ｜ 幸运词：%s ｜ %s" % (
            sign["theme"], sign["domain"], sign["word"], sign["lucky"])
        d["sign"] = sign
    return "今日签：%s" % sign["text"]


def blindbox(home: Path, cfg: dict, st: dict) -> str:
    d = st.setdefault("daily", {})
    limit = int(cfg.get("limits", {}).get("blindBoxPerDay", 1))
    if int(d.get("blindbox_used", 0)) >= limit:
        return "今天的盲盒已经开过了，明天再来。"
    d["blindbox_used"] = int(d.get("blindbox_used", 0)) + 1
    r = _day_rng("blindbox")
    kind = r.choices(list(KIND_WEIGHTS), weights=list(KIND_WEIGHTS.values()), k=1)[0]
    if kind == "金句卡":
        q = r.choice(defaults.QUOTES)
        quotes = st.setdefault("explore", {}).setdefault("quotes", [])
        if q not in quotes:
            quotes.append(q)
        append_collection(home, "金句卡", q)
        state.grant(st, "blindbox_quote")
        if len(quotes) >= 5:
            state.grant(st, "quotes5")
        return "盲盒开出【金句卡】：%s" % q
    if kind == "神秘碎片":
        shards = [s for s in profile.top_shards(home, 20) if s.get("id") not in st.get("explore", {}).get("shards_revealed", [])]
        if not shards:
            return "盲盒开出【神秘碎片】：一张空白卡——我还不够了解你，先去 scan 或多聊两句。"
        s = r.choice(shards)
        st.setdefault("explore", {}).setdefault("shards_revealed", []).append(s.get("id"))
        append_collection(home, "神秘碎片", "[%s] %s" % (s.get("type"), s.get("fact")))
        return "盲盒开出【神秘碎片】：[%s] %s" % (s.get("type"), s.get("fact"))
    if kind == "临时皮肤":
        skin = r.choice(defaults.SKINS)
        st.setdefault("session", {})["skin"] = {"name": skin, "turns": 1}
        return "盲盒开出【临时皮肤】：下一条回复换上「%s」，用完自动恢复。" % skin
    ch = r.choice(defaults.CHALLENGES)
    d["challenge"] = ch
    append_collection(home, "小挑战", ch)
    return "盲盒开出【小挑战】：%s" % ch


def guess(home: Path, cfg: dict, st: dict, answer: str | None = None) -> str:
    ex = st.setdefault("explore", {})
    pending = ex.get("pending_guess")
    days = ex.setdefault("guess_days", [])
    if answer:
        if not pending:
            return "现在没有待确认的猜测。先发 `#抽象 猜`。"
        shard = None
        for s in profile.load_profile(home).get("shards", []):
            if s.get("id") == pending:
                shard = s
                break
        ex["pending_guess"] = None
        if "对" in answer:
            ex["insight"] = int(ex.get("insight", 0)) + 1
            ex["guess_correct"] = int(ex.get("guess_correct", 0)) + 1
            if pending not in ex.setdefault("shards_revealed", []):
                ex["shards_revealed"].append(pending)
            state.grant(st, "first_guess_hit")
            if store.today() not in days:
                days.append(store.today())
            if len(days) >= 3:
                state.grant(st, "guess3days")
            append_collection(home, "猜中", (shard or {}).get("fact", pending))
            return "猜中了，洞察分 +1。"
        ex["guess_wrong"] = int(ex.get("guess_wrong", 0)) + 1
        if shard:
            shard["weight"] = round(max(0.0, float(shard.get("weight", 1.0)) - 0.5), 3)
            profile.save_profile(home, profile.load_profile(home))  # no-op safety
            prof = profile.load_profile(home)
            for s in prof.get("shards", []):
                if s.get("id") == pending:
                    s["weight"] = round(max(0.0, float(s.get("weight", 1.0)) - 0.5), 3)
            profile.save_profile(home, prof)
        return "记下了，这条会降权。"

    if pending:
        return "上一个猜测还没回答：`#抽象 猜 对` 或 `#抽象 猜 错`。"
    if store.today() not in days:
        days.append(store.today())
    shards = profile.load_profile(home).get("shards", [])
    cand = [s for s in shards if s.get("id") not in ex.get("shards_revealed", [])]
    if not cand:
        return "档案里还没有可猜的东西——先 `scan` 或多聊两句。"
    r = _day_rng("guess")
    pick = r.choice(cand)
    ex["pending_guess"] = pick.get("id")
    return "我猜：[%s] %s ——对吗？（回 `#抽象 猜 对` / `#抽象 猜 错`）" % (pick.get("type"), pick.get("fact"))


def challenge_home(home: Path, cfg: dict, st: dict) -> str:
    d = st.setdefault("daily", {})
    if not d.get("challenge"):
        r = _day_rng("challenge")
        d["challenge"] = r.choice(defaults.CHALLENGES)
        append_collection(home, "小挑战", d["challenge"])
    return "今日挑战：%s" % d["challenge"]


def collection(home: Path) -> str:
    path = home / "collection.md"
    if not path.exists():
        return "收集页还是空的。"
    return store.read_text(path, "")


def explore_pct(st: dict) -> int:
    ex = st.get("explore", {})
    total = 8 + 9 + 30
    got = min(len(ex.get("domains", [])), 8) + min(len(ex.get("achievements", [])), 9) + min(len(ex.get("shards_revealed", [])), 30)
    return round(got * 100.0 / total)


def weekly_report(home: Path, cfg: dict, st: dict) -> str:
    ex = st.get("explore", {})
    d = st.get("daily", {})
    reviews = store.read_jsonl(home / "review.jsonl")
    last = reviews[-1]["verdict"] if reviews else "暂无"
    lines = [
        "== 抽象核周报 ==",
        "连续使用：%d 天（最好 %d 天） ｜ 等级 Lv%d（xp %d）" % (
            int(st.get("streak", {}).get("days", 0)), int(st.get("streak", {}).get("best", 0)),
            int(st.get("level", 1)), int(st.get("xp", 0))),
        "今日彩蛋：%d/%d ｜ 今日动作：%s" % (
            int(d.get("egg_used", 0)), int(cfg.get("limits", {}).get("easterEggPerDay", 1)),
            "抽签" if d.get("sign") else "无"),
        "金句：%d 张 ｜ 比喻域：%d/8 ｜ 成就：%d/9 ｜ 已揭晓碎片：%d" % (
            len(ex.get("quotes", [])), len(ex.get("domains", [])),
            len(ex.get("achievements", [])), len(ex.get("shards_revealed", []))),
        "被叫停次数：%d ｜ 最近判例：%s" % (int(st.get("stats", {}).get("calm", 0)), last),
        "探索度：%d%%" % explore_pct(st),
    ]
    return "\n".join(lines)
