#!/usr/bin/env python3
"""Unit tests for scripts/validate_tasks.py (runs in <0.5s, stdlib only)."""

from __future__ import annotations

import fnmatch
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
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
    def test_invalid_section_shapes_report_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            task = populate_valid_task(Path(td))
            config = task / "task.toml"
            original = config.read_text(encoding="utf-8")
            for section in ("task", "metadata", "agent", "environment", "verifier"):
                with self.subTest(section=section):
                    config.write_text(original.replace(f"[{section}]", f"[[{section}]]"), encoding="utf-8")
                    errors, _ = vt.validate_task(task, {}, {}, {}, check_media=False)
                    self.assertIn(f"[{section}] must be a TOML table", errors)

    def test_container_values_in_enum_fields_report_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            task = populate_valid_task(Path(td))
            config = task / "task.toml"
            original = config.read_text(encoding="utf-8")
            for key in ("capability", "modality", "face_policy", "environment_mode"):
                with self.subTest(key=key):
                    lines = [line for line in original.splitlines() if not line.startswith(key + " =")]
                    section = "[verifier]" if key == "environment_mode" else "[metadata]"
                    lines.insert(lines.index(section) + 1, f"{key} = []")
                    config.write_text("\n".join(lines), encoding="utf-8")
                    errors, _ = vt.validate_task(task, {}, {}, {}, check_media=False)
                    self.assertTrue(any(f"{section}.{key}" in e for e in errors), errors)

    def test_valid_harbor_task_with_authoring_passes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td))
            errs, warns = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=True)
            self.assertEqual(errs, [])
            self.assertEqual(warns, [])

    def test_multi_image_requires_audio_removed_even_without_media_probe(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            task = populate_valid_task(Path(td))
            config = task / "task.toml"
            config.write_text(config.read_text(encoding="utf-8").replace(
                "audio_removed = true", "audio_removed = false"
            ), encoding="utf-8")
            for check_media in (False, True):
                with self.subTest(check_media=check_media):
                    errors, _ = vt.validate_task(
                        task, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=check_media
                    )
                    self.assertIn("modality='multi_image' requires audio_removed = true", errors)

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

    def test_xmp_schema_uris_do_not_hide_a_source_link(self) -> None:
        packet = (
            '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            '<rdf:Description xmlns:xmp="http://ns.adobe.com/xap/1.0/" xmlns:dc="http://purl.org/dc/elements/1.1/">'
            "<dc:source>{}</dc:source></rdf:Description></rdf:RDF></x:xmpmeta>"
        )
        for source, leaked in (("lab camera", False), ("https://www.youtube.com/watch?v=abc", True), ("BV1WS4y1N7bH", True)):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as td:
                image = Path(td) / "sample.png"
                image.write_bytes(make_png(packet.format(source)))
                errors: list[str] = []
                vt.scan_image_file(image, task_dir=Path(td), source_id="", errors=errors)
                self.assertEqual(any("potential provenance" in e for e in errors), leaked, errors)

    def test_media_suffixes_cover_the_prescreen_lists(self) -> None:
        import prescreen_media as pm

        self.assertLessEqual(pm.VIDEO_SUFFIXES, vt.VIDEO_SUFFIXES)
        self.assertLessEqual(pm.AUDIO_SUFFIXES, vt.AUDIO_SUFFIXES)
        self.assertLessEqual(pm.IMAGE_SUFFIXES, vt.IMAGE_SUFFIXES)

    def test_duplicate_source_emits_warning_not_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td), source_id="BV1WS4y1N7bH")
            src_idx = {("zenodo", "BV1WS4y1N7bH"): ["phys-existing-001"]}
            errs, warns = vt.validate_task(t, frozen_tasks={}, source_idx=src_idx, bigram_idx={}, check_media=True)
            self.assertEqual(errs, [])
            self.assertEqual(len(warns), 1)
            self.assertIn("phys-existing-001", warns[0])


    def test_scoped_validation_requires_sparse_assets_but_full_corpus_can_skip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            task = populate_valid_task(root / "tasks")
            other = populate_valid_task(root / "tasks", "phys-other-demo-001")
            nested = task / "environment" / "assets" / "nested" / "séquence.png"
            nested.parent.mkdir()
            nested.write_bytes(make_png())

            def git(*args: str) -> None:
                subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)

            git("init")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-m", "Add fixture tasks")
            git("sparse-checkout", "set", "--no-cone", "/*",
                "!/tasks/*/environment/assets/*", "!/tasks/*/environment/assets/**", "!/media/**")
            self.assertFalse(nested.exists())
            with mock.patch.object(vt, "REPO_ROOT", root):
                kwargs = dict(frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=True)
                errors, _ = vt.validate_task(task, **kwargs)
                self.assertEqual(errors, [])  # full-corpus pass is intentionally sparse
                errors, _ = vt.validate_task(task, require_materialized_media=True, **kwargs)
                self.assertIn("2 tracked environment/assets file(s) not materialized", "\n".join(errors))
                # Same recursive re-inclusion pattern used by the CI workflow.
                git("sparse-checkout", "add", f"/tasks/{task.name}/environment/assets/**")
                self.assertTrue(nested.is_file())
                self.assertFalse((other / "environment" / "assets" / "sample.png").exists())
                errors, _ = vt.validate_task(task, require_materialized_media=True, **kwargs)
                self.assertEqual(errors, [])

    def check_sidecar(self, sidecar_probe: dict | None, modality: str = "audio_visual", audio_removed: bool = False) -> list[str]:
        """Mock ffprobe, not the validator, so all branches run without ffmpeg."""
        with tempfile.TemporaryDirectory() as td:
            task = Path(td)
            assets = task / "environment" / "assets"
            assets.mkdir(parents=True)
            (assets / "silent.mp4").write_bytes(b"synthetic video placeholder")
            (assets / "sidecar.wav").write_bytes(b"synthetic audio placeholder")
            video_probe = {"streams": [{"codec_type": "video", "width": 16, "height": 16}]}

            def probe(command: list[str], **kwargs: object) -> str:
                if Path(command[-1]).suffix == ".mp4":
                    return json.dumps(video_probe)
                if sidecar_probe is None:
                    raise subprocess.CalledProcessError(1, command)
                return json.dumps(sidecar_probe)

            errors: list[str] = []
            with mock.patch.object(vt.shutil, "which", return_value="ffprobe"), mock.patch.object(
                vt.subprocess, "check_output", side_effect=probe
            ) as calls:
                vt.check_media_and_size(
                    task, False,
                    {"modality": modality, "audio_removed": audio_removed,
                     "source_id": "fixture-987654", "video_resolution": "16x16"},
                    errors, [],
                )
                self.assertEqual({Path(c.args[0][-1]).name for c in calls.call_args_list},
                                 {"silent.mp4", "sidecar.wav"})
            return errors

    def test_valid_standalone_audio_satisfies_audio_visual(self) -> None:
        self.assertEqual(self.check_sidecar({"streams": [{"codec_type": "audio"}]}), [])

    def test_invalid_or_streamless_standalone_audio_does_not_satisfy_audio_visual(self) -> None:
        for probe, message in [(None, "ffprobe failed"), ({"streams": []}, "no decodable audio stream")]:
            with self.subTest(probe=probe):
                errors = "\n".join(self.check_sidecar(probe))
                self.assertIn("sidecar.wav", errors)
                self.assertIn(message, errors)
                self.assertIn("nor valid standalone audio streams", errors)

    def test_standalone_audio_metadata_uses_video_anti_leak_rules(self) -> None:
        errors = "\n".join(self.check_sidecar({
            "format": {"tags": {"comment": "https://zenodo.org/records/987654",
                                "title": "fixture-987654"}},
            "streams": [{"codec_type": "audio", "tags": {"location": "+0.0+0.0/"}}],
        }))
        self.assertIn("sidecar.wav: potential provenance leak in metadata format.comment", errors)
        self.assertIn("source_id 'fixture-987654' leaked in metadata format.title", errors)
        self.assertIn("GPS/location metadata present in stream[0].location", errors)

    def test_standalone_audio_rejected_when_audio_removed(self) -> None:
        probe = {"streams": [{"codec_type": "audio"}]}
        for modality in ("silent_video", "multi_image"):
            with self.subTest(modality=modality):
                self.assertIn("must not contain standalone audio",
                              "\n".join(self.check_sidecar(probe, modality, True)))

    def test_ffprobe_absent_retains_optional_media_probe_behavior(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            assets = Path(td) / "environment" / "assets"
            assets.mkdir(parents=True)
            (assets / "sidecar.wav").write_bytes(b"placeholder")
            errors: list[str] = []
            with mock.patch.object(vt.shutil, "which", return_value=None), mock.patch.object(
                vt.subprocess, "check_output"
            ) as calls:
                vt.check_media_and_size(Path(td), False, {"modality": "audio_visual"}, errors, [])
                calls.assert_not_called()
            self.assertEqual(errors, [])

    def test_registry_hash_drift_warns_by_default_and_fails_in_strict_mode(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            populate_valid_task(root / "tasks", "phys-frozen-001")
            frozen = {"phys-frozen-001": {"git_tree": "aaaaaaa000000000000000000000000000000000"}}
            fake_ls = ["040000 tree bbbbbbb000000000000000000000000000000000\ttasks/phys-frozen-001"]
            with mock.patch.object(vt, "REPO_ROOT", root), mock.patch.object(vt, "git_lines", return_value=fake_ls):
                errs, warns = vt.validate_registry_integrity(frozen, strict_hashes=False)
                self.assertEqual(errs, [])
                self.assertEqual(len(warns), 1)
                strict_errs, strict_warns = vt.validate_registry_integrity(frozen, strict_hashes=True)
                self.assertEqual(len(strict_errs), 1)
                self.assertEqual(strict_warns, [])

    def test_pr_diff_allows_pure_frozen_repair_but_blocks_mixed_or_multi_new(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            populate_valid_task(root / "tasks", "phys-frozen-001")
            populate_valid_task(root / "tasks", "phys-frozen-002")
            populate_valid_task(root / "tasks", "phys-new-001")
            populate_valid_task(root / "tasks", "phys-new-002")
            frozen = {"phys-frozen-001": {}, "phys-frozen-002": {}}

            with mock.patch.object(vt, "REPO_ROOT", root):
                # 1. Pure batched frozen-task repair passes without manual label
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "M\ttasks/phys-frozen-001/tests/evaluate.py",
                        "M\ttasks/phys-frozen-002/tests/evaluate.py",
                    ],
                ):
                    errs, dirs = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                    self.assertEqual(errs, [])
                    self.assertEqual(len(dirs), 2)

                # 2. Mixed new task + frozen task is blocked
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "A\ttasks/phys-new-001/task.toml",
                        "M\ttasks/phys-frozen-001/tests/evaluate.py",
                    ],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                    self.assertIn("mixes new task(s)", "\n".join(errs))

                # 3. Multiple new tasks in 1 PR are blocked
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "A\ttasks/phys-new-001/task.toml",
                        "A\ttasks/phys-new-002/task.toml",
                    ],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                    self.assertIn("1 PR = 1 Task rule violated", "\n".join(errs))

                # 4. Frozen repair modifying outside repo files without infra label is blocked
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "M\ttasks/phys-frozen-001/tests/evaluate.py",
                        "M\tscripts/validate_tasks.py",
                    ],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                    self.assertIn("only modify files under tasks/", "\n".join(errs))

                # 5. Stale task-fix or infra labels CANNOT unlock multiple new tasks or mixed new+frozen PRs
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "A\ttasks/phys-new-001/task.toml",
                        "A\ttasks/phys-new-002/task.toml",
                    ],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=True, allow_repo_changes=True)
                    self.assertIn("1 PR = 1 Task rule violated", "\n".join(errs))

                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=[
                        "A\ttasks/phys-new-001/task.toml",
                        "M\ttasks/phys-frozen-001/tests/evaluate.py",
                    ],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=True, allow_repo_changes=True)
                    self.assertIn("mixes new task(s)", "\n".join(errs))

                # 6. Frozen v0.1 ground truth / media edits require explicit override
                with mock.patch.object(
                    vt,
                    "git_lines",
                    return_value=["M\ttasks/phys-frozen-001/tests/gt.json"],
                ):
                    errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                    self.assertIn("protected media/ground-truth", "\n".join(errs))
                    errs_ok, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=True, allow_repo_changes=False)
                    self.assertEqual(errs_ok, [])

    def test_pr_diff_treats_tasks_already_in_the_base_as_existing(self) -> None:
        frozen = {"phys-frozen-001": {}}

        def scope_errors(*diff: str) -> str:
            with mock.patch.object(vt, "git_lines", return_value=list(diff)):
                errs, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
            return "\n".join(errs)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for tid in ("phys-frozen-001", "phys-merged-001", "phys-merged-002"):
                populate_valid_task(root / "tasks", tid)
            merged_1 = "M\ttasks/phys-merged-001/tests/evaluate.py"
            merged_2 = "M\ttasks/phys-merged-002/task.toml"
            with mock.patch.object(vt, "REPO_ROOT", root):
                # A batched repair may cover several merged tasks, with or without frozen ones.
                self.assertEqual(scope_errors(merged_1, merged_2), "")
                self.assertEqual(scope_errors(merged_1, "M\ttasks/phys-frozen-001/tests/evaluate.py"), "")
                self.assertEqual(scope_errors("A\ttasks/phys-merged-001/authoring/notes.md"), "")
                # It still cannot carry a new task or outer repository files.
                self.assertIn("mixes new task(s)", scope_errors(merged_1, "A\ttasks/phys-new-001/task.toml"))
                self.assertIn("only modify files under tasks/", scope_errors(merged_1, "M\tREADME.md"))
                # Renaming a task folder creates a new task ID.
                self.assertIn(
                    "1 PR = 1 Task rule violated",
                    scope_errors(
                        "R100\ttasks/phys-merged-001/task.toml\ttasks/phys-new-001/task.toml",
                        "A\ttasks/phys-new-002/task.toml",
                    ),
                )

    def test_dockerfile_hf_fetch_requires_pinned_sha_and_checksum_outside_comments(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td), "phys-hf-demo-001")
            (t / "environment" / "assets" / "sample.png").unlink()
            # Comment mention alone must fail
            (t / "environment" / "Dockerfile").write_text(
                "FROM python:3.11-slim\n# TODO: vision-last-exam/vle-assets\nWORKDIR /workspace\n",
                encoding="utf-8",
            )
            errs, _ = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertIn("must provide input media", "\n".join(errs))

            # Valid 40-char SHA URL + sha256sum passes
            sha = "a" * 40
            (t / "environment" / "Dockerfile").write_text(
                "FROM python:3.11-slim\n"
                "WORKDIR /workspace\n"
                f'RUN curl -fsSL "https://huggingface.co/datasets/vision-last-exam/vle-assets/resolve/{sha}/tasks/phys-hf-demo-001/sample.png" -o /workspace/sample.png '
                '&& printf "deadbeef  /workspace/sample.png\\n" | sha256sum -c -\n',
                encoding="utf-8",
            )
            errs2, _ = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertEqual(errs2, [])

    def test_apt_version_pins_are_found_across_continued_lines(self) -> None:
        cases = {
            "RUN apt-get install -y ffmpeg=7:5.1": True,
            "RUN apt-get update \\\n    && apt-get install -y \\\n    curl \\\n    ffmpeg=7:5.1": True,
            "RUN apt install -y libc6:amd64=2.36-9": True,
            "RUN apt-get install -y ffmpeg \\\n    && OMP_NUM_THREADS=1 python3 -m pip install numpy==1.26.4": False,
            "RUN apt-get -o Acquire::Retries=3 install -y ffmpeg": False,
            "# RUN apt-get install -y ffmpeg=7:5.1": False,
        }
        for command, pinned in cases.items():
            with self.subTest(command=command), tempfile.TemporaryDirectory() as td:
                task = populate_valid_task(Path(td))
                dockerfile = task / "environment" / "Dockerfile"
                dockerfile.write_text(dockerfile.read_text(encoding="utf-8") + command + "\n", encoding="utf-8")
                errors, _ = vt.validate_task(task, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
                self.assertEqual(any("pins apt package version" in e for e in errors), pinned, errors)

    def test_grader_helper_modules_must_be_offline(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            task = populate_valid_task(Path(td))
            (task / "tests" / "evaluate.py").write_text("import judge\n", encoding="utf-8")
            helper = task / "tests" / "judge.py"
            helper.write_text("import json\n", encoding="utf-8")
            errors, _ = vt.validate_task(task, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertEqual(errors, [])
            helper.write_text("import requests\n", encoding="utf-8")
            errors, _ = vt.validate_task(task, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertEqual(len(errors), 1, errors)
            self.assertIn("tests/judge.py imports forbidden network/API module 'requests'", errors[0])

    def test_unexpected_directory_reported_once_and_helper_scripts(self) -> None:
        # 1. Unexpected top-level dir with multiple files emits exactly 1 directory error
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td))
            (t / "validation").mkdir()
            (t / "validation" / "a.json").write_text("{}", encoding="utf-8")
            (t / "validation" / "b.json").write_text("{}", encoding="utf-8")
            errs, _ = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            dir_errs = [e for e in errs if "unexpected directory 'validation/'" in e]
            self.assertEqual(len(dir_errs), 1)

        # 2. stage_large_assets dry-run snippet requires 40-char SHA, encodes paths, and replaces COPY assets/
        if (SCRIPT_DIR / "stage_large_assets.py").is_file():
            import stage_large_assets as sla

            with tempfile.TemporaryDirectory() as td:
                mdir = Path(td) / "raw"
                mdir.mkdir()
                (mdir / "input clip.mp4").write_bytes(b"fake-video-payload")
                files = sla.collect_media_files(mdir)
                sha = "deadbeef" * 5
                snippet = sla.render_dockerfile_snippet("phys-demo-001", sha, files)
                self.assertIn(f"vision-last-exam/vle-assets/resolve/{sha}/tasks/phys-demo-001/input%20clip.mp4", snippet)
                self.assertIn("sha256sum -c -", snippet)
                df_in = 'FROM python:3.11-slim\nWORKDIR /workspace\nCOPY assets/ /workspace/\nCMD ["sleep", "infinity"]\n'
                patched = sla.patch_dockerfile_text(df_in, snippet)
                self.assertNotIn("COPY assets/", patched)
                self.assertIn(sla.BLOCK_BEGIN, patched)
                # Re-running is idempotent
                patched_again = sla.patch_dockerfile_text(patched, snippet)
                self.assertEqual(patched_again.count(sla.BLOCK_BEGIN), 1)

        # 3. update_contributors computes per-source cap (1.5) globally before co-author split,
        #    and awards 0 released points to staged (unreleased) tasks
        if (SCRIPT_DIR / "update_contributors.py").is_file():
            import update_contributors as uc

            task_records = [
                {"task_id": "phys-a-001", "source_key": "zenodo:111", "authors": ["alice", "bob"], "released": True},
                {"task_id": "phys-a-002", "source_key": "zenodo:111", "authors": ["alice", "bob"], "released": True},
                {"task_id": "phys-a-003", "source_key": "zenodo:111", "authors": ["alice", "bob"], "released": True},
                {"task_id": "phys-a-004", "source_key": "zenodo:111", "authors": ["alice", "bob"], "released": True},
                {"task_id": "med-b-001", "source_key": "zenodo:222", "authors": ["alice"], "released": False},
            ]
            pts = uc.compute_global_task_points(task_records)
            # 1.0 + 0.25 + 0.25 + 0.0 (capped at 1.5 globally) split across 2 co-authors => 0.75 each
            self.assertEqual(pts["alice"], 0.75)
            self.assertEqual(pts["bob"], 0.75)

    def test_answer_keywords_are_found_in_folders_and_plurals(self) -> None:
        import stage_large_assets as sla

        cases = {
            "gt/001.png": True, "ground_truth/a.png": True, "answers.png": True, "set1/solutions.png": True,
            "clip_gt.png": True, "clips/001.png": False, "length.png": False, "weight/a.png": False,
        }
        for rel, flagged in cases.items():
            with self.subTest(rel=rel), tempfile.TemporaryDirectory() as td:
                task = populate_valid_task(Path(td))
                assets = task / "environment" / "assets"
                (assets / "sample.png").unlink()
                (assets / rel).parent.mkdir(parents=True, exist_ok=True)
                (assets / rel).write_bytes(make_png())
                errors, _ = vt.validate_task(task, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=True)
                self.assertEqual(any("answer/gt keyword" in e for e in errors), flagged, errors)
                if flagged:
                    with self.assertRaisesRegex(ValueError, "answer/gt keyword"):
                        sla.collect_media_files(assets)
                else:
                    self.assertEqual([f[0] for f in sla.collect_media_files(assets)], [rel])

    def test_new_task_rejects_placeholder_source_and_prompt_gt_leak(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            t = populate_valid_task(Path(td))
            cfg = t / "task.toml"
            orig_toml = cfg.read_text(encoding="utf-8")
            # Controlled simulation provenance is allowed in CI (evaluated by AI/human review)
            cfg.write_text(orig_toml.replace('source_platform = "zenodo"', 'source_platform = "simulated"'), encoding="utf-8")
            errs_sim, _ = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertFalse(any("cannot be a placeholder" in e for e in errs_sim), errs_sim)

            # Empty/placeholder source tokens remain rejected in CI
            cfg.write_text(orig_toml.replace('source_platform = "zenodo"', 'source_platform = "placeholder"'), encoding="utf-8")
            ans = {"tags": {"v1": "jade", "v2": "pink", "v3": "jade", "v4": "pink"}}
            (t / "solution" / "solve.sh").write_text(
                "#!/usr/bin/env bash\ncat <<'EOF' > /workspace/answer.json\n" + json.dumps(ans) + "\nEOF\n",
                encoding="utf-8",
            )
            (t / "instruction.md").write_text(
                'Format:\n```json\n{"tags": {"v1": "jade", "v2": "pink"}}\n```\n',
                encoding="utf-8",
            )
            errs, warns = vt.validate_task(t, frozen_tasks={}, source_idx={}, bigram_idx={}, check_media=False)
            self.assertTrue(any("cannot be a placeholder" in e for e in errs), errs)
            self.assertTrue(any("literally matches ground-truth labels" in e for e in errs), errs)
            self.assertTrue(any("strictly periodic categorical label sequence" in w for w in warns), warns)
            # Frozen v0.1 tasks remain exempt from new-task anti-slop errors
            errs_f, _ = vt.validate_task(
                t, frozen_tasks={t.name: {"git_tree": "abc"}}, source_idx={}, bigram_idx={}, check_media=False
            )
            self.assertFalse(any("cannot be a placeholder" in e for e in errs_f))
            self.assertFalse(any("literally matches ground-truth labels" in e for e in errs_f))

    def test_staged_file_names_survive_shell_and_glob_characters(self) -> None:
        import stage_large_assets as sla

        with tempfile.TemporaryDirectory() as td:
            media = Path(td) / "workspace"
            media.mkdir()
            for name in ("50%_speed.mp4", "take[1].mp4", "input clip.mp4"):
                (media / name).write_bytes(name.encode())
            files = sla.collect_media_files(media)

            # Run the generated checksum command against the real files.
            snippet = sla.render_dockerfile_snippet("phys-demo-001", "a" * 40, files)
            command = next(line for line in snippet.splitlines() if "sha256sum -c -" in line).strip().removeprefix("&& ")
            result = subprocess.run(
                ["sh", "-c", command.replace("/workspace/", f"{media}/")], capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout.count(": OK"), len(files))

            api = mock.Mock()
            api.upload_folder.return_value = mock.Mock(oid="a" * 40, pr_url="", pr_revision="")
            with mock.patch.dict(sys.modules, {"huggingface_hub": mock.Mock(HfApi=lambda: api)}):
                sla.upload_via_hf_pr("phys-demo-001", media, [rel for rel, *_ in files])
            patterns = api.upload_folder.call_args.kwargs["allow_patterns"]
            for rel, *_ in files:
                self.assertTrue(any(fnmatch.fnmatch(rel, pattern) for pattern in patterns), rel)

    def test_near_static_video_emits_warning(self) -> None:
        warns: list[str] = []
        fake_proc = mock.Mock(returncode=0, stdout=bytes([120] * (256 * 4)))
        with mock.patch("shutil.which", return_value="/usr/bin/ffmpeg"), mock.patch("subprocess.run", return_value=fake_proc):
            vt.check_near_static_video(Path("clip.mp4"), "environment/assets/clip.mp4", 5.0, warns)
        self.assertEqual(len(warns), 1)
        self.assertIn("appears nearly static", warns[0])

        warns_dyn: list[str] = []
        dyn_bytes = bytes([10] * 256 + [200] * 256 + [40] * 256 + [220] * 256)
        with mock.patch("shutil.which", return_value="/usr/bin/ffmpeg"), mock.patch(
            "subprocess.run", return_value=mock.Mock(returncode=0, stdout=dyn_bytes)
        ):
            vt.check_near_static_video(Path("clip.mp4"), "environment/assets/clip.mp4", 5.0, warns_dyn)
        self.assertEqual(warns_dyn, [])

    def test_retired_v01_registry_and_pr_scope(self) -> None:
        frozen = {
            "ind-pulley-phase-001": {"git_tree": "1" * 40},
            "phys-keep-001": {"git_tree": "2" * 40},
        }
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            populate_valid_task(root / "tasks", "phys-keep-001")
            with mock.patch.object(vt, "REPO_ROOT", root), mock.patch.object(vt, "git_lines", return_value=[]):
                # Missing without retirement entry -> fails
                errs, _ = vt.validate_registry_integrity(frozen, retired_tasks={})
                self.assertIn("missing from tasks/", "\n".join(errs))

                # Missing with valid retirement entry -> passes
                retired_ok = {"ind-pulley-phase-001": {"issue": 127, "reason": "Excluded pending calibration"}}
                errs, _ = vt.validate_registry_integrity(frozen, retired_tasks=retired_ok)
                self.assertEqual(errs, [])

                # Missing reason -> fails
                errs, _ = vt.validate_registry_integrity(frozen, retired_tasks={"ind-pulley-phase-001": {"issue": 127}})
                self.assertIn("non-empty 'reason'", "\n".join(errs))

                # Unknown task in retired_from_v0.1 -> fails
                errs, _ = vt.validate_registry_integrity(
                    frozen, retired_tasks={"phys-unknown-999": {"reason": "Not in v0.1"}}
                )
                self.assertIn("not listed in releases.v0.1.tasks", "\n".join(errs))

                # Retired task still present in tasks/ -> fails
                errs, _ = vt.validate_registry_integrity(
                    frozen, retired_tasks={"phys-keep-001": {"reason": "Should be deleted"}}
                )
                self.assertIn("still present in tasks/", "\n".join(errs))

            # PR scope: removing frozen task + updating registry.json requires allow_frozen_edit
            diff_retire = [
                "D\ttasks/ind-pulley-phase-001/task.toml",
                "D\ttasks/ind-pulley-phase-001/tests/gt.json",
                "M\tregistry.json",
            ]
            with mock.patch.object(vt, "REPO_ROOT", root), mock.patch.object(vt, "git_lines", return_value=diff_retire):
                errs_no, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=False, allow_repo_changes=False)
                self.assertIn("only modify files under tasks/", "\n".join(errs_no))
                self.assertIn("removes frozen v0.1 task", "\n".join(errs_no))

                errs_ok, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=True, allow_repo_changes=False)
                self.assertEqual(errs_ok, [])

            # Even with allow_frozen_edit, unrelated outer files remain blocked without allow_repo_changes
            with mock.patch.object(vt, "REPO_ROOT", root), mock.patch.object(
                vt, "git_lines", return_value=[*diff_retire, "M\tREADME.md"]
            ):
                errs_bad, _ = vt.validate_pr_diff("base", frozen, allow_frozen_edit=True, allow_repo_changes=False)
                self.assertIn("only modify files under tasks/", "\n".join(errs_bad))

if __name__ == "__main__":
    unittest.main()
