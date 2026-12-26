#!/usr/bin/env python3
import argparse,json,math
from pathlib import Path

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key "+k)
        out[k]=v
    return out

def no_constant(s):
    raise ValueError("invalid constant "+s)

def load(path):
    p=Path(path)
    if p.stat().st_size>2*1024*1024:raise ValueError("JSON too large")
    return json.loads(p.read_text(encoding="utf8"),object_pairs_hook=unique,parse_constant=no_constant)

def valid_box(b):
    if not isinstance(b,list) or len(b)!=4:return False
    try:
        if not all(type(v) in (int,float) and math.isfinite(v) for v in b):return False
        x,y,w,h=b
        return x>=0 and y>=0 and w>0 and h>0 and x+w<=1920+1e-6 and y+h<=1080+1e-6
    except (ValueError,OverflowError):return False

def compare(p,g):
    if g is None:return p is None,{"visibility_ok":p is None}
    if not valid_box(p):return False,{"visibility_ok":False,"reason":"invalid or missing box"}
    px,py,pw,ph=p; gx,gy,gw,gh=g
    ix=max(0,min(px+pw,gx+gw)-max(px,gx))
    iy=max(0,min(py+ph,gy+gh)-max(py,gy))
    inter=ix*iy
    iou=inter/(pw*ph+gw*gh-inter)
    dx=abs(px+pw/2-gx-gw/2);dy=abs(py+ph/2-gy-gh/2)
    tx=max(3.,.25*gw);ty=max(3.,.25*gh)
    ok=iou>=.50 and dx<=tx and dy<=ty
    return ok,{"visibility_ok":True,"iou":iou,"center_error_xy":[dx,dy],"center_tolerance_xy":[tx,ty]}

def evaluate(gt,pred):
    expected=gt["tracks"]; total=sum(len(v) for v in expected.values())
    schema_ok=isinstance(pred,dict) and set(pred)=={"tracks"} and isinstance(pred.get("tracks"),dict)
    tracks=pred["tracks"] if schema_ok else {}
    errors=[]; measurements=[]; passed=0
    if not schema_ok:errors.append({"schema":"Root must contain tracks only"})
    if set(tracks)!=set(expected):
        schema_ok=False;errors.append({"schema":"query IDs missing or extra"})
    for q,targets in expected.items():
        vv=tracks.get(q)
        if not isinstance(vv,dict):
            schema_ok=False;errors.append({"query":q,"schema":"missing/nonobject mapping"})
            continue
        if set(vv)!=set(targets):
            schema_ok=False;errors.append({"query":q,"schema":"target frames missing or extra"})
        for f,g in targets.items():
            if f not in vv:
                errors.append({"query":q,"frame":f,"reason":"missing key"});continue
            p=vv[f]
            ok,info=compare(p,g)
            row={"query":q,"frame":f,"pass":ok,**info}
            measurements.append(row)
            if ok:passed+=1
            else:errors.append({**row,"expected":g,"actual":p})
    return {"checks_total":total,"checks_passed":passed,"reward":int(schema_ok and passed==total),"schema_ok":schema_ok,"measurements":measurements,"errors":errors}

def main():
    p=argparse.ArgumentParser()
    for arg in ["gt","pred","reward","report"]:p.add_argument("--"+arg,required=True)
    a=p.parse_args()
    gt=load(a.gt)
    try:result=evaluate(gt,load(a.pred))
    except (OSError,ValueError,UnicodeError,TypeError,RecursionError,OverflowError) as e:
        result={"checks_total":sum(len(v) for v in gt["tracks"].values()),"checks_passed":0,"reward":0,"schema_ok":False,"errors":[{"reason":str(e)}],"measurements":[]}
    Path(a.reward).parent.mkdir(parents=True,exist_ok=True)
    Path(a.report).parent.mkdir(parents=True,exist_ok=True)
    Path(a.reward).write_text(str(result["reward"])+"\n",encoding="utf8")
    Path(a.report).write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(f'{result["checks_passed"]}/{result["checks_total"]}; reward {result["reward"]}')
if __name__=="__main__":main()
