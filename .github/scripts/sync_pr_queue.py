#!/usr/bin/env python3
"""Manage VLE PR queue labels, post-CI reviewer assignment, and sticky Task Overview card.

Modeled on Terminal-Bench / Terminal-Bench-Science workflows:
- Ensures the 6 canonical workflow/queue labels exist in the repository.
- Auto-classifies category labels ('new-task', 'task-fix', 'infra') from the PR diff.
- Clears stale queue labels when a PR is converted back to draft.
- Maintains a single idempotent bot-owned sticky comment (<!-- vle-pr-status -->).
- Counts approvals ONLY from configured reviewers (.github/reviewers.toml) or
  repository collaborators (OWNER / MEMBER / COLLABORATOR) on the current head SHA.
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
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REVIEWERS_CONFIG = REPO_ROOT / ".github" / "reviewers.toml"
REGISTRY_PATH = REPO_ROOT / "registry.json"
STICKY_MARKER = "<!-- vle-pr-status -->"

CANONICAL_LABELS = {
    "new-task": ("0E8A16", "Community contribution adding a new Harbor task"),
    "task-fix": ("D93F0B", "Repair on an existing released task"),
    "infra": ("5319E7", "Repository infrastructure, CI, or documentation update"),
    "waiting-on-author": ("E99695", "CI failed or reviewer requested changes; action on PR author"),
    "waiting-on-reviewer": ("FBCA04", "Automated CI passed; ready for human reviewers"),
    "ready-to-merge": ("2CBE4E", "CI passed and required reviewers approved; ready for squash merge"),
}

QUEUE_LABELS = ("waiting-on-author", "waiting-on-reviewer", "ready-to-merge")
CATEGORY_LABELS = ("new-task", "task-fix", "infra")
ELIGIBLE_ASSOCIATIONS = {"OWNER", "MEMBER", "COLLABORATOR"}


def gh_api(endpoint: str, method: str = "GET", payload: dict | None = None, paginate: bool = False) -> object:
    cmd = ["gh", "api", endpoint, "--method", method]
    if paginate:
        cmd.extend(["--paginate", "--slurp"])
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
    if not out:
        return None
    data = json.loads(out)
    if paginate and isinstance(data, list) and all(isinstance(page, list) for page in data):
        return [item for page in data for item in page]
    return data


def ensure_labels_exist(repo: str, dry_run: bool = False) -> None:
    existing_raw = gh_api(f"repos/{repo}/labels?per_page=100", paginate=True)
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


def load_reviewer_config() -> dict:
    if not REVIEWERS_CONFIG.is_file():
        return {}
    return tomllib.loads(REVIEWERS_CONFIG.read_text(encoding="utf-8"))


def configured_reviewer_logins() -> set[str]:
    cfg = load_reviewer_config()
    handles: set[str] = set()
    for u in cfg.get("default") or []:
        if str(u).strip():
            handles.add(str(u).strip().lower())
    for pool in (cfg.get("domains") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    return handles


def reviewer_policy() -> tuple[int, int]:
    cfg = load_reviewer_config()
    per_pr = max(1, int(cfg.get("reviewers_per_pr", 1)))
    req_approvals = max(1, int(cfg.get("required_approvals", 1)))
    return per_pr, req_approvals


def auto_assign_categories() -> set[str]:
    cfg = load_reviewer_config()
    raw = cfg.get("auto_assign_categories")
    if raw is None:
        return {"new-task", "task-fix"}
    return {str(x).strip().lower() for x in raw if str(x).strip()}


def merge_maintainers() -> list[str]:
    cfg = load_reviewer_config()
    out: list[str] = []
    seen: set[str] = set()
    for u in cfg.get("merge_maintainers") or []:
        s = str(u).strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def request_single_reviewer(repo: str, pr_number: int, rev: str, dry_run: bool = False) -> bool:
    """Request one reviewer via REST API and verify GitHub actually added them."""
    if dry_run:
        return True
    try:
        resp = gh_api(
            f"repos/{repo}/pulls/{pr_number}/requested_reviewers",
            method="POST",
            payload={"reviewers": [rev]},
        )
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or exc.stdout or "").strip()
        print(f"::warning::Failed to request review from @{rev} on PR #{pr_number}: {detail}")
        return False
    requested = {
        str((u or {}).get("login") or "").lower()
        for u in ((resp or {}).get("requested_reviewers") or [])
        if isinstance(u, dict)
    }
    if rev.lower() not in requested:
        print(
            f"::warning::GitHub did not add @{rev} to requested_reviewers on PR #{pr_number} "
            "(likely pending collaborator invite / read-only permission); falling back."
        )
        return False
    return True


def sync_merge_assignees(
    repo: str,
    pr_number: int,
    pr_author: str,
    current_assignees: set[str],
    target_state: str | None,
    dry_run: bool = False,
) -> None:
    """Assign merge maintainers when ready-to-merge (sends GitHub email), and unassign otherwise."""
    maintainers = [m for m in merge_maintainers() if m.lower() != pr_author.lower()]
    if not maintainers:
        return
    cur_low = {a.lower(): a for a in current_assignees}
    if target_state == "ready-to-merge":
        for m in maintainers:
            if m.lower() in cur_low:
                continue
            print(f"PR #{pr_number}: ready-to-merge -> assigning merge maintainer @{m}")
            if not dry_run:
                proc = subprocess.run(
                    ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-assignee", m],
                    text=True,
                    capture_output=True,
                )
                if proc.returncode != 0:
                    print(f"::warning::Failed to assign @{m} on PR #{pr_number}: {proc.stderr.strip()}")
    else:
        for m in maintainers:
            actual = cur_low.get(m.lower())
            if not actual:
                continue
            print(f"PR #{pr_number}: no longer ready-to-merge -> unassigning merge maintainer @{actual}")
            if not dry_run:
                proc = subprocess.run(
                    ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--remove-assignee", actual],
                    text=True,
                    capture_output=True,
                )
                if proc.returncode != 0:
                    print(f"::warning::Failed to unassign @{actual} on PR #{pr_number}: {proc.stderr.strip()}")


def pick_reviewers(
    task_id: str,
    pr_author: str,
    pr_number: int,
    count: int | None = 1,
    exclude: set[str] | None = None,
) -> list[str]:
    if count is not None and count <= 0:
        return []
    cfg = load_reviewer_config()
    if not cfg:
        return []
    prefix = task_id.split("-")[0]
    raw_pool: list[str] = list(cfg.get("domains", {}).get(prefix) or []) + list(cfg.get("default") or [])
    excluded = {pr_author.lower()} | {u.lower() for u in (exclude or set())}
    candidates: list[str] = []
    seen: set[str] = set()
    for u in raw_pool:
        low = str(u).strip().lower()
        if not low or low in excluded or low in seen:
            continue
        seen.add(low)
        candidates.append(str(u).strip())
    if not candidates:
        return []
    start = int(hashlib.sha256(f"{prefix}:{pr_number}".encode()).hexdigest(), 16) % len(candidates)
    take = len(candidates) if count is None else min(count, len(candidates))
    return [candidates[(start + offset) % len(candidates)] for offset in range(take)]


def set_queue_state(
    repo: str,
    pr_number: int,
    current_labels: set[str],
    target_state: str | None,
    add_extra: list[str] | None = None,
    remove_extra: list[str] | None = None,
    dry_run: bool = False,
) -> None:
    assert target_state is None or target_state in QUEUE_LABELS
    to_remove = [lbl for lbl in QUEUE_LABELS if lbl != target_state and lbl in current_labels]
    for extra_rm in remove_extra or []:
        if extra_rm in current_labels and extra_rm not in to_remove:
            to_remove.append(extra_rm)
    to_add = [target_state] if target_state is not None and target_state not in current_labels else []
    for extra in add_extra or []:
        if extra not in current_labels and extra not in to_add:
            to_add.append(extra)

    for lbl in to_remove:
        print(f"PR #{pr_number}: removing label '{lbl}'")
        if not dry_run:
            proc = subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--remove-label", lbl],
                text=True,
                capture_output=True,
            )
            if proc.returncode != 0:
                print(f"::warning::Failed to remove label '{lbl}' on PR #{pr_number}: {proc.stderr.strip()}")
    if to_add:
        print(f"PR #{pr_number}: adding label(s) {to_add}")
        if not dry_run:
            proc = subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-label", ",".join(to_add)],
                text=True,
                capture_output=True,
            )
            if proc.returncode != 0:
                print(f"::warning::Failed to add label(s) {to_add} on PR #{pr_number}: {proc.stderr.strip()}")


def unique_open_pr(repo: str, sha: str, head_repo: str, head_ref: str) -> int | None:
    """Find a unique open PR for a fork CI run without a PR association."""
    if not sha or not head_repo or not head_ref or "/" not in head_repo:
        return None
    owner = head_repo.split("/", 1)[0]
    head_query = quote(f"{owner}:{head_ref}", safe="")
    prs = gh_api(f"repos/{repo}/pulls?state=open&head={head_query}&per_page=100", paginate=True) or []
    if not isinstance(prs, list):
        return None
    matches = [
        p["number"] for p in prs
        if p.get("state") == "open"
        and (p.get("head") or {}).get("sha") == sha
        and ((p.get("head") or {}).get("repo") or {}).get("full_name") == head_repo
        and (p.get("head") or {}).get("ref") == head_ref
    ]
    return matches[0] if len(matches) == 1 else None


def latest_pr_ci(repo: str, pr: dict) -> tuple[str | None, str]:
    """Return the newest PR CI for this head, never a push or manual run."""
    head = pr.get("head") or {}
    sha = head.get("sha")
    head_repo = (head.get("repo") or {}).get("full_name")
    head_ref = head.get("ref")
    if not sha or not head_repo or not head_ref:
        return None, ""
    response = gh_api(
        f"repos/{repo}/actions/workflows/ci.yml/runs?event=pull_request&head_sha={sha}&per_page=100"
    )
    runs = (response or {}).get("workflow_runs", [])
    unique = None
    if any(not run.get("pull_requests") for run in runs):
        unique = unique_open_pr(repo, sha, head_repo, head_ref)
    matches = [
        run for run in runs
        if run.get("event") == "pull_request"
        and (run.get("path") or "").split("@", 1)[0] == ".github/workflows/ci.yml"
        and run.get("head_sha") == sha
        and (run.get("head_repository") or {}).get("full_name") == head_repo
        and run.get("head_branch") == head_ref
        and (
            (not run.get("pull_requests") and unique == pr["number"])
            or any(p.get("number") == pr["number"] for p in (run.get("pull_requests") or []))
        )
    ]
    if not matches:
        return None, ""
    latest = max(matches, key=lambda run: (run.get("created_at", ""), run["id"]))
    url = latest.get("html_url") or ""
    conclusion = latest.get("conclusion") if latest.get("status") == "completed" else None
    if conclusion not in {"success", "failure", "timed_out"}:
        conclusion = None
    return conclusion, url


def latest_human_review_state(
    repo: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    required_approvals: int = 1,
    eligible_roster: set[str] | None = None,
) -> tuple[str | None, int, list[str], list[str]]:
    reviews = gh_api(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100", paginate=True) or []
    roster = eligible_roster if eligible_roster is not None else configured_reviewer_logins()
    latest_by_user: dict[str, tuple[str, str]] = {}
    for r in reviews:  # type: ignore[union-attr]
        user = (r.get("user") or {}).get("login") or ""
        utype = (r.get("user") or {}).get("type") or ""
        state = r.get("state") or ""
        assoc = str(r.get("author_association") or "").upper()
        if not user or user.lower() == pr_author.lower() or utype == "Bot" or user.endswith("[bot]"):
            continue
        low = user.lower()
        # Only count configured reviewers or repository collaborators/owners/members
        if low not in roster and assoc not in ELIGIBLE_ASSOCIATIONS:
            continue
        if state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            if state == "DISMISSED" or r.get("commit_id") != head_sha:
                latest_by_user.pop(low, None)
            else:
                latest_by_user[low] = (user, state)
    approvers = [u for u, st in latest_by_user.values() if st == "APPROVED"]
    decisive_users = [u for u, _ in latest_by_user.values()]
    if any(st == "CHANGES_REQUESTED" for _, st in latest_by_user.values()):
        return "CHANGES_REQUESTED", len(approvers), approvers, decisive_users
    if len(approvers) >= required_approvals:
        return "APPROVED", len(approvers), approvers, decisive_users
    return None, len(approvers), approvers, decisive_users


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
    category_label: str | None,
    ci_conclusion: str | None,
    ci_run_url: str,
    queue_state: str,
    assigned_reviewers: list[str],
    approval_count: int = 0,
    required_approvals: int = 1,
    capacity_warning: str = "",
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
    if assigned_reviewers:
        label_title = "Reviewer" if len(assigned_reviewers) == 1 else "Reviewers"
        lines.append(f"| **{label_title}** | {', '.join(f'@{u}' for u in assigned_reviewers)} |")
    if required_approvals > 1:
        lines.append(f"| **Approvals** | `{approval_count} / {required_approvals}` |")
    if capacity_warning:
        lines.append(f"| **Routing Notice** | {capacity_warning} |")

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
    elif category_label == "task-fix":
        lines.append(f"| **Touched Tasks ({len(touched_tasks)})** | `{', '.join(touched_tasks)}` (`task-fix` batch) |")
    else:
        lines.append(f"| **Touched Tasks ({len(touched_tasks)})** | `{', '.join(touched_tasks)}` ⚠️ (1 PR = 1 Task required) |")

    if category_label == "task-fix":
        lines.append("| **Merge Target** | `main` (`v0.1.x` frozen-baseline repair) |")
    elif category_label == "new-task":
        lines.append("| **Merge Target** | `v0.2` (switch PR base to `v0.2` before merge) |")

    lines.extend(
        [
            "",
            f"> **Reviewers:** Criteria in [`docs/TASK_DESIGN.md`](https://github.com/{repo}/blob/main/docs/TASK_DESIGN.md) "
            f"([中文](https://github.com/{repo}/blob/main/docs/TASK_DESIGN_zh.md)) · "
            f"Local agent skill: [`.agents/skills/vle-review-pr/SKILL.md`](https://github.com/{repo}/blob/main/.agents/skills/vle-review-pr/SKILL.md)",
        ]
    )

    body = "\n".join(lines) + "\n"

    comments = gh_api(f"repos/{repo}/issues/{pr_number}/comments?per_page=100", paginate=True) or []
    existing_id = None
    for c in comments:  # type: ignore[union-attr]
        cuser = c.get("user") or {}
        clogin = (cuser.get("login") or "").lower()
        ctype = cuser.get("type") or ""
        is_bot_owner = (clogin == "github-actions[bot]") or (ctype == "Bot") or (not clogin)
        if is_bot_owner and STICKY_MARKER in (c.get("body") or ""):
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
    ci_head_sha: str = "",
    dry_run: bool = False,
) -> None:
    pr = gh_api(f"repos/{repo}/pulls/{pr_number}")
    if not isinstance(pr, dict) or pr.get("state") != "open":
        print(f"PR #{pr_number} is not open; skipping.")
        return

    current_labels = {lbl["name"] for lbl in (pr.get("labels") or [])}
    pr_author = (pr.get("user") or {}).get("login") or ""
    if pr.get("draft"):
        draft_assignees = {u["login"] for u in (pr.get("assignees") or []) if u.get("login")}
        sync_merge_assignees(repo, pr_number, pr_author, draft_assignees, target_state=None, dry_run=dry_run)
        if any(lbl in current_labels for lbl in QUEUE_LABELS):
            print(f"PR #{pr_number} is a draft; clearing stale queue labels.")
            set_queue_state(repo, pr_number, current_labels, target_state=None, dry_run=dry_run)
        else:
            print(f"PR #{pr_number} is a draft; skipping queue routing until marked ready.")
        return

    if "design-todo" in current_labels:
        hold_assignees = {u["login"] for u in (pr.get("assignees") or []) if u.get("login")}
        sync_merge_assignees(repo, pr_number, pr_author, hold_assignees, target_state=None, dry_run=dry_run)
        if any(lbl in current_labels for lbl in QUEUE_LABELS):
            print(f"PR #{pr_number} is held under design-todo; clearing stale queue labels.")
            set_queue_state(repo, pr_number, current_labels, target_state=None, dry_run=dry_run)
        else:
            print(f"PR #{pr_number} is held under design-todo; skipping reviewer routing.")
        return

    head_sha = (pr.get("head") or {}).get("sha") or ""
    if event_kind == "ci_completed" and ci_head_sha and ci_head_sha != head_sha:
        print(f"PR #{pr_number}: stale CI event for {ci_head_sha[:7]}; current head is {head_sha[:7]}, skipping.")
        return

    files = gh_api(f"repos/{repo}/pulls/{pr_number}/files?per_page=100", paginate=True) or []
    filenames = [f["filename"] for f in files]  # type: ignore[union-attr]
    touched_tasks = sorted(
        {
            fn.split("/")[1]
            for fn in filenames
            if fn.startswith("tasks/") and len(fn.split("/")) >= 3
        }
    )
    outside_task_files = [fn for fn in filenames if not (fn.startswith("tasks/") and len(fn.split("/")) >= 3)]

    if not touched_tasks:
        if filenames:
            current = gh_api(f"repos/{repo}/pulls/{pr_number}")
            if isinstance(current, dict) and current.get("state") == "open" and (current.get("head") or {}).get("sha") == head_sha:
                cur_lbls = {lbl["name"] for lbl in (current.get("labels") or [])}
                set_queue_state(
                    repo,
                    pr_number,
                    cur_lbls,
                    target_state=None,
                    add_extra=["infra"],
                    remove_extra=["new-task", "task-fix"],
                    dry_run=dry_run,
                )
        print(f"PR #{pr_number} is an infra/docs PR; skipping task queue routing.")
        return

    frozen_ids = load_frozen_ids()
    all_frozen = bool(frozen_ids) and all(tid in frozen_ids for tid in touched_tasks) and not outside_task_files
    none_frozen = all(tid not in frozen_ids for tid in touched_tasks) and not outside_task_files

    if all_frozen:
        category_label: str | None = "task-fix"
        remove_cat = ["new-task", "infra"]
    elif none_frozen:
        category_label = "new-task"
        remove_cat = ["task-fix", "infra"]
    else:
        category_label = None
        remove_cat = []
    extra_labels = [category_label] if category_label else []

    reviewers_per_pr, required_approvals = reviewer_policy()
    roster = configured_reviewer_logins()

    ci_conclusion, ci_run_url = latest_pr_ci(repo, pr)
    verdict, approval_count, approvers, decisive_users = latest_human_review_state(
        repo,
        pr_number,
        pr_author,
        head_sha,
        required_approvals=required_approvals,
        eligible_roster=roster,
    )
    if ci_conclusion is None:
        target = "waiting-on-author" if verdict == "CHANGES_REQUESTED" else None
    elif ci_conclusion != "success":
        target = "waiting-on-author"
    else:
        if event_kind == "review_requested" and verdict != "APPROVED":
            target = "waiting-on-reviewer"
        elif verdict == "APPROVED":
            # Keep qualified borderline new-task PRs out of ready-to-merge for comparative v0.2 curation.
            target = None if "v0.2-borderline" in current_labels else "ready-to-merge"
        elif verdict == "CHANGES_REQUESTED":
            target = "waiting-on-author"
        else:
            target = "waiting-on-reviewer"

    # Re-read PR right before mutating to guard against head advancement or draft toggle.
    current = gh_api(f"repos/{repo}/pulls/{pr_number}")
    if (
        not isinstance(current, dict)
        or current.get("state") != "open"
        or current.get("draft")
        or (current.get("head") or {}).get("sha") != head_sha
    ):
        print(f"PR #{pr_number}: state/head changed during reconciliation; skipping.")
        return

    current_labels = {lbl["name"] for lbl in (current.get("labels") or [])}
    current_assignees = {u["login"] for u in (current.get("assignees") or []) if u.get("login")}
    requested_reviewers = [u["login"] for u in (current.get("requested_reviewers") or [])]

    set_queue_state(
        repo,
        pr_number,
        current_labels,
        target_state=target,
        add_extra=extra_labels,
        remove_extra=remove_cat,
        dry_run=dry_run,
    )
    sync_merge_assignees(
        repo,
        pr_number,
        pr_author=pr_author,
        current_assignees=current_assignees,
        target_state=target,
        dry_run=dry_run,
    )

    is_assignable_scope = (len(touched_tasks) == 1) or (category_label == "task-fix")
    auto_assign_enabled = (category_label is not None) and (category_label in auto_assign_categories())
    engaged_low = {u.lower() for u in requested_reviewers} | {u.lower() for u in decisive_users}
    needed_slots = max(0, reviewers_per_pr - len(engaged_low))
    newly_requested: list[str] = []
    capacity_warning = ""

    if (
        ci_conclusion == "success"
        and target == "waiting-on-reviewer"
        and is_assignable_scope
        and auto_assign_enabled
        and needed_slots > 0
    ):
        candidates = pick_reviewers(
            touched_tasks[0],
            pr_author=pr_author,
            pr_number=pr_number,
            count=None,
            exclude=engaged_low,
        )
        for rev in candidates:
            if len(newly_requested) >= needed_slots:
                break
            print(f"PR #{pr_number}: CI green -> requesting review from @{rev}")
            if request_single_reviewer(repo, pr_number, rev, dry_run=dry_run):
                newly_requested.append(rev)
        if len(engaged_low) + len(newly_requested) < reviewers_per_pr:
            capacity_warning = (
                f"Only {len(engaged_low) + len(newly_requested)}/{reviewers_per_pr} eligible reviewers assigned "
                "(check `.github/reviewers.toml` & repo collaborator access)"
            )
            print(f"::warning::PR #{pr_number}: {capacity_warning}")

    display_reviewers: list[str] = []
    seen_disp: set[str] = set()
    for u in [*requested_reviewers, *newly_requested, *approvers]:
        if u.lower() not in seen_disp:
            seen_disp.add(u.lower())
            display_reviewers.append(u)

    upsert_sticky_overview(
        repo,
        pr_number,
        head_sha=head_sha,
        touched_tasks=touched_tasks,
        category_label=category_label,
        ci_conclusion=ci_conclusion,
        ci_run_url=ci_run_url,
        queue_state=(
            target
            or (
                "v0.2-borderline"
                if (verdict == "APPROVED" and "v0.2-borderline" in current_labels)
                else "pending-ci"
            )
        ),
        assigned_reviewers=display_reviewers,
        approval_count=approval_count,
        required_approvals=required_approvals,
        capacity_warning=capacity_warning,
        dry_run=dry_run,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync VLE PR queue labels and reviewer assignment.")
    ap.add_argument("--repo", required=True, help="owner/repo")
    ap.add_argument("--pr", type=int, help="Pull request number (omit for unique fork CI lookup)")
    ap.add_argument(
        "--event",
        choices=["ci_completed", "review_submitted", "review_requested", "reconcile"],
        required=True,
    )
    ap.add_argument("--ci-head-sha", default="", help="Head SHA from the triggering PR CI run")
    ap.add_argument("--ci-head-repo", default="", help="Head repository from the triggering PR CI run")
    ap.add_argument("--ci-head-ref", default="", help="Head branch from the triggering PR CI run")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.pr is None:
        if args.event != "ci_completed" or not (args.ci_head_sha and args.ci_head_repo and args.ci_head_ref):
            ap.error("--pr is required except for a CI lookup with exact head SHA/repo/ref")
        args.pr = unique_open_pr(args.repo, args.ci_head_sha, args.ci_head_repo, args.ci_head_ref)
        if args.pr is None:
            print("No unique open PR associated with this CI head; nothing to route.")
            return 0

    ensure_labels_exist(args.repo, dry_run=args.dry_run)
    handle_pr(
        repo=args.repo,
        pr_number=args.pr,
        event_kind=args.event,
        ci_head_sha=args.ci_head_sha,
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
