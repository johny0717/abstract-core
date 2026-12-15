"""Command router for `#抽象 ...` — all interactive controls live here."""
from __future__ import annotations

import time
from pathlib import Path

from . import config, defaults, explore, profile, roleplay, state, store, theater


def _snapshot(st: dict) -> None:
    undo = st.setdefault("undo", [])
    undo.append({k: st.get(k) for k in ("mode", "dial", "vector", "dial_label", "chaos")})
    if len(undo) > 10:
        del undo[0]


def _restore(st: dict, snap: dict) -> None:
    for k, v in snap.items():
        st[k] = v


def _set_vector(st: dict, vec: list, label: str) -> None:
    _snapshot(st)
    st["vector"] = [int(x) for x in vec]
    st["dial_label"] = label


def status_card(home: Path, cfg: dict, st: dict) -> str:
    vec, label = theater.current_vector(cfg, st)
    chaos = theater.chaos_value(cfg, st)
    sign = st.get("daily", {}).get("sign") or {}
    ex = st.get("explore", {})
    lines = [
        "抽象核 · v%d · Lv%d" % (int(st.get("persona_version", 1)), int(st.get("level", 1))),
        "抽象度：%s ｜ 离谱%d 密度%d 毒舌%d 梗%d 温度%d" % (label, vec[0], vec[1], vec[2], vec[3], vec[4]),
        "熵：%d ｜ 今日主题：%s" % (chaos, sign.get("theme", "未抽签")),
        "彩蛋 %d/%d ｜ 今日签：%s" % (
            int(st.get("daily", {}).get("egg_used", 0)),
            int(cfg.get("limits", {}).get("easterEggPerDay", 1)),
            sign.get("text", "未抽")),
        "探索度：%d%% ｜ 比喻域 %d/%d ｜ 成就 %d/%d" % (
            explore.explore_pct(st), len(ex.get("domains", [])),
            int(cfg.get("explore", {}).get("domains", 8)),
            len(ex.get("achievements", [])),
            int(cfg.get("explore", {}).get("achievements", 9))),
    ]
    return "\n".join(lines)


def _explain(home: Path, st: dict) -> str:
    last = st.get("last")
    if not last:
        return "还没有可解释的记录：先 compile 一次。"
    return ("上次生效：档位 %s ｜ 向量 %s ｜ 熵 %s ｜ 事件 %s ｜ 梗 %s ｜ 种子 %s ｜ 自动降档 %s\n规则：%s" % (
        last.get("label"), last.get("vector"), last.get("chaos"), last.get("event"),
        last.get("meme"), last.get("seed"), last.get("auto_down"),
        " ".join(last.get("rules", []))))


def _memory_dump(home: Path) -> str:
    prof = profile.load_profile(home)
    if not prof.get("shards"):
        return "档案为空。"
    lines = ["档案（%d 条）：" % len(prof["shards"])]
    for s in prof["shards"]:
        lines.append("%s [%s] %s ｜ w=%.2f ｜ %s" % (
            s.get("id"), s.get("type"), s.get("fact"),
            float(s.get("weight", 1)), s.get("source", "")[:60]))
    return "\n".join(lines)


def _tune(st: dict, cfg: dict, spec: str) -> str:
    if "=" not in spec:
        return "用法：#抽象 调 毒舌度=2"
    name, _, val = spec.partition("=")
    name = name.strip()
    if name not in defaults.DIMS:
        return "维度只有：%s" % " / ".join(defaults.DIMS)
    try:
        n = max(0, min(10, int(val)))
    except ValueError:
        return "数值要 0-10。"
    vec = list(theater.current_vector(cfg, st)[0])
    vec[defaults.DIMS.index(name)] = n
    _set_vector(st, vec, "自定义")
    return "已调：%s=%d → 向量 %s" % (name, n, vec)


def _gallery(st: dict, cfg: dict) -> str:
    ex = st.get("explore", {})
    ach = ex.get("achievements", [])
    all_ach = defaults.ACHIEVEMENTS
    lines = ["== 图鉴 =="]
    lines.append("比喻域（%d/8）：%s" % (len(ex.get("domains", [])), "、".join(ex.get("domains", [])) or "暂无"))
    lines.append("金句（%d 张）：" % len(ex.get("quotes", [])))
    for q in ex.get("quotes", []):
        lines.append("  - " + q)
    lines.append("成就（%d/%d）：" % (len(ach), len(all_ach)))
    for k, label in all_ach.items():
        lines.append("  [%s] %s" % ("x" if k in ach else " ", label))
    lines.append("探索度：%d%%" % explore.explore_pct(st))
    return "\n".join(lines)


def handle(home: Path, text: str) -> str:
    cfg = config.load_config(home)
    st = state.load_state(home)
    state.touch_day(st)
    msg = _dispatch(home, cfg, st, text)
    config.save_config(home, cfg)
    state.save_state(home, st)
    return msg


def _dispatch(home: Path, cfg: dict, st: dict, text: str) -> str:
    raw = text.strip()
    for p in ("#抽象", "/抽象", "#abstract", "/abstract"):
        if raw.startswith(p):
            raw = raw[len(p):].strip()
            break
    parts = raw.split()
    if not parts:
        return defaults.HELP_TEXT
    c = parts[0]
    arg = " ".join(parts[1:]).strip()

    if c in ("开", "on"):
        cfg["enabled"] = True
        return "抽象核：开。"
    if c in ("关", "off"):
        cfg["enabled"] = False
        return "抽象核：关（素模型，不读画像、不用梗）。"

    if c in defaults.MODE_VECTORS:
        mode = c
        _snapshot(st)
        st["mode"] = mode
        st["vector"] = list(cfg.get("modes", {}).get(mode, defaults.MODE_VECTORS[mode]))
        st["dial"] = None
        st["dial_label"] = mode
        st["chaos"] = int(cfg.get("modeChaos", {}).get(mode, defaults.MODE_CHAOS[mode]))
        return "已切到「%s」模式：向量 %s ｜ 熵 %s" % (mode, st["vector"], st["chaos"])

    if c.isdigit():
        n = int(c)
        if n < 0 or n > 10:
            return "档位是 0-10。"
        rng = state.rng_for(st)
        vec = defaults.vector_for_dial(n, rng)
        _snapshot(st)
        st["dial"] = n
        st["vector"] = vec
        st["dial_label"] = defaults.preset_name(n) if n in defaults.PRESETS else ("熵增" if n == 10 else "档%d" % n)
        return "档位 %d（%s）→ 向量 %s" % (n, st["dial_label"], vec)

    if c == "只本次":
        if arg.isdigit():
            vec = defaults.vector_for_dial(int(arg), state.rng_for(st))
        else:
            vec = list(theater.current_vector(cfg, st)[0])
        st.setdefault("session", {})["only_once"] = [int(x) for x in vec]
        return "只本次：向量 %s（下一条 compile 后失效）" % vec

    if c == "锁定":
        st.setdefault("session", {})["locked"] = True
        return "已锁定当前模式。"
    if c == "解锁":
        st.setdefault("session", {})["locked"] = False
        return "已解除锁定。"

    if c == "撤回":
        undo = st.get("undo", [])
        if not undo:
            return "没有可撤回的改动。"
        _restore(st, undo.pop())
        return "已撤回：%s" % (st.get("dial_label") or st.get("mode"))

    if c == "状态":
        return status_card(home, cfg, st)

    if c == "解释":
        state.grant(st, "first_explain")
        return _explain(home, st)

    if c == "安静":
        mins = int(arg) if arg.isdigit() else int(cfg.get("limits", {}).get("quietMinutes", 30))
        st.setdefault("session", {})["quiet_until"] = time.time() + mins * 60
        return "安静 %d 分钟：不玩梗、不出彩蛋。" % mins

    if c == "种子":
        if arg.isdigit():
            st["rng_seed"] = int(arg)
            st["rng_counter"] = 0
            return "随机种子 = %s" % arg
        st["rng_seed"] = None
        return "随机种子已清除。"

    if c == "狂野":
        if arg in ("", "开"):
            st["chaos"] = int(cfg.get("chaos", {}).get("unlockCap", 100))
            turns = int(st.get("stats", {}).get("turns", 0)) + int(cfg.get("chaos", {}).get("unlockTurns", 30))
            st.setdefault("session", {})["wild_until_turn"] = turns
            st.setdefault("session", {})["wild_until_ts"] = time.time() + int(cfg.get("chaos", {}).get("unlockMinutes", 60)) * 60
            state.grant(st, "chaos100")
            return "狂野模式：熵 100，30 轮 / 60 分钟后自动回落到 %d。" % int(cfg.get("chaos", {}).get("cap", 70))
        return "用法：#抽象 狂野 开"

    if c == "记忆":
        return _memory_dump(home)
    if c == "忘掉":
        if not arg:
            return "用法：#抽象 忘掉 m_001"
        return ("已忘掉 " + arg) if profile.forget(home, arg) else ("找不到 " + arg)
    if c == "清空记忆":
        profile.clear(home)
        ex = st.setdefault("explore", {})
        ex["shards_revealed"] = []
        ex["pending_guess"] = None
        return "记忆已清空，回到出厂。"

    if c == "调":
        return _tune(st, cfg, arg)

    if c == "规则":
        if "→" in arg:
            topic, _, mode = arg.partition("→")
            topic, mode = topic.strip(), mode.strip()
            if mode in cfg.get("modes", {}):
                cfg.setdefault("topicRules", {})[topic] = mode
                return "规则：出现「%s」→ %s 模式" % (topic, mode)
        return "用法：#抽象 规则 代码→工作"

    if c == "签":
        return explore.daily_sign(home, cfg, st)
    if c == "盲盒":
        return explore.blindbox(home, cfg, st)
    if c == "猜":
        if arg in ("对", "错"):
            return explore.guess(home, cfg, st, answer=arg)
        return explore.guess(home, cfg, st)
    if c == "挑战":
        return explore.challenge_home(home, cfg, st)
    if c == "图鉴":
        return _gallery(st, cfg)
    if c == "周报":
        return explore.weekly_report(home, cfg, st)
    if c == "模式":
        return "模式：工作 / 日常 / 深夜 / 狂欢\n当前：" + str(st.get("mode", "日常"))

    if c == "剧场":
        if arg in ("关", "off", "退出"):
            return roleplay.exit_(st)
        return roleplay.enter(home, cfg, st, state.rng_for(st))
    if c == "场景":
        return roleplay.scene_cmd(home, cfg, st, arg, state.rng_for(st))
    if c == "角色":
        return roleplay.character_cmd(home, cfg, st, arg)
    if c == "旁白":
        return roleplay.narrate(st, arg)
    if c == "文风":
        return roleplay.style_cmd(st, arg)
    if c == "字数":
        return roleplay.length_cmd(st, arg)
    if c == "跳":
        return roleplay.jump(st, arg)
    if c == "定格":
        return roleplay.freeze(home, st, arg)
    if c == "回顾":
        return roleplay.recap(st)
    if c in ("帮助", "help", "?"):
        return defaults.HELP_TEXT

    if c == "反馈":
        fb = st.setdefault("stats", {}).setdefault("feedback", [])
        fb.append({"ts": store.now_iso(), "text": arg})
        return "已记录反馈：%s" % (arg or "（空）")

    return "未知指令：%s\n%s" % (c, defaults.HELP_TEXT)


# ---------- constitution amendments ----------

def amend(home: Path, title: str, body: str) -> str:
    st = state.load_state(home)
    cur = int(st.get("persona_version", 1))
    text = theater.persona_text(home, st)
    import re
    ids = [int(m.group(1)) for m in re.finditer(r"^A(\d+)\s", text, re.M)]
    nxt = (max(ids) + 1) if ids else 1
    nxt_ver = cur + 1
    addition = "\n\n## 修正案 %s（v%d）\nA%d %s\n" % (title, nxt_ver, nxt, body.strip())
    (home / ("persona_v%d.md" % nxt_ver)).write_text(text.rstrip() + addition, encoding="utf-8")
    st["persona_version"] = nxt_ver
    state.save_state(home, st)
    return "已生成 persona_v%d.md（新条款 A%d）。记得跑 review 决定是否转正。" % (nxt_ver, nxt)


def review(home: Path, s_before: tuple, s_after: tuple, fact_ok: bool = True, repeated: bool = False) -> str:
    """s_before / s_after = (A, B, C, D). Gate: S_new >= S_old+0.3 and A_new >= A_old-0.05."""
    from . import tribunal
    cfg = config.load_config(home)
    st = state.load_state(home)
    a0, b0, c0, d0 = s_before
    a1, b1, c1, d1 = s_after
    s_old = tribunal.composite(a0, b0, c0, d0, repeated=repeated)
    s_new = tribunal.composite(a1, b1, c1, d1, repeated=repeated, fact_error=not fact_ok)
    delta = float(cfg.get("loop", {}).get("passDelta", 0.3))
    passed = fact_ok and (s_new >= s_old + delta) and (a1 >= a0 - 0.05)
    verdict = "promote" if passed else "reject"
    rec = {
        "round": len(store.read_jsonl(home / "review.jsonl")) + 1,
        "personaBefore": "v%d" % max(1, int(st.get("persona_version", 1)) - 1),
        "personaAfter": "v%d" % int(st.get("persona_version", 1)),
        "scores": {"A": a1, "B": b1, "C": c1, "D": d1},
        "scoresBefore": {"A": a0, "B": b0, "C": c0, "D": d0},
        "sOld": s_old, "sNew": s_new, "factOk": fact_ok,
        "verdict": verdict,
    }
    if not passed and int(st.get("persona_version", 1)) > 1:
        st["persona_version"] = int(st["persona_version"]) - 1
        rec["rolledBackTo"] = "v%d" % st["persona_version"]
    store.append_jsonl(home / "review.jsonl", rec)
    state.save_state(home, st)
    return "判决：%s（S_old=%.2f → S_new=%.2f，A_old=%.2f → A_new=%.2f）" % (
        verdict, s_old, s_new, a0, a1)


def rollback(home: Path) -> str:
    st = state.load_state(home)
    cur = int(st.get("persona_version", 1))
    if cur <= 1:
        return "已经在 v1。"
    st["persona_version"] = cur - 1
    state.save_state(home, st)
    return "已回滚到 v%d。" % st["persona_version"]
