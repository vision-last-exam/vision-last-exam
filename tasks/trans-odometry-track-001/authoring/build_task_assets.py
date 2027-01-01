#!/usr/bin/env python3
r"""
Fast 20 fps comma2k19 (MIT) asset builder for vle/trans-odometry-track-001.

Run from the task's authoring/ directory:
  export VLE_COMMA2K19_DIR=<comma2k19-cache>   # local cache, outside the repo
  export HF_ENDPOINT=https://huggingface.co     # optional mirror override
  VLE_PICK=cand_01,cand_02,cand_05 python -X utf8 build_task_assets.py build

Source data: Hugging Face dataset `commaai/comma2k19` (MIT, see ../NOTICE). The script
downloads into <comma2k19-cache> only the `global_pose/frame_positions` files and the
`video.hevc` files of the selected 1-minute segments.

What this script does:
1. Converts ECEF frame_positions -> local ENU, scores candidate segments by curvature,
   turn chirality and GNSS jumps/stops.
2. Transcodes the 3 picked native 20 fps segments to silent H.264 and concatenates them
   (each after a 1 s black "Drive k" card) into environment/assets/input.mp4.
3. Renders 8 randomly rotated 768x768 maps (3 true + 3 proportion-warped + 2 mirrored)
   into environment/assets/map_01..08.png, plus tests/gt.json and solution/solve.sh.
"""

import io
import json
import math
import os
import pickle
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import numpy as np

# Local cache of commaai/comma2k19 downloads (Hugging Face); keep it outside the repo.
_raw_env = os.environ.get("VLE_COMMA2K19_DIR")
if not _raw_env:
    raise SystemExit("set VLE_COMMA2K19_DIR to a local cache directory for commaai/comma2k19")
RAW_ROOT = Path(_raw_env)
TASK_DIR = Path(__file__).resolve().parent.parent
INPUTS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOL_DIR = TASK_DIR / "solution"

HF_ENDPOINT = os.environ.get("HF_ENDPOINT", "https://hf-mirror.com").rstrip("/")


class _FollowPermanentRedirects(urllib.request.HTTPRedirectHandler):
    """Python < 3.11 urllib does not follow HTTP 308 (hf-mirror uses it); treat it like 307."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return super().redirect_request(req, fp, 307 if code == 308 else code, msg, headers, newurl)

    http_error_308 = urllib.request.HTTPRedirectHandler.http_error_302


# Keeps default handlers, incl. Windows system proxy picked up by getproxies()
urllib.request.install_opener(urllib.request.build_opener(_FollowPermanentRedirects))
REPO_ID = "commaai/comma2k19"


def imwrite_u(path, img) -> None:
    """cv2.imwrite silently fails on non-ASCII Windows paths; encode in memory instead."""
    path = Path(path)
    ok, buf = cv2.imencode(path.suffix or ".png", img)
    if not ok:
        raise IOError(f"cannot encode image for {path}")
    path.write_bytes(buf.tobytes())


def imread_u(path, flags=cv2.IMREAD_COLOR):
    """Unicode-path-safe cv2.imread; returns None if the file is missing (like cv2.imread)."""
    path = Path(path)
    if not path.exists():
        return None
    return cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8), flags)


def ecef_to_enu(ecef: np.ndarray) -> np.ndarray:
    """Convert (N, 3) ECEF meters to local (N, 2) East-North meters anchored at frame 0."""
    x0, y0, z0 = ecef[0]
    a = 6378137.0
    e2 = 6.69437999014e-3
    lon = math.atan2(y0, x0)
    p = math.hypot(x0, y0)
    lat = math.atan2(z0, p * (1.0 - e2))
    for _ in range(5):
        N = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
        lat = math.atan2(z0 + e2 * N * math.sin(lat), p)
    slat, clat = math.sin(lat), math.cos(lat)
    slon, clon = math.sin(lon), math.cos(lon)
    d = ecef - ecef[0]
    east = -slon * d[:, 0] + clon * d[:, 1]
    north = -slat * clon * d[:, 0] - slat * slon * d[:, 1] + clat * d[:, 2]
    return np.stack([east, north], axis=1)


def resample_polyline(pts: np.ndarray, n: int = 250) -> np.ndarray:
    d = np.hypot(np.diff(pts[:, 0]), np.diff(pts[:, 1]))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-6:
        return np.zeros((n, 2), dtype=np.float64)
    u = np.linspace(0.0, s[-1], n)
    return np.stack([np.interp(u, s, pts[:, 0]), np.interp(u, s, pts[:, 1])], axis=1)


def normalize_unit_rms(pts: np.ndarray) -> np.ndarray:
    p = pts - pts.mean(axis=0)
    rms = np.sqrt(np.mean(np.sum(p * p, axis=1)))
    return p / max(rms, 1e-8)


def procrustes_rmse_no_mirror(P: np.ndarray, Q: np.ndarray) -> float:
    H = P.T @ Q
    U, _, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = Vt.T @ U.T
    return float(np.sqrt(np.mean(np.sum((P @ R.T - Q) ** 2, axis=1))))


def make_perturbed(pts: np.ndarray, sx: float = 1.38, shear: float = 0.24) -> np.ndarray:
    p = normalize_unit_rms(pts)
    A = np.array([[sx, shear], [0.0, 1.0 / sx]])
    return p @ A.T


def total_turning_deg(pts: np.ndarray) -> float:
    rs = resample_polyline(pts, 100)
    v = np.diff(rs, axis=0)
    ang = np.arctan2(v[:, 1], v[:, 0])
    da = np.diff(ang)
    da = (da + np.pi) % (2 * np.pi) - np.pi
    return float(np.sum(np.abs(np.rad2deg(da))))


FPS = 20                 # comma2k19 frame_positions are sampled per video frame
SMOOTH_S = 1.0           # temporal Gaussian smoothing window (s) against GNSS jitter
HEADING_STEP_M = 10.0    # measure heading change every 10 m of travel
HEADING_DEADBAND = 0.5   # deg per 10 m step; below = noise (gentle highway bends are ~0.6-1)
SHARP_STEP_DEG = 23.0    # deg per 10 m (radius < ~25 m) = intersection-style turn
STOP_SPEED = 2.0         # m/s; below this the car is considered stationary
JUMP_SPEED = 50.0        # m/s between frames (180 km/h) = GNSS jump, reject segment


def smooth_track(enu: np.ndarray, win_s: float = SMOOTH_S) -> np.ndarray:
    k = max(3, int(round(win_s * FPS)) | 1)
    x = np.arange(k) - k // 2
    w = np.exp(-0.5 * (x / (k / 4.0)) ** 2)
    w /= w.sum()
    padded = np.pad(enu, ((k // 2, k // 2), (0, 0)), mode="edge")
    return np.stack([np.convolve(padded[:, j], w, mode="valid") for j in range(2)], axis=1)


def track_stats(enu_raw: np.ndarray) -> dict:
    """Jitter-robust geometry stats. Stationary GNSS drift adds ~0 here because headings are
    sampled per 10 m of travel on a smoothed track, with a small dead band."""
    raw_speed = np.hypot(*np.diff(enu_raw, axis=0).T) * FPS
    enu = smooth_track(enu_raw)
    speed = np.hypot(*np.diff(enu, axis=0).T) * FPS
    length = float(np.sum(speed) / FPS)
    n_steps = max(2, int(length / HEADING_STEP_M))
    pts = resample_polyline(enu, n_steps + 1)
    v = np.diff(pts, axis=0)
    da = np.diff(np.arctan2(v[:, 1], v[:, 0]))
    da = np.abs(np.rad2deg((da + np.pi) % (2 * np.pi) - np.pi))
    da = da[da > HEADING_DEADBAND]
    turn = float(da.sum())
    return {
        "enu": enu,
        "length": length,
        "turn": turn,
        "sharp_frac": float(da[da > SHARP_STEP_DEG].sum() / turn) if turn > 0 else 0.0,
        "moving_frac": float(np.mean(speed > STOP_SPEED)),
        "max_raw_speed": float(raw_speed.max()),
    }


def render_map(pts: np.ndarray, angle_deg: float, size: int = 768, pad: int = 84):
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    R = np.array([[c, -s], [s, c]])
    p = pts @ R.T
    xmin, xmax = p[:, 0].min(), p[:, 0].max()
    ymin, ymax = p[:, 1].min(), p[:, 1].max()
    span = max(xmax - xmin, ymax - ymin, 1e-6)
    scale = (size - 2 * pad) / span
    cx, cy = (xmin + xmax) / 2.0, (ymin + ymax) / 2.0
    px = (p[:, 0] - cx) * scale + size / 2.0
    py = size / 2.0 - (p[:, 1] - cy) * scale

    img = np.full((size, size, 3), 255, dtype=np.uint8)
    poly = np.round(np.stack([px, py], axis=1)).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(img, [poly], False, (18, 18, 18), 5, cv2.LINE_AA)
    start_xy = [round(float(px[0] / size), 4), round(float(py[0] / size), 4)]
    return img, start_xy


def hf_api_list_files() -> list[str]:
    """List repo files via Hugging Face tree API (no extra pip packages required)."""
    cache = RAW_ROOT / "_cache" / "hf_files.json"
    if cache.exists():
        print(f"[HF] Using cached file list {cache}", flush=True)
        return json.loads(cache.read_text(encoding="utf-8"))
    url = f"{HF_ENDPOINT}/api/datasets/{REPO_ID}?blobs=false"
    print(f"[HF] Querying file list from {url} (proxy: {urllib.request.getproxies().get('https', 'none')}) ...",
          flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        meta = json.loads(r.read().decode("utf-8"))
    files = [s["rfilename"] for s in meta.get("siblings", [])]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(files), encoding="utf-8")
    return files


class HttpRangeFile(io.RawIOBase):
    """Seekable read-only file over HTTP Range requests, so zipfile can read members of a
    multi-GB remote zip without downloading the whole archive."""

    MIN_READAHEAD = 64 << 10   # random access (zip headers): small requests
    MAX_READAHEAD = 2 << 20    # sequential streaming fallback: grows up to 2 MiB
    RETRIES = 8

    def __init__(self, url: str, size: int | None = None, segments: list | None = None):
        super().__init__()
        self.src_url = url  # mirror URL (redirects to a signed CDN URL)
        self.url = url      # resolved CDN URL, reused until its signature expires
        self.pos = 0
        self.buf_start = 0
        self.buf = b""
        self.readahead = self.MIN_READAHEAD
        self.segments = segments or []  # locally cached (start, bytes) ranges, e.g. zip directory
        self.recording = None           # when a list, every fetched range is appended to it
        if size is None:
            _, cr = self.get_range(0, 0)
            size = int(cr.rsplit("/", 1)[1])
        self.size = size

    def get_range(self, start: int, end: int):
        """Fetch bytes [start, end] inclusive. Thread-safe enough for concurrent callers."""
        last_err = None
        for attempt in range(self.RETRIES):
            try:
                req = urllib.request.Request(
                    self.url, headers={"User-Agent": "curl/8.0", "Range": f"bytes={start}-{end}"}
                )
                with urllib.request.urlopen(req, timeout=30) as r:
                    if r.status != 206:
                        raise PermissionError(
                            f"Server ignored Range header (HTTP {r.status}); cannot partially read {self.src_url}"
                        )
                    data = r.read()
                    self.url = r.geturl()
                    if self.recording is not None:
                        self.recording.append((start, data))
                    return data, r.headers.get("Content-Range", "")
            except PermissionError:
                raise
            except urllib.error.HTTPError as e:
                last_err = e
                self.url = self.src_url  # signed CDN URL likely expired: re-resolve via mirror
            except Exception as e:  # timeout / reset: back off and retry
                last_err = e
            wait = min(2 * (attempt + 1), 10)
            print(f"    [net] {type(last_err).__name__}: {last_err} -- retry {attempt + 1}/{self.RETRIES} in {wait}s",
                  flush=True)
            time.sleep(wait)
        raise last_err

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        if whence == io.SEEK_SET:
            self.pos = offset
        elif whence == io.SEEK_CUR:
            self.pos += offset
        else:
            self.pos = self.size + offset
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = max(0, min(n, self.size - self.pos))
        out = bytearray()
        while n > 0:
            off = self.pos - self.buf_start
            if 0 <= off < len(self.buf):
                chunk = self.buf[off:off + n]
                out += chunk
                self.pos += len(chunk)
                n -= len(chunk)
                continue
            seg = next(((st, d) for st, d in self.segments if st <= self.pos < st + len(d)), None)
            if seg:
                self.buf_start, self.buf = seg
                continue
            sequential = self.pos == self.buf_start + len(self.buf)
            self.readahead = min(self.readahead * 2, self.MAX_READAHEAD) if sequential else self.MIN_READAHEAD
            # cap each request so one slow request never has to carry the whole zip directory
            end = min(self.pos + min(max(n, self.readahead), self.MAX_READAHEAD), self.size) - 1
            self.buf, _ = self.get_range(self.pos, end)
            self.buf_start = self.pos
            if not self.buf:
                break
        return bytes(out)

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def local_path_for(rel_path: str) -> Path:
    """comma2k19 route names contain '|', which Windows forbids in file names."""
    return RAW_ROOT / rel_path.replace("|", "_")


# member name inside a remote zip -> (opened ZipFile, its HttpRangeFile)
ZIP_MEMBERS: dict[str, tuple[zipfile.ZipFile, HttpRangeFile]] = {}
SMALL_MEMBER = 4 << 20  # members below this are fetched with ONE range request


def read_small_member(rf: HttpRangeFile, info: zipfile.ZipInfo) -> bytes:
    """Fetch local header + data of one zip member in a single request, then decompress."""
    start = info.header_offset
    slack = 30 + 2 * len(info.filename.encode("utf-8")) + 1024  # local header + name + extra
    end = min(start + slack + info.compress_size, rf.size) - 1
    raw, _ = rf.get_range(start, end)
    if raw[:4] != b"PK\x03\x04":
        raise ValueError(f"bad local header for {info.filename}")
    name_len, extra_len = struct.unpack("<HH", raw[26:30])
    data_start = 30 + name_len + extra_len
    comp = raw[data_start:data_start + info.compress_size]
    if len(comp) < info.compress_size:
        raise ValueError(f"short read for {info.filename}")
    if info.compress_type == zipfile.ZIP_STORED:
        data = comp
    elif info.compress_type == zipfile.ZIP_DEFLATED:
        data = zlib.decompress(comp, -15)
    else:
        raise ValueError(f"unsupported compression {info.compress_type} for {info.filename}")
    if zlib.crc32(data) != info.CRC:
        raise ValueError(f"CRC mismatch for {info.filename}")
    return data


def open_remote_zips(zip_rels: list[str]) -> list[str]:
    """Read only the central directories of the given remote zips; return pose member names."""
    pose = []
    for rel in zip_rels:
        url = f"{HF_ENDPOINT}/datasets/{REPO_ID}/resolve/main/{rel}"
        cache = RAW_ROOT / "_cache" / (rel.replace("/", "__") + ".dir.pkl")
        zf = None
        if cache.exists():
            try:
                meta = pickle.loads(cache.read_bytes())
                rf = HttpRangeFile(url, size=meta["size"], segments=meta["segments"])
                zf = zipfile.ZipFile(rf)
                print(f"[ZIP] {rel}: directory from local cache", flush=True)
            except Exception as e:
                print(f"[ZIP] {rel}: bad cache ({type(e).__name__}: {e}); re-reading", flush=True)
                zf = None
        if zf is None:
            print(f"[ZIP] Reading central directory of {rel} ...", flush=True)
            rf = HttpRangeFile(url)
            rf.recording = []
            zf = zipfile.ZipFile(rf)
            cache.parent.mkdir(parents=True, exist_ok=True)
            tmp = cache.with_name(cache.name + ".tmp")
            tmp.write_bytes(pickle.dumps({"size": rf.size, "segments": rf.recording}))
            tmp.replace(cache)
            rf.recording = None
        names = zf.namelist()
        for name in names:
            ZIP_MEMBERS[name] = (zf, rf)
        found = [n for n in names if n.endswith("global_pose/frame_positions")]
        print(f"[ZIP]   {len(names)} entries, {len(found)} pose files", flush=True)
        pose.extend(found)
    return pose


def fetch(rel_path: str) -> Path:
    """Get a repo file locally, from inside a remote zip if needed."""
    dst = local_path_for(rel_path)
    if dst.exists() and dst.stat().st_size > 1000:
        return dst
    entry = ZIP_MEMBERS.get(rel_path)
    if entry is None:
        return hf_download(rel_path, dst)
    zf, rf = entry
    info = zf.getinfo(rel_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".part")
    if info.compress_size <= SMALL_MEMBER:
        tmp.write_bytes(read_small_member(rf, info))  # thread-safe: independent request
    else:
        download_large_member(rf, info, tmp)  # chunked + resumable, then local decompress
    tmp.replace(dst)
    return dst


BIG_CHUNK = 2 << 20  # 2 MiB per request: a dropped connection only loses one chunk


def download_large_member(rf: HttpRangeFile, info: zipfile.ZipInfo, tmp: Path):
    """Download a big zip member's raw (compressed) bytes in 2 MiB range requests into a
    resumable .zpart file, then decompress locally and verify the CRC."""
    if info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
        raise ValueError(f"unsupported compression {info.compress_type} for {info.filename}")
    head, _ = rf.get_range(info.header_offset, info.header_offset + 30 + 2 * len(info.filename.encode("utf-8")) + 1024)
    if head[:4] != b"PK\x03\x04":
        raise ValueError(f"bad local header for {info.filename}")
    name_len, extra_len = struct.unpack("<HH", head[26:30])
    data_start = info.header_offset + 30 + name_len + extra_len
    total = info.compress_size
    zpart = tmp.with_name(tmp.name + ".zpart")  # raw compressed bytes (resumable)
    have = zpart.stat().st_size if zpart.exists() else 0
    if have > total:
        have = 0
    if have:
        print(f"    resuming at {have / 1e6:.1f}/{total / 1e6:.1f} MB", flush=True)
    t0, got, last_print = time.time(), 0, have
    with open(zpart, "r+b" if have else "wb") as out:
        out.seek(have)
        out.truncate()
        while have < total:
            end = min(have + BIG_CHUNK, total) - 1
            data, _ = rf.get_range(data_start + have, data_start + end)
            if not data:
                raise IOError(f"empty range response for {info.filename}")
            out.write(data)
            out.flush()
            have += len(data)
            got += len(data)
            if have - last_print >= 8 << 20 or have == total:
                last_print = have
                rate = got / max(time.time() - t0, 1e-6) / 1e6
                print(f"    {have / 1e6:.1f}/{total / 1e6:.1f} MB ({rate:.2f} MB/s)", flush=True)

    crc = 0
    dec = zlib.decompressobj(-15) if info.compress_type == zipfile.ZIP_DEFLATED else None
    with open(zpart, "rb") as src, open(tmp, "wb") as dst:
        for block in iter(lambda: src.read(1 << 20), b""):
            block = dec.decompress(block) if dec else block
            crc = zlib.crc32(block, crc)
            dst.write(block)
        if dec:
            tail = dec.flush()
            crc = zlib.crc32(tail, crc)
            dst.write(tail)
    if crc != info.CRC:
        zpart.unlink()
        tmp.unlink()
        raise ValueError(f"CRC mismatch for {info.filename}; download discarded, will refetch")
    zpart.unlink()


def prefetch_parallel(rel_paths: list[str], workers: int) -> dict[str, Path]:
    """Fetch many small files concurrently; returns rel_path -> local path (failures omitted)."""
    out, total, done = {}, len(rel_paths), 0
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(fetch, p): p for p in rel_paths}
        for fut in as_completed(futs):
            p = futs[fut]
            done += 1
            try:
                out[p] = fut.result()
            except Exception as e:
                print(f"  [fail] {p}: {type(e).__name__}: {e}", flush=True)
            if done % 10 == 0 or done == total:
                print(f"  [fetch] {done}/{total} pose files ({time.time() - t0:.0f}s)", flush=True)
    return out


def hf_download(rel_path: str, dst: Path) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size > 1000:
        return dst
    url = f"{HF_ENDPOINT}/datasets/{REPO_ID}/resolve/main/{rel_path}"
    subprocess.run(
        [
            "curl.exe", "-fSL", "--retry", "4", "--retry-delay", "2",
            "--connect-timeout", "20", "-o", str(dst), url
        ],
        check=True,
    )
    return dst


CAND_DIR = RAW_ROOT / "candidates"
CAND_JSON = CAND_DIR / "candidates.json"
N_CANDIDATES = int(os.environ.get("VLE_N_CANDIDATES", "15"))
MAX_PER_ROUTE = int(os.environ.get("VLE_MAX_PER_ROUTE", "3"))
MIN_PAIR_SEP = 0.30  # min no-mirror Procrustes distance between any two chosen segments
MIN_MOVING_FRAC = 0.6  # reject segments where the car is stopped >40% of the minute
MIN_TURN_DEG = float(os.environ.get("VLE_MIN_TURN", "60"))  # comma2k19 is mostly highway: 130 leaves ~0
# Score penalty for turning done in tight intersection-style turns (easy for humans to count);
# 0 = ignore sharpness, 1 = only gentle curves count.
SHARP_PENALTY = float(os.environ.get("VLE_SHARP_PENALTY", "0.5"))


def transcode_to_mp4(hevc_local: Path, mp4_path: Path):
    mp4_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-r", "20", "-i", str(hevc_local),
            "-an", "-map_metadata", "-1",
            "-vf", "scale=960:-2",
            "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(mp4_path),
        ],
        check=True,
    )


def scan_pose_candidates() -> list[dict]:
    """Fetch tiny frame_positions files and keep curvy, chiral segments."""
    files = hf_api_list_files()
    pos_files = [f for f in files if f.endswith("global_pose/frame_positions")]
    print(f"[HF] Found {len(pos_files)} pose files in {REPO_ID}.", flush=True)

    if not pos_files:
        # Repo stores raw_data/Chunk_N.zip: read members remotely via HTTP Range (no full download)
        chunk_re = re.compile(r"raw_data/Chunk_(\d+)\.zip$")
        chunks = sorted((f for f in files if chunk_re.search(f)), key=lambda f: int(chunk_re.search(f).group(1)))
        n_chunks = int(os.environ.get("VLE_N_CHUNKS", "10"))
        pos_files = open_remote_zips(chunks[:n_chunks])
        print(f"[ZIP] {len(pos_files)} pose files across {min(n_chunks, len(chunks))} chunks.", flush=True)

    # Scan up to VLE_MAX_SCAN segments, strided across all routes
    pos_files = sorted(pos_files)
    max_scan = int(os.environ.get("VLE_MAX_SCAN", "0"))  # 0 = scan all
    if 0 < max_scan < len(pos_files):
        stride = len(pos_files) / max_scan
        pos_files = [pos_files[int(i * stride)] for i in range(max_scan)]

    workers = int(os.environ.get("VLE_WORKERS", "8"))
    print(f"[SCAN] Fetching {len(pos_files)} pose files with {workers} parallel workers ...", flush=True)
    local = prefetch_parallel(pos_files, workers)

    cands = []
    reasons = {"bad_shape": 0, "gnss_jump": 0, "mostly_stopped": 0, "short_or_straight": 0,
               "not_chiral": 0, "error": 0}
    for pf in pos_files:
        if pf not in local:
            continue
        seg_dir = pf.rsplit("/global_pose/frame_positions", 1)[0]
        try:
            ecef = np.load(local[pf])
            if ecef.ndim != 2 or ecef.shape[0] < 1000 or ecef.shape[1] != 3:
                reasons["bad_shape"] += 1
                continue
            st = track_stats(ecef_to_enu(ecef))
            if st["max_raw_speed"] > JUMP_SPEED:
                reasons["gnss_jump"] += 1
                continue
            if st["moving_frac"] < MIN_MOVING_FRAC:
                reasons["mostly_stopped"] += 1
                continue
            if st["length"] < 250.0 or st["turn"] < MIN_TURN_DEG:
                reasons["short_or_straight"] += 1
                continue
            enu = st["enu"]
            pts_norm = normalize_unit_rms(resample_polyline(enu, 250))
            pts_mir = normalize_unit_rms(np.stack([-pts_norm[:, 0], pts_norm[:, 1]], axis=1))
            mir_sep = procrustes_rmse_no_mirror(pts_norm, pts_mir)
            if mir_sep < 0.28:  # mirror is (nearly) a rotation of itself -> not chiral
                reasons["not_chiral"] += 1
                continue
            score = st["turn"] * mir_sep * (1.0 - SHARP_PENALTY * st["sharp_frac"])
            cands.append({
                "score": score, "turn": st["turn"], "length": st["length"], "mir_sep": mir_sep,
                "sharp_frac": st["sharp_frac"], "moving_frac": st["moving_frac"],
                "seg_dir": seg_dir, "enu": enu, "pts_norm": pts_norm,
            })
            print(f"  [CURVY] {seg_dir}: len={st['length']:.0f}m, turn={st['turn']:.0f}deg, "
                  f"sharp={st['sharp_frac']:.2f}, moving={st['moving_frac']:.2f}, mir_sep={mir_sep:.3f}", flush=True)
        except Exception as e:
            reasons["error"] += 1
            print(f"  [skip] {seg_dir}: {type(e).__name__}: {e}", flush=True)
    print(f"[SCAN] {len(cands)} curvy candidates; rejected: {reasons}", flush=True)
    return cands


def render_preview_sheet(records: list[dict], enus: list[np.ndarray], out_path: Path, tile: int = 320, cols: int = 5):
    """North-up thumbnails; green dot = start. For human review only (never shipped)."""
    rows = max(1, math.ceil(len(records) / cols))
    sheet = np.full((rows * tile, cols * tile, 3), 255, dtype=np.uint8)
    for k, (rec, enu) in enumerate(zip(records, enus)):
        img, start_xy = render_map(normalize_unit_rms(resample_polyline(enu, 250)), 0.0, size=tile, pad=36)
        sx, sy = int(start_xy[0] * tile), int(start_xy[1] * tile)
        cv2.circle(img, (sx, sy), 7, (0, 170, 0), -1, cv2.LINE_AA)
        label = f"{rec['cand_id']} {rec['turn_deg']:.0f}deg {rec['length_m']:.0f}m sharp{rec['sharp_frac']:.2f}"
        cv2.putText(img, label, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 200), 1, cv2.LINE_AA)
        cv2.rectangle(img, (0, 0), (tile - 1, tile - 1), (200, 200, 200), 1)
        r, c = divmod(k, cols)
        sheet[r * tile:(r + 1) * tile, c * tile:(c + 1) * tile] = img
    imwrite_u(out_path, sheet)


def stage_candidates():
    """Stage 1: pick top-N distinct curvy segments, download + transcode their videos."""
    CAND_DIR.mkdir(parents=True, exist_ok=True)
    cands = scan_pose_candidates()
    cands.sort(key=lambda c: c["score"], reverse=True)

    selected, per_route = [], {}
    for c in cands:
        route = c["seg_dir"].rsplit("/", 1)[0]
        if per_route.get(route, 0) >= MAX_PER_ROUTE:
            continue
        if any(procrustes_rmse_no_mirror(c["pts_norm"], s["pts_norm"]) < MIN_PAIR_SEP for s in selected):
            continue
        selected.append(c)
        per_route[route] = per_route.get(route, 0) + 1
        if len(selected) == 2 * N_CANDIDATES:  # extra backups in case some downloads fail
            break
    print(f"[CAND] {len(cands)} curvy segments -> {len(selected)} distinct candidates "
          f"across {len(per_route)} routes (max {MAX_PER_ROUTE}/route).", flush=True)
    if len(selected) < N_CANDIDATES:
        print(f"[CAND] WARNING: only {len(selected)} distinct candidates for {N_CANDIDATES} slots; "
              f"lower VLE_MIN_TURN or raise VLE_MAX_PER_ROUTE to find more.", flush=True)

    # cand_XX numbering changes whenever ranking changes, so clear stale numbered outputs
    # (all regenerable from the per-segment caches below) before writing the new set.
    for stale in list(CAND_DIR.glob("cand_*.mp4")) + list(CAND_DIR.glob("cand_*_enu.npy")):
        stale.unlink()
    seg_cache = CAND_DIR / "by_segment"
    seg_cache.mkdir(exist_ok=True)

    records, enus = [], []
    for c in selected:
        if len(records) == N_CANDIDATES:
            break
        cid = f"cand_{len(records) + 1:02d}"
        hevc_rel = f"{c['seg_dir']}/video.hevc"
        print(f"[{cid}] Downloading {hevc_rel} ...", flush=True)
        seg_mp4 = seg_cache / (c["seg_dir"].replace("|", "_").replace("/", "__") + ".mp4")
        try:
            hevc_local = fetch(hevc_rel)
            if not (seg_mp4.exists() and seg_mp4.stat().st_size > 1000):
                transcode_to_mp4(hevc_local, seg_mp4)
        except Exception as e:
            print(f"[{cid}] FAILED ({type(e).__name__}: {e}); partial download kept for resume, "
                  f"trying next-ranked segment", flush=True)
            continue
        mp4 = CAND_DIR / f"{cid}.mp4"
        shutil.copyfile(seg_mp4, mp4)
        np.save(CAND_DIR / f"{cid}_enu.npy", c["enu"])
        print(f"[{cid}] {mp4.name} ({mp4.stat().st_size/1e6:.1f} MB)", flush=True)
        records.append({
            "cand_id": cid, "seg_dir": c["seg_dir"], "route": c["seg_dir"].rsplit("/", 1)[0],
            "turn_deg": round(c["turn"], 1), "length_m": round(c["length"], 1),
            "sharp_frac": round(c["sharp_frac"], 3), "moving_frac": round(c["moving_frac"], 3),
            "mir_sep": round(c["mir_sep"], 4), "score": round(c["score"], 2),
        })
        enus.append(c["enu"])
        # Write incrementally so an interrupted run keeps finished candidates
        CAND_JSON.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    preview = CAND_DIR / "candidates_preview.png"
    render_preview_sheet(records, enus, preview)
    print(f"DONE stage 1: {len(records)} candidates in {CAND_DIR}")
    print(f"  review videos cand_XX.mp4 + {preview.name}, then run:")
    print(f"  $env:VLE_PICK=\"cand_01,cand_02,cand_03,cand_04\"; python -X utf8 {Path(__file__).name} build")


N_DRIVES = 3
N_MIRRORS = 2          # drives that also get a mirror distractor (all get a warp)
CARD_S = 1.0          # black title card ("Drive k") before each segment
VIDEO_NAME = "input.mp4"
VIDEO_CRF = int(os.environ.get("VLE_CRF", "27"))  # keeps environment/assets/ under the 30 MiB Git limit


def make_title_card(path: Path, text: str, w: int, h: int):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (w, h), (0, 0, 0))
    dr = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", h // 7)
    except OSError:
        font = ImageFont.truetype("DejaVuSans.ttf", h // 7)
    x0, y0, x1, y1 = dr.textbbox((0, 0), text, font=font)
    dr.text(((w - (x1 - x0)) / 2 - x0, (h - (y1 - y0)) / 2 - y0), text, font=font, fill=(255, 255, 255))
    img.save(path)


def concat_with_cards(clips: list[Path], out_path: Path, tmp_dir: Path) -> list[dict]:
    """[card 'Drive 1'][clip 1][card 'Drive 2'][clip 2]... as one silent 20 fps MP4.
    Returns the frame timeline of every clip."""
    w, h = (int(v) for v in subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
         "-of", "csv=p=0", str(clips[0])], capture_output=True, text=True, check=True).stdout.strip().split(","))
    args, filt, timeline, frame = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"], "", [], 0
    card_frames = int(round(CARD_S * FPS))
    for k, clip in enumerate(clips):
        card = tmp_dir / f"card_{k + 1}.png"
        make_title_card(card, f"Drive {k + 1}", w, h)
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{CARD_S}", "-i", str(card), "-i", str(clip)]
        n = int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(clip)],
                               capture_output=True, text=True, check=True).stdout.strip())
        frame += card_frames
        timeline.append({"start_frame": frame, "end_frame": frame + n - 1})
        frame += n
        for j in (2 * k, 2 * k + 1):
            filt += f"[{j}:v]fps={FPS},scale={w}:{h},setsar=1,format=yuv420p[v{j}];"
    filt += "".join(f"[v{j}]" for j in range(2 * len(clips))) + f"concat=n={2 * len(clips)}:v=1:a=0[out]"
    args += ["-filter_complex", filt, "-map", "[out]", "-an", "-map_metadata", "-1", "-r", str(FPS),
             "-c:v", "libx264", "-crf", str(VIDEO_CRF), "-preset", "slow", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", "-fflags", "+bitexact", str(out_path)]
    subprocess.run(args, check=True)
    return timeline


def stage_build():
    """Stage 2: 3 chosen candidates -> one concatenated video with title cards, 8 maps, ground truth."""
    if not CAND_JSON.exists():
        raise SystemExit(f"{CAND_JSON} not found; run stage 1 first (no argument or 'candidates').")
    records = {r["cand_id"]: r for r in json.loads(CAND_JSON.read_text(encoding="utf-8"))}

    pick = [p.strip() for p in os.environ.get("VLE_PICK", "").split(",") if p.strip()]
    if pick:
        missing = [p for p in pick if p not in records]
        if missing or len(pick) != N_DRIVES or len(set(pick)) != N_DRIVES:
            raise SystemExit(f"VLE_PICK must list {N_DRIVES} distinct ids from candidates.json; bad: {missing or pick}")
        chosen = [records[p] for p in pick]
    else:
        chosen, routes = [], set()  # auto: best-scoring candidates, one per route
        for r in sorted(records.values(), key=lambda r: r["score"], reverse=True):
            if r["route"] not in routes:
                chosen.append(r)
                routes.add(r["route"])
            if len(chosen) == N_DRIVES:
                break
        if len(chosen) < N_DRIVES:
            raise SystemExit(f"Fewer than {N_DRIVES} distinct routes among candidates; set VLE_PICK explicitly.")

    seed = int(os.environ.get("VLE_SEED", "20261227"))
    order_rng = np.random.default_rng(seed + 1)
    chosen = [chosen[i] for i in order_rng.permutation(len(chosen))]  # on-screen order is random
    mirror_idx = set(order_rng.choice(N_DRIVES, size=N_MIRRORS, replace=False).tolist())
    print("[BUILD] On-screen order:", ", ".join(f"Drive {i + 1}={r['cand_id']}" for i, r in enumerate(chosen)), flush=True)

    for d_ in (INPUTS_DIR, TESTS_DIR, SOL_DIR):
        d_.mkdir(parents=True, exist_ok=True)
    # remove outputs of earlier layouts (all regenerable by this script)
    for stale in list(INPUTS_DIR.glob("drive_*.mp4")) + list(INPUTS_DIR.glob("map_*.png")) + [INPUTS_DIR / VIDEO_NAME]:
        if stale.exists():
            stale.unlink()

    import tempfile
    import design_maps

    drive_sources, tracks, mirror_drives = {}, {}, set()
    for i, rec in enumerate(chosen):
        drive_id = f"drive_{i + 1:02d}"
        drive_sources[drive_id] = rec["seg_dir"]
        tracks[drive_id] = normalize_unit_rms(resample_polyline(np.load(CAND_DIR / f"{rec['cand_id']}_enu.npy"), 250))
        if i in mirror_idx:
            mirror_drives.add(drive_id)

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        print(f"[BUILD] Concatenating {N_DRIVES} clips with title cards -> {VIDEO_NAME} ...", flush=True)
        timeline = concat_with_cards([CAND_DIR / f"{r['cand_id']}.mp4" for r in chosen], INPUTS_DIR / VIDEO_NAME, td)
        # 3 true + 3 warps + 2 mirrors; re-drawn until the ideal-track solver metric gives a
        # unique answer with margin (see design_maps.check_uniqueness)
        maps, report = design_maps.design_map_set(tracks, seed, td, mirror_drives=mirror_drives)

    gt_matches = {}
    for m in maps:
        imwrite_u(INPUTS_DIR / f"{m['map_id']}.png", m["img"])
        if m["kind"] == "true":
            gt_matches[m["source"]] = {"map_id": m["map_id"]}
    report["maps"] = {m["map_id"]: {"kind": m["kind"], "source": m["source"], "angle_deg": round(m["angle"], 2)}
                      for m in maps}
    report["segments"] = drive_sources
    report["candidates"] = {f"drive_{i + 1:02d}": r["cand_id"] for i, r in enumerate(chosen)}
    report_path = CAND_DIR / "design_report.json"  # authoring-only, never shipped
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[BUILD] unique map set found on attempt {report['attempt']}; report: {report_path}", flush=True)
    for dname, r in report["per_drive"].items():
        print(f"  {dname}: own={r['own_cost']:.3f} nearest={r['rival_cost']:.3f} {r['nearest_rival']} "
              f"margin={r['margin']:+.3f}", flush=True)

    drives = [f"drive_{i + 1:02d}" for i in range(N_DRIVES)]
    gt_obj = {
        "task_id": "trans-odometry-track-001",
        "source_platform": "huggingface",
        "source_id": REPO_ID,
        "source_license": "MIT",
        "video": VIDEO_NAME,
        "video_fps": FPS,
        "timeline": dict(zip(drives, timeline)),
        "segments": drive_sources,
        "matches": {d_: gt_matches[d_] for d_ in drives},
    }
    (TESTS_DIR / "gt.json").write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")

    ans_json = json.dumps({"matches": gt_obj["matches"]}, indent=2)
    solve_sh = ("#!/usr/bin/env bash\nset -euo pipefail\n"
                'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\nmkdir -p "$workspace"\n'
                f"cat > \"$workspace/answer.json\" <<'EOF'\n{ans_json}\nEOF\n")
    (SOL_DIR / "solve.sh").write_text(solve_sh, encoding="utf-8", newline="\n")
    print(f"DONE stage 2: {VIDEO_NAME} ({N_DRIVES} segments) + {len(maps)} maps + tests/gt.json ready in:", INPUTS_DIR)


def main():
    RAW_ROOT.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "candidates"
    if mode == "candidates":
        stage_candidates()
    elif mode == "build":
        stage_build()
    else:
        raise SystemExit(f"Unknown mode {mode!r}; use 'candidates' (default) or 'build'.")


if __name__ == "__main__":
    main()
