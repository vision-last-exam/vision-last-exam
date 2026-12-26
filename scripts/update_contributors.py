#!/usr/bin/env python3
"""Generate or verify the public multi-track attribution ledger (CONTRIBUTORS.md).

Run post-merge (`python3 scripts/update_contributors.py`) to refresh:
1. Core Team & Maintainers (preserved between manual HTML markers)
2. Domain Reviewers (synced from .github/reviewers.toml)
3. Task Authors — v0.2+ Staged & Released (from tasks/*/task.toml + Git commit metadata,
   applying the 1.0 primary / 0.25 same-source variant / 1.5 per-source cap scoring rule)
4. Auditors, Task Fixers & Infrastructure Contributors (from merged (#PR) commits on main)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "registry.json"
REVIEWERS_PATH = REPO_ROOT / ".github" / "reviewers.toml"
CONTRIBUTORS_PATH = REPO_ROOT / "CONTRIBUTORS.md"
REPO_URL = "https://github.com/vision-last-exam/vision-last-exam"

CORE_BEGIN = "<!-- BEGIN CORE TEAM -->"
CORE_END = "<!-- END CORE TEAM -->"

DEFAULT_CORE_BLOCK = """<!-- BEGIN CORE TEAM -->
_Core team roster & institutional affiliations to be finalized prior to `v0.2` publication._
<!-- END CORE TEAM -->"""

# Internal maintainers excluded from the external Auditors/Fixers & Infra table
CORE_LOGINS = {
    "tongxuluo",
    "bijiaxihh",
    "yihdu",
    "yihang du",
    "1ke-ji",
    "ke ji",
    "jike",
    "wangrongsheng",
    "ciwei6107563",
}

PR_NUM_RE = re.compile(r"\(#(\d+)\)\s*$")
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$")

PRIMARY_POINTS = 1.0
VARIANT_POINTS = 0.25
PER_SOURCE_CAP = 1.5


def compute_author_task_points(task_sources: list[tuple[str, str]]) -> float:
    """Compute qualifying points for one author's tasks given [(task_id, source_key), ...].

    Independent unique source -> 1.0 pt; additional variants from the same
    (source_platform, source_id) -> 0.25 pt each, capped at 1.5 pts per source.
    """
    by_source: dict[str, int] = defaultdict(int)
    for idx, (tid, src_key) in enumerate(sorted(task_sources)):
        key = src_key if src_key else f"__unique__:{tid}:{idx}"
        by_source[key] += 1
    total = 0.0
    for count in by_source.values():
        pts = PRIMARY_POINTS + max(0, count - 1) * VARIANT_POINTS
        total += min(PER_SOURCE_CAP, pts)
    return round(total, 2)


def load_v01_ids() -> set[str]:
    if not REGISTRY_PATH.is_file():
        return set()
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return set(data.get("releases", {}).get("v0.1", {}).get("tasks", {}).keys())


def parse_github_login(name: str, email: str) -> str:
    m = NOREPLY_RE.match(email.strip())
    if m:
        return m.group(1)
    if " " not in name.strip():
        return name.strip()
    return ""


def collect_merged_prs() -> list[dict]:
    try:
        raw = subprocess.check_output(
            ["git", "log", "--reverse", "--format=%H|%an|%ae|%s"],
            cwd=REPO_ROOT,
            text=True,
        )
    except Exception:
        return []

    records: list[dict] = []
    for line in raw.splitlines():
        parts = line.split("|", 3)
        if len(parts) != 4:
            continue
        sha, aname, aemail, subj = parts
        m = PR_NUM_RE.search(subj)
        if not m:
            continue
        pr_num = int(m.group(1))
        login = parse_github_login(aname, aemail)
        try:
            changed = subprocess.check_output(
                ["git", "diff-tree", "--no-commit-id", "--name-status", "-r", sha],
                cwd=REPO_ROOT,
                text=True,
            ).splitlines()
        except Exception:
            changed = []
        records.append(
            {
                "sha": sha,
                "pr": pr_num,
                "name": aname.strip(),
                "login": login,
                "subject": subj.strip(),
                "changes": changed,
            }
        )
    return records


def extract_core_block() -> str:
    if CONTRIBUTORS_PATH.is_file():
        cur = CONTRIBUTORS_PATH.read_text(encoding="utf-8")
        if CORE_BEGIN in cur and CORE_END in cur:
            s = cur.index(CORE_BEGIN)
            e = cur.index(CORE_END) + len(CORE_END)
            return cur[s:e]
    return DEFAULT_CORE_BLOCK


def build_domain_reviewers_section() -> list[str]:
    lines = ["## Domain Reviewers", ""]
    if not REVIEWERS_PATH.is_file():
        lines.append("_Configured in `.github/reviewers.toml`._\n")
        return lines
    cfg = tomllib.loads(REVIEWERS_PATH.read_text(encoding="utf-8"))
    by_user: dict[str, list[str]] = defaultdict(list)
    for dom, users in sorted((cfg.get("domains") or {}).items()):
        for u in users:
            if u and dom not in by_user[u]:
                by_user[u].append(dom)
    for u in cfg.get("default") or []:
        if u and u not in by_user:
            by_user[u] = []
    if not by_user:
        lines.append("_Pending domain reviewer onboarding._\n")
        return lines
    lines.extend(["| Reviewer | Assigned Domains |", "| :--- | :--- |"])
    for u in sorted(by_user, key=str.lower):
        doms = ", ".join(f"`{d}-*`" for d in by_user[u]) if by_user[u] else "Default pool"
        lines.append(f"| [@{u}](https://github.com/{u}) | {doms} |")
    lines.append("")
    return lines


def build_task_authors_and_fixers(v01_ids: set[str], merged_prs: list[dict]) -> tuple[list[str], list[str]]:
    # Map added post-v0.1 task -> (login, name, pr_num)
    added_task_pr: dict[str, tuple[str, str, int]] = {}
    fix_prs_by_user: dict[str, dict] = {}

    for rec in merged_prs:
        login = rec["login"]
        key = (login or rec["name"]).lower()
        touched_tasks: set[str] = set()
        added_tomls: set[str] = set()
        touches_infra = False
        for ch in rec["changes"]:
            cols = ch.split("\t")
            status = cols[0]
            for path in cols[1:]:
                segs = path.split("/")
                if len(segs) >= 3 and segs[0] == "tasks":
                    tid = segs[1]
                    touched_tasks.add(tid)
                    if status.startswith("A") and segs[2] == "task.toml" and tid not in v01_ids:
                        added_tomls.add(tid)
                else:
                    touches_infra = True

        for tid in added_tomls:
            added_task_pr[tid] = (login, rec["name"], rec["pr"])

        if key in CORE_LOGINS or (login and login.lower() in CORE_LOGINS):
            continue

        is_task_fix = any(tid in v01_ids for tid in touched_tasks) and not added_tomls
        if is_task_fix or (touches_infra and not added_tomls):
            entry = fix_prs_by_user.setdefault(
                key,
                {"login": login, "name": rec["name"], "fix_prs": [], "infra_prs": []},
            )
            if is_task_fix and rec["pr"] not in entry["fix_prs"]:
                entry["fix_prs"].append(rec["pr"])
            if touches_infra and not added_tomls and rec["pr"] not in entry["infra_prs"]:
                entry["infra_prs"].append(rec["pr"])

    # Scan post-v0.1 tasks on disk
    authors: dict[str, dict] = {}
    for toml_p in sorted((REPO_ROOT / "tasks").glob("*/task.toml")):
        tid = toml_p.parent.name
        if tid in v01_ids:
            continue
        try:
            cfg = tomllib.loads(toml_p.read_text(encoding="utf-8"))
        except Exception:
            continue
        meta = cfg.get("metadata", {})
        git_login, git_name, pr_num = added_task_pr.get(tid, ("", "", 0))
        login = str(meta.get("author_github", "")).strip().lstrip("@") or git_login
        disp_name = str(meta.get("author_name", "")).strip() or git_name or login or "Contributor"
        org = str(meta.get("author_organization", "")).strip() or "-"
        profile = str(meta.get("author_profile", "")).strip()
        plat = str(meta.get("source_platform", "")).strip().lower()
        sid = str(meta.get("source_id", "")).strip()
        src_key = f"{plat}:{sid}" if (plat and sid and sid.lower() not in {"synthetic", "original", "n/a"}) else ""

        akey = (login or disp_name).lower()
        aentry = authors.setdefault(
            akey,
            {"login": login, "name": disp_name, "org": org, "profile": profile, "tasks": [], "sources": []},
        )
        label = f"`{tid}` ([#{pr_num}]({REPO_URL}/pull/{pr_num}))" if pr_num else f"`{tid}`"
        aentry["tasks"].append(label)
        aentry["sources"].append((tid, src_key))

    task_lines = ["## Task Authors (`v0.2+`)", ""]
    if not authors:
        task_lines.append("_Community `v0.2+` task contributions will be listed here automatically as task PRs merge._\n")
    else:
        task_lines.extend(
            [
                "| Contributor | Affiliation | Accepted / Staged Tasks | Qualifying Points |",
                "| :--- | :--- | :--- | :---: |",
            ]
        )
        ranked = sorted(
            authors.values(),
            key=lambda x: (-compute_author_task_points(x["sources"]), x["name"].lower()),
        )
        for a in ranked:
            pts = compute_author_task_points(a["sources"])
            who = f"[{a['name']}](https://github.com/{a['login']}) (`@{a['login']}`)" if a["login"] else a["name"]
            if a["profile"]:
                who += f" · [Profile]({a['profile']})"
            task_lines.append(f"| {who} | {a['org']} | {', '.join(a['tasks'])} | `{pts:.2f}` |")
        task_lines.append("")

    fixer_lines = ["## Benchmark Auditors, Task Fixers & Infrastructure Contributors", ""]
    if not fix_prs_by_user:
        fixer_lines.append("_No external audit or infrastructure PRs recorded yet._\n")
    else:
        fixer_lines.extend(
            [
                "| Contributor | Merged `task-fix` PRs | Merged `infra` PRs |",
                "| :--- | :--- | :--- |",
            ]
        )
        ranked_fixers = sorted(
            fix_prs_by_user.values(),
            key=lambda x: (-(len(x["fix_prs"]) + len(x["infra_prs"])), (x["login"] or x["name"]).lower()),
        )
        for f in ranked_fixers:
            who = (
                f"[@{f['login']}](https://github.com/{f['login']})"
                + (f" ({f['name']})" if f["name"] and f["name"].lower() != f["login"].lower() else "")
                if f["login"]
                else f["name"]
            )
            fixes = ", ".join(f"[#{n}]({REPO_URL}/pull/{n})" for n in sorted(f["fix_prs"])) or "-"
            infras = ", ".join(f"[#{n}]({REPO_URL}/pull/{n})" for n in sorted(f["infra_prs"])) or "-"
            fixer_lines.append(f"| {who} | {fixes} | {infras} |")
        fixer_lines.append("")

    return task_lines, fixer_lines


def render_contributors_md() -> str:
    v01_ids = load_v01_ids()
    merged_prs = collect_merged_prs()
    core_block = extract_core_block()
    rev_lines = build_domain_reviewers_section()
    task_lines, fixer_lines = build_task_authors_and_fixers(v01_ids, merged_prs)

    doc = [
        "# Vision's Last Exam — Contributors",
        "",
        "Public attribution ledger across VLE's four contribution tracks (Core & Maintainers, Domain Review, New Tasks, and Audits / Task Fixes / Infrastructure). Updated post-merge via `python3 scripts/update_contributors.py`.",
        "",
        "## Core Team & Maintainers",
        "",
        core_block,
        "",
        *rev_lines,
        *task_lines,
        *fixer_lines,
    ]
    return "\n".join(doc).rstrip() + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description="Refresh CONTRIBUTORS.md from tasks/ and merged PR git history.")
    ap.add_argument("--check", action="store_true", help="Exit non-zero if CONTRIBUTORS.md is out of date")
    args = ap.parse_args()

    rendered = render_contributors_md()
    if args.check:
        if not CONTRIBUTORS_PATH.is_file() or CONTRIBUTORS_PATH.read_text(encoding="utf-8") != rendered:
            print("CONTRIBUTORS.md is out of date; run `python3 scripts/update_contributors.py`.", file=sys.stderr)
            return 1
        print("CONTRIBUTORS.md is up to date.")
        return 0

    CONTRIBUTORS_PATH.write_text(rendered, encoding="utf-8")
    print(f"Wrote {CONTRIBUTORS_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
