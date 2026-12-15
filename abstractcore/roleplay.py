"""Immersive theater: scenes, character cards, director notes, RP events."""
from __future__ import annotations

import random
import time
from pathlib import Path

from . import defaults, store


def chars_path(home: Path) -> Path:
    return home / "characters.json"


def load_chars(home: Path) -> list:
    raw = store.read_json(chars_path(home), None)
    if not isinstance(raw, list) or not raw:
        raw = [dict(c) for c in defaults.RP_CHARACTERS]
        store.write_json(chars_path(home), raw)
    return raw


def save_chars(home: Path, chars: list) -> None:
    store.write_json(chars_path(home), chars)


def _next_char_id(chars: list) -> str:
    n = 0
    for c in chars:
        try:
            n = max(n, int(str(c.get("id", "c0")).split("_")[-1].lstrip("c") or 0))
        except ValueError:
            pass
    return "c%d" % (n + 1)


SCENE_CHAR = {"s1": "沈青禾", "s2": "陆沉", "s3": "阿澈"}


def _rp(st: dict) -> dict:
    return st.setdefault("roleplay", {"active": False, "scene": None, "active_char": None, "note": "", "log": []})


def _scene_line(scene: dict) -> str:
    return "%s ｜ %s ｜ %s ｜ %s ｜ 张力 %s/10" % (
        scene.get("name", "未命名场景"), scene.get("time", ""),
        scene.get("weather", ""), scene.get("mood", ""), scene.get("tension", 5))


def enter(home: Path, cfg: dict, st: dict, rng: random.Random | None = None) -> str:
    rp = _rp(st)
    rng = rng or random.Random()
    rp["active"] = True
    if not rp.get("scene"):
        rp["scene"] = dict(rng.choice(defaults.RP_SCENES))
    if not rp.get("active_char"):
        chars = load_chars(home)
        picked = SCENE_CHAR.get(str(rp["scene"].get("id", "")))
        names = [c.get("name") for c in chars]
        if not picked or picked not in names:
            picked = chars[0].get("name") if chars else None
        rp["active_char"] = picked
    return "沉浸剧场已开。\n场景：%s\n在场：%s\n直接说话或行动即可；`#抽象 剧场 关` 退出。" % (
        _scene_line(rp["scene"]), rp.get("active_char") or "（无）")


def exit_(st: dict) -> str:
    _rp(st)["active"] = False
    return "已退出沉浸剧场。"


def scene_cmd(home: Path, cfg: dict, st: dict, arg: str, rng: random.Random | None = None) -> str:
    rp = _rp(st)
    rng = rng or random.Random()
    arg = arg.strip()
    if not arg:
        scene = rp.get("scene")
        return ("当前场景：%s" % _scene_line(scene)) if scene else "还没有场景，发 `#抽象 场景 随机` 或描述一个。"
    if arg in ("随机", "重置", "换"):
        rp["scene"] = dict(rng.choice(defaults.RP_SCENES))
        picked = SCENE_CHAR.get(str(rp["scene"].get("id", "")))
        if picked:
            names = [c.get("name") for c in load_chars(home)]
            if picked in names:
                rp["active_char"] = picked
        _rp_log(st, "场景切换 → " + rp["scene"]["name"])
        return "场景已切换：%s" % _scene_line(rp["scene"])
    if "|" in arg:
        parts = [p.strip() for p in arg.split("|")]
        parts += [""] * (6 - len(parts))
        try:
            tension = int(parts[5]) if parts[5] else 5
        except ValueError:
            tension = 5
        rp["scene"] = {
            "id": "custom", "name": parts[0] or "自定义场景", "location": parts[1] or parts[0],
            "time": parts[2] or "现在", "weather": parts[3] or "—", "mood": parts[4] or "—",
            "tension": tension,
        }
    else:
        rp["scene"] = {
            "id": "custom", "name": arg[:24], "location": arg, "time": "现在",
            "weather": "—", "mood": "—", "tension": 5,
        }
    _rp_log(st, "场景设定 → " + rp["scene"]["name"])
    return "场景已设：%s" % _scene_line(rp["scene"])


def character_cmd(home: Path, cfg: dict, st: dict, arg: str) -> str:
    rp = _rp(st)
    chars = load_chars(home)
    arg = arg.strip()
    if not arg or arg in ("列表", "ls"):
        lines = ["角色（%d）：" % len(chars)]
        for c in chars:
            mark = "*" if c.get("name") == rp.get("active_char") else " "
            lines.append("%s %s ｜ %s ｜ 想要：%s" % (mark, c.get("name"), c.get("identity"), c.get("desire")))
        return "\n".join(lines)
    if arg.startswith("新"):
        body = arg[1:].strip(" ：:")
        parts = [p.strip() for p in body.replace(";", "；").split("；") if p.strip()]
        if not parts:
            return "用法：#抽象 角色 新 名字；身份；说话方式；想要什么；秘密；与你的关系"
        c = {
            "id": _next_char_id(chars), "name": parts[0],
            "identity": parts[1] if len(parts) > 1 else "神秘人",
            "voice": parts[2] if len(parts) > 2 else "说话直接",
            "desire": parts[3] if len(parts) > 3 else "未说出口",
            "secret": parts[4] if len(parts) > 4 else "有一个没告诉你的秘密",
            "relation": parts[5] if len(parts) > 5 else "刚认识",
        }
        chars.append(c)
        save_chars(home, chars)
        rp["active_char"] = c["name"]
        _rp_log(st, "新角色登场 → " + c["name"])
        return "已加入角色：%s（%s），并设为在场角色。" % (c["name"], c["identity"])
    if arg.startswith("换") or arg.startswith("选"):
        name = arg[1:].strip(" ：:")
        for c in chars:
            if c.get("name") == name:
                rp["active_char"] = name
                rp["scene"] = rp.get("scene") or dict(defaults.RP_SCENES[0])
                return "在场角色 → %s（%s）" % (name, c.get("identity"))
        return "没有这个角色：%s" % name
    if arg.startswith("删"):
        name = arg[1:].strip(" ：:")
        before = len(chars)
        chars = [c for c in chars if c.get("name") != name]
        if len(chars) == before:
            return "没有这个角色：%s" % name
        save_chars(home, chars)
        if rp.get("active_char") == name:
            rp["active_char"] = chars[0]["name"] if chars else None
        return "已删除角色：%s" % name
    # Bare name = switch
    for c in chars:
        if c.get("name") == arg:
            rp["active_char"] = arg
            return "在场角色 → %s" % arg
    return "用法：#抽象 角色 / 角色 换 <名> / 角色 新 名字；身份；说话方式；想要；秘密；关系"


def style_cmd(st: dict, arg: str) -> str:
    rp = _rp(st)
    arg = arg.strip()
    if not arg:
        return "当前文风：%s\n可选：%s" % (rp.get("style", "电影感"), " / ".join(defaults.RP_STYLES))
    if arg in defaults.RP_STYLES:
        rp["style"] = arg
        _rp_log(st, "文风 → " + arg)
        return "文风 → %s：%s" % (arg, defaults.RP_STYLES[arg])
    return "可选文风：" + " / ".join(defaults.RP_STYLES)


def length_cmd(st: dict, arg: str) -> str:
    rp = _rp(st)
    arg = arg.strip()
    try:
        n = int(arg)
    except ValueError:
        return "当前篇幅：约 %s 字/回合（3-5 段）。用法：#抽象 字数 800" % rp.get("length", 480)
    n = max(200, min(1200, n))
    rp["length"] = n
    _rp_log(st, "篇幅 → 每回合约 %d 字" % n)
    return "篇幅 → 每回合约 %d 字，分 3-5 段。" % n


def narrate(st: dict, text: str) -> str:
    rp = _rp(st)
    rp["note"] = (rp.get("note", "") + " " + text).strip() if text else ""
    _rp_log(st, "导演提示：" + text[:120])
    if not text:
        rp["note"] = ""
        return "导演提示已清空。"
    return "导演提示已记下（下一轮生效）：%s" % text


def jump(st: dict, text: str) -> str:
    rp = _rp(st)
    scene = rp.get("scene") or dict(defaults.RP_SCENES[0])
    if text:
        scene["time"] = text[:40]
        _rp_log(st, "时间跳跃 → " + text[:40])
        return "时间已跳到：%s" % text[:40]
    return "用法：#抽象 跳 凌晨三点"


def freeze(home: Path, st: dict, text: str) -> str:
    rp = _rp(st)
    scene = rp.get("scene") or {}
    line = text.strip() if text.strip() else _scene_line(scene)
    from . import explore
    explore.append_collection(home, "名场面", "[%s] %s" % (scene.get("name", "剧场"), line))
    _rp_log(st, "定格：" + line[:100])
    return "已定格到收集页：%s" % line


def recap(st: dict) -> str:
    rp = _rp(st)
    log = rp.get("log", [])
    if not log:
        return "还没有剧场记录。"
    lines = ["== 剧场回顾 =="]
    for item in log[-12:]:
        lines.append("- " + item)
    return "\n".join(lines)


def _rp_log(st: dict, text: str) -> None:
    rp = _rp(st)
    rp.setdefault("log", []).append("%s %s" % (store.now_iso()[11:19], text))
    if len(rp["log"]) > 200:
        del rp["log"][:100]


def rp_event(rng: random.Random, chaos: int) -> str:
    chaos = max(0, min(100, int(chaos)))
    p = (chaos / 100.0) ** 1.5 * 0.35
    if rng.random() >= p:
        return ""
    return rng.choice(defaults.RP_EVENTS)


def render_block(home: Path, cfg: dict, st: dict, rng: random.Random) -> str:
    rp = _rp(st)
    scene = rp.get("scene") or dict(defaults.RP_SCENES[0])
    chars = load_chars(home)
    active_name = rp.get("active_char")
    active = None
    for c in chars:
        if c.get("name") == active_name:
            active = c
            break
    if active is None and chars:
        active = chars[0]
        rp["active_char"] = active.get("name")

    lines = []
    lines.append("[沉浸剧场 · 本轮优先级最高]")
    lines.append(defaults.RP_STYLE)
    style = rp.get("style") or "电影感"
    lines.append("")
    lines.append("【文风】%s：%s" % (style, defaults.RP_STYLES.get(style, "")))
    lines.append("【篇幅】约 %s 字，分 3-5 段。" % int(rp.get("length", 480)))
    lines.append("")
    lines.append("【场景】%s" % scene.get("name", ""))
    lines.append("地点：%s" % scene.get("location", ""))
    lines.append("时间：%s ｜ 天气：%s ｜ 氛围：%s ｜ 张力：%s/10" % (
        scene.get("time", ""), scene.get("weather", ""), scene.get("mood", ""), scene.get("tension", 5)))
    if active:
        lines.append("")
        lines.append("【在场角色】")
        lines.append("- %s（%s）" % (active.get("name"), active.get("identity")))
        lines.append("  说话方式：%s" % active.get("voice"))
        lines.append("  想要：%s" % active.get("desire"))
        lines.append("  秘密（不要主动全说）：%s" % active.get("secret"))
        lines.append("  与「你」的关系：%s" % active.get("relation"))
        others = [c.get("name") for c in chars if c.get("name") != active.get("name")]
        if others:
            lines.append("  其他角色（不在场，除非剧情需要）：%s" % "、".join(others))
    note = rp.get("note", "")
    if note:
        lines.append("")
        lines.append("【导演提示】%s" % note)
        rp["note"] = ""
    ev = rp_event(rng, int(st.get("chaos") if st.get("chaos") is not None else cfg.get("chaos", {}).get("value", 30)))
    if ev:
        lines.append("")
        lines.append("【本回合剧情事件（自然地写进去，不要生硬）】%s" % ev)
    return "\n".join(lines)
