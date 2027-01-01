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
    "new-task", "task-fix", "infra", "needs-arbitration", "waiting-on-author", "waiting-on-reviewer", "ready-to-merge", "v0.2-candidate"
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


def review(state="APPROVED", sha=HEAD, user="human", association="COLLABORATOR", body=""):
    return {
        "user": {"login": user, "type": "User"},
        "state": state,
        "commit_id": sha,
        "author_association": association,
        "body": body,
    }


DEFAULT_NEW_TASK_BODY = (
    "- **Solvability Reason:** Frames at 12.4s-14.8s expose the reference mark and uniquely determine the ratio within 2%.\n"
    "- **Frontier Model Failure:** Claude Opus 5.6 xhigh airgapped run scored reward=0 (misread phase inversion).\n"
)


def routing_script(workflow: str) -> str:
    """Read the literal run block of the named step, failing if its shape changes."""
    name = "- name: Route PR queue state & reviewer"
    lines = iter(workflow.splitlines(keepends=True))
    step = next((line for line in lines if line.strip() == name), None)
    if step is None:
        raise ValueError("Missing queue routing step")

    key_indent = " " * (step.index("-") + 2)
    for line in lines:
        if line.strip() and not line.startswith(key_indent):
            break
        if line.rstrip() == key_indent + "run: |":
            body = []
            for command in lines:
                if command.strip() and not command.startswith(key_indent + " "):
                    break
                body.append(command)
            script = textwrap.dedent("".join(body))
            if script.strip():
                return script
            break
    raise ValueError("Expected a nonempty literal run block in the queue routing step")


class RoutingScriptTests(unittest.TestCase):
    STEP = "  - name: Route PR queue state & reviewer\n"
    NEXT = "  - name: Notify (unrelated)\n    run: |\n      echo notify\n"

    def test_all_screening_triggers_share_one_pr_queue(self):
        import resolve_queue_pr
        from unittest.mock import patch

        workflow = (ROOT / ".github/workflows/pr-queue.yml").read_text()
        self.assertIn("group: pr-queue-number-${{ needs.identify.outputs.number }}", workflow)
        self.assertIn("queue: max", workflow)
        self.assertIn('--prs "$QUEUE_PR" --require-green-ci', workflow)
        with tempfile.TemporaryDirectory() as d:
            context = Path(d) / "context.json"
            context.write_text('{"pr_number": 42}')
            bridge = dict(name="PR Event Bridge", event="pull_request", conclusion="success",
                          path=".github/workflows/pr-sync-trigger.yml")
            check = dict(ci(associated=42), name="ci")
            def key(run):
                return resolve_queue_pr.resolve("workflow_run", {"workflow_run": run}, context, REPO)

            self.assertEqual(key(bridge), 42)
            self.assertEqual(key(check), 42)
            self.assertEqual(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": {"pr_number": "042"}}, context, REPO), 42)
            self.assertEqual(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": {"pr_number": " 42 "}}, context, REPO), 42)
            self.assertIsNone(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": None}, context, REPO))
            self.assertIsNone(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": {"pr_number": None}}, context, REPO))
            self.assertIsNone(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": {"pr_number": "0"}}, context, REPO))
            self.assertIsNone(resolve_queue_pr.resolve("workflow_dispatch", {"inputs": {"pr_number": True}}, context, REPO))
            self.assertEqual(key(dict(ci(associated=43), name="ci")), 43)
            with patch.object(resolve_queue_pr, "unique_open_pr", return_value=42):
                self.assertEqual(key(dict(check, pull_requests=[])), 42)
            self.assertIsNone(key(dict(check, pull_requests=[{"number": 42}, {"number": 43}])))
            self.assertIsNone(key(dict(bridge, conclusion="failure")))
            context.write_text('{"pr_number": true}')
            self.assertIsNone(key(bridge))

    def test_only_routing_commands_reach_bash(self):
        route = self.STEP + "    run: |\n      if true; then\n\n        echo route\n      fi\n"
        for suffix in ("", self.NEXT, "    shell: bash\n" + self.NEXT):
            with self.subTest(suffix=suffix):
                self.assertEqual(routing_script(route + suffix), "if true; then\n\n  echo route\nfi\n")

    def test_missing_or_empty_run_cannot_borrow_the_next_step(self):
        for field in ("    uses: ./route\n", "    run: |\n\n", "    run: echo route\n"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "run block"):
                routing_script(self.STEP + field + self.NEXT)


class QueueWorkflowTests(unittest.TestCase):
    def execute(self, *, event="workflow_dispatch", wf_event="pull_request",
                sha=HEAD, runs=(), reviews=(), comments=(), queue=(), initial_labels=("new-task",),
                requested_reviewers=(), assignees=(), reject_reviewers=(), silent_drop_reviewers=(),
                reviewers_toml='default = ["reviewer"]\n', registry_obj=None,
                advanced_head=None, updated_labels=None, pr_body=DEFAULT_NEW_TASK_BODY, updated_body=None,
                review_state="approved", review_action="submitted", trigger_reviewer="", pr_action="synchronize", base_ref="main",
                associated=(42,), ambiguous=False, other_fork=False, draft=False,
                use_isolated_meta_dir=False, wf_path=".github/workflows/ci.yml",
                files=({"filename": "tasks/bio-fixture-001/task.toml", "status": "added"},)):
        workflow = (ROOT / ".github/workflows/pr-queue.yml").read_text()
        script = routing_script(workflow)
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
            ctx_target.write_text(json.dumps({
                "pr_number": 42,
                "action": review_action,
                "review_state": review_state,
                "reviewer": trigger_reviewer,
            }))
            pr_meta_dir = root / "isolated_pr_meta"
            pr_meta_dir.mkdir()
            (pr_meta_dir / "context.json").write_text(json.dumps({"pr_number": 42, "action": pr_action}))
            fixture = {
                "labels": [*LABELS, "v0.2-borderline"],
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
            # Resolve the same job key as the first, read-only workflow job.
            import resolve_queue_pr
            run = dict(name=env["WF_NAME"], event=env["WF_EVENT"], path=env["WF_PATH"],
                       conclusion="success", pull_requests=json.loads(env["WF_PRS_JSON"]),
                       head_repository={"full_name": env["WF_HEAD_REPO"]}, head_branch=env["WF_HEAD_REF"],
                       head_sha=env["WF_HEAD_SHA"])
            ctx = pr_meta_dir if event == "pr_bridge" else ctx_target.parent
            from unittest.mock import patch
            with patch.dict(os.environ, env):
                number = resolve_queue_pr.resolve(env["EVENT_NAME"], {"workflow_run": run, "inputs": {"pr_number": "42"}},
                                                  ctx / "context.json", REPO)
            if not number:
                return []
            env["QUEUE_PR"] = str(number)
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

    def test_late_old_review_does_not_displace_current_decision(self):
        import sync_pr_queue as queue
        from unittest.mock import patch

        for current in ("APPROVED", "CHANGES_REQUESTED"):
            for old in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
                for late in (True, False):
                    votes = [review(current, body="[Reject]"), review(old, sha=OLD_HEAD)]
                    with self.subTest(current=current, old=old, late=late), patch.object(
                        queue, "gh_api", return_value=votes if late else votes[::-1]
                    ):
                        result = queue.latest_human_review_state(
                            REPO, 42, "author", HEAD, eligible_roster={"human"}
                        )
                        self.assertEqual(result[0], current)
                        self.assertEqual(result[3], ["human"])
                        self.assertEqual(result[4], [])
                        self.assertEqual(result[5], ["human"] if current == "CHANGES_REQUESTED" else [])
                        self.assertEqual(result[6], [])

    def test_current_dismissal_still_clears_current_vote(self):
        import sync_pr_queue as queue
        from unittest.mock import patch

        with patch.object(queue, "gh_api", return_value=[review(), review("DISMISSED")]):
            result = queue.latest_human_review_state(REPO, 42, "author", HEAD, eligible_roster={"human"})
        self.assertEqual(result[:2], (None, 0))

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
        # Clean new-task approval -> ready-to-merge; borderline approval -> v0.2-candidate + v0.2-borderline.
        self.assert_state(self.execute(event="review_bridge", runs=[ci()], reviews=[review(body="[Strong Accept]")]), "ready-to-merge", card_optional=True)
        m_bl = self.execute(event="review_bridge", runs=[ci()], reviews=[review(body="[Borderline] Keep in pool.")])
        edits_bl = [x["args"] for x in m_bl if x["args"][:2] == ["pr", "edit"]]
        adds_bl = [arg for e in edits_bl if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("v0.2-candidate", adds_bl)
        self.assertIn("v0.2-borderline", adds_bl)
        card_bl = [x["payload"]["body"] for x in m_bl if x.get("payload") and "body" in x["payload"]][-1]
        self.assertIn("| **Queue State** | `v0.2-candidate (v0.2-borderline)` |", card_bl)
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        self.assert_state(
            self.execute(event="review_bridge", initial_labels=("task-fix",), registry_obj=reg, runs=[ci()], reviews=[review()]),
            "ready-to-merge",
            card_optional=True,
        )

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
        for prev_lbl in ("ready-to-merge", "v0.2-candidate"):
            edits, _ = self.assert_state(self.execute(event="pr_bridge", queue=[prev_lbl],
                                                      runs=[ci(sha=OLD_HEAD)], reviews=[review(sha=OLD_HEAD)]), None)
            self.assertTrue(any("--remove-label" in e and prev_lbl in e for e in edits))

    def test_manual_v02_candidate_exits_review_queue_without_2_approvals(self):
        toml_two = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["rev1", "rev2", "rev3"]\n'
        # 1. Maintainer-applied v0.2-candidate with 1/2 approval stays out of waiting-on-reviewer on reconcile/edit
        m1 = self.execute(
            event="pr_bridge",
            pr_action="edited",
            reviewers_toml=toml_two,
            initial_labels=("new-task", "v0.2-borderline"),
            queue=["v0.2-candidate"],
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1")],
        )
        edits1 = [x["args"] for x in m1 if x["args"][:2] == ["pr", "edit"]]
        self.assertEqual(edits1, [])
        self.assertFalse(any(x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers") for x in m1))
        card1 = [x["payload"]["body"] for x in m1 if x["args"][0] == "api" and "comments" in x["args"][1]][-1]
        self.assertIn("| **Queue State** | `v0.2-candidate (v0.2-borderline)` |", card1)

        # 2. Maintainer-applied v0.2-candidate with 0/2 approvals also stays out of review queue when CI is green
        m2 = self.execute(
            event="pr_bridge",
            pr_action="edited",
            reviewers_toml=toml_two,
            queue=["v0.2-candidate"],
            runs=[ci()],
            reviews=[],
        )
        edits2 = [x["args"] for x in m2 if x["args"][:2] == ["pr", "edit"]]
        self.assertEqual(edits2, [])
        self.assertFalse(any(x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers") for x in m2))
        card2 = [x["payload"]["body"] for x in m2 if x["args"][0] == "api" and "comments" in x["args"][1]][-1]
        self.assertIn("| **Queue State** | `v0.2-candidate` |", card2)

        # 3. A new CHANGES_REQUESTED review still moves the PR back to waiting-on-author
        m3 = self.execute(
            event="review_bridge",
            reviewers_toml=toml_two,
            queue=["v0.2-candidate"],
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1"), review("CHANGES_REQUESTED", user="rev2")],
            review_state="changes_requested",
        )
        self.assert_state(m3, "waiting-on-author", assigned=False, card_optional=True)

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

        # 3. 2 distinct clean approvals on current head promotes new-task to ready-to-merge for admin decision
        m3 = self.execute(event="review_bridge", reviewers_toml=toml_two, runs=[ci()],
                          reviews=[review("APPROVED", user="rev1", body="[Strong Accept]"), review("APPROVED", user="rev2", body="[Accept]")])
        _, card3 = self.assert_state(m3, "ready-to-merge")
        self.assertIn("`2 / 2`", card3)

        # 4. If either approval flags [Borderline], 2/2 routes to open v0.2-candidate pool with v0.2-borderline
        m4 = self.execute(event="review_bridge", reviewers_toml=toml_two, runs=[ci()],
                          reviews=[review("APPROVED", user="rev1", body="[Strong Accept]"), review("APPROVED", user="rev2", body="[Borderline] Borderline visual cue.")])
        edits4 = [x["args"] for x in m4 if x["args"][:2] == ["pr", "edit"]]
        adds4 = [arg for e in edits4 if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("v0.2-candidate", adds4)
        self.assertIn("v0.2-borderline", adds4)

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
        self.assertNotIn("new_task_curation_assignees", cfg.get("categories", {}))
        maintainers = cfg.get("merge_maintainers", [])
        curators = cfg.get("new_task_curation_assignees", maintainers)
        self.assertTrue(maintainers)
        self.assertEqual(curators, ["YihDu"])
        approvals = [review(user=f"collaborator{i}", body="[Strong Accept]") for i in range(cfg["required_approvals"])]
        # 1. Approved task-fix PR routes to ready-to-merge ONLY for dedicated task-fix owner / maintainers.
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_wrong_fix = self.execute(
            event="review_bridge", initial_labels=("task-fix",), registry_obj=reg,
            reviewers_toml=raw, runs=[ci()], reviews=[review(user="lijm48", association="COLLABORATOR")],
        )
        self.assert_state(m_wrong_fix, "waiting-on-reviewer", assigned=True)

        # Ineligible pending reviewer on task-fix must NOT block dedicated owner @bijiaxihh from being requested.
        m_fix_unblock = self.execute(
            event="workflow_run", initial_labels=("task-fix",), registry_obj=reg,
            requested_reviewers=("lijm48",), reviewers_toml=raw, runs=[ci()],
        )
        rev_posts = [
            r for x in m_fix_unblock
            if x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers")
            for r in ((x["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(rev_posts, ["bijiaxihh"])

        fix_approvals = [review(user="bijiaxihh", association="COLLABORATOR", body="LGTM")]
        mutations = self.execute(
            event="review_bridge", initial_labels=("task-fix",), registry_obj=reg,
            reviewers_toml=raw, runs=[ci()], reviews=fix_approvals,
        )
        edits, _ = self.assert_state(mutations, "ready-to-merge")
        for login in maintainers:
            self.assertTrue(any("--add-assignee" in e and login in e for e in edits))
        # 2. Unanimous Strong Accept new-task PR routes to ready-to-merge and assigns lead curator (@YihDu) only.
        m_new = self.execute(
            event="review_bridge", reviewers_toml=raw, runs=[ci()], reviews=approvals,
        )
        edits_new, _ = self.assert_state(m_new, "ready-to-merge")
        for login in curators:
            self.assertTrue(any("--add-assignee" in e and login in e for e in edits_new))
        for login in maintainers:
            if login not in curators:
                self.assertFalse(any("--add-assignee" in e and login in e for e in edits_new))
        # 3. Borderline new-task PR enters open v0.2-candidate pool without assigning merge maintainers.
        bl_approvals = [
            review(user="collaborator0", body="[Strong Accept]"),
            review(user="collaborator1", body="[Borderline] Keep in candidate pool."),
        ]
        m_bl = self.execute(
            event="review_bridge", reviewers_toml=raw, runs=[ci()], reviews=bl_approvals,
        )
        edits_bl = [x["args"] for x in m_bl if x["args"][:2] == ["pr", "edit"]]
        adds_bl = [arg for e in edits_bl if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("v0.2-candidate", adds_bl)
        self.assertIn("v0.2-borderline", adds_bl)
        self.assertFalse(any("--add-assignee" in e for e in edits_bl))

    def test_ready_to_merge_assigns_merge_maintainer_and_clears_on_push(self):
        toml_m = 'reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["rev1", "rev2"]\nmerge_maintainers = ["YihDu"]\n'
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        # 2/2 approvals on task-fix -> ready-to-merge + assigns YihDu
        m1 = self.execute(
            event="review_bridge",
            initial_labels=("task-fix",),
            registry_obj=reg,
            reviewers_toml=toml_m,
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1"), review("APPROVED", user="rev2")],
        )
        edits1, _ = self.assert_state(m1, "ready-to-merge")
        self.assertTrue(any("--add-assignee" in e and "YihDu" in e for e in edits1))

        # New push resets approvals -> unassigns YihDu
        m2 = self.execute(
            event="pr_bridge",
            initial_labels=("task-fix",),
            registry_obj=reg,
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
        self.assertIn("| **Evaluation Pool** | `v0.2-candidate`", card_new)
        self.assertIn("docs/TASK_DESIGN.md", card_new)

        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_fix = self.execute(event="workflow_run", initial_labels=(), registry_obj=reg, runs=[ci()])
        _, card_fix = self.assert_state(m_fix, "waiting-on-reviewer", assigned=True)
        self.assertIn("| **Merge Target** | `v0.2-candidates`", card_fix)


    def test_v02_borderline_2_of_2_enters_ready_to_merge_keeping_label(self):
        m = self.execute(
            runs=[ci()], reviews=[review()],
            updated_labels=("new-task", "v0.2-borderline"),
            reviewers_toml='default = ["human"]\nmerge_maintainers = ["owner"]\n',
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        card = next(x["payload"]["body"] for x in m if (x["payload"] or {}).get("body"))
        self.assertTrue(any("--add-label" in e and "v0.2-candidate" in e for e in edits))
        self.assertFalse(any("--add-assignee" in e and "owner" in e for e in edits))
        self.assertFalse(any("--remove-label" in e and "v0.2-borderline" in e for e in edits))
        self.assertIn("| **Queue State** | `v0.2-candidate (v0.2-borderline)` |", card)

    def test_v02_borderline_removed_before_write_shows_standard_ready_state(self):
        m = self.execute(
            runs=[ci()], reviews=[review(body="[Strong Accept]")], initial_labels=("new-task", "v0.2-borderline"),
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
        self.assertTrue(any("--add-label" in e and "v0.2-candidate" in e for e in edits))
        self.assertFalse(any("--add-assignee" in e and "YihDu" in e for e in edits))
        self.assertFalse(any("--remove-label" in e and "v0.2-borderline" in e for e in edits))
        self.assertIn("| **Queue State** | `v0.2-candidate (v0.2-borderline)` |", card)
        self.assertIn("| **Evaluation Pool** | `v0.2-candidate`", card)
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

        # Final: after 2/2 clean approvals on new-task, transitions to ready-to-merge assigned to curator;
        # borderline approval transitions to v0.2-candidate and clears curator assignee.
        secondary = stage2_revs[0]
        m3 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED", user=primary, body="[Strong Accept]"), review("APPROVED", user=secondary, body="[Accept]")],
            reviewers_toml=toml_staged,
        )
        self.assert_state(m3, "ready-to-merge", assigned=False)

        m3_bl = self.execute(
            event="review_bridge",
            queue=["ready-to-merge"],
            assignees=("YihDu",),
            runs=[ci()],
            reviews=[review("APPROVED", user=primary, body="[Strong Accept]"), review("APPROVED", user=secondary, body="[Borderline]")],
            reviewers_toml=toml_staged + 'new_task_curation_assignees = ["YihDu"]\n',
        )
        edits3_bl = [x["args"] for x in m3_bl if x["args"][:2] == ["pr", "edit"]]
        adds3_bl = [arg for e in edits3_bl if "--add-label" in e for arg in e[e.index("--add-label") + 1].split(",")]
        self.assertIn("v0.2-candidate", adds3_bl)
        self.assertTrue(any("--remove-assignee" in e and "YihDu" in e for e in edits3_bl))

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

    def test_pick_reviewers_respects_max_workload_cap_and_fails_closed_without_workloads(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq_cap", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        orig_cfg = mod.load_reviewer_config
        try:
            mod.load_reviewer_config = lambda: {
                "categories": {"new-task": ["rev_capped", "rev_a", "rev_b"]},
                "max_workload": {"rev_capped": 12},
                "domains": {},
            }
            # Below cap (11 < 12): capped reviewer is eligible and chosen first.
            picked_under = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=1001,
                count=1,
                category="new-task",
                workloads={"rev_capped": 11, "rev_a": 40, "rev_b": 50},
            )
            self.assertEqual(picked_under, ["rev_capped"])

            # At cap (12 >= 12): capped reviewer is skipped in favor of uncapped lowest-load reviewer.
            picked_at_cap = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=1001,
                count=2,
                category="new-task",
                workloads={"rev_capped": 12, "rev_a": 40, "rev_b": 50},
            )
            self.assertEqual(picked_at_cap, ["rev_a", "rev_b"])

            # Unavailable or missing workload entry: capped reviewer fails closed (never over-assigned).
            for wl in ({}, {"rev_a": 40, "rev_b": 50}):
                picked_offline = mod.pick_reviewers(
                    "phys-demo-001",
                    pr_author="someone",
                    pr_number=1001,
                    count=3,
                    category="new-task",
                    workloads=wl,
                )
                self.assertNotIn("rev_capped", picked_offline)
                self.assertEqual(set(picked_offline), {"rev_a", "rev_b"})
        finally:
            mod.load_reviewer_config = orig_cfg

    def test_ready_to_merge_retargets_base_from_main_to_v02(self):
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        # 1. task-fix PR targeting main retargets automatically to v0.2-candidates once ready-to-merge.
        m1 = self.execute(
            event="review_bridge",
            initial_labels=("task-fix",),
            registry_obj=reg,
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
        self.assertEqual(patches1, [{"base": "v0.2-candidates"}])
        self.assertIn("base branch set to `v0.2-candidates`", card1)

        # 2. task-fix PR already targeting v0.2-candidates does not issue a redundant PATCH.
        m2 = self.execute(
            event="review_bridge",
            initial_labels=("task-fix",),
            registry_obj=reg,
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED")],
            base_ref="v0.2-candidates",
        )
        patches2 = [
            x["payload"] for x in m2
            if x["args"][0] == "api" and x["args"][1].endswith("/pulls/42") and "PATCH" in x["args"]
        ]
        self.assertEqual(patches2, [])

        # 3. new-task PR reaching 2/2 Strong Accept enters ready-to-merge and NEVER retargets base away from main.
        m3 = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            reviews=[review("APPROVED", body="[Strong Accept]")],
            base_ref="main",
        )
        self.assert_state(m3, "ready-to-merge", assigned=False)
        patches3 = [
            x["payload"] for x in m3
            if x["args"][0] == "api" and x["args"][1].endswith("/pulls/42") and "PATCH" in x["args"]
        ]
        self.assertEqual(patches3, [])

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

    def test_fetch_reviewer_workloads_paginates_closed_prs_and_skips_infra(self):
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("sync_pr_queue_wl", Path(__file__).resolve().parent / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        pages = [
            # Page 1 openPrs
            {
                "data": {
                    "repository": {
                        "openPrs": {
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                            "nodes": [
                                {
                                    "isDraft": False,
                                    "author": {"login": "alice"},
                                    "labels": {"nodes": [{"name": "new-task"}]},
                                    "reviewRequests": {"nodes": [{"requestedReviewer": {"login": "rev1"}}]},
                                    "reviews": {"nodes": []},
                                }
                            ],
                        }
                    }
                }
            },
            # Page 1 closedPrs
            {
                "data": {
                    "repository": {
                        "closedPrs": {
                            "pageInfo": {"hasNextPage": True, "endCursor": "c1"},
                            "nodes": [
                                {
                                    "author": {"login": "alice"},
                                    "labels": {"nodes": [{"name": "new-task"}]},
                                    "reviews": {"nodes": [{"author": {"login": "rev1"}, "state": "APPROVED"}]},
                                },
                                {
                                    "author": {"login": "alice"},
                                    "labels": {"nodes": [{"name": "infra"}]},
                                    "reviews": {"nodes": [{"author": {"login": "rev2"}, "state": "APPROVED"}]},
                                },
                            ],
                        }
                    }
                }
            },
            # Page 2 closedPrs
            {
                "data": {
                    "repository": {
                        "closedPrs": {
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                            "nodes": [
                                {
                                    "author": {"login": "bob"},
                                    "labels": {"nodes": [{"name": "task-fix"}]},
                                    "reviews": {"nodes": [{"author": {"login": "rev1"}, "state": "CHANGES_REQUESTED"}]},
                                }
                            ],
                        }
                    }
                }
            },
        ]
        calls = iter(pages)

        def fake_run(cmd, **kwargs):
            return mock.Mock(returncode=0, stdout=json.dumps(next(calls)), stderr="")

        with mock.patch.object(mod.subprocess, "run", side_effect=fake_run):
            loads = mod.fetch_reviewer_workloads("owner/repo", {"rev1", "rev2"})
        self.assertEqual(loads, {"rev1": 3, "rev2": 0})

    def test_closed_pr_clears_stale_queue_labels_and_assignees(self):
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("sync_pr_queue_closed", Path(__file__).resolve().parent / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        closed_pr = {
            "number": 42,
            "state": "closed",
            "user": {"login": "author1"},
            "labels": [{"name": "new-task"}, {"name": "waiting-on-reviewer"}, {"name": "v0.2-borderline"}],
            "assignees": [{"login": "maintainer1"}],
        }
        cmds = []

        def fake_run(cmd, **kwargs):
            cmds.append(cmd)
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(mod, "gh_api", return_value=closed_pr), \
             mock.patch.object(mod, "merge_maintainers", return_value=["maintainer1"]), \
             mock.patch.object(mod.subprocess, "run", side_effect=fake_run):
            mod.handle_pr("owner/repo", 42, "reconcile")

        removed_labels = [
            lbl for c in cmds if "--remove-label" in c for lbl in c[c.index("--remove-label") + 1].split(",")
        ]
        removed_assignees = [
            c[c.index("--remove-assignee") + 1] for c in cmds if "--remove-assignee" in c
        ]
        self.assertIn("waiting-on-reviewer", removed_labels)
        self.assertNotIn("new-task", removed_labels)
        self.assertNotIn("v0.2-borderline", removed_labels)
        self.assertIn("maintainer1", removed_assignees)

    def test_is_explicit_reject_review_body_strict_boundaries(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq_rej", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        for body in (
            "[Reject] Overlaps with #446 under §1.3.",
            "**[Reject]** Classical OpenCV achieves 10/10.",
            "### [Reject] Irreversible pixelation (§3.1)",
            "### Review\n- **Verdict:** [Reject]\nDetails here.",
            "<!-- note -->\n[Strong Reject] Fundamental scope mismatch.",
        ):
            with self.subTest(should_match=body):
                self.assertTrue(mod.is_explicit_reject_review_body(body))

        for body in (
            "",
            "[Needs Fix] Please add the missing Astra xhigh log.",
            "[Needs Fix] Almost gave [Reject], please clarify tolerance.",
            "> [Reject] quoting an earlier comment\nPlease address the tolerance.",
            "I do not think this is a [Reject], just fix the edge case.",
            "[Reject] is too harsh here; please tighten the tolerance instead.",
            "Verdict: [Reject] is too harsh here.",
            "Review the following example before deciding:\n[Reject] example",
            "```\n[Reject] example template\n```\nPlease clarify the solver.",
            "~~~~\n~~~\n[Reject] quoted inside four-tilde fence\n~~~~\nPlease fix tolerance.",
            "[Reject] / [Needs Fix] depending on whether you replace the dataset.",
            "[Reject] First thoughts.\nLine 2.\nLine 3.\n[Needs Fix] Actually please fix the tolerance.",
            "[Reject] initial\na\nb\nFinal verdict: [Needs Fix]",
            "Thanks for the submission.\nVerdict: [Reject] after prose paragraph.",
            "Thanks for the submission.\nLine 2 prose.\n[Reject] buried after prose.",
        ):
            with self.subTest(should_not_match=body):
                self.assertFalse(mod.is_explicit_reject_review_body(body))

    def test_uncontested_human_reject_auto_closes_new_task_pr(self):
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'default = ["rev1", "rev2"]\n'
            'merge_maintainers = ["YihDu"]\n'
        )
        m = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev1",
            queue=["waiting-on-reviewer"],
            assignees=("YihDu",),
            runs=[ci()],
            reviews=[review("CHANGES_REQUESTED", user="rev1", body="**[Reject]** Below §2.1 bar.")],
            reviewers_toml=toml_pool,
        )
        api_ops = [
            (x["args"][1], x["payload"]) for x in m
            if x["args"][0] == "api"
        ]
        close_idx = next(i for i, (ep, pl) in enumerate(api_ops) if ep.endswith("/pulls/42") and pl == {"state": "closed"})
        comment_idx = next(i for i, (ep, _) in enumerate(api_ops) if ep.endswith("/issues/42/comments"))
        # Close MUST happen before stamping the idempotency marker comment so transient close failures stay retryable.
        self.assertLess(close_idx, comment_idx)
        comments = [pl["body"] for ep, pl in api_ops if ep.endswith("/issues/42/comments")]
        self.assertEqual(len(comments), 1)
        self.assertIn(f"<!-- vle-human-reject-autoclose:{HEAD} -->", comments[0])
        self.assertIn("exclusivity is lifted immediately", comments[0])
        self.assertIn("@rev1", comments[0])
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits))
        self.assertTrue(any("--remove-assignee" in e and "YihDu" in e for e in edits))
        self.assertFalse(any("--add-label" in e and "waiting-on-author" in e for e in edits))

    def test_only_current_explicit_split_pauses_author_clock(self):
        config = ('reviewers_per_pr = 2\nrequired_approvals = 2\ndefault = ["a", "b"]\n'
                  'merge_maintainers = ["lead", "author"]\n')
        yes = review(user="a")
        no = review("CHANGES_REQUESTED", user="b", body="[Reject] Timeline ambiguous.")
        for runs in ([ci()], [ci("failure")], []):
            changes = self.execute(reviews=[yes, no], reviewers_toml=config, runs=runs,
                                   queue=["waiting-on-author", "stale"])
            edits, _ = self.assert_state(changes, "needs-arbitration")
            for label in ("waiting-on-author", "stale"):
                self.assertTrue(any(e[-2:] == ["--remove-label", label] for e in edits))
            self.assertEqual([e[-1] for e in edits if "--add-assignee" in e], ["lead"])
        changes = self.execute(reviews=[yes, dict(no, body="Please document units.")],
                               reviewers_toml=config, runs=[ci()], queue=["needs-arbitration"], assignees=["lead"])
        edits, _ = self.assert_state(changes, "waiting-on-author")
        self.assertTrue(any(e[-2:] == ["--remove-assignee", "lead"] for e in edits))
        self.assertTrue(any(e[-2:] == ["--remove-label", "needs-arbitration"] for e in edits))

    def test_human_reject_auto_close_respects_split_reopen_dismissed_and_non_new_task(self):
        toml_pool = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'default = ["rev1", "rev2"]\n'
        )
        rej = review("CHANGES_REQUESTED", user="rev2", body="[Reject] Design concern under §2.1.")

        def has_close(mutations):
            return any(
                x["args"][0] == "api"
                and x["args"][1].endswith("/pulls/42")
                and "PATCH" in x["args"]
                and (x["payload"] or {}).get("state") == "closed"
                for x in mutations
            )

        # 1. 1v1 split (current-head APPROVED + current-head [Reject]) stays open for arbitration.
        m_split = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev2",
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1", body="[Borderline]"), rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_split))
        _, card = self.assert_state(m_split, "needs-arbitration")
        self.assertIn("resolve conflicting reviews", card)

        # 2. 1v1 split with prior-head APPROVED + current-head [Reject] also stays open.
        m_prior_split = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev2",
            runs=[ci()],
            reviews=[review("APPROVED", sha=OLD_HEAD, user="rev1", body="[Borderline]"), rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_prior_split))

        # 3. Already auto-closed once on this HEAD and manually reopened -> never re-closes.
        prior_close_comment = {
            "id": 501,
            "user": {"login": "github-actions[bot]", "type": "Bot"},
            "author_association": "NONE",
            "body": f"<!-- vle-human-reject-autoclose:{HEAD} -->\nClosed earlier.",
        }
        m_reopened = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev2",
            runs=[ci()],
            reviews=[rej],
            comments=[prior_close_comment],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_reopened))
        self.assert_state(m_reopened, "waiting-on-author")

        # 4. Unrelated review events (another collaborator's [Needs Fix] or an outsider's approval)
        #    must NEVER close even if an older [Reject] exists on this HEAD.
        m_other_needs_fix = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev1",
            runs=[ci()],
            reviews=[rej, review("CHANGES_REQUESTED", user="rev1", body="[Needs Fix] Small edit.")],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_other_needs_fix))

        m_outsider_approve = self.execute(
            event="review_bridge",
            review_state="approved",
            trigger_reviewer="outsider",
            runs=[ci()],
            reviews=[rej, review("APPROVED", user="outsider", association="NONE", body="LGTM")],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_outsider_approve))

        # 5. Dismissed review event or manual reconcile never auto-closes.
        m_dismissed = self.execute(
            event="review_bridge",
            review_action="dismissed",
            review_state="dismissed",
            trigger_reviewer="rev2",
            runs=[ci()],
            reviews=[rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_dismissed))

        m_reconcile = self.execute(
            event="workflow_dispatch",
            runs=[ci()],
            reviews=[rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_reconcile))

        # 6. task-fix PRs never auto-close on [Reject].
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        m_fix = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="rev2",
            initial_labels=("task-fix",),
            registry_obj=reg,
            runs=[ci()],
            reviews=[rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_fix))

        # 7. Unaffiliated external user cannot trigger auto-close.
        ext_rej = review("CHANGES_REQUESTED", user="outsider", association="NONE", body="[Reject] Spam.")
        m_ext = self.execute(
            event="review_bridge",
            review_state="changes_requested",
            trigger_reviewer="outsider",
            runs=[ci()],
            reviews=[ext_rej],
            reviewers_toml=toml_pool,
        )
        self.assertFalse(has_close(m_ext))

    def test_task_fix_category_policy_single_owner_approves_in_one(self):
        toml_fix_single = (
            'reviewers_per_pr = 2\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            'default = ["rev1", "rev2"]\n'
            '[categories]\n'
            'task-fix = ["bijiaxihh"]\n'
            'new-task = ["rev1", "rev2"]\n'
            '[category_policy.task-fix]\n'
            'reviewers_per_pr = 1\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 1\n'
        )
        reg = {"releases": {"v0.1": {"tasks": {TASK: {"git_tree": "1234567"}}}}}
        # 1. Green CI on task-fix auto-assigns @bijiaxihh alone.
        m1 = self.execute(
            event="workflow_run",
            registry_obj=reg,
            runs=[ci()],
            reviewers_toml=toml_fix_single,
        )
        self.assert_state(m1, "waiting-on-reviewer", assigned=True)
        rev_posts = [
            r for m in m1
            if m["args"][0] == "api" and m["args"][1].endswith("/requested_reviewers")
            for r in ((m["payload"] or {}).get("reviewers") or [])
        ]
        self.assertEqual(rev_posts, ["bijiaxihh"])

        # 2. Single approval from @bijiaxihh immediately promotes task-fix to ready-to-merge + v0.2-candidates.
        appr = review("APPROVED", user="bijiaxihh", association="COLLABORATOR", body="LGTM")
        m2 = self.execute(
            event="review_bridge",
            review_state="approved",
            trigger_reviewer="bijiaxihh",
            registry_obj=reg,
            runs=[ci()],
            reviews=[appr],
            reviewers_toml=toml_fix_single,
        )
        self.assert_state(m2, "ready-to-merge", assigned=False)
        retargets = [
            (m["payload"] or {}).get("base") for m in m2
            if m["args"][0] == "api" and m["args"][1].endswith("/pulls/42") and (m["payload"] or {}).get("base")
        ]
        self.assertIn("v0.2-candidates", retargets)

    def test_is_borderline_review_body_boundaries(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq_bl", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        for body in (
            "[Borderline] Reasonable task, hold for full eval.",
            "**[Borderline]** Slight tolerance concern.",
            "[Borderline] Can we clarify the metric?",
            "[Borderline] May need more evaluation.",
            "Verdict: [Borderline Accept]\nDetails...",
            "### Review\n- Decision: [Borderline]",
        ):
            with self.subTest(should_match=body):
                self.assertTrue(mod.is_borderline_review_body(body))

        for body in (
            "",
            "[Strong Accept] Very clean visual bottleneck.",
            "[Accept] Good to go.",
            "[Accept] Upgraded from [Borderline].",
            "[Strong Accept] Previously [Borderline], now fixed cleanly.",
            "> [Borderline] quoted from another reviewer\n[Strong Accept] I actually think this is strong.",
            "```\n[Borderline] example\n```\n[Strong Accept]",
            "Definitely not [Borderline], clearly strong accept.",
            "[Borderline] is too harsh here; [Strong Accept].",
            "Verdict: [Borderline] is too harsh.",
        ):
            with self.subTest(should_not_match=body):
                self.assertFalse(mod.is_borderline_review_body(body))

    def test_strict_domain_scoping_pending_balance_single_domain_hold_and_task_fix_isolation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("_spq_dom", ROOT / ".github" / "scripts" / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)
        orig_cfg = mod.load_reviewer_config
        try:
            mod.load_reviewer_config = lambda: {
                "categories": {
                    "task-fix": ["bijiaxihh"],
                    "new-task": ["global1", "global2"],
                },
                "max_workload": {"haideraltahan": 12},
                "domains": {
                    "phys": ["lijm48", "tongxuluo"],
                    "med": ["WangRongsheng"],
                    "bio": ["hxwxss", "haideraltahan"],
                },
            }
            # 1. Domain pair balances 1st review by live pending load (NOT historical cumulative load).
            pick1 = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=500,
                count=1,
                category="new-task",
                workloads={"lijm48": 60, "tongxuluo": 5},
                pending_workloads={"lijm48": 8, "tongxuluo": 15},
            )
            self.assertEqual(pick1, ["lijm48"])

            # 2. After 1st domain reviewer approves, 2nd slot picks the other domain reviewer strictly.
            pick2 = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=500,
                count=1,
                exclude={"lijm48"},
                category="new-task",
                workloads={"lijm48": 60, "tongxuluo": 5},
                pending_workloads={"lijm48": 8, "tongxuluo": 15},
            )
            self.assertEqual(pick2, ["tongxuluo"])

            # 3. Single-reviewer domain (`med`): after WangRongsheng approves, does NOT spill into global pool.
            pick_med2 = mod.pick_reviewers(
                "med-demo-001",
                pr_author="someone",
                pr_number=501,
                count=1,
                exclude={"WangRongsheng"},
                category="new-task",
                workloads={"WangRongsheng": 100, "global1": 0, "global2": 0},
                pending_workloads={"WangRongsheng": 10, "global1": 0, "global2": 0},
            )
            self.assertEqual(pick_med2, [])

            # 4. Capped domain reviewer (`haideraltahan` at 12): `bio` after hxwxss approves holds without global spill.
            pick_bio2 = mod.pick_reviewers(
                "bio-demo-001",
                pr_author="someone",
                pr_number=502,
                count=1,
                exclude={"hxwxss"},
                category="new-task",
                workloads={"hxwxss": 50, "haideraltahan": 12, "global1": 0},
                pending_workloads={"hxwxss": 10, "haideraltahan": 12, "global1": 0},
            )
            self.assertEqual(pick_bio2, [])

            # 5. `task-fix` ignores `[domains]` completely and routes exclusively to `categories.task-fix`.
            pick_fix = mod.pick_reviewers(
                "phys-demo-001",
                pr_author="someone",
                pr_number=503,
                count=1,
                category="task-fix",
                workloads={"bijiaxihh": 5, "lijm48": 0, "tongxuluo": 0},
                pending_workloads={"bijiaxihh": 5, "lijm48": 0, "tongxuluo": 0},
            )
            self.assertEqual(pick_fix, ["bijiaxihh"])

            # 6. Unknown future domain prefix falls back to `categories.new-task`.
            pick_unknown = mod.pick_reviewers(
                "astro-demo-001",
                pr_author="someone",
                pr_number=504,
                count=1,
                category="new-task",
                workloads={"global1": 10, "global2": 2},
                pending_workloads={"global1": 10, "global2": 2},
            )
            self.assertEqual(pick_unknown, ["global2"])

            # 7. Dedicated `[domain_second_reviewers]` (e.g. `med`): 1st review goes to WangRongsheng;
            #    2nd review (approval_count=1) balances across YihDu / bijiaxihh / rosierao by live pending load.
            mod.load_reviewer_config = lambda: {
                "categories": {"new-task": ["global1"]},
                "domains": {"med": ["WangRongsheng"]},
                "domain_second_reviewers": {"med": ["YihDu", "bijiaxihh", "rosierao"]},
            }
            pick_med1 = mod.pick_reviewers(
                "med-demo-002",
                pr_author="someone",
                pr_number=505,
                count=1,
                category="new-task",
                pending_workloads={"wangrongsheng": 15, "yihdu": 2, "bijiaxihh": 1, "rosierao": 3},
                approval_count=0,
            )
            self.assertEqual(pick_med1, ["WangRongsheng"])

            pick_med2 = mod.pick_reviewers(
                "med-demo-002",
                pr_author="someone",
                pr_number=505,
                count=1,
                exclude={"WangRongsheng"},
                category="new-task",
                pending_workloads={"wangrongsheng": 15, "yihdu": 6, "bijiaxihh": 3, "rosierao": 8},
                approval_count=1,
            )
            self.assertEqual(pick_med2, ["bijiaxihh"])
        finally:
            mod.load_reviewer_config = orig_cfg

    def test_single_domain_med_holds_at_1_of_2_without_spilling_to_global_pool(self):
        toml_med = (
            'reviewers_per_pr = 2\n'
            'initial_reviewers_per_pr = 1\n'
            'required_approvals = 2\n'
            'auto_assign_categories = ["task-fix", "new-task"]\n'
            '[categories]\n'
            'new-task = ["global1", "global2"]\n'
            '[domains]\n'
            'med = ["WangRongsheng"]\n'
        )
        med_files = ({"filename": "tasks/med-fixture-001/task.toml", "status": "added"},)
        m = self.execute(
            event="review_bridge",
            queue=["waiting-on-reviewer"],
            runs=[ci()],
            files=med_files,
            reviews=[review("APPROVED", user="WangRongsheng", body="[Strong Accept]")],
            reviewers_toml=toml_med,
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertFalse(any("--remove-label" in e and "waiting-on-reviewer" in e for e in edits))
        self.assertFalse(any(x["args"][0] == "api" and x["args"][1].endswith("/requested_reviewers") for x in m))
        card = [x["payload"]["body"] for x in m if x.get("payload") and "body" in x["payload"]][-1]
        self.assertIn("| **Queue State** | `waiting-on-reviewer` |", card)
        self.assertIn("waiting for 2nd domain reviewer", card)
        self.assertIn("`med`", card)

    def test_manual_v02_candidate_on_ready_to_merge_new_task_clears_curator_assignee(self):
        toml_cur = (
            'reviewers_per_pr = 2\n'
            'required_approvals = 2\n'
            'default = ["rev1", "rev2"]\n'
            'merge_maintainers = ["YihDu", "tongxuluo"]\n'
            'new_task_curation_assignees = ["YihDu"]\n'
        )
        m = self.execute(
            event="pr_bridge",
            pr_action="edited",
            queue=["v0.2-candidate", "ready-to-merge"],
            assignees=("YihDu",),
            runs=[ci()],
            reviews=[review("APPROVED", user="rev1", body="[Strong Accept]"), review("APPROVED", user="rev2", body="[Accept]")],
            reviewers_toml=toml_cur,
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertTrue(any("--remove-label" in e and "ready-to-merge" in e for e in edits))
        self.assertTrue(any("--remove-assignee" in e and "YihDu" in e for e in edits))

        # Verify PR Event Bridge subscribes to `labeled`/`unlabeled` for manual label reconciliation.
        bridge = (ROOT / ".github/workflows/pr-sync-trigger.yml").read_text(encoding="utf-8")
        self.assertIn("labeled", bridge)
        self.assertIn("unlabeled", bridge)
        self.assertIn("v0.2-candidate", bridge)

    def test_review_requested_never_overrides_active_changes_requested(self):
        m = self.execute(
            event="pr_bridge",
            pr_action="review_requested",
            queue=["waiting-on-author"],
            runs=[ci()],
            reviews=[review("CHANGES_REQUESTED", user="rev1", body="[Needs Fix] Fix tolerance.")],
            reviewers_toml='default = ["rev1", "rev2"]\n',
        )
        edits = [x["args"] for x in m if x["args"][:2] == ["pr", "edit"]]
        self.assertFalse(any("--add-label" in e and "waiting-on-reviewer" in e for e in edits))

    def test_fetch_reviewer_workloads_fails_closed_on_closed_prs_error(self):
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("sync_pr_queue_wl_fail", Path(__file__).resolve().parent / "sync_pr_queue.py")
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        responses = iter([
            mock.Mock(returncode=0, stdout=json.dumps({
                "data": {"repository": {"openPrs": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": []}}}
            }), stderr=""),
            mock.Mock(returncode=1, stdout="", stderr="rate limit"),
        ])
        with mock.patch.object(mod.subprocess, "run", side_effect=lambda *a, **k: next(responses)):
            self.assertEqual(mod.fetch_reviewer_workloads("owner/repo", {"haideraltahan"}), {})


if __name__ == "__main__":
    unittest.main()
