"""Inventory, cylindrical seams and the rigid pair of followers."""
import collections

def frame(part):
    return tuple(sum((s in part[i]) << j for j,i in enumerate(indices))
                for s,indices in zip('UDLR',((0,1,2),(6,7,8),(0,3,6),(2,5,8))))

def adjacent(i):
    y,x = divmod(i,24)
    if y:
        yield 0,i-24
    if y<7:
        yield 1,i+24
    yield 2,y*24+(x-1)%24
    yield 3,y*24+(x+1)%24

def inventory(archive, fronts, parts, stats=None):
    """Arc consistency plus singleton inventory and exhaust every remaining branch."""
    edges = [frame(p) for p in parts]
    domains = [{n for n,c in enumerate(fronts) if c==w and
             (i<168 or not edges[n][1])} for i,w in enumerate(archive)]
    def exhaust(d):
        todo = collections.deque(range(192))
        while todo:
            i = todo.popleft()
            a = d[i]
            if not a:
                return
            if len(a)==1:
                for j,b in enumerate(d):
                    if j!=i and not a.isdisjoint(b):
                        d[j] = b-a
                        todo.append(j)
            for k,j in adjacent(i):
                allow = {edges[n][k] for n in a}
                b = {n for n in d[j] if edges[n][k^1] in allow}
                if b!=d[j]:
                    d[j] = b
                    todo.append(j)
        if stats is not None and not stats:
            stats['first'] = sum(len(a)==1 for a in d)
        choices = [(len(a),i) for i,a in enumerate(d) if len(a)>1]
        if not choices:
            p = [next(iter(a)) for a in d]
            vents = [i*3+b for i in range(24) for b in range(3) if 'U' in parts[p[i]][b]]
            if len(vents)==2 and vents[1]-vents[0]==36:
                yield p
            return
        _,i = min(choices)
        for n in sorted(d[i]):
            sub = d.copy()
            sub[i] = {n}
            yield from exhaust(sub)
    yield from exhaust(domains)

def solve(board, pair=True):
    def slot(x,y):
        return board[y//3*24+(x%72)//3][y%3*3+x%3]
    seen = {(0,23)}
    q = collections.deque([(0,23,'')])
    while q:
        x,y,s = q.popleft()
        for ch,dx,dy in [('U',0,-1),('D',0,1),('R',1,0),('L',-1,0)]:
            if ch in slot(x,y) and (not pair or ch in slot(x+36,y)):
                v = (x+dx)%72,y+dy
                if v[1]==-1:
                    return s+ch
                if v not in seen:
                    seen.add(v)
                    q.append((*v,s+ch))
    return None
