import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "xhs_lottery_state.py"


class StateScriptTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.state = Path(self.temp.name) / "state.json"

    def tearDown(self):
        self.temp.cleanup()

    def run_script(self, *args):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--state", str(self.state), *args],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_comment_check_accepts_valid_comment(self):
        payload = self.run_script(
            "comment-check",
            "--text",
            "皓月银耳夹配浅色大衣很利落，通勤路上听着喜欢的歌，整个人都会松下来。"
            "冬天戴帽子围巾也不容易和耳机打架，想试试这副新配色。",
        )
        self.assertTrue(payload["ok"])
        self.assertGreaterEqual(payload["han"], 50)
        self.assertLessEqual(payload["han"], 100)

    def test_comment_check_rejects_short_comment(self):
        payload = self.run_script("comment-check", "--text", "短评")
        self.assertFalse(payload["ok"])
        self.assertTrue(payload["problems"])

    def test_mark_then_check_is_known(self):
        self.run_script("init", "--friend", "笑笑")
        marked = self.run_script(
            "mark",
            "--author",
            "作者",
            "--title",
            "帖子",
            "--like",
            "--collect",
            "--follow",
            "--comment",
            "--comment-text",
            "这是一条足够长的测试评论，用来确认状态脚本会保存评论内容、汉字数量和完成时间，"
            "并能在后续回合通过作者与标题正确查重，避免重复点赞收藏关注和评论。",
        )
        self.assertTrue(marked["ok"])
        checked = self.run_script("check", "--author", "作者", "--title", "帖子")
        self.assertTrue(checked["known"])
        self.assertEqual(checked["record"]["status"], "done")

    def test_skip_does_not_override_done(self):
        self.run_script(
            "mark",
            "--author",
            "作者",
            "--title",
            "帖子",
            "--like",
            "--collect",
            "--follow",
            "--comment",
        )
        skipped = self.run_script(
            "skip", "--author", "作者", "--title", "帖子", "--reason", "测试"
        )
        self.assertTrue(skipped["unchanged"])


if __name__ == "__main__":
    unittest.main()
