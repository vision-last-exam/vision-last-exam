"""Close visual neighbours in each hand. Inspector need not know the machine state."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from balance import census,read_atlas,solve,cdist,reactions
def pairs(p):
    roster=(p/'repertoire.txt').read_text().split()
    n=len(roster)
    old,brush,d,m=census(p)
    joins,margins=read_atlas(p/'letters.png',[old,brush])
    a,b=joins
    idx=[np.argsort(x) for x in joins]
    mass=m.round().astype(int)[idx[1]]
    w=mass[a].reshape(36,16)
    dat=d.argmax(0)
    ref=solve(w,dat)[0]
    print('unit reactions',reactions(w))
    for k,g in enumerate([old,brush]):
        patterns=np.array(Image.open(p/'letters.png')).reshape(-1,28,24,2,28).transpose(3,0,2,1,4).reshape(2,n,-1)[k]
        dist=cdist(patterns,patterns)/28
        i,j=np.triu_indices(n,1)
        lst=np.argsort(dist[i,j])[:30]
        print('type, rank, label, RMS difference, first and second in reading sheets, masses, changed optimum?')
        for rank,h in enumerate(lst):
            x,y=i[h],j[h]
            u,v=idx[k][x],idx[k][y]
            pair=roster[x][k]+roster[y][k]
            mp=mass.copy();mp[x],mp[y]=mass[y],mass[x]
            alt=solve(mp[a].reshape(36,16),dat)[0]
            print(k,rank+1,pair,round(dist[x,y],2),f'{u//16+1}.{u%16+1}',f'{v//16+1}.{v%16+1}',mass[x],mass[y],alt[1:]!=ref[1:])
if __name__=='__main__':pairs(Path(sys.argv[1]))
