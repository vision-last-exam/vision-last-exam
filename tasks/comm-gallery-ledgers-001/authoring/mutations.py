"""Independent semantic and structural negative tests for the local grader."""
from copy import deepcopy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from evaluate import grade
truth = json.loads((ROOT / "tests" / "gt.json").read_text())


def probes():
    yield "whitespace alias", {"postings ": truth["postings"]}
    yield "extra key", dict(truth, extra=0)
    yield "empty list", {"postings": []}
    for value in (False, None, True, 1.0, "1", [], {}):
        trial = deepcopy(truth)
        # Choose an actual one, testing Python bool/int equality.
        row = next(row for _, _, g in trial["postings"] for row in g if row[1:] == [1])
        row[1] = value
        yield repr(value), trial
    for n, edit in enumerate((
        lambda rows: rows.reverse(),
        lambda rows: rows.pop(),
        lambda rows: rows.append(rows[0]),
        lambda rows: rows[0][2][0].append(rows[1][2][0][1]),
        lambda rows: rows[0][2][0].__setitem__(0, rows[0][2][0][0] + 1),
        lambda rows: next(g for p, b, g in rows if p == 173 and b == 2).reverse(),
        lambda rows: next(t for p,b,g in rows for t in g if len(t) > 2).reverse(),
    )):
        trial = deepcopy(truth)
        edit(trial["postings"])
        yield f"edit {n}", trial


with tempfile.TemporaryDirectory() as tmp:
    answer = Path(tmp) / "answer.json"
    n = 0
    for name, trial in probes():
        answer.write_text(json.dumps(trial))
        try:
            result = grade(answer, truth)
        except ValueError:
            result = {"reward": 0}
        assert result["reward"] == 0, name
        n += 1
    data = json.dumps(truth).encode()
    for delta in (0, 1):
        answer.write_bytes(data.ljust(1048576 + delta))
        try:
            reward = grade(answer, truth)["reward"]
        except ValueError:
            reward = 0
        assert reward == 1 - delta
    print(n, "negative tests and both size boundaries passed")
