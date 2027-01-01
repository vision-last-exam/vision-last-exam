"""Replay each shuffle and cross-check slot permutations against world positions."""
import json
from pathlib import Path

import numpy as np

from planner import _plan_10cup_3d_hopping


def audit(clip, seed, dual):
    grid = np.linspace(-3.60, 3.60, 10)
    starts = [0, 4, 5, 9] if dual else [0, 9]
    events = []
    positions, target, final, count = _plan_10cup_3d_hopping(
        10, grid.tolist(), 36, 402, 0.25, 0.78, 0.48, starts, seed, events
    )
    print(f"{clip}: {count} swaps, target starts at {target + 1}")
    slots = list(range(10))
    free = [36] * 10
    trace = []
    for first, last, a, b, left, right in events:
        assert first >= max(free[a], free[b]) and last <= 402
        assert (slots[a], slots[b]) == (left, right)
        assert np.allclose(positions[first, [a, b], 0], grid[[left, right]])
        assert np.allclose(positions[last, [a, b], 0], grid[[right, left]])
        free[a] = free[b] = last
        slots[a], slots[b] = right, left
        if target in (a, b):
            old, new = (left, right) if a == target else (right, left)
            trace.append((min(left, right) + 1, max(left, right) + 1))
            print(f"  frames {first:3}-{last:3}  {old + 1} -> {new + 1}")
    assert len(events) == count
    assert sorted(slots) == list(range(10))
    assert np.allclose(positions[402, :, 0], grid[slots])
    assert np.allclose(positions[402, :, 1:], 0)
    assert slots[target] + 1 == final
    print(f"  {len(trace)} target exchanges: {trace}")
    return final


if __name__ == "__main__":
    result = {"v4_vid_01": audit("v4_vid_01", 12101, False),
              "v4_vid_02": audit("v4_vid_02", 12202, True)}
    assert result == json.loads((Path(__file__).resolve().parents[1] / "tests/gt.json").read_text())
    print(result)
