"""Check offline lesson selection and answer boundaries without touching progress."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import study


class LessonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = study.lesson_catalog()

    def cli(self, *args):
        output = StringIO()
        with (patch.object(sys, "argv", ["study.py", "lesson", *args]),
              patch.object(study, "read_log", side_effect=AssertionError("不应读取学习记录")),
              redirect_stdout(output), redirect_stderr(output)):
            study.main()
        return output.getvalue()

    def test_module_and_number(self):
        listing = self.cli("M01")
        self.assertIn("#8　空成绩单会读第一个分数吗", listing)
        self.assertNotIn("自己试", listing)
        prompt = self.cli("8")
        self.assertIn("int scores[5]", prompt)
        self.assertIn("明天尚无人录入", prompt)
        self.assertIn("python3 study.py lesson 8 --answer", prompt)
        self.assertNotIn("昨天的 59", prompt)
        self.assertIn("昨天的 59", self.cli("8", "--answer"))

    def test_all_module_lists(self):
        # Share one real catalog instead of rereading all pages for every command.
        with patch.object(study, "lesson_catalog", return_value=self.rows):
            for n in range(1, 31):
                code = f"M{n:02}"
                expected = [(r["id"], r["lesson"]) for r in self.rows if r["module"] == code]
                with self.subTest(code=code):
                    listing = self.cli(code)
                    self.assertEqual(re.findall(r"^  #(\d+)　(.+)$", listing, re.M), expected)
                    self.assertNotIn("来源与边界", listing)

    def test_all_prompts_and_solutions(self):
        self.assertCountEqual([r["id"] for r in self.rows], map(str, range(1, 331)))
        for row in self.rows:
            with self.subTest(number=row["id"]):
                page = (study.KB / row["path"]).read_text(encoding="utf-8").replace("`", "")
                example = page.split("**自己试**")[0].split("\n\n", 2)[2].strip()
                solution = page.split("</summary>", 1)[1].split("</details>", 1)[0].strip()
                prompt = study.lesson_text(row)
                solved = study.lesson_text(row, answer=True)
                for output in (prompt, solved):
                    self.assertIn(row["lesson"], output)
                    self.assertIn(example, output)
                    self.assertIn(row["question"], output)
                    self.assertNotIn(row["title_plain"], output)
                    self.assertNotRegex(output, r"原书单|来源与边界|</?details>|## 接着练|\]\(")
                self.assertNotIn("核对思路", prompt)
                self.assertNotIn(solution, prompt)
                self.assertTrue(solved.endswith("核对思路\n" + solution))

    def test_invalid_requests(self):
        for args in [(), ("M31",), ("W1",), ("0",), ("331",), ("M01", "--answer"), ("8", "--a")]:
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.cli(*args)
            self.assertEqual(error.exception.code, 2)

    def test_unclosed_solution_cannot_include_sources(self):
        row = self.rows[0]
        text = (study.KB / row["path"]).read_text(encoding="utf-8")
        with patch.object(Path, "read_text", return_value=text.replace("</details>", "", 1)):
            with self.assertRaises(ValueError):
                study.lesson_text(row, answer=True)


if __name__ == "__main__":
    unittest.main()
