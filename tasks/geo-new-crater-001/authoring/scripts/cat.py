import json,glob,math
C=json.load(open('C.json'))
def parse(q):
    k=len(q)-1
    # locate from end
    fd,node=q[-1],q[-2]
    tcd,alt=float(q[-3]),float(q[-4])
    c=[float(x) for x in q[-12:-4]]
    clat,clon=float(q[-14]),float(q[-13])
    sslat,sslon=float(q[-20]),float(q[-19])
    naz,ssaz=float(q[-22]),float(q[-21])
    res,emi,inc,pha=map(float,q[-26:-22])
    pw,ph=float(q[-28]),float(q[-27])
    lines,samp=int(q[-31]),int(q[-30])
    start=[s for s in q if s[:2]=='20' and ':' in s][0]
    return dict(id=q[5],path=q[1],t=start,res=res,pw=pw,ph=ph,emi=emi,inc=inc,pha=pha,naz=naz,ssaz=ssaz,sslat=sslat,sslon=sslon,corners=c,lines=lines,samp=samp,node=node,fd=fd)
def suninfo(la,lo,o):
    a=math.radians
    p1,p2,dl=a(la),a(o['sslat']),a(o['sslon']-lo)
    cosz=math.sin(p1)*math.sin(p2)+math.cos(p1)*math.cos(p2)*math.cos(dl)
    az=math.degrees(math.atan2(math.sin(dl)*math.cos(p2),math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(dl)))%360
    return math.degrees(math.acos(cosz)),az
if __name__=='__main__':
    import sys
    lim=int(sys.argv[1])
    for i,c in enumerate(C[:lim]):
        try:R=json.load(open(f'ode/{i:03d}.json'))
        except:continue
        print(i,c)
        for q in sorted(R,key=lambda q:[s for s in q if s[:2]=='20' and ':' in s][0]):
            o=parse(q);z,az=suninfo(c[0],c[1],o)
            tag='<BEF' if o['id'][:-1]==c[2] else '<AFT' if o['id'][:-1]==c[3] else ''
            print('  ',o['id'],o['t'][:10],f"res{o['res']:.2f} emi{o['emi']:.0f} inc{z:.0f} sunaz{az:.0f}",o['node'],o['fd'],tag)
