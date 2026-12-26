#!/usr/bin/env python3
"""Self-service uploader for >30 MiB VLE task media via Hugging Face Dataset PR.

Uploads local unpacked media files to `vision-last-exam/vle-assets` under
`tasks/<task-id>/` using Hugging Face's native `create_pr=True` flow (any normal
Hugging Face user token works; no org write membership or maintainer ping needed).

Prints (or with `--write-dockerfile`, injects) the immutable `resolve/<revision>/`
download + `sha256sum -c` block for `tasks/<task-id>/environment/Dockerfile`, so
both local `harbor run` and GitHub Actions CI work immediately out of the box.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

HF_DATASET_REPO = "vision-last-exam/vle-assets"
TASK_ID_RE = re.compile(r"^[a-z]+-[a-z0-9-]+-\d{3}$")
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar")
SUSPICIOUS_NAME_RE = re.compile(r"(^|[_-])(gt|ground[_-]?truth|answer|solution)([_.-]|$)", re.IGNORECASE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def collect_media_files(media_dir: Path) -> list[tuple[str, Path, int, str]]:
    if not media_dir.is_dir():
        raise ValueError(f"media directory does not exist: {media_dir}")
    entries: list[tuple[str, Path, int, str]] = []
    for p in sorted(media_dir.rglob("*")):
        if not p.is_file() or p.name == ".DS_Store":
            continue
        rel = p.relative_to(media_dir).as_posix()
        if rel.lower().endswith(ARCHIVE_SUFFIXES):
            raise ValueError(f"compressed archive '{rel}' not allowed; stage unpacked media files")
        if SUSPICIOUS_NAME_RE.search(p.name):
            raise ValueError(f"suspicious filename '{rel}' contains answer/gt keyword")
        entries.append((rel, p, p.stat().st_size, sha256_file(p)))
    if not entries:
        raise ValueError(f"no media files found under {media_dir}")
    return entries


def render_dockerfile_snippet(
    task_id: str,
    revision: str,
    files: list[tuple[str, Path, int, str]],
) -> str:
    base_url = f"https://huggingface.co/datasets/{HF_DATASET_REPO}/resolve/{revision}/tasks/{task_id}"
    lines = [
        "# Fetch >30 MiB media from vision-last-exam/vle-assets at build time (airgapped at runtime)",
        "RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \\",
        "    && rm -rf /var/lib/apt/lists/*",
    ]
    cmds: list[str] = ["mkdir -p /workspace"]
    subdirs = sorted({str(Path(rel).parent) for rel, _, _, _ in files if str(Path(rel).parent) != "."})
    for sd in subdirs:
        cmds.append(f"mkdir -p /workspace/{sd}")
    for rel, _, _, _ in files:
        cmds.append(f'curl -fsSL "{base_url}/{rel}" -o "/workspace/{rel}"')
    checksum_entries = "\\n".join(f"{digest}  /workspace/{rel}" for rel, _, _, digest in files)
    cmds.append(f'printf "{checksum_entries}\\n" | sha256sum -c -')
    lines.append("RUN " + " \\\n    && ".join(cmds))
    return "\n".join(lines)


def resolve_task_id(raw_target: str) -> tuple[str, Path]:
    p = Path(raw_target)
    task_id = p.name if ("/" in raw_target or "\\" in raw_target or p.is_dir()) else raw_target
    if not TASK_ID_RE.match(task_id):
        raise ValueError(f"task ID '{task_id}' must match '<domain>-<slug>-<3digits>'")
    repo_root = Path(__file__).resolve().parent.parent
    return task_id, repo_root / "tasks" / task_id


def upload_via_hf_pr(task_id: str, media_dir: Path) -> tuple[str, str]:
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise RuntimeError(
            "huggingface_hub is required for upload. Install and log in once:\n"
            "  pip install -U huggingface_hub\n"
            "  hf auth login"
        ) from exc

    api = HfApi()
    info = api.upload_folder(
        repo_id=HF_DATASET_REPO,
        repo_type="dataset",
        folder_path=str(media_dir),
        path_in_repo=f"tasks/{task_id}",
        commit_message=f"Add media assets for {task_id}",
        create_pr=True,
    )
    pr_url = getattr(info, "pr_url", "") or ""
    pr_revision = getattr(info, "pr_revision", "") or ""
    oid = getattr(info, "oid", "") or ""
    if not oid and pr_revision:
        commits = api.list_repo_commits(repo_id=HF_DATASET_REPO, repo_type="dataset", revision=pr_revision)
        if commits:
            oid = commits[0].commit_id
    revision = oid or pr_revision
    if not revision:
        raise RuntimeError(f"upload succeeded ({pr_url}) but could not resolve commit SHA")
    return revision, pr_url


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Stage >30 MiB task media to vision-last-exam/vle-assets and print Dockerfile build fetch lines."
    )
    ap.add_argument("task", help="Task directory or ID (e.g. tasks/phys-wave-001 or phys-wave-001)")
    ap.add_argument("media_dir", type=Path, help="Local directory containing unpacked media files")
    ap.add_argument("--dry-run", action="store_true", help="Compute SHA256 and print snippet without uploading")
    ap.add_argument(
        "--revision",
        default="<HF_COMMIT_SHA>",
        help="Explicit HF commit SHA when using --dry-run",
    )
    ap.add_argument(
        "--write-dockerfile",
        action="store_true",
        help="Insert generated fetch block before CMD in tasks/<task-id>/environment/Dockerfile",
    )
    args = ap.parse_args()

    try:
        task_id, task_dir = resolve_task_id(args.task)
        files = collect_media_files(args.media_dir)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    total_mb = sum(sz for _, _, sz, _ in files) / (1024 * 1024)
    print(f"Task: {task_id} | Files: {len(files)} | Total size: {total_mb:.2f} MiB")
    if total_mb <= 30.0:
        print(
            "Note: total media is <= 30.0 MiB; you can place unpacked files directly in "
            f"tasks/{task_id}/environment/assets/ without Hugging Face staging."
        )

    pr_url = ""
    if args.dry_run:
        revision = args.revision
    else:
        try:
            revision, pr_url = upload_via_hf_pr(task_id, args.media_dir)
        except Exception as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        print(f"Uploaded via HF Dataset PR: {pr_url}")
        print(f"Immutable revision SHA: {revision}")

    snippet = render_dockerfile_snippet(task_id, revision, files)
    print("\n--- Paste into environment/Dockerfile (and remove local environment/assets/ files) ---")
    print(snippet)
    print("--------------------------------------------------------------------------------------")

    if args.write_dockerfile:
        df_path = task_dir / "environment" / "Dockerfile"
        if not df_path.is_file():
            print(f"[ERROR] {df_path} not found", file=sys.stderr)
            return 1
        cur = df_path.read_text(encoding="utf-8")
        if HF_DATASET_REPO in cur:
            print(f"[SKIP] {df_path} already references {HF_DATASET_REPO}", file=sys.stderr)
        else:
            if "\nCMD " in cur:
                idx = cur.rfind("\nCMD ")
                updated = cur[:idx].rstrip() + "\n\n" + snippet + "\n" + cur[idx:]
            else:
                updated = cur.rstrip() + "\n\n" + snippet + "\n"
            df_path.write_text(updated, encoding="utf-8")
            print(f"Updated {df_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
