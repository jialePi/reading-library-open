"""Extra P1 regressions against the answer page. All stores and submissions are temporary."""

from contextlib import closing
import json
from random import Random
import runpy
from tempfile import TemporaryDirectory
import unittest

import check_p1 as p1

lab = p1.lab


class BookingTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.path = p1.reference(folder)
        self.source, self.sink = lab.setup(folder)
        self.work = runpy.run_path(str(self.path))

    def state(self):
        return p1.audit(self.source, self.sink)

    def test_reference_and_interactive_trace(self):
        p1.exercise(self.path)
        actual = p1.rehearse(self.path)
        page = (p1.KB / "examples" / "p1" / "replay.html").read_text(encoding="utf-8")
        recorded = page.split('id="trace">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(recorded), actual)

    def test_one_ascii_frame_per_connection(self):
        for packet in (b"", b"BOOK A 2", b"BOOK A 2\r\n", b"BOOK A 2\n\n",
                       b"BOOK A 2\nBOOK B 1\n", b"BOOK A 2\nextra", b"BOOK A \xff\n",
                       b"X" * 32 + b"\n"):
            with self.subTest(packet=packet):
                self.assertEqual(lab.request(self.source, self.path, packet), ("INVALID", 0))
                self.assertEqual(self.state(), (3, 3, {}, {}, {}))

    def test_cancel_crash_then_restart(self):
        def request(command, fault=None):
            return lab.request(self.source, self.path, (command + "\n").encode(), fault)

        self.assertEqual(request("BOOK A 2"), ("BOOKED", 0))
        before = self.state()
        self.assertEqual(request("CANCEL C A", "before"), ("UNKNOWN", 71))
        self.assertEqual(request("STATUS C"), ("ABSENT", 0))
        self.assertEqual(self.state(), before)
        self.assertEqual(request("CANCEL C A"), ("CANCELLED", 0))
        self.assertEqual(request("CANCEL C A"), ("CANCELLED", 0))
        self.assertEqual(request("STATUS A"), ("BOOKED", 0))
        self.assertEqual(self.state(), (3, 3, {}, {"A": "BOOKED", "C": "CANCELLED"},
                                        {"A": (-2, 0), "C": (2, 0)}))

    def test_repeated_lost_acknowledgements(self):
        accept = self.work["accept"]
        commands = ["BOOK A 2", "BOOK B 1", "CANCEL C A", "BOOK D 1"]
        with closing(lab.connect(self.source)) as db:
            for command in commands:
                self.work["handle"](db, command, lambda: None)
        for key, shown in zip("ABCD", [1, 0, 2, 1]):
            for _ in range(3):
                self.assertEqual(lab.relay(self.source, self.sink, accept, lose_ack=True), "UNKNOWN")
                free, actual, _, _, events = self.state()
                self.assertEqual((free, actual, events[key][1]), (1, shown, 0))
            self.assertEqual(lab.relay(self.source, self.sink, accept), "ACK")
            self.assertEqual(self.state()[4][key][1], 1)
        self.assertEqual(lab.relay(self.source, self.sink, accept), "EMPTY")
        self.assertEqual(self.state()[:3], (1, 1, {"B": 1, "D": 1}))
        with closing(lab.connect(self.sink)) as db:
            applied = list(db.execute("SELECT id, delta FROM applied ORDER BY id"))
        self.assertEqual(applied, [("A", -2), ("B", -1), ("C", 2), ("D", -1)])

    def test_mixed_history_against_small_model(self):
        commands = [
            "CANCEL N A", "BOOK A 3", "BOOK B 1", "CANCEL N A", "CANCEL C A",
            "BOOK B 1", "CANCEL B A", "BOOK N 3", "BOOK A 3", "CANCEL C A", "STATUS B",
        ]
        rng = Random(2026)
        for _ in range(200):
            k, t = rng.choices("ABCDEFGHIJKLMNOP", k=2)
            commands.append(rng.choice([f"STATUS {k}", f"BOOK {k} {rng.randint(1, 4)}", f"CANCEL {k} {t}"]))

        live, bodies, results, events = {}, {}, {}, {}
        with closing(lab.connect(self.source)) as db:
            for command in commands:
                op, key, *args = command.split()
                if op == "STATUS":
                    expected = results.get(key, "ABSENT")
                elif key in bodies:
                    expected = results[key] if command == bodies[key] else "CONFLICT"
                else:
                    bodies[key] = command
                    if op == "BOOK":
                        n = int(args[0])
                        expected = "FULL"
                        if sum(live.values()) + n <= 3:
                            live[key], events[key], expected = n, (-n, 0), "BOOKED"
                    elif args[0] in live:
                        events[key], expected = (live.pop(args[0]), 0), "CANCELLED"
                    else:
                        expected = "NOT_ACTIVE"
                    results[key] = expected
                self.assertEqual(self.work["handle"](db, command, lambda: None), expected, command)
                self.assertEqual(self.state(), (3 - sum(live.values()), 3, live, results, events), command)

    def test_checker_rejects_faulty_implementations(self):
        source = self.path.read_text(encoding="utf-8")
        for check, original, wrong, clue in [
            (p1.exercise, "staged()", "pass", "staged"),
            (p1.rehearse, 'return old[1] if old[0] == command else "CONFLICT"', "return old[1]", "BOOK A 1"),
        ]:
            with self.subTest(fault=wrong):
                self.assertEqual(source.count(original), 1)
                self.path.write_text(source.replace(original, wrong), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, clue):
                    check(self.path)


if __name__ == "__main__":
    unittest.main()
