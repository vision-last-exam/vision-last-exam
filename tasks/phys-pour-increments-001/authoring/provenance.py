"""Recreate the manifest assignment without any decoder or access to source media."""

import json
from pathlib import Path
import sys

from schedule import frame, schedule


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(config, csv_path):
    plan = schedule(csv_path)
    cameras = config["camera"]
    lookup = {m["filename"]: (int(k), m["frames"]) for k, m in cameras.items()}
    names = {row[0] for rows in plan.values() for row in rows}
    require(
        len(cameras) == len(lookup) == 19 and lookup.keys() == names, "capture pool"
    )

    def resolve(rows):
        for name, *pcts in rows:
            k, n = lookup[name]
            yield [k, *(frame(n, f) for f in pcts)]

    refs = list(resolve(plan["references"]))
    queries = list(resolve(plan["queries"]))
    require(refs == config["reference"], "calibration membership, order or center")
    require(
        queries == [q[:3] for q in config["questions"]],
        "question membership, order or centers",
    )
    require(
        len({q[0] for q in queries}) == 12 and len({q[0] for q in refs}) == 7,
        "missing pour",
    )
    require(not {q[0] for q in queries} & {q[0] for q in refs}, "overlapping sessions")


def negative_controls(config):
    from copy import deepcopy

    for key, i in [("reference", 1), ("questions", 1), ("questions", 2)]:
        bad = deepcopy(config)
        bad[key][0][i] += 1
        yield bad
    for key in ["reference", "questions"]:
        bad = deepcopy(config)
        bad[key].pop()
        yield bad
        bad = deepcopy(config)
        bad[key].reverse()
        yield bad
    bad = deepcopy(config)
    bad["questions"][0][0] = config["reference"][0][0]
    yield bad


if __name__ == "__main__":
    conf = json.loads(Path(__file__).with_name("captures.json").read_text())
    path = Path(sys.argv[1])
    verify(conf, path)
    n = 0
    for altered in negative_controls(conf):
        try:
            verify(altered, path)
        except ValueError:
            n += 1
        else:
            raise RuntimeError("modified manifest accepted")
    print(f"19/19 recordings assigned. All {n} altered manifests rejected.")
