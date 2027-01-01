"""Render the five numbered shuffles with an opaque gray cover."""
import argparse
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont


WIDTH, HEIGHT = 1280, 720
FPS = 30
CARD_FRAMES = 2 * FPS
PIXELS = WIDTH * HEIGHT
FRAME_BYTES = PIXELS * 3 // 2

# Source number, frame count, inclusive shuffle interval, left and right edges,
# x and y of the lowest point of the lower arc, and its vertical radius (pixels).
# Each cover stays fixed across all exchanges in that round.
ROUNDS = [
    (2, 665, 150, 621, 196, 1128, 662, 632, 380),
    (4, 806, 154, 744, 256, 1168, 712, 744, 412),
    (1, 996, 180, 929, 272, 1090, 709, 690, 330),
    (5, 814, 127, 785, 196, 1136, 770, 692, 340),
    (3, 740, 139, 682, 204, 1164, 684, 670, 334),
]


def title(number, font):
    # Limited-range YUV420p with neutral chroma.
    text = f"round{number}"
    card = Image.new("L", (WIDTH, HEIGHT), 16)
    mask = font.getmask(text)
    ink = Image.frombytes("L", mask.size, bytes(mask)).crop(mask.getbbox())
    card.paste(235, ((WIDTH - ink.width) // 2, (HEIGHT - ink.height) // 2), ink)
    return card.tobytes() + bytes([128]) * (PIXELS // 2)


def cover(left, right, arc_x, bottom, arc_radius):
    # Align the opaque cover to 2x2 chroma samples.
    x = 2 * np.arange(WIDTH // 2) + 1
    y = 2 * np.arange(HEIGHT // 2)[:, None] + 1
    radius = 202
    dx = np.maximum(0, np.maximum(left + radius - x, x - right + radius))
    dy = np.maximum(0, np.abs(y - HEIGHT // 2) - HEIGHT // 2 + radius)
    chroma = dx**2 + dy**2 <= radius**2
    # Expose more of both forearms while keeping low cup passes behind the
    # center of the arc. In round2 a cup reaches the bottom of the frame.
    u = (x - arc_x) / np.where(x < arc_x, arc_x - left, right - arc_x)
    v = np.maximum(0, y - bottom + arc_radius) / arc_radius
    chroma &= u**2 + v**2 <= 1
    return chroma.repeat(2, axis=0).repeat(2, axis=1), chroma


def conceal(frame, region):
    luma_mask, chroma_mask = region
    raw = np.frombuffer(frame, dtype=np.uint8).copy()
    y = raw[:PIXELS].reshape(HEIGHT, WIDTH)
    cb, cr = raw[PIXELS:].reshape(2, HEIGHT // 2, WIDTH // 2)
    # Overwrite every covered pixel, including hands, with mid-gray.
    y[luma_mask] = 126
    cb[chroma_mask] = cr[chroma_mask] = 128
    return raw


def write_round(stream, path, count, start, end, region):
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-threads", "1", "-filter_threads", "1",
        "-i", str(path), "-map", "0:v:0", "-vsync", "0", "-pix_fmt", "yuv420p",
        "-threads", "1", "-f", "rawvideo", "-",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        for index in range(count):
            frame = decoder.stdout.read(FRAME_BYTES)
            if len(frame) != FRAME_BYTES:
                raise ValueError(f"{path} ended at frame {index}")
            if start <= index <= end:
                frame = conceal(frame, region)
            stream.write(frame)
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError(f"Unexpected length or decoder error for {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", default="DejaVuSans-Bold.ttf")
    args = parser.parse_args()
    font = ImageFont.truetype(args.font, 100)
    command = [
        "ffmpeg", "-v", "error", "-nostdin", "-n", "-filter_threads", "1",
        "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1280x720", "-r", str(FPS),
        "-i", "-", "-an", "-map_metadata", "-1", "-c:v", "libx264", "-threads", "2",
        "-preset", "veryfast", "-crf", "21", "-colorspace", "bt709", "-color_primaries",
        "bt709", "-color_trc", "bt709", "-movflags", "+faststart", str(args.output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for number, (source, count, start, end, *bounds) in enumerate(ROUNDS, 1):
            card = title(number, font)
            for _ in range(CARD_FRAMES):
                encoder.stdin.write(card)
            write_round(encoder.stdin, args.source_dir / f"round-{source}.mp4",
                        count, start, end, cover(*bounds))
            print(f"Finished round{number}", flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    main()
