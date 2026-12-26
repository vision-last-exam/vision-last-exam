"""Synthetic replays only. No model, network or task checkout is needed."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vle_timeline import MAX_TEXT, _html, steps

try:
    from PIL import Image
except ImportError:
    Image = None


class TimelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "trajectory.json"
        self.record = {"task": "demo", "model": "example", "run": "A",
                       "steps": [{"action": "Look", "observation": "OK", "durationMs": 350}]}

    def read(self, value, run=None, model=None):
        self.path.write_text(json.dumps(value), encoding="utf-8")
        return steps(self.path, "demo", run, model)

    def test_website_selection(self):
        other = dict(self.record, run="B", steps=[{"action": "Stop"}])
        many = [dict(self.record, task="other"), self.record, other]
        self.assertEqual(self.read(self.record), self.record["steps"])
        self.assertEqual(self.read(many, "B"), [{"action": "Stop", "observation": ""}])
        for data, run in [(many, None), (many, "C"), ([self.record] * 2, "A")]:
            with self.assertRaises(ValueError):
                self.read(data, run)

    def test_website_model_and_unnamed_runs(self):
        other = dict(self.record, model="other", steps=[{"action": "Other"}])
        unnamed = dict(self.record, run=None, steps=[{"action": "Second"}])
        many = [other, self.record, dict(unnamed, task="another"), unnamed]
        self.assertEqual(self.read(many, "A", "other")[0]["action"], "Other")
        self.assertEqual(self.read(many, "2", "example")[0]["action"], "Second")
        self.assertEqual(steps(self.path, "vle/demo", model="other")[0]["action"], "Other")
        for run, model in [("A", None), ("1", "example"), (None, "missing")]:
            with self.subTest(run=run, model=model), self.assertRaises(ValueError):
                self.read(many, run, model)
        with self.assertRaises(ValueError):
            self.read([dict(self.record, run="2"), unnamed], "2", "example")
        self.read(self.record)
        self.assertEqual(steps(self.path), self.record["steps"])

    def test_atif(self):
        data = {"schema_version": "ATIF-v1.6", "session_id": "s", "steps": [
            {"step_id": 1, "source": "user", "message": "Count objects"},
            {"step_id": 2, "source": "agent", "message": "", "reasoning_content": "hidden",
             "tool_calls": [{"function_name": "inspect", "arguments": {"token": "hidden"}}],
             "observation": {"results": [{"content": [{"type": "text", "text": "one"},
                                                      {"type": "image", "url": "hidden"}]}]}},
        ]}
        rows = self.read(data, "s")
        self.assertIn("Count objects", rows[0]["action"])
        self.assertIn("inspect", rows[1]["action"])
        self.assertIn("one", rows[1]["observation"])
        self.assertNotIn("hidden", str(rows))
        with self.assertRaises(ValueError):
            self.read(data, "other")
        data["steps"].reverse()
        with self.assertRaises(ValueError):
            self.read(data)

    def test_atif_parallel_calls(self):
        calls = [{"function_name": "inspect", "tool_call_id": token} for token in ("a", "b")]
        results = [{"source_call_id": "b", "content": "10"}, {"source_call_id": "a", "content": "20"},
                   {"content": "unknown"}]
        step = {"step_id": 1, "source": "agent", "tool_calls": calls,
                "observation": {"results": results}}
        data = {"session_id": "s", "steps": [step]}
        row = self.read(data)[0]
        self.assertIn("Tool 1 · inspect\nTool 2 · inspect", row["action"])
        self.assertEqual(row["observation"], "[Tool 2] 10\n[Tool 1] 20\n[unmatched] unknown")
        calls[1]["tool_call_id"] = "a"
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.read(data)

    def test_atif_model_and_hidden_step(self):
        data = {"session_id": "s", "steps": [
            {"step_id": 1, "source": "agent", "message": "", "reasoning_content": "hidden"},
            {"step_id": 2, "source": "agent", "message": "Done",
             "observation": {"results": [{"content": "ID\tanswer\r\n123\t456\r789\t0"}]}},
        ]}
        with self.assertRaises(ValueError):
            self.read(data, model="example")
        data["agent"] = {"model_name": "example"}
        with self.assertRaises(ValueError):
            self.read(data, model="other")
        rows = self.read(data, "s", "example")
        self.assertEqual(rows[0]["action"], "agent · [no visible content]")
        self.assertNotIn("hidden", str(rows))
        self.assertEqual(rows[1]["observation"], "ID\tanswer\n123\t456\n789\t0")

    def test_malformed_input(self):
        with self.assertRaises(ValueError):
            steps(self.path, "demo")
        self.path.write_bytes(b'{"steps": [], "steps": []}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            steps(self.path, "demo")
        for data in [[], None, {}, dict(self.record, steps=[]), dict(self.record, task="other"),
                     dict(self.record, steps=[{"action": "  "}]),
                     dict(self.record, steps=[{"action": "x", "observation": 3}]),
                     dict(self.record, steps=[{"action": "x", "durationMs": -1}])]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                self.read(data)

    def test_plain_text_only(self):
        attack = "</script><img src=x onerror=alert(1)>"
        row = {"action": "\033[31m" + attack, "observation": "x" * (MAX_TEXT + 10),
               "image": "https://example.invalid/hidden.png"}
        rows = self.read(dict(self.record, steps=[row]))
        self.assertNotIn("\033", rows[0]["action"])
        self.assertEqual(len(rows[0]["observation"]), MAX_TEXT)
        page = _html(attack, rows)
        self.assertNotIn("<img", page)
        self.assertNotIn("example.invalid", page)
        self.assertEqual(page.count("</script>"), 1)
        self.assertIn("textContent", page)

    @unittest.skipUnless(Image, "optional Pillow dependency")
    def test_local_screenshots(self):
        root = self.path.parent
        (root / "frames").mkdir()
        for suffix in ("png", "jpg", "jpeg", "webp"):
            if suffix == "webp" and ".webp" not in Image.registered_extensions():
                continue
            name = "frames/screen." + suffix
            Image.new("RGB", (4, 3), "blue").save(root / name)
            row = {"action": "Check", "image": name, "cursor": [0.3, 1]}
            plain = self.read(dict(self.record, steps=[row, {"action": "Done"}]))
            self.assertNotIn("image", plain[0])
            rows = steps(self.path, "demo", images=root)
            self.assertEqual(rows[0]["cursor"], [0.3, 1])
            self.assertNotIn("image", rows[1])
            self.assertIn("data:image/png;base64,", _html("demo", rows))
            self.assertNotIn(name, _html("demo", rows))
        self.read(dict(self.record, steps=[row, row]))
        with patch("vle_timeline.IMAGE_BUDGET", len(rows[0]["image"]) + 1):
            with self.assertRaisesRegex(ValueError, "byte limit"):
                steps(self.path, "demo", images=root)

    @unittest.skipUnless(Image, "optional Pillow dependency")
    def test_reject_unsafe_screenshots(self):
        root = self.path.parent
        Image.new("RGB", (4, 3)).save(root / "ok.png")
        Image.new("RGB", (8200, 1)).save(root / "big.png")
        (root / "link.png").symlink_to(root / "ok.png")
        (root / "bad.png").write_bytes(b"<svg>")
        for name in ["../ok.png", "https://example.org/a.png", "/file.png", "link.png",
                     "bad.png", "f.svg", "big.png", "missing.png"]:
            self.read(dict(self.record, steps=[{"action": "Inspect", "image": name}]))
            with self.subTest(name=name), self.assertRaises(ValueError):
                steps(self.path, "demo", images=root)
        for cursor in [[0, 2], [True, 0.4], [0.5], "0.1,0.3"]:
            row = {"action": "Inspect", "image": "ok.png", "cursor": cursor}
            self.read(dict(self.record, steps=[row]))
            with self.subTest(cursor=cursor), self.assertRaises(ValueError):
                steps(self.path, "demo", images=root)


if __name__ == "__main__":
    unittest.main()
