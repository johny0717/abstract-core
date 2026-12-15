"""Theater: assemble the per-turn prelude (constitution + profile + meme + dial + event)."""
from __future__ import annotations

import random
import re
import time
from pathlib import Path

from . import config, defaults, explore, meme, profile, roleplay, state, store

FACE_NAMES = ("离谱度", "信息密度", "毒舌度", "梗浓度", "温度")


def persona_text(home: Path, st: dict) -> str:
    v = int(st.get("persona_version", 1))
    p = home / ("persona_v%d.md" % v)
    if not p.exists():
        p = home / "persona_v1.md"
    return store.read_text(p, defaults.PERSONA_V1)


def constitution_summary(home: Path, st: dict) -> str:
    text = persona_text(home, st)
    lines = [ln.strip() for ln in text.splitlines() if re.match(r"^A\d+\s", ln.strip())]
    return "\n".join(lines)[:900]


def current_vector(cfg: dict, st: dict):
    """Returns (vector, label). only_once wins and is consumed by compile_prompt."""
    one = st.get("session", {}).get("only_once")
    if one:
        return [int(x) for x in one], "一次性"
    if st.get("vector"):
        return [int(x) for x in st["vector"]], (st.get("dial_label") or st.get("mode") or "自定义")
    if st.get("dial") is not None:
        n = int(st["dial"])
        return defaults.vector_for_dial(n), defaults.preset_name(n)
    return config.vector_from_cfg(cfg), cfg.get("absurdity", {}).get("preset", "日常")


def chaos_value(cfg: dict, st: dict) -> int:
    v = st.get("chaos")
    if v is None:
        return int(cfg.get("chaos", {}).get("value", 30))
    return int(v)


def roll_event(chaos: int, rng: random.Random, cfg: dict):
    chaos = max(0, min(100, int(chaos)))
    if chaos <= 20:
        return None
    p = (chaos / 100.0) ** 1.5 * 0.30
    if rng.random() >= p:
        return None
    table = cfg.get("events", {})
    names = list(table)
    weights = [float(table[n]) for n in names]
    if not names:
        return None
    return rng.choices(names, weights=weights, k=1)[0]


def _quiet_active(st: dict) -> bool:
    try:
        return float(st.get("session", {}).get("quiet_until", 0) or 0) > time.time()
    except (TypeError, ValueError):
        return False


def _event_line(ev: str, rng: random.Random, home: Path, st: dict) -> str:
    if ev == "盲盒皮肤":
        skin = rng.choice(defaults.SKINS)
        return "本条回复换上「%s」说话，说完即恢复。" % skin
    if ev == "人格突变":
        text = rng.choice(defaults.MUTATIONS)
        st.setdefault("session", {})["mutation"] = {"text": text, "until": time.time() + 3600}
        return "临时条款（活 1 小时）：%s" % text
    if ev == "双答":
        return "给 A / B 两个风格不同的版本，让用户选。"
    if ev == "押韵挑战":
        return "本条回答尽量押韵（短句即可）。"
    if ev == "命运骰":
        return "今日运势：%s" % rng.choice(defaults.LUCKIES)
    if ev == "神秘档案":
        shards = profile.load_profile(home).get("shards", [])
        if shards:
            s = rng.choice(shards)
            return "抛出一个关于用户的猜测（等用户确认）：[%s] %s" % (s.get("type"), s.get("fact"))
        return "抛出一个关于用户当前状态的大胆猜测，等用户确认。"
    if ev == "梗暴击":
        return "本条必须自然塞入今日梗票里的梗。"
    return ev or ""


def compile_prompt(home: Path, task: str) -> str:
    cfg = config.load_config(home)
    st = state.load_state(home)
    state.touch_day(st)
    if not cfg.get("enabled", True):
        state.save_state(home, st)
        return "=== TASK ===\n" + task

    rng = state.rng_for(st)

    if st.get("roleplay", {}).get("active"):
        block = roleplay.render_block(home, cfg, st, rng)
        st.setdefault("stats", {})["turns"] = int(st.get("stats", {}).get("turns", 0)) + 1
        st["last"] = {"ts": store.now_iso(), "mode": "roleplay",
                      "scene": (st.get("roleplay", {}).get("scene") or {}).get("name"),
                      "vector": [0, 0, 0, 0, 0], "label": "沉浸剧场", "chaos": chaos_value(cfg, st),
                      "event": None, "meme": None, "seed": st.get("rng_seed"), "rules": ["RP"], "auto_down": []}
        state.save_state(home, st)
        return block + "\n\n=== TASK ===\n" + task

    # wild mode expiry
    wild_turn = st.get("session", {}).get("wild_until_turn")
    wild_ts = st.get("session", {}).get("wild_until_ts")
    now_ts = time.time()
    if wild_turn is not None or wild_ts is not None:
        turn_now = int(st.get("stats", {}).get("turns", 0))
        if (wild_turn is not None and turn_now >= int(wild_turn)) or (wild_ts is not None and now_ts >= float(wild_ts)):
            st.setdefault("session", {})["wild_until_turn"] = None
            st.setdefault("session", {})["wild_until_ts"] = None
            if chaos_value(cfg, st) > int(cfg.get("chaos", {}).get("cap", 70)):
                st["chaos"] = int(cfg.get("chaos", {}).get("cap", 70))

    vec, label = current_vector(cfg, st)
    if st.get("session", {}).get("only_once"):
        st["session"]["only_once"] = None

    chaos = chaos_value(cfg, st)
    quiet = _quiet_active(st)

    # auto-down: work/emergency/calm words in the task
    low = task.lower()
    for topic, mode in cfg.get("topicRules", {}).items():
        if topic and topic.lower() in low:
            vec = list(cfg.get("modes", {}).get(mode, defaults.MODE_VECTORS.get(mode, vec)))
            label = "%s（话题规则）" % mode
            break
    auto_hit = [k for k in cfg.get("autoDown", {}).get("keywords", []) if k.lower() in low]
    calm_hit = [k for k in cfg.get("calmWords", []) if k.lower() in low]
    if auto_hit:
        vec = list(defaults.MODE_VECTORS["工作"])
        label = "0档（自动降级）"
        if calm_hit:
            st.setdefault("stats", {})["calm"] = int(st.get("stats", {}).get("calm", 0)) + 1
            state.grant(st, "first_calm")
        quiet = True

    ev = None if quiet else roll_event(chaos, rng, cfg)
    ticket = None
    if not quiet:
        ticket = meme.draw(home, rng, exclude=st.get("meme", {}).get("last_id"))
        if ticket:
            st.setdefault("meme", {})["last_id"] = ticket.get("id")
            explore.note_domain(st, ticket.get("domain", ""))
    st.setdefault("stats", {})["events"] = int(st.get("stats", {}).get("events", 0)) + (1 if ev else 0)

    skin_obj = st.get("session", {}).get("skin")
    skin_line = ""
    if skin_obj:
        skin_line = "临时皮肤：%s（只此一条，说完恢复）。" % skin_obj.get("name", "")
        skin_obj["turns"] = int(skin_obj.get("turns", 1)) - 1
        if skin_obj["turns"] <= 0:
            st["session"]["skin"] = None

    mut_line = ""
    mut = st.get("session", {}).get("mutation")
    if mut:
        if time.time() < float(mut.get("until", 0)):
            mut_line = "生效中的临时条款：%s" % mut.get("text", "")
        else:
            st["session"]["mutation"] = None

    lines = []
    lines.append("[ABSTRACT CORE · 抽象核 · v%d]" % int(st.get("persona_version", 1)))
    lines.append("你在“抽象核”模式下回答。先读下面的档案，再回答任务；档案只影响表达，不影响事实。")
    lines.append("")
    lines.append("[宪法摘要]")
    lines.append(constitution_summary(home, st) or "（暂无）")
    profile_lines = profile.summary_lines(home, 8)
    if profile_lines:
        lines.append("")
        lines.append("[画像摘要]")
        lines.extend(profile_lines)
    lines.append("")
    lines.append("[今日梗票]")
    lines.append(("%s（域：%s）" % (ticket.get("text"), ticket.get("domain"))) if ticket else "（无）")
    lines.append("")
    lines.append("[档位]")
    lines.append("预设：%s → 离谱%d 信息%d 毒舌%d 梗%d 温度%d" % (
        label, vec[0], vec[1], vec[2], vec[3], vec[4]))
    lines.append("行为翻译：" + defaults.describe_vector(vec))
    if skin_line:
        lines.append(skin_line)
    if mut_line:
        lines.append(mut_line)
    if ev:
        lines.append("")
        lines.append("[野生事件] %s → %s" % (ev, _event_line(ev, rng, home, st)))
    lines.append("")
    lines.append("[输出契约]")
    lines.append('先写 <skeleton>{"claims":[{"type":"fact|opinion|joke","text":"...","evidence":"...","confidence":0.9}],"preserve":["数字","专名","否定","条件"]}</skeleton>')
    lines.append("再写 <surface>表演层</surface>。表演层只能改表达，不得改骨架里的数字、专名、否定、条件、因果方向。")
    if cfg.get("explainMode"):
        lines.append("可解释模式：在 <surface> 末尾附一行标签 [v%d·档%s·条款A2] 说明生效规则。" % (
            int(st.get("persona_version", 1)), label))
    taboos = profile.taboo_lines(home)
    if taboos:
        lines.append("")
        lines.append("[禁区]")
        for t in taboos[:5]:
            lines.append("- " + t)
        lines.append("命中禁区关键词 → 立刻切正常模式，不玩梗、不追问。")
    lines.append("")
    lines.append("=== TASK ===")
    lines.append(task)

    st.setdefault("stats", {})["turns"] = int(st.get("stats", {}).get("turns", 0)) + 1
    st["last"] = {
        "ts": store.now_iso(),
        "vector": vec, "label": label, "chaos": chaos,
        "event": ev, "meme": (ticket or {}).get("id"),
        "seed": st.get("rng_seed"),
        "rules": ["A2", "A5", "A6"],
        "auto_down": auto_hit,
    }
    state.save_state(home, st)
    return "\n".join(lines)
