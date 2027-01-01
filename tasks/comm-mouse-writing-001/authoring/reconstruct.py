"""Plot approximate handwriting using only the released video and its audio."""
import argparse
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import find_peaks

FPS, RATE = 30, 24000
# Footage frames [start, stop), initial mouse and pad patches in the crop,
# and a fixed desk-to-page linear transform for each camera angle.
ROUNDS = [
    (60, 435, (138, 129), (42, 110), [[1, -0.695], [0.17, 1.15]]),
    (495, 773, (130, 149), (32, 104), [[1, -0.46], [0.34, 1.24]]),
    (833, 1260, (185, 183), (73, 132), [[1, -0.48], [0.455, 1.25]]),
]


def locate(frame, patch, previous):
    """Track a small template to subpixel precision around its last position."""
    x, y = np.rint(previous).astype(int) - 12
    h, w = patch.shape
    area = frame[y:y+h+24, x:x+w+24]
    scores = cv2.matchTemplate(area, patch, cv2.TM_CCOEFF_NORMED)
    _, quality, _, (u, v) = cv2.minMaxLoc(scores)
    if quality < 0.75 or not (0 < u < 24 and 0 < v < 24):
        raise ValueError("Lost a tracking patch")

    def offset(a, b, c):
        return 0.5 * (a - c) / (a + c - 2 * b)

    dx = offset(*scores[v, u-1:u+2])
    dy = offset(*scores[v-1:v+2, u])
    return np.array([x + u + dx, y + v + dy])


def reconstruct(video, audio, start, stop, mouse, pad, transform):
    sound = audio[start * RATE // FPS:stop * RATE // FPS]
    peaks, _ = find_peaks(np.abs(sound), height=1400, distance=0.057 * RATE)
    # At 30 fps the tracks best align with the recorded clicks about 1.6 frames earlier.
    clicks = peaks * FPS / RATE - 1.6
    positions = []
    for index in range(stop - start):
        frame = np.frombuffer(video.read(470 * 340), np.uint8).reshape(340, 470)
        if index > clicks[-1] + 3:
            continue
        if index == 0:
            x, y = mouse
            button = frame[y:y+41, x:x+44]
            x, y = pad
            logo = frame[y:y+21, x:x+65]
        mouse = locate(frame, button, mouse)
        pad = locate(frame, logo, pad)
        positions.append(mouse - pad)

    xy = np.array(positions) @ np.array(transform).T
    lines = [[]]
    for down, up in clicks.reshape(-1, 2):
        times = np.r_[down, np.arange(np.floor(down) + 1, up), up]
        path = np.column_stack([np.interp(times, np.arange(len(xy)), axis) for axis in xy.T])
        # A large leftward return while the button is up starts a new line.
        if lines[-1] and path[0, 0] < lines[-1][-1][-1, 0] - 12:
            lines.append([])
        lines[-1].append(path)
    return lines


def render(rounds, output):
    image = Image.new("RGB", (2400, 2760), "white")
    draw = ImageDraw.Draw(image)
    ink, muted, accent = "#132E51", "#52667E", "#D25530"

    def label(x, y, text, size, color=ink, bold=False):
        face = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        draw.text((2*x, 2*y), text, fill=color, font=ImageFont.truetype(face, 2*size))

    label(56, 38, "Mouse handwriting", 44, bold=True)
    label(58, 102, "Reconstructed from the masked video and button sounds", 23, muted)
    draw.ellipse((1918, 130, 1942, 154), fill=accent)
    label(985, 55, "Button press", 22, muted)
    for n, (lines, top, height) in enumerate(zip(rounds, (170, 615, 920), (445, 305, 440)), 1):
        draw.line((112, 2*top, 2288, 2*top), fill="#CAD5DF", width=3)
        label(56, top + 35, f"round{n}", 29, bold=True)
        label(57, top + 84, f"{sum(map(len, lines))} strokes", 22, muted)
        sizes = np.array([np.ptp(np.vstack(line), axis=0) for line in lines])
        gap = 44 * (len(lines) - 1)
        scale = min(824 / sizes[:, 0].max(), (height - 82 - gap) / sizes[:, 1].sum())
        y = top + (height - gap - scale * sizes[:, 1].sum()) / 2
        for line, (width, h) in zip(lines, sizes):
            origin = np.vstack(line).min(axis=0)
            for path in line:
                points = 2 * ((path - origin) * scale + [700 - width * scale / 2, y])
                draw.line([tuple(p) for p in points], fill=ink, width=10, joint="curve")
                x0, y0 = points[0]
                draw.ellipse((x0-10, y0-10, x0+10, y0+10), fill=accent)
            y += scale * h + 44
    image.resize((1200, 1380), Image.LANCZOS).save(output)


def main(video, output):
    cv2.setNumThreads(1)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1",
           "-threads", "1", "-i", str(video), "-threads", "1"]
    raw = subprocess.check_output(cmd + ["-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"])
    audio = np.frombuffer(raw, "<i2").astype(np.int32)
    cmd.extend(["-an", "-vf", "crop=470:340:810:254", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    rounds = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as decoder:
        previous = 0
        for config in ROUNDS:
            for _ in range(config[0] - previous):
                decoder.stdout.read(470 * 340)
            rounds.append(reconstruct(decoder.stdout, audio, *config))
            previous = config[1]
    if decoder.returncode:
        raise subprocess.CalledProcessError(decoder.returncode, cmd)
    render(rounds, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.video, args.output)
