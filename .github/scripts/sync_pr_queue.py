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
AI_SKIP_LABEL = "skip-ai-prescreen"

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
    return handles


def reviewer_policy() -> tuple[int, int, int]:
    cfg = load_reviewer_config()
    per_pr = max(1, int(cfg.get("reviewers_per_pr", 1)))
    req_approvals = max(1, int(cfg.get("required_approvals", 1)))
    raw_initial = cfg.get("initial_reviewers_per_pr")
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


def ensure_v02_merge_base(
    repo: str,
    pr_number: int,
    current_base: str,
    category_label: str | None,
    target_state: str | None,
    dry_run: bool = False,
) -> str:
    """Auto-retarget task-fix / new-task PRs from frozen `main` to `v0.2` once `ready-to-merge`."""
    if target_state != "ready-to-merge" or category_label not in {"task-fix", "new-task"}:
        return current_base
    if current_base != "main":
        return current_base
    print(f"PR #{pr_number}: ready-to-merge -> retargeting base branch 'main' -> 'v0.2'")
    if dry_run:
        return "v0.2"
    try:
        gh_api(
            f"repos/{repo}/pulls/{pr_number}",
            method="PATCH",
            payload={"base": "v0.2"},
        )
        return "v0.2"
    except Exception as exc:
        print(f"::warning::Failed to retarget PR #{pr_number} base to v0.2: {exc}")
        return current_base


def fetch_reviewer_workloads(repo: str, roster: set[str]) -> dict[str, int]:
    """Fetch cumulative before+after reviewer workload via GitHub GraphQL (1 lightweight query).

    Counts:
      - Open non-draft, non-design-todo PRs where the reviewer is currently requested OR has
        submitted a decisive review (APPROVED / CHANGES_REQUESTED);
      - Recent closed/merged PRs (up to 100) where the reviewer submitted a decisive review.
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
            reviews(last: 20) { nodes { author { login } state } }
          }
        }
      }
    }
    """
    closed_query = """
    query($owner: String!, $name: String!) {
      repository(owner: $owner, name: $name) {
        closedPrs: pullRequests(states: [CLOSED, MERGED], last: 100) {
          nodes {
            author { login }
            reviews(last: 20) { nodes { author { login } state } }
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
    for _ in range(5):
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
            for rv in (pr.get("reviews") or {}).get("nodes") or []:
                u = str(((rv.get("author") or {}).get("login")) or "").lower()
                if u in roster_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                    engaged.add(u)
            for u in engaged:
                loads[u] += 1
        pi = conn.get("pageInfo") or {}
        if not pi.get("hasNextPage") or not pi.get("endCursor"):
            break
        cursor = str(pi["endCursor"])

    res_closed = run_gql(closed_query, {"owner": owner, "name": name})
    closed_nodes = ((((res_closed or {}).get("data") or {}).get("repository") or {}).get("closedPrs") or {}).get("nodes") or []
    for pr in closed_nodes:
        if not isinstance(pr, dict):
            continue
        author_low = str(((pr.get("author") or {}).get("login")) or "").lower()
        reviewers_seen: set[str] = set()
        for rv in (pr.get("reviews") or {}).get("nodes") or []:
            u = str(((rv.get("author") or {}).get("login")) or "").lower()
            if u in roster_low and u != author_low and rv.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                reviewers_seen.add(u)
        for u in reviewers_seen:
            loads[u] += 1

    return loads


def pick_reviewers(
    task_id: str,
    pr_author: str,
    pr_number: int,
    count: int | None = 1,
    exclude: set[str] | None = None,
    category: str | None = None,
    workloads: dict[str, int] | None = None,
) -> list[str]:
    if count is not None and count <= 0:
        return []
    cfg = load_reviewer_config()
    if not cfg:
        return []
    prefix = task_id.split("-")[0]
    cat_pool = list((cfg.get("categories") or {}).get(category or "") or [])
    base_pool = cat_pool if cat_pool else list(cfg.get("default") or [])
    domain_pool = list(cfg.get("domains", {}).get(prefix) or [])
    raw_pool: list[str] = domain_pool + base_pool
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
    take = len(candidates) if count is None else min(count, len(candidates))
    if workloads:
        domain_low = {str(u).strip().lower() for u in domain_pool}
        ordered = sorted(
            candidates,
            key=lambda u: (
                0 if u.lower() in domain_low else 1,
                workloads.get(u.lower(), 0),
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


def latest_human_review_state(
    repo: str,
    pr_number: int,
    pr_author: str,
    head_sha: str,
    required_approvals: int = 1,
    eligible_roster: set[str] | None = None,
) -> tuple[str | None, int, list[str], list[str], list[str]]:
    reviews = gh_api(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100", paginate=True) or []
    roster = eligible_roster if eligible_roster is not None else configured_reviewer_logins()
    latest_by_user: dict[str, tuple[str, str]] = {}
    stale_roster_by_user: dict[str, str] = {}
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
            if state == "DISMISSED":
                latest_by_user.pop(low, None)
                stale_roster_by_user.pop(low, None)
            elif r.get("commit_id") != head_sha:
                latest_by_user.pop(low, None)
                if low in roster:
                    stale_roster_by_user[low] = user
            else:
                latest_by_user[low] = (user, state)
                stale_roster_by_user.pop(low, None)
    approvers = [u for u, st in latest_by_user.values() if st == "APPROVED"]
    decisive_users = [u for u, _ in latest_by_user.values()]
    stale_reviewers = list(stale_roster_by_user.values())
    if any(st == "CHANGES_REQUESTED" for _, st in latest_by_user.values()):
        return "CHANGES_REQUESTED", len(approvers), approvers, decisive_users, stale_reviewers
    if len(approvers) >= required_approvals:
        return "APPROVED", len(approvers), approvers, decisive_users, stale_reviewers
    return None, len(approvers), approvers, decisive_users, stale_reviewers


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
        if base_ref == "v0.2":
            lines.append("| **Merge Target** | `v0.2` (base branch set to `v0.2`) |")
        else:
            lines.append("| **Merge Target** | `v0.2` (auto-retargets from `main` to `v0.2` once `ready-to-merge`) |")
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
        clear_design_hold_queue(repo, pr_number, pr_author, pr, current_labels, dry_run)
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

    reviewers_per_pr, required_approvals, initial_reviewers_per_pr = reviewer_policy()
    roster = configured_reviewer_logins()

    ci_conclusion, ci_run_url = latest_pr_ci(repo, pr)
    verdict, approval_count, approvers, decisive_users, stale_reviewers = latest_human_review_state(
        repo,
        pr_number,
        pr_author,
        head_sha,
        required_approvals=required_approvals,
        eligible_roster=roster,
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
    requested_reviewers = [u["login"] for u in (current.get("requested_reviewers") or [])]

    missing_evidence: list[str] = []
    if category_label == "new-task":
        missing_evidence = missing_new_task_evidence(str(current.get("body") or ""))

    borderline = (
        ci_conclusion == "success" and verdict == "APPROVED" and "v0.2-borderline" in current_labels
    )
    # Gate unassigned new-task PRs missing mandatory PR-body evidence before consuming reviewer slots.
    # Never strip already-assigned reviewers or already-reviewed PRs mid-flight.
    evidence_blocked = (
        category_label == "new-task"
        and bool(missing_evidence)
        and not requested_reviewers
        and verdict is None
        and not stale_reviewers
    )
    ai_bounce_blocked = (
        category_label == "new-task"
        and ci_conclusion == "success"
        and not evidence_blocked
        and not requested_reviewers
        and verdict is None
        and not stale_reviewers
        and ai_prescreen_bounce_active(repo, pr_number, pr_author, head_sha, current_labels)
    )
    if ci_conclusion is None:
        target = "waiting-on-author" if verdict == "CHANGES_REQUESTED" else None
    elif ci_conclusion != "success":
        target = "waiting-on-author"
    else:
        if event_kind == "review_requested" and verdict != "APPROVED":
            target = "waiting-on-reviewer"
        elif verdict == "APPROVED":
            # Both Strong Accept and v0.2-borderline 2/2 PRs merge into v0.2 staging
            # (preserving the v0.2-borderline label as the curation pool tag).
            target = "ready-to-merge"
        elif verdict == "CHANGES_REQUESTED":
            target = "waiting-on-author"
        elif evidence_blocked or ai_bounce_blocked:
            target = "waiting-on-author"
        else:
            target = "waiting-on-reviewer"

    remove_extra = list(remove_cat)
    if target in ("waiting-on-reviewer", "ready-to-merge") and "ai:needs-fix" in current_labels:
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
        # so an author push after CHANGES_REQUESTED never spawns a third reviewer.
        prior_candidates = [
            u
            for u in stale_reviewers
            if u.lower() not in engaged_low and u.lower() != pr_author.lower()
        ]
        workloads = fetch_reviewer_workloads(repo, roster)
        fresh_candidates = pick_reviewers(
            touched_tasks[0],
            pr_author=pr_author,
            pr_number=pr_number,
            count=None,
            exclude=engaged_low | {u.lower() for u in prior_candidates},
            category=category_label,
            workloads=workloads,
        )
        candidates = prior_candidates + fresh_candidates
        for rev in candidates:
            if len(newly_requested) >= needed_slots:
                break
            print(f"PR #{pr_number}: CI green -> requesting review from @{rev}")
            if request_single_reviewer(repo, pr_number, rev, dry_run=dry_run):
                newly_requested.append(rev)
        if len(engaged_low) + len(newly_requested) < target_slots:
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

    upsert_sticky_overview(
        repo,
        pr_number,
        head_sha=head_sha,
        touched_tasks=touched_tasks,
        category_label=category_label,
        ci_conclusion=ci_conclusion,
        ci_run_url=ci_run_url,
        queue_state="ready-to-merge (v0.2-borderline)" if borderline else (target or "pending-ci"),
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
