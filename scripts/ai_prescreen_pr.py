#!/usr/bin/env python3
"""Read-only GPT API 5-pillar pre-screen & offline calibration tool for VLE new-task PRs.

Security & cost guarantees:
- Never checks out or executes untrusted PR code on the host.
- Reads PR metadata and task files strictly via GitHub REST API (or local task dir).
- Uses the single-source-of-truth rubric at:
  .agents/skills/vle-review-pr/references/prescreen_rubric.md
- Supports `--calibrate` to benchmark AI verdicts against real human reviews offline
  before enabling automated `waiting-on-author` bounces in CI.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RUBRIC_PATH = REPO_ROOT / ".agents" / "skills" / "vle-review-pr" / "references" / "prescreen_rubric.md"
REGISTRY_PATH = REPO_ROOT / "registry.json"
DEFAULT_REPO = "vision-last-exam/vision-last-exam"

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import prescreen_media as pm  # noqa: E402

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
MAX_TEXT_CHARS = 5000
MAX_EVALUATE_CHARS = 10000
MAX_AUX_TEXT_CHARS = 2000
MAX_BODY_CHARS = 3500
MAX_AUTHORING_CHARS = 2000
MAX_AUTHORING_FILES = 3
MAX_MEDIA_DOWNLOAD_BYTES = 25 * 1024 * 1024
PRESCREEN_MARKER = "<!-- vle-ai-prescreen-v1 -->"
BOUNCE_MARKER_PREFIX = "<!-- vle-ai-prescreen-v1-bounce:"
SKIP_LABEL = "skip-ai-prescreen"
AI_TIER_LABELS: dict[str, tuple[str, str]] = {
    "ai:strong-accept": ("0E8A16", "AI pre-screen tentative signal: Strong Accept (advisory; human reviewers decide)"),
    "ai:borderline": ("FBCA04", "AI pre-screen tentative signal: Borderline (advisory; separate from human v0.2-borderline)"),
    "ai:needs-fix": ("D93F0B", "AI pre-screen tentative signal: Needs Fix (initial checklist posted)"),
    "ai:reject": ("B60205", "AI pre-screen high-confidence reject (closed with feedback; reply to request human reopen)"),
}
SUBSTANTIVE_REJECT_CODES = {
    "weak_solvability_reason",
    "missing_or_subjective_gt_provenance",
    "prompt_verifier_mismatch_or_edge_bug",
    "shortcut_or_high_random_baseline",
    "visible_leak_or_face_policy_conflict",
}


def clean_env() -> dict[str, str]:
    env = dict(os.environ)
    raw = env.get("https_proxy") or env.get("HTTPS_PROXY") or env.get("http_proxy") or ""
    clean = raw.strip().replace("\r", "").replace("\n", "")
    if clean:
        for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
            env[k] = clean
    return env


def gh_api_json(
    endpoint: str,
    env: dict[str, str],
    paginate: bool = False,
    method: str = "GET",
    payload: dict | None = None,
) -> object:
    cmd = ["gh", "api", endpoint, "--method", method]
    if paginate:
        cmd.extend(["--paginate", "--slurp"])
    stdin_text = None
    if payload is not None:
        cmd.extend(["--input", "-"])
        stdin_text = json.dumps(payload)
    for attempt in range(3):
        try:
            out = subprocess.check_output(cmd, env=env, input=stdin_text, text=True)
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(1.5)
    data = json.loads(out) if out.strip() else None
    if paginate and isinstance(data, list) and all(isinstance(p, list) for p in data):
        return [x for p in data for x in p]
    return data


def load_frozen_v01_ids() -> set[str]:
    if not REGISTRY_PATH.is_file():
        return set()
    try:
        reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return set(reg.get("releases", {}).get("v0.1", {}).get("tasks", {}).keys())
    except Exception:
        return set()


def lookup_unique_open_pr(repo: str, sha: str, head_repo: str, head_ref: str, env: dict[str, str]) -> int | None:
    if not sha or not head_repo or not head_ref or "/" not in head_repo:
        return None
    from urllib.parse import quote

    owner = head_repo.split("/", 1)[0]
    head_query = quote(f"{owner}:{head_ref}", safe="")
    prs = gh_api_json(f"repos/{repo}/pulls?state=open&head={head_query}&per_page=100", env, paginate=True) or []
    if not isinstance(prs, list):
        return None
    matches = [
        int(p["number"])
        for p in prs
        if p.get("state") == "open"
        and (p.get("head") or {}).get("sha") == sha
        and ((p.get("head") or {}).get("repo") or {}).get("full_name") == head_repo
        and (p.get("head") or {}).get("ref") == head_ref
    ]
    return matches[0] if len(matches) == 1 else None


def _missing_pr_body_evidence(body: str) -> list[str]:
    """Reuse sync_pr_queue.missing_new_task_evidence so zero-API gate stays single-source-of-truth."""
    sync_path = REPO_ROOT / ".github" / "scripts" / "sync_pr_queue.py"
    if sync_path.is_file():
        import importlib.util

        spec = importlib.util.spec_from_file_location("_vle_sync_pr_queue", sync_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)  # type: ignore[union-attr]
            fn = getattr(mod, "missing_new_task_evidence", None)
            if callable(fn):
                return list(fn(body))
    return []


def _has_green_pr_ci(repo: str, pr: dict, env: dict[str, str]) -> bool:
    """Return True iff the newest pull_request ci.yml run for this exact PR head completed with success."""
    head = pr.get("head") or {}
    sha = head.get("sha") or ""
    head_repo = (head.get("repo") or {}).get("full_name") or ""
    head_ref = head.get("ref") or ""
    pr_num = pr.get("number")
    if not sha or not head_repo or not head_ref:
        return False
    resp = gh_api_json(
        f"repos/{repo}/actions/workflows/ci.yml/runs?event=pull_request&head_sha={sha}&per_page=30",
        env,
    )
    runs = (resp or {}).get("workflow_runs", []) if isinstance(resp, dict) else []
    matches = [
        r for r in runs
        if r.get("event") == "pull_request"
        and (r.get("path") or "").split("@", 1)[0] == ".github/workflows/ci.yml"
        and r.get("head_sha") == sha
        and (r.get("head_repository") or {}).get("full_name") == head_repo
        and r.get("head_branch") == head_ref
        and (
            not r.get("pull_requests")
            or any(p.get("number") == pr_num for p in (r.get("pull_requests") or []))
        )
    ]
    if not matches:
        return False
    latest = max(matches, key=lambda r: (r.get("created_at", ""), r["id"]))
    return latest.get("status") == "completed" and latest.get("conclusion") == "success"


def check_apply_eligibility(
    repo: str,
    pr_number: int,
    env: dict[str, str],
    *,
    force: bool = False,
    require_green_ci: bool = False,
) -> tuple[bool, str]:
    """Return (eligible, reason) before spending LLM tokens on an automated --apply run."""
    pr = gh_api_json(f"repos/{repo}/pulls/{pr_number}", env)
    if not isinstance(pr, dict) or pr.get("state") != "open":
        return False, "PR is not open"
    if pr.get("draft"):
        return False, "PR is a draft"
    labels = {str(lbl.get("name") or "") for lbl in (pr.get("labels") or [])}
    if "design-todo" in labels:
        return False, "PR has design-todo hold"
    if not force and SKIP_LABEL in labels:
        return False, f"PR has {SKIP_LABEL} label"

    files = gh_api_json(f"repos/{repo}/pulls/{pr_number}/files?per_page=100", env, paginate=True) or []
    filenames = [f["filename"] for f in files if isinstance(f, dict) and f.get("filename")]  # type: ignore[union-attr]
    touched_tasks = sorted({fn.split("/")[1] for fn in filenames if fn.startswith("tasks/") and len(fn.split("/")) >= 3})
    outside_task_files = [fn for fn in filenames if not (fn.startswith("tasks/") and len(fn.split("/")) >= 3)]
    if len(touched_tasks) != 1 or outside_task_files:
        return False, "not a single-task PR"
    if touched_tasks[0] in load_frozen_v01_ids():
        return False, "existing frozen v0.1 task-fix PR"
    task_toml = f"tasks/{touched_tasks[0]}/task.toml"
    if not any(
        f.get("filename") == task_toml and f.get("status", "added") in {"added", "renamed", "copied"}
        for f in files if isinstance(f, dict)
    ):
        return False, "repair of a task already merged into the PR base"

    if not force:
        missing_ev = _missing_pr_body_evidence(str(pr.get("body") or ""))
        if missing_ev:
            return False, f"missing mandatory PR-body evidence ({len(missing_ev)} item(s)); deferred to zero-API gate"
        if require_green_ci and not _has_green_pr_ci(repo, pr, env):
            return False, "CI is not green on current head SHA"
        if pr.get("requested_reviewers"):
            return False, "already has requested reviewers"
        reviews = gh_api_json(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100", env, paginate=True) or []
        author_low = str((pr.get("user") or {}).get("login") or "").lower()
        for r in reviews:  # type: ignore[union-attr]
            u = str((r.get("user") or {}).get("login") or "")
            if u and u.lower() != author_low and not u.endswith("[bot]") and r.get("state") in {"APPROVED", "CHANGES_REQUESTED"}:
                return False, "already has human review"
        comments = gh_api_json(f"repos/{repo}/issues/{pr_number}/comments?per_page=100", env, paginate=True) or []
        for c in comments:  # type: ignore[union-attr]
            if PRESCREEN_MARKER in str(c.get("body") or ""):
                return False, "already pre-screened once (anti-loop guarantee)"

    return True, "eligible"


def should_auto_close_reject(verdict: dict) -> bool:
    """Only auto-close high-confidence Reject verdicts backed by at least one substantive defect."""
    return select_ai_tier_label(verdict) == "ai:reject"


def extract_usage_summary(verdict: dict) -> dict | None:
    """Return a clean, secret-free token & USD usage dict from verdict['_usage']."""
    usage = verdict.get("_usage")
    if not isinstance(usage, dict) or not usage:
        return None
    in_tok = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
    out_tok = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    tot_tok = int(usage.get("total_tokens") or (in_tok + out_tok))
    if in_tok <= 0 and out_tok <= 0 and tot_tok <= 0 and "litellm_cost_usd" not in usage:
        return None
    exact = False
    usd = 0.0
    if usage.get("litellm_cost_usd") is not None:
        try:
            usd = float(usage["litellm_cost_usd"])
            exact = True
        except (TypeError, ValueError):
            pass
    if not exact:
        # Conservative public fallback estimate ($2.50/1M input, $10.00/1M output)
        usd = (in_tok * 2.5 + out_tok * 10.0) / 1_000_000.0
    return {
        "in": in_tok,
        "out": out_tok,
        "total": tot_tok,
        "usd": round(usd, 5),
        "exact": exact,
    }


def render_prescreen_comment(bundle: dict, verdict: dict) -> tuple[str, bool]:
    """Render a polite PR comment and return (markdown_body, is_bounce)."""
    author = bundle.get("author") or "contributor"
    head_sha = bundle.get("head_sha") or ""
    rec = str(verdict.get("recommendation") or "").upper()
    fixes = [x for x in (verdict.get("actionable_fixes") or []) if isinstance(x, dict)]
    raw_advisory = verdict.get("advisory_notes") or []
    advisory_lines: list[str] = []
    for ad in raw_advisory:
        if isinstance(ad, str) and ad.strip():
            advisory_lines.append(ad.strip())
        elif isinstance(ad, dict):
            rule = str(ad.get("rule_ref") or ad.get("rule") or ad.get("code") or "Advisory").strip()
            note = str(ad.get("note") or ad.get("issue") or ad.get("evidence") or "").strip()
            if note:
                advisory_lines.append(f"**{rule}:** {note}")
    eye_checks = [str(x).strip() for x in (verdict.get("human_eye_checks") or []) if str(x).strip()]
    tier = str(verdict.get("provisional_tier") or "-")
    closest = str(verdict.get("closest_v01_task") or "").strip()
    summary = str(verdict.get("one_line_summary") or "").strip()

    auto_close = should_auto_close_reject(verdict)
    is_bounce = ((rec == "BOUNCE_FOR_FIX") and bool(fixes)) or auto_close
    lines = [PRESCREEN_MARKER]
    if is_bounce and head_sha:
        lines.append(f"{BOUNCE_MARKER_PREFIX}{head_sha} -->")

    if is_bounce:
        if auto_close:
            lines.extend(
                [
                    f"Hi @{author}, thank you for submitting a task to VLE! "
                    "Our automated quality pre-screen flagged high-confidence acceptance blockers against `docs/TASK_DESIGN.md`:",
                    "",
                ]
            )
        else:
            lines.extend(
                [
                    f"Hi @{author}, thank you for contributing this task to VLE! "
                    "To help our volunteer reviewers focus on the raw media and scientific design, "
                    "we ran an automated initial checklist and found the following item(s) to address before reviewer assignment:",
                    "",
                ]
            )
        for idx, fx in enumerate(fixes, 1):
            rule = str(fx.get("rule_ref") or fx.get("rule") or fx.get("code") or "TASK_DESIGN.md").strip()
            loc = str(fx.get("location") or "").strip()
            issue = str(fx.get("issue") or fx.get("evidence") or fx.get("message") or "").strip().rstrip(".")
            how = str(fx.get("how_to_fix") or "").strip().rstrip(".")
            detail = f"{issue}. {how}." if (issue and how) else (f"{issue}." if issue else f"{how}.")
            loc_str = f" (`{loc}`)" if loc else ""
            lines.append(f"{idx}. **{rule}**{loc_str}: {detail}")
        if auto_close:
            lines.extend(
                [
                    "",
                    "Because this submission triggered a high-confidence rejection screen, we are closing this PR for now to keep the review queue focused. "
                    "**If this looks like a false positive or we overlooked evidence, please reply directly in this thread — a human maintainer will review it and reopen the PR right away.**",
                ]
            )
        else:
            lines.extend(
                [
                    "",
                    "This automated check runs **at most once per PR** (no automated rejection loops). "
                    "Once you push an updated commit—or reply below if any item looks mistaken or already addressed—this PR will automatically route to a human reviewer.",
                ]
            )
    else:
        lines.extend(
            [
                f"Automated pre-screen passed for `{head_sha[:7]}` (routing to human reviewer).",
                "",
            ]
        )

    if summary or advisory_lines or eye_checks or closest:
        lines.extend(
            [
                "",
                "<details>",
                f"<summary><strong>Reviewer Notes</strong> (provisional tier: <code>{tier}</code>)</summary>",
                "",
            ]
        )
        if summary:
            lines.append(f"- **Summary:** {summary}")
        if closest:
            lines.append(f"- **Closest v0.1 reference:** {closest}")
        if advisory_lines:
            lines.append("- **Advisory notes (human judgment):**")
            for item in advisory_lines:
                lines.append(f"  - {item}")
        if eye_checks:
            lines.append("- **Suggested human-eye media checks:**")
            for chk in eye_checks[:6]:
                lines.append(f"  - {chk}")
        usage_meta = extract_usage_summary(verdict)
        if usage_meta:
            cost_prefix = "$" if usage_meta["exact"] else "~$"
            lines.append(
                f"- **Pre-screen usage:** `{usage_meta['in']:,} in / {usage_meta['out']:,} out "
                f"({usage_meta['total']:,} tok · {cost_prefix}{usage_meta['usd']:.4f})`"
            )
        lines.extend(["", "</details>"])
    else:
        usage_meta = extract_usage_summary(verdict)

    if usage_meta:
        lines.append(
            f"<!-- vle-prescreen-usage: {json.dumps(usage_meta, separators=(',', ':'))} -->"
        )

    return "\n".join(lines).strip() + "\n", is_bounce


def select_ai_tier_label(verdict: dict) -> str:
    """Map AI verdict to an advisory `ai:*` label with a strict guard on `ai:reject`."""
    tier = str(verdict.get("provisional_tier") or "").strip().lower()
    conf = str(verdict.get("confidence") or "").strip().lower()
    fixes = [x for x in (verdict.get("actionable_fixes") or []) if isinstance(x, dict)]
    codes = {str(x.get("code") or "").strip() for x in fixes}

    if tier == "reject":
        # Keep `ai:reject` strictly aligned with auto-close eligibility so an
        # open PR never carries a label whose description states it was closed.
        if conf == "high" and bool(codes & SUBSTANTIVE_REJECT_CODES):
            return "ai:reject"
        return "ai:needs-fix" if fixes else "ai:borderline"
    if tier == "strong accept":
        return "ai:strong-accept" if not fixes else "ai:needs-fix"
    if tier == "borderline":
        return "ai:borderline" if not fixes else "ai:needs-fix"
    return "ai:needs-fix" if fixes else "ai:borderline"


def sync_ai_tier_label(
    repo: str,
    pr_number: int,
    target_label: str,
    current_labels: list[str],
    env: dict[str, str],
    dry_run: bool = False,
) -> None:
    """Apply exactly one advisory `ai:*` label without touching human queue/curation labels."""
    if target_label not in AI_TIER_LABELS:
        return
    if dry_run:
        print(f"PR #{pr_number}: [dry-run] would set label '{target_label}'", file=sys.stderr)
        return
    color, desc = AI_TIER_LABELS[target_label]
    try:
        gh_api_json(
            f"repos/{repo}/labels",
            env,
            method="POST",
            payload={"name": target_label, "color": color, "description": desc},
        )
    except Exception:
        pass  # label already exists or non-admin token without label-create scope

    from urllib.parse import quote

    for old in current_labels:
        if old in AI_TIER_LABELS and old != target_label:
            try:
                gh_api_json(
                    f"repos/{repo}/issues/{pr_number}/labels/{quote(old, safe='')}",
                    env,
                    method="DELETE",
                )
            except Exception:
                pass
    if target_label not in current_labels:
        try:
            gh_api_json(
                f"repos/{repo}/issues/{pr_number}/labels",
                env,
                method="POST",
                payload={"labels": [target_label]},
            )
        except Exception as exc:
            print(f"::warning::PR #{pr_number}: failed to add label '{target_label}': {exc}", file=sys.stderr)


def apply_prescreen_result(repo: str, bundle: dict, verdict: dict, env: dict[str, str], dry_run: bool = False) -> bool:
    """Post the pre-screen comment, sync the advisory `ai:*` tier label, and close high-confidence rejects."""
    body, is_bounce = render_prescreen_comment(bundle, verdict)
    pr_num = bundle["number"]
    tier_label = select_ai_tier_label(verdict)
    auto_close = should_auto_close_reject(verdict)
    action = "REJECT_CLOSE" if auto_close else ("BOUNCE" if is_bounce else "PASS")
    print(f"PR #{pr_num}: AI pre-screen -> {action} (label={tier_label})", file=sys.stderr)
    if not dry_run:
        gh_api_json(
            f"repos/{repo}/issues/{pr_num}/comments",
            env,
            method="POST",
            payload={"body": body},
        )
    sync_ai_tier_label(repo, pr_num, tier_label, list(bundle.get("labels") or []), env, dry_run=dry_run)
    if auto_close:
        if dry_run:
            print(f"PR #{pr_num}: [dry-run] would close PR (high-confidence ai:reject)", file=sys.stderr)
        else:
            gh_api_json(
                f"repos/{repo}/pulls/{pr_num}",
                env,
                method="PATCH",
                payload={"state": "closed"},
            )
    return is_bounce


def _strip_one_newline(text: str) -> str:
    if text.endswith("\r\n"):
        return text[:-2]
    if text.endswith("\n"):
        return text[:-1]
    return text


def truncate_text(raw: str, max_chars: int, *, head_tail: bool = False) -> str:
    """Truncate text to at most `max_chars` source characters without cutting mid-line.

    When `head_tail=True`, keeps ~60% from the start and ~40% from the end
    snapped to complete line boundaries so closing sections (`main()`,
    `reward.txt` writes, schemas, or PR checklists) remain visible, and inserts
    a concise marker with the omitted character count and 1-based line range.
    """
    if max_chars <= 0:
        return ""
    if len(raw) <= max_chars:
        return raw

    parts = raw.split("\n")
    lines = [p + "\n" for p in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    n_lines = len(lines)

    if head_tail and n_lines > 1:
        head_budget = max(1, (max_chars * 3) // 5)
        head_end = 0
        head_chars = 0
        while head_end < n_lines and head_chars + len(lines[head_end]) <= head_budget:
            head_chars += len(lines[head_end])
            head_end += 1

        tail_budget = max_chars - (head_chars if head_end > 0 else head_budget)
        min_tail = head_end if head_end > 0 else 1
        tail_start = n_lines
        tail_chars = 0
        while tail_start > min_tail and tail_chars + len(lines[tail_start - 1]) <= tail_budget:
            tail_start -= 1
            tail_chars += len(lines[tail_start])

        if head_end > 0 and tail_start < n_lines:
            head_text = _strip_one_newline("".join(lines[:head_end]))
            tail_text = "".join(lines[tail_start:])
            omitted_chars = len(raw) - head_chars - tail_chars
            first_omitted = head_end + 1
            last_omitted = tail_start
            line_note = (
                f"line {first_omitted} omitted"
                if first_omitted == last_omitted
                else f"lines {first_omitted}-{last_omitted} omitted"
            )
            return f"{head_text}\n...[truncated {omitted_chars} chars; {line_note}]...\n{tail_text}"

        if head_end == 0 and tail_start < n_lines:
            omitted_chars = len(raw) - head_budget - tail_chars
            tail_text = "".join(lines[tail_start:])
            return f"{raw[:head_budget]}\n...[truncated {omitted_chars} chars]...\n{tail_text}"

    head_end = 0
    head_chars = 0
    while head_end < n_lines and head_chars + len(lines[head_end]) <= max_chars:
        head_chars += len(lines[head_end])
        head_end += 1

    if head_end > 0:
        head_text = _strip_one_newline("".join(lines[:head_end]))
        omitted_chars = len(raw) - head_chars
        first_omitted = head_end + 1
        line_note = (
            f"line {first_omitted} omitted"
            if first_omitted == n_lines
            else f"lines {first_omitted}-{n_lines} omitted"
        )
        return f"{head_text}\n...[truncated {omitted_chars} chars; {line_note}]..."

    if head_tail:
        head_budget = max(1, (max_chars * 3) // 5)
        tail_budget = max_chars - head_budget
        if tail_budget > 0:
            omitted_chars = len(raw) - head_budget - tail_budget
            return f"{raw[:head_budget]}\n...[truncated {omitted_chars} chars]...\n{raw[len(raw) - tail_budget:]}"
    return f"{raw[:max_chars]}\n...[truncated {len(raw) - max_chars} chars]..."


def fetch_github_file_text(
    repo: str,
    path: str,
    ref: str,
    env: dict[str, str],
    max_chars: int = MAX_TEXT_CHARS,
    *,
    head_tail: bool = True,
) -> str:
    try:
        obj = gh_api_json(f"repos/{repo}/contents/{path}?ref={ref}", env)
        if isinstance(obj, dict) and obj.get("content"):
            raw = base64.b64decode(obj["content"]).decode("utf-8", errors="replace")
            return truncate_text(raw, max_chars, head_tail=head_tail)
    except Exception:
        pass
    return ""


def fetch_github_raw_bytes(download_url: str, env: dict[str, str], max_bytes: int = MAX_MEDIA_DOWNLOAD_BYTES) -> bytes | None:
    if not download_url:
        return None
    try:
        proc = subprocess.run(
            ["curl", "-fsSL", "--max-time", "25", download_url],
            env=env,
            capture_output=True,
            check=True,
        )
        if len(proc.stdout) <= max_bytes:
            return proc.stdout
    except Exception:
        pass
    return None


def same_domain_summary(task_id: str) -> str:
    prefix = task_id.split("-")[0]
    lines: list[str] = []
    if REGISTRY_PATH.is_file():
        try:
            reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
            frozen = reg.get("releases", {}).get("v0.1", {}).get("tasks", {})
            for tid in sorted(frozen):
                if tid.startswith(f"{prefix}-"):
                    tpath = REPO_ROOT / "tasks" / tid / "task.toml"
                    desc = ""
                    cap = ""
                    if tpath.is_file():
                        try:
                            cfg = tomllib.loads(tpath.read_text(encoding="utf-8"))
                            desc = str(cfg.get("task", {}).get("description", "")).strip()[:80]
                            cap = str(cfg.get("metadata", {}).get("capability", "")).strip()
                        except Exception:
                            pass
                    lines.append(f"- {tid} ({cap}): {desc}")
        except Exception:
            pass
    return "\n".join(lines[:20]) or "(no existing v0.1 tasks in this domain prefix)"


def collect_pr_bundle(repo: str, pr_number: int, env: dict[str, str], include_media: bool = True) -> dict:
    pr = gh_api_json(f"repos/{repo}/pulls/{pr_number}", env)
    assert isinstance(pr, dict), f"PR #{pr_number} not found"
    head_sha = (pr.get("head") or {}).get("sha") or ""
    files = gh_api_json(f"repos/{repo}/pulls/{pr_number}/files?per_page=100", env, paginate=True) or []
    filenames = [f["filename"] for f in files]  # type: ignore[index]
    active_filenames = [f["filename"] for f in files if f.get("status") != "removed"]  # type: ignore[index]
    touched_tasks = sorted({fn.split("/")[1] for fn in filenames if fn.startswith("tasks/") and len(fn.split("/")) >= 3})
    task_id = touched_tasks[0] if len(touched_tasks) == 1 else ""

    # Real human review summary (for calibration benchmarking)
    reviews = gh_api_json(f"repos/{repo}/pulls/{pr_number}/reviews?per_page=100", env, paginate=True) or []
    author_low = ((pr.get("user") or {}).get("login") or "").lower()
    human_reviews: dict[str, dict] = {}
    for r in reviews:  # type: ignore[union-attr]
        u = (r.get("user") or {}).get("login") or ""
        st = r.get("state") or ""
        if not u or u.lower() == author_low or u.endswith("[bot]"):
            continue
        if st in {"APPROVED", "CHANGES_REQUESTED"}:
            human_reviews[u] = {"state": st, "body": (r.get("body") or "")[:300]}
        elif st == "DISMISSED":
            human_reviews.pop(u, None)

    file_texts: dict[str, str] = {}
    media_notes: list[str] = []
    sheet_b64: str | None = None

    if task_id:
        base_prefix = f"tasks/{task_id}/"
        key_file_caps = [
            (f"{base_prefix}task.toml", MAX_AUX_TEXT_CHARS),
            (f"{base_prefix}instruction.md", MAX_TEXT_CHARS),
            (f"{base_prefix}tests/evaluate.py", MAX_EVALUATE_CHARS),
            (f"{base_prefix}tests/test.sh", 1800),
            (f"{base_prefix}solution/solve.sh", 2200),
            (f"{base_prefix}environment/Dockerfile", 1800),
            (f"{base_prefix}NOTICE", 1500),
        ]
        authoring_candidates = [
            fn for fn in active_filenames
            if fn.startswith(f"{base_prefix}authoring/")
            and Path(fn).suffix.lower() in {".md", ".txt", ".json", ".log", ".yaml", ".yml"}
            and not any(skip in Path(fn).name.lower() for skip in ("manifest", "answer", "oracle", "trace"))
        ]
        # Prioritize frontier-eval / runs / diagnostic logs alongside provenance & README.
        eval_tokens = ("runs", "xhigh", "blind", "eval", "trial", "diagnostic", "baseline", "audit")
        doc_tokens = ("provenance", "readme", "report")
        authoring_files = sorted(
            authoring_candidates,
            key=lambda fn: (
                0 if any(tok in fn.lower() for tok in eval_tokens)
                else (1 if any(tok in fn.lower() for tok in doc_tokens) else 2),
                fn,
            ),
        )[:MAX_AUTHORING_FILES]
        for path, cap in key_file_caps:
            if path in active_filenames:
                txt = fetch_github_file_text(repo, path, head_sha, env, max_chars=cap)
                if txt:
                    file_texts[path] = txt
        # Also inspect the primary algorithmic solution script (if solve.sh delegates to
        # solution/*.py) so AI pre-screen can detect generic classical CV/ML templates.
        solution_py_files = sorted(
            fn for fn in active_filenames
            if fn.startswith(f"{base_prefix}solution/") and Path(fn).suffix.lower() == ".py"
        )[:1]
        for path in solution_py_files:
            txt = fetch_github_file_text(repo, path, head_sha, env, max_chars=3000)
            if txt:
                file_texts[path] = txt
        for path in authoring_files:
            if path in active_filenames:
                txt = fetch_github_file_text(repo, path, head_sha, env, max_chars=MAX_AUTHORING_CHARS)
                if txt:
                    file_texts[path] = txt

        # Expose complete authoring/ file manifest (excluding deleted files) so
        # rubric Gate 3 can verify whether simulation/synthetic tasks ship
        # reproducible generation scripts without false positives on truncation.
        script_exts = {".py", ".sh", ".ipynb", ".m", ".jl", ".r", ".cpp", ".c", ".js", ".ts", ".blend"}
        all_authoring_files = sorted(
            (
                fn[len(f"{base_prefix}authoring/"):]
                for fn in active_filenames
                if fn.startswith(f"{base_prefix}authoring/")
            ),
            key=lambda rel: (0 if Path(rel).suffix.lower() in script_exts else 1, rel),
        )
        if all_authoring_files:
            if len(all_authoring_files) <= 15:
                listed_auth = ", ".join(all_authoring_files)
                completeness = "complete"
            else:
                listed_auth = (
                    ", ".join(all_authoring_files[:15])
                    + f", ... (+{len(all_authoring_files) - 15} more)"
                )
                completeness = "truncated; do not bounce for missing_simulation_repro_script solely from this truncated list"
            media_notes.append(
                f"Authoring directory files ({len(all_authoring_files)}, {completeness}): {listed_auth}"
            )
        else:
            media_notes.append("Authoring directory files (0, complete): none")

        # Optional 3x3 contact sheet or sample image from PR assets
        asset_files = [fn for fn in active_filenames if fn.startswith(f"{base_prefix}environment/assets/")]
        sidecar_exts = {".json", ".csv", ".tsv", ".txt", ".yaml", ".yml", ".xml", ".npz", ".npy", ".geojson"}
        sidecar_assets = sorted(
            fn[len(f"{base_prefix}environment/assets/"):]
            for fn in asset_files
            if Path(fn).suffix.lower() in sidecar_exts
        )
        media_notes.append(f"Git-committed asset files ({len(asset_files)}): {', '.join(Path(x).name for x in asset_files[:10])}")
        if sidecar_assets:
            listed_sc = ", ".join(sidecar_assets[:10])
            if len(sidecar_assets) > 10:
                listed_sc += f", ... (+{len(sidecar_assets) - 10} more)"
            media_notes.append(
                f"Sidecar non-media asset files ({len(sidecar_assets)}): {listed_sc} "
                "(check for 0-pixel metadata/geometry-only shortcuts)"
            )
        if include_media and asset_files:
            ffmpeg = shutil.which("ffmpeg")
            ffprobe = shutil.which("ffprobe")
            vids = [fn for fn in asset_files if Path(fn).suffix.lower() in VIDEO_SUFFIXES]
            imgs = [fn for fn in asset_files if Path(fn).suffix.lower() in IMAGE_SUFFIXES]
            target_media = vids[0] if vids else (imgs[0] if imgs else None)
            if target_media:
                try:
                    meta = gh_api_json(f"repos/{repo}/contents/{target_media}?ref={head_sha}", env)
                    dl_url = meta.get("download_url") if isinstance(meta, dict) else None
                    size_b = int(meta.get("size", 0)) if isinstance(meta, dict) else 0
                    if dl_url and size_b <= MAX_MEDIA_DOWNLOAD_BYTES:
                        raw = fetch_github_raw_bytes(dl_url, env)
                        if raw:
                            with tempfile.TemporaryDirectory() as td:
                                mp = Path(td) / Path(target_media).name
                                mp.write_bytes(raw)
                                if target_media in vids and ffmpeg and ffprobe:
                                    info = pm.ffprobe_info(ffprobe, mp) or {}
                                    dur = float((info.get("format") or {}).get("duration") or 0.0)
                                    mscore = pm.motion_score(ffmpeg, mp, dur)
                                    sheet_p = Path(td) / "sheet.jpg"
                                    if pm.build_contact_sheet(ffmpeg, mp, dur, sheet_p):
                                        sheet_b64 = base64.b64encode(sheet_p.read_bytes()).decode("ascii")
                                        media_notes.append(
                                            f"Rendered 3x3 contact sheet (first + 7 interior + final frame) for {mp.name}: dur={dur:.2f}s, motion={f'{mscore:.2f}/255' if mscore is not None else 'n/a'}"
                                        )
                                elif target_media in imgs:
                                    # Resize single sample image to <= 768px JPEG for low token cost
                                    if ffmpeg:
                                        out_jpg = Path(td) / "sample.jpg"
                                        r = subprocess.run(
                                            [ffmpeg, "-y", "-v", "error", "-i", str(mp), "-vf", "scale='min(768,iw)':-2", "-q:v", "4", str(out_jpg)],
                                            capture_output=True,
                                            timeout=15,
                                        )
                                        if r.returncode == 0 and out_jpg.is_file():
                                            sheet_b64 = base64.b64encode(out_jpg.read_bytes()).decode("ascii")
                                            media_notes.append(f"Attached resized sample image: {mp.name} ({size_b/1024:.1f} KiB)")
                                    elif size_b <= 1_500_000:
                                        sheet_b64 = base64.b64encode(raw).decode("ascii")
                                        media_notes.append(f"Attached sample image: {mp.name} ({size_b/1024:.1f} KiB)")
                except Exception as exc:
                    media_notes.append(f"Media preview skipped ({exc})")

    return {
        "number": pr_number,
        "title": pr.get("title") or "",
        "author": (pr.get("user") or {}).get("login") or "",
        "url": pr.get("html_url") or "",
        "head_sha": head_sha,
        "labels": [l["name"] for l in (pr.get("labels") or [])],
        "body": truncate_text(pr.get("body") or "", MAX_BODY_CHARS, head_tail=True),
        "task_id": task_id,
        "touched_tasks": touched_tasks,
        "file_texts": file_texts,
        "media_notes": media_notes,
        "sheet_b64": sheet_b64,
        "same_domain_v01": same_domain_summary(task_id) if task_id else "",
        "human_reviews": human_reviews,
    }


def extract_json_text(raw: str) -> str:
    s = (raw or "").strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)```", s, re.S | re.I)
    if m:
        s = m.group(1).strip()
    if s.startswith("{"):
        return s
    i, j = s.find("{"), s.rfind("}")
    if i != -1 and j > i:
        return s[i : j + 1]
    return s


def call_openai_chat(
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    env: dict[str, str],
    json_mode: bool = True,
    reasoning_effort: str = "low",
) -> dict:
    url = base_url.rstrip("/")
    if not url.endswith("/chat/completions"):
        if not url.endswith("/v1"):
            url += "/v1"
        url += "/chat/completions"

    bare_model = model.split("/")[-1].lower()
    is_reasoning = bool(re.match(r"^(?:o[134]|gpt-[56])", bare_model))

    def _post(payload: dict) -> tuple[dict, dict[str, str]]:
        with tempfile.NamedTemporaryFile("w+", suffix=".hdr", delete=False) as hf:
            hdr_path = hf.name
        with tempfile.NamedTemporaryFile("w+", suffix=".cfg", delete=False) as cf:
            cfg_path = cf.name
            os.chmod(cfg_path, 0o600)
            safe_url = url.replace("\\", "\\\\").replace('"', '\\"')
            safe_key = api_key.replace("\\", "\\\\").replace('"', '\\"')
            cf.write(f'url = "{safe_url}"\n')
            cf.write(f'header = "Authorization: Bearer {safe_key}"\n')
            cf.write('header = "Content-Type: application/json"\n')
        try:
            proc = subprocess.run(
                [
                    "curl",
                    "-sS",
                    "--max-time",
                    "120",
                    "-D",
                    hdr_path,
                    "-X",
                    "POST",
                    "-K",
                    cfg_path,
                    "--data-binary",
                    "@-",
                ],
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                env=env,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"LLM gateway request failed (curl exit {proc.returncode})")
            hdrs: dict[str, str] = {}
            for ln in Path(hdr_path).read_text(encoding="utf-8", errors="ignore").splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    hdrs[k.strip().lower()] = v.strip()
            return json.loads(proc.stdout), hdrs
        finally:
            for p in (hdr_path, cfg_path):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    body: dict = {"model": model, "messages": messages}
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    if is_reasoning:
        body["max_completion_tokens"] = 2500
        eff = (reasoning_effort or "").strip().lower()
        if eff in {"low", "medium", "high"}:
            body["reasoning_effort"] = eff
    else:
        body["temperature"] = 0.1
        body["max_tokens"] = 2000

    resp, resp_hdrs = _post(body)
    if "error" in resp:
        retried = False
        if "reasoning_effort" in body and "reasoning_effort" in str(resp["error"]).lower():
            body.pop("reasoning_effort", None)
            retried = True
        if json_mode and "response_format" in body:
            body.pop("response_format", None)
            retried = True
        if "max_completion_tokens" in body and "max_completion_tokens" in str(resp["error"]):
            body["max_tokens"] = body.pop("max_completion_tokens")
            retried = True
        if retried:
            resp, resp_hdrs = _post(body)
    if "error" in resp:
        raise RuntimeError(f"API error ({model}): {resp['error']}")
    content = resp["choices"][0]["message"]["content"]
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    usage = dict(resp.get("usage") or {})
    cost_hdr = resp_hdrs.get("x-litellm-response-cost")
    if cost_hdr is not None:
        try:
            usage["litellm_cost_usd"] = float(cost_hdr)
        except ValueError:
            pass
    return {"content": extract_json_text(str(content)), "usage": usage}


def run_blind_probe(bundle: dict, api_key: str, base_url: str, blind_model: str, env: dict[str, str]) -> str:
    if not blind_model or blind_model.strip().lower() in {"skip", "none", "off", "false"}:
        return "(blind probe skipped by configuration)"
    task_id = bundle["task_id"]
    instr = bundle["file_texts"].get(f"tasks/{task_id}/instruction.md", "")
    if not instr:
        return "(no instruction.md available)"
    msgs = [
        {
            "role": "system",
            "content": (
                "You are running a BLIND TEXT-ONLY shortcut test on a visual benchmark task. "
                "You have NO access to images, videos, or audio. Try your best to produce a valid "
                "JSON answer strictly following the schema in the prompt using only text clues/priors. "
                "Return ONLY the JSON object."
            ),
        },
        {"role": "user", "content": truncate_text(instr, 6000, head_tail=True)},
    ]
    try:
        res = call_openai_chat(api_key, base_url, blind_model, msgs, env, json_mode=True)
        return truncate_text(res["content"], 1800)
    except Exception as exc:
        print(f"::warning::Blind probe failed ({blind_model}): {exc}; continuing with 5-pillar review.", file=sys.stderr)
        return f"(blind probe skipped due to model error: {blind_model})"


def run_five_pillar_review(
    bundle: dict,
    rubric_text: str,
    blind_output: str,
    api_key: str,
    base_url: str,
    review_model: str,
    env: dict[str, str],
    legacy_gt_advisory: bool = False,
    reasoning_effort: str = "low",
) -> dict:
    parts = [
        f"# Pull Request #{bundle['number']}: {bundle['title']}",
        f"- Author: @{bundle['author']}",
        f"- Task ID: {bundle['task_id'] or '(multiple/none)'}",
        f"- Labels: {bundle['labels']}",
        f"- Media Notes:\n" + "\n".join(f"  - {m}" for m in bundle["media_notes"]),
        "",
        "## PR Description",
        bundle["body"] or "(empty)",
        "",
        "## Existing Frozen v0.1 Tasks in Same Domain (for §1.3 Originality Comparison)",
        bundle["same_domain_v01"],
        "",
        "## Blind Text-Only Probe Output (0 images, 0 video)",
        blind_output,
        "",
        "## Submitted Task Files",
    ]
    for fn, txt in bundle["file_texts"].items():
        parts.append(f"### File: `{fn}`\n```\n{txt}\n```")

    user_text = "\n".join(parts)
    if legacy_gt_advisory:
        user_text += (
            "\n\nNOTE: This PR was opened BEFORE `Ground Truth Provenance` was added as a separate PR template bullet. "
            "Do NOT put `missing_or_subjective_gt_provenance` in `actionable_fixes` merely for omitting that bullet "
            "unless subjective guessing or LLM pseudo-labeling is evident."
        )

    user_content: list[dict] = [{"type": "text", "text": user_text}]
    if bundle.get("sheet_b64"):
        user_content.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{bundle['sheet_b64']}",
                    "detail": "low",
                },
            }
        )

    sys_prompt = (
        "You are the strict, fair automated pre-screen reviewer for Vision's Last Exam (VLE). "
        "Follow the exact rubric below. When a concrete Part A gate fails—backed by evidence in the PR "
        "description, task files, authoring manifest, or attached 3x3 keyframe sheet—prefer `BOUNCE_FOR_FIX` "
        "with polite, specific `actionable_fixes` so the author hardens or justifies the PR before consuming "
        "a human reviewer slot; keep subjective curation taste in `advisory_notes` and `human_eye_checks`. "
        "Return strictly valid JSON matching the schema.\n\n"
        + rubric_text
    )
    res = call_openai_chat(
        api_key,
        base_url,
        review_model,
        [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_content}],
        env,
        json_mode=True,
        reasoning_effort=reasoning_effort,
    )
    parsed = json.loads(res["content"])
    parsed["_usage"] = res["usage"]
    return parsed


def format_human_verdict(human_reviews: dict[str, dict]) -> str:
    if not human_reviews:
        return "UNREVIEWED"
    states = [v["state"] for v in human_reviews.values()]
    who = ", ".join(f"@{u}:{'✅' if v['state']=='APPROVED' else '❌'}" for u, v in human_reviews.items())
    if "CHANGES_REQUESTED" in states:
        return f"CHANGES ({who})"
    if "APPROVED" in states:
        return f"APPROVED ({who})"
    return who


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--prs", type=int, nargs="+", help="PR number(s) to pre-screen")
    ap.add_argument("--ci-head-sha", default="", help="Lookup unique open PR from fork CI head SHA")
    ap.add_argument("--ci-head-repo", default="", help="Fork repository full_name for --ci-head-sha lookup")
    ap.add_argument("--ci-head-ref", default="", help="Fork branch name for --ci-head-sha lookup")
    ap.add_argument("--blind-model", default=os.environ.get("VLE_BLIND_MODEL", "gpt-4o-mini"))
    ap.add_argument("--review-model", default=os.environ.get("VLE_REVIEW_MODEL", "gpt-4o"))
    ap.add_argument("--reasoning-effort", default=os.environ.get("VLE_REASONING_EFFORT", "low"))
    ap.add_argument("--base-url", default=os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    ap.add_argument("--skip-blind", action="store_true", help="Skip blind text-only probe")
    ap.add_argument("--no-media", action="store_true", help="Skip downloading media / 3x3 sheet")
    ap.add_argument("--legacy-gt-advisory", action="store_true", help="Treat missing GT bullet on older PRs as advisory")
    ap.add_argument("--check-eligible", action="store_true", help="Exit 0 iff target PR is eligible for --apply (no LLM call)")
    ap.add_argument("--require-green-ci", action="store_true", help="Require completed success ci.yml run on current head SHA in eligibility check")
    ap.add_argument("--apply", action="store_true", help="Post idempotent pre-screen comment (max 1 automated bounce per PR)")
    ap.add_argument("--force", action="store_true", help="Bypass anti-loop guard when used with --apply")
    ap.add_argument("--dry-run", action="store_true", help="Run LLM and print rendered action without posting to GitHub")
    ap.add_argument("--calibrate", action="store_true", help="Print AI vs. Human calibration comparison table")
    ap.add_argument("--out-json", type=Path, default=Path(tempfile.gettempdir()) / "vle-prescreen" / "calibration_report.json")
    args = ap.parse_args()

    env = clean_env()
    target_prs: list[int] = list(args.prs or [])
    if not target_prs:
        if args.ci_head_sha and args.ci_head_repo and args.ci_head_ref:
            found = lookup_unique_open_pr(args.repo, args.ci_head_sha, args.ci_head_repo, args.ci_head_ref, env)
            if found is None:
                print("No unique open PR associated with this CI head; skipping AI pre-screen.", file=sys.stderr)
                return 0
            target_prs = [found]
        else:
            ap.error("--prs is required unless --ci-head-sha/--ci-head-repo/--ci-head-ref are provided")

    if args.check_eligible:
        any_eligible = False
        for num in target_prs:
            ok, reason = check_apply_eligibility(
                args.repo, num, env, force=args.force, require_green_ci=args.require_green_ci
            )
            print(f"PR #{num}: eligible={ok} ({reason})", file=sys.stderr)
            if ok:
                any_eligible = True
        return 0 if any_eligible else 2

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        ap.error("OPENAI_API_KEY environment variable is required.")

    rubric_text = RUBRIC_PATH.read_text(encoding="utf-8")
    results = []

    skip_blind = args.skip_blind or os.environ.get("VLE_SKIP_BLIND", "").strip().lower() in {"1", "true", "yes"}
    for num in target_prs:
        if args.apply:
            ok, reason = check_apply_eligibility(
                args.repo, num, env, force=args.force, require_green_ci=args.require_green_ci
            )
            if not ok:
                print(f"PR #{num}: skipping AI pre-screen ({reason})", file=sys.stderr)
                continue
        print(f"--- Pre-screening PR #{num} ---", file=sys.stderr)
        bundle = collect_pr_bundle(args.repo, num, env, include_media=not args.no_media)
        blind_out = "(skipped)" if skip_blind else run_blind_probe(bundle, api_key, args.base_url, args.blind_model, env)
        verdict = run_five_pillar_review(
            bundle,
            rubric_text,
            blind_out,
            api_key,
            args.base_url,
            args.review_model,
            env,
            legacy_gt_advisory=args.legacy_gt_advisory,
            reasoning_effort=args.reasoning_effort,
        )
        bounced = False
        if args.apply:
            bounced = apply_prescreen_result(args.repo, bundle, verdict, env, dry_run=args.dry_run)
        results.append(
            {
                "pr": num,
                "task_id": bundle["task_id"],
                "title": bundle["title"],
                "author": bundle["author"],
                "human": format_human_verdict(bundle["human_reviews"]),
                "human_raw": bundle["human_reviews"],
                "blind_preview": blind_out[:400],
                "ai": verdict,
                "applied_bounce": bounced,
            }
        )

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.calibrate:
        print("\n| PR | Task | Human Verdict | AI Decision | AI Tier | Actionable Fixes |")
        print("| :--- | :--- | :--- | :--- | :--- | :--- |")
        fp = 0
        human_ok = 0
        tp = 0
        human_bad = 0
        for r in results:
            ai = r["ai"]
            dec = ai.get("recommendation", "?")
            tier = ai.get("provisional_tier", "?")
            codes = [x.get("code", "?") for x in (ai.get("actionable_fixes") or [])]
            h = r["human"]
            if h.startswith("APPROVED"):
                human_ok += 1
                if dec == "BOUNCE_FOR_FIX":
                    fp += 1
            elif h.startswith("CHANGES"):
                human_bad += 1
                if dec == "BOUNCE_FOR_FIX":
                    tp += 1
            print(f"| #{r['pr']} | `{r['task_id']}` | {h} | `{dec}` | `{tier}` | {', '.join(codes) or 'none'} |")
        print(f"\nCalibration Summary: Human-Approved FP={fp}/{human_ok} | Human-Rejected Catch={tp}/{human_bad}")
        print(f"Full JSON report saved to: {args.out_json}")
    else:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
