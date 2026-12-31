"""Run locally inside the task checkout with the environment dependencies."""
from itertools import permutations
from pathlib import Path
import sys

import numpy as np
from scipy.io.wavfile import read

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"solution"))
import recover as u

inputs = root/"environment/assets"
frames = u.movie(inputs/"throw.mp4")
wav = inputs/"throw.wav"
times = u.bursts(wav)
rate,pcm = read(wav)
print("onsets frames",times)
for threshold in (1500, 2500, 3000, 3500, 4000, 4500, 5000):
    print("audio gate", threshold, np.round(u.bursts(wav,threshold),2))
for threshold in range(65,106,5):
    print("pip threshold",threshold,u.dots(frames[287],threshold))
for threshold in range(0,31,5):
    print("blue margin",threshold,u.change(*u.right_edge(frames,threshold)))
events = u.tracks(frames)
rng = np.random.default_rng(84)
all_trials = []
for name,(begin,values) in events.items():
    x = begin + np.arange(len(values))
    grid = np.arange(x[2], x[-2]+.01, .05)
    basis = np.stack([np.column_stack([np.ones(len(x)),x,np.maximum(x-t,0)])
                      for t in grid])
    projection = basis @ np.linalg.pinv(basis)
    perturb = np.array(values)[:,None] + rng.uniform(-3,3,(len(values),1000))
    rss = ((perturb - projection @ perturb)**2).sum(axis=1)
    fit = grid[rss.argmin(axis=0)]
    all_trials.append(fit)
    print("jitter",name,np.round(np.percentile(fit,[2.5,97.5]),2))
    mat = basis[np.argmin(abs(grid-u.change(begin,values)))]
    _,s,d = np.linalg.lstsq(mat,values,rcond=None)[0]
    print("slopes",name,round(s,2),round(s+d,2))
b = np.array([u.change(*e) for e in events.values()])
residual = b[:,None]-times
costs = []
for assignment in permutations(range(len(times))):
    r = residual[np.arange(len(b)),assignment]
    costs.append((float(r@r),assignment))
costs.sort()
print("best and runner-up (events in order)",list(events),costs[:2])
print("same global correspondence under jitter",
      (np.argsort(np.array(all_trials),axis=0)==np.argsort(b)[:,None]).all(axis=0).sum())
print("raw source lag (frames)",times+10-np.sort(b))
hits = np.flatnonzero(np.abs(pcm[:2*rate].astype(np.int32))>=3000)
groups = np.split(hits,np.where(np.diff(hits)>rate*.04)[0]+1)
peaks = np.array([np.max(np.abs(pcm[g])) for g in groups])
print("peaks",peaks,"strongest four (1-based)",np.sort(peaks.argsort()[-4:]+1))
print("slots nearest break if source offset ignored", np.argmin(abs(np.sort(b)[:,None]-times-10),axis=1)+1)
