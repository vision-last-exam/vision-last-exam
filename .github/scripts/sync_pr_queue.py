#!/usr/bin/env python3
"""Manage VLE PR queue labels, post-CI reviewer assignment, and sticky Task Overview card.

Modeled on Terminal-Bench / Terminal-Bench-Science workflows:
- Ensures the 6 canonical workflow/queue labels exist in the repository.
- Maintains a single idempotent sticky comment (<!-- vle-pr-status -->) summarizing
  the task metadata, asset footprint, CI verdict, and current queue state.
- On CI completion:
    * failure -> sets 'waiting-on-author' (never pings reviewers on broken PRs)
    * success -> tags 'new-task' (for new task PRs), sets 'waiting-on-reviewer'
                 (or 'ready-to-merge' if already approved), and assigns a domain
                 reviewer from .github/reviewers.toml if none is assigned yet.
- On human PR review submission:
    * changes_requested -> switches queue label to 'waiting-on-author'
    * approved -> switches queue label to 'ready-to-merge'
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import subprocess
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REVIEWERS_CONFIG = REPO_ROOT / ".github" / "reviewers.toml"
REGISTRY_PATH = REPO_ROOT / "registry.json"
STICKY_MARKER = "<!-- vle-pr-status -->"

CANONICAL_LABELS = {
    "new-task": ("0E8A16", "Community contribution adding a new Harbor task"),
    "task-fix": ("D93F0B", "Authorized repair on a frozen released task"),
    "infra": ("5319E7", "Repository infrastructure, CI, or documentation update"),
    "waiting-on-author": ("E99695", "CI failed or reviewer requested changes; action on PR author"),
    "waiting-on-reviewer": ("FBCA04", "Automated CI passed; ready for human reviewer"),
    "ready-to-merge": ("2CBE4E", "CI passed and reviewer approved; ready for squash merge"),
}

QUEUE_LABELS = ("waiting-on-author", "waiting-on-reviewer", "ready-to-merge")


def gh_api(endpoint: str, method: str = "GET", payload: dict | None = None) -> object:
    cmd = ["gh", "api", endpoint, "--method", method]
    if payload is not None:
        cmd.extend(["--input", "-"])
        proc = subprocess.run(
            cmd,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
        )
    else:
        proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
    out = proc.stdout.strip()
    return json.loads(out) if out else None


def ensure_labels_exist(repo: str, dry_run: bool = False) -> None:
    existing_raw = gh_api(f"repos/{repo}/labels?per_page=100")
    existing = {item["name"] for item in (existing_raw or [])}  # type: ignore[union-attr]
    for name, (color, desc) in CANONICAL_LABELS.items():
        if name in existing:
            continue
        print(f"Creating missing label '{name}' (#{color})...")
        if not dry_run:
            gh_api(
                f"repos/{repo}/labels",
                method="POST",
                payload={"name": name, "color": color, "description": desc},
            )


def load_frozen_ids() -> set[str]:
    if not REGISTRY_PATH.exists():
        return set()
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return set(data.get("releases", {}).get("v0.1", {}).get("tasks", {}).keys())


def pick_reviewer(task_id: str, pr_author: str, pr_number: int) -> str | None:
    if not REVIEWERS_CONFIG.is_file():
        return None
    cfg = tomllib.loads(REVIEWERS_CONFIG.read_text(encoding="utf-8"))
    prefix = task_id.split("-")[0]
    pool: list[str] = list(cfg.get("domains", {}).get(prefix) or cfg.get("default") or [])
    candidates = [u for u in pool if u and u.lower() != pr_author.lower()]
    if not candidates:
        candidates = [u for u in (cfg.get("default") or []) if u and u.lower() != pr_author.lower()]
    if not candidates:
        return None
    idx = int(hashlib.sha256(f"{prefix}:{pr_number}".encode()).hexdigest(), 16) % len(candidates)
    return candidates[idx]


def set_queue_state(
    repo: str,
    pr_number: int,
    current_labels: set[str],
    target_state: str,
    add_extra: list[str] | None = None,
    dry_run: bool = False,
) -> None:
    assert target_state in QUEUE_LABELS
    to_remove = [lbl for lbl in QUEUE_LABELS if lbl != target_state and lbl in current_labels]
    to_add = [target_state] if target_state not in current_labels else []
    for extra in add_extra or []:
        if extra not in current_labels and extra not in to_add:
            to_add.append(extra)

    for lbl in to_remove:
        print(f"PR #{pr_number}: removing label '{lbl}'")
        if not dry_run:
            subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--remove-label", lbl],
                check=False,
            )
    if to_add:
        print(f"PR #{pr_number}: adding label(s) {to_add}")
        if not dry_run:
            subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-label", ",".join(to_add)],
                check=False,
            )


def latest_human_review_state(repo: str, pr_number: int, pr_author: str) -> tuple[str | None, int]:
    reviews = gh_api(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100") or []
    latest_by_user: dict[str, str] = {}
    for r in reviews:  # type: ignore[union-attr]
        user = (r.get("user") or {}).get("login") or ""
        utype = (r.get("user") or {}).get("type") or ""
        state = r.get("state") or ""
        if not user or user.lower() == pr_author.lower() or utype == "Bot" or user.endswith("[bot]"):
            continue
        if state in {"APPROVED", "CHANGES_REQUESTED"}:
            latest_by_user[user] = state
    if not latest_by_user:
        return None, 0
    if "CHANGES_REQUESTED" in latest_by_user.values():
        return "CHANGES_REQUESTED", len(latest_by_user)
    if "APPROVED" in latest_by_user.values():
        return "APPROVED", len(latest_by_user)
    return None, len(latest_by_user)


def fetch_remote_task_toml(repo: str, head_sha: str, task_id: str) -> dict | None:
    try:
        obj = gh_api(f"repos/{repo}/contents/tasks/{task_id}/task.toml?ref={head_sha}")
        if isinstance(obj, dict) and obj.get("content"):
            raw = base64.b64decode(obj["content"]).decode("utf-8", errors="replace")
            return tomllib.loads(raw)
    except Exception:
        return None
    return None


def upsert_sticky_overview(
    repo: str,
    pr_number: int,
    head_sha: str,
    touched_tasks: list[str],
    ci_conclusion: str | None,
    ci_run_url: str,
    queue_state: str,
    assigned_reviewer: str | None,
    dry_run: bool = False,
) -> None:
    short_sha = head_sha[:7]
    ci_badge = (
        f"✅ Passed ([run]({ci_run_url}))"
        if ci_conclusion == "success" and ci_run_url
        else (
            "✅ Passed"
            if ci_conclusion == "success"
            else (
                f"❌ Failed ([details]({ci_run_url}))"
                if ci_conclusion and ci_run_url
                else (f"❌ Failed ({ci_conclusion})" if ci_conclusion else "⏳ Pending")
            )
        )
    )

    lines = [
        STICKY_MARKER,
        "### VLE Task PR Overview",
        "",
        "| Field | Value |",
        "| :--- | :--- |",
        f"| **Commit** | `{short_sha}` |",
        f"| **Automated CI** | {ci_badge} |",
        f"| **Queue State** | `{queue_state}` |",
    ]
    if assigned_reviewer:
        lines.append(f"| **Reviewer** | @{assigned_reviewer} |")

    if len(touched_tasks) == 1:
        tid = touched_tasks[0]
        cfg = fetch_remote_task_toml(repo, head_sha, tid)
        lines.append(f"| **Task ID** | `{tid}` |")
        if cfg:
            meta = cfg.get("metadata", {})
            lines.append(f"| **Domain** | {meta.get('domain', '-')} |")
            lines.append(f"| **Capability** | {meta.get('capability', '-')} |")
            lines.append(f"| **Modality** | `{meta.get('modality', '-')}` (`face_policy={meta.get('face_policy', '-')}`) |")
            lines.append(
                f"| **Source & License** | `{meta.get('source_platform', '-')}` · `{meta.get('source_id', '-')}` · `{meta.get('source_license', '-')}` |"
            )
    else:
        lines.append(f"| **Touched Tasks ({len(touched_tasks)})** | `{', '.join(touched_tasks)}` ⚠️ (1 PR = 1 Task required) |")

    body = "\n".join(lines) + "\n"

    comments = gh_api(f"repos/{repo}/issues/{pr_number}/comments?per_page=100") or []
    existing_id = None
    for c in comments:  # type: ignore[union-attr]
        if STICKY_MARKER in (c.get("body") or ""):
            existing_id = c["id"]
            break

    if existing_id:
        print(f"PR #{pr_number}: updating sticky overview comment {existing_id}")
        if not dry_run:
            gh_api(f"repos/{repo}/issues/comments/{existing_id}", method="PATCH", payload={"body": body})
    else:
        print(f"PR #{pr_number}: posting sticky overview comment")
        if not dry_run:
            gh_api(f"repos/{repo}/issues/{pr_number}/comments", method="POST", payload={"body": body})


def handle_pr(
    repo: str,
    pr_number: int,
    event_kind: str,
    ci_conclusion: str | None = None,
    ci_run_url: str = "",
    review_state: str | None = None,
    dry_run: bool = False,
) -> None:
    pr = gh_api(f"repos/{repo}/pulls/{pr_number}")
    if not isinstance(pr, dict) or pr.get("state") != "open":
        print(f"PR #{pr_number} is not open; skipping.")
        return

    pr_author = (pr.get("user") or {}).get("login") or ""
    head_sha = (pr.get("head") or {}).get("sha") or ""
    current_labels = {lbl["name"] for lbl in (pr.get("labels") or [])}
    requested_reviewers = [u["login"] for u in (pr.get("requested_reviewers") or [])]

    files = gh_api(f"repos/{repo}/pulls/{pr_number}/files?per_page=100") or []
    touched_tasks = sorted(
        {
            f["filename"].split("/")[1]
            for f in files  # type: ignore[union-attr]
            if f["filename"].startswith("tasks/") and len(f["filename"].split("/")) >= 3
        }
    )
    if not touched_tasks and "infra" in current_labels:
        print(f"PR #{pr_number} is an infra/docs PR; skipping task queue routing.")
        return
    if not touched_tasks:
        print(f"PR #{pr_number} touches no task directories; skipping.")
        return

    frozen_ids = load_frozen_ids()
    is_new_task = all(tid not in frozen_ids for tid in touched_tasks) and ("task-fix" not in current_labels)
    extra_labels = ["new-task"] if is_new_task else []

    if event_kind == "ci_completed":
        if ci_conclusion != "success":
            set_queue_state(
                repo,
                pr_number,
                current_labels,
                target_state="waiting-on-author",
                add_extra=extra_labels,
                dry_run=dry_run,
            )
            upsert_sticky_overview(
                repo,
                pr_number,
                head_sha=head_sha,
                touched_tasks=touched_tasks,
                ci_conclusion=ci_conclusion,
                ci_run_url=ci_run_url,
                queue_state="waiting-on-author",
                assigned_reviewer=requested_reviewers[0] if requested_reviewers else None,
                dry_run=dry_run,
            )
            return

        verdict, review_count = latest_human_review_state(repo, pr_number, pr_author)
        target = "ready-to-merge" if verdict == "APPROVED" else "waiting-on-reviewer"
        set_queue_state(
            repo,
            pr_number,
            current_labels,
            target_state=target,
            add_extra=extra_labels,
            dry_run=dry_run,
        )

        chosen = requested_reviewers[0] if requested_reviewers else None
        if not requested_reviewers and review_count == 0 and len(touched_tasks) == 1:
            chosen = pick_reviewer(touched_tasks[0], pr_author=pr_author, pr_number=pr_number)
            if chosen:
                print(f"PR #{pr_number}: CI green -> requesting review from @{chosen}")
                if not dry_run:
                    subprocess.run(
                        ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-reviewer", chosen],
                        check=False,
                    )

        upsert_sticky_overview(
            repo,
            pr_number,
            head_sha=head_sha,
            touched_tasks=touched_tasks,
            ci_conclusion=ci_conclusion,
            ci_run_url=ci_run_url,
            queue_state=target,
            assigned_reviewer=chosen,
            dry_run=dry_run,
        )

    elif event_kind == "review_submitted":
        norm = (review_state or "").upper()
        if norm == "CHANGES_REQUESTED":
            set_queue_state(repo, pr_number, current_labels, target_state="waiting-on-author", dry_run=dry_run)
        elif norm == "APPROVED":
            verdict, _ = latest_human_review_state(repo, pr_number, pr_author)
            if verdict == "APPROVED":
                set_queue_state(repo, pr_number, current_labels, target_state="ready-to-merge", dry_run=dry_run)

    elif event_kind == "review_requested":
        set_queue_state(repo, pr_number, current_labels, target_state="waiting-on-reviewer", dry_run=dry_run)


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync VLE PR queue labels and reviewer assignment.")
    ap.add_argument("--repo", required=True, help="owner/repo")
    ap.add_argument("--pr", type=int, required=True, help="Pull request number")
    ap.add_argument(
        "--event",
        choices=["ci_completed", "review_submitted", "review_requested"],
        required=True,
    )
    ap.add_argument("--ci-conclusion", default="", help="Workflow run conclusion (success/failure)")
    ap.add_argument("--ci-run-url", default="", help="URL of the completed CI workflow run")
    ap.add_argument("--review-state", default="", help="Review state (approved/changes_requested)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    ensure_labels_exist(args.repo, dry_run=args.dry_run)
    handle_pr(
        repo=args.repo,
        pr_number=args.pr,
        event_kind=args.event,
        ci_conclusion=args.ci_conclusion,
        ci_run_url=args.ci_run_url,
        review_state=args.review_state,
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
