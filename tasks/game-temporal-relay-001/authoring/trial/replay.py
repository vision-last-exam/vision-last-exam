"""Verify the frozen submission and input digests. Only the answer file is scored."""
from pathlib import Path
import hashlib, json, sys

here = Path(__file__).resolve().parent
root = here.parents[1]
sys.path.insert(0, str(root / "tests"))
from evaluate import evaluate


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    r = json.loads((here / "trial.json").read_text())
    for name, digest in r["files"].items():
        assert sha(root / name) == digest, name
    result = evaluate(here / "answer.json")
    assert result == r["report"]
    print("Replayed", result)


if __name__ == "__main__":
    main()
