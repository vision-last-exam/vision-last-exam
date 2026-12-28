"""Offline checks on the published files, including competing address assignments."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"solution"))
import readout
import numpy as np


def main(tmp):
    workspace=tmp/"workspace"
    shutil.copytree(ROOT/"environment/assets", workspace)
    env=dict(os.environ, VLE_WORKSPACE_DIR=str(workspace),VLE_LOG_DIR=str(tmp),
             VLE_PYTHON=sys.executable)
    ans=workspace/"answer.json"
    gt=json.loads((ROOT/"tests/gt.json").read_text())
    rows=json.loads((ROOT/"authoring/addresses.json").read_text())
    assert len({tuple(v[:2]) for v in gt.values()}|set(readout.ANCHORS))==144
    for key, (x,y,a,b,d,f,g) in gt.items():
        rec=rows[key]
        assert rec["first_row"]==528+12*d+y and rec["band"]==readout.PATTERN[y%6][x%6]
        for tag,lag,flip in [("even",a,f),("odd",b,g)]:
            assert rec[tag+"_first"]==240+x+12*(lag+239*flip)
            assert rec[tag+"_last"]==240+x+12*(lag+239*(1-flip))

    def verify(expected):
        subprocess.run(["bash",str(ROOT/"tests/test.sh")],env=env,check=True,capture_output=True)
        assert (tmp/"reward.txt").read_text().strip()==str(expected)
        assert json.loads((tmp/"report.json").read_text())["reward"]==expected

    verify(0)
    subprocess.run(["bash",str(ROOT/"solution/solve.sh")],env=env,check=True)
    verify(1)
    correct=json.loads(ans.read_text())
    assert correct==gt
    print("Address audit, native Oracle=1 and Nop=0 passed.")
    bad=[b"",b"\xff",b"[]",b"null",b"{",b"{}",
         b'{"L001":null,'+json.dumps(gt).encode()[1:],
         b'{"L\\u0030\\u00301":null,'+json.dumps(gt).encode()[1:]]
    bad.extend(json.dumps(v).encode() for v in [
        dict(gt,R=[0]*7),dict(gt,**{" L001":gt["L001"]}),dict(list(gt.items())[1:]),
        dict(gt,L001=gt["L002"]),dict(gt,L001=None),dict(gt,L001=gt["L001"][:-1]),
        dict(gt,L001=gt["L001"]+[0])])
    for j,(lo,hi) in enumerate([(0,11),(0,11),(-5,5),(-5,5),(-3,3),(0,1),(0,1)]):
        assert {lo,hi}.issubset({row[j] for row in gt.values()})
        for v in (lo-1,hi+1,str(gt["L001"][j]),float(gt["L001"][j]),None,
                  False,True,float("nan"),float("inf")):
            row=gt["L001"].copy()
            row[j]=v
            bad.append(json.dumps(dict(gt,L001=row)).encode())
    for raw in bad:
        ans.write_bytes(raw)
        verify(0)
    print(len(bad),"invalid inputs returned 0 with normal exit; all 14 endpoints present.")

    def control(label,pred):
        ans.write_text(json.dumps(pred))
        n=sum(pred.get(k)==v for k,v in gt.items())
        verify(int(n==141))
        print(label,n,"/141; reward",int(n==141))

    data=readout.load(workspace)
    audits=[]
    pred,_=readout.recover(data,audit=audits)
    for a in audits:
        print(a)
        assert a["second_gap"]>0
    control("full",pred)
    control("text only",{k:[i%12,i//12,0,0,0,0,0] for i,k in enumerate(sorted(gt))})
    control("independent per-lane fits",readout.recover(data,independent=True)[0])
    control("one delay per lane",readout.recover(data,single_delay=True)[0])
    control("shifted labels",dict(zip(pred,list(pred.values())[1:]+[next(iter(pred.values()))])))
    for low,high in [(.025,.165),(.035,.19)]:
        control(f"band {low}..{high}",readout.recover(data,low,high)[0])
    control("discard 3 low bits",readout.recover(np.floor(data/8)*8)[0])


if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        main(Path(tmp))
