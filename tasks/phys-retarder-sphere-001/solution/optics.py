"""Blind reconstruction. Window actions are proper signed permutations."""
from itertools import combinations
import numpy as np
from scipy.spatial.transform import Rotation

group=Rotation.create_group('I').as_matrix()
rays=group @ (np.array([50,97,100])/np.linalg.norm([50,97,100]))
tangent=group @ (np.array([-97,50,0])/np.linalg.norm([97,50]))
poles=Rotation.create_group('I').as_rotvec()
poles=poles[np.isclose(np.linalg.norm(poles,axis=1),np.pi*.4)]

def inside(pulses):
    """Port on a shell following each particular delay, for all lab directions."""
    loc=np.arange(60)
    series=[loc]
    for p in pulses:
        mat=Rotation.from_rotvec(p).as_matrix()
        loc=loc[(rays@mat@rays.T).argmax(axis=1)]
        series.append(loc)
    return np.array(series)[np.arange(12,41)[:,None]-np.arange(12)].transpose(0,2,1)

def packed(a):
    return [int.from_bytes(row,'little') for row in np.packbits(a,axis=1,bitorder='little')]

def binary(a,b):
    base={}
    n=a.shape[1]
    for row in packed(np.c_[b,a]):
        while row:
            k=row.bit_length()-1
            if k==0: raise ValueError('binary conflict')
            if k not in base:
                base[k]=row
                break
            row^=base[k]
    assert len(base)==n, (n,len(base))
    v=1
    for k in range(1,n+1):
        v|=((base[k]&v).bit_count()%2)<<k
    return np.array([(v>>(k+1))&1 for k in range(n)])

def ternary(a,b):
    """Particular solution and basis of kernel using packed positive/negative masks."""
    base={}
    n=a.shape[1]
    m=np.c_[-b,a]%3
    for x,y in zip(packed(m==1),packed(m==2)):
        while x|y:
            k=(x|y).bit_length()-1
            if k==0: raise ValueError('ternary conflict')
            positive=x>y
            if k not in base:
                base[k]=(x,y) if positive else (y,x)
                break
            u,v=base[k]
            if positive: u,v=v,u
            i=~(x|y)
            j=~(u|v)
            x,y=(x&j)|(u&i)|(y&v),(y&j)|(v&i)|(x&u)
    vv=[]
    for f in range(n+1):
        if f in base: continue
        x,y=1<<f,0
        r=np.zeros(n+1,dtype=int)
        r[f]=1
        for k,(u,v) in sorted(base.items()):
            val=(((u&y)|(v&x)).bit_count()-((u&x)|(v&y)).bit_count())%3
            if val==1: x|=1<<k
            if val==2: y|=1<<k
            r[k]=val
        vv.append(r[1:])
    return np.array(vv)

def ports(path):
    # Gauge. All but the outermost layer take identity on their first port.
    a=np.zeros((len(path),12,60),np.int8)
    a[np.arange(len(path))[:,None],np.arange(12),path]=1
    a[:,:-1,0]=0
    return a

def compress(a):
    return a.reshape(len(a),-1)[:,np.r_[np.arange(720)%60!=0] | (np.arange(720)==660)]

def expand(x):
    r=np.zeros((12,60),int)
    r.reshape(-1)[(np.arange(720)%60!=0)|(np.arange(720)==660)]=x
    return r

def identify(data,path):
    """The even/odd permutation component commutes. Solve it first by delay."""
    y=data.reshape(-1,4)
    q=np.stack([y[:,0]-y[:,2],y[:,1]-y[:,3]],axis=1)
    pair=np.rint((abs(q)*np.sqrt(35)-1)/2).astype(int)
    assert np.all((pair>=0)&(pair<=2)) and np.all(pair[:,0]!=pair[:,1])
    inverse=np.column_stack((pair,3-pair.sum(axis=1)))
    direct=np.argsort(inverse,axis=1)
    parity=((direct[:,1]-direct[:,0])%3==2).astype(int)
    neg=q<0
    path=path.reshape(-1,12)
    even=expand(binary(compress(ports(path)),parity))
    print('Permutation parity rank 709')
    # A port acts on the three unsigned axes by i -> d*i+b modulo three.
    # For a pair try both contributions simultaneously, weighted by all
    # subsequent reflection signs. This permits ruling out hidden crossovers.
    d=1-2*even[np.arange(12),path]
    basis=ports(path)
    outer=np.ones(len(path),int)
    # Gauge fix at the first port of each DELAY. If the last two are swapped
    # the constant must reside on the independent outer layer instead.
    block=np.zeros((len(path),6,2,2,59),np.int8)
    for j in reversed(range(6)):
        for h in [0,1]:
            inner=2*j+h
            out=2*j+1-h
            block[:,j,h,0,:]=basis[:,inner,1:]*(outer*d[:,out])[:,None]
            block[:,j,h,1,:]=basis[:,out,1:]*outer[:,None]
        outer*=d[:,2*j]*d[:,2*j+1]
    mat=np.c_[block.reshape(len(path),-1),np.ones(len(path),np.int8)]
    space=ternary(mat,direct[:,0])
    print('Offset union rank',mat.shape[1]-len(space)+1,'of',mat.shape[1])
    order=[]
    for j in range(6):
        choices=[]
        for h in [0,1]:
            omit=space[:,:-1].reshape(len(space),6,2,-1)[:,j,1-h]
            try: ternary(omit[1:].T,-omit[0])
            except ValueError: continue
            choices.append(h)
        assert len(choices)==1,choices
        order.extend([2*j+choices[0],2*j+1-choices[0]])
    print('Forced delay order',order)
    path=path[:,order]
    a=ports(path)
    # Re-fix parity in physical order to place the residual on the outside.
    # The outer delay convention was used above, so for a swap change the
    # convention only after recovering the order.
    refl=expand(binary(compress(a),parity))
    d=1-2*refl[np.arange(12),path]
    mat=compress(a*(np.cumprod(d[:,::-1],axis=1)[:,::-1]*d)[:,:,None])
    sol=ternary(mat,direct[:,0])
    assert len(sol)==1
    shift=expand(sol[0])
    print('Forced offset rank 709')
    # Each port negates outputs 0 and 1 independently, with the sign of
    # output 2 determined by determinant +1. Trace the two observed axes.
    m=len(path)
    u=np.broadcast_to([0,1],(m,2))
    rhs=neg.astype(int)
    coeff=np.zeros((m,2,12,60,2),np.int8)
    for j in reversed(range(12)):
        r=path[:,j]
        z=refl[j,r,None]
        rhs^=(u==2)&(z==1)
        coeff[np.arange(m)[:,None],np.arange(2),j,r[:,None],:]=(u[:,:,None]!=[1,0])
        u=((u-shift[j,r,None])*(1-2*z))%3
    assert np.array_equal(u,pair)
    cols=coeff.reshape(2*m,12,60,2)
    cols[:,:-1,0,:]=0
    mat=np.stack([compress(cols[:,:,:,h]) for h in range(2)],axis=-1)
    val=binary(mat.reshape(2*m,-1),rhs.reshape(-1))
    print('Forced signs rank 1418')
    minus=np.array([expand(v) for v in val.reshape(-1,2).T])
    return order,refl,shift,np.concatenate([minus,(minus.sum(axis=0)+refl)[None]%2])

def trials(state,path):
    order,refl,shift,minus=state
    options=np.array(list(combinations(range(12),3)))
    a=np.full((len(options),12),-1)
    a[np.arange(len(a))[:,None],options]=-2
    sign=np.zeros((len(options),60),int)
    axis=np.zeros_like(sign)
    for j in reversed(range(12)):
        r=path[a[:,j],:,order[j]]
        sign^=minus[axis,j,r]
        axis=((axis-shift[j,r])*(1-2*refl[j,r]))%3
    return options+1,sign

def solve(pulses,data):
    path=inside(pulses)
    options,signs=trials(identify(data[:-1],path[:-1]),path)
    observed=(data[-1,:,0]+data[-1,:,2])<1
    loss=(signs!=observed).sum(axis=1)
    print('Closest candidates',[(options[k].tolist(),int(loss[k])) for k in loss.argsort()[:3]])
    assert (loss==0).sum()==1
    return options[loss.argmin()].tolist()
