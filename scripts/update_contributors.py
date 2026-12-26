#!/usr/bin/env python3
"""Generate or verify the public multi-track attribution ledger (CONTRIBUTORS.md).

Run post-merge (`python3 scripts/update_contributors.py`) to refresh:
1. Core Team & Maintainers (preserved between manual HTML markers)
2. Domain Reviewers (synced from .github/reviewers.toml)
3. Task Authors — v0.2+ (separating Staged tasks from Released tasks in registry.json;
   only tasks included in an official release count toward Co-Authorship points,
   with global per-source variant decay 0.25 / cap 1.5 computed BEFORE co-author splits)
4. Auditors, Task Fixers & Infrastructure Contributors (from first-parent main PR merges)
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
## Project Leads

_To be finalized prior to `v0.2` publication._

## Advisors

_To be finalized prior to `v0.2` publication._
<!-- END CORE TEAM -->"""

CORE_LOGINS = {
    "tongxuluo",
    "tongxu luo",
    "bijiaxihh",
    "jiaxi bi",
    "yihdu",
    "yihang du",
    "1ke-ji",
    "ke ji",
    "jike",
    "wangrongsheng",
    "rongsheng wang",
    "fan bu",
    "ciwei6107563",
}

PR_NUM_RE = re.compile(r"\(#(\d+)\)\s*$")
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$")

PRIMARY_POINTS = 1.0
VARIANT_POINTS = 0.25
PER_SOURCE_CAP = 1.5


def _metadata_list(val: object) -> list[str]:
    """Read author metadata as a list without splitting comma-containing strings."""
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    raw = str(val or "").strip()
    return [raw] if raw else []


def compute_global_task_points(tasks: list[dict]) -> dict[str, float]:
    """Compute per-author points globally so per-source caps hold across co-authors.

    Each item in `tasks` has:
      - `task_id`: str
      - `source_key`: str (empty for unique/original source)
      - `authors`: list[str] (normalized author keys)
      - `released`: bool (only released tasks count toward qualifying points)

    For each source group across all released tasks:
      - 1st task earns 1.0 pt, each additional variant earns 0.25 pt,
        with the total awarded across that source capped at 1.5 pts.
      - Each task's awarded points are split equally across its co-authors.
    """
    by_source: dict[str, list[dict]] = defaultdict(list)
    for idx, t in enumerate(sorted(tasks, key=lambda x: x["task_id"])):
        if not t.get("released", False):
            continue
        src = t.get("source_key") or f"__unique__:{t['task_id']}:{idx}"
        by_source[src].append(t)

    author_totals: dict[str, float] = defaultdict(float)
    for group in by_source.values():
        remaining_cap = PER_SOURCE_CAP
        for pos, task in enumerate(group):
            raw_val = PRIMARY_POINTS if pos == 0 else VARIANT_POINTS
            awarded = min(raw_val, remaining_cap)
            remaining_cap = max(0.0, remaining_cap - awarded)
            if awarded <= 0:
                continue
            co_authors = task.get("authors") or []
            if not co_authors:
                continue
            share = awarded / len(co_authors)
            for ak in co_authors:
                author_totals[ak] += share
    return {k: round(v, 2) for k, v in author_totals.items()}


def load_release_maps() -> tuple[set[str], set[str]]:
    """Return (v01_ids, post_v01_released_ids) from registry.json."""
    if not REGISTRY_PATH.is_file():
        return set(), set()
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    releases = data.get("releases") or {}
    v01_ids = set((releases.get("v0.1") or {}).get("tasks", {}).keys())
    post_released: set[str] = set()
    for rel_name, rel_obj in releases.items():
        if rel_name == "v0.1":
            continue
        post_released.update((rel_obj or {}).get("tasks", {}).keys())
    return v01_ids, post_released


def parse_github_login(email: str) -> str:
    """Only infer a GitHub login from a verified noreply email address."""
    m = NOREPLY_RE.match(email.strip())
    return m.group(1) if m else ""


def resolve_main_ref() -> str:
    for ref in ("main", "origin/main", "HEAD"):
        res = subprocess.run(["git", "rev-parse", "--verify", ref], cwd=REPO_ROOT, capture_output=True)
        if res.returncode == 0:
            return ref
    return "HEAD"


def collect_merged_prs() -> list[dict]:
    ref = resolve_main_ref()
    try:
        raw = subprocess.check_output(
            ["git", "log", "--first-parent", "--reverse", "--format=%H|%an|%ae|%s", ref],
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
        login = parse_github_login(aemail)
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
        doms = ", ".join(f"`{d}-*`" for d in by_user[u]) if by_user[u] else "All domains"
        lines.append(f"| [@{u}](https://github.com/{u}) | {doms} |")
    lines.append("")
    return lines


def build_task_authors_and_fixers(
    v01_ids: set[str], post_released_ids: set[str], merged_prs: list[dict]
) -> tuple[list[str], list[str]]:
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

    authors: dict[str, dict] = {}
    global_tasks: list[dict] = []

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
        logins = [u.lstrip("@") for u in _metadata_list(meta.get("author_github"))]
        names = _metadata_list(meta.get("author_name"))
        orgs = _metadata_list(meta.get("author_organization"))
        profiles = _metadata_list(meta.get("author_profile"))
        n_co = max(len(logins), len(names), 1)
        if not logins and not names:
            logins = [git_login] if git_login else [""]
            names = [git_name or git_login or "Contributor"]

        src_group = str(meta.get("source_group", "")).strip().lower()
        plat = str(meta.get("source_platform", "")).strip().lower()
        sid = str(meta.get("source_id", "")).strip()
        src_key = src_group or (
            f"{plat}:{sid}" if (plat and sid and sid.lower() not in {"synthetic", "original", "n/a"}) else ""
        )
        is_released = tid in post_released_ids
        label = f"`{tid}` ([#{pr_num}]({REPO_URL}/pull/{pr_num}))" if pr_num else f"`{tid}`"

        task_author_keys: list[str] = []
        for i in range(n_co):
            login = logins[i] if i < len(logins) else ""
            disp_name = names[i] if i < len(names) else (login or "Contributor")
            org = orgs[i] if i < len(orgs) else (orgs[0] if len(orgs) == 1 else "-")
            profile = profiles[i] if i < len(profiles) else ""
            akey = (login or disp_name).lower()
            task_author_keys.append(akey)
            aentry = authors.setdefault(
                akey,
                {"login": login, "name": disp_name, "org": org, "profile": profile, "released": [], "staged": []},
            )
            if is_released:
                aentry["released"].append(label)
            else:
                aentry["staged"].append(label)

        global_tasks.append(
            {
                "task_id": tid,
                "source_key": src_key,
                "authors": task_author_keys,
                "released": is_released,
            }
        )

    points_by_author = compute_global_task_points(global_tasks)

    task_lines = ["## Task Authors (`v0.2+`)", ""]
    if not authors:
        task_lines.append("_Community `v0.2+` task contributions will be listed here automatically as task PRs merge._\n")
    else:
        task_lines.extend(
            [
                "| Contributor | Affiliation | Released Tasks | Staged (`main`) | Released Points |",
                "| :--- | :--- | :--- | :--- | :---: |",
            ]
        )
        ranked = sorted(
            authors.items(),
            key=lambda kv: (-points_by_author.get(kv[0], 0.0), -len(kv[1]["staged"]), kv[1]["name"].lower()),
        )
        for akey, a in ranked:
            pts = points_by_author.get(akey, 0.0)
            who = f"[{a['name']}](https://github.com/{a['login']}) (`@{a['login']}`)" if a["login"] else a["name"]
            if a["profile"]:
                who += f" · [Profile]({a['profile']})"
            rel_col = ", ".join(a["released"]) or "-"
            stg_col = ", ".join(a["staged"]) or "-"
            task_lines.append(f"| {who} | {a['org']} | {rel_col} | {stg_col} | `{pts:.2f}` |")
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
    v01_ids, post_released_ids = load_release_maps()
    merged_prs = collect_merged_prs()
    core_block = extract_core_block()
    rev_lines = build_domain_reviewers_section()
    task_lines, fixer_lines = build_task_authors_and_fixers(v01_ids, post_released_ids, merged_prs)

    doc = [
        "# Vision's Last Exam — Contributors",
        "",
        "Public attribution ledger across VLE's contribution tracks (Project Leads & Advisors, Domain Review, New Tasks, and Audits / Task Fixes / Infrastructure). Refreshed post-merge by maintainers via `python3 scripts/update_contributors.py`.",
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
