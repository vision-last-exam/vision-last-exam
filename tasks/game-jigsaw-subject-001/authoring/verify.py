"""Check the withheld transformation against four independent gallery reveals."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "environment/assets"
RECORDS = {
    "A": ("13", "b3bb06ddccc1f7e5f3fc5f4102fe4d0d4443814d6ae2539fabca10cb3b86287d"),
    "B": ("19", "4a27b2c432aa7a519e1cad1a4a34e0a14e34e75db6a345224eaa6d17c872b172"),
    "C": ("04", "feaac460d35b3f318f89381de7e5444277102072e31f55a46e1c77655a8a4dbe"),
    "D": ("00", "592563c2add8fbd43967bf93ad3e41558392c1b4534b2253404673efd799a690"),
}


# Artist's caption subjects, transcribed from the uncropped 9 s frames.
# The animal question asks for kind independent of age.
REVEALS = {
    "A": ("rabbit", "154d4152ed2137f489444f5f7d8e771622431f47a819a1fc2d8c7ecb0374e1e7"),
    "B": ("marilyn monroe", "a84e727152fb785f1113ae2400e47df11c4fea65823858a8976f77b9b65a541e"),
    "C": ("albert einstein", "99ecdfbb373e3dcee1f6d9900969e7c357f4fcf9881e98f80537c2ce6e68e46c"),
    "D": ("puppy", "b17c765a4265fd9a53c53148604b37fd5dfb4e4f0314d60a2723c079e41da31c"),
}


def check_joins(moves):
    """Compare physical side pairs, independent of whole-board rotation."""
    slots = np.full((4, 4), -1)
    for i, ((x, y), k) in enumerate(zip(np.reshape(moves["positions"], (16, 2)),
                                       np.ravel(moves["rotations"]))):
        assert slots[y, x] == -1 and 0 <= k <= 3
        slots[y, x] = 4*i + k
    assert (slots >= 0).all()

    def borders(i):
        return int(i % 4 in (0, 3)) + int(i // 4 in (0, 3))

    for j, code in enumerate(slots.flat):
        assert borders(j) == borders(int(code) // 4)

    def pairs(grid, axis):
        flat = grid.swapaxes(axis, 0)
        return set(zip(flat[:-1].ravel(), flat[1:].ravel()))

    for k in range(4):
        aligned = np.rot90(np.arange(16).reshape(4, 4), k)*4 + k
        for axis in (0, 1):
            assert not (pairs(aligned, axis) & pairs(slots, axis)), "retained seam"


def replay(source, cuts, moves):
    result = np.empty_like(source)
    seen = np.zeros(cuts.shape, dtype=bool)
    for i in range(16):
        y, x = divmod(i, 4)
        row, col = np.where(cuts == 17*i)
        u, v = col - x*256, row - y*256
        dx, dy = moves["positions"][y][x]
        k = moves["rotations"][y][x]
        assert 0 <= k <= 3 and 0 <= dx < 4 and 0 <= dy < 4
        for _ in range(k):
            u, v = v, 255 - u
        tx, ty = u + dx*256, v + dy*256
        assert min(tx.min(), ty.min()) >= 0 and max(tx.max(), ty.max()) < 1024
        assert np.all(cuts[ty, tx] == 17*(4*dy+dx))
        assert not seen[ty, tx].any()
        seen[ty, tx] = True
        result[ty, tx] = source[row, col]
    assert seen.all()
    return result


def frame(path, second):
    import imageio_ffmpeg

    data = subprocess.check_output([
        imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-ss", str(second),
        "-i", str(path), "-frames:v", "1", "-vf", "crop=1024:1024:256:256",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ])
    return np.frombuffer(data, np.uint8).reshape(1024, 1024, 3).astype(np.int16)


def main(folder):
    moves = json.loads((ROOT / "authoring/moves.json").read_text())
    cuts = np.asarray(Image.open(ROOT / "authoring/cuts.png"))
    assert {p.name for p in ASSETS.iterdir()} == {f"{key}.png" for key in RECORDS}
    prompt = (ROOT / "instruction.md").read_text().casefold()
    gt = json.loads((ROOT / "tests/gt.json").read_text())
    assert set(gt) == set(RECORDS)
    check_joins(moves)
    public, vocabulary = prompt.split("```text", 1)
    block, tail = vocabulary.split("```", 1)
    labels = [v.strip() for row in block.strip().splitlines() for v in row.split("|")]
    assert len(labels) == len(set(labels)) == 48
    for key, (caption, digest) in REVEALS.items():
        canonical = "dog" if caption == "puppy" else caption
        assert canonical in labels and gt[key].casefold() == canonical
        assert canonical not in public + tail
        path = ASSETS / f"{key}.png"
        assert sha256(path.read_bytes()).hexdigest() == digest
        with Image.open(path) as im:
            assert im.size == (1024, 1024) and im.mode == "RGB"
            assert not im.info and not im.getexif()
    for key, (number, digest) in RECORDS.items():
        movie = folder / f"{number}.mp4"
        assert sha256(movie.read_bytes()).hexdigest() == digest
        source = np.asarray(Image.open(ASSETS / f"{key}.png"), dtype=np.int16)
        result = replay(source, cuts, moves)
        before = np.abs(source - frame(movie, 0)).mean()
        after = np.abs(result - frame(movie, 9)).mean()
        print(f"{key} ({number}): before {before:.4f}, after {after:.4f}")
        assert max(before, after) < 4, "verify the input and the recorded motion"


def source_search(assets, letters="ABCD", free_centers=False):
    """Read only original PNGs. Test the hypothesis that every old join breaks."""
    from itertools import permutations, product

    # Each pose encodes 4 * source cell + CCW quarter-turns.
    corners = [0, 3, 12, 15]
    edges = [1, 2, 4, 7, 8, 11, 13, 14]
    centers = [5, 6, 9, 10]
    # Corner and inner quadrants clockwise from NW, edges clockwise from N.
    face = np.array([0, 0, 0, 1, 3, 0, 1, 1, 3, 3, 2, 1, 3, 2, 2, 2])

    def poses(group):
        p = np.array(list(permutations(group)))
        if group == corners:
            # Factor out four equivalent whole-board rotations.
            p = p[p[:, 0] == 0]
        if free_centers and group == centers:
            turns = np.array(list(product(range(4), repeat=4)))
            return (4*p[:, None, :] + turns).reshape(-1, 4)
        return 4*p + (face[p] - face[group]) % 4

    # Approximate each interlocking piece with a square. Compare RGB along
    # the 24 internal cell borders, with no template or semantic labels.
    cost = np.zeros((2, 64, 64), dtype=np.int64)
    for letter in letters:
        image = np.asarray(Image.open(assets / f"{letter}.png"))
        tiles = image.reshape(4, 256, 4, 256, 3).transpose(0, 2, 1, 3, 4)
        borders = np.array([
            [t[0], t[:, -1], t[-1], t[:, 0]]
            for tile in tiles.reshape(16, 256, 256, 3)
            for t in (np.rot90(tile, k) for k in range(4))
        ], dtype=np.int16)
        for axis, (a, b) in enumerate([(1, 3), (2, 0)]):
            cost[axis] += np.abs(borders[:, None, a] - borders[None, :, b]).sum((2, 3))

    retained = np.zeros_like(cost, dtype=bool)
    for k in range(4):
        grid = np.rot90(np.arange(16).reshape(4, 4), k)*4 + k
        retained[0, grid[:, :-1], grid[:, 1:]] = True
        retained[1, grid[:-1, :], grid[1:, :]] = True

    # At fixed edge placement, corners and center have no mutual contacts.
    # This permits exact minimization without materializing all boards.
    def terms(rows, group, variants):
        ids = edges + group
        losses = np.zeros((len(rows), len(variants)), dtype=np.int64)
        old = np.zeros_like(losses, dtype=bool)
        ids_to_poses = {j: rows[:, i, None] for i, j in enumerate(edges)}
        ids_to_poses.update({j: variants[None, :, i] for i, j in enumerate(group)})
        for j in ids:
            for axis, t in enumerate([j+1, j+4]):
                if t not in ids or (axis == 0 and j % 4 == 3):
                    continue
                if group == centers and j in edges and t in edges:
                    continue  # edge-to-edge joins already counted in the corner term
                a, b = ids_to_poses[j], ids_to_poses[t]
                losses += cost[axis, a, b]
                old |= retained[axis, a, b]
        return losses, old

    c, e, m = map(poses, (corners, edges, centers))
    candidates = []
    total = 0
    for offset in range(0, len(e), 256):
        rows = e[offset:offset+256]
        x, ox = terms(rows, corners, c)
        y, oy = terms(rows, centers, m)
        total += ((~ox).sum(1) * (~oy).sum(1)).sum()
        x[ox] = y[oy] = 10**10
        # Top two per factor suffice for the two lowest complete scores,
        # including ties. Track distinct assignments even for equal costs.
        for i in np.argsort(x.min(1) + y.min(1))[:2]:
            for u, v in product(np.argsort(x[i])[:2], np.argsort(y[i])[:2]):
                if ox[i, u] or oy[i, v]:
                    continue
                pose = np.empty(16, dtype=int)
                pose[corners], pose[edges], pose[centers] = c[u], rows[i], m[v]
                candidates.append((int(x[i, u] + y[i, v]), tuple(pose.tolist())))
    best, runner = sorted(candidates)[:2]
    print(f"{letters}: {len(c)*len(e)*len(m)} rotation classes, {total} with no "
          f"retained joins. Best {best[0]}, second {runner[0]}")
    for loss, pose in (best, runner):
        print("  loss", loss, "source IDs", [v//4 for v in pose], "turns", [v%4 for v in pose])
    if not free_centers and letters == "ABCD":
        x, _ = terms(e, corners, c)
        y, _ = terms(e, centers, m)
        lower = sum(np.count_nonzero(x[:, i, None] + y < best[0]) for i in range(len(c)))
        print("Classes with lower cost if original joins are allowed:", lower)
    return best, runner


def check_search(pose):
    # Compare only after the source-only optimization is complete.
    moves = json.loads((ROOT / "authoring/moves.json").read_text())
    positions = np.asarray(moves["positions"]).reshape(16, 2)
    order = np.argsort(positions @ [1, 4]).reshape(4, 4)
    actual = 4*order + np.ravel(moves["rotations"])[order]
    candidate = np.array(pose).reshape(4, 4)
    for k in range(4):
        rotated = np.rot90(candidate, k)
        if np.array_equal(4*(rotated//4) + (rotated+k) % 4, actual):
            print(f"Recorded motion recovered after {90*k} degrees CCW.")
            return
    raise ValueError("recorded motion differs from the source-only winner")


if __name__ == "__main__":
    if sys.argv[1:] == ["--search"]:
        runs = [source_search(ASSETS, subset) for subset in ("A", "B", "C", "D", "ABCD")]
        runs.append(source_search(ASSETS, free_centers=True))
        assert all(best[0] < runner[0] for best, runner in runs)
        assert len({best[1] for best, _ in runs}) == 1
        print("All six source-only optima agree up to a global quarter-turn.")
        check_search(runs[0][0][1])
    else:
        main(Path(sys.argv[1]))
