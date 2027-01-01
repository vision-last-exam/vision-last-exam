"""Render backslip from the distributed relative DEM. No archived imagery is embedded."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.signal import find_peaks

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'solution'))
from solve import U, T, N, tracks, section

z = np.asarray(Image.open(HERE.parent/'environment/assets/dem.png'))*.004
up, ranking = tracks(z)
cost, s, slip, down = ranking[0]
print("fits", len(ranking), up, ranking[:3])
assert s == 71
for h in [0, 20, 32]:
    x, r = section(z, h)
    print("section", h, "count", len(find_peaks(-r, prominence=.1, distance=8)[0]))
    if h == 32:
        print("nearest minima", sorted(x[find_peaks(-r)[0]], key=lambda i: abs(i-s))[:3])
for sigma in (.5, 1, 1.5, 2):
    for h in range(30, 35):
        x, r = section(z, h, sigma)
        sel = abs(x-s) <= 25
        print(sigma, h, x[sel][np.argmin(r[sel])])
for w in (7, 8, 9, 10):
    for sigma in (.75, 1, 1.5):
        best = tracks(z, sigma, w)[1][0]
        print(w, sigma, best[:3])
        assert best[1] == s

# Illuminate each block separately, avoiding a fake cliff at the cut.
dy, dx = np.gradient(gaussian_filter(z, .65))
light = (.48 + .89*(T[0]*dx+T[1]*dy))/np.sqrt(1+dx*dx+dy*dy)
fig = plt.figure(figsize=(13.6, 8.1), facecolor='#f7f6f2')
ink, cyan, gold = '#122d38', '#007c87', '#b74b1b'
fig.text(.048,.94,'Restoring a beheaded channel',fontsize=23,color=ink,weight='bold')
fig.text(.049,.896,'Cholame segment   /   Lk35b      •      USGS 3DEP, 1 m      •      Profile locations from Zielke et al. (2012), Table S1, row 16',color=ink,fontsize=11)
dy, dx = np.mgrid[-61:43:.2,-118:54:.2]
S = T[0]*dx+T[1]*dy
H = N[0]*dx+N[1]*dy
for j, delta in enumerate([0, 57.8]):
    ax = fig.add_axes([.048+j*.482,.452,.425,.395])
    pos = S+delta*(H>=20)
    X = U[0]+T[0]*pos+N[0]*H
    Y = U[1]+T[1]*pos+N[1]*H
    ax.imshow(map_coordinates(light,[Y,X],order=1),cmap='gray',vmin=-.22,vmax=1,
              extent=(-118,54,43,-61),aspect='equal')
    ax.set_title(['A    Present terrain','B    Opposite block shifted back 57.8 m'][j],
                 fontsize=13,loc='left',weight='bold',color=ink,pad=8)
    ax.plot([-118,54],[(20+118*N[0])/N[1], (20-54*N[0])/N[1]],color='#ffcf70',lw=1,ls=(0,(6,4)))
    ax.set_ylim(43,-61)
    ax.set_xlim(-118,54)
    for fit, v, base, label, tint in [(up,0,0,'U','#64f6ee'),(down,32,s,'D','#ffb68f')]:
        h = np.array([-20,20]) if not v else np.array([20,50])
        shift = delta if v else 0
        line = fit[2]+fit[0]*(h-16)-shift
        ax.plot(T[0]*line+N[0]*h,T[1]*line+N[1]*h,ls='--',color=tint,lw=1.7)
        x,y = T*(base-shift)+N*v
        ax.scatter(x,y,s=70,edgecolor=ink,facecolor=tint,zorder=5)
        ax.text(x+(5 if v==0 else -8),y-4,label,color=tint,fontsize=11,weight='bold',
                bbox=dict(facecolor=ink,alpha=.88,pad=2,edgecolor='none'))
    ax.plot([-111,-91],[36,36],lw=3,color='white')
    ax.text(-111,32,'20 m',fontsize=9,color='white',bbox=dict(facecolor=ink,alpha=.7,pad=1))
    ax.axis('off')
fig.text(.049,.418,'Both crops retain the asset orientation. Dashed lines show fitted reach directions. The gold cut follows the local mapped trace.',fontsize=10,color=ink)
ax = fig.add_axes([.065,.123,.42,.224])
x,r=section(z,32)
ax.plot(x,r,color=ink,lw=1.7)
for q, name in [(8,'D8'),(71,'D'),(138,'Next')]:
    v=r[x==q][0]
    ax.scatter(q,v,color=gold,s=35,zorder=5)
    ax.text(q,v-2.1,name,color=gold,ha='center',weight='bold')
ax.set(xlim=(-9,158),ylim=(51,72),xlabel='Along-section coordinate s (m)',ylabel='Relative height (m)')
ax.set_title('C    Downstream section',fontsize=12,loc='left',color=ink,weight='bold')
ax2 = fig.add_axes([.576,.123,.385,.224])
d=np.linspace(47,68,250)
ax2.axvspan(55,60,color='#dcebe6')
ax2.plot(d,abs(slip-d),color=cyan,lw=2)
ax2.scatter([57.8],[abs(slip-57.8)],color=gold,s=45,zorder=5)
ax2.text(57.5,8.6,'Published\nrange',ha='center',fontsize=9,color=ink)
ax2.text(60,.45,'57.78 m fit',color=gold,weight='bold')
ax2.set(xlim=(47,68),ylim=(-.4,11.5),xlabel='Applied backslip (m)',ylabel='Lateral misfit (m)')
ax2.set_title('D    Projected centre lines at the midplane',fontsize=12,loc='left',color=ink,weight='bold')
for a in [ax,ax2]:
    a.spines[['top','right']].set_visible(False)
    a.tick_params(labelsize=9,colors=ink)
    a.set_facecolor('#f7f6f2')
    a.grid(axis='y',alpha=.2)
fig.text(.049,.023,'Both panels use the same light. No vertical adjustment or terrain infill. The fit measures horizontal continuity and allows for erosion.',fontsize=9,color=ink)
fig.savefig(HERE/'evidence_crops.png',dpi=120)
