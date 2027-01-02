#!/usr/bin/env python3
"""Daily 10:00 (UTC+8) VLE task PR review queue digest.

Summarizes open PRs by queue stage (ready-to-merge, waiting-on-reviewer grouped
by assigned reviewer, waiting-on-author, design/selection holds, untriaged).
Exits quietly when there are zero PRs needing maintainer/reviewer attention.

Writes Markdown table to $GITHUB_STEP_SUMMARY and optionally posts to
REVIEW_WEBHOOK_URL (supports Feishu/Lark, WeCom, Discord, and Slack webhooks).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request

_MENTION_RE = re.compile(r"(?<!\w)@([A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?)")


def escape_md_cell(text: str) -> str:
    cleaned = " ".join((text or "").split())
    for ch, rep in (("\\", "\\\\"), ("|", "\\|"), ("<", "&lt;"), (">", "&gt;"), ("[", "\\["), ("]", "\\]"), ("`", "'")):
        cleaned = cleaned.replace(ch, rep)
    cleaned = _MENTION_RE.sub("@\u200b\\1", cleaned)
    return cleaned


def gh_api(endpoint: str, paginate: bool = False) -> object:
    cmd = ["gh", "api", endpoint]
    if paginate:
        cmd.extend(["--paginate", "--slurp"])
    proc = subprocess.run(cmd, text=True, capture_output=True, check=True)
    out = proc.stdout.strip()
    if not out:
        return []
    data = json.loads(out)
    if paginate and isinstance(data, list) and all(isinstance(page, list) for page in data):
        return [item for page in data for item in page]
    return data


def age_days(iso_ts: str, now: dt.datetime) -> float:
    ts = dt.datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    return max(0.0, (now - ts).total_seconds() / 86400.0)


def post_webhook(url: str, markdown_text: str) -> None:
    low = url.lower()
    if "feishu.cn" in low or "larksuite.com" in low:
        payload = {"msg_type": "text", "content": {"text": markdown_text}}
    elif "weixin.qq.com" in low:
        payload = {"msgtype": "markdown", "markdown": {"content": markdown_text}}
    elif "discord.com" in low:
        payload = {"content": markdown_text[:1900]}
    else:
        payload = {"text": markdown_text}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Webhook delivered (HTTP {resp.status})")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate daily VLE PR review queue digest.")
    ap.add_argument("--repo", required=True, help="owner/repo")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    prs = gh_api(f"repos/{args.repo}/pulls?state=open&per_page=100", paginate=True) or []
    now = dt.datetime.now(dt.timezone.utc)

    arbitration: list[dict] = []
    ready: list[dict] = []
    waiting_reviewer: list[dict] = []
    waiting_author: list[dict] = []
    held: list[tuple[str, dict]] = []
    untriaged: list[dict] = []

    for pr in prs:  # type: ignore[union-attr]
        if pr.get("draft"):
            continue
        labels = {lbl["name"] for lbl in (pr.get("labels") or [])}
        if "infra" in labels:
            continue
        reviewers = [u["login"] for u in (pr.get("requested_reviewers") or [])]
        entry = {
            "number": pr["number"],
            "title": pr["title"],
            "author": (pr.get("user") or {}).get("login") or "",
            "url": pr["html_url"],
            "reviewers": reviewers,
            "age": age_days(pr["updated_at"], now),
        }
        # Design holds suspend routing. A borderline or v0.2-candidate PR is held in the pool once review completes.
        if "design-todo" in labels:
            held.append(("design-todo", entry))
        elif "needs-arbitration" in labels:
            arbitration.append(entry)
        elif "v0.2-candidate" in labels and labels.isdisjoint({"waiting-on-reviewer", "waiting-on-author"}):
            pool_tag = "v0.2-candidate (v0.2-borderline)" if "v0.2-borderline" in labels else "v0.2-candidate"
            held.append((pool_tag, entry))
        elif "v0.2-borderline" in labels and labels.isdisjoint({"waiting-on-reviewer", "waiting-on-author"}):
            held.append(("v0.2-borderline", entry))
        elif "ready-to-merge" in labels and "v0.2-borderline" not in labels:
            ready.append(entry)
        elif "waiting-on-reviewer" in labels:
            waiting_reviewer.append(entry)
        elif "waiting-on-author" in labels:
            waiting_author.append(entry)
        else:
            untriaged.append(entry)

    actionable_count = len(arbitration) + len(ready) + len(waiting_reviewer) + len(untriaged) + len(held)
    if actionable_count == 0:
        print("No PRs currently awaiting maintainer or reviewer action; skipping digest.")
        return 0

    date_str = now.astimezone(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M UTC+8")
    held_count = f" | **Held**: `{len(held)}`" if held else ""
    lines = [
        f"### VLE PR Review Queue Digest ({date_str})",
        "",
        f"- **Ready to Merge**: `{len(ready)}` | **Waiting on Reviewer**: `{len(waiting_reviewer)}` | "
        f"**Untriaged**: `{len(untriaged)}` | **Waiting on Author**: `{len(waiting_author)}`{held_count}",
        "",
    ]

    if arbitration:
        lines.extend(["#### Maintainer arbitration", "| PR | Author | Idle |", "| :--- | :--- | ---: |"])
        for e in sorted(arbitration, key=lambda x: -x["age"]):
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | @{e['author']} | {e['age']:.1f}d |")
        lines.append("")

    if waiting_reviewer:
        by_reviewer: dict[str, list[dict]] = {}
        for e in waiting_reviewer:
            targets = e["reviewers"] or ["_unassigned_"]
            for rev in targets:
                by_reviewer.setdefault(rev, []).append(e)
        lines.extend([
            "#### Pending Reviews by Reviewer",
            "| Reviewer | Pending PRs | Max Idle |",
            "| :--- | ---: | ---: |",
        ])
        for rev, items in sorted(by_reviewer.items(), key=lambda kv: (-len(kv[1]), kv[0].lower())):
            rev_disp = f"@{rev}" if rev != "_unassigned_" else "_unassigned_"
            max_idle = max(x["age"] for x in items)
            lines.append(f"| {rev_disp} | `{len(items)}` | {max_idle:.1f}d |")
        lines.append("")

        lines.extend(["#### Waiting on Reviewer", "| Reviewer(s) | PR | Author | Idle |", "| :--- | :--- | :--- | ---: |"])
        for e in sorted(waiting_reviewer, key=lambda x: -x["age"]):
            revs = ", ".join(f"@{u}" for u in e["reviewers"]) if e["reviewers"] else "_unassigned_"
            lines.append(f"| {revs} | [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | @{e['author']} | {e['age']:.1f}d |")
        lines.append("")

    if ready:
        lines.extend(["#### Ready to Merge", "| PR | Author | Idle |", "| :--- | :--- | ---: |"])
        for e in ready:
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | @{e['author']} | {e['age']:.1f}d |")
        lines.append("")

    if held:
        lines.extend(["#### Held for Design or Selection", "| Label | PR | Author | Idle |", "| :--- | :--- | :--- | ---: |"])
        for label, e in sorted(held, key=lambda item: item[1]["number"]):
            lines.append(f"| `{label}` | [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | @{e['author']} | {e['age']:.1f}d |")
        lines.append("")

    if untriaged:
        lines.extend(["#### Untriaged (Pending Rebase / Initial CI)", "| PR | Author | Idle |", "| :--- | :--- | ---: |"])
        for e in sorted(untriaged, key=lambda x: x["number"]):
            lines.append(f"| [#{e['number']}]({e['url']}) {escape_md_cell(e['title'])} | @{e['author']} | {e['age']:.1f}d |")
        lines.append("")

    report = "\n".join(lines)
    print(report)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(report + "\n")

    webhook_url = os.environ.get("REVIEW_WEBHOOK_URL", "").strip()
    if webhook_url and not args.dry_run:
        post_webhook(webhook_url, report)

    return 0


if __name__ == "__main__":
    sys.exit(main())
