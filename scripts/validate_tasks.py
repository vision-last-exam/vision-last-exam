#!/usr/bin/env python3
"""Deterministic Harbor 1.4 task & PR validator for Vision's Last Exam (VLE).

Usage:
  # Validate all tasks in repository + verify frozen v0.1 registry
  python3 scripts/validate_tasks.py

  # Validate one or more specific task directories (runs 30 MiB + ffprobe checks)
  python3 scripts/validate_tasks.py tasks/art-av-desync-001

  # Validate a PR diff against base ref/SHA (enforces 1-PR-1-task & v0.1 freeze)
  python3 scripts/validate_tasks.py --pr-base origin/main
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "registry.json"

TASK_ID_RE = re.compile(r"^([a-z]+)-[a-z0-9-]+-\d{3}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

DOMAIN_BY_PREFIX = {
    "phys": "D01 Physical Sciences",
    "med": "D02 Clinical Medicine",
    "bio": "D03 Life Sciences & Agri-Food",
    "ind": "D04 Industrial Engineering",
    "geo": "D05 Civil & Earth Sciences",
    "trans": "D06 Transportation & Aerospace",
    "sport": "D07 Competitive Sports",
    "game": "D08 Games & Magic",
    "music": "D09 Music & Acoustics",
    "art": "D10 Arts & Media",
    "comm": "D11 Human Communication",
    "forensics": "D12 Forensics & Authentication",
}

VALID_CAPABILITIES = {
    "I. Micro-Perception",
    "II. Hyper-Capacity",
    "III. Super-Decoding",
}

VALID_MODALITIES = {"silent_video", "audio_visual", "multi_image"}

VALID_FACE_POLICIES = {
    "strict_zero_face",
    "face_required_physiological",
    "public_video_exception",
    "public_speech_exception",
    "public_broadcast_exception",
    "public_film_exception",
}

FORBIDDEN_LICENSE_TOKENS = (
    "unknown",
    "unconfirmed",
    "no license",
    "no-license",
    "none",
    "tbd",
    "all rights reserved",
    "all-rights-reserved",
    "proprietary",
)

# Harbor 1.4 standard package layout (NOTICE optional per Apache/Harbor convention)
ALLOWED_TOP_FILES = {"task.toml", "instruction.md", "NOTICE"}
ALLOWED_TOP_DIRS = {"environment", "solution", "tests"}
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar")
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
AUDIO_SUFFIXES = {".wav", ".flac", ".mp3", ".ogg", ".m4a"}

MAX_NEW_TASK_GIT_ASSET_BYTES = 30 * 1024 * 1024  # 30 MiB cap for Git-committed assets
HF_ORG_PREFIX = "huggingface.co/datasets/vision-last-exam/"

LEAK_PATTERNS = re.compile(
    r"(https?://|youtube\.com|youtu\.be|bilibili\.com|zenodo\.org|\bBV1[0-9A-Za-z]{9}\b)",
    re.IGNORECASE,
)


def git_lines(args: list[str]) -> list[str]:
    out = subprocess.check_output(["git", *args], cwd=REPO_ROOT, text=True)
    return [line for line in out.splitlines() if line.strip()]


def load_frozen_v01() -> dict[str, dict]:
    if not REGISTRY_PATH.exists():
        return {}
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return data.get("releases", {}).get("v0.1", {}).get("tasks", {})


def tracked_task_paths(task_id: str) -> list[str] | None:
    """Return relative paths tracked in git HEAD for task_id (works in sparse clones)."""
    try:
        lines = git_lines(["ls-tree", "-r", "--name-only", "HEAD", f"tasks/{task_id}"])
    except subprocess.CalledProcessError:
        return None
    if not lines:
        return None
    prefix = f"tasks/{task_id}/"
    return [p[len(prefix) :] for p in lines if p.startswith(prefix)]


def collect_disk_paths(task_dir: Path) -> list[str]:
    rels: list[str] = []
    for root, dirs, files in os.walk(task_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fname in files:
            if fname == ".DS_Store":
                continue
            full = Path(root) / fname
            rels.append(full.relative_to(task_dir).as_posix())
    return sorted(rels)


def check_media_and_size(
    task_dir: Path,
    is_frozen_v01: bool,
    modality: str,
    audio_removed: bool,
    source_id: str,
    errors: list[str],
) -> None:
    assets_dir = task_dir / "environment" / "assets"
    if not assets_dir.exists():
        return

    asset_files = [p for p in assets_dir.rglob("*") if p.is_file() and p.name != ".DS_Store"]
    if not asset_files:
        return

    total_bytes = sum(p.stat().st_size for p in asset_files)
    if not is_frozen_v01 and total_bytes > MAX_NEW_TASK_GIT_ASSET_BYTES:
        mb = total_bytes / (1024 * 1024)
        errors.append(
            f"environment/assets total size {mb:.1f} MiB exceeds 30.0 MiB Git limit; "
            f"host >30 MiB media on {HF_ORG_PREFIX}vle-assets and pull at Docker build time"
        )

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return

    videos = [p for p in asset_files if p.suffix.lower() in VIDEO_SUFFIXES]
    standalone_audios = [p for p in asset_files if p.suffix.lower() in AUDIO_SUFFIXES]

    total_video_audio_streams = 0
    for vf in videos:
        try:
            raw = subprocess.check_output(
                [
                    ffprobe,
                    "-v",
                    "quiet",
                    "-print_format",
                    "json",
                    "-show_format",
                    "-show_streams",
                    str(vf),
                ],
                text=True,
            )
            info = json.loads(raw)
        except Exception as exc:
            errors.append(f"{vf.relative_to(task_dir)}: ffprobe failed ({exc})")
            continue

        streams = info.get("streams", [])
        audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
        total_video_audio_streams += len(audio_streams)

        if (modality == "silent_video" or audio_removed) and audio_streams:
            errors.append(
                f"{vf.relative_to(task_dir)}: silent_video / audio_removed=true must have 0 audio streams (found {len(audio_streams)})"
            )

        all_tags: dict[str, str] = {}
        for k, v in (info.get("format", {}).get("tags") or {}).items():
            all_tags[f"format.{k}"] = str(v)
        for idx, s in enumerate(streams):
            for k, v in (s.get("tags") or {}).items():
                all_tags[f"stream[{idx}].{k}"] = str(v)

        for tag_key, tag_val in all_tags.items():
            low_k = tag_key.lower()
            if "location" in low_k or "gps" in low_k:
                errors.append(f"{vf.relative_to(task_dir)}: GPS/location metadata present in {tag_key}")
            if LEAK_PATTERNS.search(tag_val):
                errors.append(
                    f"{vf.relative_to(task_dir)}: potential provenance leak in metadata {tag_key}={tag_val!r}"
                )
            if source_id and len(source_id) >= 6 and source_id.lower() not in {"synthetic", "original"}:
                if source_id in tag_val:
                    errors.append(
                        f"{vf.relative_to(task_dir)}: source_id {source_id!r} leaked in metadata {tag_key}"
                    )

    if modality == "audio_visual" and videos and not standalone_audios and total_video_audio_streams == 0:
        errors.append("modality='audio_visual' has neither embedded video audio streams nor standalone audio files")


def validate_task(task_dir: Path, frozen_tasks: dict[str, dict], check_media: bool = True) -> list[str]:
    errors: list[str] = []
    task_id = task_dir.name
    is_frozen_v01 = task_id in frozen_tasks

    m = TASK_ID_RE.match(task_id)
    if not m:
        errors.append(f"task directory name '{task_id}' must match '<domain>-<slug>-<3digits>'")
        prefix = task_id.split("-")[0]
    else:
        prefix = m.group(1)
        if prefix not in DOMAIN_BY_PREFIX:
            errors.append(
                f"unknown domain prefix '{prefix}' (allowed: {', '.join(sorted(DOMAIN_BY_PREFIX))})"
            )

    disk_paths = collect_disk_paths(task_dir)
    git_paths = tracked_task_paths(task_id)
    all_paths = sorted(set(disk_paths) | set(git_paths or []))

    # Harbor 1.4 directory & file whitelist
    for rel in all_paths:
        parts = rel.split("/")
        if len(parts) == 1:
            if parts[0] not in ALLOWED_TOP_FILES:
                errors.append(
                    f"unexpected top-level file '{rel}' (allowed: task.toml, instruction.md, optional NOTICE)"
                )
        else:
            if parts[0] not in ALLOWED_TOP_DIRS:
                errors.append(
                    f"unexpected directory '{parts[0]}/' (Harbor 1.4 allows only environment/, solution/, tests/)"
                )
            if parts[0] == "environment":
                if len(parts) == 2 and parts[1] != "Dockerfile":
                    errors.append(
                        f"unexpected file 'environment/{parts[1]}' (place unpacked media under environment/assets/)"
                    )
                if len(parts) >= 2 and parts[1] not in {"Dockerfile", "assets"}:
                    errors.append(f"unexpected path '{rel}' under environment/")
                if rel.lower().endswith(ARCHIVE_SUFFIXES):
                    errors.append(f"compressed archive '{rel}' not allowed in environment/; commit unpacked assets")

    required_files = [
        "task.toml",
        "instruction.md",
        "environment/Dockerfile",
        "solution/solve.sh",
        "tests/test.sh",
        "tests/evaluate.py",
    ]
    if not is_frozen_v01:
        required_files.append("solution/PROVENANCE.md")

    for req in required_files:
        p = task_dir / req
        if not p.is_file():
            errors.append(f"missing required file '{req}'")
        elif req == "solution/PROVENANCE.md" and len(p.read_text(encoding="utf-8").strip()) < 40:
            errors.append("solution/PROVENANCE.md must document data source URL/DOI, license, hashes, and GT extraction")

    # Require ground truth artifact(s) under tests/ beyond test.sh & evaluate.py
    gt_files = [
        p for p in all_paths if p.startswith("tests/") and p not in {"tests/test.sh", "tests/evaluate.py"}
    ]
    if not gt_files:
        errors.append("tests/ must include ground truth file(s) (e.g. tests/gt.json or tests/gt_masks/)")

    # Dockerfile checks & asset presence (either environment/assets/* or HF pull in Dockerfile)
    dockerfile_path = task_dir / "environment" / "Dockerfile"
    dockerfile_fetches_hf = False
    if dockerfile_path.is_file():
        df_text = dockerfile_path.read_text(encoding="utf-8")
        dockerfile_fetches_hf = (HF_ORG_PREFIX in df_text) or ("vision-last-exam/vle-assets" in df_text)
        for lineno, line in enumerate(df_text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if re.search(r"\b(solution|tests)\b", stripped):
                errors.append(f"environment/Dockerfile:{lineno} must not reference solution/ or tests/")

    has_assets = any(p.startswith("environment/assets/") for p in all_paths)
    if not has_assets and not dockerfile_fetches_hf:
        errors.append(
            "task must provide input media under environment/assets/ (<=30 MiB) or fetch from vision-last-exam/vle-assets in Dockerfile"
        )

    instr_path = task_dir / "instruction.md"
    if instr_path.is_file():
        instr_text = instr_path.read_text(encoding="utf-8").strip()
        if len(instr_text) < 40:
            errors.append("instruction.md is too short")
        if "/workspace/" not in instr_text:
            errors.append("instruction.md must specify input/output paths under /workspace/")

    toml_path = task_dir / "task.toml"
    if not toml_path.is_file():
        return errors

    try:
        cfg = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"task.toml TOML parse error: {exc}")
        return errors

    if cfg.get("schema_version") != "1.4":
        errors.append(f"schema_version must be '1.4' (got {cfg.get('schema_version')!r})")

    task_sec = cfg.get("task", {})
    if task_sec.get("name") != f"vle/{task_id}":
        errors.append(f"[task].name must be 'vle/{task_id}' (got {task_sec.get('name')!r})")
    if not SEMVER_RE.match(str(task_sec.get("version", ""))):
        errors.append(f"[task].version must be SemVer 'X.Y.Z' (got {task_sec.get('version')!r})")
    if not str(task_sec.get("description", "")).strip():
        errors.append("[task].description must be non-empty")
    if not isinstance(task_sec.get("keywords"), list) or not task_sec.get("keywords"):
        errors.append("[task].keywords must be a non-empty list")

    meta = cfg.get("metadata", {})
    expected_domain = DOMAIN_BY_PREFIX.get(prefix)
    if expected_domain and meta.get("domain") != expected_domain:
        errors.append(
            f"[metadata].domain must be '{expected_domain}' for prefix '{prefix}-' (got {meta.get('domain')!r})"
        )

    if meta.get("capability") not in VALID_CAPABILITIES:
        errors.append(
            f"[metadata].capability invalid: {meta.get('capability')!r} (expected one of {sorted(VALID_CAPABILITIES)})"
        )

    modality = meta.get("modality")
    if modality not in VALID_MODALITIES:
        errors.append(
            f"[metadata].modality invalid: {modality!r} (expected one of {sorted(VALID_MODALITIES)})"
        )

    if meta.get("face_policy") not in VALID_FACE_POLICIES:
        errors.append(f"[metadata].face_policy invalid: {meta.get('face_policy')!r}")

    audio_removed = meta.get("audio_removed")
    if not isinstance(audio_removed, bool):
        errors.append("[metadata].audio_removed must be a boolean")
    elif modality == "silent_video" and audio_removed is not True:
        errors.append("modality='silent_video' requires audio_removed = true")
    elif modality == "audio_visual" and audio_removed is not False:
        errors.append("modality='audio_visual' requires audio_removed = false")

    for req_key in ("source_platform", "source_id", "source_license", "reward_rule"):
        if not str(meta.get(req_key, "")).strip():
            errors.append(f"[metadata].{req_key} must be non-empty")

    lic_low = str(meta.get("source_license", "")).strip().lower()
    if any(tok == lic_low or (len(tok) > 4 and tok in lic_low) for tok in FORBIDDEN_LICENSE_TOKENS):
        errors.append(
            f"[metadata].source_license {meta.get('source_license')!r} is not an approved redistributable license"
        )

    if modality in {"silent_video", "audio_visual"}:
        for k in ("video_resolution", "video_fps", "video_duration_sec"):
            if k not in meta:
                errors.append(f"[metadata].{k} is required for video modality '{modality}'")
    elif modality == "multi_image":
        for k in ("image_count", "image_resolution"):
            if k not in meta:
                errors.append(f"[metadata].{k} is required for modality='multi_image'")

    env_sec = cfg.get("environment", {})
    if env_sec.get("network_mode") != "public":
        errors.append(
            f"[environment].network_mode must be 'public' for Harbor scheduler compatibility (got {env_sec.get('network_mode')!r})"
        )

    if check_media and isinstance(modality, str) and isinstance(audio_removed, bool):
        check_media_and_size(
            task_dir,
            is_frozen_v01=is_frozen_v01,
            modality=modality,
            audio_removed=audio_removed,
            source_id=str(meta.get("source_id", "")),
            errors=errors,
        )

    return errors


def validate_registry_integrity(frozen_tasks: dict[str, dict], allow_frozen_edit: bool) -> list[str]:
    errors: list[str] = []
    if not frozen_tasks:
        errors.append("registry.json missing or contains 0 frozen v0.1 tasks")
        return errors

    try:
        ls_out = git_lines(["ls-tree", "HEAD", "tasks/"])
        current_trees = {}
        for line in ls_out:
            meta, path = line.split("\t", 1)
            parts = meta.split()
            if parts[1] == "tree":
                current_trees[path.split("/")[1]] = parts[2]
    except subprocess.CalledProcessError:
        current_trees = {}

    for tid, spec in frozen_tasks.items():
        if not (REPO_ROOT / "tasks" / tid / "task.toml").is_file():
            errors.append(f"frozen v0.1 task '{tid}' is missing from tasks/")
            continue
        if not allow_frozen_edit and tid in current_trees:
            if current_trees[tid] != spec.get("git_tree"):
                errors.append(
                    f"frozen v0.1 task '{tid}' tree hash changed ({spec.get('git_tree')[:7]} -> {current_trees[tid][:7]}) without 'task-fix' authorization"
                )
    return errors


def validate_pr_diff(
    pr_base: str,
    frozen_tasks: dict[str, dict],
    allow_frozen_edit: bool,
    allow_repo_changes: bool,
) -> tuple[list[str], list[Path]]:
    errors: list[str] = []
    diff_lines = git_lines(["diff", "--name-status", f"{pr_base}...HEAD"])

    touched_tasks: set[str] = set()
    outside_task_files: list[str] = []

    for line in diff_lines:
        parts = line.split("\t")
        for p in parts[1:]:
            segs = p.split("/")
            if len(segs) >= 3 and segs[0] == "tasks":
                touched_tasks.add(segs[1])
            else:
                outside_task_files.append(p)

    for tid in sorted(touched_tasks):
        if tid in frozen_tasks and not allow_frozen_edit:
            errors.append(
                f"PR modifies frozen v0.1 task '{tid}'. Modifying published v0.1 tasks requires an issue and maintainer label 'task-fix'."
            )

    if touched_tasks and not allow_repo_changes:
        if len(touched_tasks) > 1:
            errors.append(
                f"1 PR = 1 Task rule violated: PR touches {len(touched_tasks)} tasks ({', '.join(sorted(touched_tasks))}). Split into one PR per task."
            )
        if outside_task_files:
            errors.append(
                f"Task PR must only modify files under tasks/<task-id>/ (unexpected changes: {', '.join(outside_task_files[:5])})"
            )

    target_dirs = [
        REPO_ROOT / "tasks" / tid
        for tid in sorted(touched_tasks)
        if (REPO_ROOT / "tasks" / tid).is_dir()
    ]
    return errors, target_dirs


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate VLE Harbor 1.4 tasks and PR rules.")
    ap.add_argument("task_dirs", nargs="*", help="Specific task directories to validate")
    ap.add_argument("--pr-base", help="Base git ref/SHA for PR scope & freeze validation")
    ap.add_argument(
        "--allow-frozen-edit",
        action="store_true",
        help="Allow modifying frozen v0.1 tasks (auto-enabled when PR has 'task-fix' label)",
    )
    ap.add_argument(
        "--allow-repo-changes",
        action="store_true",
        help="Allow multi-task or repo-level changes (auto-enabled when PR has 'infra' label)",
    )
    args = ap.parse_args()

    raw_labels = os.environ.get("PR_LABELS", "[]")
    try:
        pr_labels = {str(x).lower() for x in json.loads(raw_labels)}
    except Exception:
        pr_labels = set()

    allow_frozen = args.allow_frozen_edit or ("task-fix" in pr_labels)
    allow_repo = args.allow_repo_changes or ("infra" in pr_labels)
    frozen_tasks = load_frozen_v01()

    global_errors: list[str] = []
    if not args.task_dirs:
        global_errors.extend(validate_registry_integrity(frozen_tasks, allow_frozen_edit=allow_frozen))

    if args.pr_base:
        pr_errs, pr_task_dirs = validate_pr_diff(
            args.pr_base,
            frozen_tasks=frozen_tasks,
            allow_frozen_edit=allow_frozen,
            allow_repo_changes=allow_repo,
        )
        global_errors.extend(pr_errs)
        targets = pr_task_dirs
    elif args.task_dirs:
        targets = [Path(p).resolve() for p in args.task_dirs]
    else:
        targets = sorted(p.parent for p in (REPO_ROOT / "tasks").glob("*/task.toml"))

    task_failures = 0
    for tdir in targets:
        terrs = validate_task(tdir, frozen_tasks=frozen_tasks, check_media=True)
        if terrs:
            task_failures += 1
            print(f"[FAIL] {tdir.name}:")
            for e in terrs:
                print(f"  - {e}")

    if global_errors:
        print("[FAIL] Repository / PR checks:")
        for e in global_errors:
            print(f"  - {e}")

    if global_errors or task_failures:
        print(
            f"\nValidation FAILED ({len(global_errors)} repo/PR error(s), {task_failures}/{len(targets)} task(s) failed)."
        )
        return 1

    print(f"Validation PASSED ({len(targets)} task(s) checked, v0.1 registry={len(frozen_tasks)} frozen tasks).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
