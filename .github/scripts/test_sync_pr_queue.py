"""Exercise the real queue workflow step against a synthetic GitHub API.

No repository network, credentials, external mutation, or submitted task code
is used. The fake gh executable records every attempted write.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[2]
HEAD = "a" * 40
OLD_HEAD = "b" * 40
REPO = "example/vle"
TASK = "bio-fixture-001"
LABELS = [
    "new-task", "task-fix", "infra", "waiting-on-author", "waiting-on-reviewer", "ready-to-merge"
]
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
p = Path(os.environ["FIXTURE"])
fixture = json.loads(p.read_text())
args = sys.argv[1:]
def record(payload):
    with open(os.environ["MUTATIONS"], "a") as f:
        f.write(json.dumps({"args": args, "payload": payload}) + "\n")
def emit_list(items):
    print(json.dumps([items] if "--slurp" in args else items))

if args[0] == "api":
    endpoint = args[1]
    method = args[args.index("--method") + 1]
    if method != "GET":
        payload = json.load(sys.stdin)
        if endpoint.endswith("/requested_reviewers"):
            revs = payload.get("reviewers") or []
            if any(r in (fixture.get("reject_reviewers") or []) for r in revs):
                sys.stderr.write(f"Could not add reviewer {revs}: not a collaborator\n")
                raise SystemExit(1)
            if any(r in (fixture.get("silent_drop_reviewers") or []) for r in revs):
                record(payload)
                print(json.dumps({"requested_reviewers": []}))
            else:
                record(payload)
                print(json.dumps({"requested_reviewers": [{"login": r} for r in revs]}))
        else:
            record(payload)
            print("{}")
    elif endpoint.endswith("/labels?per_page=100"):
        emit_list([{"name": s} for s in fixture["labels"]])
    elif "/pulls?state=open&head=" in endpoint:
        emit_list(fixture.get("open_prs") or [fixture["pr"]])
    elif endpoint.endswith("/pulls/42"):
        marker = p.with_suffix(".read")
        if marker.exists() and fixture.get("advanced_head"):
            pr = dict(fixture["pr"])
            pr["head"] = dict(pr["head"], sha=fixture["advanced_head"])
        else:
            pr = fixture["pr"]
        if marker.exists() and fixture.get("updated_labels") is not None:
            pr = dict(pr, labels=[{"name": name} for name in fixture["updated_labels"]])
        if marker.exists() and fixture.get("updated_body") is not None:
            pr = dict(pr, body=fixture["updated_body"])
        marker.touch()
        print(json.dumps(pr))
    elif endpoint.endswith("/pulls/42/files?per_page=100"):
        emit_list(fixture["files"])
    elif "/actions/workflows/ci.yml/runs?" in endpoint:
        print(json.dumps({"workflow_runs": fixture["runs"]}))
    elif endpoint.endswith("/pulls/42/reviews?per_page=100"):
        emit_list(fixture["reviews"])
    elif "/contents/tasks/" in endpoint:
        print("{}")
    elif endpoint.endswith("/issues/42/comments?per_page=100"):
        emit_list(fixture.get("comments") or [])
    else:
        raise SystemExit("Unexpected API endpoint: " + endpoint)
elif args[:2] == ["pr", "edit"]:
    if "--add-reviewer" in args:
        rev = args[args.index("--add-reviewer") + 1]
        if rev in (fixture.get("reject_reviewers") or []):
            sys.stderr.write(f"Could not add reviewer {rev}: not a collaborator\n")
            raise SystemExit(1)
    record(None)
elif args[:2] == ["pr", "list"]:
    print("42")
else:
    raise SystemExit("Unexpected gh command: " + repr(args))
'''


def ci(conclusion="success", *, sha=HEAD, event="pull_request", status="completed", run_id=1,
       repo="fork/vle", ref="task", associated=None, path=".github/workflows/ci.yml"):
    return {
        "id": run_id, "created_at": f"2026-12-25T01:{run_id:02d}:00Z",
        "head_sha": sha, "event": event, "status": status, "conclusion": conclusion, "path": path,
        "head_repository": {"full_name": repo}, "head_branch": ref,
        "pull_requests": [] if associated is None else [{"number": associated}],
        "html_url": f"https://example.invalid/runs/{run_id}",
    }


def review(state="APPROVED", sha=HEAD, user="human", association="COLLABORATOR"):
    return {
        "user": {"login": user, "type": "User"},
        "state": state,
        "commit_id": sha,
        "author_association": association,
    }


DEFAULT_NEW_TASK_BODY = (
    "- **Solvability Reason:** Frames at 12.4s-14.8s expose the reference mark and uniquely determine the ratio within 2%.\n"
    "- **Frontier Model Failure:** Claude Opus 5.6 xhigh airgapped run scored reward=0 (misread phase inversion).\n"
)


class QueueWorkflowTests(unittest.TestCase):
    def execute(self, *, event="workflow_dispatch", wf_event="pull_request",
                sha=HEAD, runs=(), reviews=(), comments=(), queue=(), initial_labels=("new-task",),
                requested_reviewers=(), assignees=(), reject_reviewers=(), silent_drop_reviewers=(),
                reviewers_toml='default = ["reviewer"]\n', registry_obj=None,
                advanced_head=None, updated_labels=None, pr_body=DEFAULT_NEW_TASK_BODY, updated_body=None,
                review_state="approved", pr_action="synchronize", base_ref="main",
                associated=(42,), ambiguous=False, other_fork=False, draft=False,
                use_isolated_meta_dir=False, wf_path=".github/workflows/ci.yml",
                files=({"filename": "tasks/bio-fixture-001/task.toml", "status": "added"},)):
        workflow = (ROOT / ".github/workflows/pr-queue.yml").read_text()
        # The routing step is the last step and its run block is shell source.
        script = textwrap.dedent(workflow.split("- name: Route PR queue state & reviewer", 1)[1]
                                .split("run: |\n", 1)[1])
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            scripts = root / ".github/scripts"
            scripts.mkdir(parents=True)
            shutil.copyfile(ROOT / ".github/scripts/sync_pr_queue.py", scripts / "sync_pr_queue.py")
            (root / ".github/reviewers.toml").write_text(reviewers_toml)
            (root / "registry.json").write_text(json.dumps(registry_obj or {}))
            meta_dir = root / "isolated_meta"
            meta_dir.mkdir()
            ctx_target = (meta_dir / "context.json") if use_isolated_meta_dir else (root / "context.json")
            ctx_target.write_text(json.dumps({"pr_number": 42, "review_state": review_state}))
            pr_meta_dir = root / "isolated_pr_meta"
            pr_meta_dir.mkdir()
            (pr_meta_dir / "context.json").write_text(json.dumps({"pr_number": 42, "action": pr_action}))
            fixture = {
                "labels": LABELS,
                "pr": {
                    "number": 42, "state": "open", "draft": draft, "user": {"login": "author"},
                    "body": pr_body,
                    "base": {"ref": base_ref},
                    "head": {"sha": HEAD, "repo": {"full_name": "fork/vle"}, "ref": "task"},
                    "labels": [{"name": name} for name in (*initial_labels, *queue)],
                    "requested_reviewers": [{"login": u} for u in requested_reviewers],
                    "assignees": [{"login": u} for u in assignees],
                },
                "runs": list(runs), "reviews": list(reviews), "comments": list(comments),
                "files": list(files),
                "reject_reviewers": list(reject_reviewers),
                "silent_drop_reviewers": list(silent_drop_reviewers),
                "advanced_head": advanced_head, "updated_labels": updated_labels, "updated_body": updated_body,
            }
            if ambiguous or other_fork:
                extra = dict(fixture["pr"], number=43)
                if other_fork:
                    extra["head"] = dict(extra["head"], repo={"full_name": "other/vle"})
                fixture["open_prs"] = [fixture["pr"], extra]
            (root / "fixture.json").write_text(json.dumps(fixture))
            gh = root / "gh"
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            env = {
                **os.environ, "PATH": f"{root}{os.pathsep}{os.environ['PATH']}",
                "FIXTURE": str(root / "fixture.json"), "MUTATIONS": str(root / "mutations.jsonl"),
                "REPO": REPO, "EVENT_NAME": event, "WF_EVENT": wf_event, "WF_HEAD_SHA": sha,
                "WF_NAME": "Review Event Bridge" if event == "review_bridge" else "ci",
                "WF_PRS_JSON": json.dumps([{"number": p} for p in associated]), "TARGET_PR": "42",
                "WF_HEAD_REPO": "fork/vle", "WF_HEAD_REF": "task", "WF_PATH": wf_path,
                "REVIEW_META_DIR": str(meta_dir), "PR_META_DIR": str(pr_meta_dir),
                # The original workflow consumes these claims without verifying the run.
                "WF_CONCLUSION": str(runs[0].get("conclusion", "success") or "") if runs else "success",
                "WF_RUN_URL": "https://example.invalid/stale",
            }
            if event == "review_bridge":
                env.update(EVENT_NAME="workflow_run", WF_EVENT="pull_request_review", WF_PATH=".github/workflows/review-trigger.yml")
            elif event == "pr_bridge":
                env.update(EVENT_NAME="workflow_run", WF_NAME="PR Event Bridge", WF_EVENT="pull_request", WF_PATH=".github/workflows/pr-sync-trigger.yml")
            proc = subprocess.run(["bash", "-c", script], cwd=root, env=env,
                                  capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            out = root / "mutations.jsonl"
            return [json.loads(line) for line in out.read_text().splitlines()] if out.exists() else []

    def assert_state(self, mutations, label, *, assigned=False, card_optional=False):
        edits = [m["args"] for m in mutations if m["args"][:2] == ["pr", "edit"]]
        adds = [arg for e in edits if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertEqual(set(adds) & set(LABELS[3:]), {label} if label else set())
        rev_posts = [
            r for m in mutations
            if m["args"][0] == "api" and m["args"][1].endswith("/requested_reviewers")
            for r in ((m["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(bool(rev_posts), assigned)
        comments = [m["payload"]["body"] for m in mutations if m["payload"] and "body" in m["payload"]]
        if card_optional and not comments:
            return edits, ""
        self.assertEqual(len(comments), 1)
        self.assertIn(f"| **Queue State** | `{label or 'pending-ci'}` |", comments[0])
        self.assertIn("`aaaaaaa`", comments[0])
        if label is None:
            self.assertIn("Pending", comments[0])
            self.assertNotIn("Passed", comments[0])
        return edits, comments[0]

    def test_manual_sync_cannot_invent_success(self):
        m = self.execute(reviews=[review()], queue=["ready-to-merge"])
        edits, _ = self.assert_state(m, None)
        self.assertTrue(any("--remove-label" in e and "ready-to-merge" in e for e in edits))

    def test_action_required_is_pending_not_author_failure(self):
        self.assert_state(self.execute(event="workflow_run", runs=[ci("action_required")]), None)

    def test_cancelled_or_running_ci_is_pending(self):
        for run in [ci("cancelled"), ci(None, status="in_progress")]:
            with self.subTest(run=run):
                self.assert_state(self.execute(runs=[ci(), dict(run, id=2, created_at="2026-12-25T02:00:00Z")]), None)

    def test_stale_completion_does_not_write_new_head(self):
        self.assertEqual(self.execute(event="workflow_run", sha=OLD_HEAD, runs=[ci(sha=OLD_HEAD)]), [])

    def test_head_change_during_reconciliation_does_not_write(self):
        self.assertEqual(self.execute(event="workflow_run", runs=[ci()], advanced_head=OLD_HEAD), [])

    def test_non_pr_ci_events_do_not_route(self):
        for event in ["push", "workflow_dispatch"]:
            with self.subTest(event=event):
                self.assertEqual(self.execute(event="workflow_run", wf_event=event, runs=[ci(event=event)]), [])
                self.assert_state(self.execute(runs=[ci(event=event)]), None)

    def test_wrong_head_or_fork_or_ref_cannot_qualify(self):
        for run in [ci(sha=OLD_HEAD), ci(repo="other/vle"), ci(ref="wrong"), ci(associated=99), ci(path=".github/workflows/other.yml")]:
            with self.subTest(run=run):
                self.assert_state(self.execute(runs=[run]), None)

    def test_green_fork_pr_assigns_reviewer(self):
        self.assert_state(self.execute(event="workflow_run", runs=[ci()], associated=()),
                          "waiting-on-reviewer", assigned=True)

    def test_ambiguous_fork_pr_does_not_route(self):
        self.assertEqual(self.execute(event="workflow_run", runs=[ci()], associated=(), ambiguous=True), [])
        self.assert_state(self.execute(runs=[ci()], ambiguous=True), None)
        self.assertEqual(self.execute(event="workflow_run", runs=[ci()], associated=(42,43)), [])

    def test_same_sha_other_fork_not_ambiguous(self):
        self.assert_state(self.execute(event="workflow_run", runs=[ci()], associated=(), other_fork=True),
                          "waiting-on-reviewer", assigned=True)

    def test_wrong_workflow_path_not_routed(self):
        self.assertEqual(self.execute(event="workflow_run", runs=[ci()], wf_path=".github/workflows/other.yml"), [])

    def test_green_exact_head_approval_is_ready(self):
        self.assert_state(self.execute(event="review_bridge", runs=[ci()], reviews=[review()]), "ready-to-merge", card_optional=True)

    def test_review_while_ci_fails_does_not_override_ci(self):
        _, card = self.assert_state(self.execute(event="review_bridge", runs=[ci("failure")],
                                                 reviews=[review()]), "waiting-on-author")
        self.assertIn("Failed", card)

    def test_old_approval_does_not_qualify_new_head(self):
        self.assert_state(self.execute(event="workflow_run", runs=[ci()], reviews=[review(sha=OLD_HEAD)]),
                          "waiting-on-reviewer", assigned=True)

    def test_current_changes_requested_preserved(self):
        self.assert_state(self.execute(event="review_bridge", runs=[ci()], reviews=[review("CHANGES_REQUESTED")],
                                       review_state="changes_requested"), "waiting-on-author", card_optional=True)

    def test_current_changes_requested_even_while_ci_pending(self):
        self.assert_state(self.execute(event="review_bridge", reviews=[review("CHANGES_REQUESTED")],
                                       review_state="changes_requested"), "waiting-on-author", card_optional=True)

    def test_sync_on_push_clears_previous_ready_label(self):
        edits, _ = self.assert_state(self.execute(event="pr_bridge", queue=["ready-to-merge"],
                                                  runs=[ci(sha=OLD_HEAD)], reviews=[review(sha=OLD_HEAD)]), None)
        self.assertTrue(any("--remove-label" in e and "ready-to-merge" in e for e in edits))

    def test_frozen_task_pr_auto_labeled_task_fix_and_routed(self):
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m = self.execute(event="workflow_run", initial_labels=(), registry_obj=reg, runs=[ci()])
        edits, _ = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        adds = [arg for e in edits if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("task-fix", adds)
        self.assertNotIn("new-task", adds)

    def test_repair_of_task_merged_after_v01_is_labeled_task_fix(self):
        reg = {"releases": {"v0.1": {"tasks": {"bio-frozen-001": {"git_tree": "1234567"}}}}}
        merged = {"filename": f"tasks/{TASK}/tests/evaluate.py", "status": "modified"}
        frozen = {"filename": "tasks/bio-frozen-001/tests/evaluate.py", "status": "modified"}
        for files in ([merged], [merged, frozen]):
            with self.subTest(files=files):
                # A repair has no Solvability Reason, so an empty body must not hold it.
                m = self.execute(event="workflow_run", initial_labels=(), registry_obj=reg, runs=[ci()],
                                 base_ref="v0.2", pr_body="", files=files)
                edits, _ = self.assert_state(m, "waiting-on-reviewer", assigned=True)
                adds = [arg for e in edits if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
                self.assertIn("task-fix", adds)
                self.assertNotIn("new-task", adds)

    def test_two_reviewer_policy_assigns_two_and_requires_two_approvals(self):
        toml_two = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["rev1", "rev2", "rev3"]\n'
        # 1. Green CI assigns 2 distinct reviewers
        m1 = self.execute(event="workflow_run", reviewers_toml=toml_two, runs=[ci()])
        _, card1 = self.assert_state(m1, "waiting-on-reviewer", assigned=True)
        assigned_revs = [
            r for x in m1
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(len(assigned_revs), 2)
        self.assertEqual(len(set(assigned_revs)), 2)
        self.assertIn("`0 / 2`", card1)

        # 2. Only 1 of 2 approvals (with 2nd reviewer still pending) keeps PR in waiting-on-reviewer without adding a 3rd
        m2 = self.execute(event="review_bridge", reviewers_toml=toml_two, runs=[ci()],
                          requested_reviewers=("rev2",), reviews=[review("APPROVED", user="rev1")])
        _, card2 = self.assert_state(m2, "waiting-on-reviewer", assigned=False)
        self.assertIn("`1 / 2`", card2)

        # 3. 2 distinct approvals on current head promotes to ready-to-merge
        m3 = self.execute(event="review_bridge", reviewers_toml=toml_two, runs=[ci()],
                          reviews=[review("APPROVED", user="rev1"), review("APPROVED", user="rev2")])
        _, card3 = self.assert_state(m3, "ready-to-merge")
        self.assertIn("`2 / 2`", card3)

    def test_unaffiliated_external_approval_is_ignored(self):
        toml_two = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["rev1", "rev2"]\n'
        m = self.execute(
            event="review_bridge",
            reviewers_toml=toml_two,
            runs=[ci()],
            reviews=[review("APPROVED", user="random-user", association="NONE")],
            use_isolated_meta_dir=True,
        )
        _, card = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        self.assertIn("`0 / 2`", card)

    def test_converted_to_draft_clears_stale_queue_labels(self):
        m = self.execute(
            event="pr_bridge",
            pr_action="converted_to_draft",
            draft=True,
            queue=["ready-to-merge"],
            runs=[ci()],
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--remove-label" in e and "ready-to-merge" in e for e in edits))
        self.assertFalse(any("--add-reviewer" in e for e in edits))

    def test_insufficient_reviewer_pool_emits_capacity_notice(self):
        toml_one = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["onlyrev"]\n'
        m = self.execute(event="workflow_run", reviewers_toml=toml_one, runs=[ci()])
        _, card = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        self.assertIn("only 1", card.lower())

    def test_non_bot_sticky_marker_comment_is_not_patched(self):
        fake_user_comment = {
            "id": 999,
            "user": {"login": "attacker", "type": "User"},
            "body": "<!-- vle-pr-status --> spoofed",
        }
        m = self.execute(event="workflow_run", runs=[ci()], comments=[fake_user_comment])
        api_writes = [x["args"] for x in m if x["args"][0] == "api"]
        self.assertTrue(any("--method" in a and a[a.index("--method") + 1] == "POST" for a in api_writes))
        self.assertFalse(any("--method" in a and a[a.index("--method") + 1] == "PATCH" for a in api_writes))

    def test_auto_assign_categories_can_pause_new_tasks_while_routing_task_fix(self):
        toml_fix_only = 'reviewers_per_pr = 2\nrequired_approvals = 2\nauto_assign_categories = ["task-fix"]\ndefault = ["rev1", "rev2"]\n'
        # New task does NOT auto-assign reviewers when only task-fix is enabled
        m_new = self.execute(event="workflow_run", reviewers_toml=toml_fix_only, runs=[ci()])
        self.assert_state(m_new, "waiting-on-reviewer", assigned=False)

        # Frozen task-fix PR DOES auto-assign 2 reviewers
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_fix = self.execute(
            event="workflow_run",
            initial_labels=(),
            registry_obj=reg,
            reviewers_toml=toml_fix_only,
            runs=[ci()],
        )
        self.assert_state(m_fix, "waiting-on-reviewer", assigned=True)

    def test_reviewer_assignment_falls_back_when_candidate_lacks_permission(self):
        toml_pool = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["pending1", "silent1", "ready1", "ready2"]\n'
        m = self.execute(
            event="workflow_run",
            reviewers_toml=toml_pool,
            reject_reviewers=("pending1",),
            silent_drop_reviewers=("silent1",),
            runs=[ci()],
        )
        _, card = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        self.assertIn("@ready1", card)
        self.assertIn("@ready2", card)
        self.assertNotIn("@pending1", card)
        self.assertNotIn("@silent1", card)
        self.assertNotIn("Routing Notice", card)

    def test_repository_config_routes_approved_pr_to_merge_maintainers(self):
        # Handwritten fixtures cannot catch a misplaced TOML table boundary.
        raw = (ROOT / ".github/reviewers.toml").read_text(encoding="utf-8")
        cfg = tomllib.loads(raw)
        self.assertNotIn("merge_maintainers", cfg.get("categories", {}))
        maintainers = cfg.get("merge_maintainers", [])
        self.assertTrue(maintainers)
        approvals = [review(user=f"collaborator{i}") for i in range(cfg["required_approvals"])]
        mutations = self.execute(
            event="review_bridge", reviewers_toml=raw, runs=[ci()], reviews=approvals,
        )
        edits, _ = self.assert_state(mutations, "ready-to-merge")
        for login in maintainers:
            self.assertTrue(any("--add-assignee" in e and login in e for e in edits))

    def test_ready_to_merge_assigns_merge_maintainer_and_clears_on_push(self):
        toml_m = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["rev1", "rev2"]\nmerge_maintainers = ["YihDu"]\n'
        # 2/2 approvals -> assigns YihDu
        m1 = self.execute(
            event="review_bridge",
            reviewers_toml=toml_m,
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1"), review("APPROVED", user="rev2")],
        )
        edits1, _ = self.assert_state(m1, "ready-to-merge")
        self.assertTrue(any("--add-assignee" in e and "YihDu" in e for e in edits1))

        # New push resets approvals -> unassigns YihDu
        m2 = self.execute(
            event="pr_bridge",
            reviewers_toml=toml_m,
            queue=["ready-to-merge"],
            assignees=("YihDu",),
            runs=[ci(sha=OLD_HEAD)],
            reviews=[review(sha=OLD_HEAD)],
        )
        edits2, _ = self.assert_state(m2, None)
        self.assertTrue(any("--remove-assignee" in e and "YihDu" in e for e in edits2))

    def test_design_todo_label_skips_reviewer_routing_and_clears_stale_queue(self):
        toml_m = 'reviewers_per_pr = 2\nrequired_approvals = 2\nauto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\nmerge_maintainers = ["YihDu"]\n'
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m = self.execute(
            event="workflow_run",
            initial_labels=("design-todo", "task-fix"),
            queue=["waiting-on-reviewer"],
            assignees=("tongxuluo", "bijiaxihh", "YihDu"),
            registry_obj=reg,
            reviewers_toml=toml_m,
            runs=[ci()],
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits))
        self.assertTrue(any("--remove-assignee" in e and "YihDu" in e for e in edits))
        self.assertFalse(any("--remove-assignee" in e and "tongxuluo" in e for e in edits))
        self.assertFalse(any("--remove-assignee" in e and "bijiaxihh" in e for e in edits))
        api_writes = [x["args"] for x in m if x["args"][0] == "api" and "requested_reviewers" in x["args"][1]]
        self.assertEqual(api_writes, [])

    def test_sticky_card_shows_merge_target_for_task_fix_and_new_task(self):
        m_new = self.execute(event="workflow_run", runs=[ci()])
        _, card_new = self.assert_state(m_new, "waiting-on-reviewer", assigned=True)
        self.assertIn("| **Merge Target** | `v0.2`", card_new)
        self.assertIn("docs/TASK_DESIGN.md", card_new)

        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_fix = self.execute(event="workflow_run", initial_labels=(), registry_obj=reg, runs=[ci()])
        _, card_fix = self.assert_state(m_fix, "waiting-on-reviewer", assigned=True)
        self.assertIn("| **Merge Target** | `v0.2`", card_fix)


    def test_v02_borderline_2_of_2_enters_ready_to_merge_keeping_label(self):
        m = self.execute(
            runs=[ci()], reviews=[review()],
            updated_labels=("new-task", "v0.2-borderline"),
            reviewers_toml='default = ["human"]\nmerge_maintainers = ["owner"]\n',
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        card = next(x["payload"]["body"] for x in m if (x["payload"] or {}).get("body"))
        self.assertTrue(any("--add-label" in e and "ready-to-merge" in e for e in edits))
        self.assertTrue(any("--add-assignee" in e and "owner" in e for e in edits))
        self.assertFalse(any("--remove-label" in e and "v0.2-borderline" in e for e in edits))
        self.assertIn("| **Queue State** | `ready-to-merge (v0.2-borderline)` |", card)

    def test_v02_borderline_removed_before_write_shows_standard_ready_state(self):
        m = self.execute(
            runs=[ci()], reviews=[review()], initial_labels=("new-task", "v0.2-borderline"),
            updated_labels=("new-task",),
            reviewers_toml='default = ["human"]\nmerge_maintainers = ["owner"]\n',
        )
        edits, card = self.assert_state(m, "ready-to-merge")
        self.assertTrue(any("--add-assignee" in e and "owner" in e for e in edits))
        self.assertIn("| **Queue State** | `ready-to-merge` |", card)

    def test_hold_design_added_before_write_clears_queue_without_routing(self):
        m = self.execute(
            runs=[ci()], updated_labels=("new-task", "ready-to-merge", "design-todo"),
            assignees=("owner",), reviewers_toml='default = ["human"]\nmerge_maintainers = ["owner"]\n',
        )
        self.assertFalse(any(x["args"][0] == "api" for x in m))
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--remove-label" in e and "ready-to-merge" in e for e in edits))
        self.assertTrue(any("--remove-assignee" in e and "owner" in e for e in edits))
        self.assertFalse(any("--add-label" in e for e in edits))

    def test_hold_borderline_approval_does_not_hide_pending_ci(self):
        m = self.execute(reviews=[review()], initial_labels=("new-task", "v0.2-borderline"))
        self.assert_state(m, None)

    def test_v02_borderline_2_of_2_routes_to_v02_and_ready_to_merge(self):
        toml_m = 'reviewers_per_pr = 2\nrequired_approvals = 2\nauto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\nmerge_maintainers = ["YihDu"]\n'
        m = self.execute(
            event="review_bridge",
            initial_labels=("new-task", "v0.2-borderline"),
            queue=["waiting-on-reviewer"],
            reviewers_toml=toml_m,
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1"), review("APPROVED", user="rev2")],
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        card = next(x["payload"]["body"] for x in m if (x["payload"] or {}).get("body"))
        self.assertTrue(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits))
        self.assertTrue(any("--add-label" in e and "ready-to-merge" in e for e in edits))
        self.assertTrue(any("--add-assignee" in e and "YihDu" in e for e in edits))
        self.assertFalse(any("--remove-label" in e and "v0.2-borderline" in e for e in edits))
        self.assertIn("| **Queue State** | `ready-to-merge (v0.2-borderline)` |", card)
        self.assertIn("| **Merge Target** | `v0.2`", card)
        self.assertIn("`2 / 2`", card)

    def test_new_task_missing_pr_evidence_holds_without_assigning_reviewers(self):
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            pr_body="## Summary\n<!-- Solvability Reason placeholder -->\n- **Solvability Reason:**\n- **Frontier Model Self-Evaluation:**\n",
            reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
        )
        _, card = self.assert_state(m, "waiting-on-author", assigned=False)
        self.assertIn("❌ Missing PR evidence", card)
        self.assertIn("PR description", card)

    def test_untouched_repository_template_does_not_count_as_evidence(self):
        template = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
        ticked = template.replace("[ ] New Task", "[x] New Task").replace("**Task ID(s):** ``", f"**Task ID(s):** `{TASK}`")
        self.assertNotEqual(ticked, template)
        for name, body in (("untouched", template), ("type and id only", ticked)):
            with self.subTest(name):
                m = self.execute(
                    event="workflow_run",
                    runs=[ci()],
                    pr_body=body,
                    reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
                )
                _, card = self.assert_state(m, "waiting-on-author", assigned=False)
                self.assertIn("❌ Missing PR evidence", card)

    def test_new_task_authoring_link_passes_zero_api_template_gate(self):
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            pr_body="See authoring/PROVENANCE.md for details.",
            reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
        )
        _, card = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        self.assertIn("✅ PR evidence present", card)

    def test_new_task_edited_pr_body_unblocks_and_assigns_reviewers(self):
        m = self.execute(
            event="pr_bridge",
            pr_action="edited",
            runs=[ci()],
            pr_body=DEFAULT_NEW_TASK_BODY,
            queue=["waiting-on-author"],
            reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
        )
        _, card = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        self.assertIn("✅ PR evidence present", card)

    def test_task_fix_does_not_require_new_task_pr_evidence(self):
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            initial_labels=("task-fix",),
            pr_body="Fixes float rounding boundary in evaluate.py.",
            registry_obj={"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}},
            reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
        )
        self.assert_state(m, "waiting-on-reviewer", assigned=True)

    def test_already_assigned_new_task_is_not_stripped_by_body_check(self):
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            pr_body="Short legacy PR description.",
            requested_reviewers=("rev1", "rev2"),
            reviewers_toml='auto_assign_categories = ["task-fix", "new-task"]\ndefault = ["rev1", "rev2"]\n',
        )
        self.assert_state(m, "waiting-on-reviewer", assigned=False)

    def test_category_reviewer_pool_excludes_member_from_new_task_only(self):
        toml_cat = (
            'reviewers_per_pr = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["bijiaxihh", "rev1", "rev2"]\n'
            '[categories]\n'
            'task-fix = ["bijiaxihh", "rev1"]\n'
            'new-task = ["rev1", "rev2"]\n'
        )
        m_new = self.execute(event="workflow_run", runs=[ci()], reviewers_toml=toml_cat)
        rev_new = [
            r for x in m_new
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(set(rev_new), {"rev1", "rev2"})
        self.assertNotIn("bijiaxihh", rev_new)

        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_fix = self.execute(
            event="workflow_run",
            runs=[ci()],
            initial_labels=("task-fix",),
            pr_body="Fixes evaluate.py boundary.",
            registry_obj=reg,
            reviewers_toml=toml_cat,
        )
        rev_fix = [
            r for x in m_fix
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(set(rev_fix), {"bijiaxihh", "rev1"})

    def test_stale_changes_requested_rerequests_original_reviewer_instead_of_adding_third(self):
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2", "rev3", "rev4"]\n'
        )
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            requested_reviewers=("rev2",),
            reviews=[review("CHANGES_REQUESTED", sha=OLD_HEAD, user="rev1")],
            reviewers_toml=toml_pool,
        )
        req_revs = [
            r for x in m
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(req_revs, ["rev1"])

    def test_stale_non_roster_admin_review_does_not_consume_reviewer_slot(self):
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2"]\n'
            'merge_maintainers = ["YihDu"]\n'
        )
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            reviews=[review("CHANGES_REQUESTED", sha=OLD_HEAD, user="YihDu", association="OWNER")],
            reviewers_toml=toml_pool,
        )
        req_revs = [
            r for x in m
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(set(req_revs), {"rev1", "rev2"})
        self.assertNotIn("YihDu", req_revs)

    def test_dismissed_stale_review_is_not_prioritized(self):
        # Put rev1 only in task-fix/default (not new-task) so rev1 would ONLY be requested
        # if stale_reviewers failed to clear on DISMISSED.
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2", "rev3"]\n'
            '[categories]\n'
            'new-task = ["rev2", "rev3"]\n'
        )
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            requested_reviewers=("rev2",),
            reviews=[
                review("CHANGES_REQUESTED", sha=OLD_HEAD, user="rev1"),
                review("DISMISSED", sha=OLD_HEAD, user="rev1"),
            ],
            reviewers_toml=toml_pool,
        )
        req_revs = [
            r for x in m
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(req_revs, ["rev3"])

    def test_in_flight_pr_with_two_stale_reviews_is_not_evidence_blocked(self):
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2", "rev3"]\n'
        )
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            pr_body="Short legacy PR body.",
            reviews=[
                review("CHANGES_REQUESTED", sha=OLD_HEAD, user="rev1"),
                review("APPROVED", sha=OLD_HEAD, user="rev2"),
            ],
            reviewers_toml=toml_pool,
        )
        self.assert_state(m, "waiting-on-reviewer", assigned=True)
        req_revs = [
            r for x in m
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(set(req_revs), {"rev1", "rev2"})

    def test_staged_review_assigns_one_primary_then_expands_after_first_approval(self):
        toml_staged = (
            'reviewers_per_pr = 2\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2", "rev3"]\n'
            'merge_maintainers = ["YihDu"]\n'
        )
        # Stage 1: green CI assigns exactly 1 primary reviewer with no capacity warning.
        m1 = self.execute(event="workflow_run", runs=[ci()], reviewers_toml=toml_staged)
        _, card1 = self.assert_state(m1, "waiting-on-reviewer", assigned=True)
        stage1_revs = [
            r for x in m1
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(len(stage1_revs), 1)
        self.assertIn("2nd reviewer auto-assigned after 1/2 approval", card1)
        self.assertNotIn("Routing Notice", card1)

        # Stage 2: after 1/2 approval, review_bridge keeps waiting-on-reviewer and assigns 1 distinct 2nd reviewer.
        primary = stage1_revs[0]
        m2 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED", user=primary)],
            reviewers_toml=toml_staged,
        )
        edits2 = [x["args"] for x in m2 if x["args"][:2] == ["pr", "edit"]]
        self.assertFalse(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits2))
        self.assertFalse(any("--add-label" in e and "ready-to-merge" in e for e in edits2))
        card2 = [x["payload"]["body"] for x in m2 if x.get("payload") and "body" in x["payload"]][0]
        stage2_revs = [
            r for x in m2
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(len(stage2_revs), 1)
        self.assertNotEqual(stage2_revs[0], primary)
        self.assertIn("`waiting-on-reviewer`", card2)
        self.assertIn("`1 / 2`", card2)
        self.assertNotIn("2nd reviewer auto-assigned", card2)

        # Final: after 2/2 approvals, transitions to ready-to-merge and assigns merge maintainer.
        secondary = stage2_revs[0]
        m3 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED", user=primary), review("APPROVED", user=secondary)],
            reviewers_toml=toml_staged,
        )
        self.assert_state(m3, "ready-to-merge", assigned=False)
        edits3 = [x["args"] for x in m3 if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--add-assignee" in e and "YihDu" in e for e in edits3))

    def test_staged_review_bounce_rerequests_only_engaged_stage_reviewers(self):
        toml_staged = (
            'reviewers_per_pr = 2\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2", "rev3"]\n'
        )
        # Stage 1 bounce: only primary reviewer reviewed OLD_HEAD -> re-request only primary.
        m1 = self.execute(
            event="workflow_run",
            runs=[ci()],
            reviews=[review("CHANGES_REQUESTED", sha=OLD_HEAD, user="rev1")],
            reviewers_toml=toml_staged,
        )
        revs1 = [
            r for x in m1
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(revs1, ["rev1"])

        # Stage 2 bounce: both rev1 & rev2 already reviewed OLD_HEAD -> re-request both.
        m2 = self.execute(
            event="workflow_run",
            runs=[ci()],
            reviews=[
                review("APPROVED", sha=OLD_HEAD, user="rev1"),
                review("CHANGES_REQUESTED", sha=OLD_HEAD, user="rev2"),
            ],
            reviewers_toml=toml_staged,
        )
        revs2 = [
            r for x in m2
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(set(revs2), {"rev1", "rev2"})

    def test_ai_prescreen_bounce_holds_current_head_until_reply_or_skip_label(self):
        toml_staged = (
            'reviewers_per_pr = 2\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2"]\n'
        )
        bounce_comment = {
            "id": 101,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "author_association": "NONE",
            "body": f"<!-- vle-ai-prescreen-v1 -->\n<!-- vle-ai-prescreen-v1-bounce:{HEAD} -->\nPlease add xhigh failure log.",
        }
        # 1. Bounce comment on current HEAD holds PR in waiting-on-author with 0 reviewers.
        m1 = self.execute(
            event="workflow_run",
            runs=[ci()],
            comments=[bounce_comment],
            reviewers_toml=toml_staged,
        )
        _, card1 = self.assert_state(m1, "waiting-on-author", assigned=False)
        self.assertIn("AI pre-screen checklist posted above", card1)

        # 2. Once author replies after bounce comment, anti-loop unblocks and assigns 1 primary reviewer.
        author_reply = {
            "id": 102,
            "user": {"login": "author", "type": "User"},
            "author_association": "FIRST_TIME_CONTRIBUTOR",
            "body": "Added the xhigh failure details in the PR body.",
        }
        m2 = self.execute(
            event="workflow_dispatch",
            runs=[ci()],
            queue=["waiting-on-author"],
            comments=[bounce_comment, author_reply],
            reviewers_toml=toml_staged,
        )
        self.assert_state(m2, "waiting-on-reviewer", assigned=True)

        # 3. `skip-ai-prescreen` label also bypasses bounce immediately.
        m3 = self.execute(
            event="workflow_dispatch",
            runs=[ci()],
            initial_labels=("new-task", "skip-ai-prescreen"),
            queue=["waiting-on-author"],
            comments=[bounce_comment],
            reviewers_toml=toml_staged,
        )
        self.assert_state(m3, "waiting-on-reviewer", assigned=True)

        # 4. Stale bounce comment for OLD_HEAD never blocks a newer HEAD commit.
        stale_bounce = dict(
            bounce_comment,
            body=f"<!-- vle-ai-prescreen-v1 -->\n<!-- vle-ai-prescreen-v1-bounce:{OLD_HEAD} -->\nOld checklist.",
        )
        m4 = self.execute(
            event="workflow_run",
            runs=[ci()],
            comments=[stale_bounce],
            reviewers_toml=toml_staged,
        )
        self.assert_state(m4, "waiting-on-reviewer", assigned=True)


    def test_pick_reviewers_prefers_lowest_cumulative_workload(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        orig_cfg = mod.load_reviewer_config
        try:
            mod.load_reviewer_config = lambda: {
                "categories": {"new-task": ["rev_busy", "rev_mid", "rev_idle"]},
                "domains": {},
            }
            picked = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=999,
                count=2,
                category="new-task",
                workloads={"rev_busy": 40, "rev_mid": 20, "rev_idle": 5},
            )
            self.assertEqual(picked, ["rev_idle", "rev_mid"])
        finally:
            mod.load_reviewer_config = orig_cfg

    def test_ready_to_merge_retargets_base_from_main_to_v02(self):
        # 1. PR targeting main retargets automatically to v0.2 once ready-to-merge.
        m1 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED")],
            base_ref="main",
        )
        _, card1 = self.assert_state(m1, "ready-to-merge", assigned=False)
        patches1 = [
            x["payload"] for x in m1
            if x["args"][0] == "api" and x["args"][1].endswith("/pulls/42") and "PATCH" in x["args"]
        ]
        self.assertEqual(patches1, [{"base": "v0.2"}])
        self.assertIn("base branch set to `v0.2`", card1)

        # 2. PR already targeting v0.2 does not issue a redundant PATCH.
        m2 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED")],
            base_ref="v0.2",
        )
        patches2 = [
            x["payload"] for x in m2
            if x["args"][0] == "api" and x["args"][1].endswith("/pulls/42") and "PATCH" in x["args"]
        ]
        self.assertEqual(patches2, [])

    def test_stale_ai_needs_fix_label_is_cleared_when_entering_reviewer_queue(self):
        # 1. Active bounce keeps `ai:needs-fix` while in `waiting-on-author`.
        active_bounce = {
            "id": 201,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "author_association": "NONE",
            "body": f"<!-- vle-ai-prescreen-v1 -->\n<!-- vle-ai-prescreen-v1-bounce:{HEAD} -->\nNeeds fix",
        }
        m_hold = self.execute(
            event="workflow_run",
            initial_labels=("new-task", "ai:needs-fix"),
            runs=[ci()],
            comments=[active_bounce],
        )
        edits_hold, _ = self.assert_state(m_hold, "waiting-on-author", assigned=False)
        self.assertFalse(any("--remove-label" in e and "ai:needs-fix" in e for e in edits_hold))

        # 2. After author pushes a new commit (bounce SHA is stale), entering `waiting-on-reviewer`
        #    automatically clears the stale `ai:needs-fix` label.
        stale_bounce = {
            "id": 202,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "author_association": "NONE",
            "body": f"<!-- vle-ai-prescreen-v1 -->\n<!-- vle-ai-prescreen-v1-bounce:{OLD_HEAD} -->\nOld bounce",
        }
        m_clear = self.execute(
            event="workflow_run",
            initial_labels=("new-task", "ai:needs-fix"),
            runs=[ci()],
            comments=[stale_bounce],
        )
        edits_clear, _ = self.assert_state(m_clear, "waiting-on-reviewer", assigned=True)
        self.assertTrue(any("--remove-label" in e and "ai:needs-fix" in e for e in edits_clear))

    def test_placeholder_frontier_self_eval_or_pending_ai_disclosure_blocks_at_zero_cost(self):
        # 1. Explicit "pending" frontier self-eval even when authoring/ is referenced -> held at $0.
        pending_body = (
            "## Summary\n"
            "- **Solvability Reason:** Detailed geometric derivation in `authoring/README.md`.\n"
            "- **Frontier Model Failure:** pending (will run GPT-6.3 Astra next week).\n"
        )
        m1 = self.execute(event="workflow_run", runs=[ci()], pr_body=pending_body)
        _, card1 = self.assert_state(m1, "waiting-on-author", assigned=False)
        self.assertIn("Frontier Model Self-Evaluation", card1)

        # 2. Checked AI disclosure saying human review is pending -> held at $0.
        pending_ai_body = (
            "## Summary\n"
            "- **Solvability Reason:** Detailed visual proof across frames 10-40.\n"
            "- **Frontier Model Failure:** GPT-6.3 Astra high scored 0/1.\n"
            "- [x] **AI usage disclosure:** Human review of prompt and disclosures is pending.\n"
        )
        m2 = self.execute(event="workflow_run", runs=[ci()], pr_body=pending_ai_body)
        _, card2 = self.assert_state(m2, "waiting-on-author", assigned=False)
        self.assertIn("AI Usage Disclosure", card2)

        # 3. Completed self-eval mentioning "independent" must NOT false-positive.
        good_body = (
            "## Summary\n"
            "- **Solvability Reason:** Independent measurements in `authoring/notes.md`.\n"
            "- **Frontier Model Failure:** GPT-6.3 Astra xhigh scored 0/1 on an independent blind run.\n"
            "- [x] **AI usage disclosure:** Human verified all outputs.\n"
        )
        m3 = self.execute(event="workflow_run", runs=[ci()], pr_body=good_body)
        self.assert_state(m3, "waiting-on-reviewer", assigned=True)

        # 4. Negated pending phrases must NOT false-positive.
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq_ph", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        negated_body = (
            "## Summary\n"
            "- **Solvability Reason:** Full proof in `authoring/notes.md`.\n"
            "- **Frontier Model Self-Evaluation:** Frontier model scored 0/1, no pending items; self-eval: **not** `pending`.\n"
            "- [x] **AI usage disclosure:** Human review not pending (all prompts verified).\n"
            "## Notes\n"
            "- TBD future follow-up benchmark ideas unrelated to this PR.\n"
        )
        self.assertEqual(mod.missing_new_task_evidence(negated_body), [])

        # 5. Multiline frontier TBD/Pending bullets MUST be caught even with authoring/ link.
        multiline_tbd = (
            "## Summary\n"
            "- **Solvability Reason:** See `authoring/notes.md`.\n"
            "- **Frontier Model Self-Evaluation:**\n"
            "  - `TBD`\n"
        )
        self.assertTrue(any("Frontier Model" in x for x in mod.missing_new_task_evidence(multiline_tbd)))

        heading_pending = (
            "## Solvability\nSee `authoring/notes.md`.\n"
            "## Frontier Model Evaluation Status\n"
            "- **Pending:** waiting for centralized run.\n"
        )
        self.assertTrue(any("Frontier Model" in x for x in mod.missing_new_task_evidence(heading_pending)))

        # 6. Standalone "Human review pending" MUST be caught even with authoring/ link.
        standalone_hr = (
            "## Summary\n"
            "- **Solvability Reason:** See `authoring/notes.md`.\n"
            "- **Frontier Model Self-Evaluation:** GPT-6.3 Astra scored 0/1.\n"
            "Human review pending\n"
        )
        self.assertTrue(any("AI Usage Disclosure" in x for x in mod.missing_new_task_evidence(standalone_hr)))

        # 7. Combined Solvability/Frontier heading followed by "Harbor verification is pending in CI"
        #    must NOT false-positive (matches live PR #172 / #192 layout).
        harbor_pending_body = (
            "### Solvability Reason & Frontier Failure\n"
            "**Solvability Reason** — Clear geometric cues across all frames.\n\n"
            "**Frontier Model Failure** — GPT-6.3 Astra xhigh scored 0/1 offline.\n\n"
            "Local Docker access was unavailable. Harbor verification is pending in CI.\n"
        )
        self.assertEqual(mod.missing_new_task_evidence(harbor_pending_body), [])

    def test_frozen_retirement_with_registry_json_stays_task_fix(self):
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        files = [
            {"filename": f"tasks/{TASK}/task.toml", "status": "removed"},
            {"filename": "registry.json", "status": "modified"},
        ]
        m = self.execute(
            event="workflow_run",
            runs=[ci()],
            files=files,
            initial_labels=("allow-frozen-gt-edit",),
            pr_body="Exclude task from v0.2 pending calibration.",
            registry_obj=reg,
            base_ref="v0.2",
        )
        edits, _ = self.assert_state(m, "waiting-on-reviewer", assigned=True)
        adds = [arg for e in edits if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("task-fix", adds)
        self.assertNotIn("infra", adds)


if __name__ == "__main__":
    unittest.main()
