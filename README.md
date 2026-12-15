# 抽象核 · AbstractCore

> 给任何 AI 穿一件会自己长大的皮：跨会话画像、活宪法人格、可控的熵引擎、好奇心系统。

**一句话**：档案员读你授权过的记录 → 造型师把 AI 的腔调整成你的口味 → 审判庭打分 → 议会按「活宪法」逐版修宪。全部是本地纯文本文件，任何模型、任何聊天窗口都能用。

```
授权目录 ──▶ 档案馆 ──▶ profile（你是谁 / 爱聊啥 / 什么腔调）
                              │
每 N 轮 / 手动 ──▶ 议会(Ω) ◀── 对话记录
                   │ 修宪提案
                   ▼
           persona_vN.md ──▶ 剧场 ──▶ 拼进每次对话的 prelude
                                   ▲
                         梗库 + 五维档位 + 熵引擎 + 开关
```

---

## 特性

- **跨会话默认开启，随时可关**：`#抽象 关` 立刻回素模型；`#抽象 清空记忆` 一键出厂。
- **五维抽象度**：离谱度 / 信息密度 / 毒舌度 / 梗浓度 / 温度，各 0–10；4 档模式 + 0–10 档位 + 单维微调。
- **可控的混乱**：熵 `chaos` 0–100（默认 30，上限 70，`#抽象 狂野 开` 解锁 100，30 轮 / 60 分钟自动收回），七种野生事件按公式触发。
- **事实与风格分离**：每条回答先 `<skeleton>` 事实骨架、再 `<surface>` 表演层；数字、专名、否定、条件、因果方向不得改。
- **活宪法**：人格是带条款编号 `A1..An` 的 Markdown，有修正案、判例、回滚；第五条写死修宪程序且"不得修改第五条本身"。
- **画像带权重与半衰期**：`w' = w * exp(-Δt / halfLifeDays)`，被反复看到加固，久不出现衰减，雷点永久钉死。
- **梗的一生**：trial → hot → tired → dead 状态机，带命中率、TTL、加权抽签。
- **好奇心系统**：每日签、盲盒、猜猜、挑战、图鉴、周报、探索度、9 个隐藏成就。
- **三堂会审 + 高考题**：老教授 / 脱口秀编剧 / 你妈 独立否决；新宪法须 `S_new ≥ S_old + 0.3` 且 `A_new ≥ A_old − 0.05` 才转正，否则回滚。
- **零第三方依赖**：Python 3.10+ 标准库；`.zstd` 会话在 3.14+ 用标准库 `compression.zstd`（旧版本装 `zstandard` 可选）。

---

## 30 秒上手

```bash
# 安装（可编辑安装会带上 abstractcore 命令）
pip install -e .

# 初始化数据目录（默认 ~/.dsh/abstract-core，可用 --home 或 ABSTRACT_CORE_HOME 改）
abstractcore init

# 看人格卡
abstractcore status

# 扫描授权目录，建画像
abstractcore scan
abstractcore profile

# 切档
abstractcore cmd "#抽象 7"
abstractcore cmd "#抽象 状态"
abstractcore cmd "#抽象 签"
abstractcore cmd "#抽象 盲盒"

# 编译一次对话前缀，把输出整段贴进任意 LLM
abstractcore compile "用一句话解释什么是递归"
```

不想装包也可以直接跑：

```bash
python -m abstractcore.cli init
python -m abstractcore.cli compile "你的任务"
```

---

## `#抽象` 指令表

| 指令 | 作用 |
|---|---|
| `#抽象 开` / `#抽象 关` | 总开关（关掉后 compile 只输出任务） |
| `#抽象 工作` / `日常` / `深夜` / `狂欢` | 四档模式（同时设向量 + 熵） |
| `#抽象 0` .. `#抽象 10` | 设档位（0 白开水 / 3 微醺 / 5 半抽象 / 7 上头 / 9 飞升 / 10 熵增） |
| `#抽象 只本次 [档位]` | 下一条 compile 后失效 |
| `#抽象 锁定` / `#抽象 解锁` | 锁当前模式 |
| `#抽象 撤回` | 回退上一次模式/档位改动 |
| `#抽象 状态` | 人格卡（版本/等级/五维/熵/今日主题/彩蛋/探索度） |
| `#抽象 解释` | 上一条的向量、熵、事件、梗、种子、规则 |
| `#抽象 安静 30` | 30 分钟不玩梗、不出彩蛋 |
| `#抽象 种子 42` | 固定随机种子（可复现） |
| `#抽象 狂野 开` | 解锁熵到 100（30 轮 / 60 分钟） |
| `#抽象 调 毒舌度=2` | 单维微调 |
| `#抽象 规则 代码→工作` | 话题规则：任务含「代码」时走工作模式 |
| `#抽象 签` / `盲盒` / `猜 [对\|错]` / `挑战` / `图鉴` / `周报` | 好奇心系统 |
| `#抽象 记忆` / `忘掉 m_001` / `清空记忆` | 查看 / 删除 / 清空画像 |
| `#抽象 反馈 好笑` | 记一条反馈 |

模式与向量：

| 模式 | 离谱 | 密度 | 毒舌 | 梗 | 温度 | 熵 |
|---|---|---|---|---|---|---|
| 工作 | 0 | 9 | 0 | 0 | 3 | 10 |
| 日常 | 3 | 7 | 2 | 3 | 5 | 30 |
| 深夜 | 5 | 6 | 3 | 5 | 6 | 45 |
| 狂欢 | 8 | 5 | 6 | 8 | 7 | 80 |

自动降档：任务里出现 `报错 / 紧急 / 线上 / 看不懂 / 正常点 / 别闹 / 说人话` → 本条按 0 档执行；`normal` 词命中还会记一次负信号（`stats.calm`），首次记成就 `first_calm`。

熵引擎：事件触发概率 `P = (chaos/100)^1.5 × 0.30`；事件权重 `盲盒皮肤25 / 人格突变10 / 双答15 / 押韵挑战10 / 命运骰10 / 神秘档案15 / 梗暴击15`。

---

## 沉浸剧场（角色扮演模式）

`#抽象 剧场` 进入沉浸模式：编译出来的 prelude 换成 `[沉浸剧场]` 区块，不再输出 `<skeleton>/<surface>`，模型直接写 250–500 字中文散文（第二人称「你」）。

强制文风：第一句就是画面；五感至少两种；具体名词+动词；角色台词用「」并夹动作；不替「你」做决定；结尾停在动作或一句对话上；禁「作为一个AI / 以下是 / 总之 / 温馨提示」等。

内置 3 个场景 + 3 个角色（`characters.json`，可增删改）：

| 场景 | 在场角色 | 秘密钩子 |
|---|---|---|
| 夜航书店 · 雨夜（23:40 大雨） | 沈青禾 · 旧书店老板 | 书店是给深夜无处可去的人留的灯；抽屉压着一张旧车票 |
| 雾港码头 · 凌晨（04:10 浓雾） | 陆沉 · 私家侦探 | 旧案的失踪者是他曾经最信任的人 |
| 霓虹修理铺 · 停电夜（22:15） | 阿澈 · 义体技师 | 给大公司做过黑活，在躲人 |

```bash
abstractcore cmd "#抽象 剧场"              # 进入（自动配场景 + 在场角色）
abstractcore cmd "#抽象 场景"              # 看当前场景
abstractcore cmd "#抽象 场景 随机"          # 换一个内置场景
abstractcore cmd "#抽象 场景 老茶馆|二楼雅座|14:00|晴|茶香|6"
abstractcore cmd "#抽象 角色"              # 角色列表
abstractcore cmd "#抽象 角色 新 小二；茶楼跑堂；话多；攒钱；其实是卧底；刚认识"
abstractcore cmd "#抽象 角色 换 陆沉"
abstractcore cmd "#抽象 旁白 有人在外面敲门"  # 导演提示，下一轮生效
abstractcore cmd "#抽象 跳 凌晨三点"        # 时间跳跃
abstractcore cmd "#抽象 定格 他说完就低头擦杯子"  # 名场面 → collection.md
abstractcore cmd "#抽象 回顾"              # 最近 12 条剧场记录
abstractcore cmd "#抽象 剧场 关"            # 退出，回到抽象/普通模式
```

剧场模式下，熵引擎换成 7 种剧情事件（环境突变 / 新角色登场 / 秘密泄露 / 时间跳跃 / 感官特写 / 情感升温 / 意外访客），概率 `P = (chaos/100)^1.5 × 0.35`，由 `#抽象 7` / `#抽象 狂野 开` 控制。

---

## 数据文件（默认 `~/.dsh/abstract-core/`）

| 文件 | 内容 |
|---|---|
| `config.json` | 开关、五维值、熵、模式、事件权重、白名单、限制、安静时段 |
| `state.json` | 当前档位、模式、等级 xp、streak、每日计数、探索度、上次 trace |
| `profile.json` / `profile.md` | 记忆碎片（权重/半衰期/来源）+ 人读摘要 |
| `sources.json` / `sessions_index.jsonl` | 扫描水位（mtime+size 增量） |
| `persona_v1.md …` | 活宪法版本；当前版本号在 `state.persona_version` |
| `meme_bank.jsonl` | 梗库（状态机 + 命中率 + TTL） |
| `review.jsonl` | 每次修宪判决（分/分数/verdict/回滚） |
| `collection.md` | 收集页（金句/碎片/皮肤/挑战） |
| `tasks/eval_20.jsonl` | 20 道 held-out 高考题（不参与调参） |

授权目录默认：`~/.dsh/sessions`、`~/.dsh/bot`、`~/Documents/agent-shared-brain`，在 `config.json → allowedDirs` 里改。扫档只读，不改原文；`.jsonl / .json / .md / .txt / .log / .zstd` 都吃。

---

## 画像与衰减

```json
{"id":"m_001","type":"兴趣","fact":"长期兴趣：围棋","confidence":0.85,
 "weight":1.0,"halfLifeDays":90,"pinned":false,"source":".../notes.md",
 "firstSeen":"...","lastSeen":"...","reinforcements":1,"lastDecayTs":0}
```

`w' = w * exp(-Δt / halfLifeDays)`；雷点 `pinned=true` 永不衰减；`weight < 0.15` 进冷宫；再次观察到 `+0.5`。

六类碎片：称呼 / 兴趣 / 雷点 / 语言指纹 / 情绪触发 / 临时状态。
半衰期：长期兴趣 90d、工作项目 30d、语言指纹 180d、情绪触发 60d、临时状态 3d。

---

## 修宪与评测

```bash
# 追加一条修正案 → 生成 persona_v2.md（新条款 A16）
abstractcore amend "先列提纲" "回答前先用一句话列提纲。"

# 三堂会审 + 高考题判决：--before / --after 都是 A,B,C,D
abstractcore review --before 4.0,3.0,4.0,4.0 --after 4.2,3.9,4.0,4.2

# 回退
abstractcore rollback
```

评分卡：`S = 0.40·A + 0.30·B + 0.20·C + 0.10·D`（重复梗 −0.5，事实错 −1.0）。
三位固定评审：老教授（事实庭，A 不降）、脱口秀编剧（幽默庭，B 要升）、你妈（烦人庭，D 不降）。
通过：`S_new ≥ S_old + 0.3` 且 `A_new ≥ A_old − 0.05` 且三位都过；否则 reject 并回滚一版。

---

## 测试

```bash
python -m unittest discover -s tests -v
# 20 tests, 0 deps
```

---

## 路线图

- [x] Phase 0：数据目录、config、persona v1、compile
- [x] Phase 1：scan + profile（权重、半衰期、增量水位）
- [x] Phase 2：五维档位、梗库状态机、抽象生成器、野生事件、熵
- [x] Phase 3：审判庭评分卡、修宪 / 回滚、review 判例
- [x] Phase 4：探索系统（签/盲盒/猜/挑战/图鉴/周报/成就）、指令全集、单测
- [ ] 接 DSH 自动注入（见 `docs/DSH_INTEGRATION.md`）
- [ ] MCP 工具面（profile_read / meme_draw / chaos_level / review_now）
- [ ] 用真实模型跑 20 道高考题的 before/after 实测表

---

## License

MIT © 2026 johny0717
