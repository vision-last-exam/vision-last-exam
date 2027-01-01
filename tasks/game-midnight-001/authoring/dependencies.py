"""Enumerate counterfactual cue readings on the fixed wall, without model data."""
import itertools as it
import json
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "solution"))
from solve import states, solve, tiles

cert = json.loads((TASK / "authoring/certificate.json").read_text())
names = sorted(cert)
assert names == sorted({d["seal"] for d in states.values()})


def lock(strips):
    return "".join(str(sum(w * int(v) for w, v in enumerate(column, 1)) % 7)
                   for column in zip(*strips))


def possible(record, case):
    # For a withheld shelf keep only clue inputs that select ONE complete chain.
    data = next(d for d in states.values()
                if d.get("seal") == record["name"] and "pattern" in d)
    hidden = [i for i, v in enumerate(data["pattern"]) if v is None]
    addresses = [record["addresses"]]
    depths = [record["depths"]]
    if case == "free_addresses":
        addresses = list(it.permutations([i for i in hidden if 1 <= i <= 10], 2))
    if case == "free_depths":
        depths = list(it.product(range(1, 5), repeat=2))
    choices = tiles(data)
    result = set()
    for addr, vals in it.product(addresses, depths):
        keep = [s for s in choices if all(int(s[k]) == v for k, v in zip(addr, vals))]
        if len(keep) == 1:
            result.add("".join(keep[0][i] for i in hidden if i not in addr))
    return result


def check():
    reference = solve()
    assert reference == json.loads((TASK / "tests/gt.json").read_text())["code"]
    directions = set()
    orders = set()
    combined = set()
    for reversed_flags in it.product([False, True], repeat=3):
        strips = [cert[name]["inverted_strip" if inv else "strip"]
                  for name, inv in zip(names, reversed_flags)]
        directions.add(lock(strips))
        for order in it.permutations(strips):
            code = lock(order)
            combined.add(code)
            if not any(reversed_flags):
                orders.add(code)
    assert (len(directions), len(orders), len(combined)) == (8, 6, 48)
    results = {"cube_orders": len(directions), "name_orders": len(orders),
               "combined_codes": len(combined)}
    for case in ("all_cues", "free_addresses", "free_depths"):
        strips = {k: possible(dict(cert[k], name=k), case) for k in names}
        codes = {lock(s) for s in it.product(*strips.values())}
        assert reference in codes
        results[case] = {"strips": {k: len(v) for k, v in strips.items()},
                         "distinct_codes": len(codes)}
    assert results["all_cues"]["distinct_codes"] == 1
    assert results["free_addresses"]["distinct_codes"] == 144
    assert results["free_depths"]["distinct_codes"] == 72
    return results


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
