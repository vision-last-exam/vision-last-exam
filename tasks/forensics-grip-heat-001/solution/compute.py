"""Joint registration of grip and contact temperatures in the instrument frame."""
import json
import os
from pathlib import Path
import cv2 as cv
cv.setNumThreads(1)
import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from scipy import fft, ndimage as ndi


def recover(points,heat,bones,sigma=11,voxel=3):
    # Voxel cross-correlations sum h*f, f and f^2 over the actually observed
    # surface. This permits a different pad location and occlusion per grip.
    low = points.min(0)
    index = np.rint((points-low)/voxel).astype('i')
    dims = tuple(index.max(0)+1)
    obs = np.zeros(dims,'f')
    count = obs.copy()
    np.add.at(count,tuple(index.T),1)
    np.add.at(obs,tuple(index.T),heat-heat.mean())
    margin = sigma*2.7
    org = bones.min(0)-margin
    extent = np.ceil((bones.max(0)+margin-org)/voxel).astype(int)+1
    # Seed a Euclidean distance field with all measured links.
    from scipy.ndimage import distance_transform_edt
    seeds = np.ones(extent,'uint8')
    seeds[tuple(np.rint((bones-org)/voxel).astype('i').T)] = 0
    f = np.exp(-.5*(distance_transform_edt(seeds)*voxel/sigma)**2).astype('f')
    shape = tuple(fft.next_fast_len(a+b-1) for a,b in zip(dims,extent))
    kernel = fft.rfftn(f[::-1,::-1,::-1],s=shape)
    visible = fft.rfftn(count,s=shape)
    cov = fft.irfftn(fft.rfftn(obs,s=shape)*kernel,s=shape)
    sums = fft.irfftn(visible*kernel,s=shape)
    sq = fft.irfftn(visible*fft.rfftn((f*f)[::-1,::-1,::-1],s=shape),s=shape)
    total = cov/np.sqrt(np.maximum(sq-sums**2/len(heat),len(heat)*.003))
    anchor = np.array(np.unravel_index(total.argmax(),shape))
    start = low-org+(anchor-extent+1)*voxel
    return float(total.max()),start


def lift(p):
    pts, heat = [],[]
    for s in 'xyz':
        k = 'xyz'.index(s)
        for sign in 'pn':
            d = cv.imread(str(p/f'{s}{sign}_z.png'), -1)
            h = cv.imread(str(p/f'{s}{sign}_heat.png'), -1)
            y,x = np.where(d>0)
            xyz = np.zeros((len(x),3))
            xyz[:,(k+1)%3] = (x-127.5)
            xyz[:,(k+2)%3] = (127.5-y)
            xyz[:,k] = (d[y,x].astype(float)-32768)*.01
            pts.append(xyz)
            heat.append(h[y,x])
    return np.vstack(pts),np.hstack(heat).astype(float)/255


def landmarks(j):
    # The first link of every digit starts at the wrist.
    start = j[:-1].copy()
    start[::4] = j[0]
    t = np.linspace(0,1,8)[None,:,None]
    return ((1-t)*start[:,None] + t*j[1:,None]).reshape(-1,3)


def feasibility(tree, hand):
    phalanges = landmarks(hand).reshape(5,32,3)[:,8:].reshape(-1,3)
    d = tree.query(phalanges)[0]
    # The joint centre cannot pass through a surface and an extended run of
    # bone far from it is unlikely to be transmitting a load in a closed grip.
    short = np.mean((np.maximum(0,6-d)/6)**2)
    far = np.mean((np.clip(d-17,0,15)/15)**2)
    return float(short),float(far)


from scipy.spatial.transform import Rotation


def fit6(points, heat, hand, tree, sigma=11.0, angles=130, fine=10, voxel=7.0):
    bones = landmarks(hand)
    base = hand[5::4].mean(0)
    b = bones-base
    # Deterministic, approximately uniform sampling of SO(3).
    rng = np.random.RandomState(947)
    rotations = Rotation.random(angles,random_state=rng).as_matrix()
    trials = []
    for i,R in enumerate(rotations):
        c,t = recover(points, heat, b@R, sigma, voxel)
        trials.append((float(c),i,t))
    trials.sort(key=lambda v:-v[0])
    ht = heat-heat.mean()
    ht /= np.linalg.norm(ht)
    best = []
    links = cKDTree(b)
    for _,idx,origin in trials[:fine]:
        R0 = rotations[idx]
        def cost(p,details=False):
            # World to hand. Evaluate closest points in a stationary hand tree.
            rot = p[3:]/50
            R = Rotation.from_rotvec(rot).as_matrix()
            xyz = (points-p[:3])@R.T@R0.T
            d,j = links.query(xyz)
            resp = np.exp(-.5*(d/sigma)**2)
            f = resp-resp.mean()
            norm = max(np.linalg.norm(f),1e-9)
            sc = f@ht / norm
            n = (xyz-b[j])*((ht-sc*f/norm)*resp/(norm*sigma**2))[:,None]
            if details:
                return sc, R0@R
            tr = n.sum(0)@R0@R
            # Rotation derivative for an exponential-map parameterization.
            torque = np.cross(xyz,n).sum(0)@R0
            x,y,z = rot
            m = np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])
            a = max(np.linalg.norm(rot),1e-6)
            jac = np.eye(3)+(1.-np.cos(a))*m/a**2 + (a-np.sin(a))*(m@m)/a**3
            return -sc,np.r_[-tr,torque@jac/50]
        res = minimize(cost,np.r_[origin,[0.,0.,0.]],method='L-BFGS-B',jac=True,options={'maxiter':30})
        sc,rot = cost(res.x,True)
        pose = (hand-base)@rot+res.x[:3]
        short,far = feasibility(tree,pose)
        best.append(dict(score=float(sc-1.5*short-.18*far),heat=float(sc),short=short,far=far,
                         wrist=pose[0].tolist(),R=rot.tolist()))
    return max(best,key=lambda t:t['score'])


def make_sdf(points):
    # Carve the visual hull from the six orthographic range images.
    org=np.floor(points.min(0))-6.
    sz=(np.ceil(points.max(0)-org)+7).astype(int)
    q=np.rint(points-org).astype(np.int32)
    inside=np.ones(sz,dtype=bool)
    for k in range(3):
        a,b=(k+1)%3,(k+2)%3
        hi=np.full((sz[a],sz[b]), -1000,dtype=np.int32)
        lo=np.full((sz[a],sz[b]), 1000,dtype=np.int32)
        np.maximum.at(hi,(q[:,a],q[:,b]),q[:,k])
        np.minimum.at(lo,(q[:,a],q[:,b]),q[:,k])
        hi=ndi.maximum_filter(hi,3)
        lo=ndi.minimum_filter(lo,3)
        t=np.arange(sz[k])[:,None,None]
        inside&=((t>=lo)&(t<=hi)).transpose(np.argsort([k,a,b]))
    signed=ndi.distance_transform_edt(~inside)-ndi.distance_transform_edt(inside)
    signed=ndi.gaussian_filter(signed,1.)
    tree=cKDTree(points)
    def distance(p):
        a=p-org
        good=((a>1)&(a<sz-2)).all(1)
        v=ndi.map_coordinates(signed,a.T,order=1)
        if not good.all():v[~good]=tree.query(p[~good])[0]
        return v
    return distance


def physical(P,h,pose,weights=(.21,.16,.23),n=1600,verbose=False):
    f=make_sdf(P)
    idx=np.linspace(0,len(P)-1,n).round().astype(int)
    pts=P[idx];h=h[idx]-h[idx].mean();h/=np.linalg.norm(h)
    center=pose[5::4].mean(0)
    base=pose-center
    stk=landmarks(base).reshape(5,32,3)[:,6::3].reshape(-1,3)
    bones=cKDTree(stk)
    tips=base[4::4]
    pads=.5*tips+.5*base[3::4]
    def energy(a,diag=False):
        R=Rotation.from_rotvec(a[3:]/48).as_matrix()
        p=center+a[:3]
        d=bones.query((pts-p)@R.T)[0]
        resp=np.exp(-.5*(d/10.5)**2)
        cap=resp-resp.mean()
        sim=cap@h/(np.linalg.norm(cap)+1.e-8)
        q=f(np.vstack([tips,pads,stk])@R+p)
        pen=np.mean((np.maximum(0.,5.8-q[10:])/3.)**2)
        close=np.mean(np.log1p(((q[:5]-7.2)/4.)**2))
        pull=np.mean(np.log1p(((q[5:10]-7.4)/4.)**2))
        score=sim-(weights[0]*close+weights[1]*pull+weights[2]*pen)
        if diag:return float(score),base@R+p
        return -score
    opt=minimize(energy,np.zeros(6),method='L-BFGS-B',options={'maxiter':45,'eps':.003,'ftol':1.e-8,'maxls':15})
    return energy(opt.x,True)

def solve(folder,verbose=False):
    objects = sorted(p for p in folder.iterdir() if p.is_dir() and (p/'hands.json').exists())
    total = {}
    work = {}
    for obj in objects:
        points, thermal = lift(obj)
        tree = cKDTree(points)
        poses = json.loads((obj/'hands.json').read_text())
        idx = np.linspace(0, len(thermal)-1, 1800).astype(int)
        work[obj.name] = (points, thermal, tree, poses)
        # Score complete sets. An individual object can fit more than one pose.
        for key, pose in poses.items():
            result = fit6(points[idx], thermal[idx], np.array(pose), tree, 11., 130, 10, 7.)
            total[key] = total.get(key, 0.) + result['score']
    keys = sorted(total, key=lambda k:-total[k])
    if verbose:
        print([(k,round(total[k],4)) for k in keys[:5]],flush=True)
    key = keys[0]
    result = {'set':key}
    for label, (pts,h,tree,poses) in work.items():
        hand = np.array(poses[key])
        idx = np.linspace(0,len(h)-1,2400).astype(int)
        guess = fit6(pts[idx],h[idx],hand,tree,10.5,240,12,6.8)
        base = hand@np.array(guess['R']) + guess['wrist']
        # Rebuild the visual hull and penalize any bones inside the surface.
        _, fit = physical(pts,h,base)
        result[label] = fit[4::4].round(4).tolist()
    return result


if __name__ == '__main__':
    root = Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (root/'answer.json').write_text(json.dumps(solve(root),indent=2),encoding='utf-8')
