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
        marker.touch()
        print(json.dumps(pr))
    elif endpoint.endswith("/pulls/42/files?per_page=100"):
        emit_list([{"filename": "tasks/bio-fixture-001/task.toml"}])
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


class QueueWorkflowTests(unittest.TestCase):
    def execute(self, *, event="workflow_dispatch", wf_event="pull_request",
                sha=HEAD, runs=(), reviews=(), comments=(), queue=(), initial_labels=("new-task",),
                requested_reviewers=(), assignees=(), reject_reviewers=(), silent_drop_reviewers=(),
                reviewers_toml='default = ["reviewer"]\n', registry_obj=None,
                advanced_head=None, review_state="approved", pr_action="synchronize",
                associated=(42,), ambiguous=False, other_fork=False, draft=False,
                use_isolated_meta_dir=False, wf_path=".github/workflows/ci.yml"):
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
                    "head": {"sha": HEAD, "repo": {"full_name": "fork/vle"}, "ref": "task"},
                    "labels": [{"name": name} for name in (*initial_labels, *queue)],
                    "requested_reviewers": [{"login": u} for u in requested_reviewers],
                    "assignees": [{"login": u} for u in assignees],
                },
                "runs": list(runs), "reviews": list(reviews), "comments": list(comments),
                "reject_reviewers": list(reject_reviewers),
                "silent_drop_reviewers": list(silent_drop_reviewers),
                "advanced_head": advanced_head,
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
        self.assertIn("| **Merge Target** | `main`", card_fix)


    def test_v02_borderline_2_of_2_does_not_enter_ready_to_merge(self):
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
        self.assertTrue(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits))
        self.assertFalse(any("--add-label" in e and "ready-to-merge" in e for e in edits))
        self.assertFalse(any("--add-assignee" in e and "YihDu" in e for e in edits))
        card = [x["payload"]["body"] for x in m if x.get("payload") and "body" in x["payload"]][0]
        self.assertIn("`v0.2-borderline`", card)
        self.assertIn("`2 / 2`", card)


if __name__ == "__main__":
    unittest.main()
