"""Tribunal: score card, composite S, three fixed critics, promotion gate."""
from __future__ import annotations

CRITICS = {
    "老教授": "事实庭：丢了数字/否定/条件/专名，或事实错误 → 否决",
    "脱口秀编剧": "幽默庭：B 分不升 → 否决",
    "你妈": "烦人庭：D 分下降 → 否决",
}


def composite(a: float, b: float, c: float, d: float,
              repeated: bool = False, fact_error: bool = False) -> float:
    """S = 0.40*A + 0.30*B + 0.20*C + 0.10*D; penalties: repeat -0.5, fact error -1.0."""
    s = 0.40 * a + 0.30 * b + 0.20 * c + 0.10 * d
    if repeated:
        s -= 0.5
    if fact_error:
        s -= 1.0
    return round(s, 3)


def critics(before: dict, after: dict) -> dict:
    """before/after = {A,B,C,D}. Returns {critic: {pass, reason}}."""
    out = {}
    prof_ok = (after.get("A", 0) >= before.get("A", 0) - 0.05)
    out["老教授"] = {"pass": bool(prof_ok), "reason": "A %.2f -> %.2f" % (before.get("A", 0), after.get("A", 0))}
    funny_ok = after.get("B", 0) > before.get("B", 0)
    out["脱口秀编剧"] = {"pass": bool(funny_ok), "reason": "B %.2f -> %.2f" % (before.get("B", 0), after.get("B", 0))}
    calm_ok = after.get("D", 0) >= before.get("D", 0)
    out["你妈"] = {"pass": bool(calm_ok), "reason": "D %.2f -> %.2f" % (before.get("D", 0), after.get("D", 0))}
    return out


def gate(s_old: float, s_new: float, a_old: float, a_new: float,
         delta: float = 0.3, tol: float = 0.05, fact_ok: bool = True) -> bool:
    return bool(fact_ok and s_new >= s_old + delta and a_new >= a_old - tol)


def verdict(before: dict, after: dict, delta: float = 0.3, fact_ok: bool = True, repeated: bool = False) -> dict:
    s_old = composite(before["A"], before["B"], before["C"], before["D"], repeated=repeated)
    s_new = composite(after["A"], after["B"], after["C"], after["D"], repeated=repeated, fact_error=not fact_ok)
    trio = critics(before, after)
    passed = gate(s_old, s_new, before["A"], after["A"], delta=delta, fact_ok=fact_ok) and all(c["pass"] for c in trio.values())
    return {"sOld": s_old, "sNew": s_new, "critics": trio, "passed": bool(passed)}
