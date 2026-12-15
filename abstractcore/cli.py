"""CLI entry point: python -m abstractcore.cli <command>."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__, bootstrap, commands, config, defaults, explore, meme, profile, state, store, theater


def _floats(text: str):
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("需要 4 个数：A,B,C,D")
    try:
        return tuple(float(p) for p in parts)
    except ValueError:
        raise argparse.ArgumentTypeError("A,B,C,D 必须是数字")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="abstractcore", description="抽象核 AbstractCore CLI")
    p.add_argument("--home", default=None, help="数据目录（默认 ~/.dsh/abstract-core）")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="初始化数据目录")
    sub.add_parser("status", help="人格卡")
    sub.add_parser("version")

    c = sub.add_parser("compile", help="编译一次对话前缀")
    c.add_argument("task")

    c = sub.add_parser("cmd", help="执行一条 #抽象 指令")
    c.add_argument("text")

    sub.add_parser("scan", help="扫描授权目录，建画像")
    sub.add_parser("profile", help="打印 profile.md")

    m = sub.add_parser("meme", help="梗库")
    m.add_argument("action", choices=["list", "add", "draw"])
    m.add_argument("text", nargs="?", default="")
    m.add_argument("--domain", default="")
    m.add_argument("--tags", default="")

    c = sub.add_parser("amend", help="追加修正案，生成新人格版本")
    c.add_argument("title")
    c.add_argument("body")

    r = sub.add_parser("review", help="三堂会审 + 高考题判决")
    r.add_argument("--before", type=_floats, required=True, help="A,B,C,D（改前）")
    r.add_argument("--after", type=_floats, required=True, help="A,B,C,D（改后）")
    r.add_argument("--fact-ok", action="store_true", default=True)
    r.add_argument("--fact-bad", dest="fact_ok", action="store_false")
    r.add_argument("--repeated", action="store_true")

    sub.add_parser("rollback", help="回退人格版本")
    sub.add_parser("report", help="周报")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.home:
        os.environ["ABSTRACT_CORE_HOME"] = args.home
    home = store.home()

    if args.cmd == "init":
        bootstrap.init(home)
        print("initialized:", home)
        return 0
    if args.cmd == "version":
        print("abstractcore", __version__)
        return 0

    bootstrap.ensure(home)

    if args.cmd == "status":
        print(commands.handle(home, "#抽象 状态"))
    elif args.cmd == "compile":
        print(theater.compile_prompt(home, args.task))
    elif args.cmd == "cmd":
        print(commands.handle(home, args.text))
    elif args.cmd == "scan":
        cfg = config.load_config(home)
        info = profile.scan(home, cfg)
        print("scanned %d files, profile now has %d shards" % (info["scanned"], info["shards"]))
    elif args.cmd == "profile":
        print(store.read_text(home / "profile.md", "(empty)"))
    elif args.cmd == "meme":
        if args.action == "list":
            items = meme.load(home)
            if not items:
                print("(empty)")
            for it in items:
                print(meme.fmt(it))
        elif args.action == "add":
            if not args.text.strip():
                print("need text: abstractcore meme add \"...\" --domain 菜市场")
                return 2
            it = meme.add(home, args.text, tags=[t.strip() for t in args.tags.split(",") if t.strip()], domain=args.domain)
            print("added", meme.fmt(it))
        else:
            pick = meme.draw(home)
            print(meme.fmt(pick) if pick else "(no memes)")
    elif args.cmd == "amend":
        print(commands.amend(home, args.title, args.body))
    elif args.cmd == "review":
        print(commands.review(home, args.before, args.after, fact_ok=args.fact_ok, repeated=args.repeated))
    elif args.cmd == "rollback":
        print(commands.rollback(home))
    elif args.cmd == "report":
        st = state.load_state(home)
        cfg = config.load_config(home)
        print(explore.weekly_report(home, cfg, st))
    return 0


if __name__ == "__main__":
    sys.exit(main())
