#!/usr/bin/env python3
"""Reproducible asset & NASA JPL Horizons ground-truth builder for `phys-sungrazer-comets-001`.

Reads downloaded NASA/ESA Helioviewer LASCO C3 JP2 frames (with embedded FITS WCS XML headers)
from `work/soho-peek/hv_pool/`, encodes 12 silent 768x768 H.264 CRF-21 clips into
`environment/assets/clip_01.mp4 .. clip_12.mp4`, and writes `tests/ground_truth.json`
purely from independent NASA JPL Horizons spacecraft-centric ephemerides (CENTER='500@-21').
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import subprocess
import tempfile
import urllib.parse
from pathlib import Path

import cv2
import imageio_ffmpeg

TASK_ROOT = Path(__file__).resolve().parents[1]
POOL_ROOT = Path(__file__).resolve().parents[4] / "work" / "soho-peek" / "hv_pool"
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
GT_PATH = TASK_ROOT / "tests" / "ground_truth.json"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
OUT_SZ = 768
SCALE = OUT_SZ / 1024.0
FPS = 8
CRF = 21
POS_TOL_PX = 15.0

# 12 real NASA/ESA SOHO LASCO C3 sequences (2004-2024):
# - 9 isolated single-comet sequences (0 other cataloged comets within +-2d, 0 planets in FOV)
# - 3 zero-comet negative sequences (0 cataloged comets within +-5d, 0 planets in FOV)
# - Exact 50/50 split of SOHO 0-deg and 180-deg spacecraft roll orientations
LINEUP = [
    ("clip_01", "2015_D1",    ["DES=C/2015 D1"],    0, None, "C/2015 D1 (SOHO)"),
    ("clip_02", "NEG_120307", [],                   0, None, "None (2012-03-07 X5.4 CME & SEP storm)"),
    ("clip_03", "2012_E2",    ["DES=C/2012 E2"],    0, None, "C/2012 E2 (SWAN)"),
    ("clip_04", "2004_A2",    ["DES=C/2004 A2"],    0, None, "C/2004 A2 (SOHO)"),
    ("clip_05", "2011_N3",    ["DES=C/2011 N3"],    0, None, "C/2011 N3 (SOHO)"),
    ("clip_06", "2004_V12",   ["DES=C/2004 V12"],   0, None, "C/2004 V12 (SOHO)"),
    ("clip_07", "NEG_140225", [],                   0, None, "None (2014-02-25 X4.9 halo CME)"),
    ("clip_08", "96P_2023",   ["DES=1000061; CAP"], 0, None, "96P/Machholz 1 (2023 apparition)"),
    ("clip_09", "2004_Y12",   ["DES=C/2004 Y12"],   0, None, "C/2004 Y12 (SOHO)"),
    ("clip_10", "2024_S1",    ["DES=C/2024 S1"],    1, None, "C/2024 S1 (ATLAS)"),
    ("clip_11", "NEG_190506", [],                   0, None, "None (2019-05-06 quiet/streamer field)"),
    ("clip_12", "96P_2012",   ["DES=1000061; CAP"], 0, None, "96P/Machholz 1 (2012 apparition)"),
]


def load_hv_dir(d: Path, s0: int = 0, s1: int | None = None):
    fs = sorted(glob.glob(str(d / "*.jp2")))
    items, seen = [], set()
    for p in fs:
        raw = Path(p).read_bytes()
        a, b = raw.find(b"<fits>"), raw.find(b"</fits>")
        if a < 0 or b < 0:
            continue
        xml = raw[a : b + 7].decode("utf-8", errors="replace")

        def tg(k: str):
            m = re.search(rf"<{k}>([^<]*)</{k}>", xml)
            return m.group(1).strip() if m else None

        fn = tg("FILENAME")
        if not fn or fn in seen:
            continue
        seen.add(fn)
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if im is None or im.shape[:2] != (1024, 1024):
            continue
        if im.ndim == 3:
            im = im[:, :, 0]
        hdr = {k: tg(k) for k in ["FILENAME", "DATE_OBS", "TIME_OBS", "CRPIX1", "CRPIX2", "CDELT1", "CDELT2", "CROTA1"]}
        if not hdr["DATE_OBS"] or not hdr["CRPIX1"]:
            continue
        tstr = f"{hdr['DATE_OBS'].replace('/', '-')} {hdr['TIME_OBS'].split('.')[0]}"
        items.append((tstr, hdr, im))
    items.sort(key=lambda x: x[0])
    return items[s0:s1]


def query_horizons(cmd: str, tlist: list[str], quantities: str) -> list[list[str]]:
    rows = []
    for k in range(0, len(tlist), 24):
        params = {
            "format": "text",
            "COMMAND": f"'{cmd}'",
            "OBJ_DATA": "'NO'",
            "MAKE_EPHEM": "'YES'",
            "EPHEM_TYPE": "'OBSERVER'",
            "CENTER": "'500@-21'",
            "TLIST": " ".join(f"'{t}'" for t in tlist[k : k + 24]),
            "QUANTITIES": f"'{quantities}'",
            "ANG_FORMAT": "'DEG'",
            "CSV_FORMAT": "'YES'",
        }
        url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(params)
        txt = subprocess.check_output(["curl", "-4", "-sS", "--retry", "3", "--max-time", "30", url], text=True)
        m = re.search(r"\$\$SOE\s*(.*?)\s*\$\$EOE", txt, re.S)
        if not m:
            raise RuntimeError(f"Horizons error for {cmd}: {txt[:300]}")
        rows.extend([[x.strip() for x in line.split(",")] for line in m.group(1).strip().splitlines()])
    return rows


def project_horizons_gt(items, cmds: list[str]) -> list[dict]:
    if not cmds:
        return []
    tlist = [it[0] for it in items]
    sun_rows = query_horizons("10", tlist, "1,17")
    T = len(items)
    tracks = []
    for cmd in cmds:
        c_rows = query_horizons(cmd, tlist, "1,20")
        pts = []
        for i, (sr, cr) in enumerate(zip(sun_rows, c_rows)):
            rs, ds = math.radians(float(sr[3])), math.radians(float(sr[4]))
            npa = math.radians(float(sr[5]))
            rc, dc = math.radians(float(cr[3])), math.radians(float(cr[4]))
            cc = math.sin(ds) * math.sin(dc) + math.cos(ds) * math.cos(dc) * math.cos(rc - rs)
            xi = (math.cos(dc) * math.sin(rc - rs)) / cc
            eta = (math.cos(ds) * math.sin(dc) - math.sin(ds) * math.cos(dc) * math.cos(rc - rs)) / cc
            Tx = (-math.cos(npa) * xi + math.sin(npa) * eta) * 206264.806247
            Ty = (math.sin(npa) * xi + math.cos(npa) * eta) * 206264.806247
            h = items[i][1]
            cx = ((float(h["CRPIX1"]) - 1.0) + Tx / float(h["CDELT1"])) * SCALE
            cy = (1023.0 - ((float(h["CRPIX2"]) - 1.0) + Ty / float(h["CDELT2"]))) * SCALE
            pts.append([round(cx, 2), round(cy, 2)])
        tracks.append({"start": pts[0], "mid": pts[T // 2], "end": pts[T - 1]})
    return tracks


def main() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old in ASSETS_DIR.glob("*.mp4"):
        old.unlink()

    clips_gt: dict[str, list[dict]] = {}
    provenance: list[dict] = []
    total_frames = 0
    total_bytes = 0

    with tempfile.TemporaryDirectory() as td:
        for cid, tag, cmds, s0, s1, label in LINEUP:
            items = load_hv_dir(POOL_ROOT / tag, s0, s1)
            assert len(items) >= 18, f"{cid} ({tag}): expected >=18 frames, got {len(items)}"
            fdir = Path(td) / cid
            fdir.mkdir()
            for i, (_, _, im) in enumerate(items):
                im7 = cv2.resize(im, (OUT_SZ, OUT_SZ), interpolation=cv2.INTER_AREA)
                cv2.imwrite(str(fdir / f"f_{i:02d}.png"), im7)

            mp4 = ASSETS_DIR / f"{cid}.mp4"
            subprocess.run(
                [
                    FFMPEG, "-y",
                    "-framerate", str(FPS),
                    "-i", str(fdir / "f_%02d.png"),
                    "-c:v", "libx264",
                    "-crf", str(CRF),
                    "-pix_fmt", "yuv420p",
                    "-an",
                    "-movflags", "+faststart",
                    str(mp4),
                ],
                check=True,
                capture_output=True,
            )
            sz = mp4.stat().st_size
            total_bytes += sz
            total_frames += len(items)
            tracks = project_horizons_gt(items, cmds)
            clips_gt[cid] = tracks
            provenance.append(
                {
                    "clip_id": cid,
                    "event_label": label,
                    "n_frames": len(items),
                    "utc_start": items[0][0],
                    "utc_end": items[-1][0],
                    "crota1_deg": float(items[0][1]["CROTA1"]),
                    "size_kib": round(sz / 1024.0, 1),
                    "comet_count": len(tracks),
                }
            )
            print(
                f"{cid} ({label:38s}): N={len(items):2d} {sz/1024:6.1f} KiB | "
                f"GT={len(tracks)} | CROTA1={float(items[0][1]['CROTA1']):+7.2f}",
                flush=True,
            )

    gt_doc = {
        "task": "phys-sungrazer-comets-001",
        "width": OUT_SZ,
        "height": OUT_SZ,
        "fps": float(FPS),
        "pos_tol_px": POS_TOL_PX,
        "ground_truth_source": "NASA JPL Horizons spacecraft-centric ephemeris (CENTER=500@-21) projected via embedded SOHO LASCO C3 FITS WCS headers",
        "clips": clips_gt,
    }
    GT_PATH.parent.mkdir(parents=True, exist_ok=True)
    GT_PATH.write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")

    prov_path = TASK_ROOT / "authoring" / "provenance_manifest.json"
    prov_path.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(
        f"\nBuilt 12 clips ({total_frames} frames, {total_frames/FPS:.1f}s, {total_bytes/1048576:.2f} MiB) "
        f"-> {ASSETS_DIR} & {GT_PATH}"
    )


if __name__ == "__main__":
    main()
