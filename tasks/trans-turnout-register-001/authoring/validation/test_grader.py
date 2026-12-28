"""Run offline verifier regressions on temporary copies of the frozen files."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TASK = Path(__file__).resolve().parents[2]
GRADER = TASK / "tests" / "evaluate.py"
REFERENCE = (TASK / "tests" / "gt.json").read_bytes()
TRIAL = (TASK / "authoring" / "pilot" / "answer.json").read_bytes()
spec = importlib.util.spec_from_file_location("turnout_verifier", GRADER)
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


def survey(groups, name="F09.png"):
    return next(g["surveys"][name] for g in groups if name in g["surveys"])


def edited(edit, data=REFERENCE):
    groups = json.loads(data)
    item = survey(groups)
    edit(groups, item)
    return json.dumps(groups).encode("utf-8")


def rail_token(token):
    raw = edited(lambda g, item: item["rails"][0].__setitem__(1, "TOKEN"))
    return raw.replace(b'"TOKEN"', token)


class VerifierTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.gt = self.root / "gt.json"
        self.pred = self.root / "answer.json"
        self.gt.write_bytes(REFERENCE)

    def check(self, raw=None, reward=0, *, cli=False):
        if raw is not None:
            self.pred.write_bytes(raw)
        report = verifier.evaluate(self.gt, self.pred)
        self.assertIs(type(report["reward"]), int)
        self.assertEqual(report["reward"], reward, report)
        if not report["valid"]:
            self.assertTrue(report["error"])
        if cli:
            score_path = self.root / "reward.txt"
            report_path = self.root / "report.json"
            for f in (score_path, report_path):
                f.write_text("stale", encoding="ascii")
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    GRADER,
                    "--gt",
                    self.gt,
                    "--pred",
                    self.pred,
                    "--reward",
                    score_path,
                    "--report",
                    report_path,
                ],
                capture_output=True,
                timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(score_path.read_text("ascii"), f"{reward}\n")
            self.assertEqual(report, json.loads(report_path.read_bytes()))
            self.assertEqual(report, json.loads(result.stdout))
            self.assertFalse((self.root / "reward.json").exists())
        return report

    def test_reference_and_order(self):
        report = self.check(REFERENCE, 1, cli=True)
        self.assertEqual(report["all_correct_groups"], 17)
        self.assertEqual(report["correct_rails"], 340)
        groups = json.loads(REFERENCE)[::-1]
        for g in groups:
            g["surveys"] = dict(reversed(list(g["surveys"].items())))
        self.check(json.dumps(groups).encode(), 1)

    def test_blind_result_and_one_pixel_change(self):
        report = self.check(TRIAL, cli=True)
        self.assertTrue(report["valid"])
        self.assertEqual(report["correct_side_in_correct_group"], 17)
        self.assertEqual(report["pair_and_orientation"], 49)
        self.assertEqual(report["correct_crossings"], 49)
        self.assertEqual(report["correct_rails"], 339)
        self.assertEqual(report["wrong_photos"], ["F09.png"])
        self.assertEqual(
            report["wrong_rails"],
            [{"file": "F09.png", "row_index": 0, "rail": "LR", "abs_error": 9}],
        )
        self.assertEqual(survey(json.loads(TRIAL))["rails"][0][1], 117)
        self.check(edited(lambda g, p: p["rails"][0].__setitem__(1, 118), TRIAL), 1)

    def test_exact_rail_boundaries(self):
        for token in (b"118", b"134.0", b"1.18e2", b"118.000000000000000000000001"):
            self.check(rail_token(token), 1)
        for token in (
            b"117",
            b"135",
            b"117.999999999999999999999999999999999",
            b"134.000000000000000000000000000000001",
        ):
            self.assertEqual(self.check(rail_token(token))["correct_rails"], 339)

    def test_exact_euclidean_boundaries(self):
        x, y = survey(json.loads(REFERENCE))["crossing"]
        for sign in (-1, 1):
            edge = y + 4 * sign
            raw = edited(lambda g, p: p.update(crossing=[x, "TOKEN"]))
            self.check(raw.replace(b'"TOKEN"', str(edge).encode()), 1)
            outside = f"{edge}.000000000000000000001" if sign > 0 else f"{edge-1}.999999999999999999999"
            report = self.check(raw.replace(b'"TOKEN"', outside.encode()))
            self.assertEqual(report["correct_crossings"], 48)
        self.check(edited(lambda g, p: p.update(crossing=[x+4, y])), 1)
        self.check(edited(lambda g, p: p.update(crossing=[x+3, y+2])), 1)
        self.check(edited(lambda g, p: p.update(crossing=[x+4, y+1])))
        self.check(edited(lambda g, p: p.update(crossing=[x+3, y+3])))

    def test_wrong_associations_and_roles(self):
        def swap_groups(gs, _):
            a, b = (g["surveys"] for g in gs[:2])
            k, v = a.popitem()
            m, n = b.popitem()
            a[m], b[k] = n, v

        def swap_near(gs, item):
            other = survey(gs, "F01.png")
            other["near"], item["near"] = item["near"], other["near"]

        def swap_rails(_, item):
            row = item["rails"][0]
            row[1], row[2] = row[2], row[1]

        self.assertEqual(self.check(edited(swap_groups))["groups"], 15)
        self.assertEqual(self.check(edited(swap_near))["paired"], 47)
        self.assertEqual(self.check(edited(swap_rails))["correct_rails"], 338)
        self.check(edited(lambda g, p: p.update(flip=not p["flip"])))
        self.check(edited(lambda g, p: g[0].update(open_side="left")))

    def test_invalid_or_missing_fields(self):
        changes = [
            lambda g, p: g.pop(),
            lambda g, p: g.__setitem__(1, g[0]),
            lambda g, p: g[0].update(open_side="Left"),
            lambda g, p: g[0].update(other=1),
            lambda g, p: g[0].update(surveys=None),
            lambda g, p: g[0]["surveys"].popitem(),
            lambda g, p: p.update(other=1),
            lambda g, p: p.update(near="N99.png"),
            lambda g, p: p.update(near=survey(g, "F01.png")["near"]),
            lambda g, p: p.update(near=[]),
            lambda g, p: p.update(flip=1),
            lambda g, p: p.update(flip="true"),
            lambda g, p: p.update(crossing=0),
            lambda g, p: p.update(crossing=[1, True]),
            lambda g, p: p.update(crossing=[143]),
            lambda g, p: p.update(rails={}),
            lambda g, p: p["rails"].pop(),
            lambda g, p: p["rails"][0].pop(),
        ]
        for change in changes:
            self.assertFalse(self.check(edited(change))["valid"])
        for key in ("crossing", "rails", "near", "flip"):
            self.check(edited(lambda g, p: p.pop(key)))

    def test_numeric_types_and_overflow(self):
        for token in (
            b"null",
            b"true",
            b"false",
            b'"126"',
            b"[]",
            b"{}",
            b"NaN",
            b"-Infinity",
            b"Infinity",
            b"1e99999999999",
            b"1e-99999999999",
            b"9" * 6000,
        ):
            self.assertFalse(self.check(rail_token(token))["valid"])

    def test_json_and_duplicate_keys(self):
        for raw in (
            b"",
            b"null",
            b"[]",
            b"{}",
            b"false",
            b"\xff",
            REFERENCE[:-12],
            REFERENCE + REFERENCE,
            b"[" * 5000 + b"]" * 5000,
            REFERENCE.replace(b'"open_side"', b'" open_side"', 1),
            REFERENCE.replace(b'"surveys":', b'"surveys": {}, "surveys":', 1),
            REFERENCE.replace(b'"flip":', b'"fl\\u0069p": true, "flip":', 1),
            REFERENCE.replace(b'"F09.png":', b'"F09.png": {}, "F09.png":', 1),
        ):
            self.assertFalse(self.check(raw)["valid"])
        self.check(b"not JSON", cli=True)

    def test_large_json_whitespace_preserves_report(self):
        padding = b" " * (2 * 1024 * 1024)
        for raw, reward in ((REFERENCE, 1), (TRIAL, 0)):
            expected = self.check(raw, reward)
            self.assertEqual(self.check(padding + raw, reward, cli=True), expected)
        self.assertFalse(self.check(REFERENCE + padding + b"{}")["valid"])

    def test_missing_or_directory(self):
        self.check(cli=True)
        self.pred.mkdir()
        self.check(cli=True)

    def test_symlink(self):
        try:
            self.pred.symlink_to(self.gt)
        except OSError:
            self.skipTest("This environment does not allow symbolic links.")
        self.check(cli=True)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX only")
    def test_fifo(self):
        os.mkfifo(self.pred)
        self.check(cli=True)

    def test_invalid_reference(self):
        self.gt.write_bytes(b"{}")
        self.check(REFERENCE, cli=True)
        self.gt.unlink()
        self.check(REFERENCE, cli=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
