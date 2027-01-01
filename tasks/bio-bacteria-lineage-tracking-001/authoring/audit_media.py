#!/usr/bin/env python3
"""Audit delivered media: hashes, stream metadata and strict zero-face (YuNet 0.50).

Usage:
    /ssd2/wangyuji/.venv/bin/python3 authoring/audit_media.py \
        /ssd1/wangyuji/VLE/analysis_01/face_model/face_detection_yunet_2023mar.onnx
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment/assets"
THRESHOLD = 0.50


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    model = sys.argv[1]
    records = []
    for path in sorted(ASSETS.glob("*.mp4")):
        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-of", "json", "-show_format", "-show_streams", str(path)]))
        streams = probe["streams"]
        assert len(streams) == 1 and streams[0]["codec_type"] == "video"
        assert streams[0]["codec_name"] == "h264"
        assert (streams[0]["width"], streams[0]["height"]) == (448, 448)
        assert streams[0].get("r_frame_rate") == "1/1"
        fmt_tags = probe.get("format", {}).get("tags", {})
        stream_tags = streams[0].get("tags", {})
        all_tags = {**fmt_tags, **stream_tags}
        assert not any(k.lower() in ("location", "gps") or "location" in k.lower()
                       for k in all_tags), all_tags
        assert not any("zenodo" in str(v).lower() or "http" in str(v).lower()
                       for v in all_tags.values()), all_tags

        cap = cv2.VideoCapture(str(path))
        detector = cv2.FaceDetectorYN.create(model, "", (320, 320), THRESHOLD, 0.3, 5000)
        frames = 0
        hits_total = 0
        while True:
            ok, image = cap.read()
            if not ok:
                break
            frames += 1
            for scale in (1, 2):
                view = image if scale == 1 else cv2.resize(
                    image, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
                detector.setInputSize((view.shape[1], view.shape[0]))
                _, hits = detector.detect(view)
                if hits is not None and len(hits) > 0:
                    hits_total += len(hits)
        cap.release()
        records.append(dict(file=path.name, sha256=sha256(path), frames=frames,
                            threshold=THRESHOLD, scales=[1, 2], hits=hits_total))
        assert hits_total == 0, (path.name, hits_total)
    (HERE / "face_audit.json").write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
