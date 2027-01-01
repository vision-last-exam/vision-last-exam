import struct,csv,sys
d=open('dl/shp/GLOBAL_NEW_CRATERS_180.DBF','rb').read()
n,h,r=struct.unpack('<IHH',d[4:12])
f=[];p=32
while d[p]!=13:
    f.append((d[p:p+11].split(b'\0')[0].decode(),d[p+16]));p+=32
rows=[]
for i in range(n):
    q=h+i*r+1;o={}
    for k,l in f:
        o[k]=d[q:q+l].decode().strip();q+=l
    rows.append(o)
w=csv.DictWriter(open('craters.csv','w'),[k for k,_ in f]);w.writeheader();w.writerows(rows)
print(f,n)
rows.sort(key=lambda o:-float(o[[k for k,_ in f if 'diam' in k.lower()][0]]))
for o in rows[:70]:print(*o.values())
