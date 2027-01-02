"""Repeat the camera draws after freezing the solver, retaining every event."""

from pathlib import Path
import tempfile
from unittest.mock import patch
import json
import sys
from scipy.io import wavfile
import experiment as exp
from streams import stream

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
sys.path.insert(0, str(root / "tests"))
import decode as d  # noqa: E402
from evaluate import grade  # noqa: E402


def main():
    # Fresh Poisson processes for both detectors. Nothing else changes.
    def repeat(index):
        return stream(1000 + index if index in (8, 10) else index)

    _, pcm = wavfile.read(root / "environment/assets/bank.wav")
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)
        with patch.object(exp, "stream", side_effect=repeat):
            exp.generate(pcm.reshape(32, 1600), out)
        ref = out / "gt.json"
        assert ref.read_bytes() == (root / "tests/gt.json").read_bytes()
        truth = json.loads(ref.read_bytes())["runs"]
        ref.unlink()
        files = ["bank.wav", "decay.avi", "power.png"]
        assert sorted(p.name for p in out.iterdir()) == files
        assert all(
            (out / name).read_bytes()
            != (root / "environment/assets" / name).read_bytes()
            for name in files[1:]
        )
        res = grade(d.solve(out)["runs"], truth)
        return dict(
            streams=[1008, 1010],
            points=res["correct_points"],
            complete_trials=res["correct_runs"],
            reward=res["reward"],
        )


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
