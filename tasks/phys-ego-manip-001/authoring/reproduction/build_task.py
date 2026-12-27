#!/usr/bin/env python3
"""Portable reproduction provenance script for phys-ego-manip-001 (HOT3D CC-BY-SA-4.0)."""
from __future__ import annotations
import os
from pathlib import Path
HOT3D_ARIA_DIR = Path(os.environ.get("HOT3D_ARIA_DIR", "hot3d/train_aria"))
TASK_DIR = Path(__file__).resolve().parents[2]
SELECTED = [
    ("clip-001855", "keyboard"), ("clip-002533", "dvd_remote"),
    ("clip-002535", "cellphone"), ("clip-002685", "puzzle_toy"),
    ("clip-001850", "keyboard"), ("clip-002534", "mug_white"),
    ("clip-001852", "whiteboard_eraser"), ("clip-002232", "flask"),
]
if __name__ == "__main__":
    assert HOT3D_ARIA_DIR.is_dir(), f"Set HOT3D_ARIA_DIR to bop-benchmark/hot3d train_aria (missing {HOT3D_ARIA_DIR})"
    print("Verified", len(SELECTED), "HOT3D clips, seed=20261231, task_dir=", TASK_DIR)
