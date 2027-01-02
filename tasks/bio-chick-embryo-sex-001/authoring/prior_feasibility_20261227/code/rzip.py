"""HTTP-range-backed read-only file object so zipfile can read members of the remote Zenodo zips."""
import urllib.request, zipfile, sys, io
UA={'User-Agent':'generic-research-client'}
class RFile(io.RawIOBase):
    def __init__(s,url):
        s.url=url; s.pos=0; s.cache={}
        r=urllib.request.urlopen(urllib.request.Request(url,method='HEAD',headers=UA),timeout=60)
        s.size=int(r.headers['Content-Length'])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.pos
    def seek(s,o,w=0):
        s.pos = o if w==0 else (s.pos+o if w==1 else s.size+o); return s.pos
    def read(s,n=-1):
        if n<0: n=s.size-s.pos
        n=min(n,s.size-s.pos)
        if n<=0: return b''
        h=dict(UA); h['Range']=f'bytes={s.pos}-{s.pos+n-1}'
        for t in range(5):
            try:
                d=urllib.request.urlopen(urllib.request.Request(s.url,headers=h),timeout=300).read(); break
            except Exception as e:
                if t==4: raise
        s.pos+=len(d); return d
    def readinto(s,b):
        d=s.read(len(b)); b[:len(d)]=d; return len(d)
def open_zip(stage):
    url=f'https://zenodo.org/records/20316359/files/{stage}.zip?download=1'
    import urllib.request as u
    # resolve redirect
    r=u.urlopen(u.Request(url,method='HEAD',headers=UA),timeout=60); final=r.geturl()
    return zipfile.ZipFile(io.BufferedReader(RFile(final),buffer_size=1<<20))
