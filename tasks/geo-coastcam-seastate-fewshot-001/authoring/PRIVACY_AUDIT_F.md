# Privacy / strict-zero-face audit — final 33-item bundle

Date: 2026-12-27 UTC. Scope: all33 delivered assets (E01–E09, Q01–Q24), both full-resolution source originals and delivered1024×732 JPEGs.

## Result
**No identifiable person, face, or license plate was found in the final33 frames.** The delivered bundle meets `face_policy="strict_zero_face"`. Detectors and manual review cover all items; every candidate hit was adjudicated on zoomed crops.

## Screening performed
1. **YOLO11x person/object detector** (`yolo11x.pt`, sha256 `7bc158aa95c0ebfdd87f70f01653c1131b93e92522dbe15c228bcd742e773a24`; Ultralytics8.4.262), confidence threshold0.02, iou0.5, original RGB at imgsz1920, delivered RGB at imgsz1920, plus six overlapping native tiles per original (`x0∈{0,512,1024}`, `y0∈{0,768}`,1024×768, imgsz1280):264 inference passes. Only three items had low-confidence person-class hits:
   - E03: ~10×16px conf0.077 on a bright floating bird/wave glint, not a person.
   - Q07: four outputs conf0.129–0.248 from duplicate tiles: onshore driftwood log and a small floating bird/duck-like object in water; neither human.
   - Q18: one conf0.055 wide box on ocean wave texture; no object/person present.
   Crops: `evidence/privacy/person_face_hits_adjudication.jpg`, `e3_water_zoom.png`, `q07_debris_zoom.png`, `q07_water_zoom.png`.
2. **OpenCV YuNet face detector** (`face_detection_yunet_2023mar.onnx`, sha256 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`; score0.5, NMS0.3, top_k5000) on all original whole images and six tiles per image:231 passes. Only Q17 returned detections (scores0.55/0.51/0.55), all overlapping on a rock/grass clump; zoomed adjudication shows rock/vegetation, not a person/face. Zero other hits.
3. **Manual review:** complete contact sheets of all33 items reviewed; native/zoomed inspection of every detector hit and privacy-sensitive items; earlier human-like silhouette at old draft Q05 was excluded before any C/D/E/F reader (`AMENDMENTS_C.md`).

Detector settings and raw low-confidence boxes are recorded in `evidence/privacy/privacy_detections.json` and `audit_stdout.log`. Automated screening plus manual adjudication found no people/faces in the final set.

## Evidence
`evidence/privacy/`: `audit_privacy.py`, `privacy_detections.json`, `audit_stdout.log`, `person_face_hits_adjudication.jpg`, and the three unboxed zoom crops.
