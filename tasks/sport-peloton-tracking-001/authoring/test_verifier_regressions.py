"""Verifier regressions for sport-peloton-tracking-001 (swaps, Voronoi overlap, 10^350, exact bounds)."""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile

TASK = Path(__file__).resolve().parents[1]
EVAL = TASK / "tests" / "evaluate.py"
GT_PATH = TASK / "tests" / "gt.json"


def run_eval(payload: object) -> tuple[int, dict]:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        ans, rew, rep = d / "answer.json", d / "reward.txt", d / "report.json"
        ans.write_text(json.dumps(payload), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-I", str(EVAL), str(ans), str(rew), str(rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"Verifier exited {proc.returncode}: {proc.stderr}"
        r = int(rew.read_text(encoding="utf-8").strip())
        report = json.loads(rep.read_text(encoding="utf-8"))
        assert r == report["reward"]
        return r, report


def main() -> None:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))
    riders = gt["riders"]
    exact = {
        "riders": {
            k: {"mid_center": list(v["mid_center"]), "final_center": list(v["final_center"])}
            for k, v in riders.items()
        }
    }

    # Baseline exact match passes
    r, rep = run_eval(exact)
    assert r == 1 and rep["checks_passed"] == 28

    # 1. Both close final_center swaps and close mid_center swap must fail
    for u, v, cp in [
        ("rider_04", "rider_05", "final_center"),
        ("rider_07", "rider_12", "final_center"),
        ("rider_08", "rider_12", "mid_center"),
    ]:
        swapped = deepcopy(exact)
        swapped["riders"][u][cp], swapped["riders"][v][cp] = (
            swapped["riders"][v][cp],
            swapped["riders"][u][cp],
        )
        r, rep = run_eval(swapped)
        assert r == 0 and rep["valid"] is True, (u, v, cp, rep)

        # Midpoint collapse sits within 22 px of both targets, must still fail strict Voronoi ownership
        mid = [(a + b) / 2.0 for a, b in zip(riders[u][cp], riders[v][cp])]
        collapsed = deepcopy(exact)
        collapsed["riders"][u][cp] = list(mid)
        collapsed["riders"][v][cp] = list(mid)
        r, rep = run_eval(collapsed)
        assert r == 0 and rep["valid"] is True, ("midpoint", u, v, cp, rep)

    # 2. Point inside 22 px disk of rider_07 but closer to rider_12 must fail
    nudged = deepcopy(exact)
    nudged["riders"]["rider_07"]["final_center"] = [
        0.49 * a + 0.51 * b
        for a, b in zip(riders["rider_07"]["final_center"], riders["rider_12"]["final_center"])
    ]
    r, rep = run_eval(nudged)
    assert r == 0 and rep["valid"] is True

    # 3. Overflow-sized integer (10^350) must return reward=0 with exit code 0
    huge = deepcopy(exact)
    huge["riders"]["rider_01"]["mid_center"][0] = 10**350
    r, rep = run_eval(huge)
    assert r == 0 and rep["valid"] is False

    # 4. Exact inclusive 22.0 px boundary inside own Voronoi cell passes; 22.000001 px fails
    for delta, expected in [(Decimal("22"), 1), (Decimal("22.000001"), 0)]:
        bound = deepcopy(exact)
        x0 = Decimal(str(riders["rider_06"]["mid_center"][0]))
        y0 = Decimal(str(riders["rider_06"]["mid_center"][1]))
        bound["riders"]["rider_06"]["mid_center"] = [float(x0 + delta), float(y0)]
        r, rep = run_eval(bound)
        assert r == expected, (delta, rep)

    print("All sport-peloton-tracking-001 verifier regressions passed.")


if __name__ == "__main__":
    main()
