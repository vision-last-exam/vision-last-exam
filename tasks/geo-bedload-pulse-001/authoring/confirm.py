"""Check every link from the independent row-pointer representation in the distribution."""

from pathlib import Path
import io, zipfile, csv, json, sys
import numpy as np
from PIL import Image
from scipy.io import loadmat


def check(d, task):
    a = task / "environment" / "assets"
    tracks = loadmat(d / "LFRtrackData-05-19_fr0-865_GT.mat")["trackData"].ravel()
    assert len(tracks) == 866
    seen = set()
    ids = set()
    cohort = {}
    obs = [[] for _ in range(24)]
    points = 0
    for start, rows in enumerate(tracks):
        for i, row in enumerate(rows):
            if row[6]:
                continue
            path = []
            t = start
            r = i
            prev = 0
            while True:
                assert (t, r) not in seen
                seen.add((t, r))
                v = tracks[t][r]
                assert v[2] == 1 and v[6] == prev and v[8] == 3
                path.append((t, v[0], v[1], int(v[3])))
                if v[7] == 0:
                    break
                t += 1
                prev, r = r + 1, int(v[7]) - 1
            # Identity is only a cross-check after traversal.
            assert len({p[-1] for p in path}) == 1 and path[0][-1] not in ids
            ids.add(path[0][-1])
            if path[0][1] <= 917 or path[-1][1] >= 102:
                continue
            entry = next(p for p in path if p[1] < 917)
            leave = next(p for p in path if p[1] < 102)
            if entry[0] >= 130:
                continue
            assert 0 <= entry[0] < leave[0] < 325
            cohort[str(entry[-1])] = [
                [p[0], int(np.rint(p[1])), int(np.rint(p[2]))] for p in (entry, leave)
            ]
            for frame, x, y, key in path:
                if entry[0] <= frame < leave[0]:
                    assert 29 <= y <= 100
                    points += 1
                    if frame % 13 == 0 and 13 <= frame <= 312:
                        obs[frame // 13 - 1].append(float(x))
    assert len(ids) == 141 and len(seen) == sum(map(len, tracks)) and len(cohort) == 12
    assert cohort == json.loads((task / "authoring" / "cohort.json").read_text())
    assert [sorted(q) for q in obs] == json.loads(
        (task / "tests" / "gt.json").read_text()
    )["positions"]
    for n, gate in enumerate(["in", "out"]):
        with open(a / (gate + ".csv")) as stream:
            logs = [[int(v) for v in q.values()] for q in csv.DictReader(stream)]
        assert logs == sorted(p[n] for p in cohort.values())
    print(
        "linked",
        len(seen),
        "tracks",
        len(ids),
        "cohort",
        len(cohort),
        "active",
        points,
        "samples",
        sum(map(len, obs)),
    )
    err = []
    with zipfile.ZipFile(d / "LFRrotIma5et1p5mm41pcent.zip") as z:
        for t in range(325):
            if t % 25 == 0:
                sheet = np.array(
                    Image.open(a / f"strip_{t:03d}.webp").convert("L"), float
                )
                assert sheet.shape == (1800, 1019)
            img = np.array(
                Image.open(
                    io.BytesIO(z.read(f"rotIma5et1p5mm41pcent{232000 + t}.tif"))
                ).convert("L"),
                float,
            )
            err.append(
                np.abs(img[-72:] - sheet[72 * (t % 25) : 72 * (t % 25 + 1)]).mean()
            )
    print(
        "frames", len(err), "mean_gray_error", np.mean(err), "max_frame_mae", max(err)
    )
    assert max(err) < 3


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(__file__).resolve().parents[1])
