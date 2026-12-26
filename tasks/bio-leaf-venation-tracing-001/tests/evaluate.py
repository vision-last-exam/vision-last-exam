#!/usr/bin/env python3
"""Binary, topology-aware segmentation check for independently annotated ROIs."""
import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image, UnidentifiedImageError
from scipy.ndimage import distance_transform_edt
from skimage.morphology import skeletonize


def unique_pairs(items):
    result={}
    for k,v in items:
        if k in result: raise ValueError("duplicate key")
        result[k]=v
    return result


def binary_image(path, size):
    with Image.open(path) as im:
        if im.format!="PNG" or im.size!=tuple(size):
            raise ValueError(f"{path.name}: expected native-size PNG")
        if im.mode in ("RGB","RGBA","P"):
            arr=np.asarray(im.convert("RGB"))
            if not (np.array_equal(arr[:,:,0],arr[:,:,1]) and np.array_equal(arr[:,:,1],arr[:,:,2])):
                raise ValueError(f"{path.name}: mask must be grayscale")
            arr=arr[:,:,0]
        elif im.mode in ("1","L"):
            arr=np.asarray(im)
        else:
            raise ValueError(f"{path.name}: expected binary mask")
        vals=np.unique(arr)
        if not set(vals.tolist()).issubset({0,1,255}):
            raise ValueError(f"{path.name}: only binary pixel values are valid")
        return arr!=0


def score(pred,gt,roi,t):
    pred=pred & roi
    gt=gt & roi
    n_pred=int(pred.sum()); n_gt=int(gt.sum())
    if n_pred==0 or n_gt==0:
        return {"dice":0.0,"cldice":0.0,"centerline_precision":0.0,"centerline_recall":0.0}
    area=2*int((pred&gt).sum())/(n_pred+n_gt)
    sk_pred=skeletonize(pred)
    sk_gt=skeletonize(gt)
    # Standard clDice uses centerline-to-other-mask coverage; tolerate
    # three pixels at each boundary to accommodate minor tracing differences.
    near_gt=distance_transform_edt(~gt)<=t
    near_pred=distance_transform_edt(~pred)<=t
    pr=float((sk_pred & near_gt).sum()/max(1,int(sk_pred.sum())))
    re=float((sk_gt & near_pred).sum()/max(1,int(sk_gt.sum())))
    cl=2*pr*re/(pr+re) if pr+re else 0.0
    return {"dice":float(area),"cldice":float(cl),"centerline_precision":pr,"centerline_recall":re,
            "predicted_vein_pixels":n_pred,"reference_vein_pixels":n_gt}


def evaluate(config,work,base):
    expected={x["id"]:x["id"]+"_mask.png" for x in config["samples"]}
    manifest=json.loads((work/"answer.json").read_text(encoding="utf-8"),object_pairs_hook=unique_pairs)
    if type(manifest)!=dict or set(manifest)!={"masks"} or manifest["masks"]!=expected:
        return {"reward":0,"error":"answer manifest must identify all three fixed mask filenames"}
    details={}
    for sample in config["samples"]:
        cid=sample["id"]; size=sample["size"]
        p=binary_image(work/expected[cid],size)
        g=binary_image(base/"gt_masks"/f"{cid}.png",size)
        r=binary_image(base/"roi"/f"{cid}.png",size)
        result=score(p,g,r,config["centerline_tolerance_px"])
        result["pass"]=bool(result["dice"]>=config["min_dice"] and result["cldice"]>=config["min_cldice"])
        details[cid]=result
    return {"reward":int(all(r["pass"] for r in details.values())),"details":details}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--config",required=True); p.add_argument("--workspace",required=True)
    p.add_argument("--reward",required=True); p.add_argument("--report",required=True)
    a=p.parse_args(); base=Path(a.config).parent
    config=json.loads(Path(a.config).read_text(encoding="utf-8"))
    try: r=evaluate(config,Path(a.workspace),base)
    except (ValueError,OSError,TypeError,RecursionError) as e: r={"reward":0,"error":str(e)}
    Path(a.reward).write_text(str(r["reward"])+"\n",encoding="utf-8")
    Path(a.report).write_text(json.dumps(r,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
