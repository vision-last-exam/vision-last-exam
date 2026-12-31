"""Rebuild the event-only chips. Supply the two original .tar.gz files and four original L2A COGs."""
import hashlib, json, struct, sys, tarfile, zlib
from pathlib import Path
import numpy as np
from PIL import Image

def tags(blob):
    assert blob[:4] == b'II*\0'
    def read(off, fmt):
        return struct.unpack_from('<' + fmt, blob, off)
    base, = read(4, 'I')
    result = {}
    for k in range(read(base, 'H')[0]):
        at = base + 2 + k * 12
        tag, kind, count, pointer = read(at, 'HHII')
        if kind not in (3, 4, 12):
            continue
        fmt = str(count) + {3:'H', 4:'I', 12:'d'}[kind]
        result[tag] = read(at+8 if struct.calcsize(fmt) <= 4 else pointer, fmt)
    return result

def coords(buf):
    t = tags(buf)
    assert t[273] == tuple(range(486, 197094, 12288)) and t[259] == (1,)
    return (*t[33922][3:5], *t[33550][:2])

def project(lon, lat):
    # WGS84 / UTM zone 18N (Snyder series).
    a = 6378137.
    e = .0066943799901413165
    k = .9996
    phi = np.radians(lat)
    T = np.tan(phi)**2
    C = e/(1-e)*np.cos(phi)**2
    A = np.radians(lon+75)*np.cos(phi)
    N = a/np.sqrt(1-e*np.sin(phi)**2)
    M = a*((1-e/4-3*e**2/64-5*e**3/256)*phi
           -(3*e/8+3*e**2/32+45*e**3/1024)*np.sin(2*phi)
           +(15*e**2/256+45*e**3/1024)*np.sin(4*phi)
           -(35*e**3/3072)*np.sin(6*phi))
    east = 500000+k*N*(A+(1-T+C)*A**3/6+(5-18*T+T**2+72*C-58*e/(1-e))*A**5/120)
    north = k*(M+N*np.tan(phi)*(A**2/2+(5-T+9*C+4*C*C)*A**4/24
               +(61-58*T+T**2+600*C-330*e/(1-e))*A**6/720))
    return east, north

def fields(root, time, day):
    values = {}
    with tarfile.open(root / (time+'_event.tar.gz'), 'r|gz') as archive:
        for f in archive:
            if f.name.startswith(time+'_event/S1_ASC_202108'+day+'/') and f.name.endswith('.tif'):
                values[int(Path(f.name).stem)] = archive.extractfile(f).read()
                if len(values) == 160:
                    break
    assert len(values) == 160
    return values

def chip(path, tx, ty):
    with path.open('rb') as src:
        t = tags(src.read(16000))
        assert t[33922][3:5] == (499980., 2100000.) and t[33550][0:2] == (10.,10.)
        assert t[322] == t[323] == (1024,) and t[317] == (2,) and t[259] == (8,)
        return sample(tx, ty, lambda w: block(src,t,w))

def block(src,t,w):
    src.seek(t[324][w])
    return src.read(t[325][w])

def sample(tx, ty, get):
    ids = tx//1024 + 11*(ty//1024)
    out = np.empty(tx.shape, 'uint16')
    for w in np.unique(ids):
        raw = zlib.decompress(get(w))
        band = np.frombuffer(raw,'<u2').reshape(1024,1024).cumsum(axis=1,dtype='uint16')
        pick = ids == w
        out[pick] = band[ty[pick]%1024, tx[pick]%1024]
    return out

def pack(pre, post, read, dst):
    assert set(pre) == set(post)
    ids = sorted(pre, key=lambda i: hashlib.sha256(('Nippes-change-v1/'+str(i)).encode()).digest())
    assert len({coords(pre[i]) for i in ids}) == 160
    def sar(raw):
        return np.frombuffer(raw, '<f4', offset=486).reshape(128,128,3)[:,:,:2]
    def write(name, a):
        assert np.isfinite(a).all()
        pixels = np.clip(np.rint(a),0,255).astype('uint8')
        Image.fromarray(pixels).save(dst/name, compress_level=0)
    dst.mkdir(parents=True,exist_ok=True)
    for k, i in enumerate(ids,1):
        assert coords(pre[i]) == coords(post[i])
        change = sar(post[i]) - sar(pre[i])
        write('radar_%03d.png'%k, 128+8*np.vstack(change.transpose(2,0,1)))
    x, y, dx, dy = coords(pre[523])
    jj, ii = np.mgrid[:128,:128]
    east, north = project(x+(ii+.5)*dx, y-(jj+.5)*dy)
    tx = np.floor((east-499980)/10).astype('i')
    ty = np.floor((2100000-north)/10).astype('i')
    layers = [read(d,b,tx,ty) for d in ('04','14') for b in ('04','08')]
    write('reflectance.png', np.vstack(layers)/32)
    return {'ids':ids, 'answer':ids.index(523)+1, 'origin':[x,y,dx,dy],
            'bounds':[int(i) for i in [tx.min(),tx.max(),ty.min(),ty.max()]]}

def main():
    root, out = map(Path,sys.argv[1:])
    def read(d,b,x,y):
        return chip(root/('S2A_18QWF_202108'+d+'_0_L2A')/('B'+b+'.tif'),x,y)
    result = pack(fields(root,'Pre','05'),fields(root,'Post','17'),read,out)
    print(json.dumps(result))

if __name__ == '__main__':
    main()
