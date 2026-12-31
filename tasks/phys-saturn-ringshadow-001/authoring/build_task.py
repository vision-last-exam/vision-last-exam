#!/usr/bin/env python3
"""Deterministic asset and ground-truth builder for phys-saturn-ringshadow-001.

Fetches (or loads from a local cache) 12 pre-registered NASA/JPL Cassini ISS
Wide Angle Camera (ISSWA) CB2 (750 nm) CISSCAL 4.0beta calibrated I/F captures
from the NASA PDS Ring-Moon Systems Node (OPUS), verifies exact SHA-256 digests
and zero missing scanlines, applies one uniform monotonic asinh radiometric
transform on the native 1024x1024 pixel grid (zero geometric resampling), strips
all non-pixel metadata, and writes:
  - environment/assets/obs_01.png .. obs_12.png
  - tests/gt.json
  - solution/solve.sh
  - authoring/provenance.json
  - authoring/key_frames_sheet.jpg
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw

SHUFFLE_SEED = 21
ASINH_K = 8.0
ASINH_DENOM = math.asinh(ASINH_K * 1.15)

# Pre-registered 12-bin Cassini ISS WAC CB2 cohort (ephemeris-only selection across
# 12 seasonal |B_sun| bins from 1.17 deg to 25.90 deg, min consecutive gap 1.53 deg,
# balancing |B_obs|, lit/unlit ring faces, range, phase, and N/S seasonal hemisphere).
COHORT_SPECS: list[dict[str, Any]] = [
    {
        "bin": "B01",
        "opusid": "co-iss-w1635263225",
        "time_utc": "2009-10-26T15:04:10.137",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 1.173,
        "abs_B_sun_deg": 1.173,
        "B_obs_deg": 0.405,
        "abs_B_obs_deg": 0.405,
        "lit_face": True,
        "phase_deg": 118.565,
        "dist_km": 2388864.016,
        "subsolar_lon_deg": 226.877,
        "subobs_lon_deg": 345.458,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2058/data/1635193044_1635278277/W1635263225_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2058/data/1635193044_1635278277/W1635263225_1_CALIB.LBL",
        "calib_img_sha256": "9aafa37c7f4fc3567418e2709ea5d9917a3260a33ce43c936e04d4df18459d7f",
    },
    {
        "bin": "B02",
        "opusid": "co-iss-w1657397354",
        "time_utc": "2010-07-09T19:23:40.961",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.38,
        "B_sun_deg": 5.03,
        "abs_B_sun_deg": 5.03,
        "B_obs_deg": -1.387,
        "abs_B_obs_deg": 1.387,
        "lit_face": False,
        "phase_deg": 80.45,
        "dist_km": 2085125.953,
        "subsolar_lon_deg": 234.612,
        "subobs_lon_deg": 314.899,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2064/data/1657039998_1657409343/W1657397354_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2064/data/1657039998_1657409343/W1657397354_1_CALIB.LBL",
        "calib_img_sha256": "ac6085056c54fb85d2e1a6ace1973b259cfba2199a87d98faf93dd101e1d9364",
    },
    {
        "bin": "B03",
        "opusid": "co-iss-w1666420436",
        "time_utc": "2010-10-22T05:47:18.288",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 6.562,
        "abs_B_sun_deg": 6.562,
        "B_obs_deg": -1.233,
        "abs_B_obs_deg": 1.233,
        "lit_face": False,
        "phase_deg": 82.281,
        "dist_km": 2344550.207,
        "subsolar_lon_deg": 237.752,
        "subobs_lon_deg": 319.837,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2066/data/1666112976_1666492783/W1666420436_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2066/data/1666112976_1666492783/W1666420436_1_CALIB.LBL",
        "calib_img_sha256": "495b182e9e6fe93f1a614626c5b2d2dddc0e20ec4e98d676889bc5bcf9bd0e34",
    },
    {
        "bin": "B04",
        "opusid": "co-iss-w1582766090",
        "time_utc": "2008-02-27T00:38:07.476",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.32,
        "B_sun_deg": -8.179,
        "abs_B_sun_deg": 8.179,
        "B_obs_deg": 29.186,
        "abs_B_obs_deg": 29.186,
        "lit_face": False,
        "phase_deg": 38.675,
        "dist_km": 1583643.473,
        "subsolar_lon_deg": 207.966,
        "subobs_lon_deg": 218.331,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2042/data/1582748392_1582814862/W1582766090_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2042/data/1582748392_1582814862/W1582766090_1_CALIB.LBL",
        "calib_img_sha256": "bb1b8cfe611c213bb95741c68cab4a0468c31fdd5a62e5c4e8893317db2cd1a5",
    },
    {
        "bin": "B05",
        "opusid": "co-iss-w1686500283",
        "time_utc": "2011-06-11T15:29:17.494",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 9.861,
        "abs_B_sun_deg": 9.861,
        "B_obs_deg": 0.372,
        "abs_B_obs_deg": 0.372,
        "lit_face": True,
        "phase_deg": 83.294,
        "dist_km": 2927321.066,
        "subsolar_lon_deg": 244.738,
        "subobs_lon_deg": 327.996,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2068/data/1686496870_1686939958/W1686500283_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2068/data/1686496870_1686939958/W1686500283_1_CALIB.LBL",
        "calib_img_sha256": "14d85ad0d68fca828c3d174a5f660ebc8d55c358632aca7d76eb8a711f9b9df5",
    },
    {
        "bin": "B06",
        "opusid": "co-iss-w1558680187",
        "time_utc": "2007-05-24T06:09:05.960",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.32,
        "B_sun_deg": -12.334,
        "abs_B_sun_deg": 12.334,
        "B_obs_deg": 23.718,
        "abs_B_obs_deg": 23.718,
        "lit_face": False,
        "phase_deg": 84.987,
        "dist_km": 1541154.641,
        "subsolar_lon_deg": 198.814,
        "subobs_lon_deg": 277.643,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2032/data/1558609206_1558684547/W1558680187_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2032/data/1558609206_1558684547/W1558680187_1_CALIB.LBL",
        "calib_img_sha256": "252271078ffea56c6e4f846c9d3a5b2a55bcf8fad8d4def45d7c2a4685b9a094",
    },
    {
        "bin": "B07",
        "opusid": "co-iss-w1718247624",
        "time_utc": "2012-06-13T02:08:17.467",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 14.673,
        "abs_B_sun_deg": 14.673,
        "B_obs_deg": -12.062,
        "abs_B_obs_deg": 12.062,
        "lit_face": False,
        "phase_deg": 65.125,
        "dist_km": 2672359.99,
        "subsolar_lon_deg": 255.874,
        "subobs_lon_deg": 315.836,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2075/data/1718119446_1718562614/W1718247624_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2075/data/1718119446_1718562614/W1718247624_1_CALIB.LBL",
        "calib_img_sha256": "a4800442e1d0199b9f51a9d9298c50836c391e02c4913e7f8b35053df2e3ce09",
    },
    {
        "bin": "B08",
        "opusid": "co-iss-w1738909717",
        "time_utc": "2013-02-07T05:34:18.222",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 17.476,
        "abs_B_sun_deg": 17.476,
        "B_obs_deg": -30.08,
        "abs_B_obs_deg": 30.08,
        "lit_face": False,
        "phase_deg": 63.321,
        "dist_km": 1705178.712,
        "subsolar_lon_deg": 263.238,
        "subobs_lon_deg": 306.661,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2080/data/1738795367_1739142326/W1738909717_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2080/data/1738795367_1739142326/W1738909717_1_CALIB.LBL",
        "calib_img_sha256": "43c3d0e514120aebcd89b44f41d882747a39f8eab917fc7d332182a0be657582",
    },
    {
        "bin": "B09",
        "opusid": "co-iss-w1506936992",
        "time_utc": "2005-10-02T09:08:01.363",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.32,
        "B_sun_deg": -20.195,
        "abs_B_sun_deg": 20.195,
        "B_obs_deg": -0.285,
        "abs_B_obs_deg": 0.285,
        "lit_face": True,
        "phase_deg": 75.202,
        "dist_km": 2476882.146,
        "subsolar_lon_deg": 177.63,
        "subobs_lon_deg": 103.315,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2016/data/1506935689_1507005815/W1506936992_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2016/data/1506935689_1507005815/W1506936992_1_CALIB.LBL",
        "calib_img_sha256": "0b713c7d9250922cc1a1b2d67852e7fcc113870934d32c426ca7c346c3e774e1",
    },
    {
        "bin": "B10",
        "opusid": "co-iss-w1777937264",
        "time_utc": "2014-05-04T22:29:17.267",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 21.9,
        "abs_B_sun_deg": 21.9,
        "B_obs_deg": 37.379,
        "abs_B_obs_deg": 37.379,
        "lit_face": True,
        "phase_deg": 54.983,
        "dist_km": 3015136.92,
        "subsolar_lon_deg": 277.501,
        "subobs_lon_deg": 215.609,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2090/data/1777844499_1778455247/W1777937264_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2090/data/1777844499_1778455247/W1777937264_1_CALIB.LBL",
        "calib_img_sha256": "e9c802c36076a40017fcac335f18083dd5c9defeb6e5bbac707c8074e8269446",
    },
    {
        "bin": "B11",
        "opusid": "co-iss-w1476813509",
        "time_utc": "2004-10-18T17:33:12.125",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.46,
        "B_sun_deg": -23.634,
        "abs_B_sun_deg": 23.634,
        "B_obs_deg": -12.315,
        "abs_B_obs_deg": 12.315,
        "lit_face": True,
        "phase_deg": 60.912,
        "dist_km": 3930011.145,
        "subsolar_lon_deg": 164.219,
        "subobs_lon_deg": 100.813,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2007/data/1476812663_1476831449/W1476813509_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2007/data/1476812663_1476831449/W1476813509_1_CALIB.LBL",
        "calib_img_sha256": "a4f5462917c2ae0162eeccb519ce2d6a1d545f5048a2a1a9e9869c3c920200c0",
    },
    {
        "bin": "B12",
        "opusid": "co-iss-w1834783428",
        "time_utc": "2016-02-21T20:59:17.722",
        "target": "Saturn",
        "filter": "CB2",
        "exposure_s": 0.26,
        "B_sun_deg": 25.898,
        "abs_B_sun_deg": 25.898,
        "B_obs_deg": 12.291,
        "abs_B_obs_deg": 12.291,
        "lit_face": True,
        "phase_deg": 102.73,
        "dist_km": 2464648.925,
        "subsolar_lon_deg": 299.125,
        "subobs_lon_deg": 188.239,
        "calib_img_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2102/data/1834721075_1834874911/W1834783428_1_CALIB.IMG",
        "calib_lbl_url": "https://opus.pds-rings.seti.org/holdings/calibrated/COISS_2xxx/COISS_2102/data/1834721075_1834874911/W1834783428_1_CALIB.LBL",
        "calib_img_sha256": "808982b0bf721f48068e4c6322436afa50b8ea2f3e044777f076ae4e42e940d7",
    },
]


def _fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "VLE-Task-Builder/1.0"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read()


def _parse_pds3_calib_img(lbl_text: str, img_bytes: bytes) -> tuple[np.ndarray, int]:
    m_rec = re.search(r"(?m)^\s*RECORD_BYTES\s*=\s*(\d+)", lbl_text)
    m_ptr = re.search(r"\^IMAGE\s*=\s*\([^,]+,\s*(\d+)\)", lbl_text)
    m_blk = re.search(r"OBJECT\s*=\s*IMAGE\b(.*?)END_OBJECT\s*=\s*IMAGE\b", lbl_text, re.S)
    m_ml = re.search(r"(?m)^\s*MISSING_LINES\s*=\s*(\d+)", lbl_text)
    if m_rec is None or m_ptr is None or m_blk is None or m_ml is None:
        raise ValueError("Malformed PDS3 calibrated label")
    blk = m_blk.group(1)
    m_lines = re.search(r"\bLINES\s*=\s*(\d+)", blk)
    m_samp = re.search(r"\bLINE_SAMPLES\s*=\s*(\d+)", blk)
    m_stype = re.search(r"\bSAMPLE_TYPE\s*=\s*(\S+)", blk)
    if m_lines is None or m_samp is None or m_stype is None:
        raise ValueError("Missing IMAGE dimensions in PDS3 label")
    rec_bytes = int(m_rec.group(1))
    img_ptr = int(m_ptr.group(1))
    lines = int(m_lines.group(1))
    samples = int(m_samp.group(1))
    stype = m_stype.group(1)
    dtype = "<f4" if "PC" in stype else ">f4"
    offset = rec_bytes * (img_ptr - 1)
    arr = np.frombuffer(img_bytes, dtype=dtype, offset=offset, count=lines * samples).reshape(lines, samples).copy()
    arr = np.clip(np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0), 0.0, None)
    return arr, int(m_ml.group(1))


def _uniform_radiometric_to_u8(arr: np.ndarray) -> tuple[np.ndarray, float]:
    pos = arr[arr > 0.005]
    scale = float(np.percentile(pos, 99.0)) if pos.size > 500 else float(np.percentile(arr, 99.5) + 1e-6)
    x = np.clip(arr / max(scale, 1e-6), 0.0, 1.5)
    y = np.arcsinh(ASINH_K * x) / ASINH_DENOM
    return np.rint(np.clip(y, 0.0, 1.0) * 255.0).astype(np.uint8), round(scale, 6)


def _strip_png_metadata(png_path: Path) -> None:
    try:
        subprocess.run(
            ["exiftool", "-overwrite_original", "-all=", str(png_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        pass


def build_task(task_dir: Path, cache_dir: Path, verify_sha: bool = True) -> None:
    assets_dir = task_dir / "environment" / "assets"
    tests_dir = task_dir / "tests"
    sol_dir = task_dir / "solution"
    auth_dir = task_dir / "authoring"
    for d in (assets_dir, tests_dir, sol_dir, auth_dir, cache_dir):
        d.mkdir(parents=True, exist_ok=True)

    # Sort cohort strictly by ascending |B_sun|
    sorted_specs = sorted(COHORT_SPECS, key=lambda item: float(item["abs_B_sun_deg"]))
    rng = np.random.default_rng(SHUFFLE_SEED)
    perm = rng.permutation(len(sorted_specs))  # perm[obs_idx] = rank_idx

    rank_to_obs: dict[int, str] = {}
    obs_to_rank: dict[str, int] = {}
    for obs_idx, rank_idx in enumerate(perm.tolist()):
        obs_name = f"obs_{obs_idx + 1:02d}"
        rank_to_obs[int(rank_idx)] = obs_name
        obs_to_rank[obs_name] = int(rank_idx)

    ordered_ids = [rank_to_obs[rank_idx] for rank_idx in range(len(sorted_specs))]

    # Remove existing PNGs and write strictly in obs_01..obs_12 lexicographic order with
    # uniform UTC mtime (2025-01-01T00:00:00Z) so neither st_mtime nor st_ino leaks GT order.
    for old_png in assets_dir.glob("obs_*.png"):
        old_png.unlink()

    fixed_ts = 1735689600  # 2025-01-01T00:00:00Z
    items_by_rank: dict[int, dict[str, Any]] = {}
    tiles_by_rank: dict[int, tuple[dict[str, Any], np.ndarray]] = {}

    for obs_idx in range(len(sorted_specs)):
        obs_id = f"obs_{obs_idx + 1:02d}"
        rank_idx = obs_to_rank[obs_id]
        spec = sorted_specs[rank_idx]
        oid = str(spec["opusid"])
        lbl_path = cache_dir / f"{oid}.LBL"
        img_path = cache_dir / f"{oid}.IMG"
        if not lbl_path.is_file():
            lbl_path.write_bytes(_fetch_bytes(str(spec["calib_lbl_url"])))
        if not img_path.is_file():
            img_path.write_bytes(_fetch_bytes(str(spec["calib_img_url"])))

        lbl_text = lbl_path.read_text(encoding="utf-8", errors="replace")
        img_bytes = img_path.read_bytes()
        digest = hashlib.sha256(img_bytes).hexdigest()
        expected_sha = str(spec.get("calib_img_sha256", ""))
        if verify_sha and expected_sha and digest != expected_sha:
            raise ValueError(f"SHA-256 mismatch for {oid}: expected {expected_sha}, got {digest}")

        arr, missing_lines = _parse_pds3_calib_img(lbl_text, img_bytes)
        if missing_lines != 0 or arr.shape != (1024, 1024):
            raise ValueError(f"Invalid frame geometry/integrity for {oid}: shape={arr.shape}, missing={missing_lines}")

        u8, iof_scale = _uniform_radiometric_to_u8(arr)
        out_png = assets_dir / f"{obs_id}.png"
        Image.fromarray(u8, mode="L").save(out_png, format="PNG", optimize=True)
        _strip_png_metadata(out_png)
        os.utime(out_png, (fixed_ts, fixed_ts))
        png_sha = hashlib.sha256(out_png.read_bytes()).hexdigest()

        item = dict(spec)
        item["obs_id"] = obs_id
        item["true_rank_1based"] = rank_idx + 1
        item["missing_lines"] = missing_lines
        item["calib_img_sha256"] = digest
        item["iof_p99_scale"] = iof_scale
        item["asset_png_sha256"] = png_sha
        item["asset_png_bytes"] = out_png.stat().st_size
        items_by_rank[rank_idx] = item
        tiles_by_rank[rank_idx] = (item, u8)

    provenance_items = [items_by_rank[r] for r in range(len(sorted_specs))]
    sheet_tiles = [tiles_by_rank[r] for r in range(len(sorted_specs))]

    # Write tests/gt.json
    gt_payload = {"ordered_ids": ordered_ids}
    (tests_dir / "gt.json").write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    # Write solution/solve.sh (LF endings, executable)
    answer_json = json.dumps(gt_payload, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n\n"
        'WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$WORKSPACE_DIR"\n\n'
        "cat <<'EOF' > \"$WORKSPACE_DIR/answer.json\"\n"
        f"{answer_json}\n"
        "EOF\n"
    )
    solve_path = sol_dir / "solve.sh"
    solve_path.write_bytes(solve_sh.encode("utf-8"))
    solve_path.chmod(0o755)

    # Write authoring/provenance.json
    prov = {
        "task_id": "phys-saturn-ringshadow-001",
        "source_platform": "NASA Planetary Data System (PDS) Ring-Moon Systems Node (OPUS)",
        "source_archive_url": "https://opus.pds-rings.seti.org/",
        "dataset_id": "CO-S-ISSNA/ISSWA-2-EDR-V1.0 (CISSCAL 4.0beta calibrated I/F)",
        "license": "Public Domain (US Government Work, NASA / JPL-Caltech / Space Science Institute)",
        "license_url": "https://www.nasa.gov/nasa-brand-center/images-and-media/",
        "selection_protocol": (
            "Pre-registered 12-bin ephemeris-only cohort selection over full-frame (1024x1024) "
            "Cassini ISS WAC CB2 (750 nm) zero-missing-line Saturn captures spanning |B_sun| in "
            "[1.17, 25.90] deg (min adjacent spacing 1.53 deg), balancing viewing inclination |B_obs|, "
            "lit/unlit ring faces, range, phase, and northern/southern hemisphere without solver-score filtering."
        ),
        "radiometric_transform": "uniform monotonic asinh(8.0 * clip(I/F / p99_bright, 0, 1.5)) / asinh(9.2) -> uint8, native 1:1 sensor grid (zero geometric resampling)",
        "shuffle_seed": SHUFFLE_SEED,
        "ordered_ids": ordered_ids,
        "observations_by_rank": provenance_items,
    }
    (auth_dir / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    # Render authoring/key_frames_sheet.jpg (compact visual audit sheet in ascending |B_sun| order)
    sheet = Image.new("RGB", (4 * 320, 3 * 348), (15, 15, 15))
    draw = ImageDraw.Draw(sheet)
    for idx, (item, u8) in enumerate(sheet_tiles):
        gx, gy = idx % 4, idx // 4
        tile = Image.fromarray(u8, mode="L").convert("RGB").resize((320, 320), Image.Resampling.LANCZOS)
        sheet.paste(tile, (gx * 320, gy * 348))
        lbl = (
            f"#{idx + 1:02d} {item['obs_id']} |Bs|={item['abs_B_sun_deg']:.2f} "
            f"Bo={item['B_obs_deg']:+.1f} D={item['dist_km'] / 1e6:.2f}M {'L' if item['lit_face'] else 'U'}"
        )
        draw.text((gx * 320 + 6, gy * 348 + 325), lbl, fill=(255, 240, 100))
    sheet.save(auth_dir / "key_frames_sheet.jpg", format="JPEG", quality=88)

    total_bytes = sum(int(x["asset_png_bytes"]) for x in provenance_items)
    print(f"Built 12 assets ({total_bytes / 1024 / 1024:.2f} MiB) | ordered_ids={ordered_ids}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build phys-saturn-ringshadow-001 assets and GT.")
    parser.add_argument("--task-dir", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path(tempfile.gettempdir()) / "vle_saturn_cb2_cache",
    )
    parser.add_argument("--skip-sha", action="store_true")
    args = parser.parse_args()
    build_task(args.task_dir, args.cache_dir, verify_sha=not args.skip_sha)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
