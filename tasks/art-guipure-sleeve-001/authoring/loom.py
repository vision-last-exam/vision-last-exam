"""Design the uncut fabric, trace its draw cord routes and log before imaging."""
import collections, json, random, sys, hashlib
from pathlib import Path

def build(seed):
    rng = random.Random(seed)
    count = 96
    # Mapping on clockwise face points. External terminal = negative.
    joint = {}
    couplers = [[None] * 4 for _ in range(count)]
    log = []
    for i in range(count):
        for side, nbr in [(1, i + 1 if i % 12 < 11 else i - 11), (2, i + 12)]:
            if nbr >= count:
                continue
            opp = (side + 2) % 4
            q, p = i * 4 + side, nbr * 4 + opp
            joint[p], joint[q] = q, p
            order = rng.sample(range(12), 12)
            a, b = [], []
            for x,y,z,w in zip(*[iter(order)] * 4):
                a.extend([(x, y), (z, w)])
                b.extend([(11-y, 11-z), (11-w, 11-x)])
                log.append([[q, x], [q, y], [p, 11-y], [p, 11-z],
                            [q, z], [q, w], [p, 11-w], [p, 11-x]])
            couplers[i][side] = a
            couplers[nbr][opp] = b
    core = [rng.randrange(3) + 1 for _ in range(count)]
    nxt = {}
    for i,c in enumerate(core):
        a,b = [r for r in range(1,4) if r != c]
        for x,y in [(0,c),(a,b)]:
            nxt[4*i+x], nxt[4*i+y] = 4*i+y, 4*i+x
    # Trace from each outside mouth first, then the remaining closed cycles.
    paths = {'open':[], 'closed':[]}
    seen = set()
    for port in sorted(nxt, key=lambda a: a in joint):
        if port in seen:
            continue
        parts = []
        end = port
        while end not in seen:
            other = nxt[end]
            parts.append([end,other])
            seen.update((end,other))
            if other not in joint:
                break
            end = joint[other]
        paths['open' if other not in joint else 'closed'].append(parts)
    units = []
    for i in rng.sample(range(count),count):
        k = rng.randrange(4)
        sides = couplers[i][k:] + couplers[i][:k]
        units.append(dict(original=i, north=k, sides=sides, center=(nxt[4*i+k]-k)%4))
    return dict(seed=seed, ring_log=log, core=core, paths=paths, units=units)

def save(root,seed):
    record = build(seed)
    sizes = {k:sorted(map(len,p)) for k,p in record['paths'].items()}
    for name,data in [('fabric', record),('gt',sizes)]:
        out = Path(root, name+'.json')
        out.write_text(json.dumps(data,separators=(',',':'))+'\n')
        print(out.name, hashlib.sha256(out.read_bytes()).hexdigest())

if __name__ == '__main__':
    save(sys.argv[1],int(sys.argv[2]))
