from PIL import Image, ImageDraw, ImageFilter
import numpy as np
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
rng = np.random.default_rng(853)
truth = []
for i in range(10):
    # Project normalized time and voltage divisions into the camera plane.
    a, b = rng.uniform(-.009, .009, 2)
    H = np.array([[69, rng.uniform(-10,10), 480],
                  [rng.uniform(-7,7), -65, 360], [a,b,1]])
    def project(x,y):
        u,v,w = H @ [x,y,1]
        return (round(u/w),round(v/w))
    screen = Image.new("RGB",(960,720),"#091920")
    d = ImageDraw.Draw(screen)
    for x in range(-5,6):
        d.line([project(x,-4),project(x,4)],"#406064",1+int(x==0))
    for y in range(-4,5):
        d.line([project(-5,y),project(5,y)],"#406064",1+int(y==0))
    for x in [-5,5]:
        for y in [-4,4]:
            u,v = project(x,y)
            d.ellipse((u-4,v-4,u+4,v+4),"#ff7551")
    f,g = rng.uniform(.35,.76,2)
    p,q = rng.uniform(0,6,2)
    def signal(x):
        return 1.34*np.sin(2*np.pi*f*x+p)+.77*np.sin(2*np.pi*g*x+q)+.41*np.sin(8*x+q)
    truth.append([round(float(signal(x)),6) for x in np.arange(-4.5,4.6,.5)])
    pts = [project(x,signal(x)) for x in np.linspace(-5,5,4001)]
    d.line(pts,"#2dfc92",3)
    screen = Image.blend(screen,screen.filter(ImageFilter.GaussianBlur(4)),.26)
    screen.save(root/"environment/assets"/f"sweep{i:02}.png")
(root/"tests/gt.json").write_text(json.dumps(truth,indent=2)+"\n")
