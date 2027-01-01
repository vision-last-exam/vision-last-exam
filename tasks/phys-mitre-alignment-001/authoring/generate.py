import numpy as np, json
from pathlib import Path

d = {}
gt = {}
for j, s in enumerate(json.load(open("source.json"))):
    k = chr(65 + j)
    T = np.array(s["poses"])
    a = T[0, :2, 0]
    a /= np.linalg.norm(a)
    rot = np.eye(4)
    rot[0, :2] = a
    rot[1, :2] = [-a[1], a[0]]
    center = np.array(s["table_center"])
    center[2] += 0.025
    M = rot.copy()
    M[:3, 3] = -rot[:3, :3] @ center
    V = M @ np.array(s["poses"])
    offset = np.round(V[0, :2, 3] / 0.025) * 0.025 - V[0, :2, 3]
    V[:, :2, 3] += offset
    d[k] = dict(T=V.round(8).tolist(), K=s["K"], size=s["size"][:2])
    gt[k] = float(-np.rad2deg(np.arctan2(a[1], a[0])))
Path("public/survey.json").write_text(json.dumps(d) + "\n")
Path("key.json").write_text(json.dumps(gt) + "\n")
print(gt)
