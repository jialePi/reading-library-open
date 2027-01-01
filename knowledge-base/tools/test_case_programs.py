"""Regression checks for the local example runner. No external files are touched."""
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import check_case_programs as runner


class ExampleRunner(unittest.TestCase):
    def test_m14_two_names(self):
        lesson = runner.COURSES / "M14/05.md"
        body = lesson.read_text(encoding="utf-8")
        script, = re.findall(r"^```bash\n(.*?)^```$", body, re.M | re.S)
        display = r'''printf '%q\n' "$name"'''
        self.assertEqual(script.count(display), 1)
        raw = script.replace(display, r'''printf '%s\0' "$name"''')
        for locale in (None, "C"):
            with self.subTest(locale=locale), patch.dict(os.environ, {} if locale is None else {"LC_ALL": locale}):
                # %q is presentation only. Observe the actual names read by the loop,
                # never reparse or evaluate shell output as commands.
                self.assertTrue(runner.test_program("bash", script))
                out = runner.test_program("bash", raw)
                self.assertEqual(out.split(b"\0"), ["开幕\n下半场".encode(), "谢幕".encode(), b""])

    def test_successful_binary_output(self):
        self.assertEqual(runner.test_program("bash", r"printf '\377'; printf '\376' >&2"), b"\xff")

    def test_failure_retains_location_status_and_both_streams(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            page = root / "cases/M14/05.md"
            page.parent.mkdir(parents=True)
            page.write_text("```bash\ntrue\n```\n```bash\n"
                            r"printf 'out\377'; printf '错误\376' >&2; exit 7"
                            "\n```\n", encoding="utf-8")
            with patch.multiple(runner, KB=root, COURSES=root/"cases", SOLUTIONS=root/"answers"), \
                    patch.object(sys, "argv", ["check_case_programs.py", "--run"]), \
                    self.assertRaises(SystemExit) as failure:
                runner.main()
            for expected in ("cases/M14/05.md", "第 2 段", "退出码 7", r"out\xff", r"错误\xfe"):
                self.assertIn(expected, str(failure.exception))


if __name__ == "__main__":
    unittest.main()
