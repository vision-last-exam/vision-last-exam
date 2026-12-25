#!/usr/bin/env python3
"""Unit tests for scripts/validate_tasks.py (runs in <0.5s, stdlib only)."""

from __future__ import annotations

import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import validate_tasks as vt  # noqa: E402


def make_png(text_comment: str = "") -> bytes:
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_d = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    ihdr = struct.pack(">I4s", len(ihdr_d), b"IHDR") + ihdr_d + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr_d) & 0xFFFFFFFF)
    chunks = [sig, ihdr]
    if text_comment:
        td = b"Comment\x00" + text_comment.encode("utf-8")
        chunks.append(struct.pack(">I4s", len(td), b"tEXt") + td + struct.pack(">I", zlib.crc32(b"tEXt" + td) & 0xFFFFFFFF))
    raw_px = zlib.compress(b"\x00" + b"\x00" * 6 + b"\x00" + b"\x00" * 6)
    chunks.append(struct.pack(">I4s", len(raw_px), b"IDAT") + raw_px + struct.pack(">I", zlib.crc32(b"IDAT" + raw_px) & 0xFFFFFFFF))
    chunks.append(struct.pack(">I4s", 0, b"IEND") + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF))
    return b"".join(chunks)


def populate_valid_task(root: Path, task_id: str = "phys-unit-demo-001", source_id: str = "10.5281/zenodo.9999999") -> Path:
    t = root / task_id
    (t / "environment" / "assets").mkdir(parents=True)
    (t / "solution").mkdir()
    (t / "tests").mkdir()
    (t / "authoring" / "provenance").mkdir(parents=True)
    (t / "NOTICE").write_text("Dataset attribution under CC-BY-4.0\n", encoding="utf-8")
    (t / "authoring" / "provenance" / "notes.md").write_text("Extracted from raw sweep.\n", encoding="utf-8")
    (t / "environment" / "Dockerfile").write_text(
        "FROM python:3.11-slim\nWORKDIR /workspace\nCOPY assets/ /workspace/\n",
        encoding="utf-8",
    )
    (t / "environment" / "assets" / "sample.png").write_bytes(make_png())
    (t / "instruction.md").write_text(
        "Inspect `/workspace/sample.png` and write JSON output to `/workspace/answer.json`.\n",
        encoding="utf-8",
    )
    (t / "solution" / "solve.sh").write_text("#!/usr/bin/env bash\necho '{}' > /workspace/answer.json\n", encoding="utf-8")
    (t / "tests" / "test.sh").write_text(
        "#!/usr/bin/env bash\npython3 evaluate.py > /logs/verifier/report.json\necho 1 > /logs/verifier/reward.txt\n",
        encoding="utf-8",
    )
    (t / "tests" / "evaluate.py").write_text("import json\nprint(json.dumps({'reward': 1}))\n", encoding="utf-8")
    (t / "tests" / "gt.json").write_text("{}\n", encoding="utf-8")
    (t / "task.toml").write_text(
        f'''schema_version = "1.4"
artifacts = [{{ source = "/workspace/answer.json", destination = "answer.json" }}]

[task]
name = "vle/{task_id}"
version = "0.1.0"
description = "Unit test fixture"
keywords = ["vle", "phys"]

[metadata]
domain = "D01 Physical Sciences"
capability = "I. Micro-Perception"
modality = "multi_image"
source_platform = "zenodo"
source_id = "{source_id}"
source_license = "CC-BY-4.0"
face_policy = "strict_zero_face"
audio_removed = true
image_count = 1
image_resolution = "2x2"
reward_rule = "binary {{0, 1}}"

[agent]
timeout_sec = 7200

[environment]
build_timeout_sec = 600
cpus = 4
memory_mb = 8192
storage_mb = 10240
workdir = "/workspace"
network_mode = "public"

[verifier]
timeout_sec = 120
''',
        encoding="utf-8",
    )
    return t


class ValidateTasksTests(unittest.TestCase):
    def test_valid_harbor_task_with_authoring_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td))
            errs, warns = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=True)
            self.assertEqual(errs, [])
            self.assertEqual(warns, [])

    def test_catches_structural_code_and_leak_violations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td))
            (t / "validation").mkdir()
            (t / "validation" / "log.json").write_text("{}", encoding="utf-8")
            (t / "DATA_SOURCES.md").write_text("notes", encoding="utf-8")
            (t / "environment" / "assets.zip").write_bytes(b"PK\x03\x04")
            (t / "environment" / "Dockerfile").write_text(
                "FROM --platform=linux/amd64 python:3.11-slim\nRUN apt-get install -y ffmpeg=7:5.1\nCOPY solution/ /tmp/\n",
                encoding="utf-8",
            )
            (t / "tests" / "evaluate.py").write_text(
                "import urllib.request\nopen('reward.json', 'w').write('0.5')\n",
                encoding="utf-8",
            )
            (t / "environment" / "assets" / "sample.png").write_bytes(
                make_png("Source: https://zenodo.org/records/9999999")
            )
            errs, _ = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=True)
            joined = "\n".join(errs)
            self.assertIn("DATA_SOURCES.md", joined)
            self.assertIn("validation/", joined)
            self.assertIn("assets.zip", joined)
            self.assertIn("--platform=", joined)
            self.assertIn("pins apt package version", joined)
            self.assertIn("solution/ or tests/", joined)
            self.assertIn("reward.json", joined)
            self.assertIn("urllib", joined)
            self.assertIn("https://", joined)

    def test_duplicate_source_emits_warning_not_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td), source_id="BV1WS4y1N7bH")
            src_idx = {("zenodo", "BV1WS4y1N7bH"): ["phys-existing-001"]}
            errs, warns = vt.validate_task(t, frozen_tasks={}, source_idx=src_idx, bigram_idx={}, check_media=True)
            self.assertEqual(errs, [])
            self.assertEqual(len(warns), 1)
            self.assertIn("phys-existing-001", warns[0])


if __name__ == "__main__":
    unittest.main()
