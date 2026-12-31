#!/usr/bin/env python3
"""Reproducible builder for forensics-paleography-scribes-001 (v4 — Unlabeled Multi-Folio Archival Scribe Partitioning).

Constructs 72 anonymous, shuffled, line-pitch-normalized (48 px) 512x512 1-bit
black-on-white historical Latin manuscript body-text folios drawn from 36 visually
audited monolingual-Latin Renaissance humanist scribes in ICDAR2017 Historical-WI
(zenodo:1324999, CC-BY-SA-4.0, Basel University Library).

Design (v4 — addressing cross-excerpt coupling beyond 1-to-1 bijection):
  - ZERO labeled reference exemplars; ALL 72 folios (folios/folio_01.png .. folio_72.png)
    are completely anonymous.
  - UNKNOWN scribe count K and VARIABLE multiplicity per scribe (12 scribes x 3 folios
    + 12 scribes x 2 folios + 12 singleton scribes x 1 folio = 72 folios, K = 36 hidden
    equivalence classes; neither K nor the multiplicity distribution is disclosed).
  - Strictly objective & non-solver-based selection: 36 visually audited monolingual-Latin,
    signature-free, collision-free scribes (excluding the split Amerbach letterbook
    cluster W1812..W1841 and replacing W1033 whose page 2 switches script family with
    pure-Latin W171), partitioned objectively via fixed seed SEED = 20261231 with zero
    solver-based cherry-picking or reverse-filtering.
"""
from __future__ import annotations

import hashlib
import json
import random
import shutil
import stat
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = REPO_ROOT / "work" / "historical-wi" / "icdar2017-training-binary"
TASK_DIR = Path(__file__).resolve().parents[1]
TARGET_PITCH = 48.0
OUT_SZ = 512
SEED = 20261231

# 36 visually audited, monolingual-Latin, signature-free, zero-collision 3-page scribes
# (W171 replaces W1033 after full 108-page 3-folio visual audit showed W1033 p2 switched
# from Gothic chancery to humanist Latin; Amerbach letterbook cluster W1812..W1841 excluded.)
CURATED_LATIN_WIDS = [
    "100", "1000", "1030", "171", "1057", "1081", "1114", "1155",
    "1192", "1224", "1278", "1320", "1469", "1476", "1552", "1604",
    "1647", "1674", "1740", "1744", "1796", "1803", "1959",
    "196", "201", "2103", "2459", "249", "2539", "2577", "2904",
    "2934", "2986", "3020", "3050", "3089",
]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def extract_body_crop(p: Path) -> tuple[np.ndarray, int, float, float]:
    im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    assert im is not None, f"Failed to read {p}"
    H, W = im.shape
    ys, xs = np.where(im > 128)  # source uses white ink on black background
    y_lo, y_hi = int(np.percentile(ys, 12)), int(np.percentile(ys, 72))
    x_lo, x_hi = int(np.percentile(xs, 8)), int(np.percentile(xs, 92))
    cy = int(0.60 * y_lo + 0.40 * y_hi)
    cx = (x_lo + x_hi) // 2
    bw = 255 - im  # black ink (0) on white background (255)

    w0 = min(700, H, W)
    ry0 = max(0, min(H - w0, cy - w0 // 2))
    rx0 = max(0, min(W - w0, cx - w0 // 2))
    roi = (bw[ry0 : ry0 + w0, rx0 : rx0 + w0] < 128).astype(np.float32)
    prof = roi.mean(axis=1)
    prof -= prof.mean()
    ac = np.correlate(prof, prof, mode="full")[len(prof) - 1 :]
    ac_n = ac / (ac[0] + 1e-12)
    lag = 22 + int(np.argmax(ac_n[22:95]))
    peak_r = float(ac_n[lag])

    scale = TARGET_PITCH / float(lag)
    need = int(np.ceil(OUT_SZ / scale))
    y0 = max(0, min(H - need, cy - need // 2))
    x0 = max(0, min(W - need, cx - need // 2))
    patch = bw[y0 : y0 + need, x0 : x0 + need]
    res = cv2.resize(patch, (OUT_SZ, OUT_SZ), interpolation=cv2.INTER_AREA)
    res_bin = ((res > 140) * 255).astype(np.uint8)
    ink_f = float((res_bin < 128).mean())
    return res_bin, lag, round(peak_r, 3), round(ink_f, 4)


def main() -> None:
    assert SRC_DIR.is_dir(), f"Source directory not found: {SRC_DIR}"
    by_w: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(SRC_DIR.glob("*.png")):
        by_w[p.name.split("-", 1)[0]].append(p)

    env_assets = TASK_DIR / "environment" / "assets"
    folios_dir = env_assets / "folios"
    if env_assets.exists():
        shutil.rmtree(env_assets)
    folios_dir.mkdir(parents=True)
    (TASK_DIR / "tests").mkdir(parents=True, exist_ok=True)
    (TASK_DIR / "solution").mkdir(parents=True, exist_ok=True)
    (TASK_DIR / "authoring").mkdir(parents=True, exist_ok=True)

    assert len(CURATED_LATIN_WIDS) == 36 and len(set(CURATED_LATIN_WIDS)) == 36
    rng = np.random.default_rng(SEED)
    order_w = list(CURATED_LATIN_WIDS)
    rng.shuffle(order_w)

    triplets = order_w[:12]
    pairs = order_w[12:24]
    singles = order_w[24:36]

    raw_folios: list[dict] = []
    for wid in triplets:
        ps = by_w[wid]
        assert len(ps) >= 3, f"Writer {wid} missing 3 pages"
        for pi in (0, 1, 2):
            img, lag, peak_r, ink_f = extract_body_crop(ps[pi])
            raw_folios.append({
                "wid": wid, "multiplicity": 3, "page_index": pi,
                "source": ps[pi].name, "img": img, "lag": lag, "peak_r": peak_r, "ink_f": ink_f,
            })
    for wid in pairs:
        ps = by_w[wid]
        assert len(ps) >= 3, f"Writer {wid} missing 3 pages"
        for pi in (0, 2):
            img, lag, peak_r, ink_f = extract_body_crop(ps[pi])
            raw_folios.append({
                "wid": wid, "multiplicity": 2, "page_index": pi,
                "source": ps[pi].name, "img": img, "lag": lag, "peak_r": peak_r, "ink_f": ink_f,
            })
    for wid in singles:
        ps = by_w[wid]
        img, lag, peak_r, ink_f = extract_body_crop(ps[0])
        raw_folios.append({
            "wid": wid, "multiplicity": 1, "page_index": 0,
            "source": ps[0].name, "img": img, "lag": lag, "peak_r": peak_r, "ink_f": ink_f,
        })

    assert len(raw_folios) == 72

    # Independently shuffle all 72 anonymous folios
    shuf_rng = random.Random(SEED + 1)
    shuf_rng.shuffle(raw_folios)

    manifest_folios = []
    groups_by_wid: dict[str, list[str]] = defaultdict(list)
    prov_items = []

    for idx, rec in enumerate(raw_folios, start=1):
        fid = f"folio_{idx:02d}"
        out_p = folios_dir / f"{fid}.png"
        cv2.imwrite(str(out_p), rec["img"], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        manifest_folios.append({"folio_id": fid, "path": f"folios/{fid}.png"})
        groups_by_wid[rec["wid"]].append(fid)
        prov_items.append({
            "folio_id": fid,
            "icdar17_writer_id": rec["wid"],
            "writer_multiplicity": rec["multiplicity"],
            "page_index": rec["page_index"],
            "source_file": rec["source"],
            "raw_pitch_px": rec["lag"],
            "pitch_autocorr_peak": rec["peak_r"],
            "ink_frac": rec["ink_f"],
            "sha256": sha256_file(out_p),
        })

    # Canonical sorted ground-truth partition (sorted within group, sorted by first folio)
    gt_groups = sorted([sorted(g) for g in groups_by_wid.values()], key=lambda g: g[0])
    assert len(gt_groups) == 36
    assert sum(len(g) for g in gt_groups) == 72
    assert sorted(len(g) for g in gt_groups) == [1] * 12 + [2] * 12 + [3] * 12

    manifest = {
        "image_size": [OUT_SZ, OUT_SZ],
        "normalized_line_pitch_px": int(TARGET_PITCH),
        "folios": manifest_folios,
    }
    (env_assets / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt = {
        "task_id": "forensics-paleography-scribes-001",
        "num_folios": 72,
        "num_scribes": len(gt_groups),
        "groups": gt_groups,
    }
    (TASK_DIR / "tests" / "ground_truth.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")

    ans_json = json.dumps({"groups": gt_groups}, indent=2)
    solve_sh = TASK_DIR / "solution" / "solve.sh"
    solve_sh.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$workspace"\n'
        "cat <<'EOF' > \"$workspace/answer.json\"\n"
        f"{ans_json}\n"
        "EOF\n",
        encoding="utf-8",
    )
    solve_sh.chmod(solve_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    test_sh = TASK_DIR / "tests" / "test.sh"
    if test_sh.exists():
        test_sh.chmod(test_sh.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    prov = {
        "dataset": "ScriptNet: ICDAR2017 Competition on Historical Document Writer Identification (Historical-WI)",
        "zenodo_record": "1324999",
        "source_archive": "icdar17-historicalwi-training-binarized.zip",
        "license": "CC-BY-SA-4.0",
        "version": "v4-unlabeled-partition",
        "selection_rule": (
            "36 visually audited monolingual-Latin Renaissance humanist scribes (all 3 pages verified "
            "free of signatures/dates/colophons, free of same-letterbook Amerbach W1812..W1841 collisions, "
            "and W171 replacing W1033 whose page 2 switched script family) deterministically partitioned "
            "via fixed seed 20261231 into 12 triplets (36 folios) + 12 pairs (24 folios) + 12 singletons "
            "(12 folios) = 72 anonymous shuffled folios with zero solver-based cherry-picking."
        ),
        "seed": SEED,
        "multiplicity_summary": {"triplets": 12, "pairs": 12, "singletons": 12},
        "items": prov_items,
    }
    (TASK_DIR / "authoring" / "provenance_manifest.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    tot_bytes = sum(p.stat().st_size for p in env_assets.rglob("*") if p.is_file())
    # Verify synthetic example check for instruction.md
    f01_grp = [g for g in gt_groups if "folio_01" in g][0]
    f03_grp = [g for g in gt_groups if "folio_03" in g][0]
    print(f"Built forensics-paleography-scribes-001 (v4 unlabeled 72-folio partition): 72 x {OUT_SZ}x{OUT_SZ} PNGs, total assets = {tot_bytes / (1024*1024):.2f} MiB")
    print(f"Example collision check: folio_01 group={f01_grp}, folio_03 group={f03_grp}")


if __name__ == "__main__":
    main()
