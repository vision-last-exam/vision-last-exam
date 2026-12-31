"""Make an independent compressed calibration stream for the second estimator."""

import subprocess as sp
import numpy as np
from itertools import pairwise
from related import read_session, available


def compressed(home, meta, directory):
    out = directory / (meta["id"].split("/")[-1] + ".mp4")
    videos, b, q, c = read_session(home, meta)
    times = np.concatenate([np.arange(l, r, 3) for l, r in pairwise(b)])
    good = available(meta, c)[times]
    if out.exists():
        raise FileExistsError(out)
    pipe = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "yuv420p",
        "-s",
        "320x180",
        "-r",
        "10",
        "-i",
        "pipe:0",
        "-an",
        "-map_metadata",
        "-1",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-crf",
        "27",
        "-preset",
        "faster",
        "-pix_fmt",
        "yuv420p",
        str(out),
    ]
    with sp.Popen(pipe, stdin=sp.PIPE) as dst:
        for file in videos:
            args = [
                "ffmpeg",
                "-nostdin",
                "-loglevel",
                "error",
                "-threads",
                "2",
                "-i",
                str(file),
                "-vf",
                r"select=not(mod(n\,3)),setpts=N/10/TB,scale=320:180:flags=area,format=yuv420p",
                "-r",
                "10",
                "-threads",
                "1",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
            sp.run(args, stdout=dst.stdin, check=True)
        dst.stdin.close()
        if dst.wait() != 0:
            raise RuntimeError("training video conversion failed")
    return out, q[times], good
