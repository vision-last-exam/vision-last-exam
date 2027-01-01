"""Rebuild into a new directory, without reading the released labels or media."""

from pathlib import Path as P
import ctypes as c, hashlib, json, lzma, os, subprocess as sp, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

if len(sys.argv) != 3:
    raise SystemExit("python generate.py NEW_OUTPUT_DIR IBMPlexSans.ttf")
here = P(__file__).resolve().parent
font = P(sys.argv[2]).resolve()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


assert sha(font) == "3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3"
source = here / "solids.xz"
assert sha(source) == "e4a02ee4986d6b49848b52a4e8be6761ca8788cfacc605df6e626e79f6792eed"
t = P(sys.argv[1]).resolve()
t.mkdir(parents=True, exist_ok=False)
A = t / "environment/assets"
for folder in (A, t / "authoring", t / "tests"):
    folder.mkdir(parents=True)
lib = t / "render.so"
sp.run(
    ["gcc", "-O3", "-shared", "-fPIC", str(here / "draw.c"), "-lm", "-o", str(lib)],
    check=True,
)
data = []
with lzma.open(source) as stream:
    for i in range(19):
        v = np.load(stream, allow_pickle=False)
        f = np.load(stream, allow_pickle=False)
        data.append(v[f])
ink = "#18334a"
light = "#d4dfe5"
red = "#bf4529"
teal = "#007d79"
grey = "#506779"


def text(d, x, y, s, n=22, c=ink, a="lm"):
    d.text((x, y), str(s), font=ImageFont.truetype(str(font), n), fill=c, anchor=a)


def canvas(w, h, title):
    im = Image.new("RGB", (w, h), "#fafafa")
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 58), fill=ink)
    text(d, 24, 28, title, 26, "white")
    return im, d


def movie(w, h, fps, sound=None):
    args = [
        os.environ.get("IMAGEIO_FFMPEG_EXE", "ffmpeg"),
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    args += ["-an"] if not sound else ["-i", str(sound), "-c:a", "aac", "-b:a", "384k"]
    return sp.Popen(
        args
        + [
            "-threads",
            "5",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            str(A / "log.mp4"),
        ],
        stdin=sp.PIPE,
    )


draw = c.CDLL(str(lib)).render
draw.argtypes = [
    c.c_int,
    c.c_void_p,
    c.c_int,
    c.c_void_p,
    c.c_void_p,
    c.c_void_p,
    c.c_int,
]
draw.restype = None


def rend(which, phi, theta, n=520, roll=0):
    a, b = np.deg2rad([phi, theta])
    u = np.array([np.cos(a), np.sin(a), 0])
    r = np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])
    W = np.deg2rad(roll)
    R = np.array(
        [[np.cos(W), -np.sin(W), 0], [np.sin(W), np.cos(W), 0], [0, 0, 1]]
    ) @ np.stack([u, np.cross(r, u), r])
    V = np.concatenate([data[i] for i in which]).reshape(-1, 3) @ R.T
    l, h = V.min(0), V.max(0)
    sc = 0.95 * n / (h - l)[:2].max()
    z = np.full((n, n), -1e5, np.float32)
    ids = np.zeros_like(z, "u1")
    L = np.zeros_like(z)
    for i in which:
        tr = np.ascontiguousarray((data[i] @ R.T - (l + h) / 2) * sc + n / 2, dtype="d")
        draw(
            len(tr),
            tr.ctypes.data,
            n,
            z.ctypes.data,
            ids.ctypes.data,
            L.ctypes.data,
            i + 1,
        )
    v = L[:, :, None] * np.array([205, 215, 223])
    v[ids == 0] = [250, 250, 250]
    if marking:
        for j, idx in enumerate([15, 16, 17]):
            v[ids == idx + 1] = L[ids == idx + 1, None] * np.array(
                [[255, 97, 64], [0, 207, 190], [124, 113, 254]][j]
            )
    return Image.fromarray(np.clip(v, 0, 255).astype("u1")), ids, z


marking = False
m = dict(zip("ABCDEFGHJKL", [10, 2, 13, 4, 14, 9, 1, 12, 15, 16, 17]))
other = set(range(19)) - set(m.values())

import functools

pack = lambda x: "".join(sorted(x)) or "-"
rng = np.random.default_rng(94214)
order = "ABCDEFGHJKL"
req = dict(zip("CDEFGHJKL", "AABCCDEHJ"))
access = {
    "A": ["BD", "JG"],
    "B": ["DF", "K"],
    "C": ["FG", "HJ"],
    "D": ["K", "JL"],
    "E": ["CK", "GH"],
    "F": ["L", "JK"],
    "G": ["H", "K"],
    "H": ["L"],
    "J": ["K"],
    "K": [""],
    "L": [""],
}
cost = dict(zip(order, [10, 11, 8, 7, 11, 5, 4, 5, 7, 6, 8]))


def search():
    for _ in range(60000):
        state = set(rng.choice(list(order), 7, False))
        history = [pack(state)]
        flags = {}
        events = []
        inherit = set()
        for j in range(1, 11):
            count = int(rng.choice([1, 2, 2, 3]))
            gone = set(rng.choice(sorted(state), count, False))
            new = set(rng.choice(sorted(set(order) - state), count, False))
            state = state - gone | new
            for i in gone:
                flags.pop(i, None)
                inherit.discard(i)
            for i in sorted(new):
                if i in req:
                    r = req[i]
                    if r not in state:
                        flags[i] = j
                    elif r in flags:
                        flags[i] = flags[r]
                        inherit.add(i)
            history.append(pack(state))
            events.append([pack(gone), pack(new), flags.copy()])
        if not (
            2 <= len(flags) <= 3
            and inherit
            and len(set(flags.values())) >= 2
            and min(flags.values()) <= 5
            and any(req[i] not in state or req[i] not in flags for i in inherit)
        ):
            continue

        @functools.lru_cache(None)
        def solve(stock):
            if not set(flags) & set(stock):
                return [(0, "")]
            paths = []
            for k in stock:
                if any(set(blockers).isdisjoint(stock) for blockers in access[k]):
                    for c, l in solve(stock.replace(k, "")):
                        paths.append((cost[k] + c, k + l))
            return sorted(paths)

        paths = solve(pack(state))
        if not paths:
            continue
        minute, route = paths[0]
        if (
            4 <= len(route) <= 6
            and len(route) >= len(flags) + 2
            and any(
                set(v) != set(route) and c > minute and len(v) <= len(route) + 1
                for c, v in paths
            )
        ):
            return (
                history,
                events,
                flags,
                minute,
                route,
                sorted({(c, pack(v)) for c, v in paths})[:8],
            )
    raise ValueError


history, events, flags, minute, route, options = search()
print(history, events, flags, minute, route, options)
atlas, d = canvas(1440, 1020, "CELL R    /    INSERTS     +     TWO VIEWS PER UNIT")
for j, (k, i) in enumerate(list(m.items())[:8]):
    x = j % 4 * 360
    y = 64 + (j // 4) * 478
    for a, ang in enumerate([(12, 30), (185, -25)]):
        im, _, _ = rend([i], *ang, 223)
        atlas.paste(im, (x + 69, y + 14 + 227 * a))
    text(d, x + 20, y + 36, k, 34, teal)
atlas.save(A / "kit.png")
rend.__globals__["marking"] = True
ref, d = canvas(
    1620, 616, "LOCATION KEY     /     J  ORANGE          K  GREEN          L  VIOLET"
)
for j, ang in enumerate([(96, 26), (265, -24), (0, 58)]):
    im, _, _ = rend(sorted(other | {15, 16, 17}), *ang, 540)
    ref.paste(im, (540 * j, 66))
ref.save(A / "position.png")
rend.__globals__["marking"] = False
video = movie(1280, 712, 10)
poses = []
for j, state in enumerate(history):
    selected = sorted(other | {m[z] for z in state})
    for attempt in range(180):
        p, e = rng.uniform(0, 360), rng.uniform(7, 52)
        ang = [
            (p, e, 640, rng.uniform(-170, 170)),
            (p + rng.uniform(128, 217), -e, 640, rng.uniform(-170, 170)),
        ]
        views = [rend(selected, *a) for a in ang]
        counts = np.maximum(*[np.bincount(v[1].ravel(), minlength=20) for v in views])
        if min(counts[m[l] + 1] for l in state) >= 1600:
            break
    else:
        raise ValueError
    poses.append([ang, {z: int(counts[m[z] + 1]) for z in state}])
    im, d = canvas(
        1280,
        712,
        f"CELL R      /      JOB   {j:02}                                 LEFT   +   RIGHT     /     POST FIT",
    )
    for n, (img, _, _) in enumerate(views):
        im.paste(img, (n * 640, 64))
    video.stdin.write(im.tobytes() * 10)
video.stdin.close()
assert video.wait() == 0
(t / "authoring/events.json").write_text(
    json.dumps(
        dict(history=history, events=events, poses=poses, alternatives=options),
        indent=1,
    )
)
k = pack(flags)
roots = ",".join(str(flags[i]) for i in k)
plan = {i: cost[i] for i in order}

gt = dict(
    rows={"HOLD": [history[-1], k, roots, route, minute]},
    tol=0,
    access=access,
    cost=plan,
    state=history[-1],
    flag=k,
    root=roots,
    best=minute,
)
(t / "tests/gt.json").write_text(json.dumps(gt) + "\n")
expected = json.loads((here / "expected.json").read_text())
mismatched = []
for path, digest in expected.items():
    actual = (
        hashlib.sha256(
            json.dumps(json.loads((t / path).read_text()), sort_keys=True).encode()
        ).hexdigest()
        if path == "authoring/events.json"
        else sha(t / path)
    )
    print(path, actual, actual == digest, flush=True)
    if actual != digest:
        mismatched.append(path)
        print("Expected", digest)
if mismatched:
    raise SystemExit("Hash mismatch. Check the toolchain and encoder.")
