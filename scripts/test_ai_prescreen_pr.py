#!/usr/bin/env python3
"""Offline unit tests for scripts/ai_prescreen_pr.py apply/anti-loop helpers."""

from __future__ import annotations

import base64
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ai_prescreen_pr as ap  # noqa: E402


class AiPrescreenTests(unittest.TestCase):
    def test_render_bounce_comment_contains_markers_and_fixes(self):
        bundle = {"number": 42, "author": "alice", "head_sha": "a" * 40}
        verdict = {
            "recommendation": "BOUNCE_FOR_FIX",
            "provisional_tier": "Needs Fix",
            "closest_v01_task": "phys-pour-volume-001",
            "actionable_fixes": [
                {
                    "rule": "TASK_DESIGN.md §2.2",
                    "location": "PR description",
                    "evidence": "Missing airgapped xhigh failure log.",
                }
            ],
            "advisory_notes": [{"rule": "Originality", "note": "Check overlap with pour-volume."}],
            "human_eye_checks": ["Inspect frame 0 and final frame for leaks."],
        }
        body, is_bounce = ap.render_prescreen_comment(bundle, verdict)
        self.assertTrue(is_bounce)
        self.assertIn(ap.PRESCREEN_MARKER, body)
        self.assertIn(f"{ap.BOUNCE_MARKER_PREFIX}{'a' * 40} -->", body)
        self.assertIn("TASK_DESIGN.md §2.2", body)
        self.assertIn("at most once per PR", body)
        self.assertIn("Inspect frame 0 and final frame for leaks.", body)

    def test_render_pass_comment_has_no_bounce_marker(self):
        bundle = {"number": 42, "author": "alice", "head_sha": "b" * 40}
        verdict = {
            "recommendation": "PASS_TO_HUMAN",
            "provisional_tier": "Strong Accept",
            "actionable_fixes": [],
            "advisory_notes": [],
            "human_eye_checks": ["Verify native audio sync."],
            "_usage": {"prompt_tokens": 12000, "completion_tokens": 850, "total_tokens": 12850, "litellm_cost_usd": 0.0421},
        }
        body, is_bounce = ap.render_prescreen_comment(bundle, verdict)
        self.assertFalse(is_bounce)
        self.assertIn(ap.PRESCREEN_MARKER, body)
        self.assertNotIn(ap.BOUNCE_MARKER_PREFIX, body)
        self.assertIn("Verify native audio sync.", body)
        self.assertIn("12,000 in / 850 out (12,850 tok · $0.0421)", body)
        self.assertIn('<!-- vle-prescreen-usage: {"in":12000,"out":850,"total":12850,"usd":0.0421,"exact":true} -->', body)

    def test_check_apply_eligibility_enforces_anti_loop_and_scope(self):
        good_body = (
            "- **Solvability Reason:** Frames 10–15 clearly show the reference marker and uniquely determine the 3D angle within 0.5 deg.\n"
            "- **Frontier Model Failure:** GPT-6.3 Astra xhigh airgapped run scored reward = 0 (misread phase inversion).\n"
        )
        base_pr = {
            "number": 42,
            "state": "open",
            "draft": False,
            "user": {"login": "alice"},
            "labels": [{"name": "new-task"}],
            "requested_reviewers": [],
            "body": good_body,
            "head": {"sha": "a" * 40, "ref": "task", "repo": {"full_name": "fork/vle"}},
        }
        files = [{"filename": "tasks/phys-brand-new-001/task.toml"}]
        ci_runs = {
            "workflow_runs": [
                {
                    "id": 1,
                    "created_at": "2026-12-28T00:00:00Z",
                    "event": "pull_request",
                    "path": ".github/workflows/ci.yml",
                    "head_sha": "a" * 40,
                    "head_repository": {"full_name": "fork/vle"},
                    "head_branch": "task",
                    "pull_requests": [{"number": 42}],
                    "status": "completed",
                    "conclusion": "success",
                }
            ]
        }

        def fake_api(endpoint, env, paginate=False, method="GET", payload=None):
            if endpoint.endswith("/pulls/42"):
                return pr_obj
            if endpoint.endswith("/files?per_page=100"):
                return files
            if endpoint.endswith("/reviews?per_page=100"):
                return reviews_obj
            if endpoint.endswith("/comments?per_page=100"):
                return comments_obj
            if "/actions/workflows/ci.yml/runs?" in endpoint:
                return ci_runs_obj
            raise AssertionError(endpoint)

        with patch.object(ap, "gh_api_json", side_effect=fake_api), patch.object(
            ap, "load_frozen_v01_ids", return_value={"phys-frozen-001"}
        ):
            # Clean new-task PR with complete body -> eligible
            pr_obj, reviews_obj, comments_obj, ci_runs_obj = dict(base_pr), [], [], dict(ci_runs)
            ok, _ = ap.check_apply_eligibility("o/r", 42, {})
            self.assertTrue(ok)

            # Blank/untouched PR template -> blocked at $0 before LLM call
            pr_obj = dict(base_pr, body="## Summary\n<!-- placeholder -->\n- **Solvability Reason:**\n")
            ok, reason = ap.check_apply_eligibility("o/r", 42, {})
            self.assertFalse(ok)
            self.assertIn("zero-API gate", reason)

            # require_green_ci blocks when CI is not green, allows when green
            pr_obj = dict(base_pr)
            ci_runs_obj = {"workflow_runs": []}
            ok, reason = ap.check_apply_eligibility("o/r", 42, {}, require_green_ci=True)
            self.assertFalse(ok)
            self.assertIn("CI is not green", reason)

            ci_runs_obj = dict(ci_runs)
            ok, _ = ap.check_apply_eligibility("o/r", 42, {}, require_green_ci=True)
            self.assertTrue(ok)

            # Already pre-screened once -> ineligible (anti-loop)
            comments_obj = [{"body": f"{ap.PRESCREEN_MARKER}\nPrior run."}]
            ok, reason = ap.check_apply_eligibility("o/r", 42, {})
            self.assertFalse(ok)
            self.assertIn("anti-loop", reason)

            # Force overrides anti-loop and body gate
            ok, _ = ap.check_apply_eligibility("o/r", 42, {}, force=True)
            self.assertTrue(ok)

            # skip-ai-prescreen label -> ineligible
            comments_obj = []
            pr_obj = dict(base_pr, labels=[{"name": "new-task"}, {"name": ap.SKIP_LABEL}])
            ok, _ = ap.check_apply_eligibility("o/r", 42, {})
            self.assertFalse(ok)

            # Frozen v0.1 task-fix -> ineligible
            pr_obj = dict(base_pr)
            files = [{"filename": "tasks/phys-frozen-001/tests/evaluate.py"}]
            ok, _ = ap.check_apply_eligibility("o/r", 42, {})
            self.assertFalse(ok)

            # Repair of a task that is already in the PR base -> ineligible
            files = [{"filename": "tasks/phys-brand-new-001/tests/evaluate.py", "status": "modified"}]
            ok, reason = ap.check_apply_eligibility("o/r", 42, {})
            self.assertFalse(ok)
            self.assertIn("already merged", reason)

    def test_render_comment_supports_canonical_rubric_schema(self):
        bundle = {"number": 99, "author": "bob", "head_sha": "c" * 40}
        verdict = {
            "recommendation": "BOUNCE_FOR_FIX",
            "provisional_tier": "Needs Fix",
            "one_line_summary": "Missing xhigh failure run and tolerance mismatch.",
            "actionable_fixes": [
                {
                    "code": "prompt_verifier_mismatch_or_edge_bug",
                    "rule_ref": "TASK_DESIGN.md §4.3",
                    "location": "tasks/art-test-001/tests/evaluate.py:42",
                    "issue": "Instruction requires 1e-3 deg but verifier accepts 0.02 deg",
                    "how_to_fix": "Align evaluate.py tolerance with instruction.md",
                }
            ],
            "advisory_notes": [
                "Closest v0.1 task is art-lightfield-001; bottleneck differs.",
                "Verify physical glare cues in frame 4.",
            ],
            "human_eye_checks": ["Check final frame for uncropped answer overlay."],
        }
        body, is_bounce = ap.render_prescreen_comment(bundle, verdict)
        self.assertTrue(is_bounce)
        self.assertIn("**TASK_DESIGN.md §4.3** (`tasks/art-test-001/tests/evaluate.py:42`)", body)
        self.assertIn("Instruction requires 1e-3 deg", body)
        self.assertIn("Align evaluate.py tolerance with instruction.md.", body)
        self.assertIn("Closest v0.1 task is art-lightfield-001", body)
        self.assertIn("Missing xhigh failure run and tolerance mismatch.", body)

    def test_blind_probe_degrades_gracefully_on_model_error_or_skip(self):
        bundle = {"task_id": "phys-demo-001", "file_texts": {"tasks/phys-demo-001/instruction.md": "Predict JSON."}}
        self.assertIn("skipped", ap.run_blind_probe(bundle, "k", "https://example.invalid/v1", "skip", {}))
        with patch.object(ap, "call_openai_chat", side_effect=RuntimeError("model not found")):
            out = ap.run_blind_probe(bundle, "k", "https://example.invalid/v1", "gpt-4o-mini", {})
            self.assertIn("skipped due to model error", out)

    def test_contact_sheets_of_same_named_videos_do_not_overwrite(self):
        videos = ("clip.mp4", "clip.mov", "left/clip.mp4", "right/clip.mp4")
        names = {ap.pm.sheet_name("phys-demo-001", Path(v)) for v in videos}
        self.assertEqual(len(names), len(videos))
        self.assertTrue(all("/" not in n and n.startswith("phys-demo-001__") for n in names), names)

    def test_select_ai_tier_label_guards_reject_strictly(self):
        fix = [{"code": "shortcut_or_high_random_baseline", "rule_ref": "§4.1", "issue": "x", "how_to_fix": "y"}]
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Strong Accept", "confidence": "high", "actionable_fixes": []}), "ai:strong-accept")
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Strong Accept", "confidence": "high", "actionable_fixes": fix}), "ai:needs-fix")
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Borderline", "confidence": "medium", "actionable_fixes": []}), "ai:borderline")
        # Reject requires BOTH confidence=high AND concrete substantive actionable_fixes
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Reject", "confidence": "medium", "actionable_fixes": fix}), "ai:needs-fix")
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": []}), "ai:borderline")
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": fix}), "ai:reject")
        # Bounce-only codes must NEVER get `ai:reject` or auto-close even if tier="Reject" + confidence="high".
        for bounce_code in (
            "missing_simulation_repro_script",
            "suspected_visual_info_loss",
            "missing_frontier_self_eval_or_disclosure",
            "saturated_or_classical_cv_solvable",
            "routine_static_or_disallowed_pattern",
        ):
            only = [{"code": bounce_code, "rule_ref": "§2", "issue": "x", "how_to_fix": "y"}]
            self.assertEqual(
                ap.select_ai_tier_label({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": only}),
                "ai:needs-fix",
                bounce_code,
            )
            self.assertFalse(
                ap.should_auto_close_reject({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": only}),
                bounce_code,
            )
        # Mixed substantive + non-substantive still qualifies for ai:reject + auto-close.
        sim_only = [{"code": "missing_simulation_repro_script", "rule_ref": "§3.1", "issue": "x", "how_to_fix": "y"}]
        self.assertEqual(ap.select_ai_tier_label({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": sim_only + fix}), "ai:reject")
        self.assertTrue(ap.should_auto_close_reject({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": sim_only + fix}))

    def test_auto_close_only_triggers_for_high_confidence_substantive_reject(self):
        substantive = [{"code": "shortcut_or_high_random_baseline", "rule_ref": "§4.1", "issue": "Blind text scores 1.0", "how_to_fix": "Remove shortcut"}]
        minor_only = [{"code": "clear_taxonomy_misclassification", "rule_ref": "§1.2", "issue": "Wrong capability", "how_to_fix": "Fix label"}]
        self.assertTrue(ap.should_auto_close_reject({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": substantive}))
        self.assertFalse(ap.should_auto_close_reject({"provisional_tier": "Reject", "confidence": "high", "actionable_fixes": minor_only}))
        self.assertFalse(ap.should_auto_close_reject({"provisional_tier": "Reject", "confidence": "medium", "actionable_fixes": substantive}))
        self.assertFalse(ap.should_auto_close_reject({"provisional_tier": "Needs Fix", "confidence": "high", "actionable_fixes": substantive}))

        bundle = {"number": 77, "author": "carol", "head_sha": "d" * 40, "labels": ["new-task"]}
        verdict = {"recommendation": "BOUNCE_FOR_FIX", "provisional_tier": "Reject", "confidence": "high", "actionable_fixes": substantive}
        body, is_bounce = ap.render_prescreen_comment(bundle, verdict)
        self.assertTrue(is_bounce)
        self.assertIn("closing this PR for now", body)
        self.assertIn("reopen the PR right away", body)

        calls = []
        def fake_api(endpoint, env, paginate=False, method="GET", payload=None):
            calls.append((method, endpoint, payload))
            return {}
        with patch.object(ap, "gh_api_json", side_effect=fake_api):
            ap.apply_prescreen_result("o/r", bundle, verdict, {}, dry_run=False)
        self.assertTrue(any(m == "PATCH" and ep.endswith("/pulls/77") and p == {"state": "closed"} for m, ep, p in calls))

    def test_truncate_text_never_splits_statement_mid_line(self):
        # Reproduce the live PR #301 failure mode where max_chars fell between
        # `return 0` and `, report` inside tests/evaluate.py.
        target_line = "                return 0, report\n"
        prefix_lines = ["def helper():\n", "    return True\n"]
        while sum(len(x) for x in prefix_lines) < 300:
            prefix_lines.append("    value = check_branch_label(clip, probe)\n")
        prefix = "".join(prefix_lines)
        split_at = len(prefix) + len("                return 0")
        suffix = (
            "\n"
            "def main() -> int:\n"
            "    reward, report = evaluate()\n"
            '    Path("reward.txt").write_text(f"{reward}\\n")\n'
            "    return 0\n"
        )
        raw = prefix + target_line + suffix
        self.assertTrue(raw[:split_at].endswith("return 0"))
        self.assertTrue(raw[split_at:].startswith(", report\n"))

        for head_tail in (False, True):
            out = ap.truncate_text(raw, split_at, head_tail=head_tail)
            self.assertNotIn("return 0\n...[truncated", out)
            self.assertIn("...[truncated ", out)
            for ln in out.splitlines():
                if not ln.startswith("...[truncated "):
                    self.assertIn(ln, raw.splitlines())

        ht_out = ap.truncate_text(raw, split_at, head_tail=True)
        self.assertIn("def helper():", ht_out)
        self.assertIn("def main() -> int:", ht_out)
        self.assertIn('Path("reward.txt").write_text', ht_out)

    def test_truncate_text_head_tail_preserves_bounds_and_exact_line_range(self):
        lines = [f"line_{i:03d}: payload_value_{i:03d}\n" for i in range(1, 101)]
        lines[0] = "def top_helper(): pass\n"
        lines[-2] = 'Path("reward.txt").write_text("1\\n")\n'
        lines[-1] = "raise SystemExit(main())\n"
        raw = "".join(lines)

        out = ap.truncate_text(raw, 800, head_tail=True)
        self.assertIn("def top_helper(): pass", out)
        self.assertIn('Path("reward.txt").write_text("1\\n")', out)
        self.assertIn("raise SystemExit(main())", out)

        m = re.search(r"\.\.\.\[truncated (\d+) chars; lines (\d+)-(\d+) omitted\]\.\.\.", out)
        self.assertIsNotNone(m)
        omitted_chars, first_omitted, last_omitted = (int(g) for g in m.groups())
        expected_omitted = "".join(lines[first_omitted - 1 : last_omitted])
        self.assertEqual(omitted_chars, len(expected_omitted))
        self.assertLessEqual(len(raw) - omitted_chars, 800)

        # Single omitted line uses singular "line N omitted".
        three_lines = "head_line\n" + ("middle_" * 15) + "\ntail_line\n"
        single_out = ap.truncate_text(three_lines, 30, head_tail=True)
        self.assertIn("line 2 omitted", single_out)
        self.assertIn("head_line", single_out)
        self.assertIn("tail_line", single_out)

    def test_truncate_text_edge_cases(self):
        self.assertEqual(ap.truncate_text("", 100), "")
        self.assertEqual(ap.truncate_text("short\ntext\n", 100, head_tail=True), "short\ntext\n")
        self.assertEqual(ap.truncate_text("abc", 0), "")

        # Single huge line without newlines falls back cleanly without empty output.
        huge = "A" * 120 + "M" * 200 + "Z" * 120
        ht_huge = ap.truncate_text(huge, 100, head_tail=True)
        self.assertTrue(ht_huge.startswith("A" * 60))
        self.assertTrue(ht_huge.endswith("Z" * 40))
        self.assertIn("...[truncated 340 chars]...", ht_huge)

        ho_huge = ap.truncate_text(huge, 100, head_tail=False)
        self.assertTrue(ho_huge.startswith("A" * 100))
        self.assertIn("...[truncated 340 chars]...", ho_huge)

        # Huge line 1 + normal tail lines keeps a head prefix and complete tail lines.
        huge_first = ("X" * 300) + "\ntail_alpha\ntail_beta\n"
        hf_out = ap.truncate_text(huge_first, 100, head_tail=True)
        self.assertTrue(hf_out.startswith("X" * 60))
        self.assertIn("tail_alpha\ntail_beta\n", hf_out)

        # Normal head lines + huge final line falls back to line-safe head truncation.
        huge_last = "head_alpha\nhead_beta\n" + ("Y" * 300)
        hl_out = ap.truncate_text(huge_last, 100, head_tail=True)
        self.assertIn("head_alpha\nhead_beta\n...[truncated 300 chars; line 3 omitted]...", hl_out)

        # CRLF line endings do not leave a stray CR before the truncation marker.
        crlf = "line1\r\n" + ("mid\r\n" * 30) + "last\r\n"
        crlf_out = ap.truncate_text(crlf, 40, head_tail=True)
        self.assertNotIn("\r\n...[truncated", crlf_out)
        self.assertFalse(crlf_out.split("\n...[truncated ", 1)[0].endswith("\r"))
        self.assertIn("mid\n...[truncated ", crlf_out)
        self.assertIn("last\r\n", crlf_out)

    def test_fetch_github_file_text_uses_line_safe_head_tail_truncation(self):
        prefix = "import json\n" + ("x = 1234567890\n" * 12)
        raw = prefix + "    return 0, report\n" + ("y = 9876543210\n" * 10) + "def main():\n    return 0\n"
        split_at = len(prefix) + len("    return 0")
        encoded = base64.b64encode(raw.encode("utf-8")).decode("ascii")

        with patch.object(ap, "gh_api_json", return_value={"content": encoded}):
            out = ap.fetch_github_file_text("o/r", "tasks/t/tests/evaluate.py", "sha", {}, max_chars=split_at)
        self.assertNotIn("return 0\n...[truncated", out)
        self.assertIn("import json", out)
        self.assertIn("def main():", out)
        self.assertIn("omitted]...", out)

    def test_collect_pr_bundle_keeps_medium_evaluate_and_preserves_pr_body_tail(self):
        eval_lines = ["def evaluate():\n"] + [f"    step_{i:03d} = {i}\n" for i in range(340)] + ["    return 0, {}\n"]
        eval_text = "".join(eval_lines)
        self.assertGreater(len(eval_text), ap.MAX_TEXT_CHARS)
        self.assertLessEqual(len(eval_text), ap.MAX_EVALUATE_CHARS)

        long_body = (
            "## Summary\n"
            "- **Solvability Reason:** Frames 10-40 establish vessel topology uniquely.\n"
            + ("Detail line describing anatomical projections and camera geometry.\n" * 70)
            + "- **Frontier Model Failure:** GPT-6.3 Astra xhigh scored 0/1.\n"
            + "- [x] **AI usage disclosure:** Human verified all outputs.\n"
        )
        self.assertGreater(len(long_body), ap.MAX_BODY_CHARS)

        pr_obj = {
            "number": 301,
            "title": "[Task] med-demo-001: Demo",
            "user": {"login": "alice"},
            "html_url": "https://example.invalid/pr/301",
            "head": {"sha": "e" * 40},
            "labels": [{"name": "new-task"}],
            "body": long_body,
        }
        files = [{"filename": "tasks/med-demo-001/tests/evaluate.py"}]
        encoded_eval = base64.b64encode(eval_text.encode("utf-8")).decode("ascii")

        def fake_api(endpoint, env, paginate=False, method="GET", payload=None):
            if endpoint.endswith("/pulls/301"):
                return pr_obj
            if endpoint.endswith("/files?per_page=100"):
                return files
            if endpoint.endswith("/reviews?per_page=100"):
                return []
            if "/contents/tasks/med-demo-001/tests/evaluate.py?" in endpoint:
                return {"content": encoded_eval}
            raise AssertionError(endpoint)

        with patch.object(ap, "gh_api_json", side_effect=fake_api):
            bundle = ap.collect_pr_bundle("o/r", 301, {}, include_media=False)

        self.assertEqual(bundle["file_texts"]["tasks/med-demo-001/tests/evaluate.py"], eval_text)
        self.assertIn("**Solvability Reason:**", bundle["body"])
        self.assertIn("**Frontier Model Failure:**", bundle["body"])
        self.assertIn("**AI usage disclosure:**", bundle["body"])
        self.assertIn("...[truncated ", bundle["body"])
        self.assertTrue(any("Authoring directory files (0, complete): none" in n for n in bundle["media_notes"]))

    def test_collect_pr_bundle_lists_authoring_scripts_in_media_notes(self):
        pr_obj = {
            "number": 302,
            "title": "[Task] phys-sim-001: Sim",
            "user": {"login": "bob"},
            "html_url": "https://example.invalid/pr/302",
            "head": {"sha": "f" * 40},
            "labels": [{"name": "new-task"}],
            "body": "Simulated scene.",
        }
        files = [
            {"filename": "tasks/phys-sim-001/task.toml", "status": "added"},
            {"filename": "tasks/phys-sim-001/solution/compute.py", "status": "added"},
            {"filename": "tasks/phys-sim-001/environment/assets/regions.json", "status": "added"},
            {"filename": "tasks/phys-sim-001/authoring/notes.md", "status": "added"},
            {"filename": "tasks/phys-sim-001/authoring/sim/generate_scene.py", "status": "added"},
            {"filename": "tasks/phys-sim-001/authoring/deleted_old.py", "status": "removed"},
        ]

        def fake_api(endpoint, env, paginate=False, method="GET", payload=None):
            if endpoint.endswith("/pulls/302"):
                return pr_obj
            if endpoint.endswith("/files?per_page=100"):
                return files
            if endpoint.endswith("/reviews?per_page=100"):
                return []
            return {"content": base64.b64encode(b"ok\n").decode("ascii")}

        with patch.object(ap, "gh_api_json", side_effect=fake_api):
            bundle = ap.collect_pr_bundle("o/r", 302, {}, include_media=False)

        self.assertIn("tasks/phys-sim-001/solution/compute.py", bundle["file_texts"])
        self.assertTrue(
            any("Sidecar non-media asset files (1): regions.json" in n for n in bundle["media_notes"]),
            bundle["media_notes"],
        )
        auth_notes = [n for n in bundle["media_notes"] if n.startswith("Authoring directory files (2, complete):")]
        self.assertEqual(len(auth_notes), 1, bundle["media_notes"])
        self.assertIn("sim/generate_scene.py", auth_notes[0])
        self.assertIn("notes.md", auth_notes[0])
        self.assertNotIn("deleted_old.py", auth_notes[0])
        self.assertLess(auth_notes[0].index("sim/generate_scene.py"), auth_notes[0].index("notes.md"))

        # Manifest with >15 files marks itself truncated so rubric Gate 3 does not false-bounce.
        many_files = [{"filename": f"tasks/phys-sim-001/authoring/data_{i:02d}.csv", "status": "added"} for i in range(18)]
        def fake_api_many(endpoint, env, paginate=False, method="GET", payload=None):
            if endpoint.endswith("/pulls/302"):
                return pr_obj
            if endpoint.endswith("/files?per_page=100"):
                return many_files
            if endpoint.endswith("/reviews?per_page=100"):
                return []
            return {"content": base64.b64encode(b"ok\n").decode("ascii")}

        with patch.object(ap, "gh_api_json", side_effect=fake_api_many):
            bundle_many = ap.collect_pr_bundle("o/r", 302, {}, include_media=False)
        self.assertTrue(
            any("Authoring directory files (18, truncated" in n and "+3 more" in n for n in bundle_many["media_notes"]),
            bundle_many["media_notes"],
        )

    def test_run_blind_probe_truncates_prompt_and_response_line_safely(self):
        long_instr = (
            "# Task Prompt\n"
            + ("Background prose explaining the experimental setup in detail.\n" * 120)
            + "## Output Schema\n"
            + '{"answer": "<integer>"}\n'
        )
        long_resp = "{\n" + "".join(f'  "k_{i:03d}": "value_{i:03d}",\n' for i in range(120)) + '  "done": true\n}\n'
        bundle = {"task_id": "phys-demo-001", "file_texts": {"tasks/phys-demo-001/instruction.md": long_instr}}
        captured_msgs: list[list[dict]] = []

        def fake_chat(api_key, base_url, model, messages, env, json_mode=True):
            captured_msgs.append(messages)
            return {"content": long_resp, "usage": {}}

        with patch.object(ap, "call_openai_chat", side_effect=fake_chat):
            out = ap.run_blind_probe(bundle, "k", "https://example.invalid/v1", "gpt-4o-mini", {})

        prompt_sent = captured_msgs[0][1]["content"]
        self.assertIn("# Task Prompt", prompt_sent)
        self.assertIn('{"answer": "<integer>"}', prompt_sent)
        self.assertIn("...[truncated ", prompt_sent)
        self.assertIn("...[truncated ", out)
        for ln in out.splitlines():
            if not ln.startswith("...[truncated "):
                self.assertIn(ln, long_resp.splitlines())


if __name__ == "__main__":
    unittest.main()
