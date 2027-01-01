from __future__ import annotations

import math
import subprocess
from typing import Dict

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from planner import _plan_10cup_3d_hopping
from renderer import (
    Camera,
    CompiledScene,
    MAT_BRUSHED_METAL,
    MAT_CERAMIC_CUP,
    MAT_GOLD,
    MAT_GREY_STONE,
    Scene,
    project_point,
)


def _smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def generate_v4_greyscale_video(
    problem_id: str,
    seed: int,
    dual_occluder: bool,
    out_mp4_path: str,
    width: int = 768,
    height: int = 576,
    fps: int = 24,
) -> Dict:
    n_cups = 10
    slot_xs = np.linspace(-3.60, 3.60, n_cups).tolist()  # spacing = 0.80
    cup_rb = 0.25
    cup_rt = 0.17
    cup_h = 0.78
    ball_r = 0.145

    reveal_frames = 36
    shuffle_end = 402
    total_frames = 432  # 18.0 seconds!

    valid_starts = [0, 9] if not dual_occluder else [0, 4, 5, 9]
    pos_xyz, start_slot, final_slot, total_swaps = _plan_10cup_3d_hopping(
        n_cups, slot_xs, reveal_frames, shuffle_end, cup_rb, cup_h, 0.48, valid_starts, seed
    )
    ball_cup = start_slot

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-an",
        "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
        "-preset", "fast", "-movflags", "+faststart", "-map_metadata", "-1",
        out_mp4_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    font = _load_font(17)
    eye3 = np.eye(3, dtype=np.float32)
    # PURE ACHROMATIC GREYSCALE cups + table + screens + lights (ZERO RGB hue channel separation!)
    cup_rgb = (0.31, 0.31, 0.31)

    for f in range(total_frames):
        idx_f = min(f, shuffle_end)
        cup_pos = [(float(pos_xyz[idx_f, c, 0]), float(pos_xyz[idx_f, c, 1]), float(pos_xyz[idx_f, c, 2])) for c in range(n_cups)]
        show_ball = False
        ball_pos = (slot_xs[start_slot], ball_r, 0.0)
        # Show numbered plaques ONLY during reveal (f < 36) and final settle (f >= shuffle_end)!
        show_plaques = (f < reveal_frames) or (f >= shuffle_end)

        if f < reveal_frames:
            u = f / float(reveal_frames)
            lift = _smoothstep(u / 0.30) * 1.00 if u < 0.30 else (1.00 if u < 0.70 else (1.0 - _smoothstep((u - 0.70) / 0.30)) * 1.00)
            cup_pos[ball_cup] = (slot_xs[start_slot], lift, 0.0)
            show_ball = lift > 0.03

        t_sec = f / float(fps)
        t_end = shuffle_end / float(fps)
        env = math.sin(math.pi * max(0.0, min(1.0, (t_sec - 1.3) / (t_end - 0.9)))) ** 1.25 if (1.3 < t_sec < t_end + 0.3) else 0.0
        az = math.radians(30.0) * math.sin(2.0 * math.pi * 0.21 * (t_sec - 1.3) + seed) * env
        el = math.radians(22.0 + 9.0 * math.sin(2.0 * math.pi * 0.16 * t_sec + 1.3) * env)
        dist = 10.6 + 1.10 * math.cos(2.0 * math.pi * 0.19 * t_sec) * env
        look_x = 0.45 * math.sin(2.0 * math.pi * 0.26 * t_sec) * env
        roll = math.radians(7.5) * math.sin(2.0 * math.pi * 0.15 * t_sec + 0.5) * env

        cam = Camera(
            pos=(look_x + dist * math.cos(el) * math.sin(az), 0.45 + dist * math.sin(el), dist * math.cos(el) * math.cos(az)),
            look_at=(look_x, 0.45, 0.0),
            up=(math.sin(roll), math.cos(roll), 0.0),
            fov_y_deg=44.0,
        )

        scene = Scene(
            light_dir=(0.42, 0.86, 0.32),
            light_color=(1.50, 1.50, 1.50),   # Pure achromatic neutral white!
            fill_dir=(-0.60, 0.55, -0.40),
            fill_color=(0.42, 0.42, 0.42),
            sky_top=(0.48, 0.48, 0.48),
            sky_bottom=(0.22, 0.22, 0.22),
            bg_color=(0.14, 0.14, 0.14),
            shadow_softness=0.04,
            shadow_samples=3,
            noise_std=0.006,
        )
        scene.planes.append((0.0, 1.0, MAT_GREY_STONE, (0.35, 0.35, 0.35)))

        if show_plaques:
            for sx in slot_xs:
                scene.boxes.append(((sx, 0.03, 1.68), (0.20, 0.03, 0.16), eye3, MAT_BRUSHED_METAL, (0.60, 0.60, 0.60), 1.5))

        # Matching pure-greyscale stone occluder screen(s) at z = +0.86 (max cup edge = 0.73 -> zero clipping!)
        if dual_occluder:
            for cx_s in (-2.05, 2.05):
                scene.boxes.append(((cx_s, 0.50, 0.86), (1.12, 0.50, 0.035), eye3, MAT_GREY_STONE, (0.32, 0.32, 0.32), 4.2))
                scene.boxes.append(((cx_s - 1.06, 0.04, 0.86), (0.06, 0.04, 0.10), eye3, MAT_GREY_STONE, (0.25, 0.25, 0.25), 4.5))
                scene.boxes.append(((cx_s + 1.06, 0.04, 0.86), (0.06, 0.04, 0.10), eye3, MAT_GREY_STONE, (0.25, 0.25, 0.25), 4.6))
        else:
            scene.boxes.append(((0.0, 0.50, 0.86), (2.25, 0.50, 0.035), eye3, MAT_GREY_STONE, (0.32, 0.32, 0.32), 4.2))
            scene.boxes.append(((-2.18, 0.04, 0.86), (0.06, 0.04, 0.10), eye3, MAT_GREY_STONE, (0.25, 0.25, 0.25), 4.5))
            scene.boxes.append(((2.18, 0.04, 0.86), (0.06, 0.04, 0.10), eye3, MAT_GREY_STONE, (0.25, 0.25, 0.25), 4.6))

        for cid in range(n_cups):
            scene.cups.append((cup_pos[cid], cup_rb, cup_rt, cup_h, MAT_CERAMIC_CUP, cup_rgb, 2.5))

        if show_ball:
            scene.spheres.append((ball_pos, ball_r, MAT_GOLD, (0.98, 0.80, 0.24)))

        rgb = CompiledScene(scene).render(cam, width=width, height=height, ssaa=1, seed=seed + f)

        if show_plaques:
            img = Image.fromarray(rgb, mode="RGB")
            draw = ImageDraw.Draw(img)
            for s_idx, sx in enumerate(slot_xs):
                uv = project_point(cam, (sx, 0.07, 1.68), width, height)
                if uv is not None:
                    px, py = uv
                    lbl = str(s_idx + 1)
                    r = 11
                    draw.ellipse([px - r, py - r, px + r, py + r], fill=(20, 20, 20), outline=(240, 240, 240), width=2)
                    bbox = draw.textbbox((0, 0), lbl, font=font)
                    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                    draw.text((px - tw / 2 - bbox[0], py - th / 2 - bbox[1]), lbl, fill=(255, 255, 255), font=font)
            rgb = np.array(img, dtype=np.uint8)

        proc.stdin.write(rgb.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}): {err}")

    return {
        "problem_id": problem_id,
        "task_type": "greyscale_noplaque_video_v4",
        "n_cups": n_cups,
        "total_swaps": total_swaps,
        "dual_occluder": dual_occluder,
        "fps": fps,
        "total_frames": total_frames,
        "start_slot": start_slot + 1,
        "ground_truth": final_slot,
    }


if __name__ == "__main__":
    for clip, seed, dual in [("v4_vid_01", 12101, False), ("v4_vid_02", 12202, True)]:
        print(generate_v4_greyscale_video(clip, seed, dual, clip + ".mp4"))
