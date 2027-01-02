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
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
REVIEWERS_CONFIG = REPO_ROOT / ".github" / "reviewers.toml"
REGISTRY_PATH = REPO_ROOT / "registry.json"
STICKY_MARKER = "<!-- vle-pr-status -->"
AI_BOUNCE_MARKER_PREFIX = "<!-- vle-ai-prescreen-v1-bounce:"
HUMAN_REJECT_MARKER_PREFIX = "<!-- vle-human-reject-autoclose:"
AI_SKIP_LABEL = "skip-ai-prescreen"

_NON_REJECT_VERDICT_TAG_RE = re.compile(
    r"(?i)\[\s*(?:strong\s+accept|accept|borderline|needs?\s*fix|hold(?:\s+for\s+v0\.2)?)\s*\]"
)
_NON_REJECT_VERDICT_LINE_RE = re.compile(
    r"(?i)^\s*(?:[-+]\s+|#{1,6}\s+)*"
    r"(?:(?:(?:final|updated|revised|overall|current|new)\s+|mode\s*&\s*)?(?:verdict|decision|recommendation)\s*:\s*)?"
    r"\[\s*(?:strong\s+accept|accept|borderline|needs?\s*fix|hold(?:\s+for\s+v0\.2)?)\s*\]"
)
_EXPLICIT_REJECT_LINE_RE = re.compile(
    r"(?i)^\s*(?:[-+]\s+|#{1,6}\s+)*"
    r"(?:(?:mode\s*&\s*)?(?:verdict|decision|recommendation)\s*:\s*)?"
    r"\[\s*(?:strong\s+)?reject\s*\]"
    r"(?:\s|$|[:—–\-.,!(])"
)
_META_DISCUSSION_AFTER_REJECT_RE = re.compile(
    r"(?i)^\s*(?:[-+]\s+|#{1,6}\s+)*"
    r"(?:(?:mode\s*&\s*)?(?:verdict|decision|recommendation)\s*:\s*)?"
    r"\[\s*(?:strong\s+)?reject\s*\]\s+"
    r"(?:is|was|are|were|seems?|feels?|looks?|sounds?|would|could|might|may|should|must|can|cannot|can['’]t|doesn['’]t|does\s+not|isn['’]t|aren['’]t|won['’]t)\b"
)
_HEADER_OR_META_LINE_RE = re.compile(
    r"(?i)^\s*(?:#{1,6}\s+|(?:[-+]\s+)?(?:mode|task|pr|category|review)\s*:)"
)
_FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_BORDERLINE_TAG_RE = re.compile(r"(?i)\[\s*borderline(?:\s+accept)?\s*\]")
_LEADING_CLEAN_ACCEPT_LINE_RE = re.compile(
    r"(?i)^\s*(?:[-+]\s+|#{1,6}\s+)*"
    r"(?:(?:(?:final|updated|revised|overall|current|new)\s+|mode\s*&\s*)?(?:verdict|decision|recommendation)\s*:\s*)?"
    r"\[\s*(?:strong\s+accept|accept)\s*\]"
    r"(?:\s|$|[:—–\-.,!(])"
)
_LEADING_BORDERLINE_LINE_RE = re.compile(
    r"(?i)^\s*(?:[-+]\s+|#{1,6}\s+)*"
    r"(?:(?:(?:final|updated|revised|overall|current|new)\s+|mode\s*&\s*)?(?:verdict|decision|recommendation)\s*:\s*)?"
    r"\[\s*borderline(?:\s+accept)?\s*\]"
    r"(?:\s|$|[:—–\-.,!(])"
)
_META_DISCUSSION_AFTER_BORDERLINE_RE = re.compile(
    r"(?i)\[\s*borderline(?:\s+accept)?\s*\]\s+"
    r"(?:is|was|are|were|seems?|feels?|looks?|sounds?|isn['’]t|aren['’]t)\b"
)
STAGING_BRANCH = "v0.2-candidates"

CANONICAL_LABELS = {
    "new-task": ("0E8A16", "Community contribution adding a new Harbor task"),
    "task-fix": ("D93F0B", "Repair on an existing released task"),
    "infra": ("5319E7", "Repository infrastructure, CI, or documentation update"),
    "needs-arbitration": ("6436B8", "Current approvals and explicit rejections conflict. Maintainer decision needed."),
    "waiting-on-author": ("E99695", "CI failed or reviewer requested changes; action on PR author"),
    "waiting-on-reviewer": ("FBCA04", "Automated CI passed; ready for human reviewers"),
    "ready-to-merge": ("2CBE4E", "CI passed and required reviewers approved; ready for admin merge or v0.2-candidate curation"),
    "v0.2-candidate": ("1D76DB", "Passed review (borderline or admin-selected); held open in pre-release v0.2 evaluation pool"),
    "v0.2-borderline": ("D4C5F9", "Approved with borderline reservations; held in v0.2-candidate pool for full-eval selection"),
}

QUEUE_LABELS = ("needs-arbitration", "waiting-on-author", "waiting-on-reviewer", "ready-to-merge", "v0.2-candidate")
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


def new_task_ids(files: list[dict], frozen_ids: set[str]) -> set[str]:
    """Return tasks this PR creates, judged by an added tasks/<id>/task.toml.

    Tasks already merged into the PR base (for example `v0.2`) are not in the v0.1
    registry, so the registry alone cannot tell a repair from a new submission.
    """
    created: set[str] = set()
    for item in files:
        segs = str(item.get("filename") or "").split("/")
        if len(segs) == 3 and segs[0] == "tasks" and segs[2] == "task.toml" and segs[1] not in frozen_ids:
            if item.get("status", "added") in {"added", "renamed", "copied"}:
                created.add(segs[1])
    return created


class IncompleteDiff(ValueError):
    """No automated routing decision is safe for this file inventory."""


def complete_pr_files(repo: str, pr: dict, files: list[dict], request) -> list[dict]:
    """Recover a pure new directory beyond the PR files API's 3,000-file cap.

    A directory absent at the merge base accounts for the entire diff only if
    its full file count equals changed_files and it contains every observed add.
    Never synthesize patches for repairs, renames or a mixed change.
    """
    expected = pr.get("changed_files")
    paths = {f["filename"] for f in files}
    if len(files) == len(paths) and (expected == len(files) or (expected is None and len(files) < 3000)):
        return files
    error = IncompleteDiff(f"Incomplete PR diff ({len(paths)} unique files, expected {expected}). "
                           "Inspect the full diff before routing.")
    if (len(files) != 3000 or len(paths) != len(files) or not isinstance(expected, int)
            or expected <= len(files) or any(f.get("status") != "added" for f in files)):
        raise error
    parts = files[0]["filename"].split("/", 2)
    if len(parts) != 3 or parts[0] != "tasks" or not parts[1]:
        raise error
    task = parts[1]
    prefix = f"tasks/{task}/"
    if not all(path.startswith(prefix) for path in paths):
        raise error

    def tree(sha, recursive=False):
        suffix = "?recursive=1" if recursive else ""
        data = request(f"repos/{repo}/git/trees/{sha}{suffix}")
        if data.get("truncated") is not False or not isinstance(data.get("tree"), list):
            raise error
        return data["tree"]

    def directory(ref):
        tasks = next((e for e in tree(ref) if e["path"] == "tasks" and e["type"] == "tree"), None)
        if not tasks:
            raise error
        return next((e for e in tree(tasks["sha"]) if e["path"] == task), None)

    base, head = pr["base"]["sha"], pr["head"]["sha"]
    comparison = request(f"repos/{repo}/compare/{base}...{head}?per_page=1")
    if directory(comparison["merge_base_commit"]["sha"]) is not None:
        raise error
    added = directory(head)
    if not added or added["type"] != "tree":
        raise error
    entries = tree(added["sha"], recursive=True)
    if any(e["type"] not in {"blob", "tree"} for e in entries):
        raise error
    complete = {prefix + e["path"] for e in entries if e["type"] == "blob"}
    if len(complete) != expected or not paths <= complete or prefix + "task.toml" not in complete:
        raise error
    return [{"filename": path, "status": "added"} for path in sorted(complete)]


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
    for pool in (cfg.get("categories") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for pool in (cfg.get("domains") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    for pool in (cfg.get("domain_second_reviewers") or {}).values():
        for u in pool or []:
            if str(u).strip():
                handles.add(str(u).strip().lower())
    return handles


def reviewer_policy(category: str | None = None) -> tuple[int, int, int]:
    cfg = load_reviewer_config()
    cat_overrides = {}
    if category:
        raw_cp = cfg.get("category_policy") or {}
        if isinstance(raw_cp, dict) and isinstance(raw_cp.get(category), dict):
            cat_overrides = raw_cp[category]
    per_pr = max(1, int(cat_overrides.get("reviewers_per_pr", cfg.get("reviewers_per_pr", 1))))
    req_approvals = max(1, int(cat_overrides.get("required_approvals", cfg.get("required_approvals", 1))))
    raw_initial = cat_overrides.get("initial_reviewers_per_pr", cfg.get("initial_reviewers_per_pr"))
    initial_per_pr = per_pr if raw_initial is None else max(1, min(per_pr, int(raw_initial)))
    return per_pr, req_approvals, initial_per_pr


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


def new_task_curation_assignees() -> list[str]:
    """Return assignees notified when a `new-task` PR reaches 2/2 Strong Accept (`ready-to-merge`)."""
    cfg = load_reviewer_config()
    raw = cfg.get("new_task_curation_assignees")
    if raw is None:
        return merge_maintainers()
    out: list[str] = []
    seen: set[str] = set()
    for u in raw or []:
        s = str(u).strip()
        if s and s.lower() not in seen:
            seen.add(s.lower())
            out.append(s)
    return out


def domain_pool_for_task(task_id: str, category: str | None = None, cfg: dict | None = None) -> list[str]:
    """Return configured domain reviewers for a task prefix (disabled for `task-fix`)."""
    if category == "task-fix" or not task_id:
        return []
    data = load_reviewer_config() if cfg is None else cfg
    prefix = task_id.split("-")[0]
    raw = (data.get("domains") or {}).get(prefix) or []
    return [str(u).strip() for u in raw if str(u).strip()]


def domain_second_pool_for_task(task_id: str, category: str | None = None, cfg: dict | None = None) -> list[str]:
    """Return optional dedicated 2nd-review pool for a task prefix (disabled for `task-fix`)."""
    if category == "task-fix" or not task_id:
        return []
    data = load_reviewer_config() if cfg is None else cfg
    prefix = task_id.split("-")[0]
    raw = (data.get("domain_second_reviewers") or {}).get(prefix) or []
    return [str(u).strip() for u in raw if str(u).strip()]


def approval_roster_for_category(category: str | None, cfg: dict | None = None) -> tuple[set[str], bool]:
    """Return `(eligible_roster_low, strict_roster)` for review verdict eligibility.

    When `task-fix` has an explicit dedicated `[categories].task-fix` pool, restrict
    approval eligibility strictly to `[categories].task-fix` plus `merge_maintainers` so
    reviewers from unrelated `new-task` domain pools cannot inadvertently approve `task-fix`.
    """
    data = load_reviewer_config() if cfg is None else cfg
    if category == "task-fix":
        fix_pool = [str(u).strip().lower() for u in ((data.get("categories") or {}).get("task-fix") or []) if str(u).strip()]
        if fix_pool:
            maintainers_low = {str(u).strip().lower() for u in (data.get("merge_maintainers") or []) if str(u).strip()}
            return set(fix_pool) | maintainers_low, True
    return configured_reviewer_logins(), False


def reviewer_max_workloads(cfg: dict | None = None) -> dict[str, int]:
    """Return optional per-reviewer cumulative workload caps keyed by lowercase login."""
    data = load_reviewer_config() if cfg is None else cfg
    caps: dict[str, int] = {}
    raw_caps = data.get("max_workload") or {}
    if not isinstance(raw_caps, dict):
        return caps
    for login, raw_cap in raw_caps.items():
        key = str(login).strip().lower()
        if not key or isinstance(raw_cap, bool):
            continue
        try:
            caps[key] = max(0, int(raw_cap))
        except (TypeError, ValueError):
            continue
    return caps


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
    category_label: str | None = None,
    dry_run: bool = False,
) -> None:
    """Assign maintainers at merge or arbitration, and unassign otherwise.

    - `new-task` (2/2 Strong Accept -> `ready-to-merge`): assigns `new_task_curation_assignees`
      (defaults to `merge_maintainers` if unset), allowing the lead curator or any admin to
      merge or apply `v0.2-candidate`.
    - `task-fix` (1/1 -> `ready-to-merge`): assigns `merge_maintainers`.
    """
    all_managed: list[str] = []
    seen_all: set[str] = set()
    for u in [*merge_maintainers(), *new_task_curation_assignees()]:
        low = u.lower()
        if low != pr_author.lower() and low not in seen_all:
            seen_all.add(low)
            all_managed.append(u)
    if not all_managed:
        return

    desired_raw = new_task_curation_assignees() if category_label == "new-task" else merge_maintainers()
    if target_state == "needs-arbitration":
        desired_raw = merge_maintainers() or desired_raw
    if target_state not in {"ready-to-merge", "needs-arbitration"}:
        desired_raw = []
    desired = [m for m in desired_raw if m.lower() != pr_author.lower()]
    desired_low = {m.lower() for m in desired}
    cur_low = {a.lower(): a for a in current_assignees}

    for m in desired:
        if m.lower() in cur_low:
            continue
        print(f"PR #{pr_number}: {target_state} -> assigning maintainer @{m}")
        if not dry_run:
            proc = subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-assignee", m],
                text=True,
                capture_output=True,
            )
            if proc.returncode != 0:
                print(f"::warning::Failed to assign @{m} on PR #{pr_number}: {proc.stderr.strip()}")

    for m in all_managed:
        if m.lower() in desired_low:
            continue
        actual = cur_low.get(m.lower())
        if not actual:
            continue
        print(f"PR #{pr_number}: clearing maintainer assignee @{actual}")
        if not dry_run:
            proc = subprocess.run(
                ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--remove-assignee", actual],
                text=True,
                capture_output=True,
            )
            if proc.returncode != 0:
                print(f"::warning::Failed to unassign @{actual} on PR #{pr_number}: {proc.stderr.strip()}")


def ensure_v02_merge_base(
    repo: str,
    pr_number: int,
    current_base: str,
    category_label: str | None,
    target_state: str | None,
    dry_run: bool = False,
) -> str:
    """Auto-retarget `task-fix` PRs from frozen `main` to `v0.2-candidates` once `ready-to-merge`.

    `new-task` PRs enter the open `v0.2-candidate` evaluation pool without early merging,
    so their base branch is never auto-retargeted away from `main`.
    """
    if target_state != "ready-to-merge" or category_label != "task-fix":
        return current_base
    if current_base != "main":
        return current_base
    print(f"PR #{pr_number}: ready-to-merge -> retargeting base branch 'main' -> '{STAGING_BRANCH}'")
    if dry_run:
        return STAGING_BRANCH
    try:
        gh_api(
            f"repos/{repo}/pulls/{pr_number}",
            method="PATCH",
            payload={"base": STAGING_BRANCH},
        )
        return STAGING_BRANCH
    except Exception as exc:
        print(f"::warning::Failed to retarget PR #{pr_number} base to {STAGING_BRANCH}: {exc}")
        return current_base


def fetch_reviewer_workloads(repo: str, roster: set[str]) -> dict[str, int]:
    """Fetch cumulative before+after reviewer workload via GitHub GraphQL (1 lightweight query).

    Counts:
      - Open non-draft, non-design-todo, non-infra PRs where the reviewer is currently requested OR
        has submitted a decisive review (APPROVED / CHANGES_REQUESTED);
      - Closed/merged non-design-todo, non-infra PRs (paginated) where the reviewer submitted a
        decisive review.
    Returns {} on any error (e.g. offline unit-test stub) so caller falls back cleanly to hash rotation.
    """
    if not roster or "/" not in repo:
        return {}
    owner, name = repo.split("/", 1)
    roster_low = {u.lower() for u in roster}
    loads = {u: 0 for u in roster_low}

    query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        openPrs: pullRequests(states: OPEN, first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            isDraft
            author { login }
            labels(first: 15) { nodes { name } }
            reviewRequests(first: 10) { nodes { requestedReviewer { ... on User { login } } } }
            reviews(first: 100) { pageInfo { hasNextPage } nodes { author { login } state } }
          }
        }
      }
    }
    """
    closed_query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        closedPrs: pullRequests(states: [CLOSED, MERGED], first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            author { login }
            labels(first: 15) { nodes { name } }
            reviews(first: 100) { pageInfo { hasNextPage } nodes { author { login } state } }
          }
        }
      }
    }
    """

    def run_gql(q: str, variables: dict[str, str]) -> dict | None:
        cmd = ["gh", "api", "graphql", "-f", f"query={q}"]
        for k, v in variables.items():
            cmd.extend(["-f", f"{k}={v}"])
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        try:
            return json.loads(proc.stdout)
        except Exception:
            return None

    cursor: str | None = None
    open_complete = False
    for _ in range(10):
        vars_open = {"owner": owner, "name": name}
        if cursor:
            vars_open["cursor"] = cursor
        res = run_gql(query, vars_open)
        conn = (((res or {}).get("data") or {}).get("repository") or {}).get("openPrs")
        if not isinstance(conn, dict):
            return {}
        for pr in conn.get("nodes") or []:
            if not isinstance(pr, dict) or pr.get("isDraft"):
                continue
            lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
            if "design-todo" in lbls or "infra" in lbls:
                continue
            author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
            engaged: set[str] = set()
            for rr in (pr.get("reviewRequests") or {}).get("nodes") or []:
                u = str(((rr.get("requestedReviewer") or {}).get("login")) or "").lower()
                if u in roster_low and u != author_low:
                    engaged.add(u)
            if (((pr.get("reviews") or {}).get("pageInfo") or {}).get("hasNextPage")):
                return {}
            for rv in (pr.get("reviews") or {}).get("nodes") or []:
                u = str(((rv.get("author") or {}).get("login")) or "").lower()
                if u in roster_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                    engaged.add(u)
            for u in engaged:
                loads[u] += 1
        pi = conn.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not pi.get("endCursor"):
            open_complete = True
            break
        cursor = str(pi["endCursor"])
    if not open_complete:
        return {}

    closed_cursor: str | None = None
    closed_complete = False
    for _ in range(30):
        vars_closed = {"owner": owner, "name": name}
        if closed_cursor:
            vars_closed["cursor"] = closed_cursor
        res_closed = run_gql(closed_query, vars_closed)
        closed_conn = (((res_closed or {}).get("data") or {}).get("repository") or {}).get("closedPrs")
        if not isinstance(closed_conn, dict):
            # Fail closed on partial/failed closed-PR accounting so capped reviewers are never over-assigned.
            return {}
        for pr in closed_conn.get("nodes") or []:
            if not isinstance(pr, dict):
                continue
            lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
            if "design-todo" in lbls or "infra" in lbls:
                continue
            author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
            if (((pr.get("reviews") or {}).get("pageInfo") or {}).get("hasNextPage")):
                return {}
            reviewers_seen: set[str] = set()
            for rv in (pr.get("reviews") or {}).get("nodes") or []:
                u = str(((rv.get("author") or {}).get("login")) or "").lower()
                if u in roster_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                    reviewers_seen.add(u)
            for u in reviewers_seen:
                loads[u] += 1
        pi_closed = closed_conn.get("pageInfo") or {}
        if not pi_closed.get("hasNextPage") or not pi_closed.get("endCursor"):
            closed_complete = True
            break
        closed_cursor = str(pi_closed["endCursor"])
    if not closed_complete:
        return {}

    return loads


def fetch_reviewer_pending_loads(repo: str, roster: set[str]) -> dict[str, int]:
    """Fetch live pending review-request counts on open non-draft, non-infra, non-design-todo PRs.

    Used to balance 1st-review assignments evenly across domain reviewers by live backlog,
    so reviewers with high historical closed-PR counts are not starved or overloaded relative
    to teammates with low historical counts.
    Returns {} on any error (e.g. offline unit-test stub).
    """
    if not roster or "/" not in repo:
        return {}
    owner, name = repo.split("/", 1)
    roster_low = {u.lower() for u in roster}
    pending = {u: 0 for u in roster_low}

    query = """
    query($owner: String!, $name: String!, $cursor: String) {
      repository(owner: $owner, name: $name) {
        openPrs: pullRequests(states: OPEN, first: 100, after: $cursor) {
          pageInfo { hasNextPage endCursor }
          nodes {
            isDraft
            author { login }
            labels(first: 15) { nodes { name } }
            reviewRequests(first: 10) { nodes { requestedReviewer { ... on User { login } } } }
          }
        }
      }
    }
    """

    cursor: str | None = None
    for _ in range(5):
        cmd = [
            "gh", "api", "graphql",
            "-f", f"query={query}",
            "-f", f"owner={owner}",
            "-f", f"name={name}",
        ]
        if cursor:
            cmd.extend(["-f", f"cursor={cursor}"])
        proc = subprocess.run(cmd, text=True, capture_output=True)
        if proc.returncode != 0 or not proc.stdout.strip():
            return {}
        try:
            res = json.loads(proc.stdout)
        except Exception:
            return {}
        conn = (((res or {}).get("data") or {}).get("repository") or {}).get("openPrs")
        if not isinstance(conn, dict):
            return {}
        for pr in conn.get("nodes") or []:
            if not isinstance(pr, dict) or pr.get("isDraft"):
                continue
            lbls = {str(l.get("name") or "") for l in ((pr.get("labels") or {}).get("nodes") or [])}
            if "design-todo" in lbls or "infra" in lbls:
                continue
            author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
            requested_users: set[str] = set()
            for rr in (pr.get("reviewRequests") or {}).get("nodes") or []:
                u = str(((rr.get("requestedReviewer") or {}).get("login")) or "").lower()
                if u in roster_low and u != author_low:
                    requested_users.add(u)
            for u in requested_users:
                pending[u] += 1
        pi = conn.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not pi.get("endCursor"):
            break
        cursor = str(pi["endCursor"])
    return pending


def pick_reviewers(
    task_id: str,
    pr_author: str,
    pr_number: int,
    count: int | None = 1,
    exclude: set[str] | None = None,
    category: str | None = None,
    workloads: dict[str, int] | None = None,
    pending_workloads: dict[str, int] | None = None,
    approval_count: int = 0,
) -> list[str]:
    if count is not None and count <= 0:
        return []
    cfg = load_reviewer_config()
    if not cfg:
        return []
    prefix = task_id.split("-")[0]
    cat_pool = list((cfg.get("categories") or {}).get(category or "") or [])
    base_pool = cat_pool if cat_pool else list(cfg.get("default") or [])
    domain_pool = domain_pool_for_task(task_id, category=category, cfg=cfg)
    second_pool = domain_second_pool_for_task(task_id, category=category, cfg=cfg)
    # Strict domain scoping:
    # - Once 1/2 approval is reached and `[domain_second_reviewers].<prefix>` is configured,
    #   prefer that dedicated 2nd-review pool (falling back to primary `domain_pool` only if
    #   everyone in the 2nd pool is excluded/author).
    # - For 1st review (approval_count == 0), use `domain_pool` (with `second_pool` as
    #   in-domain fallback if the sole 1st reviewer is the PR author).
    # - Never spill over into unrelated global reviewers when a domain pool is configured.
    if domain_pool or second_pool:
        if approval_count >= 1 and second_pool:
            primary_dom = second_pool
            raw_pool: list[str] = second_pool + [u for u in domain_pool if u.lower() not in {s.lower() for s in second_pool}]
        else:
            primary_dom = domain_pool
            raw_pool = domain_pool + [u for u in second_pool if u.lower() not in {d.lower() for d in domain_pool}]
    else:
        primary_dom = []
        raw_pool = base_pool
    caps = reviewer_max_workloads(cfg)
    excluded = {pr_author.lower()} | {u.lower() for u in (exclude or set())}
    candidates: list[str] = []
    seen: set[str] = set()
    for u in raw_pool:
        low = str(u).strip().lower()
        if not low or low in excluded or low in seen:
            continue
        if low in caps:
            # Fail closed when workload data for this reviewer is unavailable so capped reviewers cannot be over-assigned.
            if not workloads or low not in workloads or workloads[low] >= caps[low]:
                continue
        seen.add(low)
        candidates.append(str(u).strip())
    if not candidates:
        return []
    take = len(candidates) if count is None else min(count, len(candidates))
    if pending_workloads or workloads:
        domain_low = {str(u).strip().lower() for u in primary_dom}
        if pending_workloads:
            ordered = sorted(
                candidates,
                key=lambda u: (
                    0 if u.lower() in domain_low else 1,
                    pending_workloads.get(u.lower(), 0),
                    (workloads or {}).get(u.lower(), 0),
                    int(hashlib.sha256(f"{prefix}:{pr_number}:{u.lower()}".encode()).hexdigest(), 16),
                ),
            )
        else:
            ordered = sorted(
                candidates,
                key=lambda u: (
                    0 if u.lower() in domain_low else 1,
                    (workloads or {}).get(u.lower(), 0),
                    int(hashlib.sha256(f"{prefix}:{pr_number}:{u.lower()}".encode()).hexdigest(), 16),
                ),
            )
        return ordered[:take]
    start = int(hashlib.sha256(f"{prefix}:{pr_number}".encode()).hexdigest(), 16) % len(candidates)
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


def _strip_comments_and_code_fences(body: str) -> list[str]:
    """Return normalized non-empty lines outside HTML comments and CommonMark code fences."""
    cleaned = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    non_code_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for raw_ln in cleaned.splitlines():
        stripped = raw_ln.strip()
        fm = _FENCE_OPEN_RE.match(stripped)
        if fm:
            marker = fm.group(1)
            ch = marker[0]
            if not in_fence:
                in_fence = True
                fence_char = ch
                fence_len = len(marker)
                continue
            elif ch == fence_char and len(marker) >= fence_len and stripped == marker:
                in_fence = False
                fence_char = ""
                fence_len = 0
                continue
        if in_fence:
            continue
        norm = re.sub(r"[`*_]+", "", stripped).strip()
        if norm:
            non_code_lines.append(norm)
    return non_code_lines


def is_borderline_review_body(body: str) -> bool:
    """Return True when an APPROVED review explicitly flags `[Borderline]` / `[Borderline Accept]`.

    Precedence & safety rules:
    - Ignores fenced code blocks and blockquotes (`> ...`).
    - Explicit leading verdict lines (`[Strong Accept]` / `[Accept]` within lines 1-3)
      take precedence over incidental mentions like `[Accept] Upgraded from [Borderline].`,
      unless a later line opens with an explicit standalone `[Borderline]` verdict.
    - Ignores negated mentions (`not [Borderline]`) and copula meta-discussion
      (`[Borderline] is too harsh`), while preserving normal reviewer prose such as
      `[Borderline] Can we clarify the metric?` or `[Borderline] May need more evaluation.`.
    """
    lines = [ln for ln in _strip_comments_and_code_fences(body) if not ln.startswith(">")]
    if not lines:
        return False

    # 1. Explicit leading [Borderline] verdict line always wins (unless copula meta-discussion).
    for ln in lines[:3]:
        if _LEADING_BORDERLINE_LINE_RE.match(ln) and not _META_DISCUSSION_AFTER_BORDERLINE_RE.search(ln):
            return True

    # 2. Explicit leading [Strong Accept] / [Accept] verdict takes precedence over prose
    #    mentions like "Upgraded from [Borderline]", unless a later line opens with a
    #    competing standalone [Borderline] verdict.
    has_leading_clean = any(
        _LEADING_CLEAN_ACCEPT_LINE_RE.match(ln) and not _LEADING_BORDERLINE_LINE_RE.match(ln)
        for ln in lines[:3]
    )
    if has_leading_clean:
        return any(
            _LEADING_BORDERLINE_LINE_RE.match(ln) and not _META_DISCUSSION_AFTER_BORDERLINE_RE.search(ln)
            for ln in lines[1:]
        )

    # 3. Otherwise scan remaining non-quoted lines for an affirmative [Borderline] tag.
    for ln in lines:
        for m in _BORDERLINE_TAG_RE.finditer(ln):
            prefix = ln[max(0, m.start() - 28) : m.start()].lower()
            if re.search(r"\b(?:not|no|never|neither|non-|isn['’]t|is\s+not|without)\s*$", prefix):
                continue
            if _META_DISCUSSION_AFTER_BORDERLINE_RE.match(ln[m.start() :]):
                continue
            return True
    return False


def is_explicit_reject_review_body(body: str) -> bool:
    """Return True only when a review opens with an unambiguous `[Reject]` verdict tag.

    Intentionally strict to avoid false closures:
    - Ignores fenced code blocks, blockquotes (`> [Reject]`), meta-discussion like
      `[Reject] is too harsh`, casual mid-body mentions, and mixed verdicts containing
      `[Needs Fix]`, `[Borderline]`, or `[Strong Accept]`.
    - Matches `[Reject]`, `**[Reject]**`, `[Strong Reject]`, or `Verdict: [Reject]`
      on line 1, or lines 2-3 only when every preceding line is a short heading/metadata line.
    """
    non_code_lines = _strip_comments_and_code_fences(body)
    if not non_code_lines:
        return False
    # Fail closed if any line anywhere opens with a competing verdict tag (e.g. [Needs Fix] on line 4).
    if any(_NON_REJECT_VERDICT_LINE_RE.match(ln) for ln in non_code_lines):
        return False
    header_window = non_code_lines[:3]
    if any(_NON_REJECT_VERDICT_TAG_RE.search(ln) for ln in header_window):
        return False
    for idx, ln in enumerate(header_window):
        if not _EXPLICIT_REJECT_LINE_RE.match(ln):
            continue
        if _META_DISCUSSION_AFTER_REJECT_RE.match(ln):
            return False
        if idx == 0 or all(_HEADER_OR_META_LINE_RE.match(prev) for prev in header_window[:idx]):
            return True
    return False


def latest_human_review_state(
    repo: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    required_approvals: int = 1,
    eligible_roster: set[str] | None = None,
    strict_roster: bool = False,
) -> tuple[str | None, int, list[str], list[str], list[str], list[str], list[str], list[str]]:
    reviews = gh_api(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100", paginate=True) or []
    roster = eligible_roster if eligible_roster is not None else configured_reviewer_logins()
    latest_by_user: dict[str, tuple[str, str, bool, bool]] = {}
    stale_roster_by_user: dict[str, str] = {}
    prior_approved_by_user: dict[str, str] = {}
    for r in reviews:  # type: ignore[union-attr]
        user = (r.get("user") or {}).get("login") or ""
        utype = (r.get("user") or {}).get("type") or ""
        state = r.get("state") or ""
        assoc = str(r.get("author_association") or "").upper()
        if not user or user.lower() == pr_author.lower() or utype == "Bot" or user.endswith("[bot]"):
            continue
        low = user.lower()
        # Only count configured reviewers (or repository collaborators/owners/members unless strict_roster)
        if strict_roster:
            if low not in roster:
                continue
        elif low not in roster and assoc not in ELIGIBLE_ASSOCIATIONS:
            continue
        if state in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
            if r.get("commit_id") != head_sha:
                # A late review (including a dismissal) of an older commit
                # cannot invalidate the same reviewer's current-head decision.
                if low in latest_by_user:
                    continue
                if state == "DISMISSED":
                    stale_roster_by_user.pop(low, None)
                    prior_approved_by_user.pop(low, None)
                    continue
                if low in roster:
                    stale_roster_by_user[low] = user
                if state == "APPROVED":
                    prior_approved_by_user[low] = user
                else:
                    prior_approved_by_user.pop(low, None)
            else:
                if state == "DISMISSED":
                    latest_by_user.pop(low, None)
                    continue
                rbody = str(r.get("body") or "")
                is_reject = state == "CHANGES_REQUESTED" and is_explicit_reject_review_body(rbody)
                is_borderline = state == "APPROVED" and is_borderline_review_body(rbody)
                latest_by_user[low] = (user, state, is_reject, is_borderline)
                stale_roster_by_user.pop(low, None)
                prior_approved_by_user.pop(low, None)
    approvers = [u for u, st, _, _ in latest_by_user.values() if st == "APPROVED"]
    borderline_approvers = [u for u, st, _, is_bl in latest_by_user.values() if st == "APPROVED" and is_bl]
    decisive_users = [u for u, _, _, _ in latest_by_user.values()]
    reject_reviewers = [u for u, st, is_rej, _ in latest_by_user.values() if st == "CHANGES_REQUESTED" and is_rej]
    stale_reviewers = list(stale_roster_by_user.values())
    prior_approvers = list(prior_approved_by_user.values())
    if any(st == "CHANGES_REQUESTED" for _, st, _, _ in latest_by_user.values()):
        return (
            "CHANGES_REQUESTED",
            len(approvers),
            approvers,
            decisive_users,
            stale_reviewers,
            reject_reviewers,
            prior_approvers,
            borderline_approvers,
        )
    if len(approvers) >= required_approvals:
        return (
            "APPROVED",
            len(approvers),
            approvers,
            decisive_users,
            stale_reviewers,
            reject_reviewers,
            prior_approvers,
            borderline_approvers,
        )
    return (
        None,
        len(approvers),
        approvers,
        decisive_users,
        stale_reviewers,
        reject_reviewers,
        prior_approvers,
        borderline_approvers,
    )


def fetch_remote_task_toml(repo: str, head_sha: str, task_id: str) -> dict | None:
    try:
        obj = gh_api(f"repos/{repo}/contents/tasks/{task_id}/task.toml?ref={head_sha}")
        if isinstance(obj, dict) and obj.get("content"):
            raw = base64.b64decode(obj["content"]).decode("utf-8", errors="replace")
            return tomllib.loads(raw)
    except Exception:
        return None
    return None


def missing_new_task_evidence(body: str) -> list[str]:
    """Catch untouched PR templates and explicit placeholder/pending self-evals at $0.

    Semantic evaluation of Solvability Reason, GT provenance, and frontier self-eval
    (across BOTH the PR body and `authoring/` files) is handled by `scripts/ai_prescreen_pr.py`.
    """
    cleaned = re.sub(r"<!--.*?-->", "", body or "", flags=re.S).strip()
    if not cleaned:
        return ["**PR description** (blank PR template; please summarize the task & Solvability Reason or link `authoring/` notes)"]

    # Catch explicit affirmative placeholder / unfinished frontier self-eval or
    # human-review claims even when the rest of the PR body or `authoring/` is
    # populated, while ignoring negated statements ("no pending items", "not TBD").
    placeholder_issues: list[str] = []
    neg_prefix = r"(?<!\bno\s)(?<!\bnot\s)(?<!\bnone\s)(?<!\bnothing\s)(?<!\bwithout\s)(?<!\bzero\s)(?<!\bnon-)(?<!\bno longer\s)"
    pending_tok = (
        rf"{neg_prefix}\b(?:pending|outstanding|tbd|todo|to\s+be\s+run|"
        r"not\s+yet\s+run|in\s+progress|will\s+run|unrun)\b"
    )
    pending_re = re.compile(pending_tok, re.I)

    def _has_affirmative_pending(text: str) -> bool:
        # Normalize markdown emphasis/backticks and collapse internal spaces so
        # "**not** `pending`" or "`TBD`" are evaluated consistently.
        norm = re.sub(r"[`*_~]+", "", text)
        norm = re.sub(r"[ \t]+", " ", norm)
        for m in pending_re.finditer(norm):
            prefix = norm[max(0, m.start() - 32) : m.start()].lower()
            if re.search(r"\b(?:no|not|none|nothing|without|zero|neither|no\s+longer|no\s+more)\s+(?:longer\s+|more\s+)?$", prefix):
                continue
            return True
        return False

    # 1. Extract bounded Frontier Self-Evaluation fields/sections (including indented
    #    multiline continuations up to the next peer bullet/heading) AND scan standalone
    #    lines explicitly naming frontier/flagship/self-eval/model failure.
    #    Do NOT conflate combined headings (e.g. "### Solvability Reason & Frontier Failure")
    #    with unrelated Harbor/CI status lines in the same section.
    frontier_dedicated_heading_re = re.compile(
        r"^#{1,6}\s+(?!.*(?:solvability|provenance|checklist|summary)).*(?:frontier|self[- ]?eval|flagship|model\s+failure).*$",
        re.I,
    )
    frontier_field_re = re.compile(
        r"^(?:-\s*(?:\[[ xX]?\]\s+)?|\*\*)\**[^*\n]*(?:frontier|self[- ]?eval|flagship|model\s+failure)[^*\n]*\*\*:?.*$",
        re.I,
    )
    peer_boundary_re = re.compile(
        r"^(?:#{1,6}\s+|-\s*\[[ xX]?\]\s+|-\s*\*\*[^*\n]+\*\*:?|\*\*[^*\n]+\*\*)",
    )
    non_frontier_ci_re = re.compile(
        r"\b(?:harbor(?:\s+container)?\s+verification|ci\s+(?:check|run|verification)|docker\s+(?:build|verification))\b[^\n]{0,60}\bpending\b",
        re.I,
    )
    frontier_inline_re = re.compile(
        r"(?:frontier|self[- ]?eval|flagship|model\s+failure)",
        re.I,
    )
    lines = cleaned.splitlines()
    frontier_pending = False
    i = 0
    while i < len(lines):
        raw_line = lines[i]
        stripped = raw_line.strip()
        if frontier_dedicated_heading_re.match(stripped):
            block_lines = [stripped]
            j = i + 1
            while j < len(lines):
                nxt = lines[j].strip()
                if nxt and (nxt.startswith("#") or re.match(r"^-\s*\[[ xX]?\]\s+", nxt)):
                    break
                if nxt and not non_frontier_ci_re.search(nxt):
                    block_lines.append(nxt)
                j += 1
            if _has_affirmative_pending("\n".join(block_lines)):
                frontier_pending = True
                break
            i = j
            continue
        if frontier_field_re.match(stripped):
            block_lines = [stripped]
            j = i + 1
            while j < len(lines):
                nxt_raw = lines[j]
                nxt = nxt_raw.strip()
                if not nxt:
                    break
                if peer_boundary_re.match(nxt) or not nxt_raw[:1].isspace():
                    break
                block_lines.append(nxt)
                j += 1
            if _has_affirmative_pending("\n".join(block_lines)):
                frontier_pending = True
                break
            i = j
            continue
        if (
            frontier_inline_re.search(stripped)
            and not non_frontier_ci_re.search(stripped)
            and _has_affirmative_pending(stripped)
        ):
            frontier_pending = True
            break
        i += 1

    if frontier_pending:
        placeholder_issues.append(
            "**Frontier Model Self-Evaluation** (currently marked `pending` / `TBD` / `outstanding`; please run >= 1 mainstream frontier model and record the concrete outcome before reviewer assignment)"
        )

    # 2. Catch explicit affirmative claims that human review of AI-assisted work
    #    is still pending/incomplete (both inline under AI usage disclosure and standalone).
    ai_disclosure_re = re.compile(
        r"(?:ai\s+usage|ai\s+disclosure|human\s+review|human[- ]?verified)",
        re.I,
    )
    human_review_incomplete_re = re.compile(
        r"\b(?:human\s+review(?:\s+of\b[^\n]{0,60})?\s*(?::\s*|(?:is|remains|still)\s+)?(?:still\s+)?(?:pending|tbd|todo|incomplete|not\s+yet\s+(?:done|completed))|"
        r"(?:review\s+(?:is|remains)\s+(?:still\s+)?pending)|"
        r"(?:not\s+yet\s+(?:human[- ]?)?reviewed)|"
        r"(?:unreviewed\s+by\s+(?:a\s+)?human))\b",
        re.I,
    )
    ai_review_pending = False
    for raw_ln in lines:
        ln = re.sub(r"[`*_~]+", "", raw_ln.strip())
        ln = re.sub(r"[ \t]+", " ", ln)
        if not ln or not ai_disclosure_re.search(ln):
            continue
        for m in human_review_incomplete_re.finditer(ln):
            span_txt = m.group(0).lower()
            prefix = ln[max(0, m.start() - 24) : m.start()].lower()
            if re.search(r"\b(?:no|not|none|nothing|no\s+longer)\s+$", prefix):
                continue
            if re.search(r"\b(?:no|not|none|no\s+longer)\s+(?:pending|incomplete|unreviewed)\b", span_txt):
                continue
            ai_review_pending = True
            break
        if ai_review_pending:
            break

    if ai_review_pending:
        placeholder_issues.append(
            "**AI Usage Disclosure** (marked as human review still pending; please complete human verification of prompt, solvability, and disclosures before reviewer assignment)"
        )
    if placeholder_issues:
        return placeholder_issues

    if "authoring/" in cleaned.lower():
        return []

    # Strip boilerplate headings, empty template field bullets, and checklist lines.
    kept_lines: list[str] = []
    # The template's Type line is a row of checkboxes, so it holds no author text even when ticked.
    boilerplate_re = re.compile(
        r"^(?:#{1,6}\s+.*|-\s*\[[ xX]?\]\s+.*|-\s*\*\*Type:\*\*\s*\[[ xX]?\].*|-\s*\*\*(?:Type|Task ID\(s\)|Domain\s*/\s*Capability[^*]*|HF Asset PR[^*]*|Solvability Reason|Ground Truth Provenance|Frontier Model[^*]*):?\*\*\s*(?:``|`N/A`|N/A|TBD|TODO|None)?\s*)$",
        re.I,
    )
    for raw_ln in cleaned.splitlines():
        ln = raw_ln.strip()
        if not ln or boilerplate_re.match(ln):
            continue
        # Strip leading template label prefixes if the author filled text on the same line
        ln = re.sub(r"^-\s*\*\*[^*]+\*\*\s*", "", ln).strip()
        if ln and ln.lower() not in {"n/a", "na", "tbd", "todo", "none", "``"}:
            kept_lines.append(ln)

    substantive = re.sub(r"[\s`*_:#\-\[\]()>]+", "", " ".join(kept_lines))
    if len(substantive) >= 40:
        return []
    return [
        "**PR description** (untouched/blank template; please fill out the task summary & Solvability Reason or link `authoring/` notes)"
    ]


def ai_prescreen_bounce_active(
    repo: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    current_labels: set[str],
) -> bool:
    """Return True if an automated AI pre-screen bounce applies to this exact head SHA.

    Anti-loop guarantee:
    - Immediately bypassed if `skip-ai-prescreen` label is present.
    - Matches ONLY a bot/collaborator comment bearing the exact current `head_sha`.
    - Cleared automatically as soon as the PR author posts a follow-up reply comment
      or pushes a new commit (changing `head_sha`).
    """
    if AI_SKIP_LABEL in current_labels or not head_sha:
        return False
    marker = f"{AI_BOUNCE_MARKER_PREFIX}{head_sha} -->"
    comments = gh_api(f"repos/{repo}/issues/{pr_number}/comments?per_page=100", paginate=True) or []
    bounce_idx: int | None = None
    for idx, c in enumerate(comments):  # type: ignore[union-attr]
        cuser = c.get("user") or {}
        clogin = str(cuser.get("login") or "").lower()
        ctype = str(cuser.get("type") or "")
        assoc = str(c.get("author_association") or "").upper()
        is_trusted = (clogin == "github-actions[bot]") or (ctype == "Bot") or (assoc in ELIGIBLE_ASSOCIATIONS)
        if is_trusted and marker in str(c.get("body") or ""):
            bounce_idx = idx
    if bounce_idx is None:
        return False
    author_low = pr_author.lower()
    for c in comments[bounce_idx + 1 :]:  # type: ignore[index]
        clogin = str(((c.get("user") or {}).get("login")) or "").lower()
        if clogin and clogin == author_low:
            return False
    return True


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
    staged_review: bool = False,
    ai_bounce_blocked: bool = False,
    capacity_warning: str = "",
    missing_evidence: list[str] | None = None,
    base_ref: str = "",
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
        staged_hint = (
            " _(2nd reviewer auto-assigned after 1/2 approval)_"
            if staged_review and queue_state == "waiting-on-reviewer" and approval_count == 0 and len(assigned_reviewers) < required_approvals
            else ""
        )
        lines.append(f"| **Approvals** | `{approval_count} / {required_approvals}`{staged_hint} |")
    if queue_state == "needs-arbitration":
        lines.append("| **Next step** | A maintainer must resolve conflicting reviews on this commit. "
                     "The author inactivity timer does not apply. |")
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

    if category_label in {"task-fix", "new-task"}:
        if category_label == "new-task":
            if queue_state == "ready-to-merge":
                curators = ", ".join(f"@{u}" for u in new_task_curation_assignees()) or "admins"
                lines.append(
                    f"| **Evaluation Pool** | `ready-to-merge` (2/2 Strong Accept — assigned to {curators}; "
                    "admins may merge or apply `v0.2-candidate` to hold in the pre-release evaluation pool) |"
                )
            else:
                lines.append(
                    "| **Evaluation Pool** | `v0.2-candidate` / `ready-to-merge` "
                    "(2/2 `[Strong Accept]` routes to `ready-to-merge` for admin decision; "
                    "`[Borderline]` approvals hold in the open `v0.2-candidate` evaluation pool) |"
                )
        elif base_ref in {STAGING_BRANCH, "v0.2"}:
            lines.append(
                f"| **Merge Target** | `{base_ref}` (pre-release staging branch; base branch set to `{base_ref}` — ships in Official Release `v0.2.0`) |"
            )
        else:
            lines.append(
                f"| **Merge Target** | `{STAGING_BRANCH}` pre-release staging branch "
                f"(auto-retargets from `main` to `{STAGING_BRANCH}` once `ready-to-merge`) |"
            )
        if missing_evidence:
            lines.append(
                "| **Pre-Screen Gate** | ❌ Missing PR evidence: "
                + "; ".join(missing_evidence)
                + " — edit the PR description above to auto-resume routing (no CI re-run needed) |"
            )
        elif ai_bounce_blocked:
            lines.append(
                "| **Pre-Screen Gate** | ⏸️ AI pre-screen checklist posted above — push an update or reply to route directly to a human reviewer |"
            )
        else:
            lines.append("| **Pre-Screen Gate** | ✅ PR evidence present (Solvability + Frontier self-eval) |")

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


def clear_design_hold_queue(
    repo: str,
    pr_number: int,
    pr_author: str,
    pr: dict,
    labels: set[str],
    dry_run: bool,
) -> None:
    """Remove stale routing when design review is on hold."""
    assignees = {u["login"] for u in (pr.get("assignees") or []) if u.get("login")}
    sync_merge_assignees(repo, pr_number, pr_author, assignees, target_state=None, dry_run=dry_run)
    if any(lbl in labels for lbl in QUEUE_LABELS):
        set_queue_state(repo, pr_number, labels, target_state=None, dry_run=dry_run)
    print(f"PR #{pr_number} is held under design-todo; skipping reviewer routing.")


def auto_close_on_human_reject(
    repo: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    reject_reviewers: list[str],
    current_labels: set[str],
    current_assignees: set[str],
    dry_run: bool = False,
) -> bool:
    """Auto-close a `new-task` PR on an unambiguous eligible `[Reject]` review.

    Idempotency guarantee:
    - Stamps `<!-- vle-human-reject-autoclose:<head_sha> -->` on the closure comment.
    - If a trusted/bot closure comment for this exact `head_sha` already exists (for
      example, after a maintainer manually reopens an appealed PR), skips closing.
    """
    if not head_sha or not reject_reviewers:
        return False
    marker = f"{HUMAN_REJECT_MARKER_PREFIX}{head_sha} -->"
    comments = gh_api(f"repos/{repo}/issues/{pr_number}/comments?per_page=100", paginate=True) or []
    for c in comments:  # type: ignore[union-attr]
        cuser = c.get("user") or {}
        clogin = str(cuser.get("login") or "").lower()
        ctype = str(cuser.get("type") or "")
        assoc = str(cuser.get("author_association") or "").upper()
        is_trusted = (clogin == "github-actions[bot]") or (ctype == "Bot") or (assoc in ELIGIBLE_ASSOCIATIONS)
        if is_trusted and marker in str(c.get("body") or ""):
            print(f"PR #{pr_number}: already auto-closed once for {head_sha[:7]}; respecting reopened state.")
            return False

    rev_mentions = ", ".join(f"@{u}" for u in reject_reviewers)
    author_salutation = f"@{pr_author}" if pr_author else "contributor"
    body = (
        f"{marker}\n"
        f"Hi {author_salutation} — thank you for putting this task together and submitting it to VLE.\n\n"
        f"Following the `[Reject]` review by {rev_mentions}, this PR is being closed automatically rather than "
        f"held in `waiting-on-author`, as `[Reject]` is reserved for fundamental task-design, benchmark-scope, "
        f"or overlap blockers rather than in-place implementation fixes (please see the review above for details).\n\n"
        f"**Exclusivity & Leaving the door open:**\n"
        f"- Under our submission guidelines ([`docs/CONTRIBUTING.md`](https://github.com/{repo}/blob/main/docs/CONTRIBUTING.md#conditions--integrity) §4), "
        f"**exclusivity is lifted immediately upon closure** — you are free to repurpose or submit this task elsewhere.\n"
        f"- If you believe this review missed decisive objective evidence, please reply directly in this thread and "
        f"a maintainer will gladly take a second look and reopen the PR if warranted.\n"
        f"- If you substantially redesign the task around a new visual bottleneck or independent data source, "
        f"we warmly welcome a fresh PR.\n"
    )
    print(f"PR #{pr_number}: unambiguous human [Reject] from {rev_mentions} -> closing PR and posting closure note.")
    # Close the PR BEFORE stamping the idempotency marker so a transient close failure
    # never leaves a marker on an open PR that would permanently suppress retries.
    if not dry_run:
        gh_api(f"repos/{repo}/pulls/{pr_number}", method="PATCH", payload={"state": "closed"})
        gh_api(f"repos/{repo}/issues/{pr_number}/comments", method="POST", payload={"body": body})
    set_queue_state(
        repo,
        pr_number,
        current_labels,
        target_state=None,
        remove_extra=["ai:needs-fix"],
        dry_run=dry_run,
    )
    sync_merge_assignees(
        repo,
        pr_number,
        pr_author=pr_author,
        current_assignees=current_assignees,
        target_state=None,
        dry_run=dry_run,
    )
    return True


def handle_pr(
    repo: str,
    pr_number: int,
    event_kind: str,
    ci_head_sha: str = "",
    review_action: str = "",
    review_state: str = "",
    trigger_reviewer: str = "",
    dry_run: bool = False,
) -> None:
    pr = gh_api(f"repos/{repo}/pulls/{pr_number}")
    if not isinstance(pr, dict):
        print(f"PR #{pr_number} not found; skipping.")
        return
    if pr.get("state") != "open":
        closed_labels = {lbl["name"] for lbl in (pr.get("labels") or [])}
        pr_author = (pr.get("user") or {}).get("login") or ""
        closed_assignees = {u["login"] for u in (pr.get("assignees") or []) if u.get("login")}
        sync_merge_assignees(repo, pr_number, pr_author, closed_assignees, target_state=None, dry_run=dry_run)
        if any(lbl in closed_labels for lbl in QUEUE_LABELS):
            print(f"PR #{pr_number} is {pr.get('state')}; clearing stale queue labels.")
            set_queue_state(repo, pr_number, closed_labels, target_state=None, dry_run=dry_run)
        else:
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
        clear_design_hold_queue(repo, pr_number, pr_author, pr, current_labels, dry_run)
        return

    head_sha = (pr.get("head") or {}).get("sha") or ""
    if event_kind == "ci_completed" and ci_head_sha and ci_head_sha != head_sha:
        print(f"PR #{pr_number}: stale CI event for {ci_head_sha[:7]}; current head is {head_sha[:7]}, skipping.")
        return

    files = gh_api(f"repos/{repo}/pulls/{pr_number}/files?per_page=100", paginate=True) or []
    try:
        files = complete_pr_files(repo, pr, files, gh_api)
    except IncompleteDiff as exc:
        print(f"::warning::PR #{pr_number}: {exc}")
        return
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
    created = new_task_ids(files, frozen_ids)  # type: ignore[arg-type]
    allow_registry_outside = (
        "allow-frozen-gt-edit" in current_labels
        and bool(set(touched_tasks) & frozen_ids)
        and set(outside_task_files) <= {"registry.json"}
    )
    all_existing = not created and (not outside_task_files or allow_registry_outside)
    all_new = created == set(touched_tasks) and not outside_task_files

    if all_existing:
        category_label: str | None = "task-fix"
        remove_cat = ["new-task", "infra"]
    elif all_new:
        category_label = "new-task"
        remove_cat = ["task-fix", "infra"]
    else:
        category_label = None
        remove_cat = []
    extra_labels = [category_label] if category_label else []

    reviewers_per_pr, required_approvals, initial_reviewers_per_pr = reviewer_policy(category_label)
    roster = configured_reviewer_logins()
    eligible_approval_roster, strict_approval_roster = approval_roster_for_category(category_label)

    ci_conclusion, ci_run_url = latest_pr_ci(repo, pr)
    (
        verdict,
        approval_count,
        approvers,
        decisive_users,
        stale_reviewers,
        reject_reviewers,
        prior_approvers,
        borderline_approvers,
    ) = latest_human_review_state(
        repo,
        pr_number,
        pr_author,
        head_sha,
        required_approvals=required_approvals,
        eligible_roster=eligible_approval_roster,
        strict_roster=strict_approval_roster,
    )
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
    if "design-todo" in current_labels:
        clear_design_hold_queue(repo, pr_number, pr_author, current, current_labels, dry_run)
        return

    current_assignees = {u["login"] for u in (current.get("assignees") or []) if u.get("login")}
    reject_reviewers_low = {u.lower() for u in reject_reviewers}
    is_triggering_reject = (
        review_action.lower() == "submitted"
        and review_state.lower() == "changes_requested"
        and bool(trigger_reviewer.strip())
        and trigger_reviewer.strip().lower() in reject_reviewers_low
    )
    if (
        category_label == "new-task"
        and event_kind == "review_submitted"
        and is_triggering_reject
        and verdict == "CHANGES_REQUESTED"
        and reject_reviewers
        and not approvers
        and not prior_approvers
    ):
        if auto_close_on_human_reject(
            repo=repo,
            pr_number=pr_number,
            pr_author=pr_author,
            head_sha=head_sha,
            reject_reviewers=reject_reviewers,
            current_labels=current_labels,
            current_assignees=current_assignees,
            dry_run=dry_run,
        ):
            return
    requested_reviewers = [u["login"] for u in (current.get("requested_reviewers") or [])]

    missing_evidence: list[str] = []
    if category_label == "new-task":
        missing_evidence = missing_new_task_evidence(str(current.get("body") or ""))

    manual_candidate_hold = (
        category_label == "new-task"
        and ci_conclusion == "success"
        and "v0.2-candidate" in current_labels
        and verdict != "CHANGES_REQUESTED"
        and not stale_reviewers
        and event_kind != "review_requested"
    )
    has_borderline_signal = ("v0.2-borderline" in current_labels) or bool(borderline_approvers)
    borderline = (
        ci_conclusion == "success"
        and (verdict == "APPROVED" or manual_candidate_hold)
        and has_borderline_signal
    )
    # Gate unassigned new-task PRs missing mandatory PR-body evidence before consuming reviewer slots.
    # Never strip already-assigned reviewers or already-reviewed PRs mid-flight.
    evidence_blocked = (
        category_label == "new-task"
        and bool(missing_evidence)
        and not requested_reviewers
        and verdict is None
        and not stale_reviewers
        and not manual_candidate_hold
    )
    ai_bounce_blocked = (
        category_label == "new-task"
        and ci_conclusion == "success"
        and not evidence_blocked
        and not requested_reviewers
        and verdict is None
        and not stale_reviewers
        and not manual_candidate_hold
        and ai_prescreen_bounce_active(repo, pr_number, pr_author, head_sha, current_labels)
    )
    if category_label == "new-task" and approvers and reject_reviewers:
        # A split on this commit needs a maintainer even if CI is retried.
        # Do not put the author on the inactivity clock while it is unresolved.
        target = "needs-arbitration"
    elif ci_conclusion is None:
        target = "waiting-on-author" if verdict == "CHANGES_REQUESTED" else None
    elif ci_conclusion != "success":
        target = "waiting-on-author"
    else:
        if event_kind == "review_requested" and verdict not in {"APPROVED", "CHANGES_REQUESTED"}:
            target = "waiting-on-reviewer"
        elif manual_candidate_hold:
            target = "v0.2-candidate"
        elif verdict == "APPROVED":
            # Two-track 2/2 routing for `new-task`:
            # - Any `[Borderline]` approval or `v0.2-borderline` label -> open `v0.2-candidate` pool.
            # - Unanimous Strong Accept / Accept (no borderline) -> `ready-to-merge` assigned to lead curator/admins.
            # Existing-task `task-fix` repairs always route to `ready-to-merge`.
            if category_label == "new-task" and has_borderline_signal:
                target = "v0.2-candidate"
            else:
                target = "ready-to-merge"
        elif verdict == "CHANGES_REQUESTED":
            target = "waiting-on-author"
        elif evidence_blocked or ai_bounce_blocked:
            target = "waiting-on-author"
        else:
            target = "waiting-on-reviewer"

    if category_label == "new-task" and target == "v0.2-candidate" and has_borderline_signal and "v0.2-borderline" not in extra_labels:
        extra_labels.append("v0.2-borderline")

    remove_extra = list(remove_cat)
    if target == "needs-arbitration":
        remove_extra.append("stale")
    if target in ("waiting-on-reviewer", "ready-to-merge", "v0.2-candidate") and "ai:needs-fix" in current_labels:
        remove_extra.append("ai:needs-fix")

    set_queue_state(
        repo,
        pr_number,
        current_labels,
        target_state=target,
        add_extra=extra_labels,
        remove_extra=remove_extra,
        dry_run=dry_run,
    )
    sync_merge_assignees(
        repo,
        pr_number,
        pr_author=pr_author,
        current_assignees=current_assignees,
        target_state=target,
        category_label=category_label,
        dry_run=dry_run,
    )
    current_base = str(((current.get("base") or {}).get("ref")) or "")
    effective_base = ensure_v02_merge_base(
        repo,
        pr_number,
        current_base=current_base,
        category_label=category_label,
        target_state=target,
        dry_run=dry_run,
    )

    is_assignable_scope = (len(touched_tasks) == 1) or (category_label == "task-fix")
    auto_assign_enabled = (category_label is not None) and (category_label in auto_assign_categories())
    engaged_low = {u.lower() for u in requested_reviewers} | {u.lower() for u in decisive_users}
    if strict_approval_roster:
        # Ineligible pending reviewers must not occupy a dedicated `task-fix` reviewer slot.
        engaged_low = {u for u in engaged_low if u in eligible_approval_roster}
    # Staged assignment: start with `initial_reviewers_per_pr` primary reviewer(s) and
    # expand up to `reviewers_per_pr` once approvals accumulate (or when multiple prior
    # roster reviewers already reviewed an earlier commit of this PR).
    target_slots = min(
        reviewers_per_pr,
        max(initial_reviewers_per_pr + approval_count, len(stale_reviewers)),
    )
    needed_slots = max(0, target_slots - len(engaged_low))
    newly_requested: list[str] = []
    capacity_warning = ""

    if (
        ci_conclusion == "success"
        and target == "waiting-on-reviewer"
        and is_assignable_scope
        and auto_assign_enabled
        and needed_slots > 0
    ):
        # Prefer re-requesting roster reviewers who already reviewed an earlier commit
        # (intentional grandfathering for in-flight `new-task` human discussions so an
        # author push after CHANGES_REQUESTED finishes with the same reviewer instead of
        # spawning a 3rd reviewer; `task-fix` stays strictly isolated to its own pool).
        cfg_now = load_reviewer_config()
        fix_pool_low = {
            str(u).strip().lower()
            for u in ((cfg_now.get("categories") or {}).get("task-fix") or [])
            if str(u).strip()
        }
        prior_candidates = [
            u
            for u in stale_reviewers
            if u.lower() not in engaged_low
            and u.lower() != pr_author.lower()
            and (category_label != "task-fix" or not fix_pool_low or u.lower() in fix_pool_low)
        ]
        workloads = fetch_reviewer_workloads(repo, roster)
        pending_loads = fetch_reviewer_pending_loads(repo, roster)
        fresh_candidates = pick_reviewers(
            touched_tasks[0],
            pr_author=pr_author,
            pr_number=pr_number,
            count=None,
            exclude=engaged_low | {u.lower() for u in prior_candidates},
            category=category_label,
            workloads=workloads,
            pending_workloads=pending_loads,
            approval_count=approval_count,
        )
        candidates = prior_candidates + fresh_candidates
        for rev in candidates:
            if len(newly_requested) >= needed_slots:
                break
            print(f"PR #{pr_number}: CI green -> requesting review from @{rev}")
            if request_single_reviewer(repo, pr_number, rev, dry_run=dry_run):
                newly_requested.append(rev)
        if len(engaged_low) + len(newly_requested) < target_slots:
            dom_pool = domain_pool_for_task(touched_tasks[0], category=category_label)
            dom_prefix = touched_tasks[0].split("-")[0]
            if dom_pool and approval_count >= 1:
                capacity_warning = (
                    f"⏳ `{approval_count} / {required_approvals}` approved — waiting for 2nd domain reviewer "
                    f"for `{dom_prefix}` (domain pool: {', '.join(f'@{u}' for u in dom_pool)})"
                )
            elif dom_pool:
                capacity_warning = (
                    f"⏳ Domain `{dom_prefix}` pool ({', '.join(f'@{u}' for u in dom_pool)}) has no additional "
                    "available reviewer right now (held for domain assignment)"
                )
            else:
                capacity_warning = (
                    f"Only {len(engaged_low) + len(newly_requested)}/{target_slots} eligible reviewers assigned "
                    "(check `.github/reviewers.toml` & repo collaborator access)"
                )
            print(f"::warning::PR #{pr_number}: {capacity_warning}")

    display_reviewers: list[str] = []
    seen_disp: set[str] = set()
    for u in [*requested_reviewers, *newly_requested, *approvers]:
        if u.lower() not in seen_disp:
            seen_disp.add(u.lower())
            display_reviewers.append(u)

    if target == "v0.2-candidate" and borderline:
        display_queue_state = "v0.2-candidate (v0.2-borderline)"
    elif target == "ready-to-merge" and borderline:
        display_queue_state = "ready-to-merge (v0.2-borderline)"
    else:
        display_queue_state = target or "pending-ci"

    upsert_sticky_overview(
        repo,
        pr_number,
        head_sha=head_sha,
        touched_tasks=touched_tasks,
        category_label=category_label,
        ci_conclusion=ci_conclusion,
        ci_run_url=ci_run_url,
        queue_state=display_queue_state,
        assigned_reviewers=display_reviewers,
        approval_count=approval_count,
        required_approvals=required_approvals,
        staged_review=(initial_reviewers_per_pr < reviewers_per_pr),
        ai_bounce_blocked=ai_bounce_blocked,
        capacity_warning=capacity_warning,
        missing_evidence=missing_evidence,
        base_ref=effective_base,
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
    ap.add_argument("--review-action", default="", help="Optional review bridge action (submitted / dismissed)")
    ap.add_argument("--review-state", default="", help="Optional review bridge state (approved / changes_requested)")
    ap.add_argument("--reviewer", default="", help="Optional triggering reviewer login from review bridge")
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
        review_action=args.review_action,
        review_state=args.review_state,
        trigger_reviewer=args.reviewer,
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
