import json,random,os
from PIL import Image
T=json.load(open('pack/truth.json'));ids=['5','10','16','17','26','29','37','46','49','56']
random.Random(9).shuffle(ids);W='/private/tmp/claude-501/blindws/newcrater';os.makedirs(W+'/images',exist_ok=True)
gt={};rows=[]
for n,i in enumerate(ids,1):
    t=T[i];k=f'pair_{n:02d}'
    for q in('before','after'):
        im=Image.open(f'pack/{int(i):03d}_{q}.png').convert('L');o=Image.new('L',im.size);o.putdata(list(im.getdata()));o.save(f'{W}/images/{k}_{q}.png',optimize=True)
    gt[k]=dict(xy=t['xy'],table_index=int(i),before_xy=t['before_xy'],diameter_m=t['d_m'],before=t['before'],after=t['after'],size=t['w'])
    sb,sa=t['sun_b'],t['sun_a'];rows.append(f"| {k} | {t['w']} x {t['w']} | {sb[1]} / {90-sb[0]} | {sa[1]} / {90-sa[0]} |")
json.dump(gt,open('ground_truth.json','w'),indent=1)
ins=f"""# Find the new crater

The folder `./images/` holds 10 pairs of spacecraft photographs of the surface of the Moon, `pair_01_before.png` / `pair_01_after.png` to `pair_10_before.png` / `pair_10_after.png`. In every pair the two photographs show the same ground, taken years apart.

Between the two photographs of a pair, a meteoroid struck the ground and left **exactly one new impact crater** with a diameter between 5 and 14 metres. Its rim, its shadowed wall and its sunlit wall are visible in the "after" photograph. The "before" photograph shows the same ground without it. Every other crater of that size in the "after" photograph is older and already existed in the "before" photograph.

About the images:

- 8-bit greyscale, north is up, east is right, scale 1.0 metre per pixel.
- The two photographs of a pair are not exactly registered. A small shift, rotation and scale difference remains, so the same ground point can be displaced by up to about 120 pixels.
- The Sun stood in a different direction in the two photographs, so slopes that are bright in one can be dark in the other. The table gives the azimuth of the Sun (degrees clockwise from north, the direction the light comes from) and its height above the horizon (degrees).
- Brightness was stretched separately for each image.

| pair | image size (pixels) | before: Sun azimuth / height | after: Sun azimuth / height |
|---|---|---|---|
""" + "\n".join(rows) + """

## Task

For each pair, give the position of the centre of the new crater in the **"after"** image, in pixels: `x` to the right and `y` down, with (0, 0) at the centre of the top-left pixel.

A position is correct if it lies within 8 pixels of the reference position. The task is passed only if all 10 positions are correct.

## Output

Write `./answer.json` with exactly these ten keys. Each value is a list of two numbers `[x, y]`:

```json
{
  "pair_01": [100.0, 200.0],
  "pair_02": [100.0, 200.0],
  "pair_03": [100.0, 200.0],
  "pair_04": [100.0, 200.0],
  "pair_05": [100.0, 200.0],
  "pair_06": [100.0, 200.0],
  "pair_07": [100.0, 200.0],
  "pair_08": [100.0, 200.0],
  "pair_09": [100.0, 200.0],
  "pair_10": [100.0, 200.0]
}
```

The numbers above only show the format.
"""
open(W+'/instruction.md','w').write(ins)
