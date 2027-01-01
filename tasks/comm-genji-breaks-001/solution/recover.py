"""Transcription-assisted oracle. No target answer triples are stored here."""
import json
from pathlib import Path
import sys
import unicodedata


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if c not in "\u3099\u309a")


def windows(leaves):
    for p, columns in enumerate(leaves, 1):
        for c, (start, end) in enumerate(zip(columns, columns[1:]), 1):
            for k in range(3, 8):
                yield [p, c, k], start[-k:] + end[:10-k]


def solve(readings):
    options = list(windows(readings["leaves"]))
    result = {}
    for q, source in enumerate(readings["quotes"], 1):
        hits = [pos for pos, text in options if fold(source) == fold(text)]
        if len(hits) != 1:
            raise ValueError(f"Q{q} has {len(hits)} alignments")
        result[str(q)] = hits[0]
    return result


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("readings.json").read_text())
    (Path(sys.argv[1]) / "answer.json").write_text(json.dumps(solve(data)) + "\n")
