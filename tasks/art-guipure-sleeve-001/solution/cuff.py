"""Candidate relations, complete assembly and passage accounting."""
import numpy as np
N,M=12,8
def mate_matrix(p):
    # p[r] is a matching of tips in clockwise order as tuples.
    table=np.empty((len(p),12),dtype=int)
    for i,pairs in enumerate(p):
        for x,y in pairs:
            table[i,x]=y
            table[i,y]=x
    return table

def matches(table,proposals):
    # Unite the two matchings in seam order. The product goes two
    # steps around each alternating component. Order exactly two at
    # EVERY port, not globally, means that every component has size four.
    indices=[(e,x) for e,pp in enumerate(proposals) if pp is not None for x in pp]
    q,rows=np.array(indices).T
    p=table[rows]
    rev=11-p[:,::-1]
    valid=np.zeros((384,384),bool)
    for a in range(0,len(p),40):
        y=p[a:a+40,None,:]
        p1=np.take_along_axis(y,rev[None,:,:],axis=2)
        p2=np.take_along_axis(rev[None,:,:],y,axis=2)
        r,c=np.nonzero(((p1==p2)&(y!=rev[None,:,:])).all(2))
        valid[q[a+r],q[c]]=1
    return valid
def solve(edge,hem,limit=2,relax=0):
    count=0
    # States equal 4*panel + side facing north. Remove translations
    # and the 180-degree turnover in the unrolled drawing by anchoring.
    top=int(np.flatnonzero(hem)[0])
    def rot(t,a):return (t//4)*4+(t+a)%4
    domains=[sum(1<<int(rot(t,d)) for t in np.flatnonzero(hem)) for d in [0,2]]
    mid=(1<<384)-1
    for t in np.flatnonzero(hem):
        mid &= ~(15<<(4*(int(t)//4)))
    avail=[domains[0]]*N+[mid]*(N*(M-2))+[domains[1]]*N
    avail[0]=1<<top
    step=[[sum(1<<int(rot(q,2-a)) for q in np.flatnonzero(edge[u])) for u in range(384)] for a in range(4)]
    neighbors=[]
    for t in range(M*N):
        i,j=divmod(t,N)
        neighbors.append([(a,v) for a,v in enumerate((t-N,i*N+(j+1)%N,t+N,i*N+(j-1)%N)) if 0<=v<M*N])
    result=[-1]*96
    found=[]
    def walk(todo,spare,skip):
        nonlocal count
        count+=1
        if not todo:
            if result not in found:found.append(result.copy())
            return
        t=min(todo,key=lambda u:(avail[u]&spare).bit_count())
        choices=avail[t]&spare
        while choices and len(found)<limit:
            bit=choices&-choices
            choices-=bit
            x=bit.bit_length()-1
            result[t]=x
            used=spare & ~(15<<(x//4*4))
            change=[]
            for a,v in neighbors[t]:
                if result[v]!=-1 or frozenset((t,v)) in skip:continue
                change.append((v,avail[v]))
                avail[v]&=step[a][rot(x,a)]
                if not (avail[v]&used):break
            else:
                walk(todo-{t},used,skip)
            for v,old in change:avail[v]=old
            result[t]=-1
    if not relax:
        walk(set(range(96)),(1<<384)-1,set())
    else:
        import itertools
        seams=[frozenset((t,v)) for t,lst in enumerate(neighbors) for a,v in lst if t<v]
        for skip in itertools.combinations(seams,relax):
            walk(set(range(96)),(1<<384)-1,set(skip))
            if len(found)>=limit:break
    return found,count

def cord(plan,centers):
    # Count the vertices of each connected component of *passages*,
    # in contrast to a one-end-at-a-time traversal.
    neighbor=[set() for _ in range(192)]
    panel=[]
    for t,x in enumerate(plan):
        slots=[int((j+x%4)%4 not in [0,centers[x//4]])+2*t for j in range(4)]
        panel.append(slots)
    for t,p in enumerate(panel):
        for side,r in [(1,(t//12)*12+(t+1)%12),(2,t+12)]:
            if r<96:
                u,v=p[side],panel[r][(side+2)%4]
                neighbor[u].add(v)
                neighbor[v].add(u)
    out={'open':[],'closed':[]}
    seen=set()
    for start in range(192):
        if start in seen:continue
        group={start}
        stack=[start]
        while stack:
            for g in neighbor[stack.pop()]-group:
                group.add(g)
                stack.append(g)
        seen.update(group)
        out['closed' if all(len(neighbor[g])==2 for g in group) else 'open'].append(len(group))
    return {k:sorted(v) for k,v in out.items()}
