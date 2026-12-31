"""Record physical build, travel and click contacts before either sensing step."""
import json, math, hashlib, random, sys
from pathlib import Path
from branch import comb

N, H, W = 8, 5, 28
R = 0.44
RECESS = 0.42
TRIP = 0.04
C = math.sqrt((2*R)**2 - 0.54**2) - TRIP
FS = 24000
PERIOD = .80
RADIUS = 5
START = 9.0
CYCLES = 3
SEC = 12


def trims(rng):
    """Make stylized opposed fern fronds on a string of two staggered stems."""
    plates = []
    for k in range(N):
        high = set()
        def bud(x, y):
            if 0 <= x < W and 0 <= y < H:
                high.add((x, y))
        x = rng.randint(0, 2)
        hand = rng.choice([-1, 1])
        while x < W:
            size = rng.choice([3, 4, 4, 5])
            stalk = rng.choice([-1, 0, 1])
            bud(x,2)
            bud(x+1, 2+hand)
            bud(x+2, 2+2*hand)
            if size>=4:
                bud(x+3, 2+hand)
            if size==5:
                bud(x+4,2)
            if stalk:
                bud(x+2, 2-hand)
                bud(x+2+stalk, 2-2*hand)
            hand = -hand
            x += size
        plates.append(sorted(high))
    return plates

def install(seed, trimset):
    rng = random.Random(seed)
    layout = list(range(1, N+1))
    rng.shuffle(layout)
    signed = [a*rng.choice([-1,1]) for a in layout]
    beads = []
    for j, die in enumerate(signed):
        ready = set(trimset[abs(die)-1])
        for v in range(H):
            for u in range(W):
                height = 0 if (u,v) in ready else -RECESS
                x,y=(u,v) if die>0 else (W-1-u,H-1-v)
                beads.append((x,y+j*H,height))
    return signed, beads

def inspect(forks, beads):
    """An individual support follows the highest touching spherical obstacle.
    Find continuous intervals of travel above the trip height by intersecting
    spheres in real 3-space, then merge overlaps per rigid support."""
    events = []
    for i,(a,b,points) in enumerate(forks):
        intervals = []
        for x,y,q in points:
            for u,v,z in beads:
                rad = (2*R)**2 - (v-y)**2 - (C+TRIP-z)**2
                if rad>0:
                    half = math.sqrt(rad)
                    center = x-u
                    intervals.append((center-half, center+half))
        # Merge and convert to elapsed distance along the stroke
        parts=[]
        for l,r in sorted(intervals):
            if not parts or l>parts[-1][1]:
                parts.append([l,r])
            else:
                parts[-1][1]=max(parts[-1][1],r)
        for l,r in parts:
            for left,d in enumerate((r,l)):
                if abs(d)>=RADIUS:
                    continue
                f=math.acos(d/RADIUS)/(2*math.pi)
                for cycle in range(CYCLES):
                    for when,switch in ((f,left),(1-f,1-left)):
                        sample=round(FS*(START+(cycle+when)*PERIOD))
                        events.append([sample,i,switch])
    return sorted(events)

def record(where,dev):
    rng=random.Random(2862 if dev else 9286)
    plates=trims(rng)
    head=comb(rng)
    layout,beads=install(8734 if dev else 149803,plates)
    hits=inspect(head,beads)
    where.mkdir(exist_ok=True)
    log=dict(plates=plates,head=head,layout=layout,contacts=hits,
             motion=dict(radius=RADIUS,start=START,period=PERIOD,cycles=CYCLES))
    payload=json.dumps(log,separators=(',',':'))+'\n'
    (where/'machine.json').write_text(payload)
    print(hashlib.sha256(payload.encode()).hexdigest(),' machine.json')
    (where/'gt.json').write_text(json.dumps({'strips':layout})+'\n')
    print(len(hits),'transitions')

if __name__=='__main__':
    record(Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=='dev')
