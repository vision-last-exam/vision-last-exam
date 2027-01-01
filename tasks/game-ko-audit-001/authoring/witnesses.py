"""Generate the five indistinguishable final-board histories for inspection.
Use one common history prefix per board before the next branch."""

import json
import sys
from collections import defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import bit, decode, play


def alternatives():
    seq = decode()
    truth = (0, 0)
    seen = 0
    order = {}
    widths = []
    for i, s in enumerate(seq, 1):
        p = bit(s)
        truth = play(*truth, p)
        order[p] = s
        if seen & p:
            widths.append(i)
        seen |= p
    # Parent links are stored at branch points, not on forced transitions.
    nodes = [None]
    states = {(0, 0, 0): [0]}
    seen = 0
    for i, s in enumerate(seq, 1):
        p = bit(s)
        branch = i in widths
        after = defaultdict(list)
        for (a, b, ban), parents in states.items():
            allowed = (seen if branch else p) & ~(a | b | ban)
            while allowed:
                q = allowed & -allowed
                allowed -= q
                pair = play(a, b, q)
                if pair is None:
                    continue
                u, v = pair
                z = b ^ u
                ko = z if z.bit_count() == 1 and play(u, v, z) == (a, b) else 0
                nxt = after[u, v, ko]
                if branch:
                    nodes.append((parents, order[q]))
                    nxt.append(len(nodes) - 1)
                else:
                    nxt.extend(parents)
        states = after
        seen |= p

    def read(j):
        if not j:
            yield []
            return
        prev, k = nodes[j]
        for node in prev:
            for prefix in read(node):
                yield prefix + [k]

    histories = []
    for (a, b, _), ids in states.items():
        if (a, b) == truth:
            for node in ids:
                histories.extend(read(node))
    actual = [seq[i - 1] for i in widths]
    assert actual in histories and len(histories) == len(set(map(tuple, histories)))
    return {
        "moves": widths,
        "actual": actual,
        "alternatives": [row for row in sorted(histories) if row != actual],
    }


if __name__ == "__main__":
    print(json.dumps(alternatives(), indent=2))
