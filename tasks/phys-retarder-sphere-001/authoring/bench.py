"""Independent physical build log, ray geometry and Jones propagation."""
import numpy as np
from pathlib import Path
import hashlib, json, sys

def unit(x):
    return np.array(x)/np.linalg.norm(x)

def turn(n,t=2*np.pi/5):
    x,y,z=n
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*(K@K)

phi=(1+np.sqrt(5))/2
poles=[unit(np.roll([0,i,j*phi],r)) for r in range(3) for i in [-1,1] for j in [-1,1]]
group=[np.eye(3)]
for f in group:
    for u in poles:
        g=turn(u)@f
        if np.max(np.sum(g*np.array(group),axis=(1,2)))<2.99999:
            group.append(g)
assert len(group)==60
rays=group@unit([50,97,100])
east=group@unit(np.cross([0,0,1],rays[0]))
north=np.cross(rays,east)

def sequence():
    # Fixed retardance plates, positive phase on the orthogonal component.
    optical=[np.eye(2,dtype=complex)]
    words=['']
    for m,w in zip(optical,words):
        for k,ax in enumerate(np.deg2rad([0.,45.])):
            c,s=np.cos(ax),np.sin(ax)
            ret=np.outer([c,s],[c,s])+1j*np.outer([-s,c],[-s,c])
            out=ret@m
            if max(abs(np.vdot(out,x)) for x in optical)<1.99999:
                words.append(w+str(k))
                optical.append(out)
    assert len(words)==24
    return dict(zip(words,optical))
coatings=sequence()

def make(id):
    h=hashlib.sha256(('armillary polar ice '+id).encode('ascii')).digest()
    rng=np.random.default_rng(int.from_bytes(h[:8],'big'))
    plates=rng.choice(list(coatings),(12,60))
    delay=np.arange(12).reshape(-1,2)
    for row in delay:
        if rng.integers(2): row[:]=row[::-1]
    pulses=rng.integers(12,size=11+28+1)
    stalled=np.sort(rng.choice(12,3,replace=False))+1
    return dict(case=id,windows=plates.tolist(),delay=delay.flatten().tolist(),
                pulses=pulses.tolist(),stalled=stalled.tolist())

def field(q,u,v):
    q,u,v=unit([q,u,v])
    x=np.sqrt((1+q)/2)
    return np.array([x,(u+1j*v)/(2*x)])

def record(raw):
    pose=[np.eye(3)]
    for i in raw['pulses']: pose.append(turn(poles[i]) @ pose[-1])
    data=[]
    for beat in range(12,41):
        final=beat==40
        e=field(1,1,1) if final else field(1,3,5)
        light=np.tile(e,(60,1))
        for k,d in enumerate(raw['delay']):
            idx=beat-d-int(final and k+1 in raw['stalled'])
            pts=rays@pose[idx].T
            dest=np.argmax(pts@rays.T,axis=1)
            assert len(set(dest))==60 and np.max(abs(pts-rays[dest]))<1e-10
            for j,r in enumerate(dest):
                light[r]=coatings[raw['windows'][k][j]]@light[r]
        a=np.deg2rad([0,90,0,90] if final else [0,45,90,135])
        resp=abs(light @ np.array([np.cos(a),np.sin(a)]))**2
        assert abs(np.sum(resp,axis=1)-2).max()<1e-10
        data.append(resp)
    return np.array(data)

if __name__=='__main__':
    root=Path(sys.argv[2])
    root.mkdir(exist_ok=True)
    path=root/'build.json'
    if sys.argv[1]=='seal':
        with path.open('x') as f: json.dump(make(root.name),f,indent=1)
        print(path,hashlib.sha256(path.read_bytes()).hexdigest())
    if sys.argv[1]=='read':
        raw=json.loads(path.read_text())
        print(raw['case'],raw['delay'],raw['stalled'],record(raw).shape)
