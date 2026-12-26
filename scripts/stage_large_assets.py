#!/usr/bin/env python3
"""Self-service uploader for >30 MiB VLE task media via Hugging Face Dataset PR.

Uploads local unpacked media files to `vision-last-exam/vle-assets` under
`tasks/<task-id>/` using Hugging Face's native `create_pr=True` flow (any normal
Hugging Face user token works; no org write membership or maintainer ping needed).

Replaces recognized `COPY assets/...` lines (or updates an existing managed block)
in `tasks/<task-id>/environment/Dockerfile` with immutable 40-hex commit SHA URLs
and `sha256sum -c` verification.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import quote

HF_DATASET_REPO = "vision-last-exam/vle-assets"
TASK_ID_RE = re.compile(r"^[a-z]+-[a-z0-9-]+-\d{3}$")
FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar")
SUSPICIOUS_NAME_RE = re.compile(r"(^|[_-])(gt|ground[_-]?truth|answer|solution)([_.-]|$)", re.IGNORECASE)
COPY_ASSETS_RE = re.compile(r"^\s*COPY\s+(?:\./)?assets(?:/\S*)?\s+/workspace(?:/\S*)?\s*$", re.IGNORECASE)

BLOCK_BEGIN = "# BEGIN VLE-HF-ASSETS"
BLOCK_END = "# END VLE-HF-ASSETS"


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
        if not p.is_file() or p.name == ".DS_Store" or p.name.startswith("."):
            continue
        rel = p.relative_to(media_dir).as_posix()
        if any(seg.startswith(".") for seg in rel.split("/")):
            continue
        if rel.lower().endswith(ARCHIVE_SUFFIXES):
            raise ValueError(f"compressed archive '{rel}' not allowed; stage unpacked media files")
        if SUSPICIOUS_NAME_RE.search(p.name):
            raise ValueError(f"suspicious filename '{rel}' contains answer/gt keyword")
        if any(ch in rel for ch in ("\n", "\r", "'", '"', "$", "`", "\\")):
            raise ValueError(f"unsupported shell/quote character in filename '{rel}'")
        entries.append((rel, p, p.stat().st_size, sha256_file(p)))
    if not entries:
        raise ValueError(f"no media files found under {media_dir}")
    return entries


def render_dockerfile_snippet(
    task_id: str,
    revision: str,
    files: list[tuple[str, Path, int, str]],
) -> str:
    if not FULL_SHA_RE.match(revision):
        raise ValueError(f"revision must be a full 40-char commit SHA (got {revision!r})")
    base_url = f"https://huggingface.co/datasets/{HF_DATASET_REPO}/resolve/{revision}/tasks/{quote(task_id, safe='')}"
    lines = [
        BLOCK_BEGIN,
        "# Fetch >30 MiB media from vision-last-exam/vle-assets at build time (airgapped at runtime)",
        "RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl \\",
        "    && rm -rf /var/lib/apt/lists/*",
    ]
    cmds: list[str] = ["mkdir -p /workspace"]
    subdirs = sorted({str(Path(rel).parent) for rel, _, _, _ in files if str(Path(rel).parent) != "."})
    for sd in subdirs:
        cmds.append(f'mkdir -p "/workspace/{sd}"')
    for rel, _, _, _ in files:
        enc_rel = quote(rel, safe="/")
        cmds.append(f'curl -fsSL "{base_url}/{enc_rel}" -o "/workspace/{rel}"')
    checksum_entries = "\\n".join(f"{digest}  /workspace/{rel}" for rel, _, _, digest in files)
    cmds.append(f'printf "{checksum_entries}\\n" | sha256sum -c -')
    lines.append("RUN " + " \\\n    && ".join(cmds))
    lines.append(BLOCK_END)
    return "\n".join(lines)


def patch_dockerfile_text(cur: str, snippet: str, keep_local_copy: bool = False) -> str:
    """Idempotently replace an existing managed block or recognized COPY assets/ lines."""
    if BLOCK_BEGIN in cur and BLOCK_END in cur:
        start = cur.index(BLOCK_BEGIN)
        end = cur.index(BLOCK_END) + len(BLOCK_END)
        return cur[:start].rstrip() + "\n\n" + snippet + cur[end:]

    lines = cur.splitlines()
    out_lines: list[str] = []
    inserted = False
    for line in lines:
        if not keep_local_copy and COPY_ASSETS_RE.match(line):
            if not inserted:
                out_lines.append(snippet)
                inserted = True
            continue
        out_lines.append(line)

    if inserted:
        return "\n".join(out_lines).rstrip() + "\n"

    joined = "\n".join(out_lines)
    if "\nCMD " in joined:
        idx = joined.rfind("\nCMD ")
        return joined[:idx].rstrip() + "\n\n" + snippet + "\n" + joined[idx:].lstrip("\n") + "\n"
    return joined.rstrip() + "\n\n" + snippet + "\n"


def resolve_task_id(raw_target: str) -> tuple[str, Path]:
    p = Path(raw_target)
    task_id = p.name if ("/" in raw_target or "\\" in raw_target or p.is_dir()) else raw_target
    if not TASK_ID_RE.match(task_id):
        raise ValueError(f"task ID '{task_id}' must match '<domain>-<slug>-<3digits>'")
    repo_root = Path(__file__).resolve().parent.parent
    return task_id, repo_root / "tasks" / task_id


def upload_via_hf_pr(task_id: str, media_dir: Path, rel_paths: list[str]) -> tuple[str, str]:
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
        allow_patterns=rel_paths,
        commit_message=f"Add media assets for {task_id}",
        create_pr=True,
    )
    pr_url = getattr(info, "pr_url", "") or ""
    pr_revision = getattr(info, "pr_revision", "") or ""
    oid = getattr(info, "oid", "") or ""
    if not FULL_SHA_RE.match(oid) and pr_revision:
        commits = api.list_repo_commits(repo_id=HF_DATASET_REPO, repo_type="dataset", revision=pr_revision)
        if commits:
            oid = getattr(commits[0], "commit_id", "") or ""
    if not FULL_SHA_RE.match(oid):
        raise RuntimeError(
            f"upload created PR ({pr_url}) but did not return a full 40-char commit SHA (got {oid!r})"
        )
    return oid, pr_url


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Stage >30 MiB task media to vision-last-exam/vle-assets and update Dockerfile build fetch lines."
    )
    ap.add_argument("task", help="Task directory or ID (e.g. tasks/phys-wave-001 or phys-wave-001)")
    ap.add_argument("media_dir", type=Path, help="Local directory containing unpacked media files")
    ap.add_argument("--dry-run", action="store_true", help="Compute SHA256 and print snippet without uploading")
    ap.add_argument(
        "--revision",
        default="0" * 40,
        help="Explicit 40-char HF commit SHA when using --dry-run",
    )
    ap.add_argument(
        "--write-dockerfile",
        action="store_true",
        help="Insert/update the managed fetch block in tasks/<task-id>/environment/Dockerfile",
    )
    ap.add_argument(
        "--keep-local-copy",
        action="store_true",
        help="Keep existing COPY assets/ lines (for intentional mixed local + HF media)",
    )
    args = ap.parse_args()

    try:
        task_id, task_dir = resolve_task_id(args.task)
        files = collect_media_files(args.media_dir)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    df_path = task_dir / "environment" / "Dockerfile"
    if args.write_dockerfile and not df_path.is_file():
        print(f"[ERROR] {df_path} not found (checked before upload)", file=sys.stderr)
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
            revision, pr_url = upload_via_hf_pr(task_id, args.media_dir, [rel for rel, _, _, _ in files])
        except Exception as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1
        print(f"Uploaded via HF Dataset PR: {pr_url}")
        print(f"Immutable commit SHA: {revision}")

    try:
        snippet = render_dockerfile_snippet(task_id, revision, files)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print("\n--- Managed Dockerfile block ---")
    print(snippet)
    print("--------------------------------")

    if args.write_dockerfile:
        cur = df_path.read_text(encoding="utf-8")
        updated = patch_dockerfile_text(cur, snippet, keep_local_copy=args.keep_local_copy)
        df_path.write_text(updated, encoding="utf-8")
        print(f"Updated {df_path}")
        assets_dir = task_dir / "environment" / "assets"
        if not args.keep_local_copy and assets_dir.is_dir() and any(p.is_file() for p in assets_dir.rglob("*")):
            print(
                f"Reminder: remove uploaded large media from {assets_dir} before committing to Git "
                "(or re-run with --keep-local-copy if intentionally keeping small local files)."
            )

    return 0


if __name__ == "__main__":
    sys.exit(main())
