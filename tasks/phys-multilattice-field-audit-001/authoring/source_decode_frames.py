import bz2,subprocess,numpy as np,re
from pathlib import Path
for f in sorted(Path('.').glob('sum_*.cbf.bz2')):
 p=f.with_suffix('').with_suffix('.npy')
 if p.exists():continue
 try:b=bz2.decompress(f.read_bytes())
 except Exception:continue
 start=b.find(b'\x0c\x1a\x04\xd5');assert start>0
 d=subprocess.run(['./decode'],input=b[start+4:],capture_output=True,check=True)
 a=np.frombuffer(d.stdout,dtype='<i4').reshape(2527,2463)
 print(f.name,a.min(),a.max(),re.search(b'Start_angle ([^\\r]+)',b[:start]).group(1))
 np.save(p,a)
