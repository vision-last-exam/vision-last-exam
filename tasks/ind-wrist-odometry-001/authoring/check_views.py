"""Review-time cross-session check of decoded thumbnails at all original frames."""

import argparse, hashlib, json
from pathlib import Path
from subprocess import Popen, PIPE
from related import get_training_sets, read_session, available


def run(challenge, library, manifest):
    all_views = set()
    for home, m in [
        (challenge, json.loads(manifest.read_text())),
        *get_training_sets(library),
    ]:
        videos, b, q, c = read_session(home, m)
        keep = available(m, c)
        current = set()
        shared = 0
        for i, src in enumerate(videos):
            cmd = [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-threads",
                "2",
                "-i",
                str(src),
                "-vf",
                "scale=96:54:flags=area,format=gray",
                "-threads",
                "1",
                "-fps_mode",
                "passthrough",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
            with Popen(cmd, stdout=PIPE) as f:
                for ix in range(b[i], b[i + 1]):
                    raw = f.stdout.read(96 * 54)
                    assert len(raw) == 96 * 54
                    if keep[ix]:
                        stamp = hashlib.sha256(raw).digest()
                        if stamp in all_views:
                            shared += 1
                        current.add(stamp)
                assert not f.stdout.read(1)
                assert f.wait() == 0
        print(
            m["id"],
            "included",
            int(keep.sum()),
            "unique thumbnails",
            len(current),
            "exact thumbnail matches against earlier sessions",
            shared,
            flush=True,
        )
        assert not shared
        all_views.update(current)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("challenge", type=Path)
    p.add_argument("library", type=Path)
    p.add_argument(
        "--manifest", type=Path, default=Path(__file__).with_name("sources.json")
    )
    a = p.parse_args()
    run(a.challenge, a.library, a.manifest)
