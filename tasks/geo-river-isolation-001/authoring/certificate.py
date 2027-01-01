"""Check the crossing tolerances and reproduce all isolation sets from the exported maps."""

import importlib.util
from pathlib import Path
import json
from collections import Counter

TASK = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "map_solver", TASK / "solution" / "solve.py"
)
solver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solver)


def check():
    n, m, ports, nodes, links, size, heads, outlet = solver.read(
        TASK / "environment" / "assets"
    )

    def residual(u, v):
        return max(abs(x + y - m) for x, y in zip(u, reversed(v)))

    options = {
        k: sorted(
            (residual(u, v), j)
            for j, v in ports.items()
            if j[0] != k[0] and len(u) == len(v) and residual(u, v) <= 40
        )
        for k, u in ports.items()
        if u
    }
    (positions,) = solver.layouts(n, m, ports)
    stats = Counter()
    for (r, c), (i, a) in positions.items():
        for w, (dr, dc) in enumerate(solver.D):
            d = (w - a) % 4
            if not ports[i, d]:
                continue
            j, b = positions[r + dr, c + dc]
            f = (w + 2 - b) % 4
            err = residual(ports[i, d], ports[j, f])
            assert err <= 40
            stats["max_shift"] = max(stats["max_shift"], err)
            stats["ambiguous_sides"] += len(options[i, d]) > 1
            stats["nearest_strictly_wrong"] += options[i, d][0][0] < err
            stats["exact_pair"] += err == 0
    (robust,) = solver.layouts(n, m, ports, 60)
    assert robust == positions
    joins = list(solver.stitch(positions, ports, nodes))
    assert len(joins) * 2 == len(nodes)
    answer = solver.groups(size, links + joins, heads, outlet, joins)
    assert answer == json.loads((TASK / "tests" / "gt.json").read_text())
    stats.update(
        sheets=n,
        sites=len(heads),
        colored_sides=len(options),
        ink_pixels=size,
        within_links=len(links),
        crossings=len(joins),
        sets=len(answer["basins"]),
        bypasses=len(answer["bypasses"]),
    )
    print(json.dumps(dict(stats), indent=2, sort_keys=True))


if __name__ == "__main__":
    check()
