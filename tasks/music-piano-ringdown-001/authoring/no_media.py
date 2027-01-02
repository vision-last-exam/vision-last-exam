"""Generate two fixed valid schedules without opening any asset."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]


def schedule(shift):
    return dict(
        runs=[
            [
                [
                    [(j * 2 + k + shift * i) % 32 + 1, (i + j + k) * shift % 16]
                    for k in range(2)
                ]
                for j in range(12)
            ]
            for i in range(12)
        ]
    )


def main():
    text = (root / "instruction.md").read_text()
    assert "twelve trials" in text and "32 consecutive" in text
    assets = root / "environment/assets"
    sidecars = {
        p.name: p.read_text()
        for p in assets.rglob("*")
        if p.suffix.lower() in (".json", ".txt", ".csv")
    }
    assert not sidecars
    results = {}
    for name, pred in [
        ("prompt_order", schedule(0)),
        ("all_sidecars_cyclic", schedule(1)),
    ]:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            out = folder / "answer.json"
            assert not any(folder.iterdir())
            out.write_text(json.dumps(pred))
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    root / "tests/evaluate.py",
                    out,
                    root / "tests/gt.json",
                    folder / "reward",
                    folder / "report",
                ],
                check=True,
            )
            score = json.loads((folder / "report").read_text())
            assert score.pop("trials") and score["valid_format"]
            results[name] = score
    return results


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
