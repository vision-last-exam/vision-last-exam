#!/usr/bin/env python3
"""Unit tests for the README table check in scripts/check_stats.py."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import check_stats as cs  # noqa: E402


class ReadmeTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        frozen = cs.load_frozen_v01_ids()
        cls.subset = {k: v for k, v in cs.load_tasks().items() if k in frozen}
        cls.readmes = {n: (cs.REPO_ROOT / n).read_text(encoding="utf-8") for n in ("README.md", "README_zh.md")}

    def test_repository_readmes_match(self) -> None:
        for name, text in self.readmes.items():
            with self.subTest(name):
                self.assertEqual(cs.readme_table_errors(text, self.subset), [])

    def test_wrong_or_missing_rows_are_reported(self) -> None:
        edits = {
            "capability count": ("| **34** | 15 | 8 | 11 |", "| **34** | 16 | 7 | 11 |", "I. Micro-Perception"),
            "domain count": ("| `med-*` | **11** |", "| `med-*` | **12** |", "med-*"),
            "domain share": ("| 9.0% | 6 | 1 | 4 |", "| 8.0% | 6 | 1 | 4 |", "med-*"),
            "missing domain": ("| `geo-*` |", "| `gee-*` |", "geo-*"),
            "total": ("| **122** | **77** | **30** | **15** |", "| **122** | **78** | **29** | **15** |", "total rows"),
        }
        for name, text in self.readmes.items():
            for case, (old, new, reported) in edits.items():
                with self.subTest(readme=name, case=case):
                    self.assertIn(old, text)
                    errors = cs.readme_table_errors(text.replace(old, new, 1), self.subset)
                    self.assertEqual(len(errors), 1, errors)
                    self.assertIn(reported, errors[0])


if __name__ == "__main__":
    unittest.main()
