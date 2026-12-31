"""Load independent, versioned recordings for the detector. No challenge positions."""

import hashlib
import json
from pathlib import Path
import duckdb
import numpy as np


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read_session(home, meta, verify_video=True):
    for item in meta["files"]:
        if not verify_video and item["path"].startswith("videos/"):
            continue
        p = home / item["path"]
        assert p.stat().st_size == item["bytes"] and sha(p) == item["sha256"], p

    def members(prefix):
        return sorted(
            str(home / u["path"]) for u in meta["files"] if u["path"].startswith(prefix)
        )

    tables = members("data/")
    parts = members("meta/episodes/")
    videos = members("videos/observation.images.top/")
    c = duckdb.connect()
    rows = c.execute(
        '''SELECT "index",episode_index,frame_index,"observation.state" FROM read_parquet(?) ORDER BY "index"''',
        [tables],
    ).fetchall()
    idx = np.asarray([r[:3] for r in rows])
    trajectory = np.array([r[3] for r in rows], dtype=np.float64)
    episodes = c.execute(
        """SELECT episode_index,dataset_from_index,dataset_to_index,"videos/observation.images.top/file_index","videos/observation.images.top/from_timestamp","videos/observation.images.top/to_timestamp" FROM read_parquet(?) ORDER BY episode_index""",
        [parts],
    ).fetchall()
    assert np.array_equal(idx[:, 0], np.arange(len(trajectory)))
    a = 0
    bounds = [0]
    files = [0]
    for i, (tag, l, r, f, t0, t1) in enumerate(episodes):
        if f == len(files):
            files.append(l)
        assert i == tag and a == l and f == len(files) - 1 and r > l
        assert round(t0 * 30) == l - files[f] and round(t1 * 30) == r - files[f]
        assert np.all(idx[l:r, 1] == i) and np.array_equal(
            idx[l:r, 2], np.arange(r - l)
        )
        bounds.append(r)
        a = r
    assert len(videos) == len(files) and a == len(rows)
    files.append(a)
    if "frames" in meta:
        assert meta["frames"] == a and meta["episodes"] == len(episodes)
    c.close()
    return [Path(p) for p in videos], files, trajectory, bounds


def get_training_sets(folder):
    return [
        (folder / m["id"].split("/")[-1], m)
        for m in json.loads(
            Path(__file__).with_name("training_sources.json").read_text()
        )
    ]


def signature(t):
    return hashlib.sha256(np.asarray(t, dtype="<f4").tobytes()).hexdigest()


def available(meta, bounds):
    keep = np.ones(bounds[-1], dtype=bool)
    for i in meta.get("exclude_takes_one_based", []):
        assert 0 < i < len(bounds)
        keep[bounds[i - 1] : bounds[i]] = False
    return keep


def distinct(challenge, library, manifest, n):
    """Offline exclusion check only. Returns no poses or labels to the solver."""
    sets = [(challenge, json.loads(manifest.read_text()))] + get_training_sets(library)[
        :n
    ]
    states = set()
    names = set()
    episodes = set()
    positions = set()
    for home, m in sets:
        _, _, q, c = read_session(home, m, verify_video=False)
        assert m["id"] not in names
        names.add(m["id"])
        coords = np.ascontiguousarray(q, dtype="<f4").view("V56").reshape(-1)
        mask = available(m, c)
        raw = len(states & set(coords.tolist()))
        now = set(coords[mask].tolist())
        arm = (
            np.ascontiguousarray(q[mask][:, [0, 1, 2, 7, 8, 9]], dtype="<f4")
            .view("V24")
            .ravel()
        )
        proximal = set(arm.tolist())
        shared_proximal = positions & proximal
        overlap = states & now
        ev = [signature(q[l:r]) for l, r in zip(c, c[1:])]
        print(
            m["id"],
            "frames",
            len(q),
            "takes",
            len(c) - 1,
            "before exclusion",
            raw,
            "included frames",
            int(mask.sum()),
            "included takes",
            len(c) - 1 - len(m.get("exclude_takes_one_based", [])),
            "shared proximal rows",
            len(shared_proximal),
            "shared complete state rows",
            len(overlap),
            "session fingerprint",
            signature(q),
        )
        assert not overlap and not shared_proximal and not (episodes & set(ev))
        episodes.update(ev)
        positions.update(proximal)
        assert len(set(ev)) == len(c) - 1
        states.update(now)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("challenge", type=Path)
    parser.add_argument("library", type=Path)
    parser.add_argument(
        "--manifest", type=Path, default=Path(__file__).with_name("sources.json")
    )
    parser.add_argument("--sessions", type=int, default=2)
    args = parser.parse_args()
    distinct(args.challenge, args.library, args.manifest, args.sessions)
