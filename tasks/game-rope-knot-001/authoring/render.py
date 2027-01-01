from __future__ import annotations

import os
from typing import Dict

import numpy as np

from geometry import _self_test_kauffman, _synthesize_single_rope, diagram
from renderer import (
    Camera,
    CompiledScene,
    MAT_BRAIDED_CABLE,
    MAT_WOOD_TABLE,
    Scene,
    save_stripped_png,
)


def generate_rope_knot_problem(
    problem_id: str,
    seed: int,
    out_dir: str,
    width: int = 1400,
    height: int = 1400,
) -> Dict:
    _self_test_kauffman()
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(seed)
    radius = 0.088

    # Random non-guaranteed-4/4 split (3..5 knotted out of 8)
    n_knotted = int(rng.choice([3, 4, 5]))
    flags = [True] * n_knotted + [False] * (8 - n_knotted)
    rng.shuffle(flags)

    gt: Dict[str, str] = {}
    meta: Dict[str, Dict] = {}
    images: Dict[str, str] = {}

    for idx in range(8):
        k_str = str(idx + 1)
        want_k = bool(flags[idx])
        c3, n_cr, _ = _synthesize_single_rope(want_k, seed + (idx + 1) * 313)

        scene = Scene(
            light_dir=(0.42, 0.88, 0.30),
            light_color=(1.46, 1.38, 1.28),
            fill_dir=(-0.55, 0.65, -0.35),
            fill_color=(0.36, 0.40, 0.46),
            sky_top=(0.44, 0.46, 0.50),
            sky_bottom=(0.22, 0.19, 0.16),
            shadow_softness=0.025,
            shadow_samples=5,
            noise_std=0.005,
        )
        scene.planes.append((0.0, 1.0, MAT_WOOD_TABLE, (0.30, 0.22, 0.15)))

        rope_rgb = (0.12, 0.13, 0.16)
        m = len(c3)
        s_acc = 0.0
        for s in range(m):
            p0 = tuple(float(v) for v in c3[s])
            p1 = tuple(float(v) for v in c3[(s + 1) % m])
            seg_len = float(np.linalg.norm(c3[(s + 1) % m] - c3[s]))
            scene.capsules.append((p0, p1, radius, s_acc, s_acc + seg_len, MAT_BRAIDED_CABLE, rope_rgb, float(idx * 1.7 + 0.5)))
            s_acc += seg_len

        cam = Camera(pos=(0.0, 9.6, 1.65), look_at=(0.0, 0.12, 0.0), fov_y_deg=44.0)
        rgb = CompiledScene(scene).render(cam, width=width, height=height, ssaa=2, seed=seed + idx * 17)
        rel = f"ropes/rope_{k_str}.png"
        save_stripped_png(rgb, os.path.join(out_dir, f"rope_{k_str}.png"))

        # Classify the final curve after all height changes.
        _, f_poly = diagram(c3[:, [0, 2]].astype(float), c3[:, 1])
        gt[k_str] = "unknot" if f_poly == {0: 1} else "knotted"
        images[k_str] = rel
        meta[k_str] = {
            "n_crossings": n_cr,
            "kauffman_f_terms": len(f_poly),
            "label": gt[k_str],
        }

    return {
        "problem_id": problem_id,
        "task_type": "single_rope_knot_vs_unknot",
        "images": images,
        "meta": meta,
        "ground_truth": gt,
    }


if __name__ == "__main__":
    print(generate_rope_knot_problem("rope_knot_01", 16305, "ropes"))
