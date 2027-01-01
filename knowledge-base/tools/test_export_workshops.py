"""Offline export checks use in-memory archives of the public lesson files."""
from io import BytesIO
from html.parser import HTMLParser
from pathlib import PurePosixPath
import posixpath
import re
import shutil
import unittest
from urllib.parse import unquote, urlsplit
import zipfile

from check_workshops import KB, LESSONS, TEST, examples
from export_workshops import build_pack


class PageLinks(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = set()
        self.hrefs = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.add(value)
            if key in ("href", "src"):
                self.hrefs.append(value)


class ExportTest(unittest.TestCase):
    def check_links(self, archive):
        paths = archive.namelist()
        self.assertEqual(len(paths), len(set(paths)))
        self.assertIsNone(archive.testzip())
        for path in paths:
            self.assertFalse(PurePosixPath(path).is_absolute())
            self.assertNotIn("..", PurePosixPath(path).parts)
            if not path.endswith(".md"):
                continue
            source = archive.read(path).decode("utf-8")
            text = re.sub(r"^```.*?^```", "", source, flags=re.M | re.S)
            for href in re.findall(r"\]\(([^)\n]+)\)", text):
                target = urlsplit(href)
                if not target.scheme and not target.netloc and target.path:
                    item = posixpath.normpath(posixpath.join(posixpath.dirname(path), target.path))
                    self.assertIn(item, paths, f"{path} 引用 {href}")

    def test_selected(self):
        payload, count = build_pack(["z01", "Z02", "Z01"])
        self.assertEqual(count, 2)
        with zipfile.ZipFile(BytesIO(payload)) as archive:
            self.check_links(archive)
            self.assertFalse(any(path.startswith("answers/") for path in archive.namelist()))
            self.assertNotIn("lessons/Z03.md", archive.namelist())
            self.assertIn("](Z02.md)", archive.read("lessons/Z01.md").decode())
            template = next(source for _, source, _ in examples(LESSONS / "Z01.md") if TEST in source)
            self.assertEqual(archive.read("practice/Z01.py").decode(), template)
            self.assertEqual(archive.read("expected/Z01-demo-1.txt").decode(), "5\nNone\n8\n")
            self.assertIn("practice/boxes.py", archive.namelist())
            self.assertNotIn("practice/reading.py", archive.namelist())

    def test_with_keys(self):
        payload, count = build_pack([], answers=True)
        with zipfile.ZipFile(BytesIO(payload)) as archive:
            self.check_links(archive)
            keys = [name for name in archive.namelist() if re.fullmatch(r"answers/[A-Z]\d{2}\.md", name)]
            self.assertEqual(len(keys), count)
            self.assertIn("](../answers/Z01.md)", archive.read("lessons/Z01.md").decode())
            self.assertIn("](answers/incidents.md#分货)", archive.read("incidents.md").decode())
            self.assertIn("](lessons/Z01.md)", archive.read("terms.md").decode())
            self.assertIn("practice/reading.py", archive.namelist())
            self.assertTrue(archive.read("answers/reading-checked.txt").endswith(b"PASS reading\n"))
            for name in keys:
                stem = name.removesuffix(".md")
                self.assertIn(TEST, archive.read(stem + "-checked.py").decode())
                self.assertTrue(archive.read(stem + "-checked.txt").decode().endswith(f"PASS {stem[8:]}\n"))

    @unittest.skipUnless(shutil.which("node") and (KB.parent / ".reader-cache").is_dir(),
                         "网页导出需 Node.js 和已校验的排版组件")
    def test_portable_html(self):
        for answers in [False, True]:
            with self.subTest(answers=answers):
                self.check_html(answers)

    def check_html(self, answers):
        payload, count = build_pack([], html=True, answers=answers)
        with zipfile.ZipFile(BytesIO(payload)) as archive:
            self.check_links(archive)
            paths = set(archive.namelist())
            self.assertEqual(any(path.startswith("answers/") for path in paths), answers)
            pages = {name: PageLinks(archive.read(name).decode()) for name in paths if name.endswith(".html")}
            self.assertEqual(len(pages), 2 * count + 10 if answers else count + 6)
            for name, page in pages.items():
                for href in page.hrefs:
                    target = urlsplit(href)
                    if target.scheme in ("http", "https"):
                        continue
                    dest = posixpath.join(posixpath.dirname(name), unquote(target.path))
                    dest = posixpath.normpath(dest) if target.path else name
                    self.assertIn(dest, paths, (name, href))
                    if target.fragment:
                        self.assertIn(unquote(target.fragment), pages[dest].ids, (name, href))

    def test_unknown(self):
        with self.assertRaises(ValueError):
            build_pack(["../other"])


if __name__ == "__main__":
    unittest.main()
