from audit_source import *
import json
source=Path(sys.argv[1])/'field/pebble/APF_2'
root=Path(__file__).resolve().parents[1]
files,provenance=json.loads((root/'solution/derivation.md').read_text().strip().split('\n\n')[-1])
gt=json.loads((root/'tests/gt.json').read_text())
casts=[np.asarray(Image.open(root/f'environment/assets/cast_{i:02d}.png'))for i in range(1,19)]
# Run below audit_source.py. Perturb the annotation outline by 1 or 2 pixels.
def calibrate(files, provenance, gt, casts):
    shifts=[]
    for j,(z,p) in enumerate(zip(gt,provenance)):
        f=source/files[z[0]][0]
        mask=np.uint8(np.asarray(Image.open(f.with_name(f.stem+'_mask.tif')))==p[0])
        best=[]
        for radius in [1,2]:
            kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*radius+1,2*radius+1))
            for method in [cv2.erode,cv2.dilate]:
                m=method(mask,kernel)
                y,x=np.where(m)
                a=contour(m)
                sig=signature(smooth(a[:,0]+1j*a[:,1],384))
                ref=sig if not z[3] else -sig[::-1].conj()
                c=contour(casts[j]>=128)
                q=signature(c[:,0]+1j*c[:,1])
                corr=np.fft.ifft(np.fft.fft(q)*np.conj(np.fft.fft(ref)))
                pose=np.angle(corr[abs(corr).argmax()],deg=True)%360
                best.append([radius,method.__name__,round(float(np.hypot(x.mean()-z[1],y.mean()-z[2])),6),round(float(abs((pose-z[4]+180)%360-180)),6)])
        shifts.append(best)
    print('PERTURB',json.dumps(shifts))

def stress(files,provenance,gt,casts):
    stats=[]
    for j,(z,p) in enumerate(zip(gt,provenance)):
        f=source/files[z[0]][0]
        mask=np.uint8(np.asarray(Image.open(f.with_name(f.stem+'_mask.tif')))==p[0])
        kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
        low=cv2.erode(mask,kernel)
        high=cv2.dilate(mask,kernel)
        yy,xx=np.indices(mask.shape)
        c=contour(casts[j]>=128)
        q=signature(c[:,0]+1j*c[:,1])
        for phi in range(0,360,45):
            direction=np.exp(1j*np.deg2rad(phi))
            m=np.where((xx-z[1])*direction.real+(yy-z[2])*direction.imag>=0,high,low)
            y,x=np.where(m)
            a=contour(m)
            sig=signature(smooth(a[:,0]+1j*a[:,1],384))
            ref=sig if not z[3] else -sig[::-1].conj()
            corr=np.fft.ifft(np.fft.fft(q)*np.conj(np.fft.fft(ref)))
            pose=np.angle(corr[abs(corr).argmax()],deg=True)%360
            stats.append([j+1,phi,round(float(np.hypot(x.mean()-z[1],y.mean()-z[2])),6),round(float(abs((pose-z[4]+180)%360-180)),6)])
    print(json.dumps(stats))

calibrate(files,provenance,gt,casts)
stress(files,provenance,gt,casts)
