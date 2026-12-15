# 接到 DSH（DeepSeek Harness）上

数据目录默认 `~/.dsh/abstract-core/`，与 DSH 自己存的会话目录 `~/.dsh/sessions/` 平级。

## 1. 扫会话

`config.json` 里 `allowedDirs` 默认就包含 `~/.dsh/sessions`、`~/.dsh/bot`、`~/Documents/agent-shared-brain`。执行：

```bash
abstractcore scan
```

会增量读 `jsonl / json / md / txt / log / zstd`，只读不改。

## 2. 每轮注入

DSH 插件/skill 在每轮把用户消息拼进 `abstractcore compile "<消息>"` 的输出，再交给模型：

```python
import subprocess
prelude = subprocess.check_output(["abstractcore", "compile", user_message], text=True)
system_prompt = prelude  # 或作为额外的 user 前缀
```

如果不想起子进程，直接 import：

```python
from abstractcore import theater, store
prompt = theater.compile_prompt(store.home(), user_message)
```

模型按 `<skeleton>` / `<surface>` 返回；截出 `<surface>` 就是用户看到的话，`<skeleton>` 落日志即可（可选）。

## 3. 用户指令

用户发 `#抽象 ...` 时，不要送给模型，先本地处理：

```python
from abstractcore import commands, store
if text.strip().startswith(("#抽象", "/抽象", "#abstract", "/abstract")):
    reply = commands.handle(store.home(), text)
```

`commands.handle` 会自己保存 config/state，返回的字符串直接回复用户。

## 4. 能用的命令面

- `abstractcore status` → 人格卡
- `abstractcore compile "<task>"` → 前缀
- `abstractcore cmd "#抽象 状态"` / `"#抽象 7"` / `"#抽象 签"` …
- `abstractcore scan` / `profile` / `meme list|add|draw`
- `abstractcore amend "<title>" "<body>"` + `review` + `rollback`

## 5. 可选：包装成 MCP

5 个工具直接包一层即可：

| 工具 | 实现 |
|---|---|
| `profile_read` | `profile.summary_lines(home, 12)` |
| `profile_update` | `profile.add_shard(...)` |
| `meme_draw` | `meme.draw(home)` |
| `chaos_level` | 读/写 `state.chaos` |
| `review_now` | `commands.review(...)` |

## 6. 注意

- `#抽象 关` 之后 `compile` 只输出 `=== TASK ===\n<task>`，插件应原样走普通对话。
- `state.rng_seed` 固定后事件/抽梗可复现；`#抽象 解释` 可看到上次的种子、事件、梗、档位。
- 默认安静时段 23:00–07:00 在 config 里，插件可自行判断后切 `#抽象 深夜`。
