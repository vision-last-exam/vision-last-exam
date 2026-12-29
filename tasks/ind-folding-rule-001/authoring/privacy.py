"""Optional replay of the visual privacy screen, using a local YuNet ONNX file."""

import hashlib
import json
import sys
from pathlib import Path

import cv2

model = Path(sys.argv[1])
if (
    hashlib.sha256(model.read_bytes()).hexdigest()
    != "ebafce4e3c118d6554634be5c27ab333b4c047a9a8c3faf1d7cf93101c22f0f0"
):
    raise ValueError(
        "Use the specified OpenCV Zoo face_detection_yunet_2026may.onnx weights"
    )
cv2.setNumThreads(1)
net = cv2.FaceDetectorYN.create(str(model), "", (640, 368), 0.6, 0.3, 3000)
out = {}
for p in sorted(
    (Path(__file__).resolve().parents[1] / "environment/assets").glob("*.mp4")
):
    cap = cv2.VideoCapture(str(p))
    num = 0
    hits = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        _, faces = net.detect(im)
        if faces is not None:
            hits.append(
                [num, [[round(float(a), 3) for a in [*r[:4], r[-1]]] for r in faces]]
            )
        num += 1
    cap.release()
    out[p.stem] = {"frames": num, "flagged": hits}
assert sum(r["frames"] for r in out.values()) == 1563
print(json.dumps(out, indent=2))
