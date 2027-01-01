"""Run the packaged verifier and attribute its result to the scored components."""

import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile

task = Path(__file__).resolve().parents[1]


def breakdown(path):
    old = sys.argv
    with tempfile.TemporaryDirectory() as scratch:
        d = Path(scratch)
        try:
            sys.argv = [
                "evaluate.py",
                "--gt",
                str(task / "tests/gt.json"),
                "--pred",
                str(path),
                "--reward",
                str(d / "reward"),
                "--report",
                str(d / "report"),
            ]
            with contextlib.redirect_stdout(io.StringIO()):
                ns = runpy.run_path(str(task / "tests/evaluate.py"))
        finally:
            sys.argv = old
        report = json.loads((d / "report").read_bytes())
        if "error" in report:
            raise ValueError(report["error"])
        gt, q, cmp = ns["gt"], ns["q"], ns["compare"]
        parts = {}
        for k in gt:
            if k == "overlaps":
                for keys, name in [
                    (("player", "partner"), "overlap identities"),
                    (("frame", "root", "dx", "dy"), "overlap registration"),
                    (
                        (
                            "height",
                            "width",
                            "mirrored",
                            "phase_x",
                            "phase_y",
                            "kernel_x",
                            "kernel_y",
                        ),
                        "thumbnail parameters",
                    ),
                ]:
                    parts[name] = (
                        sum(
                            cmp(row[key], q[k][p][key])
                            for p, row in gt[k].items()
                            for key in keys
                        ),
                        len(keys) * len(gt[k]),
                    )
            else:
                parts[k] = (
                    cmp(gt[k], q[k]),
                    1 if k == "radiance" else cmp(gt[k], gt[k]),
                )
        assert sum(a for a, b in parts.values()) == report["matched"]
        assert sum(b for a, b in parts.values()) == report["total"]
        return dict(
            reward=int((d / "reward").read_text()),
            components={k: dict(errors=b - a, checks=b) for k, (a, b) in parts.items()},
            radiance_psnr_db=report["psnr_db"],
        )


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("Provide one or more answer.json files.")
    print(json.dumps([breakdown(Path(name)) for name in sys.argv[1:]], indent=2))
