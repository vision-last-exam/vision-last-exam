"""Exercise both scores through the shell entry point without a model."""

import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
GT = json.loads((TASK / "tests/gt.json").read_text(encoding="utf-8"))
ALL = "ABC"


def suite():
    raw = json.dumps(GT)
    yield raw, ALL, ALL
    yield json.dumps(GT, ensure_ascii=False), ALL, ALL
    yield json.dumps(dict(reversed(list(GT.items()))), indent=2), ALL, ALL
    yield raw.replace('"B"', '"\\u0042"'), ALL, ALL

    # Each change is deliberate. The expected sets are independent of the grader.
    for key, replacement in [
        ("A", GT["A"] + "。"),
        ("A", " \t" + GT["A"] + "\n"),
        ("B", GT["B"].replace(" ", "")),
        ("B", GT["B"].lower()),
        ("B", " ".join(GT["B"].split())),
        ("B", GT["B"].replace(" ", "—")),
        ("C", GT["C"].rstrip(".")),
        ("C", GT["C"].upper()),
        ("C", GT["C"].replace(" ", "\u3000")),
    ]:
        yield json.dumps({**GT, key: replacement}), ALL, ALL.replace(key, "")
    yield json.dumps({
        "A": GT["A"] + "。", "B": GT["B"].replace(" ", ""),
        "C": GT["C"].upper().rstrip("."),
    }), ALL, ""

    for key in ALL:
        for changed in ("", GT[key][1:], GT[key][::-1], GT[key] + "7",
                        GT[key] + "+", GT[key] + "\u200b", "\ud800"):
            matches = ALL.replace(key, "")
            yield json.dumps({**GT, key: changed}), matches, matches
    yield json.dumps({**GT, "B": GT["B"].replace("I", "1")}), "AC", "AC"
    yield json.dumps({**GT, "B": GT["B"].replace("A", "Ａ")}), "AC", "AC"
    yield json.dumps({**GT, "C": GT["C"].replace("e", "é")}), "AB", "AB"
    yield json.dumps({**GT, "B": GT["C"], "C": GT["B"]}), "A", "A"
    yield json.dumps({"A":"?", "B":"?", "C":"?"}), "", ""

    for bad in (None, b"", b" ", b"\xff", "{", "{}", "[]", "null", "NaN",
                "Infinity", "[" * 2200 + "]" * 2200, raw + raw,
                json.dumps(list(GT.values())), raw[:-1]+',"other":"x"}',
                '{"A":"wrong",'+raw[1:], raw[:-1]+',"A":"wrong"}',
                '{"\\u0042":"",'+raw[1:], '{" C ":"",'+raw[1:],
                raw.replace('"A"', '" A"'), raw.replace('"B"', '"b"')):
        yield bad, None, None
    for key in ALL:
        yield json.dumps({k:v for k,v in GT.items() if k != key}), None, None
        for val in (None, True, False, 0, [], GT, float("nan"), float("inf")):
            yield json.dumps({**GT, key: val}), None, None


def main():
    counts = Counter()
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "answer.json"
        log = Path(td) / "log"
        env = dict(os.environ, VLE_WORKSPACE_DIR=td, VLE_LOG_DIR=str(log),
                   VLE_PYTHON=sys.executable)
        for i, (raw, content, strict) in enumerate(suite()):
            path.unlink(missing_ok=True)
            for file in ("reward.txt", "report.json"):
                (log / file).unlink(missing_ok=True)
            if raw is not None:
                path.write_bytes(raw if isinstance(raw, bytes) else raw.encode())
            subprocess.run(["bash", TASK/"tests/test.sh"], check=True, env=env,
                           stdout=subprocess.DEVNULL)
            report = json.loads((log / "report.json").read_bytes())
            expected = int(content == ALL)
            assert report["valid"] == (content is not None), i
            assert report["reward"] == int((log/"reward.txt").read_text()) == expected, i
            assert report["strict"] == int(strict == ALL), i
            assert report["lines"] == ({} if content is None else {
                k: {"content": int(k in content), "strict": int(k in strict)}
                for k in ALL
            }), i
            assert not (log/"reward.json").exists(), i
            counts["invalid" if content is None else "strict" if strict == ALL else
                   "content_only" if content == ALL else "mismatch"] += 1
    print(json.dumps({"passed":sum(counts.values()), **counts}))


if __name__ == "__main__":
    main()
