"""Orthographic rack inspection. Slide coordinates are millimeters."""
import numpy as np
import cv2
import subprocess

cv2.setNumThreads(1)
FPS = 10
COUNT = 15
SIZE = 8.25
def sat(v):
    return np.clip(v, 0., 1.)


def brass(x, y, z, patina=1.):
    """Camera looks along +Y. y is the normal component towards the camera."""
    lam = sat(.37 + .42*y - .2*x - .22*z)
    # Long soft boxes and a narrow rim on polished brass.
    spec = (.78*np.exp(-((x+.36)*6.2)**2) +
            .44*np.exp(-((x-.62)*6.5)**2)) * (.35+.65*y)
    return ((lam*patina)[..., None]*[207, 145, 62] +
            spec[..., None]*[160, 150, 119])


def lathe(X, Z):
    # Two shaped end centers, steel shaft and brass collets.
    d = abs(Z)-27
    rad = np.full_like(d, 2.4)
    for dist, radius in [(11, 3.), (10, 4.), (9.6, 4.4), (9., 3.8),
                         (8.6, 4.4), (8., 4.6), (7.5, 4.1), (7., 3.),
                         (6.4, 3.6), (5.6, 5.), (5.35, 4.5), (4.7, 5.6),
                         (4.35, 6.), (4., 5.6), (3.8, 6.2), (2., 6.5),
                         (1.75, 6.), (1.45, 6.5), (1., 6.2), (.72, 4.7)]:
        rad[d < dist] = radius
    nx = np.clip(X/rad, -1., 1.)
    ny = np.sqrt(1.-nx**2)
    pat = .78+.19*np.sin(1.8*d)+.03*np.cos(15*d)
    col = brass(nx,ny,0.,pat)
    col = np.where((d > 11)[..., None], col*[.52,.79,1.36], col)
    bkg = (0.65+.25*np.cos(X*.19)+.11*np.sin(Z*.09))[..., None]*[24, 43, 51]
    return np.where(((abs(X) <= rad) & (d>=0))[..., None], col, bkg)


def veneer(u, z):
    # Common protective shoe, distinct from the inspected core wood.
    q = u + .27*np.sin(z*.24) + .18*np.cos(z*.33-u*.3)
    wave = q*6.3 + .7*np.sin(3.6*q)+1.6*np.sin(z*.116)
    t = (.86+.14*np.sin(wave) + .07*np.sin(2.1*wave+z*.37)
         +.053*np.sin(13.5*u+z*.29)+.04*np.cos(29*u-z*.68))
    return t[..., None]*[159, 72, 34]


def cladding(u, z, facing):
    a, d = abs(u), abs(z)
    metal = np.array([209., 156., 73.])
    enamel = np.array([18., 66., 70.])
    surface = veneer(u,z)
    edge = 5.62 if facing else 9.3
    def set_at(mask, col):
        nonlocal surface
        surface = np.where(mask[...,None], col, surface)
    border = np.minimum(edge-a, 27-d)
    set_at(border < 1., enamel)
    set_at((border < .29) | (abs(border-1.19)<.085), metal)
    set_at((d>22.) & (d<24.), enamel)
    set_at((abs(d-22.)<.12) | (abs(d-24.)<.1), metal)
    if facing:
        # Recess in the shoe for an adjustable pair of dogs.
        r = np.hypot(np.maximum(a-2.75,0.), d-13.5)
        set_at(r<2.6, metal)
        set_at(r<2.32, [47.,27.,15.])
        set_at(r<2.06, [18., 33., 36.])
        b = np.hypot(u,z*.54)
        angle = np.arctan2(u,z*.54)
        set_at(b<3.6, enamel)
        set_at((abs(b-3.4)<.11) | (b<1.72+.69*np.cos(angle*8)), metal)
        set_at((b<.89), [103., 43., 29.])
    else:
        # Pierced sunburst marquetry on the protective edge return.
        b = np.hypot(u,z*.36)
        angle = np.arctan2(u,z*.36)
        set_at(b<7.3, enamel)
        set_at((abs(b-6.9)<.09) | (abs(b-5.86)<.08), metal)
        star = 1.4 + 4.1*(.5+.5*np.cos(12*angle))**3
        set_at(b<star, metal)
        set_at((b<star-.6)&(b>1.85), [136., 76., 34.])
        set_at(b<1.68,[104.,48.,24.])
        set_at((b<1.38),metal)
    return surface


def station(angle, turn, feed, scale=1):
    h,w = 720*scale, 240*scale
    X, Z = np.meshgrid((np.arange(w,dtype='float32')+.5-w/2)/(SIZE*scale),
                       (np.arange(h,dtype='float32')+.5-h/2)/(SIZE*scale))
    s,c = np.sin(angle),np.cos(angle)
    img = lathe(X,Z)
    body = abs(Z)<27
    x = (X-9.3*s)/max(c,1.e-6)
    visible = (abs(x)<=5.62)&body
    side = (np.sign(s)*5.62*c+X)/(-s if abs(s)>1.e-6 else 1.e-6)
    for u, mask, facing, nx,ny in [(side,(abs(side)<=9.3)&body,False,-np.sign(s)*c,abs(s)),
                                   (x,visible,True,s,c)]:
        if not mask.any() or ny < 1.e-6:
            continue
        pat = cladding(u[mask],Z[mask],facing)
        l = .45+.52*ny-.24*nx
        sheen = .4*np.exp(-((nx+.37)*5.)**2) + .16*np.exp(-((nx-.45)*4.)**2)
        img[mask] = pat*l + sheen*np.array([76.,69.,51.])
    # Circular drivers with a collar and a turned face on a cylindrical shaft.
    for cam, z0 in [(turn,-13.5), (feed,13.5)]:
        x0 = -3. if cam==0 else 3.
        dz = Z-z0
        dx = X-c*x0-9.3*s
        shadow = visible & (np.hypot(x-x0-1., dz-1.)<2.4)
        img[shadow] *= .56
        for stand, diameter, extension in [(0.,4.2,.6),(.6,3.,1.55),
                                             (2.15,3.8,.65),(2.8,3.35,.34)]:
            r = diameter*.5
            chord = np.sqrt(np.maximum(0.,r*r-dz**2))
            a = -np.sign(s)*chord
            depth = (dx-c*a)/s if abs(s)>1.e-6 else -1.
            side = (depth>=stand) & (depth<=stand+extension) & (abs(dz)<=r)
            if side.any():
                n1,n2,n3 = c*a[side]/r,-s*a[side]/r,dz[side]/r
                img[side] = brass(n1,n2,n3)
            u = (dx-s*(stand+extension))/max(c,1.e-6)
            dist = np.hypot(u,dz)
            face = dist<r
            if face.any():
                nx, nz = u[face]/r, dz[face]/r
                bright = (.78+.13*np.cos(dist[face]*12)+.12*np.cos(dist[face]*5))
                img[face] = brass(s+.15*nx,c+.03*nx,.15*nz,bright)
        img[(dist<.74) & (abs(dz-.45*u)<.16)] = [61,31,16]
    out = np.clip(img,0,255).astype('uint8')
    if scale>1:
        out = cv2.resize(out,(240,720),interpolation=cv2.INTER_AREA)
    return out


def render(folder, rec, pages=24):
    # Split precomputation into independent axial halves of a station.
    bank = []
    for t in range(COUNT):
        angle = np.deg2rad(78 * np.cos(np.pi*t/(COUNT-1)))
        bank.append([station(angle, k, k, 2) for k in (0,1)])
    cmd = ["ffmpeg","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
           "-s","1920x720","-r",str(FPS),"-i","-","-an","-map_metadata","-1",
           "-filter_threads","1","-c:v","libx264","-preset","fast","-crf","25",
           "-threads","1","-pix_fmt","yuv420p","-movflags","+faststart",
           str(folder/"rack.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as movie:
        for page in range(pages):
            ids = rec['inspection'][8*page:8*(page+1)]
            for group in bank:
                frame = np.empty((720,1920,3),'uint8')
                for j,i in enumerate(ids):
                    a,b = rec['actions'][i]
                    frame[:360,j*240:(j+1)*240] = group[a][:360]
                    frame[360:,j*240:(j+1)*240] = group[b][360:]
                movie.stdin.write(frame.tobytes())
        movie.stdin.close()
        if movie.wait():
            raise RuntimeError("encoder failed")
