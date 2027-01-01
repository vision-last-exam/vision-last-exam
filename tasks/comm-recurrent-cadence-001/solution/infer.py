"""A worked collation from the 240 line endings. The reading ledger is the transcription step."""

from pathlib import Path
import json, itertools, sys
from PIL import Image


def solve(d):
    ledger = json.loads(Path(__file__).with_name("readings.json").read_text())
    for letter in "ABC":
        with Image.open(d / (letter + ".webp")) as pic:
            pic.verify()
    pairs = []
    for a, b in itertools.combinations(sorted(ledger), 2):
        first, second = ledger[a]
        if first and second and first != second and [second, first] == ledger[b]:
            other = {
                k
                for k, v in ledger.items()
                if k not in [a, b] and v in (ledger[a], ledger[b])
            }
            if not other:
                continue
            print(a, ledger[a], b, ledger[b], "also at", sorted(other))
            pairs.append([a, b])
    return dict(links=pairs)


if __name__ == "__main__":
    d = Path(sys.argv[1])
    answer = solve(d)
    print(answer)
    if "--write" in sys.argv:
        (d / "answer.json").write_text(json.dumps(answer) + "\n")
