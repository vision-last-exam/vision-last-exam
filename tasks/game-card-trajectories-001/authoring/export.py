"""Rebuild inputs from pinned Perception Test members. No answer data required."""

import av
import io
import sys
import random
import json
from pathlib import Path
from fractions import Fraction

HERE = Path(__file__).parent


def order():
    data = json.loads((HERE / "cuts.json").read_text())
    items = sorted(data["clips"].items())
    random.Random(data["seed"]).shuffle(items)
    return dict(zip("ABCDEFGH", items))


def remove_sei(buf, path):
    import subprocess
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".mp4") as tmp:
        tmp.write(buf.read())
        tmp.flush()
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                tmp.name,
                "-map",
                "0:v:0",
                "-c",
                "copy",
                "-bsf:v",
                "filter_units=remove_types=6",
                "-map_metadata",
                "-1",
                "-fflags",
                "+bitexact",
                str(path),
            ],
            check=True,
        )


def resize(f, cut):
    _, _, x, y, w, h = cut
    if (x, y, w, h) != (0, 0, f.width, f.height):
        planes = f.to_ndarray(format="yuv420p")
        u, v = planes[f.height :].reshape(2, f.height // 2, f.width // 2)
        crop = planes[: h * 3 // 2, :w].copy()
        crop[:h] = planes[y : y + h, x : x + w]
        for i, ch in enumerate((u, v)):
            crop[h + i * h // 4 : h + (i + 1) * h // 4] = ch[
                y // 2 : (y + h) // 2, x // 2 : (x + w) // 2
            ].reshape(-1, w)
        f = av.VideoFrame.from_ndarray(crop, format="yuv420p")
    f = f.reformat(width=960, height=540, format="yuv420p", interpolation="AREA")
    return f


def timeline(name, cut):
    # The terminal block and the permuted interval use native adjacent samples.
    start, end = cut[:2]
    n = 24 if name in "FGH" else 16
    prefix = 570 - 9 * (n + 1)
    base = end - 9 * (n + 1) + 1
    assert start <= base - 1 and base - start <= prefix
    return [
        start + round(k * (base - 1 - start) / (prefix - 1)) for k in range(prefix)
    ] + list(range(base, end + 1))


def rearrange(name):
    seed = json.loads((HERE / "layout.json").read_text())[name]
    rng = random.Random(seed)
    n = 24 if name in "FGH" else 16
    pieces = list(range(n))
    rng.shuffle(pieces)
    key = [0] * n
    source = list(range(561 - 9 * n))
    for i, j in enumerate(pieces):
        backward = rng.getrandbits(1)
        start = 561 - 9 * n + j * 9
        source.extend(list(range(start, start + 9))[:: -1 if backward else 1])
        key[j] = -(i + 1) if backward else (i + 1)
    source.extend(range(561, 570))
    assert sorted(source) == list(range(570))
    return source, key


def crops(name):
    seed = json.loads((HERE / "crop_seeds.json").read_text())[name]
    rng = random.Random(seed)
    n = 16 if name in "ABCDE" else 24
    offsets = [(32, 18)] * (561 - 9 * n)
    for j in range(n):
        offsets.extend([(2 * rng.randrange(33), 2 * rng.randrange(19))] * 9)
    return offsets + [(32, 18)] * 9


def reframe(plane, x, y):
    u, v = plane[540:].reshape(2, 270, 480)
    dst = plane[:756, :896].copy()
    dst[:504] = plane[y : y + 504, x : x + 896]
    for i, part in enumerate((u, v)):
        dst[504 + 126 * i : 630 + 126 * i] = part[
            y // 2 : y // 2 + 252, x // 2 : x // 2 + 448
        ].reshape(-1, 896)
    return dst


def emit(src, dest, cut):
    start, end, x, y, w, h = cut
    assert end - start < 570
    buf = io.BytesIO()
    with (
        av.open(str(src)) as video,
        av.open(buf, "w", format="mp4", options={"fflags": "+bitexact"}) as c,
    ):
        video.streams.video[0].thread_count = 1
        st = c.add_stream("libx264", rate=30)
        st.width, st.height = 896, 504
        st.pix_fmt = "yuv420p"
        st.bit_rate = 1480000
        st.options = {
            "preset": "medium",
            "threads": "1",
            "x264-params": "keyint=60:min-keyint=60:scenecut=40",
        }
        name = dest.stem
        mapping, _ = rearrange(name)
        clock = timeline(name, cut)
        source = []
        for j, f in enumerate(video.decode(video=0)):
            if j < start:
                continue
            if j > end:
                break
            source.append(resize(f, cut).to_ndarray())
        assert len(source) == end - start + 1
        offsets = crops(name)
        for k, t in enumerate(mapping):
            f = av.VideoFrame.from_ndarray(
                reframe(source[clock[t] - start], *offsets[k]), format="yuv420p"
            )
            f.pts = k
            f.time_base = Fraction(1, 30)
            for p in st.encode(f):
                c.mux(p)
        for p in st.encode():
            c.mux(p)
    buf.seek(0)
    remove_sei(buf, dest)
    print(dest, src.name, dest.stat().st_size, flush=True)


if __name__ == "__main__":
    src, dest = map(Path, sys.argv[1:3])
    dest.mkdir(exist_ok=True, parents=True)
    for name, (code, cut) in order().items():
        if len(sys.argv) > 3 and name not in sys.argv[3]:
            continue
        emit(src / ("video_" + code + ".mp4"), dest / (name + ".mp4"), cut)
