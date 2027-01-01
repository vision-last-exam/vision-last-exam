import csv,json,urllib.request,re,os,sys
from concurrent.futures import ThreadPoolExecutor
rows=list(csv.DictReader(open('craters.csv')))
C=[(float(r['lat']),float(r['lon']),r['before_img'].strip(),r['after_img'].strip(),float(r['diam_m'])) for r in rows]
C.sort(key=lambda c:-c[4]);C=C[:95]
C=[(20.7135,-24.3302,'F20130317','F20130317',18.8),(-17.167,-20.401,'F20130911','F20130911',34.0)]+C
json.dump(C,open('C.json','w'))
def get(i):
    f=f'ode/{i:03d}.json'
    if os.path.exists(f):return
    la,lo,*_=C[i];lo%=360
    P=[]
    for off in (0,100,200):
        u=f"https://oderest.rsl.wustl.edu/live2/?query=product&results=m&output=JSON&target=moon&ihid=LRO&iid=LROC&pt=EDRNAC4&minlat={la-.002:.4f}&maxlat={la+.002:.4f}&westlon={lo-.002:.4f}&eastlon={lo+.002:.4f}&limit=100&offset={off}"
        for t in range(3):
            try:
                d=json.load(urllib.request.urlopen(u,timeout=90));break
            except Exception as e:d=None
        if not d:break
        p=d['ODEResults'].get('Products')
        if not isinstance(p,dict):break
        p=p['Product'];p=p if isinstance(p,list) else [p]
        P+=p
        if len(p)<100:break
    out=[]
    for x in P:
        n=x['ODE_notes']['ODE_note'];rec=[s for s in n if s.startswith('"LROLRC')]
        if not rec:continue
        q=next(csv.reader([rec[0]],skipinitialspace=True))
        out.append([s.strip() for s in q])
    json.dump(out,open(f,'w'));print(i,C[i][:2],C[i][4],len(out),flush=True)
with ThreadPoolExecutor(5) as ex:list(ex.map(get,range(len(C))))
