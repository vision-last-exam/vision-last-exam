#!/usr/bin/env python3
"""Verifier regression tests for forensics-paleography-scribes-001 v4 (TASK_DESIGN.md §4.3)."""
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
    return {"groups": copy.deepcopy(GT["groups"])}


def main() -> None:
    # 1. Exact GT -> 1
    rc, rw, rep = run_eval(json.dumps(exact_sub()))
    assert (rc, rw) == (0, 1) and rep["exact_groups_matched"] == 36 and rep["adjusted_rand_index"] == 1.0

    # 2. Permuted group order AND reversed intra-group folio order -> still 1 (permutation-invariant!)
    s = exact_sub()
    s["groups"] = [list(reversed(g)) for g in reversed(s["groups"])]
    assert run_eval(json.dumps(s))[:2] == (0, 1)

    # 3. Single false merge (merging two groups) -> 0
    s = exact_sub()
    s["groups"] = [s["groups"][0] + s["groups"][1]] + s["groups"][2:]
    rc, rw, rep = run_eval(json.dumps(s))
    assert (rc, rw) == (0, 0) and rep["valid"] is True and rep["false_merges"] > 0

    # 4. Single false split (splitting one multi-folio group) -> 0
    s = exact_sub()
    mi = next(i for i, g in enumerate(s["groups"]) if len(g) >= 2)
    g = s["groups"].pop(mi)
    s["groups"].extend([[g[0]], g[1:]])
    rc, rw, rep = run_eval(json.dumps(s))
    assert (rc, rw) == (0, 0) and rep["valid"] is True and rep["false_splits"] > 0

    # 5. Single swap between two groups -> 0
    s = exact_sub()
    s["groups"][0][0], s["groups"][1][0] = s["groups"][1][0], s["groups"][0][0]
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 6. All singletons -> 0 (valid partition, exact_groups_matched == 12)
    s = {"groups": [[f"folio_{i:02d}"] for i in range(1, 73)]}
    rc, rw, rep = run_eval(json.dumps(s))
    assert (rc, rw) == (0, 0) and rep["valid"] is True and rep["exact_groups_matched"] == 12

    # 7. All in one group -> 0
    s = {"groups": [[f"folio_{i:02d}" for i in range(1, 73)]]}
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 8. Duplicate folio across groups -> 0 (invalid)
    s = exact_sub()
    s["groups"][1].append(s["groups"][0][0])
    rc, rw, rep = run_eval(json.dumps(s))
    assert (rc, rw) == (0, 0) and rep["valid"] is False

    # 9. Duplicate folio within a group -> 0 (invalid)
    s = exact_sub()
    s["groups"][0].append(s["groups"][0][0])
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 10. Missing folio -> 0
    s = exact_sub()
    s["groups"][-1].pop()
    if not s["groups"][-1]:
        s["groups"].pop()
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 11. Empty inner group -> 0
    s = exact_sub()
    s["groups"].append([])
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 12. Extra unknown folio -> 0
    s = exact_sub()
    s["groups"].append(["folio_73"])
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 13. Extra top-level key -> 0
    s = exact_sub()
    s["extra"] = 1
    assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 14. Wrong element types -> 0
    for bad in (1, None, True, ["folio_01"], "folio_00", "Folio_01"):
        s = exact_sub()
        s["groups"][0][0] = bad
        assert run_eval(json.dumps(s))[:2] == (0, 0)

    # 15. Wrong groups type (empty list / dict / string) -> 0
    for bad in ([], {}, "folio_01", None):
        assert run_eval(json.dumps({"groups": bad}))[:2] == (0, 0)

    # 16. Unpaired surrogate -> exit 0, reward 0
    raw = json.dumps(exact_sub())
    surr = raw.replace("folio_01", "\\ud800", 1)
    assert run_eval(surr)[:2] == (0, 0)

    # 17. Duplicate JSON key -> 0
    dup = raw[:-1] + ', "groups": []}'
    assert run_eval(dup)[:2] == (0, 0)

    # 18. Whitespace-colliding JSON key -> 0
    ws_dup = raw[:-1] + ', " groups ": []}'
    assert run_eval(ws_dup)[:2] == (0, 0)

    # 19. NaN / Infinity constants -> 0
    for tok in ("NaN", "Infinity", "-Infinity"):
        assert run_eval('{"groups": ' + tok + "}")[:2] == (0, 0)

    # 20. Missing file, empty file, invalid JSON, wrong root, symlink, >1 MiB -> exit 0, reward 0
    assert run_eval(None)[:2] == (0, 0)
    assert run_eval("")[:2] == (0, 0)
    assert run_eval("{bad")[:2] == (0, 0)
    assert run_eval("[]")[:2] == (0, 0)
    assert run_eval(None, symlink=True)[:2] == (0, 0)
    assert run_eval(b" " * 1_048_577)[:2] == (0, 0)

    print("ALL 20 VERIFIER REGRESSION TEST SUITES PASSED!")


if __name__ == "__main__":
    main()
