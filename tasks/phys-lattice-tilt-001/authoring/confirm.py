"""Read the assignment masks, atom species and local fit vector independently.
The two stored averages are not used to compute the regrouped means.
"""
from pathlib import Path
import io
import sys
import zipfile
import json

from scipy.io import loadmat
import numpy as np


def retrieve(archive,prefix,fields):
    with zipfile.ZipFile(Path(sys.argv[1])/archive) as z:
        f=next(n for n in z.namelist() if Path(n).name.startswith(prefix) and n.endswith(".mat"))
        data=loadmat(io.BytesIO(z.read(f)),variable_names=fields)
        return [data[x] for x in fields]


typ,=retrieve("Final atomic structure.zip","ManualTracingAndClassification_PdPt_200629",["Typ"])
inside,=retrieve("Indices of surface Pd.zip","RemoveSurfPdIndex_PdPt_200629",["RemSurfPdStrInd"])
sites,=retrieve("Code_PdPt.zip","FCCFittingData_PdPt_200629",["posDisp"])
param,=retrieve("Code_PdPt.zip","LocalFCCFittingData_PdPt_200629",["LocLC"])
labels=typ.ravel()[inside.ravel().astype(bool)][sites[:,6]>0]
assert (len(typ.ravel()),inside.sum(),labels.size)==(22344,18644,18596)
truth=json.loads((Path(__file__).resolve().parents[1]/"tests/gt.json").read_text())
for i,k in enumerate(("Pd","Pt"),1):
    vals=param.ravel()[labels==i]
    print(k,"sites",len(vals),"mean",vals.mean(),"dispersion",vals.std())
    assert abs(truth[k]-float(vals.mean()))<1e-10
