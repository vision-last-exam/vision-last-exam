"""Make inspection sheets from public exposures, preserving a few pixels around the marked loci."""
from pathlib import Path
import json
import sys

from PIL import Image, ImageDraw

root, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(root/'solution'))
import weave


def sheet(items, name, cols):
    w, h = items[0][1].size
    page = Image.new('RGB', (w*cols, (h+22)*((len(items)+cols-1)//cols)))
    pen = ImageDraw.Draw(page)
    for i, (tag, pic) in enumerate(items):
        x, y = (i%cols)*w, (i//cols)*(h+22)
        page.paste(pic, (x, y))
        pen.text((x+3, y+h+3), tag, fill='white')
    page.save(output/name)


assets = root/'environment/assets'
tubes, loops, ends = [], [], []
for clip in sorted(assets.glob('?.mp4')):
    key = clip.stem
    frames = [Image.fromarray(i[:, :, ::-1]) for i in weave.stream(clip)]
    if key in weave.NOTES['feed']:
        i, x, y = weave.NOTES['feed'][key]
        cut = frames[i].crop((x-130, y-60, x+130, y+60)).resize((520, 240))
        pen = ImageDraw.Draw(cut)
        pen.ellipse((247, 107, 273, 133), outline='cyan')
        tubes.append((f'{key}{i} reference point ({x}, {y})', cut))
    if key in weave.NOTES['bend']:
        i, x, y, a, b = weave.NOTES['bend'][key]
        cut = frames[i].crop((x-110, y-138, x+110, y+50)).resize((440, 376))
        pen = ImageDraw.Draw(cut)
        for mark, color in [(a, 'cyan'), (b, 'cyan'), (y, 'yellow')]:
            Y = (mark-y+138)*2
            pen.line((330, Y, 430, Y), fill=color, width=2)
        pen.ellipse((210, 266, 230, 286), outline='yellow')
        loops.append((f'{key}{i} bend depth {(y-a)/(b-a):.2f}', cut))
    img = Image.open(assets/(key+'.webp'))
    ends.append((key, img.resize((390, 210))))
sheet(tubes, 'free_strands.png', 3)
sheet(loops, 'hanging_loops.png', 2)
sheet(ends, 'last_exposures.png', 4)
