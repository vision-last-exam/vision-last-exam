"""Record the physical drive work before any imaging."""
import json, pathlib, random, sys

def simulate(key):
    r = random.Random(key)
    actors = [(i,j) for i in range(32) for j in range(32)]
    old, new = actors[:], actors[:]
    r.shuffle(old)
    r.shuffle(new)
    cast = {pair:r.randint(1,5) for pair in new}
    load = [0]*8
    diary = []
    for key in old:
        h = [r.randrange(2) for _ in load]
        h.append(h[0])
        sign = [b-a for a,b in zip(h,h[1:])]
        work = [(cast[key]+2)*d for d in sign]
        for i,d in enumerate(work):
            load[i] += d
        diary.append([*key,h,sign,work])
    maxload = max(map(abs,load))
    return dict(old=diary, new=[[*pair,cast[pair]] for pair in new],
                effort=load, result=dict(peak=maxload, strokes=[i+1 for i,d in enumerate(load) if abs(d)==maxload]))

if __name__ == '__main__':
    dest = pathlib.Path(sys.argv[2])
    dest.mkdir(parents=True,exist_ok=True)
    obj = simulate(int(sys.argv[1]))
    for name,v in [('ledger',obj),('gt',obj['result'])]:
        (dest/(name+'.json')).write_text(json.dumps(v,separators=(',',':'))+'\n')
