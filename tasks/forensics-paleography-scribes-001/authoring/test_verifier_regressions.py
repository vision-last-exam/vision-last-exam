#!/usr/bin/env python3
"""Verifier regression tests for forensics-paleography-scribes-001 (TASK_DESIGN.md §4.3)."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
EVAL = TASK / "tests" / "evaluate.py"
GT = json.loads((TASK / "tests" / "ground_truth.json").read_text(encoding="utf-8"))


def run_eval(payload: str | bytes | None, symlink: bool = False) -> tuple[int, int, dict]:
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ans = td_p / "answer.json"
        rew = td_p / "reward.txt"
        rep = td_p / "report.json"
        if symlink:
            target = td_p / "target.json"
            target.write_text("{}", encoding="utf-8")
            ans.symlink_to(target)
        elif payload is not None:
            if isinstance(payload, bytes):
                ans.write_bytes(payload)
            else:
                ans.write_text(payload, encoding="utf-8")
        p = subprocess.run([sys.executable, "-I", str(EVAL), str(ans), str(rew), str(rep)], check=False)
        return p.returncode, int(rew.read_text().strip()), json.loads(rep.read_text())


def exact_sub() -> dict:
    return {"assignments": copy.deepcopy(GT["assignments"])}


def main() -> None:
    # 1. Exact GT -> 1
    assert run_eval(json.dumps(exact_sub()))[:2] == (0, 1)

    # 2. Single swap -> 0
    s = exact_sub()
    s["assignments"]["doc_01"], s["assignments"]["doc_02"] = s["assignments"]["doc_02"], s["assignments"]["doc_01"]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 3. Bijection violation (duplicate scribe_id) -> 0
    s = exact_sub()
    s["assignments"]["doc_02"] = s["assignments"]["doc_01"]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 4. Missing key -> 0
    s = exact_sub()
    del s["assignments"]["doc_36"]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 5. Extra key -> 0
    s = exact_sub()
    s["assignments"]["doc_37"] = "scribe_01"
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 6. Extra top-level key -> 0
    s = exact_sub()
    s["extra"] = True
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 7. Non-string / unknown scribe value -> 0
    for bad in (1, None, True, "scribe_37", "scribe_00", "Scribe_01"):
        s = exact_sub()
        s["assignments"]["doc_01"] = bad
        assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 8. Unpaired surrogate in string -> exit 0, reward 0
    raw = json.dumps(exact_sub())
    surr = raw.replace(GT["assignments"]["doc_01"], "\\ud800", 1)
    assert run_eval(surr)[:2] == (0, 0)

    # 9. Duplicate JSON key -> 0
    dup = raw[:-1] + ', "assignments": {}}'
    assert run_eval(dup)[:2] == (0, 0)

    # 10. Whitespace-colliding JSON key -> 0
    ws_dup = raw[:-1] + ', " assignments ": {}}'
    assert run_eval(ws_dup)[:2] == (0, 0)

    # 11. NaN/Infinity constants -> 0
    for tok in ("NaN", "Infinity", "-Infinity"):
        assert run_eval('{"assignments": ' + tok + "}")[:2] == (0, 0)

    # 12. Missing file, empty file, invalid JSON, wrong root, symlink, >1 MiB -> exit 0, reward 0
    assert run_eval(None)[:2] == (0, 0)
    assert run_eval("")[:2] == (0, 0)
    assert run_eval("{bad")[:2] == (0, 0)
    assert run_eval("[]")[:2] == (0, 0)
    assert run_eval(None, symlink=True)[:2] == (0, 0)
    assert run_eval(b" " * 1_048_577)[:2] == (0, 0)

    print("ALL 18 VERIFIER REGRESSION TESTS PASSED!")


if __name__ == "__main__":
    main()
