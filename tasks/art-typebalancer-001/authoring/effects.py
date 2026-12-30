"""Sensitivity tests and review sheets from public media and documented letter annotations."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from balance import census,read_atlas,reactions,solve

def run(p,atlas,out):
    out.mkdir(exist_ok=True)
    words=(p/'repertoire.txt').read_text().split()
    old,brush,red,g=census(p)
    (a,b),_=read_atlas(atlas,[old,brush])
    ix,iy=np.argsort(a),np.argsort(b)
    mass=g.round().astype(int)[iy]
    w=mass[a].reshape(36,16)
    d=red.argmax(0)
    ranked=solve(w,d)
    print('untrimmed',reactions(w), 'best two',ranked)
    for i,j in (('繽','續'),('攔','欄'),('針','鉞'),('烏','鳥'),('閔','闥'),('譯','繹'),('責','貴')):
        u,v=([s[0] for s in words].index(k) for k in (i,j))
        wrong=mass.copy()
        wrong[u],wrong[v]=mass[v],mass[u]
        alt=solve(wrong[a].reshape(36,16),d)[0]
        xy=lambda t:(int(t//16+1),int(t%16+1))
        print(i,j,xy(ix[u]),xy(ix[v]),xy(iy[u]),xy(iy[v]),int(mass[u]),int(mass[v]),alt)
    print('ignore axial position',solve(w.mean(1)[:,None].repeat(16,1),d)[0])
    print('reverse direction',solve(np.roll(w[::-1],1,axis=0),-d%36)[0])
    print('swap trays',solve(np.roll(g.round(),288)[iy][a].reshape(36,16),d)[0])
    # Numbered four-ink comparison pages and row-by-row inspection index.
    key=np.asarray(Image.open(p/'specimen.png')).reshape(-1,90,12,2,90)
    key=key.transpose(0,2,3,1,4).reshape(-1,2,90,90)
    log=['entry,forms,frame_zero_based,column,tray,tray_row,tray_column']
    for page in range(6):
        board=Image.new('L',(4*400,24*116),238)
        draw=ImageDraw.Draw(board)
        for i in range(96):
            k=96*page+i
            f,c=divmod(int(ix[k]),16)
            t,r=divmod(int(iy[k]),288)
            r,j=divmod(r,16)
            x=i%4*400;y=i//4*116
            loc=f'{k+1:03}  f{f*4:03} c{c+1:02}    T{t+1} r{r+1:02} c{j+1:02}'
            log.append(f'{k+1},{words[k]},{f*4},{c+1},{t+1},{r+1},{j+1}')
            draw.text((x+6,y+1),loc,fill=0)
            parts=[(1-old[ix[k]])*255,key[k,0],key[k,1],(1-brush[iy[k]])*255]
            for q,part in enumerate(parts):
                im=Image.fromarray(np.round(part).astype('uint8')).resize((96,96))
                board.paste(im,(x+4+96*q,y+15))
        board.save(out/f'proof{page+1}.png')
    (out/'index.csv').write_text('\n'.join(log)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
