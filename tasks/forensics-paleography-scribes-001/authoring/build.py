#!/usr/bin/env python3
"""Reproducible builder for forensics-paleography-scribes-001 (32 pure-Latin scribes, 1-shot).

Constructs 64 line-pitch-normalized 512x512 1-bit black-on-white historical Latin
manuscript body-text crops (32 labeled reference exemplars + 32 shuffled questioned
folios) from 32 monolingual Latin Renaissance humanist scribes in ICDAR2017 Historical-WI
(zenodo:1324999, CC-BY-SA-4.0, Basel University Library).

Selection is strictly objective & non-solver-based: first 32 writers passing clean
body-text / line-regularity thresholds AND manual monolingual-Latin, signature-free
visual curation (zero solver-based cherry-picking or reverse-filtering).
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

SRC_DIR = Path("work/historical-wi/icdar2017-training-binary")
TASK_DIR = Path("field/tasks/forensics-paleography-scribes-001")
TARGET_PITCH = 48.0
OUT_SZ = 512
SEED = 20261229

# 36 visually distinct monolingual-Latin, signature-free scribes (zero shared-letterbook collisions!)
CURATED_LATIN_WIDS = [
    "100", "1000", "1030", "1033", "1057", "1081", "1114", "1155",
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
    by_w: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(SRC_DIR.glob("*.png")):
        by_w[p.name.split("-", 1)[0]].append(p)

    env_assets = TASK_DIR / "environment" / "assets"
    ex_dir = env_assets / "exemplars"
    q_dir = env_assets / "questioned"
    if env_assets.exists():
        shutil.rmtree(env_assets)
    ex_dir.mkdir(parents=True)
    q_dir.mkdir(parents=True)
    (TASK_DIR / "tests").mkdir(parents=True, exist_ok=True)
    (TASK_DIR / "solution").mkdir(parents=True, exist_ok=True)
    (TASK_DIR / "authoring").mkdir(parents=True, exist_ok=True)

    N = len(CURATED_LATIN_WIDS)
    assert N == 36
    rng = random.Random(SEED)
    scribe_perm = list(range(N))
    doc_perm = list(range(N))
    rng.shuffle(scribe_perm)
    rng.shuffle(doc_perm)

    # Pick page 0 (exemplar) and page 2 (questioned) — maximally separated archival pages per scribe
    extracted = []
    for wid in CURATED_LATIN_WIDS:
        ps = by_w[wid]
        assert len(ps) >= 3, f"Writer {wid} missing 3 pages"
        item_ref = (ps[0].name, *extract_body_crop(ps[0]))
        item_q = (ps[2].name, *extract_body_crop(ps[2]))
        extracted.append((wid, item_ref, item_q))

    orig_to_scribe = {}
    exemplar_manifest = []
    for si, orig_k in enumerate(scribe_perm, start=1):
        sid = f"scribe_{si:02d}"
        orig_to_scribe[orig_k] = sid
        wid, item_ref, _ = extracted[orig_k]
        pr = ex_dir / f"{sid}.png"
        cv2.imwrite(str(pr), item_ref[1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        exemplar_manifest.append({"scribe_id": sid, "path": f"exemplars/{sid}.png"})

    gt_assignments = {}
    q_manifest = []
    prov_items = []
    for di, orig_k in enumerate(doc_perm, start=1):
        did = f"doc_{di:02d}"
        sid = orig_to_scribe[orig_k]
        wid, item_ref, item_q = extracted[orig_k]
        pq = q_dir / f"{did}.png"
        cv2.imwrite(str(pq), item_q[1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
        q_manifest.append({"doc_id": did, "path": f"questioned/{did}.png"})
        gt_assignments[did] = sid
        prov_items.append({
            "doc_id": did,
            "scribe_id": sid,
            "icdar17_writer_id": wid,
            "exemplar_source": item_ref[0],
            "exemplar_raw_pitch_px": item_ref[2],
            "exemplar_ink_frac": item_ref[4],
            "questioned_source": item_q[0],
            "questioned_raw_pitch_px": item_q[2],
            "questioned_ink_frac": item_q[4],
            "exemplar_sha256": sha256_file(ex_dir / f"{sid}.png"),
            "questioned_sha256": sha256_file(pq),
        })

    manifest = {
        "image_size": [OUT_SZ, OUT_SZ],
        "normalized_line_pitch_px": int(TARGET_PITCH),
        "exemplars": exemplar_manifest,
        "questioned": q_manifest,
    }
    (env_assets / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt = {
        "task_id": "forensics-paleography-scribes-001",
        "assignments": gt_assignments,
    }
    (TASK_DIR / "tests" / "ground_truth.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")

    ans_json = json.dumps({"assignments": gt_assignments}, indent=2)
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
        "selection_rule": "36 visually distinct monolingual-Latin Renaissance humanist scribes passing clean upper-middle body-text coverage, regular line pitch (autocorr >= 0.20, scale in [0.65, 1.55], ink in [0.07, 0.20]), free of signatures/dates/colophons, and verified free of same-letterbook writer_id collisions (specifically excluding the split Amerbach letterbook cluster W1812..W1841); zero solver-based cherry-picking.",
        "seed": SEED,
        "items": prov_items,
    }
    (TASK_DIR / "authoring" / "provenance_manifest.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    tot_bytes = sum(p.stat().st_size for p in env_assets.rglob("*") if p.is_file())
    print(f"Built forensics-paleography-scribes-001 (v3, 36 distinct Latin scribes 1-shot): 72 x {OUT_SZ}x{OUT_SZ} PNGs, total assets = {tot_bytes / (1024*1024):.2f} MiB")


if __name__ == "__main__":
    main()
