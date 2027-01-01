"""Render the three original mouse-writing clips as one masked, synchronized MP4."""
import argparse
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT, FPS = 1280, 720, 30
COUNTS = (375, 278, 427)
CARD = 60
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FFMPEG = ["ffmpeg", "-nostdin", "-v", "error", "-filter_threads", "1"]


def title(n):
    image = Image.new("L", (WIDTH, HEIGHT), 16)
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(FONT, 88)
    text = f"round{n}"
    x0, y0, x1, y1 = font.getmask(text).getbbox()
    dx, dy = font.getoffset(text) if hasattr(font, "getoffset") else font.getbbox(text)[:2]
    draw.text(((WIDTH - x0 - x1) // 2 - dx, (HEIGHT - y0 - y1) // 2 - dy),
              text, fill=235, font=font)
    return image.tobytes() + bytes([128]) * (WIDTH * HEIGHT // 2)


def screen(y):
    # Fit the edges of the bright document where it meets the dark bezel.
    rows = np.arange(70, 300)
    left = 350 - (y[rows, 350:219:-1] < 110).argmax(axis=1)
    right = 760 + (y[rows, 760:900] < 110).argmax(axis=1)
    sides = np.polyfit(rows, np.column_stack((left, right)), 1)

    # Locate the window's horizontal edges away from the notch and writing.
    # Include the menu bar, dock and a small margin inside the bezel.
    limits = []
    for x in (390, 710):
        line = y[:390, x - 36:x + 36].mean(axis=1)
        top = (np.convolve(line, np.ones(4) / 4, mode="valid") > 166).argmax()
        bottom = 300 + (line[300:] < 184).argmax()
        limits.append([top - 21, bottom + 27])
    vertical = np.polyfit([390, 710], limits, 1)
    corners = []
    for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
        slope, offset = sides[:, i]
        tilt, base = vertical[:, j]
        x = (slope * base + offset + (-5 if i == 0 else 5)) / (1 - slope * tilt)
        corners.append((x, tilt * x + base))
    quad = np.float32(corners)
    if not (np.all((225 < quad[[0, 3], 0]) & (quad[[0, 3], 0] < 340))
            and np.all((775 < quad[[1, 2], 0]) & (quad[[1, 2], 0] < 890))
            and np.all((-35 < quad[:2, 1]) & (quad[:2, 1] < 45))
            and np.all((325 < quad[2:, 1]) & (quad[2:, 1] < 405))):
        raise ValueError(f"Lost the display edges: {quad}")
    return quad


def planes(raw):
    # Preserve the original YUV pixels outside the display, including the hand.
    pixels = np.frombuffer(raw, np.uint8)
    size = WIDTH * HEIGHT
    return (pixels[:size].reshape(HEIGHT, WIDTH),
            *pixels[size:].reshape(2, HEIGHT // 2, WIDTH // 2))


def mosaic(blank, quad):
    # Sample only the blank opening frame. Recomputing pixel averages after
    # each stroke would expose its location in successive frame differences.
    tiles = []
    for channel, scale in zip(blank, (1, 2, 2)):
        dst = np.float32([[0, 0], [479, 0], [479, 319], [0, 319]])
        transform = cv2.getPerspectiveTransform(quad / scale, dst)
        crop = cv2.warpPerspective(channel, transform, (480, 320),
                                   borderMode=cv2.BORDER_REPLICATE)
        tiles.append(cv2.resize(crop, (15, 10), interpolation=cv2.INTER_AREA))
    # Make the pixelation apparent even across the white canvas.
    texture = np.random.default_rng(42).integers(-20, 21, tiles[0].shape)
    tiles[0] = np.clip(tiles[0] * 0.87 + texture, 16, 235).astype(np.uint8)
    return tiles


def mask(frame, quad, tiles):
    for channel, scale, tile in zip(frame, (1, 2, 2), tiles):
        dst = quad / scale
        grid = np.float32([[0, 0], [15, 0], [15, 10], [0, 10]]) - 0.5
        transform = cv2.getPerspectiveTransform(grid, dst)
        cv2.warpPerspective(tile, transform, channel.shape[::-1], dst=channel,
                            flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_TRANSPARENT)


def footage(source, count):
    command = FFMPEG + ["-threads", "1", "-i", str(source), "-an", "-vsync", "0",
                        "-pix_fmt", "yuv420p", "-threads", "1", "-f", "rawvideo", "-"]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        raw = bytearray(WIDTH * HEIGHT * 3 // 2)
        for index in range(count):
            if decoder.stdout.readinto(raw) != len(raw):
                raise ValueError(f"Missing frame {index} in {source}")
            frame = planes(raw)
            quad = screen(frame[0])
            if index == 0:
                tiles = mosaic(frame, quad)
            mask(frame, quad, tiles)
            yield raw
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError(f"Unexpected video length or decode failure in {source}")


def build(src, out):
    cv2.setNumThreads(1)
    sources = [src / f"round-{n}.mp4" for n in (1, 2, 3)]
    command = FFMPEG + ["-n", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1280x720",
                        "-r", str(FPS), "-i", "-"]
    filters = []
    for n, (source, count) in enumerate(zip(sources, COUNTS), 1):
        command.extend(["-threads", "1", "-i", str(source)])
        # Restore the 69 ms audio start offset from the stream timestamps,
        # then match the small change from the source frame rate to 30 fps.
        duration = float(subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=duration", "-of", "csv=p=0", str(source)
        ]))
        rate = round(44100 * duration * FPS / count)
        samples = count * 44100 // FPS
        filters.append(f"[{n}:a]aresample=44100:first_pts=0,asetrate={rate},aresample=44100,"
                       f"apad,atrim=end_sample={samples},adelay={CARD * 1000 // FPS}[a{n}]")
    filters.append("[a1][a2][a3]concat=n=3:v=0:a=1,volume=16dB[a]")
    command += ["-filter_complex_threads", "1", "-filter_complex", ";".join(filters),
                "-map", "0:v", "-map", "[a]", "-map_metadata", "-1", "-map_chapters", "-1",
                "-c:v", "libx264", "-threads:v", "3", "-crf", "15", "-preset", "medium",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-c:a", "aac", "-threads:a", "1", "-b:a", "128k", "-fflags", "+bitexact",
                "-movflags", "+faststart", str(out)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for n, (source, count) in enumerate(zip(sources, COUNTS), 1):
            card = title(n)
            for _ in range(CARD):
                encoder.stdin.write(card)
            for data in footage(source, count):
                encoder.stdin.write(data)
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path)
    parser.add_argument("output_mp4", type=Path)
    args = parser.parse_args()
    build(args.source_dir, args.output_mp4)
