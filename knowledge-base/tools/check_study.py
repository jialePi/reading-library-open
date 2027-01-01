"""Exercise study.py with a simulated calendar and a fresh, temporary log per test."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import study


def day(offset):
    return date(2028, 2, 27) + timedelta(days=offset)


class StudyTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.log = Path(folder) / ".study" / "attempts.jsonl"
        self.enterContext(patch.object(study, "LOG", self.log))
        self.units = study.curriculum()

    def cli(self, *args, on=0):
        class Clock(date):
            @classmethod
            def today(cls):
                return day(on)

        output = StringIO()
        with patch.object(study, "date", Clock), patch.object(sys, "argv", ["study.py", *args]):
            with redirect_stdout(output), redirect_stderr(output):
                study.main()
        return output.getvalue()

    def record(self, on, code="W1", score="2221", *flags):
        return self.cli("log", code, score, "--evidence", f"证据-{code}-{on}", *flags, on=on)

    def attempts(self):
        return study.read_log(self.log, self.units)

    def state(self, code="W1"):
        return study.progress(self.attempts())[code]

    def plan(self, on, target="G3"):
        return study.plan(self.units, target, self.attempts(), day(on))

    def timed_trial(self, stage, elapsed=1820, hints="0", choice="1", on=0):
        answers = ["我的预期", "我的实测", "15", "5", hints, "无", choice]
        with patch("builtins.input", side_effect=answers), patch("study.time.monotonic", side_effect=[0, elapsed]):
            return self.cli("trial", stage, on=on)

    def test_trial_is_private_and_never_awards_credit(self):
        self.assertIn("还没有", self.cli("trial", "history"))
        self.assertFalse(self.log.parent.exists())
        self.assertIn("不足 30", self.timed_trial("1", 1819))
        self.assertIn("30–45", self.timed_trial("2", 2720))
        self.assertIn("借助提示", self.timed_trial("3", hints="1"))
        self.assertIn("超过 45", self.timed_trial("3", 2721, choice="3"))
        self.assertFalse(self.log.exists())
        history = self.cli("trial", "history")
        self.assertIn("看解后练习", history)
        self.assertIn("1800 秒", history)
        self.assertIn("安装 15 秒，休息 5 秒", history)
        self.assertIn("我的预期 实测 我的实测", history)

    def test_trial_cancel_and_invalid_times(self):
        with patch("builtins.input", side_effect=["先写预测", EOFError()]), self.assertRaises(SystemExit):
            self.cli("trial", "1")
        self.assertFalse(self.log.parent.exists())
        answers = ["", "预期", "停在第三行", "10", "11", "3", "2", "-1", "0", "未安装完", "4"]
        with patch("builtins.input", side_effect=answers), patch("study.time.monotonic", side_effect=[0, 20]):
            output = self.cli("trial", "1")
        self.assertIn("不能超过总时长", output)
        self.assertIn("未完成", output)
        self.assertIn("15 秒", self.cli("trial", "history"))
        self.assertFalse(self.log.exists())

    def test_trial_uses_existing_due_dates(self):
        self.assertIn("暂无到期", self.cli("trial", "review"))
        for start, end, label in [(0, 1, "次日"), (1, 7, "第 7 天"), (7, 30, "第 30 天")]:
            self.record(start)
            before = self.log.read_bytes()
            self.assertIn("暂无到期", self.cli("trial", "review", on=end-1))
            self.assertIn(label, self.timed_trial("review", on=end))
            self.assertEqual(self.log.read_bytes(), before)
        self.record(30)
        self.assertIn("暂无到期", self.cli("trial", "review", on=31))
        self.record(31, score="0121")
        self.assertIn("独写与迁移", self.timed_trial("review", on=32))

    def test_trial_variants_tie_and_end_with_invalid_field(self):
        for _ in range(20):
            _, task = study.trial_prompt("3")
            raw, bad = task.split('"')[1::2]
            numbers = list(map(int, raw.split(",")))
            self.assertEqual(numbers.count(max(numbers)), 2)
            self.assertEqual(bad, raw + ",")

    def test_cross_route_reviews_stay_visible_without_changing_the_goal(self):
        for code in study.order(self.units, "G3"):
            for offset in (0, 1, 7, 30):
                self.record(offset, code)
        self.record(23, "M05")
        self.record(24, "M05")
        self.record(30, "M01")
        before = self.log.read_bytes()
        home = self.plan(30)
        self.assertIsNone(home["next"])
        self.assertEqual([v["id"] for v in home["other_due"]], ["M05"])
        self.assertTrue(home["other_due"][0]["page"].endswith("/M05.md#day7"))
        self.assertEqual(self.plan(30, "all")["other_due"], [])
        self.assertEqual(self.plan(30, "M05")["other_due"], [])
        self.assertIn("其他路线到期 1 项", self.cli(on=30))
        self.assertIn("M05.md#day7", self.cli("due", on=30))
        upcoming = self.cli("due", on=31)
        self.assertIn("全部路线到期 2 项", upcoming)
        self.assertLess(upcoming.index("M05"), upcoming.index("M01"))
        self.assertEqual(self.log.read_bytes(), before)

    def test_all_monthly_tasks_are_independent_and_only_appear_when_due(self):
        for code in self.units:
            for offset in (0, 1, 7):
                self.record(offset, code)
        early = self.plan(29, "all")
        self.assertIsNone(early["next"])
        self.assertTrue(all(row["page"] == self.units[row["id"]].page for row in early["rows"]))
        due = self.plan(30, "all")
        self.assertEqual(len(due["rows"]), 49)
        for row in due["rows"]:
            code = row["id"]
            self.assertTrue(row["review"])
            self.assertIn("第 30 天", row["action"])
            if code.startswith("M"):
                self.assertTrue(row["page"].endswith(f"精练/{code}.md#day30"))
            else:
                self.assertTrue(row["page"].endswith(f"复测.md#{code.lower()}"))
            self.assertNotIn("answers/", row["page"])
        self.assertIn("M11.md#day30", self.cli("due", on=30))

    def test_module_due_links(self):
        code = "M09"
        self.record(0, code)
        first = self.plan(1, code)["next"]
        self.assertTrue(first["page"].endswith("/M09.md"))
        self.record(1, code)
        self.assertEqual(self.plan(6, code)["rows"][-1]["page"], self.units[code].page)
        self.assertTrue(self.plan(7, code)["next"]["page"].endswith("/M09.md#day7"))
        self.assertIn("第 7 天复测", self.cli("plan", code, on=12))
        self.record(12, code, "2222", "--answer")
        self.assertEqual(self.state(code).passed, 2)
        self.record(13, code)
        self.assertIn("第 30 天", self.plan(30, code)["next"]["action"])
        self.record(30, code, "2122")
        self.assertIn("错因", self.plan(31, code)["next"]["action"])

    def test_intervals_and_early_attempts(self):
        self.assertEqual(self.plan(0)["next"]["id"], "W1")
        self.assertFalse(self.log.exists())
        for on, passed, label, due in [
            (0, 1, "暂通过", 1), (0, 1, "暂通过", 1),
            (1, 2, "暂通过", 7), (6, 2, "暂通过", 7),
            (7, 3, "已掌握", 30), (29, 3, "已掌握", 30),
            (30, 4, "已掌握", None),
        ]:
            with self.subTest(on=on):
                self.record(on)
                state = self.state()
                self.assertEqual((state.passed, state.label), (passed, label))
                self.assertEqual(state.due, day(due) if due is not None else None)
        self.assertIsNone(self.plan(31, "W1")["next"])
        self.assertEqual(len(self.attempts()), 7)

    def test_overdue_reviews_precede_new_work_and_do_not_stack(self):
        self.record(0)
        self.record(0, "G1")
        self.record(1)
        self.assertEqual(self.plan(10)["next"]["id"], "G1")
        self.record(10, "G1")
        self.assertEqual(self.state("G1").due, day(11))
        self.assertEqual(self.plan(10)["next"]["id"], "W1")
        self.record(10)
        self.assertEqual(self.plan(10)["next"]["id"], "G2")
        self.record(10, "G1")
        self.assertEqual(self.state("G1").passed, 2)
        self.assertTrue(self.plan(11)["next"]["review"])

    def test_failed_retest_resets_schedule(self):
        for on in (0, 1, 7):
            self.record(on)
        self.record(30, "W1", "2222", "--critical")
        self.assertEqual(self.state().label, "需复习")
        self.assertEqual(self.state().due, day(31))
        self.assertEqual(self.plan(30)["next"]["id"], "W1")
        self.assertFalse(self.plan(30)["next"]["review"])
        self.record(30)
        self.assertEqual(self.state().passed, 0)
        self.record(31)
        self.assertEqual(self.state().passed, 1)
        self.assertEqual(self.state().due, day(32))
        self.record(32)
        self.assertEqual(self.state().due, day(38))

    def test_scoring_and_answer_use(self):
        self.record(0, "W1", "2222", "--answer")
        self.assertEqual(self.state().passed, 0)
        self.assertEqual(self.plan(0)["next"]["id"], "W1")
        for code, score in [("W2", "2122"), ("W3", "2212"), ("W4", "1221")]:
            self.record(0, code, score)
            self.assertEqual(self.state(code).label, "需复习")
        self.record(1, "W1", "1222")
        earlier = self.state()
        self.assertEqual(earlier.passed, 1)
        self.record(2, "W1", "2222", "--answer")
        self.assertEqual(self.state(), earlier)
        self.assertTrue(self.plan(2, "W1")["next"]["review"])

    def test_append_and_filtered_history(self):
        self.record(0, "W1", "2122", "--critical", "--note", "漏掉零")
        prefix = self.log.read_bytes()
        self.record(0, "W2")
        self.record(1, "W1", "2222", "--answer")
        self.assertTrue(self.log.read_bytes().startswith(prefix))
        self.assertEqual([a["id"] for a in self.attempts()], ["W1", "W2", "W1"])
        output = self.cli("history", "W1", on=1)
        self.assertLess(output.index("证据-W1-0"), output.index("证据-W1-1"))
        self.assertNotIn("证据-W2", output)
        for expected in ("漏掉零", "关键错误", "已看答案", "2122"):
            self.assertIn(expected, output)

    def test_log_without_final_newline_and_unicode_note(self):
        self.record(0)
        self.log.write_bytes(self.log.read_bytes().rstrip(b"\r\n"))
        note = "原始输入\u2028第二段\n第三段"
        self.record(1, "W1", "2221", "--note", note)
        rows = self.attempts()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["note"], note)
        self.assertEqual(self.state().passed, 2)

    def test_invalid_input_preserves_history(self):
        self.record(0)
        original = self.log.read_bytes()
        for code, score, evidence in [("W1", "222", "a"), ("W1", "2223", "b"),
                                      ("W1", "2222", "  "), ("W9", "2222", "c")]:
            with self.subTest(code=code, score=score):
                with self.assertRaises(SystemExit) as exc:
                    self.cli("log", code, score, "--evidence", evidence)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertEqual(self.log.read_bytes(), original)
        for bad in (b"{", b"{}", b"null", b"[]"):
            self.log.write_bytes(original + bad + b"\n")
            with self.assertRaisesRegex(ValueError, "第 2 行"):
                self.record(1)
            self.assertEqual(self.log.read_bytes(), original + bad + b"\n")

    def test_all_paths_and_unknown_or_cyclic_dependencies(self):
        full = study.order(self.units, "all")
        self.assertEqual(len(full), len(set(full)))
        self.assertEqual(set(full), set(self.units))
        self.assertEqual(study.order(self.units, "G3"), ["W1", "G1", "G2", "G3"])
        for code, unit in self.units.items():
            path = study.order(self.units, code)
            self.assertEqual(path[-1], code)
            for group in unit.needs.split():
                options = group.split("|")
                self.assertTrue(set(options).intersection(path[:-1]), code)
                for option in options:
                    self.assertLess(full.index(option), full.index(code))
        for need in ("missing", "X"):
            with self.assertRaises(ValueError):
                study.order({"X": study.Unit("test", "", need)}, "X")

    def test_full_plan_follows_stages_after_the_four_weeks(self):
        for step in ("W1", "W2", "W3", "W4"):
            self.record(0, step)
        self.assertEqual(self.plan(0, "all")["next"]["id"], "G1")
        for step in ("G1", "G2", "G3"):
            self.record(0, step)
        course = self.plan(0, "all")
        self.assertEqual(course["next"]["id"], "M14")
        self.assertEqual(list(course["headings"]), ["W1", "G1", "B1", "W2", "M01", "M16", "M26", "M30"])
        self.assertEqual(self.plan(1, "all")["next"]["id"], "W1")
        self.assertIn("S1 · 编程启蒙", self.cli("plan", "all"))
        self.assertIn("plan all", self.cli())
        self.assertFalse(self.plan(0, "P2")["headings"])

    def test_plan_and_exam_cli(self):
        self.assertIn("exam W1", self.cli())
        self.record(0)
        self.assertIn("exam G1", self.cli("plan", "G3"))
        self.assertIn("exam W1", self.cli("plan", "G3", on=1))
        for code in self.units:
            with self.subTest(code=code):
                output = self.cli("exam", code)
                self.assertIn(self.units[code].page, output)
                if code.startswith("M"):
                    self.assertIn("迁移题", output)

    def test_module_exams_show_every_step(self):
        route = (study.KB / study.MODULES).read_text(encoding="utf-8")
        for code in (c for c in self.units if c.startswith("M")):
            section = route.split("## " + code + " ", 1)[1].split("\n## ", 1)[0]
            with self.subTest(code=code):
                output = self.cli("exam", code)
                self.assertIn("先想一想", output)
                steps = section.split("### 结业任务与通过标准", 1)[1].strip().split("\n\n")[0]
                self.assertGreaterEqual(len(steps.splitlines()), 2)
                for step in steps.splitlines():
                    self.assertIn(step.replace("`", ""), output)
                with self.assertRaises(ValueError):
                    study.module_exam(section.replace("\n2. ", "\n5. "))
        self.assertFalse(self.log.exists())

    def test_project_exams_keep_independent_checks_separate(self):
        p1 = self.cli("exam", "P1")
        p2 = self.cli("exam", "P2")
        self.assertIn("P1.md", p1)
        self.assertIn("python3 knowledge-base/tools/check_p1.py service.py", p1)
        self.assertIn("check_p1.py --demo --play", p1)
        self.assertIn("examples/p1/replay.html", p1)
        self.assertNotIn("check_p2.py", p1)
        self.assertIn("P2.md", p2)
        self.assertIn("check_p2.py practice p2.py", p2)
        self.assertNotIn("check_p1.py", p2)
        self.assertFalse(self.log.exists())

    def test_project_labs_share_modules_without_new_progress_records(self):
        self.assertEqual(len(self.units), 49)
        self.assertEqual(set(study.PROJECT_LABS), {f"P{i}" for i in range(1,7)})
        covered = set()
        for project, labs in study.PROJECT_LABS.items():
            covered.update(labs)
            for code, lab in labs.items():
                self.assertIn(f"{study.lab_page(project,lab)}#{code.lower()}", self.cli("exam", code))
        self.assertEqual(covered, {f"M{i:02}" for i in range(1,31)})
        self.record(0, "M05")
        before = self.log.read_bytes()
        for project in ("P1", "P2"):
            rows = self.plan(0, project)["rows"]
            self.assertEqual([r["passed"] for r in rows if r["id"] == "M05"], [1])
        for code, p2_lab in (("M05", "keys"), ("M16", "data")):
            exam = self.cli("exam", code)
            self.assertIn(f"P1-state.md#{code.lower()}", exam)
            self.assertIn(f"P2-{p2_lab}.md#{code.lower()}", exam)
        self.assertNotIn("P2 专项练习", self.cli("exam", "M13"))
        self.assertNotIn("P1 专项练习", self.cli("exam", "M02"))
        self.assertEqual(self.log.read_bytes(), before)

    def test_explicit_branch_needs_no_fake_attempt(self):
        book = self.cli("plan", "P6", "--via", "M29")
        self.assertIn("M29 ", book)
        self.assertNotIn("M12 ", book)
        self.assertIn("P5 ", self.cli("plan","R3","--via","P5"))
        self.assertIn("复现实验.md#r2", self.cli("exam", "R2"))
        self.assertFalse(self.log.exists())
        with self.assertRaises(ValueError):
            self.cli("plan", "P2", "--via", "M29")

    def test_started_branch_before_default(self):
        self.record(0, "P3", "2122")
        path = [row["id"] for row in self.plan(0, "R1")["rows"]]
        self.assertIn("P3", path)
        self.assertNotIn("P1", path)

    def test_prefer_completed_alternative_over_started(self):
        self.record(0, "P1", "2222", "--answer")
        self.record(0, "P2")
        self.record(0, "M12", "2122")
        self.record(0, "M29")
        for target, chosen, skipped in [("R3", "P2", "P1"), ("P6", "M29", "M12")]:
            path = [row["id"] for row in self.plan(0, target)["rows"]]
            self.assertIn(chosen, path)
            self.assertNotIn(skipped, path)


if __name__ == "__main__":
    unittest.main()
