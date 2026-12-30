"""Physical build record in the cabinet maker's coordinates."""
from random import Random
import sys
import json

N = 24

def build(seed):
    r = Random(seed)
    order = []
    for k in r.sample(range(16), 12):
        order += [k, 31-k]
    r.shuffle(order)
    cards = r.sample(order, N)
    parts = [[int(a) for a in f'{value:05b}'] for value in order]
    controls = [[0, 1]] + [[r.randrange(N), r.choice([-1, 1])] for _ in range(4)]
    assembly = []
    for i, (offset, direction) in enumerate(controls):
        # Stations numbered by positive physical angle clockwise from the crown.
        wheel = [None]*N
        for tick, job in enumerate(parts):
            theta = 15 * (offset + tick*direction)
            wheel[(-theta // 15) % N] = job[i]
        sign = r.choice([-1, 1])
        assembly.append(dict(stations=wheel,
                             strokes=[sign*n for n in r.sample([3,3,4,4,5,5],6)]))
    for carrier in assembly:
        carrier["first_half"]=r.choice([-1, 1])
    return dict(seed=seed, shifts=controls[1:], carriers=assembly,
                performance=order, suite=cards)

if __name__ == '__main__':
    seed = {'control':18617, 'test':982631}[sys.argv[1]]
    print(json.dumps(build(seed), indent=1))
