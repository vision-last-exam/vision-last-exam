#!/usr/bin/env python3
# Full-resolution person/object and face screening of current C post-A1 33-item bundle.
import os, sys, json, csv, time
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
from ultralytics import YOLO
BASE=Path('/tmp/hshen14_vle_coastcam/privacy_audit'); BASE.mkdir(parents=True,exist_ok=True)
ROOT=Path('/tmp/hshen14_vle_coastcam/variant_c')
BUNDLE=Path('/home/hshen14/claude_outbox/2026-12-27_coastcam_vle_variant_c/pilot/blind')
rows=list(csv.DictReader(open(ROOT/'answer_key_and_provenance.csv',encoding='utf-8')))
assert len(rows)==33
# Load strongest generic COCO detector available; may download once from official Ultralytics release.
model_name=os.environ.get('YOLO_MODEL','yolo11x.pt')
model=YOLO(model_name)
record={'model':model_name,'ultralytics_version':__import__('ultralytics').__version__,'opencv_version':cv2.__version__,'items':{},'tiling':'3x2 overlapping 1024x768 native crops, starts x=0,512,1024 y=0,768','whole_imgsz':1920,'tile_imgsz':1280,'conf_threshold':0.02}
persons=[]; other_hits={}
# YuNet face-specific second detector on originals and tiles (OpenCV FaceDetectorYN).
yunet_path=str(BASE/'face_detection_yunet_2023mar.onnx')
yunet=cv2.FaceDetectorYN.create(yunet_path,'',(320,320),0.5,0.3,5000)
record['yunet']={'model_file':'face_detection_yunet_2023mar.onnx','model_sha256':__import__('hashlib').sha256(open(yunet_path,'rb').read()).hexdigest(),'score_threshold':0.5,'nms_threshold':0.3,'top_k':5000}
def yolo_boxes(img):
    r=model.predict(img,imgsz=int(record['whole_imgsz']),conf=0.02,iou=0.5,verbose=False,device=0)[0]
    out=[]
    for b in r.boxes:
        c=int(b.cls.item()); conf=float(b.conf.item()); xy=[float(x) for x in b.xyxy[0].tolist()]
        out.append({'class':r.names[c],'conf':round(conf,4),'xyxy':[round(x,1) for x in xy]})
    return out
def haar_hits(img,is_tile=False):
    """Return YuNet face detections [x,y,w,h,score] (function name retained for audit schema)."""
    bgr=cv2.cvtColor(img,cv2.COLOR_RGB2BGR); h,w=bgr.shape[:2]
    yunet.setInputSize((w,h))
    try:
        _,faces=yunet.detect(bgr)
    except Exception as exc:
        return {'yunet_error':str(exc)}
    if faces is None: return {'yunet':[]}
    return {'yunet':[[round(float(x),2) for x in row[:4]]+[round(float(row[14]),4)] for row in faces]}
for idx,r in enumerate(rows):
    item=r['item_id']; orig=ROOT/'src'/r['image']; bundle=BUNDLE/r['bundle_rel']
    im=Image.open(orig).convert('RGB'); arr=np.array(im); H,W=arr.shape[:2]
    rec={'role':r['role'],'cls':r['cls'],'source':r['image'],'bundle':r['bundle_rel'],'orig_size':[W,H],'whole':yolo_boxes(arr),'tiles':[],'haar_whole':haar_hits(arr),'haar_tiles':[],'bundle_yolo':yolo_boxes(np.array(Image.open(bundle).convert('RGB')))}
    # tiles 3x2 overlapping
    for yi,y0 in enumerate([0,768]):
        for xi,x0 in enumerate([0,512,1024]):
            crop=arr[y0:y0+768,x0:x0+1024]
            boxes=[]
            rr=model.predict(crop,imgsz=int(record['tile_imgsz']),conf=0.02,iou=0.5,verbose=False,device=0)[0]
            for b in rr.boxes:
                c=int(b.cls.item()); conf=float(b.conf.item()); xy=[float(x)+x0 for x in b.xyxy[0].tolist()[:2]]+[float(x)+x0 for x in b.xyxy[0].tolist()[2:]]
                # fix y coords offset
                xy=[float(b.xyxy[0][0])+x0,float(b.xyxy[0][1])+y0,float(b.xyxy[0][2])+x0,float(b.xyxy[0][3])+y0]
                boxes.append({'class':rr.names[c],'conf':round(conf,4),'xyxy':[round(x,1) for x in xy],'tile':[xi, yi]})
            hh=haar_hits(crop,True)
            if boxes or any(v for v in hh.values()): rec['tiles'].append({'x0':x0,'y0':y0,'yolo':boxes,'haar':hh})
    record['items'][item]=rec
    hitp=[b for b in rec['whole']+rec['bundle_yolo'] if b['class']=='person']+[b for t in rec['tiles'] for b in t['yolo'] if b['class']=='person']
    if hitp: persons.append((item,hitp)); print('PERSON HITS',item,hitp,flush=True)
    # count any non-person significant detections summary
    counts={}
    for b in rec['whole']+rec['bundle_yolo']+[b for t in rec['tiles'] for b in t['yolo']]:
        counts[b['class']]=counts.get(b['class'],0)+1
    other_hits[item]=counts
    hc=sum(len(v) for v in rec['haar_whole'].values())+sum(len(v) for t in rec['tiles'] for v in t['haar'].values())
    print(f'{idx+1}/33 {item} {r["role"]}/{r["cls"]}: person={len(hitp)} haar_hits={hc} objclasses={counts}',flush=True)
record['person_hits']=persons; record['object_class_counts_by_item']=other_hits
json.dump(record,open(BASE/'privacy_detections.json','w'),indent=1)
print('DONE persons',len(persons),'file',BASE/'privacy_detections.json',flush=True)
