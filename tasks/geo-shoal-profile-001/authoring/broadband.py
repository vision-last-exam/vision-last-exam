"""How much depth information survives without selecting a single peak?"""
from pathlib import Path
import json
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy import fft
from common_grid import compare, TASK, LENGTHS
from compute import frames, profile


def estimate(movie, length):
    hz = fft.rfftfreq(length,.5)
    pick = (hz>.125)&(hz<.26)
    window = np.hanning(length).astype('f')[:, None, None]
    spectra = []
    for j in range(0, len(movie)-length+1, length//2):
        block = movie[j:j+length]
        spectra.append(fft.rfft((block-block.mean(0))*window,axis=0)[pick])
    a = np.stack(spectra)
    m = []
    for axis in (2,3):
        pairs = np.roll(a,-1,axis=axis)*np.roll(a,1,axis=axis).conj()
        smoothed = gaussian_filter(pairs.sum(0),(0,5,2.5))
        scale = gaussian_filter(abs(pairs).sum(0),(0,5,2.5))
        m.append(smoothed/(scale+.01))
    y,x = m
    omega = 2*np.pi*hz[pick,None,None]
    kx,ky = np.angle(x)/10, np.angle(y)/10
    k = np.maximum(np.hypot(kx,ky),1e-6)
    ratio = omega**2/(9.81*k)
    good = (ratio>0)&(ratio<1)
    depth = np.arctanh(np.minimum(ratio,1-1e-6))/k
    # Compare bins at a common provisional depth, without consulting the survey.
    seed = np.median(depth,axis=0)
    kh = k*seed
    tanh = np.tanh(kh)
    slope = k**2*(1-tanh**2)/(tanh+kh*(1-tanh**2)+1e-12)
    def phase_var(z):
        return np.maximum(0,1/(abs(z)**2+1e-12)-1)
    var = (kx**2*phase_var(x) + ky**2*phase_var(y))/k**2
    weights = np.where(good, slope**2/(var+1e-10),0)
    wsum = weights.sum(0)
    avg = np.sum(weights*depth,0)/np.maximum(wsum,1e-12)
    order = np.argsort(depth,axis=0)
    cdf = np.take_along_axis(weights,order,axis=0).cumsum(0)
    j = np.argmax(cdf>=wsum*.5,axis=0)[None]
    middle = np.take_along_axis(np.take_along_axis(depth,order,axis=0),j,axis=0)[0]
    return middle,avg


def estimate_line(images):
    estimates = [estimate(images,n) for n in LENGTHS]
    return {name:(None,np.mean([q[j] for q in estimates],axis=0))
            for j,name in enumerate(['weighted_median','weighted_mean'])}


def verify_all(source):
    from rebuild import verify
    raw = verify(source, 'Video_Duck.mat','c3a1ca8f653cfb25dbde68e0354b9fae')
    im = np.rint(raw['TimeStack'].transpose(2,0,1).astype('f'))
    assert np.array_equal(im[:1024],frames(TASK/'environment/assets'))
    predictions = {}
    for a,b in [(j,j+1024) for j in range(0,1025,128)]+[(0,2048)]:
        predictions[f'{a}:{b}'] = estimate_line(im[a:b])
    survey = verify(source, 'GroundTruth_Duck.mat', '59fae42690cd43070b5760236d18e948')
    return {tag:compare(item,.077-survey['zi']) for tag,item in predictions.items()}


if __name__=='__main__':
    if len(sys.argv)==1:
        _,water = estimate_line(frames(TASK/'environment/assets'))['weighted_median']
        print(json.dumps({'depth_m':profile(water).tolist()}))
    else:
        print(json.dumps(verify_all(Path(sys.argv[1])),indent=2))
