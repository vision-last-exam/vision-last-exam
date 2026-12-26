import json,sys,numpy as np
from pathlib import Path
from geometry import ply
from raycast import Mesh,query
assets=Path(sys.argv[1]);poses=json.load(open(sys.argv[2]));cal=json.load(open(assets/'calibration.json'));K={k:np.array(c['camera_K']) for k,c in cal.items()}
qs=json.load(open(assets/'queries.json'));out={};meshes={}
for q in qs:
 u,v=q['source'],q['target']
 if u not in meshes:meshes[u]=Mesh(*ply(assets/u/'model.ply'))
 z=query(meshes[u],poses,K,u,v,q['source_uv'])
 if z is None:raise RuntimeError('no surface intersection: '+q['id'])
 out[q['id']]=z[0]
Path(sys.argv[3]).write_text(json.dumps({'poses':poses,'rays':out},indent=2)+'\n')
