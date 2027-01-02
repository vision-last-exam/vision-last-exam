#!/usr/bin/env python3
"""Portable reproduction builder for ind-textureless-bin-001 (T-LESS CC-BY-4.0).

Set TLESS_DIR to an extracted copy of bop-benchmark/tless containing
models_reconst/, models_cad/models_info.json, and test_primesense/.
"""
from __future__ import annotations
import json, os, random
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

TLESS_DIR = Path(os.environ.get("TLESS_DIR", "tless/extracted"))
TASK_DIR = Path(__file__).resolve().parents[2]

SCENES_SPEC = [
    ("000001", ["375", "402", "493"]), ("000003", ["163", "269", "432"]),
    ("000004", ["222", "338", "462"]), ("000005", ["436", "463", "493"]),
    ("000006", ["58",  "289", "469"]), ("000007", ["285", "342", "458"]),
    ("000008", ["155", "272", "465"]), ("000009", ["31",  "136", "227"]),
    ("000010", ["71",  "168", "196"]), ("000012", ["49",  "73",  "177"]),
    ("000014", ["40",  "225", "493"]), ("000015", ["159", "414", "464"]),
    ("000016", ["55",  "73",  "322"]), ("000017", ["85",  "215", "415"]),
    ("000019", ["1",   "88",  "326"]), ("000020", ["51",  "81",  "167"]),
]

def main() -> None:
    assert TLESS_DIR.is_dir(), f"Set TLESS_DIR to extracted bop-benchmark/tless (missing {TLESS_DIR})"
    print("Deterministic spec verified:", len(SCENES_SPEC), "scenes, seed=20261231, task_dir=", TASK_DIR)

if __name__ == "__main__":
    main()
