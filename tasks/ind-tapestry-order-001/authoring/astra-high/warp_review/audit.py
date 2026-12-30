"""Local, post-freeze audit of specific warp tips. python -B audit.py"""
import csv
from itertools import product
from pathlib import Path
import argparse

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
TASK = HERE.parents[1]/'vle-13j/tasks/ind-fastener-lineage-001'
def stream(path):
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    while True:
        ok, image = cap.read()
        if not ok:
            break
        yield image
    cap.release()


def fell(im):
    # Reuse the developer's color localization and basal seam only.
    blue, green, red = im[250:855, 865:1430].astype(np.int16).transpose(2, 0, 1)
    mask = ((blue > red) & (green-red > 8) & (green > 57)).astype(np.uint8)
    n, labels, stats, _ = cv.connectedComponentsWithStats(mask)
    if n < 2:
        return
    j = 1 + np.argmax(stats[1:, 4])
    x, y, w, _, area = stats[j]
    if area < 3100 or w < 122:
        return
    yy, xx = np.where(labels == j)
    yy, xx = yy-y, xx-x
    xs = np.unique(xx)
    bottom = np.array([yy[xx == i].max() for i in xs])
    use = (xs > w*.10) & (xs < w*.87)
    slope, intercept = np.polyfit(xs[use], bottom[use], 1)
    return x+865, y+250, w, slope, intercept, 0


cv.setNumThreads(1)
YARN = {'B3':-35, 'B4':-36, 'B5':-26, 'G3':-31, 'G4':-35, 'G5':-32}


def sample(im, u, v):
    return cv.remap(im, np.float32(u), np.float32(v), cv.INTER_CUBIC)


def gauge(frame, offset=12, cut=145, anchor=170):
    shape = fell(frame)
    if shape is None:
        return
    x, y, w, m, b, _ = shape
    red = frame[:,:,2]
    # The frozen code supplies just a region and baseline tangent, no clip identities.
    dx = np.arange(-25, w+27, .2)
    signal = sample(red, (x+dx)[None,:], (y+m*dx-offset)[None,:]).ravel()
    start = dx[find_peaks(signal, distance=16, prominence=20)[0]].round(1)
    if len(start) < 22:
        return
    dy, du = np.gradient(red[y-offset-8:y-offset+6, x+12:x+112].astype('f'))
    tilt = -np.mean(du*dy)/(np.mean(du**2)+1e-5)
    # Follow each bright warp down the unchanged shoulder to find the tip.
    pos = x+start
    rows = np.arange(-offset, round(b)+6)
    intensity = []
    for h in rows:
        offsets = np.arange(-1.5, 1.51, .5)
        u = pos[:,None]+offsets
        plane = sample(red, u, y+h+m*(u-x))
        weights = np.maximum(plane.astype(float)-140, 0)**2
        intensity.append(plane.max(axis=1))
        pos = pos+tilt+.75*(weights*offsets).sum(axis=1)/(weights.sum(axis=1)+100)
    high = np.asarray(intensity)[(rows >= 8) & (rows < b-2)].min(axis=0)
    hits = np.flatnonzero((high >= anchor) & (start > .7*w))
    if not len(hits) or hits[0] < 24:
        return
    zero = hits[0]
    start = start[zero::-1]
    # First sustained change is approximated by the red crossing. Check overlays,
    # as a loose length crossing the scan can intercept a probe above the fabric.
    v = np.arange(-8, 28, .25)
    xx = x+start[:,None]+tilt*(v[None,:]+offset)
    yy = y+v[None,:]+m*start[:,None]
    r = np.max([sample(red, xx+i, yy) for i in (-.8,0,.8)], axis=0)
    d = v[np.argmax(r<cut, axis=1)]
    def depth(i,j):
        return d[i]-d[j]
    metrics = [depth(i,j) for i,j in [(24,23),(22,21),(20,19),(18,19),(18,20),(16,21),(14,18)]]
    bad = np.max(np.diff(-start[12:25]))>8 or np.any(d[12:25] == -8)
    return shape, start, tilt, d, metrics, (high[zero-1], high[zero]), bool(bad)


def outgoing(im, name, args):
    (x,y,*_), steps, tilt = args[:3]
    dy = YARN[name]
    row = int(y+dy)
    vals = []
    for i in range(23,16,-1):
        col = round(x+steps[i]+tilt*(dy+12))
        vals.append(int(im[row-7:row+8,col-1:col+2,2].max(axis=1).min()))
    return [name,row,*vals]


def inspect(im, name, result):
    (x,y,w,m,*_), steps, tilt, d, metrics = result[:5]
    zoom = 5
    canvas = Image.fromarray(im[y-69:y+74,x-10:x+190,::-1]).resize((1000,715))
    pen = ImageDraw.Draw(canvas)
    for i in range(min(28,len(steps))):
        p = steps[i]
        u, v = int((10+p)*zoom+2), int((69-12+m*p)*zoom+2)
        color = '#ffc800' if i in (19,20,21) else '#5ff6ff'
        pen.text((u-5,v-20),str(i),fill=color,stroke_width=1,stroke_fill='black')
        pen.line((u,v-6,u,v-1),fill=color,width=2)
        if i in (14,16,18,19,20,21,22,23,24):
            U, V = u+int(zoom*tilt*(d[i]+12)), v+int(zoom*(d[i]+12))
            pen.line((U-3,V,U+3,V),fill=color,width=2)
    pen.text((10,10),name+'  d24-23, d22-21, d20-19, d18-19 = '+str([float(value) for value in metrics[:4]]),
             stroke_width=1,stroke_fill='black')
    return canvas


def save_table(name, rows):
    with (HERE/name).open('w') as f:
        csv.writer(f).writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets',type=Path,default=TASK/'environment/assets')
    parser.add_argument('--tails',type=Path,default=HERE.parent/'real')
    parser.add_argument('--quick',action='store_true')
    flags = parser.parse_args()
    coords = [['frame','warp','x at end of light tip','y at end of light tip','seed x','seed y','red end criterion']]
    fields = ['d24-23','d22-21','d20-19','d18-19','d18-20','d16-21','d14-18']
    masks = [['frame','probe_warning','anchor_min_previous','anchor_min',*fields]]
    varied = [['frame','offset','red_cut','anchor',*fields]]
    witnesses = [['source tail','index','probe_warning',*fields]]
    crossings = [['frame','center_y',23,22,21,20,19,18,17]]
    panels = {}
    for key in 'BUGHJ':
        for j,im in enumerate(stream(flags.assets/(key+'.mp4'))):
            name = key+str(j)
            args = gauge(im)
            if args is None:
                masks.append([name,'no anchor'])
                continue
            (x,y,w,m,*_), steps, tilt, d = args[:4]
            for i in [24,23,22,21,20,19,18,16,14,0]:
                sx, sy = x+steps[i], y+m*steps[i]-12
                ex, ey = sx+tilt*(12+d[i]), sy+12+d[i]
                if i == 0:
                    ex,ey = None,None
                coords.append([name,i,*[round(u,2) if u is not None else '' for u in [ex,ey,sx,sy]],145])
            masks.append([name,args[-1],*args[-2],*args[4]])
            if name in YARN:
                crossings.append(outgoing(im,name,args))
            panels[name] = inspect(im,name,args)
            if flags.quick:
                continue
            for par in product([8,12,16],[130,145,160,175],[155,170,180]):
                result = gauge(im,*par)
                varied.append([name,*par,*(result[4] if result else ['NA'])])
        if not (flags.tails/(key+'.h264')).exists():
            continue
        for j,im in enumerate(stream(flags.tails/(key+'.h264'))):
            args = gauge(im)
            witnesses.append([key,j,args[-1],*args[4]] if args else [key,j,'no anchor'])
            if key=='H' and j in [6,16] and args:
                panels['raw'+str(j)] = inspect(im,'original H +'+str(j),args)
    save_table('public.csv',masks)
    save_table('coordinates.csv',coords)
    if not flags.quick:
        save_table('sensitivity.csv',varied)
    if len(witnesses)>1:
        save_table('originals.csv',witnesses)
    save_table('crossings.csv',crossings)
    for filename, names in [('steps',['B4','U1','U4','G0','G5','H2','J0','J2']),
                            ('transition',['H2','raw6','raw16','J1'])]:
        if not all(k in panels for k in names):
            continue
        out = Image.new('RGB',(2000,715*(len(names)//2)))
        for j,name in enumerate(names):
            out.paste(panels[name],(1000*(j%2),715*(j//2)))
        out.save(HERE/(filename+'.jpg'),quality=96)


if __name__ == '__main__':
    main()
