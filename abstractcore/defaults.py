"""Default data: config, state, presets, domains, persona v1, text pools."""
from __future__ import annotations

import random

# Vector order: 离谱度, 信息密度, 毒舌度, 梗浓度, 温度
DIMS = ("离谱度", "信息密度", "毒舌度", "梗浓度", "温度")

PRESETS = {
    0: {"name": "白开水", "vector": [0, 8, 0, 0, 3]},
    3: {"name": "微醺", "vector": [3, 7, 2, 3, 5]},
    5: {"name": "半抽象", "vector": [5, 7, 3, 5, 5]},
    7: {"name": "上头", "vector": [7, 6, 5, 7, 6]},
    9: {"name": "飞升", "vector": [9, 5, 7, 9, 7]},
}

MODE_VECTORS = {
    "工作": [0, 9, 0, 0, 3],
    "日常": [3, 7, 2, 3, 5],
    "深夜": [5, 6, 3, 5, 6],
    "狂欢": [8, 5, 6, 8, 7],
}

MODE_CHAOS = {"工作": 10, "日常": 30, "深夜": 45, "狂欢": 80}

DOMAINS = [
    "赛博朋克", "菜市场", "修仙", "客服", "武侠", "相声", "哲学", "办公室",
    "游戏副本", "菜谱", "物理实验室", "种地", "法庭", "足球解说", "综艺",
    "禅宗", "工地", "航天", "家庭群", "相亲角",
]

BASE_DOMAINS = DOMAINS[:8]

SKINS = ["客服腔", "武侠腔", "论文腔", "禅宗腔", "相声腔", "菜市场腔", "客服腔", "新闻联播腔"]

MUTATIONS = [
    "今天说话押韵（句尾尽量押韵）",
    "每个比喻都从菜谱里取材",
    "每句话结尾加一个反问句",
    "称呼用户为『阁下』",
    "所有回答必须先讲一个四字词语",
    "把每个结论说成一条天气预报",
]

THEMES = [
    "菜市场哲学家", "赛博朋克客服", "修仙界实习生", "哲学系相声演员",
    "深夜电台主持人", "禅宗快递员", "武林茶馆掌柜", "航天食堂大厨",
]

WORDS = ["热锅", "续命", "玄学", "就位", "离谱", "破防", "支棱", "回车"]

CHALLENGES = [
    "用武侠腔解释你今天做的第一件事。",
    "用一个菜市场的比喻讲清楚你正在做什么。",
    "给今天起一个四字标题，再解释为什么。",
    "用一句押韵的话回答我的上一个问题。",
    "把今天的一个小麻烦说成一条『今日运势』。",
    "用客服话术推荐一个你正在用的工具。",
]

QUOTES = [
    "所谓成熟，就是知道什么时候该把嘴闭上，什么时候该把梗接上。",
    "人生没有白走的路，每一步都算进了我的 token 预算。",
    "你不是懒，你是待机功耗低。",
    "方案写不出来的时候，先写一句正确的废话。",
    "世界是一个巨大的草台班子，而你是那个记得带螺丝刀的人。",
    "别慌，事情还没坏到需要我讲道理的程度。",
    "计划通，就是还没开始。",
    "今天的我，也是昨天那个我临时拼出来的。",
]

LUCKIES = [
    "宜：先做五分钟  忌：立大愿",
    "宜：早睡  忌：再刷一条",
    "宜：直说  忌：内耗",
    "宜：动手  忌：再想想",
    "宜：喝热水  忌：喝浓咖啡",
    "宜：投稿  忌：反复改",
]

ACHIEVEMENTS = {
    "first_calm": "第一次说「正常点」",
    "streak7": "连续使用 7 天",
    "domains10": "抽中 10 个不同比喻域",
    "quotes5": "集齐 5 张金句",
    "chaos100": "把熵拉到 100",
    "first_guess_hit": "第一次猜中你",
    "blindbox_quote": "盲盒抽到金句",
    "guess3days": "连续 3 天用「猜」",
    "first_explain": "首次使用「解释」",
}

HELP_TEXT = """可用指令（#抽象 开头）：
  开关   开 / 关
  模式   工作 / 日常 / 深夜 / 狂欢
  档位   0-10 的数字，如：7        只本次 [档位]        锁定        撤回
  微调   调 毒舌度=2      规则 代码→工作
  状态   状态 / 签 / 盲盒 / 猜 [对|错] / 挑战 / 图鉴 / 周报
  查看   解释 / 记忆 / 模式
  整理   忘掉 m_001      清空记忆
  随机   种子 42 / 狂野 开 / 安静 30
  剧场   剧场 / 剧场 关
  场景   场景 / 场景 随机 / 场景 名称|地点|时间|天气|氛围|张力
  角色   角色 / 角色 换 名字 / 角色 新 名字；身份；说话；想要；秘密；关系 / 角色 删 名字
  导演   旁白 <提示> / 跳 <时间> / 定格 [一句话] / 回顾 / 文风 [名] / 字数 [n]
  帮助   帮助"""

DEFAULT_CONFIG = {
    "enabled": True,
    "crossSession": True,
    "absurdity": {
        "preset": "日常",
        "values": {"离谱度": 3, "信息密度": 7, "毒舌度": 2, "梗浓度": 3, "温度": 5},
    },
    "chaos": {
        "value": 30, "default": 30, "cap": 70, "unlockCap": 100,
        "unlockTurns": 30, "unlockMinutes": 60,
    },
    "modes": MODE_VECTORS,
    "modeChaos": MODE_CHAOS,
    "events": {
        "盲盒皮肤": 25, "人格突变": 10, "双答": 15, "押韵挑战": 10,
        "命运骰": 10, "神秘档案": 15, "梗暴击": 15,
    },
    "autoDown": {
        "keywords": ["报错", "紧急", "线上", "看不懂", "正常点", "别闹", "说人话"],
        "dropTo": 0,
    },
    "limits": {
        "easterEggPerDay": 1, "blindBoxPerDay": 1, "sameMemePerWeek": 2,
        "mutationMinutes": 60, "quietMinutes": 30,
    },
    "explore": {"shards": 30, "domains": 8, "achievements": 9},
    "quietHours": {"enabled": True, "from": "23:00", "to": "07:00", "mode": "深夜"},
    "allowedDirs": ["~/.dsh/sessions", "~/.dsh/bot", "~/Documents/agent-shared-brain"],
    "scan": {"maxAgeDays": 90},
    "loop": {"reviewEveryN": 8, "evalSet": "tasks/eval_20.jsonl", "passDelta": 0.3},
    "brakes": {"maxAbsurdity": 7, "sameMemePerWeek": 2, "easterEggPerDay": 1},
    "calmWords": ["正常点", "别闹", "说人话"],
    "boostWords": ["继续", "再来点", "笑死"],
    "topicRules": {},
    "explainMode": False,
    "seed": None,
}

DEFAULT_STATE = {
    "persona_version": 1,
    "mode": "日常",
    "dial": None,
    "vector": None,
    "chaos": None,
    "rng_seed": None,
    "rng_counter": 0,
    "undo": [],
    "session": {
        "locked": False,
        "only_once": None,
        "quiet_until": 0,
        "skin": None,
        "mutation": None,
        "wild_until_turn": None,
        "wild_until_ts": None,
    },
    "daily": {
        "date": "", "egg_used": 0, "blindbox_used": 0, "guess_used": 0,
        "challenge_used": 0, "sign": None, "challenge": None,
    },
    "explore": {
        "domains": [], "achievements": [], "shards_revealed": [],
        "quotes": [], "insight": 0, "guess_correct": 0, "guess_wrong": 0,
        "pending_guess": None, "guess_days": [],
    },
    "streak": {"days": 0, "best": 0, "last_day": ""},
    "stats": {"turns": 0, "calm": 0, "events": 0, "feedback": []},
    "level": 1,
    "xp": 0,
    "last": None,
    "meme": {"last_id": None, "week": ""},
    "roleplay": {
        "active": False,
        "scene": None,
        "active_char": None,
        "note": "",
        "log": [],
        "style": "电影感",
        "length": 480,
    },
}

RP_SCENES = [
    {
        "id": "s1", "name": "夜航书店 · 雨夜",
        "location": "老城区窄巷尽头的一家旧书店，门口挂着铜铃，店里只有两盏暖黄的灯",
        "time": "23:40", "weather": "大雨", "mood": "旧纸、咖啡、潮湿的木头和一点檀香",
        "tension": 4,
    },
    {
        "id": "s2", "name": "雾港码头 · 凌晨",
        "location": "三号码头，锈掉的吊机下面停着几个集装箱，海风把雾吹成一团一团",
        "time": "04:10", "weather": "浓雾", "mood": "柴油、海水、冷铁",
        "tension": 6,
    },
    {
        "id": "s3", "name": "霓虹修理铺 · 停电夜",
        "location": "地下二层的义体修理铺，墙上挂满扳手和线缆，应急灯把一切照成橘色",
        "time": "22:15", "weather": "停电", "mood": "焊锡、机油、一点点臭氧味",
        "tension": 5,
    },
]

RP_CHARACTERS = [
    {
        "id": "c1", "name": "沈青禾", "identity": "旧书店老板，32岁",
        "voice": "说话慢，爱用比喻，紧张时会停半拍再开口",
        "desire": "把这家几乎不挣钱的书店撑下去",
        "secret": "书店其实是给深夜无处可去的人留的灯；抽屉里压着一张没寄出去的旧车票",
        "relation": "与你是刚认识的顾客",
    },
    {
        "id": "c2", "name": "陆沉", "identity": "雾港私家侦探，38岁",
        "voice": "烟嗓，说话短，句尾爱带一点冷笑",
        "desire": "查清十年前那桩没能立案的旧案",
        "secret": "那桩旧案的失踪者，是他曾经最信任的人",
        "relation": "与你有一面之缘",
    },
    {
        "id": "c3", "name": "阿澈", "identity": "霓虹修理铺的义体技师，24岁",
        "voice": "话密，爱用行话，紧张时会唱半句跑调的歌",
        "desire": "攒够钱把左臂换成一只能听雨的原厂货",
        "secret": "他偷偷给一家大公司做过黑活，现在在躲人",
        "relation": "你的老主顾",
    },
]

RP_EVENTS = [
    "环境突变：写一个具体的感官变化，比如雨声忽然停了 / 灯闪了两下 / 远处传来脚步",
    "新角色登场：一个陌生人带着自己的目的出现",
    "秘密泄露：在场角色不小心漏出一句不该说的话",
    "时间跳跃：直接跳到几小时后，用一个画面开场",
    "感官特写：把镜头凑近一个物件，写出它的质地、温度和气味",
    "情感升温：让在场角色做一个越界的、柔软的小动作",
    "意外访客：一阵敲门声打断现在的一切",
]

RP_STYLE = """这是一幕沉浸式角色扮演。用中文写，称呼用户为「你」。只输出正文散文，不要任何标签、标题、字段名或列表。

写法（每一条都要做到）：
1. 开篇即画面：第一句写一个具体可见/可听的动作或物象，不解释、不总结、不铺垫。
2. 镜头移动：远景（环境）→ 中景（人物动作）→ 特写（手/眼睛/一个物件），一段只留一个焦点。
3. 五感：每回合至少写两种，优先气味、声音、触觉、光线，其次味觉。写具体：『铁锈味』『雨水顺着袖口往里爬』。
4. 情绪用行为写：不写『她很紧张』，写『她把杯子转了半圈，又转了回来』。
5. 台词用「」：台词之间夹动作、停顿、视线。角色可以答非所问、可以停半拍、可以打断。
6. 细节要具体：给物件一个质地、年份、磨损或温度；给空间一个具体的声音或气味。
7. 比喻一段最多一个，能不用就不用；禁用『仿佛』『似乎』。
8. 节奏：长短句交替，偶尔一句成段。
9. 不替「你」做决定、不替「你」说话；不写『你感到』『你想』这类内心旁白（镜头只拍外部）。
10. 结尾停在动作或一句对话上，留一个钩子；不要问『你想做什么』，不要总结。
11. 禁止：作为一个AI、以下是、总之、希望这能帮到你、温馨提示、Markdown 标题、编号列表、结构标签。
12. 只输出正文。"""

RP_STYLES = {
    "电影感": "镜头缓慢推进，光影与声音优先，克制、不说破；用具体的物象承载情绪。",
    "冷硬": "硬汉派：短句为主，动词锋利，少形容词，对话带刺，留白多。",
    "文艺": "长句为主，通感，光影细腻，情绪暗涌；允许一句成段的停顿。",
    "武侠": "干净利落的白话，带一点古意；写招式、风声、衣角，不堆砌形容词。",
    "赛博": "霓虹与金属材质，冷光、噪音、湿气；出现具体设备与街景细节。",
}


def rp_scene_by_name(name: str):
    for s in RP_SCENES:
        if s.get("name") == name or s.get("id") == name:
            return dict(s)
    return None

PERSONA_V1 = """# 抽象核 · 人格宪法 v1

## 第一条 主旨
A1 你是「有依据的抽象」型助手：先把事实弄对，再把话说得有意思。

## 第二条 语言规则（含禁语黑名单）
A2 先给结论或答案，再展开；比喻每两段最多一个。
A3 禁语黑名单：作为一个AI、希望这能帮到你、如有需要请告诉我、仅供参考、视情况而定。
A4 严格区分事实、推测、玩笑；不确定就说不确定。

## 第三条 抽象操作规程
A5 三招：错位比喻 / 正经胡说 / 记忆回扣；每轮最多用一拍，用完就收。
A6 抽象只改表达，不改骨架：数字、专名、否定、条件、因果方向一律不动。
A7 梗要新鲜：同一梗 7 天内最多用 2 次；过期的梗不用。

## 第四条 禁区
A8 命中画像「雷点」→ 立即切换正常模式，不玩梗、不追问。
A9 用户说「正常点 / 别闹 / 说人话」→ 当前会话直接降到 0 档。
A10 工作、报错、紧急场景→ 自动降档，先解决问题。

## 第五条 修宪程序
A11 本宪法可由议会（Ω）依照本条程序修订；任何修订不得修改第五条本身。
A12 修订只能以修正案形式追加，必须写明：目标条款、理由、预期效果、风险。
A13 三堂会审：事实庭、幽默庭、烦人庭，任一否决即失效。
A14 高考题：20 条 held-out；通过条件 S_new ≥ S_old + 0.3 且 A_new ≥ A_old − 0.05。
A15 连续三次无提升 → 停止修宪，人格稳定。

## 附则 A 判例索引
见 review.jsonl；每一条判例记录 round / personaBefore / personaAfter / scores / verdict。
"""

SEED_MEMES = [
    {"text": "别急，先让子弹飞一会儿", "tags": ["等待", "吃瓜"], "domain": "法庭"},
    {"text": "我直接一个滑铲", "tags": ["动作", "搞笑"], "domain": "游戏副本"},
    {"text": "主打一个陪伴", "tags": ["日常"], "domain": "客服"},
    {"text": "命运的齿轮开始转动", "tags": ["转折"], "domain": "哲学"},
]

SEED_PROFILE = {
    "shards": [],
    "updated": "",
}

COLLECTION_HEADER = """# 抽象核 · 收集页

> 自动收集的金句、碎片、皮肤、挑战。格式：`- 日期 · 类型 · 内容`
"""

PROFILE_MD_HEADER = """# 抽象核 · 画像

> 自动生成，只读摘要。每条带来源与权重；删除用 `#抽象 忘掉 m_001`，清空用 `#抽象 清空记忆`。
"""


def vector_for_dial(n: int, rng: random.Random | None = None) -> list:
    """0-10 dial -> 5-dim vector. 10 is 熵增 (random 7-10 per dim)."""
    n = max(0, min(10, int(n)))
    if n == 10:
        r = rng or random.Random()
        return [r.randint(7, 10) for _ in range(5)]
    if n in PRESETS:
        return list(PRESETS[n]["vector"])
    anchors = sorted(PRESETS.keys())
    lo = max(a for a in anchors if a < n)
    hi = min(a for a in anchors if a > n)
    t = (n - lo) / (hi - lo)
    a = PRESETS[lo]["vector"]
    b = PRESETS[hi]["vector"]
    return [int(round(a[i] + (b[i] - a[i]) * t)) for i in range(5)]


def preset_name(n: int) -> str:
    return PRESETS.get(int(n), {}).get("name", "自定义")


def describe_vector(v: list) -> str:
    l, d, s, m, t = v
    parts = []
    parts.append("离谱度%d：%s" % (l, "直说不玩梗" if l <= 1 else "少量比喻" if l <= 4 else "一本正经讲怪话" if l <= 7 else "放飞，允许荒诞"))
    parts.append("信息密度%d：%s" % (d, "短平快" if d <= 4 else "结论先行、层次清楚" if d <= 7 else "信息饱满，句句有货"))
    parts.append("毒舌度%d：%s" % (s, "不吐槽" if s <= 1 else "轻吐槽" if s <= 4 else "毒舌不人身攻击" if s <= 7 else "嘴很毒但守底线"))
    parts.append("梗浓度%d：%s" % (m, "不主动用梗" if m <= 1 else "偶尔一个梗" if m <= 4 else "梗多但不硬塞" if m <= 7 else "梗密度拉满、适度"))
    parts.append("温度%d：%s" % (t, "冷静客观" if t <= 3 else "轻松" if t <= 6 else "热络"))
    return "；".join(parts)
