"""Exercise the actual shell verifier in a temporary local workspace."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


tests = Path(__file__).resolve().parents[1]/'tests'
gt = json.loads((tests/'gt.json').read_text())
key = next(iter(gt))
row = gt[key]
raw = json.dumps(gt)
bad = [None, '', '{', '[]', '{}', raw+'{}', ' '*65537, b'\xff',
       '{"'+key+'": {},'+raw[1:], '{" '+key+' ": {},'+raw[1:],
       raw.replace('"instruments":','"instruments": [], "instruments":',1),
       json.dumps({**gt,'extra':row}), json.dumps(dict(list(gt.items())[1:]))]
for field, value in [('junction_xy', None), ('junction_xy',[True,False]),
                     ('junction_xy',[0,255]), ('junction_xy',[1]),
                     ('instruments', row['instruments'][::-1]), ('instruments',{}),
                     ('upper_instrument',next(t for t in row['instruments'] if t!=row['upper_instrument'])),
                     ('extra',[]), ('upper_instrument',None)]:
    doc = copy.deepcopy(gt)
    doc[key][field] = value
    bad.append(json.dumps(doc))
x,y = row['junction_xy']
for mal in ['NaN','Infinity','-Infinity','1e999999','127.3200000000000000001']:
    bad.append(raw.replace(str(x),mal,1))

with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ,VLE_WORKSPACE_DIR=tmp,VLE_LOG_DIR=tmp,VLE_PYTHON=sys.executable)
    for doc,expect in [(s,0) for s in bad]+[(raw,1),(raw.replace(str(x),str(x+18),1),1)]:
        if doc is not None:
            (Path(tmp)/'answer.json').write_bytes(doc if isinstance(doc,bytes) else doc.encode())
        subprocess.run(['bash',str(tests/'test.sh')],env=env,check=True,stdout=subprocess.PIPE)
        assert int((Path(tmp)/'reward.txt').read_text()) == expect
        assert json.loads((Path(tmp)/'report.json').read_text())['reward'] == expect
print(len(bad),'negatives and two positives including the exact boundary passed')
