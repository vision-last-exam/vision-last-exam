"""Compile pool.cpp beforehand. Write the multiplexed motion picture to cwd."""
import json,sys,subprocess as sp
from PIL import Image

case=sys.argv[1]
frames=json.load(open(case+'.json'))['frames']
indices=list(map(int,sys.argv[2:]))
args=['./pool','13' if case=='transfer' else '17']
def wire(f):
    return (' '.join(map(str,[f['mode'],*f['slope'],len(f['brass']),*f['brass'],
           *(x for p in f['coords'] for x in p)]))+'\n').encode()
if indices:
    for k in indices:
        rgb=sp.check_output(args,input=wire(frames[k]))
        Image.frombytes('RGB',(1440,1080),rgb).save(f'{case}{k}.png')
else:
    enc=sp.Popen(['ffmpeg','-v','warning','-nostdin','-y','-threads','1','-f','rawvideo','-s','1440x1080',
            '-pix_fmt','rgb24','-r','16','-i','-','-filter_threads','1','-vcodec','libx264','-threads','1',
            '-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-an','-map_metadata','-1',
            '-movflags','+faststart',case+'.mp4'],stdin=sp.PIPE)
    render=sp.Popen(args,stdin=sp.PIPE,stdout=enc.stdin)
    enc.stdin.close()
    for k,f in enumerate(frames):
        render.stdin.write(wire(f))
    render.stdin.close()
    assert render.wait()==enc.wait()==0
