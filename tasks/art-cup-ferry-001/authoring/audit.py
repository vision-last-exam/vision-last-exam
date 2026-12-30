"""Check identity propagation, support balance, travel and clearance independently."""
import numpy as np
import json, sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]+'.json').read_text())
active=set(data['loads'])
at=list(range(36))
sol=None
min_dist=1e9
max_tilt=0
peak=0
max_eqerr=0
for i,moves in enumerate(data['strokes']):
    q=at[:]
    for x,y,s in moves:
        corner=(y+2)*6+(x+2)
        cycle=[corner,corner+1,corner+7,corner+6]
        for t,v in enumerate(cycle):
            q[cycle[(t+s)%4]]=at[v]
    at=q
    assert [at.index(k) for k in range(36)]==data['stops'][i]
    frame=data['frames'][72+i*16+12+16*(i>=12)]
    for k,identity in enumerate(at):
        assert frame['coords'][identity]==[k%6-2.5,k//6-2.5]
    if i==11:
        sol=sorted(j+1 for j,a in enumerate(at) if a in active)

# Independent RK4 integration. Rebuild the instantaneous torque directly
# from wheel centers and signed angles, without interpolating recorder output.
u=np.zeros(2)
max_integrator=0
K=np.array([[73.8,10.8],[10.8,73.8]])
c=np.array([34.,14.])
for i,f in enumerate(data['frames']):
    xy=np.array(f['coords'])
    v=np.array(f['slope'])
    R=np.eye(3)
    z=np.sqrt(1-v@v)
    R[:2,:2]-=np.outer(v,v)/(1+z)
    R[:2,2]=-v
    R[2,:2]=v
    R[2,2]=z
    assert np.allclose(R.T@R,np.eye(3))
    peak=max(peak,np.abs(v[0])*3+np.abs(v[1])*3)
    max_tilt=max(max_tilt,np.arccos(z))
    d=np.linalg.norm(xy[:,None]-xy,axis=2)
    min_dist=min(min_dist,d[np.triu_indices(36,1)].min())
    # Sum actual spatial moments around the pivot. Balanced structure drops out.
    torque=np.zeros(3)
    loads=list(active) if f['mode']==3 else f['brass']
    for a in loads:
        arm=R@np.r_[xy[a],0]
        torque+=np.cross(arm,[0,0,-1])
    for x,y,k in ((-3,-3,2.35),(3,3,2.35),(-3,3,1.75),(3,-3,1.75)):
        arm=R@[x,y,0]
        torque+=np.cross(arm,[0,0,-k*arm[2]])
    force=xy[loads].sum(axis=0)
    if 0<f['t']<=12:
        j=f['t']
        start=np.array(data['frames'][i-j]['coords'])[loads]
        center=start.copy()
        direction=np.zeros(len(start))
        for x,y,s in data['strokes'][f['stroke']]:
            match=np.max(abs(start-[x,y]),axis=1)<.75
            direction[match]=s
            center[match]=[x,y]
        offset=start-center
        def sample(t):
            z=(j-1+t)/12
            angle=direction*(z*z*(3-2*z)*np.pi/2)
            drift=offset[:,0]+1j*offset[:,1]
            w=(drift*np.exp(1j*angle)).sum()
            return center.sum(axis=0)+[w.real,w.imag]
        assert np.linalg.norm(sample(1)-force)<1e-7
    else:
        def sample(_):return force
    def derivative(t,p):return -(sample(t)+K@p)/c/16
    n=8
    h=1/n
    for l in range(n):
        t=l*h
        p=derivative(t,u)
        q=derivative(t+h/2,u+p*h/2)
        r=derivative(t+h/2,u+q*h/2)
        s=derivative(t+h,u+r*h)
        u+=(p+2*q+2*r+s)*h/6
    max_integrator=max(max_integrator,np.max(abs(v-u)))
    # Equivalent opposing dashpot forces at opposite unit arms.
    for axis,res in enumerate(-c*derivative(1,v)*16):
        e=R[:,axis]
        torque+=np.cross(e,[0,0,res])
    max_eqerr=max(max_eqerr,np.linalg.norm(torque))
print('max slope discrepancy against RK4',max_integrator)
assert max_integrator<5e-8
assert max_eqerr<1e-7
assert peak<1.15
assert min_dist>.49
print('central berths',sol,'min center separation',min_dist,'largest tilt degrees',
      np.degrees(max_tilt),'largest support travel',peak,'torque residual',max_eqerr)
if Path('gt.json').exists() and data['name']=='show':
    assert json.loads(Path('gt.json').read_text())=={'loaded':sol}
