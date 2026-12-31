"""Read the public inputs and an explicit transcription. No witness ordering needed."""
from pathlib import Path
from collections import Counter
import json
import sys

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
PROMPT = (TASK/'instruction.md').read_text()
Q = [list(map(int,s.split())) for s in PROMPT.split('Queries (157')[1].split('\n\n')[1].splitlines()]
LOG = [0 if v == '?' else int(v) for v in PROMPT.split('Damaged log in')[1].split('\n\n')[1].split()]
LANES = [[] for _ in range(4)]
for i, (p,x,y,r,b) in enumerate(Q):
    LANES[2*(p-1)+int(x+r >= (10839,8035)[p-1])].append(i)
for lane in LANES:
    lane.sort(key=lambda q: (Q[q][2], Q[q][1], q))
END = tuple(map(len,LANES))
START = (0,)*4


def transitions(pos, known, readings):
    for j,n in enumerate(pos):
        if n < END[j]:
            value = readings[LANES[j][n]]
            if known == 0 or value == known:
                yield value, pos[:j]+(n+1,)+pos[j+1:]


def solve(readings, log=LOG):
    assert len(readings)==len(Q)==len(log)==157
    front = [{START:1}]
    for known in log:
        layer = Counter()
        for pos,num in front[-1].items():
            for value,nxt in transitions(pos,known,readings):
                layer[nxt] += num
        if not layer:
            return None
        front.append(layer)
    suffix = {END:1}
    result = []
    for level in range(len(log)-1,-1,-1):
        prev = Counter()
        support = Counter()
        for pos,ways in front[level].items():
            for value,nxt in transitions(pos,log[level],readings):
                if nxt in suffix:
                    prev[pos] += suffix[nxt]
                    support[value] += ways*suffix[nxt]
        if not log[level]:
            assert sum(support.values())==front[-1][END]
            result.append(dict(sorted(support.items())))
        suffix=prev
    assert suffix[START]==front[-1][END]
    return dict(histories=suffix[START],gaps=[list(x)for x in result[::-1]],
                witnesses=result[::-1],prefix_states=sum(map(len,front)))


if __name__=='__main__':
    raw = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else json.loads((HERE/'reference.json').read_text())
    print(json.dumps(solve(raw if isinstance(raw,list) else raw['readings']),indent=1))
