"""Author's alphabet audit. Use external cut source to check proposed readings separately.
No mass, angular, indexing, or physical assembly fields enter this code."""
from pathlib import Path
import sys
from balance import census,glyphs,cdist
from render import ink
from PIL import Image
import numpy as np

def forensic(p,txt):
    roster=(p/'repertoire.txt').read_text().split()
    n=len(roster)
    readings=txt.read_text().strip().split('\n\n')
    audit=[];gallery=[];old_ids=[]
    for k,source in enumerate(census(p)[:2]):
        d=glyphs(source)
        originals=[ink(pair[k],['qiji','Zhi'][k],(126 if k==0 else 96)) for pair in roster]
        if k==0:originals=[np.pad(x,((5,5),(5,5))) for x in originals]
        z=glyphs([x.astype('f')/255 for x in originals])
        mat=cdist(d.reshape(n,-1),z.reshape(n,-1))/28
        ids=np.argmin(mat,axis=1)
        assert len(set(ids))==len(ids)
        print('Source only, n / max match / min wrong',n,np.sort(mat,axis=1)[:,0].max(),np.sort(mat,axis=1)[:,1].min())
        read=''.join(readings[k].split())
        print('Disagreements with prior AI reading',sum(read[j]!=roster[i][k] for j,i in enumerate(ids)))
        verified=''.join(roster[i][k] for i in ids)
        audit.append('\n'.join(verified[j:j+16] for j in range(0,n,16)))
        old_ids.append(np.argsort(ids))
        gallery.append(np.stack([np.array(Image.fromarray(x).resize((64,64))) for x in source[np.argsort(ids)]]))
    (p/'source_check.txt').write_text('\n\n'.join(audit)+'\n')
    a=1-np.array(Image.open(p/'specimen.png')).reshape(-1,90,12,2,90).transpose(0,2,3,1,4).reshape(-1,2,90,90)[:,:,5:-5,5:-5]/255
    a=np.stack([np.array(Image.fromarray(x.astype('f')).resize((64,64))) for x in a.reshape(-1,80,80)]).reshape(-1,2,64,64)
    arr=np.stack((gallery[0],a[:,0],a[:,1],gallery[1]),axis=1)
    for i in range(6):
        g=arr[96*i:96*i+96].reshape(16,6,4,64,64).transpose(0,3,1,2,4).reshape(16*64,6*4*64)
        im=np.clip(255-255*g,0,255).astype('uint8')
        im[::64]=186;im[:,::256]=52
        Image.fromarray(im).save(p/f'audit{i}.png')
if __name__=='__main__':forensic(Path(sys.argv[1]),Path(sys.argv[2]))
