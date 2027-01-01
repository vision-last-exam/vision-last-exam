"""Read-only resolution of the PR used as the queue job concurrency key."""
import json
import os
from pathlib import Path

from sync_pr_queue import unique_open_pr


def resolve(event_name, event, context, repo):
    if event_name == "workflow_dispatch":
        raw = (event.get("inputs") or {}).get("pr_number")
        if not isinstance(raw, str):
            return None
        value = raw.strip()
        if not (value.isascii() and value.isdecimal()):
            return None
        number = int(value)
        return number if number > 0 else None
    run = event.get("workflow_run") or {}
    path = run.get("path", "").split("@")[0]
    source = (run.get("name"), run.get("event"), path)
    if source in {
        ("PR Event Bridge", "pull_request", ".github/workflows/pr-sync-trigger.yml"),
        ("Review Event Bridge", "pull_request_review", ".github/workflows/review-trigger.yml"),
    }:
        if run.get("conclusion") != "success" or not context.is_file():
            return None
        number = json.loads(context.read_text()).get("pr_number")
        return number if type(number) is int and number > 0 else None
    if source != ("ci", "pull_request", ".github/workflows/ci.yml"):
        return None
    linked = run.get("pull_requests") or []
    if linked:
        return linked[0]["number"] if len(linked) == 1 else None
    return unique_open_pr(repo, run.get("head_sha"), (run.get("head_repository") or {}).get("full_name"),
                          run.get("head_branch"))


if __name__ == "__main__":
    number = resolve(os.environ["GITHUB_EVENT_NAME"], json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()),
                     Path(os.environ["RUNNER_TEMP"]) / "queue-context/context.json", os.environ["GITHUB_REPOSITORY"])
    if type(number) is int and number > 0:
        with open(os.environ["GITHUB_OUTPUT"], "a") as output:
            print(f"number={number}", file=output)
    else:
        print("No uniquely associated PR to route.")
