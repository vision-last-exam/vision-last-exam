"""Compile particle 1 and read both reference values from the fitted data.
python build.py source_directory fresh_output_directory
"""
import io
import json
from pathlib import Path
import sys
import zipfile

import numpy as np
from PIL import Image
from scipy.io import loadmat



def field(path,prefix,variables):
    with zipfile.ZipFile(path) as z:
        f=next(s for s in z.namelist() if Path(s).name.startswith(prefix) and s.endswith(".mat"))
        return loadmat(io.BytesIO(z.read(f)),variable_names=variables)


def build(root,out):
    folder=out/"assets"
    folder.mkdir(parents=True,exist_ok=False)
    views=field(root/"Finalized tilt series images.zip","PdPt_CoreShell_20200629",["shiftData"])["shiftData"]
    angles=field(root/"Finalized tilt angles.zip","PdPt_CoreShell_20200629",["AnglesNew"])["AnglesNew"]
    pose=field(root/"Final reconstruction.zip","IPRA_20200629",["Up"])["Up"]
    assert views.shape==(300,300,33) and np.all(angles[:,[0,2]]==0)
    np.savetxt(folder/"angles.csv",angles[:,1],fmt="%.5f",header="degrees",comments="")
    np.savetxt(folder/"frame.csv",pose,fmt="%.10f",delimiter=",")
    assert np.allclose(pose.T@pose,np.eye(3),atol=1e-6)
    for j in range(33):
        pixels=np.clip(np.rint(views[:,:,j]/310.),0,255).astype("uint8")
        Image.fromarray(pixels).save(folder/f"view_{j+1:02}.png")
    ref=field(root/"Code_PdPt.zip","LocalFCCFittingData_PdPt_200629",["AvgLocalPdLC","AvgLocalPtLC"])
    gold={m:float(ref["AvgLocal"+m+"LC"].item()) for m in ("Pd","Pt")}
    print(gold,sum(f.stat().st_size for f in folder.glob("*.png")))
    (out/"gt.json").write_text(json.dumps(gold)+"\n")


if __name__=="__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
