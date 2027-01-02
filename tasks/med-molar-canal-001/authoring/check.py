"""Check integer distance boundaries and deterministic null submissions."""
import copy
import importlib.util
import json
from pathlib import Path
import random

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('judge', root / 'tests/evaluate.py')
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)
oracle = json.loads((root / 'solution/reference.json').read_text())
gt = json.loads((root / 'tests/gt.json').read_text())
assert judge.grade(oracle, gt) == 1
for n in range(1,100):
    for tol in [2,4]:
        assert judge.within_upper((n+tol)**2,n*n,tol)
        assert not judge.within_upper((n+tol)**2+1,n*n,tol)
for side,row in oracle.items():
    for k,pair in row.items():
        for incorrect in [None, True, -1, 128, 1.0, '5', [1]]:
            bad = copy.deepcopy(oracle)
            bad[side][k][0][0] = incorrect
            assert judge.grade(bad,gt) == 0
        for bad_pair in [pair[::-1], [[0,0,0]], pair + [None]]:
            bad = copy.deepcopy(oracle)
            bad[side][k] = bad_pair
            if bad_pair == pair[::-1] and gt[side][k]['d2'] <= 100:
                # Close surfaces may share a tolerance region.
                continue
            assert judge.grade(bad,gt) == 0
        bad = copy.deepcopy(oracle)
        del bad[side][k]
        assert judge.grade(bad,gt) == 0
        bad[side][k+' '] = pair
        assert judge.grade(bad,gt) == 0
for side in oracle:
    bad = copy.deepcopy(oracle)
    bad[side+' '] = bad[side]
    assert judge.grade(bad,gt) == 0
print('Per-tooth mutations and exact inclusive distance boundaries passed')
names = sorted(set(p.stem.split('_')[0] for p in (root/'environment/assets').glob('*.png')))
assert names == sorted(gt)
for name, guess in [('prompt', sorted(oracle)), ('file names', names)]:
    blind = {s:{str(i):[[64,96,80],[64,96,70]] for i in
                (range(36,39) if s[1]=='L' else range(46,49))} for s in guess}
    print(name,judge.grade(blind,gt))
    assert judge.grade(blind,gt)==0
rng = random.Random(39014)
hits = 0
for _ in range(10000):
    # Grant the true inventory. Draw both endpoints uniformly and independently.
    blind = {s:{k:[[rng.randrange(n) for n in (128,192,160)] for _ in range(2)]
                for k in row} for s,row in gt.items()}
    hits += judge.grade(blind,gt)
print('Uniform point guesses with true inventory',hits,'/ 10000')
assert hits==0
