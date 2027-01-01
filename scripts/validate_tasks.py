#!/usr/bin/env python3
"""Deterministic Harbor 1.4 task & PR validator for Vision's Last Exam (VLE).

Enforces structural, schema, code-safety, binary-reward, Dockerfile portability,
and multimodal media/metadata anti-leakage gates. Writes a Markdown report to
$GITHUB_STEP_SUMMARY when running inside GitHub Actions.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tomllib
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REGISTRY_PATH = REPO_ROOT / "registry.json"
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

try:
    import audit_prompt_examples as prompt_audit
except Exception:  # pragma: no cover - optional helper fallback
    prompt_audit = None

PLACEHOLDER_SOURCE_TOKENS = {
    "placeholder",
    "none",
    "n/a",
    "na",
    "tbd",
    "todo",
    "unknown",
}

TASK_ID_RE = re.compile(r"^([a-z]+)-[a-z0-9-]+-\d{3}$")
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
RES_RE = re.compile(r"^(\d+)x(\d+)$")
# A pinned package is its own word (ffmpeg=7:5.1). Stop at the next shell command, and skip options such as -o Key=3.
APT_PIN_RE = re.compile(
    r"""\bapt(?:-get)?\s+install\b[^\n;&|]*?\s["']?[a-z0-9][a-z0-9+.-]*(?::[a-z0-9]+)?=[0-9]""", re.IGNORECASE
)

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

FORBIDDEN_EVAL_IMPORTS = {
    "aiohttp",
    "anthropic",
    "curl_cffi",
    "google",
    "http",
    "httpx",
    "litellm",
    "openai",
    "requests",
    "socket",
    "urllib",
    "urllib3",
    "websocket",
    "websockets",
}

ALLOWED_TOP_FILES = {"task.toml", "instruction.md", "NOTICE"}
# Harbor 1.4 + Terminal-Bench-Science standard directories (authoring/ holds provenance & evidence)
ALLOWED_TOP_DIRS = {"environment", "solution", "tests", "authoring"}
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".7z", ".rar")
VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
AUDIO_SUFFIXES = {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aac"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp", ".bmp"}

MAX_NEW_TASK_GIT_ASSET_BYTES = 30 * 1024 * 1024  # 30 MiB cap for Git-committed assets
HF_ORG_PREFIX = "huggingface.co/datasets/vision-last-exam/"

# XMP packets always carry these schema URIs. Drop only the URIs, so a real link in the same packet is still found.
XMP_SCHEMA_RE = re.compile(
    r"""xmlns(?::[\w.-]+)?\s*=\s*(?:"[^"]*"|'[^']*')|https?://(?:ns\.adobe\.com|www\.w3\.org|purl\.org/dc)/[^\s"'<>]*""",
    re.IGNORECASE,
)
LEAK_PATTERNS = re.compile(
    r"(https?://|youtube\.com|youtu\.be|bilibili\.com|zenodo\.org|\bBV1[0-9A-Za-z]{9}\b)",
    re.IGNORECASE,
)
SUSPICIOUS_ASSET_PATH_RE = re.compile(r"(^|[/_-])(gt|ground[_-]?truths?|answers?|solutions?)([/_.-]|$)", re.IGNORECASE)


def git_lines(args: list[str]) -> list[str]:
    out = subprocess.check_output(["git", *args], cwd=REPO_ROOT, text=True)
    return [line for line in out.splitlines() if line.strip()]


def load_frozen_v01() -> dict[str, dict]:
    if not REGISTRY_PATH.exists():
        return {}
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return data.get("releases", {}).get("v0.1", {}).get("tasks", {})


def load_retired_v01() -> dict[str, dict]:
    if not REGISTRY_PATH.exists():
        return {}
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    raw = data.get("releases", {}).get("v0.2", {}).get("retired_from_v0.1", {})
    return raw if isinstance(raw, dict) else {}


def tracked_task_paths(task_id: str) -> list[str] | None:
    try:
        # NUL-delimited paths avoid Git C-quoting non-ASCII names, which would
        # otherwise hide assets from both structural and completeness checks.
        raw = subprocess.check_output(
            ["git", "ls-tree", "-r", "-z", "--name-only", "HEAD", f"tasks/{task_id}"],
            cwd=REPO_ROOT,
        )
        lines = [p for p in os.fsdecode(raw).split("\0") if p]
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


def extract_png_text_chunks(raw: bytes) -> dict[str, str]:
    """Parse PNG tEXt, zTXt, iTXt, and eXIf presence using stdlib only."""
    tags: dict[str, str] = {}
    if not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return tags
    pos = 8
    idx = 0
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        chunk_data = raw[pos + 8 : pos + 8 + length]
        pos += 12 + length
        ctype_s = ctype.decode("latin1", errors="replace")
        if ctype_s == "tEXt":
            parts = chunk_data.split(b"\x00", 1)
            k = parts[0].decode("latin1", errors="replace")
            v = parts[1].decode("utf-8", errors="replace") if len(parts) > 1 else ""
            tags[f"png.tEXt.{k}"] = v
        elif ctype_s == "zTXt":
            parts = chunk_data.split(b"\x00", 2)
            if len(parts) >= 2:
                k = parts[0].decode("latin1", errors="replace")
                comp = chunk_data[len(parts[0]) + 2 :]
                try:
                    v = zlib.decompress(comp).decode("utf-8", errors="replace")
                except Exception:
                    v = ""
                tags[f"png.zTXt.{k}"] = v
        elif ctype_s == "iTXt":
            idx += 1
            tags[f"png.iTXt[{idx}]"] = chunk_data.decode("utf-8", errors="ignore")
        elif ctype_s == "eXIf":
            if b"GPS" in chunk_data:
                tags["png.eXIf.GPS"] = "present"
            tags["png.eXIf.raw"] = chunk_data.decode("latin1", errors="ignore")
    return tags


def scan_image_file(
    img_path: Path,
    task_dir: Path,
    source_id: str,
    errors: list[str],
) -> None:
    rel = img_path.relative_to(task_dir).as_posix()
    raw = img_path.read_bytes()
    if len(raw) < 16:
        errors.append(f"{rel}: image file is empty or truncated ({len(raw)} bytes)")
        return

    ext = img_path.suffix.lower()
    if ext == ".png" and not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        errors.append(f"{rel}: invalid PNG header")
        return
    if ext in {".jpg", ".jpeg"} and not raw.startswith(b"\xff\xd8\xff"):
        errors.append(f"{rel}: invalid JPEG header")
        return
    if ext in {".tif", ".tiff"} and not (raw.startswith(b"II*\x00") or raw.startswith(b"MM\x00*")):
        errors.append(f"{rel}: invalid TIFF header")
        return

    extracted_tags: dict[str, str] = {}
    if ext == ".png":
        extracted_tags.update(extract_png_text_chunks(raw))

    # Use Pillow EXIF parser if available; also scan raw header metadata window
    try:
        from PIL import Image, ExifTags  # type: ignore

        with Image.open(img_path) as im:
            im.verify()
        with Image.open(img_path) as im2:
            exif = im2.getexif()
            if exif:
                # 0x8825 is GPSInfo IFD tag in EXIF standard
                if 0x8825 in exif:
                    errors.append(f"{rel}: EXIF GPSInfo (0x8825) location tag must be stripped")
                for tag_id, val in exif.items():
                    tname = ExifTags.TAGS.get(tag_id, str(tag_id))
                    extracted_tags[f"exif.{tname}"] = str(val)
            for k, v in (im2.info or {}).items():
                if isinstance(v, (str, bytes)):
                    sval = v.decode("utf-8", errors="ignore") if isinstance(v, bytes) else v
                    extracted_tags[f"info.{k}"] = sval
    except ImportError:
        # Fallback header scan on first 64 KiB for JPEG/TIFF APP1 EXIF strings
        header_str = raw[:65536].decode("latin1", errors="ignore")
        extracted_tags["raw_header"] = header_str
    except Exception as exc:
        errors.append(f"{rel}: corrupted or unreadable image ({exc})")
        return

    for tk, tv in extracted_tags.items():
        if "gps" in tk.lower() and tv:
            errors.append(f"{rel}: GPS metadata present in {tk}")
        m = LEAK_PATTERNS.search(XMP_SCHEMA_RE.sub(" ", tv))
        if m:
            errors.append(f"{rel}: potential provenance URL/ID leak in image metadata {tk} ({m.group(0)!r})")
        if source_id and len(source_id) >= 6 and source_id.lower() not in {"synthetic", "original"}:
            if source_id in tv:
                errors.append(f"{rel}: source_id {source_id!r} leaked in image metadata {tk}")


def probe_av_file(ffprobe: str, path: Path, rel: str, errors: list[str]) -> dict | None:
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
                str(path),
            ],
            text=True,
        )
        return json.loads(raw)
    except Exception as exc:
        errors.append(f"{rel}: ffprobe failed ({exc})")
        return None


def check_av_metadata(info: dict, rel: str, source_id: str, errors: list[str]) -> None:
    """Apply the same anti-leakage rules to embedded and standalone media."""
    all_tags: dict[str, str] = {}
    for k, v in (info.get("format", {}).get("tags") or {}).items():
        all_tags[f"format.{k}"] = str(v)
    for idx, stream in enumerate(info.get("streams", [])):
        for k, v in (stream.get("tags") or {}).items():
            all_tags[f"stream[{idx}].{k}"] = str(v)

    for tag_key, tag_val in all_tags.items():
        low_k = tag_key.lower()
        if "location" in low_k or "gps" in low_k:
            errors.append(f"{rel}: GPS/location metadata present in {tag_key}")
        if LEAK_PATTERNS.search(tag_val):
            errors.append(f"{rel}: potential provenance leak in metadata {tag_key}={tag_val!r}")
        if source_id and len(source_id) >= 6 and source_id.lower() not in {"synthetic", "original"}:
            if source_id in tag_val:
                errors.append(f"{rel}: source_id {source_id!r} leaked in metadata {tag_key}")


def check_media_and_size(
    task_dir: Path,
    is_frozen_v01: bool,
    meta: dict,
    errors: list[str],
    warnings: list[str],
) -> None:
    assets_dir = task_dir / "environment" / "assets"
    if not assets_dir.exists():
        return

    asset_files = [p for p in sorted(assets_dir.rglob("*")) if p.is_file() and p.name != ".DS_Store"]
    if not asset_files:
        return

    modality = str(meta.get("modality", ""))
    audio_removed = bool(meta.get("audio_removed", False))
    source_id = str(meta.get("source_id", ""))

    total_bytes = sum(p.stat().st_size for p in asset_files)
    if not is_frozen_v01 and total_bytes > MAX_NEW_TASK_GIT_ASSET_BYTES:
        mb = total_bytes / (1024 * 1024)
        errors.append(
            f"environment/assets total size {mb:.1f} MiB exceeds 30.0 MiB Git limit; "
            f"run `python3 scripts/stage_large_assets.py tasks/{task_dir.name} <media-dir>` "
            f"to stage >30 MiB media on {HF_ORG_PREFIX}vle-assets and pull at Docker build time"
        )

    for af in asset_files:
        # The solver sees the whole path under /workspace, so check folder names too.
        if SUSPICIOUS_ASSET_PATH_RE.search(af.relative_to(assets_dir).as_posix()):
            msg = f"{af.relative_to(task_dir)}: path contains answer/gt keyword; confirm no ground-truth leak"
            if is_frozen_v01:
                warnings.append(msg)
            else:
                errors.append(msg)
        if af.suffix.lower() in IMAGE_SUFFIXES:
            scan_image_file(af, task_dir=task_dir, source_id=source_id, errors=errors)

    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return

    videos = [p for p in asset_files if p.suffix.lower() in VIDEO_SUFFIXES]
    standalone_audios = [p for p in asset_files if p.suffix.lower() in AUDIO_SUFFIXES]

    total_video_audio_streams = 0
    probed_resolutions: list[str] = []
    probed_durations: list[float] = []

    for vf in videos:
        rel_v = vf.relative_to(task_dir).as_posix()
        info = probe_av_file(ffprobe, vf, rel_v, errors)
        if info is None:
            continue

        streams = info.get("streams", [])
        video_streams = [s for s in streams if s.get("codec_type") == "video"]
        audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
        total_video_audio_streams += len(audio_streams)

        if not video_streams:
            errors.append(f"{rel_v}: contains no decodable video stream")
        else:
            vs0 = video_streams[0]
            w, h = vs0.get("width"), vs0.get("height")
            if w and h:
                probed_resolutions.append(f"{w}x{h}")

        dur_str = (info.get("format") or {}).get("duration")
        if dur_str:
            try:
                probed_durations.append(float(dur_str))
            except ValueError:
                pass

        if (modality == "silent_video" or audio_removed) and audio_streams:
            errors.append(
                f"{rel_v}: silent_video / audio_removed=true must have 0 audio streams (found {len(audio_streams)})"
            )

        check_av_metadata(info, rel_v, source_id, errors)

        if not is_frozen_v01 and video_streams:
            dur_val = probed_durations[-1] if probed_durations else 0.0
            check_near_static_video(vf, rel_v, dur_val, warnings)

    total_standalone_audio_streams = 0
    for af in standalone_audios:
        rel_a = af.relative_to(task_dir).as_posix()
        info = probe_av_file(ffprobe, af, rel_a, errors)
        if info is None:
            continue
        audio_streams = [stream for stream in info.get("streams", []) if stream.get("codec_type") == "audio"]
        total_standalone_audio_streams += len(audio_streams)
        if not audio_streams:
            errors.append(f"{rel_a}: contains no decodable audio stream")
        if (modality == "silent_video" or audio_removed) and audio_streams:
            errors.append(f"{rel_a}: silent_video / audio_removed=true must not contain standalone audio")
        check_av_metadata(info, rel_a, source_id, errors)

    if modality == "audio_visual" and videos and total_standalone_audio_streams + total_video_audio_streams == 0:
        errors.append("modality='audio_visual' has neither embedded video audio streams nor valid standalone audio streams")

    # Cross-check task.toml declared resolution & duration on single-video tasks
    if len(videos) == 1 and not is_frozen_v01:
        decl_res = str(meta.get("video_resolution", ""))
        if probed_resolutions and decl_res and probed_resolutions[0] != decl_res:
            errors.append(
                f"task.toml video_resolution={decl_res!r} does not match actual video {probed_resolutions[0]!r}"
            )
        if probed_durations and "video_duration_sec" in meta:
            try:
                decl_dur = float(meta["video_duration_sec"])
                if abs(probed_durations[0] - decl_dur) > 3.0:
                    warnings.append(
                        f"task.toml video_duration_sec={decl_dur} differs from actual duration {probed_durations[0]:.2f}s"
                    )
            except (TypeError, ValueError):
                pass


def check_near_static_video(
    video_path: Path,
    rel_v: str,
    duration_sec: float,
    warnings: list[str],
) -> None:
    """Warn if a >=2s video has nearly zero pixel motion across evenly spaced frames."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or duration_sec < 2.0:
        return
    sample_fps = min(1.0, 5.0 / max(duration_sec, 2.0))
    cmd = [
        ffmpeg,
        "-v",
        "error",
        "-i",
        str(video_path),
        "-vf",
        f"fps={sample_fps:.4f},scale=16:16,format=gray",
        "-frames:v",
        "5",
        "-f",
        "rawvideo",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return
    if proc.returncode != 0 or len(proc.stdout) < 256 * 3:
        return
    raw = proc.stdout
    n_frames = len(raw) // 256
    frames = [raw[i * 256 : (i + 1) * 256] for i in range(n_frames)]
    diffs = [
        sum(abs(a - b) for a, b in zip(frames[i], frames[i + 1])) / 256.0
        for i in range(len(frames) - 1)
    ]
    if diffs and max(diffs) < 0.5:
        warnings.append(
            f"{rel_v}: video appears nearly static across sampled frames "
            f"(max mean pixel diff {max(diffs):.2f}/255); confirm this is a real dynamic video rather than a static image"
        )


def check_offline_imports(path: Path, rel: str, errors: list[str]) -> None:
    """Reject network and LLM modules imported by a grader file."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"), filename=str(path))
    except SyntaxError as exc:
        errors.append(f"{rel} Python syntax error: {exc}")
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules = [node.module]
        else:
            continue
        for module in modules:
            if module.split(".")[0] in FORBIDDEN_EVAL_IMPORTS:
                errors.append(
                    f"{rel} imports forbidden network/API module '{module}' (grader must be 100% offline deterministic)"
                )


def check_code_and_scripts(task_dir: Path, is_frozen_v01: bool, errors: list[str]) -> bool:
    """Validate Dockerfile, solve.sh, test.sh, and evaluate.py. Returns dockerfile_fetches_hf."""
    dockerfile_fetches_hf = False
    df_path = task_dir / "environment" / "Dockerfile"
    if df_path.is_file():
        raw_df = df_path.read_bytes()
        if b"\r\n" in raw_df:
            errors.append("environment/Dockerfile contains Windows CRLF (\\r\\n) line endings; convert to LF")
        df_text = raw_df.decode("utf-8", errors="replace")
        active_df = "\n".join(
            line for line in df_text.splitlines() if line.strip() and not line.lstrip().startswith("#")
        )
        hf_url_re = re.compile(
            rf"https://huggingface\.co/datasets/vision-last-exam/vle-assets/resolve/[0-9a-f]{{40}}/tasks/{re.escape(task_dir.name)}/"
        )
        dockerfile_fetches_hf = bool(hf_url_re.search(active_df)) and ("sha256sum" in active_df)

        # Join continued lines so a package list spread over several lines is read as one command.
        joined_df = re.sub(r"\\[ \t]*\n", " ", active_df)
        if re.search(r"^\s*FROM\s+--platform=", joined_df, re.IGNORECASE | re.MULTILINE):
            errors.append(
                "environment/Dockerfile pins 'FROM --platform=...'; keep multi-arch portable for x86_64 and arm64"
            )
        if APT_PIN_RE.search(joined_df):
            errors.append(
                "environment/Dockerfile pins apt package version (pkg=version), which breaks when Debian repos rotate"
            )
        for lineno, line in enumerate(df_text.splitlines(), 1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if re.search(r"\b(solution|tests)\b", stripped):
                errors.append(f"environment/Dockerfile:{lineno} must not reference solution/ or tests/")

    for rel_sh in ("solution/solve.sh", "tests/test.sh"):
        sh_p = task_dir / rel_sh
        if not sh_p.is_file():
            continue
        raw_sh = sh_p.read_bytes()
        if b"\r\n" in raw_sh:
            errors.append(f"{rel_sh} contains Windows CRLF (\\r\\n) line endings; convert to LF")
        res = subprocess.run(["bash", "-n", str(sh_p)], capture_output=True, text=True)
        if res.returncode != 0:
            errors.append(f"{rel_sh} failed 'bash -n' syntax check: {res.stderr.strip()}")

    test_sh = task_dir / "tests" / "test.sh"
    if test_sh.is_file():
        tsh_text = test_sh.read_text(encoding="utf-8", errors="replace")
        if "reward.txt" not in tsh_text or "report.json" not in tsh_text:
            errors.append("tests/test.sh must write both reward.txt and report.json")
        if "reward.json" in tsh_text:
            errors.append("tests/test.sh must not write reward.json (use binary reward.txt + report.json only)")

    eval_py = task_dir / "tests" / "evaluate.py"
    if eval_py.is_file():
        if "reward.json" in eval_py.read_text(encoding="utf-8", errors="replace"):
            errors.append("tests/evaluate.py must not write reward.json (Harbor overrides reward.txt if present)")
    # evaluate.py can import any module next to it, so hold helpers to the same offline rule.
    for grader in sorted((task_dir / "tests").rglob("*.py")):
        check_offline_imports(grader, grader.relative_to(task_dir).as_posix(), errors)

    return dockerfile_fetches_hf


def check_range(
    section: dict,
    sec_name: str,
    key: str,
    lo: int | float,
    hi: int | float,
    errors: list[str],
) -> None:
    if key not in section:
        errors.append(f"[{sec_name}].{key} is required")
        return
    val = section[key]
    if not isinstance(val, (int, float)) or isinstance(val, bool) or not (lo <= val <= hi):
        errors.append(f"[{sec_name}].{key}={val!r} out of allowed range [{lo}, {hi}]")


def build_corpus_index() -> tuple[dict[tuple[str, str], list[str]], dict[str, set[str]]]:
    """Index (source_platform, source_id) and instruction word-bigrams across tasks."""
    source_idx: dict[tuple[str, str], list[str]] = {}
    bigram_idx: dict[str, set[str]] = {}
    for p in sorted((REPO_ROOT / "tasks").glob("*/task.toml")):
        tid = p.parent.name
        try:
            cfg = tomllib.loads(p.read_text(encoding="utf-8"))
            m = cfg.get("metadata", {})
            plat = str(m.get("source_platform", "")).strip().lower()
            sid = str(m.get("source_id", "")).strip()
            if plat and sid and sid.lower() not in {"synthetic", "original", "n/a"}:
                source_idx.setdefault((plat, sid), []).append(tid)
        except Exception:
            pass
        ip = p.parent / "instruction.md"
        if ip.is_file():
            toks = re.findall(r"[a-z0-9]+", ip.read_text(encoding="utf-8", errors="ignore").lower())
            if len(toks) >= 4:
                bigram_idx[tid] = {f"{toks[i]}_{toks[i+1]}" for i in range(len(toks) - 1)}
    return source_idx, bigram_idx


def check_similarity_warnings(
    task_dir: Path,
    meta: dict,
    source_idx: dict[tuple[str, str], list[str]],
    bigram_idx: dict[str, set[str]],
    warnings: list[str],
) -> None:
    tid = task_dir.name
    plat = str(meta.get("source_platform", "")).strip().lower()
    sid = str(meta.get("source_id", "")).strip()
    if plat and sid and (plat, sid) in source_idx:
        others = [x for x in source_idx[(plat, sid)] if x != tid]
        if others:
            warnings.append(
                f"same source ({plat}: {sid}) is also used by existing task(s): {', '.join(others[:3])} — reviewer should verify non-duplication"
            )

    ip = task_dir / "instruction.md"
    if ip.is_file():
        toks = re.findall(r"[a-z0-9]+", ip.read_text(encoding="utf-8", errors="ignore").lower())
        if len(toks) >= 4:
            cur_bg = {f"{toks[i]}_{toks[i+1]}" for i in range(len(toks) - 1)}
            best_sim, best_other = 0.0, ""
            for other_id, other_bg in bigram_idx.items():
                if other_id == tid or not other_bg:
                    continue
                inter = len(cur_bg & other_bg)
                union = len(cur_bg | other_bg)
                sim = inter / union if union else 0.0
                if sim > best_sim:
                    best_sim, best_other = sim, other_id
            if best_sim >= 0.65:
                warnings.append(
                    f"instruction.md has high text similarity ({best_sim:.2f} Jaccard) with '{best_other}' — reviewer should verify distinctness"
                )


def validate_task(
    task_dir: Path,
    frozen_tasks: dict[str, dict],
    source_idx: dict[tuple[str, str], list[str]],
    bigram_idx: dict[str, set[str]],
    check_media: bool = True,
    require_materialized_media: bool = False,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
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

    # A sparse full-corpus pass intentionally omits unchanged media. A scoped
    # PR or target check must not silently report success without inspecting
    # every tracked asset in scope.
    if check_media and require_materialized_media:
        missing_assets = [
            p for p in (git_paths or [])
            if p.startswith("environment/assets/") and not (task_dir / p).is_file()
        ]
        if missing_assets:
            errors.append(
                f"{len(missing_assets)} tracked environment/assets file(s) not materialized "
                f"(e.g. {missing_assets[0]}); run git sparse-checkout add "
                f"'/tasks/{task_id}/environment/assets/**' before scoped media validation"
            )

    reported_bad_dirs: set[str] = set()
    for rel in all_paths:
        parts = rel.split("/")
        if len(parts) == 1:
            if parts[0] not in ALLOWED_TOP_FILES:
                errors.append(
                    f"unexpected top-level file '{rel}' (allowed: task.toml, instruction.md, optional NOTICE; "
                    f"move provenance notes/scripts and local blind-run evidence into authoring/)"
                )
        else:
            if parts[0] not in ALLOWED_TOP_DIRS:
                if parts[0] not in reported_bad_dirs:
                    reported_bad_dirs.add(parts[0])
                    errors.append(
                        f"unexpected directory '{parts[0]}/' (Harbor 1.4 allows only environment/, solution/, tests/, authoring/; "
                        f"move provenance or validation artifacts under authoring/)"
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

    for req in required_files:
        p = task_dir / req
        if not p.is_file():
            errors.append(f"missing required file '{req}'")

    gt_files = [
        p for p in all_paths if p.startswith("tests/") and p not in {"tests/test.sh", "tests/evaluate.py"}
    ]
    if not gt_files:
        errors.append("tests/ must include ground truth file(s) (e.g. tests/gt.json or tests/gt_masks/)")

    dockerfile_fetches_hf = check_code_and_scripts(task_dir, is_frozen_v01=is_frozen_v01, errors=errors)

    has_assets = any(p.startswith("environment/assets/") for p in all_paths)
    if not has_assets and not dockerfile_fetches_hf:
        errors.append(
            "task must provide input media under environment/assets/ (<=30 MiB) or fetch from vision-last-exam/vle-assets in Dockerfile"
        )

    instr_path = task_dir / "instruction.md"
    if instr_path.is_file():
        instr_text = instr_path.read_text(encoding="utf-8", errors="replace").strip()
        if len(instr_text) < 40:
            errors.append("instruction.md is too short")
        if "/workspace/" not in instr_text:
            errors.append("instruction.md must use explicit absolute paths under /workspace/")

    toml_path = task_dir / "task.toml"
    if not toml_path.is_file():
        return errors, warnings

    try:
        cfg = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"task.toml TOML parse error: {exc}")
        return errors, warnings

    if cfg.get("schema_version") != "1.4":
        errors.append(f"schema_version must be '1.4' (got {cfg.get('schema_version')!r})")

    artifacts = cfg.get("artifacts")
    if not isinstance(artifacts, list) or not artifacts:
        errors.append("top-level 'artifacts' list must declare at least one output artifact (e.g. /workspace/answer.json)")

    invalid_sections = [
        name for name in ("task", "metadata", "agent", "environment", "verifier")
        if name in cfg and not isinstance(cfg[name], dict)
    ]
    if invalid_sections:
        errors.extend(f"[{name}] must be a TOML table" for name in invalid_sections)
        return errors, warnings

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

    if not isinstance(meta.get("capability"), str) or meta.get("capability") not in VALID_CAPABILITIES:
        errors.append(
            f"[metadata].capability invalid: {meta.get('capability')!r} (expected one of {sorted(VALID_CAPABILITIES)})"
        )

    modality = meta.get("modality")
    if not isinstance(modality, str) or modality not in VALID_MODALITIES:
        errors.append(
            f"[metadata].modality invalid: {modality!r} (expected one of {sorted(VALID_MODALITIES)})"
        )

    if not isinstance(meta.get("face_policy"), str) or meta.get("face_policy") not in VALID_FACE_POLICIES:
        errors.append(f"[metadata].face_policy invalid: {meta.get('face_policy')!r}")

    audio_removed = meta.get("audio_removed")
    if not isinstance(audio_removed, bool):
        errors.append("[metadata].audio_removed must be a boolean")
    elif modality in ("silent_video", "multi_image") and audio_removed is not True:
        errors.append(f"modality={modality!r} requires audio_removed = true")
    elif modality == "audio_visual" and audio_removed is not False:
        errors.append("modality='audio_visual' requires audio_removed = false")

    for req_key in ("source_platform", "source_id", "source_license", "reward_rule"):
        if not str(meta.get(req_key, "")).strip():
            errors.append(f"[metadata].{req_key} must be non-empty")

    if not is_frozen_v01:
        for prov_key in ("source_platform", "source_id"):
            prov_val = str(meta.get(prov_key, "")).strip().lower()
            if prov_val in PLACEHOLDER_SOURCE_TOKENS:
                errors.append(
                    f"[metadata].{prov_key}={meta.get(prov_key)!r} cannot be a placeholder for new VLE tasks; cite verifiable media or simulation provenance"
                )

    lic_low = str(meta.get("source_license", "")).strip().lower()
    if any(tok == lic_low or (len(tok) > 4 and tok in lic_low) for tok in FORBIDDEN_LICENSE_TOKENS):
        errors.append(
            f"[metadata].source_license {meta.get('source_license')!r} is not an approved redistributable license"
        )

    if modality in ("silent_video", "audio_visual"):
        for k in ("video_resolution", "video_fps", "video_duration_sec"):
            if k not in meta:
                errors.append(f"[metadata].{k} is required for video modality '{modality}'")
        if "video_resolution" in meta and not RES_RE.match(str(meta["video_resolution"])):
            errors.append(f"[metadata].video_resolution must match 'WIDTHxHEIGHT' (got {meta['video_resolution']!r})")
    elif modality == "multi_image":
        for k in ("image_count", "image_resolution"):
            if k not in meta:
                errors.append(f"[metadata].{k} is required for modality='multi_image'")

    # Resource & timeout guardrails
    agent_sec = cfg.get("agent", {})
    env_sec = cfg.get("environment", {})
    ver_sec = cfg.get("verifier", {})

    check_range(agent_sec, "agent", "timeout_sec", 300, 10800, errors)
    check_range(env_sec, "environment", "build_timeout_sec", 60, 1800, errors)
    check_range(env_sec, "environment", "cpus", 1, 8, errors)
    check_range(env_sec, "environment", "memory_mb", 1024, 16384, errors)
    check_range(env_sec, "environment", "storage_mb", 1024, 20480, errors)
    check_range(ver_sec, "verifier", "timeout_sec", 10, 600, errors)

    env_mode = ver_sec.get("environment_mode")
    if env_mode is not None and env_mode not in ("shared", "separate"):
        errors.append(
            f"[verifier].environment_mode must be 'shared' or 'separate' (got {env_mode!r})"
        )

    if env_sec.get("network_mode") != "public":
        errors.append(
            f"[environment].network_mode must be 'public' for Harbor scheduler compatibility (got {env_sec.get('network_mode')!r})"
        )
    if env_sec.get("workdir") != "/workspace":
        errors.append(f"[environment].workdir must be '/workspace' (got {env_sec.get('workdir')!r})")

    if not is_frozen_v01:
        check_similarity_warnings(
            task_dir,
            meta=meta,
            source_idx=source_idx,
            bigram_idx=bigram_idx,
            warnings=warnings,
        )
        if prompt_audit is not None:
            pa = prompt_audit.inspect_task(task_dir)
            if pa.example_lines:
                line_list = ", ".join(str(ln) for ln in pa.example_lines)
                errors.append(
                    f"instruction.md JSON example at line(s) {line_list} literally matches ground-truth labels in solution/solve.sh; "
                    "replace literal GT labels in prompt examples with placeholders (e.g. '<label>')"
                )
            if pa.periodic_series > 0:
                warnings.append(
                    f"solution/solve.sh contains {pa.periodic_series} strictly periodic categorical label sequence(s) in numeric ID order; "
                    "verify items are genuinely shuffled and admit no label-order shortcut"
                )

    if check_media and isinstance(modality, str) and isinstance(audio_removed, bool):
        check_media_and_size(
            task_dir,
            is_frozen_v01=is_frozen_v01,
            meta=meta,
            errors=errors,
            warnings=warnings,
        )

    return errors, warnings


def validate_registry_integrity(
    frozen_tasks: dict[str, dict],
    strict_hashes: bool = False,
    retired_tasks: dict[str, dict] | None = None,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not frozen_tasks:
        errors.append("registry.json missing or contains 0 frozen v0.1 tasks")
        return errors, warnings

    retired = retired_tasks or {}
    for tid, meta in sorted(retired.items()):
        if tid not in frozen_tasks:
            errors.append(f"retired v0.1 task '{tid}' is not listed in releases.v0.1.tasks")
            continue
        reason = meta.get("reason") if isinstance(meta, dict) else None
        if not isinstance(reason, str) or not reason.strip():
            errors.append(f"retired v0.1 task '{tid}' in registry.json must include a non-empty 'reason'")
        if (REPO_ROOT / "tasks" / tid).exists():
            errors.append(f"retired v0.1 task '{tid}' is still present in tasks/")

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
        if tid in retired:
            continue
        if not (REPO_ROOT / "tasks" / tid / "task.toml").is_file():
            errors.append(f"frozen v0.1 task '{tid}' is missing from tasks/")
            continue
        if tid in current_trees and current_trees[tid] != spec.get("git_tree"):
            msg = (
                f"frozen v0.1 task '{tid}' tree hash differs from registry.json "
                f"({spec.get('git_tree')[:7]} -> {current_trees[tid][:7]}); refresh registry.json before release"
            )
            if strict_hashes:
                errors.append(msg)
            else:
                warnings.append(msg)
    return errors, warnings


def is_protected_frozen_subpath(rel: str) -> bool:
    """Return True if a subpath under a frozen v0.1 task is media or ground truth."""
    if rel.startswith("environment/assets/"):
        return True
    if rel.startswith("tests/") and rel not in {"tests/evaluate.py", "tests/test.sh"}:
        return True
    return False


def validate_pr_diff(
    pr_base: str,
    frozen_tasks: dict[str, dict],
    allow_frozen_edit: bool,
    allow_repo_changes: bool,
) -> tuple[list[str], list[Path]]:
    errors: list[str] = []
    # By default Git prints non-ASCII paths as quoted octal, which would not start with tasks/.
    diff_lines = git_lines(["-c", "core.quotePath=false", "diff", "--name-status", f"{pr_base}...HEAD"])

    touched_tasks: set[str] = set()
    added_tasks: set[str] = set()
    frozen_subpaths: dict[str, list[str]] = {}
    outside_task_files: list[str] = []

    for line in diff_lines:
        parts = line.split("\t")
        for p in parts[1:]:
            segs = p.split("/")
            if len(segs) >= 3 and segs[0] == "tasks":
                tid = segs[1]
                touched_tasks.add(tid)
                # A task is new when this diff creates its task.toml. Tasks already merged
                # into the base (for example v0.2) are not in the v0.1 registry either.
                if p == parts[-1] and segs[2:] == ["task.toml"] and parts[0][:1] in {"A", "R", "C"}:
                    added_tasks.add(tid)
                if tid in frozen_tasks:
                    frozen_subpaths.setdefault(tid, []).append("/".join(segs[2:]))
            else:
                outside_task_files.append(p)

    touched_frozen = sorted(tid for tid in touched_tasks if tid in frozen_tasks)
    touched_new = sorted(tid for tid in added_tasks if tid not in frozen_tasks)
    touched_merged = sorted(touched_tasks - set(touched_frozen) - set(touched_new))
    touched_existing = sorted([*touched_frozen, *touched_merged])

    # Scope rules for new tasks are derived strictly from the diff and cannot
    # be bypassed by stale 'task-fix' or 'infra' labels.
    if touched_existing and touched_new:
        errors.append(
            f"PR mixes new task(s) ({', '.join(touched_new)}) with existing task(s) ({', '.join(touched_existing)}). "
            "Submit new tasks (1 PR = 1 Task) and existing-task fixes in separate PRs."
        )

    if len(touched_new) > 1:
        errors.append(
            f"1 PR = 1 Task rule violated: PR adds {len(touched_new)} new tasks ({', '.join(touched_new)}). Split into one PR per task."
        )

    if touched_new and outside_task_files:
        errors.append(
            f"New task PR must only modify files under tasks/<task-id>/ (unexpected changes: {', '.join(outside_task_files[:5])})"
        )

    if touched_existing and outside_task_files and not allow_repo_changes:
        allow_registry_only = (
            allow_frozen_edit
            and bool(touched_frozen)
            and set(outside_task_files) <= {"registry.json"}
        )
        if not allow_registry_only:
            errors.append(
                f"Task PR must only modify files under tasks/ (unexpected changes: {', '.join(outside_task_files[:5])})"
            )

    for tid in touched_frozen:
        if not (REPO_ROOT / "tasks" / tid / "task.toml").is_file() and not allow_frozen_edit:
            errors.append(
                f"PR removes frozen v0.1 task '{tid}' without explicit --allow-frozen-edit / 'allow-frozen-gt-edit' override."
            )
        protected = sorted({rel for rel in frozen_subpaths.get(tid, []) if is_protected_frozen_subpath(rel)})
        if protected and not allow_frozen_edit:
            errors.append(
                f"Frozen v0.1 task '{tid}' modifies protected media/ground-truth ({', '.join(protected[:3])}); "
                "defer ground-truth/media changes to v0.2 or require maintainer 'allow-frozen-gt-edit' override."
            )

    target_dirs = [
        REPO_ROOT / "tasks" / tid
        for tid in sorted(touched_tasks)
        if (REPO_ROOT / "tasks" / tid).is_dir()
    ]
    return errors, target_dirs


def write_step_summary(
    mode_label: str,
    global_errors: list[str],
    global_warnings: list[str],
    results: list[tuple[str, list[str], list[str]]],
    frozen_count: int,
) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    failed_tasks = sum(1 for _, errs, _ in results if errs)
    warn_tasks = sum(1 for _, _, warns in results if warns)
    overall_ok = (not global_errors) and (failed_tasks == 0)
    badge = "PASS" if overall_ok else "FAIL"

    lines = [
        f"### VLE Static Gate ({mode_label}): **{badge}**",
        "",
        f"- **Frozen `v0.1` Registry**: `{frozen_count}` tasks verified",
        f"- **Tasks Checked**: `{len(results)}` (`{failed_tasks}` failed, `{warn_tasks}` with warnings)",
        "",
    ]

    if global_errors:
        lines.append("#### Repository / PR Scope Errors")
        for e in global_errors:
            lines.append(f"- ❌ {e}")
        lines.append("")

    if global_warnings:
        lines.append("#### Registry Notices (non-blocking until release)")
        for w in global_warnings:
            lines.append(f"- ⚠️ {w}")
        lines.append("")

    if results and (len(results) <= 15 or failed_tasks > 0 or warn_tasks > 0):
        lines.extend(["| Task ID | Status | Findings |", "| :--- | :---: | :--- |"])
        for tid, errs, warns in results:
            if not errs and not warns and len(results) > 15:
                continue
            status = "❌ FAIL" if errs else ("⚠️ WARN" if warns else "✅ PASS")
            notes = [f"❌ {e}" for e in errs] + [f"⚠️ {w}" for w in warns]
            detail = "<br>".join(notes) if notes else "All checks passed"
            lines.append(f"| `{tid}` | {status} | {detail} |")
        lines.append("")

    with open(summary_path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate VLE Harbor 1.4 tasks and PR rules.")
    ap.add_argument("task_dirs", nargs="*", help="Specific task directories to validate")
    ap.add_argument("--pr-base", help="Base git ref/SHA for PR scope & freeze validation")
    ap.add_argument(
        "--allow-frozen-edit",
        action="store_true",
        help="Allow modifying frozen v0.1 media/ground-truth (or add maintainer 'allow-frozen-gt-edit' label)",
    )
    ap.add_argument(
        "--allow-repo-changes",
        action="store_true",
        help="Allow outer repo files alongside frozen task edits (auto-enabled when PR has 'infra' label)",
    )
    ap.add_argument(
        "--strict-registry",
        action="store_true",
        help="Fail if any frozen v0.1 task tree hash differs from registry.json (use before tagging a release)",
    )
    args = ap.parse_args()

    raw_labels = os.environ.get("PR_LABELS", "[]")
    try:
        pr_labels = {str(x).lower() for x in json.loads(raw_labels)}
    except Exception:
        pr_labels = set()

    allow_frozen = args.allow_frozen_edit or ("allow-frozen-gt-edit" in pr_labels)
    allow_repo = args.allow_repo_changes or ("infra" in pr_labels)
    frozen_tasks = load_frozen_v01()
    retired_tasks = load_retired_v01()
    source_idx, bigram_idx = build_corpus_index()

    global_errors: list[str] = []
    global_warnings: list[str] = []
    if not args.task_dirs:
        reg_errs, reg_warns = validate_registry_integrity(
            frozen_tasks, strict_hashes=args.strict_registry, retired_tasks=retired_tasks
        )
        global_errors.extend(reg_errs)
        global_warnings.extend(reg_warns)

    if args.pr_base:
        mode_label = "PR Diff & Media Gate"
        pr_errs, pr_task_dirs = validate_pr_diff(
            args.pr_base,
            frozen_tasks=frozen_tasks,
            allow_frozen_edit=allow_frozen,
            allow_repo_changes=allow_repo,
        )
        global_errors.extend(pr_errs)
        targets = pr_task_dirs
    elif args.task_dirs:
        mode_label = "Target Task Check"
        targets = [Path(p).resolve() for p in args.task_dirs]
    else:
        mode_label = "Full Corpus & Registry Check"
        targets = sorted(p.parent for p in (REPO_ROOT / "tasks").glob("*/task.toml"))

    results: list[tuple[str, list[str], list[str]]] = []
    task_failures = 0
    for tdir in targets:
        terrs, twarns = validate_task(
            tdir,
            frozen_tasks=frozen_tasks,
            source_idx=source_idx,
            bigram_idx=bigram_idx,
            check_media=True,
            require_materialized_media=bool(args.pr_base or args.task_dirs),
        )
        results.append((tdir.name, terrs, twarns))
        if terrs:
            task_failures += 1
            print(f"[FAIL] {tdir.name}:")
            for e in terrs:
                print(f"  - {e}")
        if twarns:
            print(f"[WARN] {tdir.name}:")
            for w in twarns:
                print(f"  ! {w}")

    if global_warnings:
        print("[WARN] Registry notices:")
        for w in global_warnings:
            print(f"  ! {w}")

    if global_errors:
        print("[FAIL] Repository / PR checks:")
        for e in global_errors:
            print(f"  - {e}")

    write_step_summary(
        mode_label=mode_label,
        global_errors=global_errors,
        global_warnings=global_warnings,
        results=results,
        frozen_count=len(frozen_tasks),
    )

    if global_errors or task_failures:
        print(
            f"\nValidation FAILED ({len(global_errors)} repo/PR error(s), {task_failures}/{len(targets)} task(s) failed)."
        )
        return 1

    warn_count = len(global_warnings) + sum(len(w) for _, _, w in results)
    print(
        f"Validation PASSED ({len(targets)} task(s) checked, {warn_count} warning(s), v0.1 registry={len(frozen_tasks)} frozen tasks)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
