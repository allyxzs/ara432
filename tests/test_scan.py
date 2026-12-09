from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from ara432.analyzer import ScanError, markdown, scan
from ara432.cli import main


class RepoFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Regressa Test")
        self.git("config", "user.email", "regressa@example.test")
        self.put("src/cart.py", "def checkout(value):\n    return value\n")
        self.put("tests/test_cart.py", "def test_checkout():\n    assert True\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")

    def tearDown(self): self.temp.cleanup()
    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True).stdout
    def put(self, path, content):
        p = self.repo / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


class TestScan(RepoFixture):
    def test_working_diff_ranks_sensitive_code_and_finds_test_and_symbol(self):
        self.put("src/cart.py", "def checkout(value):\n    if value < 0:\n        raise ValueError('payment invalid')\n    return value\n")
        self.put("README.md", "Documentation\n")
        report = scan(str(self.repo))
        self.assertEqual(report["summary"]["files"], 2)
        change = report["changes"][0]
        self.assertEqual(change["path"], "src/cart.py")
        self.assertEqual(change["priority"], "alta")
        self.assertIn("checkout", change["symbols"])
        self.assertEqual(change["related_tests"], ["tests/test_cart.py"])
        self.assertIn("READ", markdown(report).upper())
        self.assertEqual(main(["scan", str(self.repo), "--fail-on", "alta", "--format", "json", "--output", str(self.repo / "report.json")]), 2)
        self.assertEqual(json.loads((self.repo / "report.json").read_text())["summary"]["high"], 1)

    def test_staged_and_range_and_paths_with_spaces(self):
        self.put("src/cart.py", "def checkout(value):\n    return value * 2\n")
        self.git("add", "src/cart.py")
        self.put("src/cart.py", "def checkout(value):\n    return value * 3\n")
        staged = scan(str(self.repo), mode="staged")
        self.assertEqual(staged["changes"][0]["additions"], 1)
        self.git("commit", "-qm", "change")
        self.put("docs/a note.md", "note\n")
        ranged = scan(str(self.repo), mode="range", base="HEAD~1", head="HEAD")
        self.assertEqual([x["path"] for x in ranged["changes"]], ["src/cart.py"])
        working = scan(str(self.repo))
        self.assertIn("docs/a note.md", [x["path"] for x in working["changes"]])

    def test_no_diff_and_invalid_ref(self):
        self.assertEqual(scan(str(self.repo))["summary"]["files"], 0)
        with self.assertRaises(ScanError): scan(str(self.repo), mode="range", base="bad-ref")

    def test_unborn_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q", folder], check=True)
            Path(folder, "first.py").write_text("def start():\n    return 1\n")
            self.assertEqual(scan(folder)["changes"][0]["path"], "first.py")


if __name__ == "__main__": unittest.main()
