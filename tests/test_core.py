import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from abstractcore import bootstrap, commands, config, defaults, explore, meme, profile, state, store, theater, tribunal


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.home = Path(self._tmp.name) / "ac"
        os.environ["ABSTRACT_CORE_HOME"] = str(self.home)
        bootstrap.init(self.home)

    def tearDown(self):
        os.environ.pop("ABSTRACT_CORE_HOME", None)
        self._tmp.cleanup()


class TestInit(Base):
    def test_files_exist(self):
        for name in ["config.json", "state.json", "profile.json", "profile.md", "sources.json",
                     "sessions_index.jsonl", "persona_v1.md", "meme_bank.jsonl",
                     "review.jsonl", "collection.md"]:
            self.assertTrue((self.home / name).exists(), name)


class TestCommands(Base):
    def test_status_card(self):
        out = commands.handle(self.home, "#抽象 状态")
        self.assertIn("抽象核", out)
        self.assertIn("探索度", out)

    def test_dial_and_compile(self):
        commands.handle(self.home, "#抽象 7")
        p = theater.compile_prompt(self.home, "解释一下递归")
        self.assertIn("档位", p)
        self.assertIn("离谱7", p)
        self.assertIn("<skeleton>", p)
        self.assertIn("解释一下递归", p)

    def test_off(self):
        commands.handle(self.home, "#抽象 关")
        p = theater.compile_prompt(self.home, "hi")
        self.assertEqual(p, "=== TASK ===\nhi")

    def test_mode_and_tune(self):
        out = commands.handle(self.home, "#抽象 工作")
        self.assertIn("工作", out)
        out = commands.handle(self.home, "#抽象 调 毒舌度=9")
        self.assertIn("毒舌度=9", out)
        out = commands.handle(self.home, "#抽象 撤回")
        self.assertIn("撤回", out)

    def test_auto_down_calm(self):
        commands.handle(self.home, "#抽象 9")
        p = theater.compile_prompt(self.home, "正常点，帮我看看这个报错")
        self.assertIn("自动降级", p)
        st = state.load_state(self.home)
        self.assertGreaterEqual(int(st["stats"]["calm"]), 1)

    def test_explain(self):
        theater.compile_prompt(self.home, "hello")
        out = commands.handle(self.home, "#抽象 解释")
        self.assertIn("上次生效", out)

    def test_amendment_review_rollback(self):
        out = commands.amend(self.home, "测试", "总是先列提纲再回答。")
        self.assertIn("persona_v2", out)
        self.assertTrue((self.home / "persona_v2.md").exists())
        out = commands.review(self.home, (4.0, 3.0, 4.0, 4.0), (4.2, 3.9, 4.0, 4.2))
        self.assertIn("promote", out)
        out = commands.review(self.home, (4.0, 3.0, 4.0, 4.0), (4.0, 2.0, 4.0, 4.0))
        self.assertIn("reject", out)
        st = state.load_state(self.home)
        self.assertEqual(st["persona_version"], 1)

    def test_sign_blindbox_guess(self):
        profile.add_shard(self.home, "长期兴趣：围棋", "兴趣", "test", 90)
        out = commands.handle(self.home, "#抽象 签")
        self.assertIn("今日签", out)
        out = commands.handle(self.home, "#抽象 盲盒")
        self.assertTrue(out)
        out = commands.handle(self.home, "#抽象 猜")
        self.assertIn("我猜", out)

    def test_wild(self):
        out = commands.handle(self.home, "#抽象 狂野 开")
        self.assertIn("狂野", out)
        st = state.load_state(self.home)
        self.assertEqual(int(st["chaos"]), 100)


class TestProfile(Base):
    def test_scan(self):
        src = Path(self._tmp.name) / "logs"
        src.mkdir()
        (src / "a.txt").write_text("围棋 围棋 围棋 围棋 哈哈 哈哈 熬夜 围棋", encoding="utf-8")
        cfg = config.load_config(self.home)
        cfg["allowedDirs"] = [str(src)]
        config.save_config(self.home, cfg)
        info = profile.scan(self.home, cfg)
        self.assertGreaterEqual(info["shards"], 1)
        prof = profile.load_profile(self.home)
        facts = [s["fact"] for s in prof["shards"]]
        self.assertTrue(any("围棋" in f for f in facts))

    def test_decay(self):
        shard = profile.add_shard(self.home, "长期兴趣：测试", "兴趣", "x", half_life=10)
        prof = profile.load_profile(self.home)
        for s in prof["shards"]:
            s["lastDecayTs"] = time.time() - 10 * 86400
        profile.save_profile(self.home, prof)
        prof = profile.load_profile(self.home)
        profile.decay(prof)
        profile.save_profile(self.home, prof)
        prof = profile.load_profile(self.home)
        target = [s for s in prof["shards"] if s["id"] == shard["id"]]
        self.assertTrue(target)
        self.assertLess(target[0]["weight"], 1.0)


class TestMeme(Base):
    def test_state_machine(self):
        it = meme.add(self.home, "测试梗", ["t"], "菜市场")
        self.assertEqual(it["state"], "trial")
        items = meme.load(self.home)
        for x in items:
            if x["id"] == it["id"]:
                x["uses"] = 3
                x["hits"] = 2
        meme.tick(items)
        hit = [x for x in items if x["id"] == it["id"]][0]
        self.assertEqual(hit["state"], "hot")

    def test_draw(self):
        for _ in range(5):
            self.assertIsNotNone(meme.draw(self.home))


class TestExplore(Base):
    def test_sign_deterministic(self):
        cfg = config.load_config(self.home)
        st = state.load_state(self.home)
        a = explore.daily_sign(self.home, cfg, st)
        b = explore.daily_sign(self.home, cfg, st)
        self.assertEqual(a, b)

    def test_blindbox_limit(self):
        cfg = config.load_config(self.home)
        st = state.load_state(self.home)
        explore.blindbox(self.home, cfg, st)
        out = explore.blindbox(self.home, cfg, st)
        self.assertIn("明天", out)


class TestRoleplay(Base):
    def test_enter_scene_character_narrate_freeze(self):
        out = commands.handle(self.home, "#抽象 剧场")
        self.assertIn("沉浸剧场", out)
        p = theater.compile_prompt(self.home, "我推开门")
        self.assertIn("[沉浸剧场", p)
        self.assertIn("【场景】", p)
        self.assertNotIn("<skeleton>", p)
        out = commands.handle(self.home, "#抽象 场景 测试茶馆|二楼雅座|14:00|晴|茶香|6")
        self.assertIn("测试茶馆", out)
        out = commands.handle(self.home, "#抽象 角色 新 小二；茶楼跑堂；话多；攒钱；其实是卧底；刚认识")
        self.assertIn("小二", out)
        commands.handle(self.home, "#抽象 旁白 加快节奏")
        p = theater.compile_prompt(self.home, "我坐下")
        self.assertIn("加快节奏", p)
        out = commands.handle(self.home, "#抽象 定格 他在门边站了很久")
        self.assertIn("定格", out)
        self.assertIn("名场面", store.read_text(self.home / "collection.md"))
        out = commands.handle(self.home, "#抽象 剧场 关")
        self.assertIn("退出", out)
        p = theater.compile_prompt(self.home, "x")
        self.assertNotIn("[沉浸剧场", p)

    def test_style_and_length(self):
        commands.handle(self.home, "#抽象 剧场")
        out = commands.handle(self.home, "#抽象 文风 冷硬")
        self.assertIn("冷硬", out)
        out = commands.handle(self.home, "#抽象 字数 800")
        self.assertIn("800", out)
        p = theater.compile_prompt(self.home, "我往里走")
        self.assertIn("【文风】冷硬", p)
        self.assertIn("约 800 字", p)
        self.assertIn("【篇幅】", p)


class TestTribunal(Base):
    def test_formula(self):
        self.assertAlmostEqual(tribunal.composite(5, 5, 5, 5), 5.0)
        self.assertAlmostEqual(tribunal.composite(5, 5, 5, 5, repeated=True), 4.5)
        self.assertAlmostEqual(tribunal.composite(5, 5, 5, 5, fact_error=True), 4.0)

    def test_gate(self):
        self.assertTrue(tribunal.gate(4.0, 4.4, 4.0, 4.0))
        self.assertFalse(tribunal.gate(4.0, 4.1, 4.0, 4.0))
        self.assertFalse(tribunal.gate(4.0, 4.4, 4.0, 3.9))

    def test_verdict(self):
        v = tribunal.verdict(
            {"A": 4.0, "B": 3.0, "C": 4.0, "D": 4.0},
            {"A": 4.1, "B": 4.0, "C": 4.0, "D": 4.0},
        )
        self.assertTrue(v["passed"])


if __name__ == "__main__":
    unittest.main()
