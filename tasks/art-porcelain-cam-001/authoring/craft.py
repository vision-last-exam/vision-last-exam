"""Generate the workshop bill of materials and a witness from the cutting tree, before imaging."""
import sys, random, hashlib, json
from pathlib import Path

WIDTH, HEIGHT = 72,24
STEP = {'U':(0,-1),'D':(0,1),'L':(-1,0),'R':(1,0)}
INV = dict(U='D', D='U', L='R', R='L')

def build(seed):
    r = random.Random(seed)
    # Grow passages for a rigid pair on the angular quotient.
    routes = {(0,23):''}
    cuts = set()
    stack = [(0,23)]
    while stack:
        x,y = stack[-1]
        exits = [(s, ((x+dx)%36,y+dy)) for s,(dx,dy) in STEP.items()
            if 0 <= y+dy < HEIGHT and ((x+dx)%36,y+dy) not in routes]
        if exits:
            s,v = r.choice(exits)
            routes[v] = routes[x,y]+s
            stack.append(v)
            cuts.add(frozenset(((x,y),v)))
        else:
            stack.pop()
    winner = max(range(36), key=lambda i: len(routes[i,0]))
    # Every physical channel is represented at both its nodes.
    slots = [[set() for x in range(WIDTH)] for y in range(HEIGHT)]
    for y in range(HEIGHT):
        for x in range(36):
            for s in 'RD':
                dx,dy = STEP[s]
                if y+dy >= HEIGHT:
                    continue
                e = frozenset(((x,y),((x+dx)%36,y+dy)))
                sides = [0,36] if e in cuts else ([r.choice([0,36])] if r.random()<.58 else [])
                for off in sides:
                    slots[y][x+off].add(s)
                    slots[y+dy][(x+dx+off)%72].add(INV[s])
    for x in (winner,winner+36):
        slots[0][x].add('U')
    parts = []
    edges = []
    for b in range(0,HEIGHT,3):
        for a in range(0,WIDTH,3):
            p = [''.join(sorted(slots[b+j][a+i])) for j in range(3) for i in range(3)]
            parts.append(p)
            edges.append(tuple(s in p[i] for s,ids in zip('UDLR',((0,1,2),(6,7,8),(0,3,6),(2,5,8))) for i in ids))
    # Spread copies of identical boundaries across different subjects.
    subjects = list(range(24))*8
    for _ in range(10000):
        r.shuffle(subjects)
        if len(set(zip(edges, subjects))) == 192:
            break
    else:
        raise RuntimeError('cannot issue distinct panels')
    tray = list(range(192))
    r.shuffle(tray)
    return dict(seed=seed, parts=parts, subjects=subjects, tray=tray, stroke=routes[winner,0]+'U')

if __name__ == '__main__':
    dest = Path(sys.argv[2])
    data = build(int(sys.argv[1]))
    dest.write_text(json.dumps(data, indent=1)+'\n')
    print(hashlib.sha256(dest.read_bytes()).hexdigest(),dest.name, len(data['stroke']))
