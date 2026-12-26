"""Replot four synchronized NOAA extracts as simulated circular chart recordings."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime, timedelta
from math import radians,sin,cos,floor,ceil
from hashlib import sha256
from functools import lru_cache
import argparse,json
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
Q=3
PAPER='#EFF2EF'
NAVY='#102D40'
INK='#324C5D'
GRID='#CDD8DB'
COLORS=['#08756B','#864499','#175D9E','#B85021']
@lru_cache(None)
def font(sz):
    return ImageFont.load_default(size=sz*Q)

# Each tuple sets centre offsets, radii, radial calibration bearing, signed
# angle between samples in degrees, and whether lower levels plot outside.
SPECS=[
  [(+13,-18,180,604, -86, 4.25,0),(-22, -8,172,573, -103,-4.1,1),
   (-18,+17,163,580,  77,-4.30,0),(+18,-14,190,570,  97, 4.0,0)],
  [(-21,+17,168,578, 106,-4.20,1),(+14, -6,154,592,-105, 4.3,0),
   (-21,+12,194,596, -70, 4.05,1),(+18,+23,169,611,  89,-4.15,0)],
  [(-19,-18,193,606, -76,-4.05,0),(+21,+19,161,610,  90, 4.2,1),
   (+19,+12,168,616, 110,-4.25,0),(-17,-16,168,590, -98, 4.1,1)],
  [(+21, -9,174,566,  89, 4.35,1),( +8,+15,172,581, -90,-4.05,0),
   (-21,+20,188,572, -72, 4.15,0),(-14,-16,166,614, 103,-4.3,1)]]

def draw_text(d,xy,s,sz,color=INK,anc='mm'):
    d.text(xy,str(s),font=font(sz),fill=color,anchor=anc)

def header(name,levels):
    img=Image.new('RGB',(3000*Q,264*Q),PAPER)
    d=ImageDraw.Draw(img)
    d.rectangle((0,0,img.width,134*Q),fill=NAVY)
    d.rectangle((40*Q,30*Q,50*Q,103*Q),fill='#8CDDCF')
    def note(x,y,s,sz,color,anc='lm'):
        draw_text(d,(x*Q,y*Q),s,sz,color,anc)
    note(82,68,name+'    /    TIDAL RECORDS',54,'#FFFFFF')
    note(2950,47,'OBSERVATION INDEX    0 TO 71      /      30 MIN STEPS',30,'#DAECEB','rm')
    note(2950,93,'RADIAL SCALE    CENTIMETRES FROM LOCAL MEAN SEA LEVEL',26,'#BFDBDD','rm')
    a,b,g,h=[n//10 for n in levels]
    for x in [520,1030,1630,2310]:
        d.line((x*Q,166*Q,x*Q,230*Q),fill='#C1CDCB',width=2*Q)
    for x,label,col in [(275,f'A  >=  {a:+d}',COLORS[0]),(775,f'B  <=  {b:+d}',COLORS[1]),
                        (1330,'G  =  C  -  D',NAVY),(1970,f'BASE     G  >=  {g:+d}',NAVY),
                        (2650,f'TIGHT     G  >=  {h:+d}',NAVY)]:
        note(x,196,label,43,col,'mm')
    return img.resize((3000,264),Image.Resampling.LANCZOS)

def dial(index,spec,levels):
    dx,dy,inner,outer,bearing,step,rev=spec
    col=COLORS[index]
    w=1464
    img=Image.new('RGB',(w*Q,w*Q),PAPER)
    d=ImageDraw.Draw(img)
    d.rounded_rectangle((0,0,img.width-1,img.height-1),28*Q,fill='#FEFEFC',outline='#D0DAD8',width=Q*2)
    X,Y=(w//2+dx)*Q+1,(w//2+dy)*Q+1
    def xy(a,r):
        return X+round(cos(radians(a))*r*Q),Y+round(sin(radians(a))*r*Q)
    def rect(xy_,r):
        u,v=xy_
        t=round(r*Q)
        return u-t,v-t,u+t,v+t
    def circ(xy_,r,color=None,stroke=None,size=1):
        d.ellipse(rect(xy_,r),fill=color,outline=stroke,width=max(1,round(size*Q)))
    def ray(a,rs,re,color,size):
        d.line([xy(a,rs),xy(a,re)],fill=color,width=round(size*Q))
    start=bearing+180-35.5*step
    end=start+71*step
    lo,hi=sorted((start,end))
    def arc(radius,color,size,span=0):
        wid=round(size*Q)
        d.arc(rect((X,Y),radius+(wid-1)/2/Q),lo-span,hi+span,fill=color,width=wid)
    low=floor((min(levels)-50)/200)*20
    high=ceil((max(levels)+50)/200)*20
    def radius(cm):
        f=(cm-low)/(high-low)
        if rev:f=1-f
        return inner+(outer-inner)*f
    for i in range(72):
        a=start+i*step
        major=i%6==0 or i==71
        ray(a,inner,outer+10 if major else outer+6,'#9CAFB6' if major else GRID,1.65 if major else 1)
        if i in (0,71):
            circ(xy(a,outer+43),24,NAVY if i==0 else '#FEFEFC',NAVY,2.3)
            draw_text(d,xy(a,outer+43),i,24,'white' if i==0 else NAVY)
        elif major:
            draw_text(d,xy(a,outer+37),i,26,INK)
    # Radial labels lie on a single line through the centre in the unrecorded sector.
    spacing=5 if high-low>140 else 2
    for n in range(low,high+1,spacing):
        r=radius(n)
        edge=n in (low,high)
        major=n%20==0
        c=NAVY if edge else '#718898' if n==0 else '#9CAFB6' if major else GRID
        arc(r,c,3 if edge else 2.3 if n==0 else 1.55 if major else 1)
        if major:
            # Short curved tick arms connect the chart to the text without crossing it.
            pad=1900/r
            cut=180-abs(step)*35.5
            for sign in (-1,1):
                d.arc(rect((X,Y),r),bearing+(pad if sign>0 else -cut),bearing+(cut if sign>0 else -pad),fill=c,width=Q*(2 if edge else 1))
            draw_text(d,xy(bearing,r),str(n),25 if edge else 23,NAVY if edge else INK)
    # Centre sight and channel key.
    circ((X,Y),inner-33,'#F0F5F4','#D3DFDF',1.5)
    circ((X,Y),14,None,'#A8BDBF',1)
    circ((X,Y),5,NAVY)
    draw_text(d,(X,Y-66*Q),'ABCD'[index],66,col)
    draw_text(d,(X,Y+57*Q),'cm',31,INK)
    pts=[xy(start+i*step,radius(v/10)) for i,v in enumerate(levels)]
    d.line(pts,fill='#FEFEFC',width=Q*6)
    d.line(pts,fill=col,width=Q*3)
    for point in pts:
        circ(point,8,'white')
        circ(point,5.8,col)
    return img.resize((w,w),Image.Resampling.LANCZOS)

def aggregate(values,thresholds):
    A,B,C,D=values
    a,b,g,h=thresholds
    result={}
    for name,t in [('base',g),('tight',h)]:
        missed=[''.join(k for k,x in zip('ABG',(aa<a,bb>b,cc-dd<t)) if x) for aa,bb,cc,dd in zip(A,B,C,D)]
        passed=[not v for v in missed]
        joined=passed.copy()
        for n in range(1,71):
            if passed[n-1] and passed[n+1]:joined[n]=True
        runs=[]
        start=None
        for n,ok in enumerate(joined+[False]):
            if ok and start is None:start=n
            if not ok and start is not None:
                if n-start>=4:
                    assert start>0 and n<72 and len(missed[start-1])==len(missed[n])==1
                    runs.append([start,n-1,missed[start-1],missed[n]])
                start=None
        result[name]=runs
    return result

def records(source,item,raw_dir=None):
    # Only the author-side tools have access to this frozen measurement extract.
    frozen=(HERE/'levels_mm.json').read_bytes()
    assert sha256(frozen).hexdigest()==source['levels_mm_sha256']
    key=next(k for k,v in source['charts'].items() if v==item)
    values=json.loads(frozen)[key]
    assert len(values)==4 and all(len(row)==72 for row in values)
    assert all(type(mm) is int for row in values for mm in row)
    if raw_dir is None:
        return values
    start=datetime.fromisoformat(item['start_utc']).replace(tzinfo=None)
    channels=[]
    for sid in item['stations']:
        data=(raw_dir/f'{sid}-201906.json').read_bytes()
        assert sha256(data).hexdigest()==source['stations'][sid]['sha256'], f'Archive digest mismatch for station {sid}'
        body=json.loads(data)
        assert body['metadata']['id']==sid
        sample=body['data'][item['sample_offset']:][:360:5]
        assert len(sample)==72
        assert all(r['q']=='v' and r['f']=='0,0,0,0' and r['t']==str(start+timedelta(minutes=30*i))[:16] for i,r in enumerate(sample))
        channels.append([int(Decimal(r['v'])*1000) for r in sample])
    assert channels==values, f"Source samples changed on {key}"
    return channels

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,help='directory holding the six archived NOAA responses')
    parser.add_argument('output',type=Path,help='scratch directory for regenerated charts and answers')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    source=json.loads((HERE/'source.json').read_bytes())
    answers={}
    for j,(key,item) in enumerate(source['charts'].items()):
        print(key,flush=True)
        vals=records(source,item,args.raw)
        answers[key]=aggregate(vals,item['thresholds_mm'])
        plate=Image.new('RGB',(3000,3240),PAPER)
        plate.paste(header(key,item['thresholds_mm']),(0,0))
        for i,series in enumerate(vals):
            pos=(24+(i%2)*1488,264+(i//2)*1488)
            plate.paste(dial(i,SPECS[j][i],series),pos)
        path=args.output/(key+'.png')
        plate.save(path)
        assert item['png_sha256']==sha256(path.read_bytes()).hexdigest(), f'PNG digest mismatch for {key}'
    (args.output/'answer.json').write_text(json.dumps(answers,indent=2)+'\n')
if __name__=='__main__':main()
