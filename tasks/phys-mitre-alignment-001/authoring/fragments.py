"""Count the displayed fragments from the estimated rectangle, before seeing GT."""

import json
import numpy as np

k = "B"
width, depth = json.load(open("public/survey.json"))[k]["size"]
angle = np.deg2rad(json.load(open("answer.json"))[k])
rotation = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
f = np.load("features.npz")
points = f[k][:, :4].reshape(-1, 2, 2) @ rotation - f[k + "_offset"]
half = np.array([width, depth]) / 2
near_side = np.min(abs(abs(points.mean(1)) - half), axis=1) < 0.012
within = np.all(np.max(abs(points), axis=1) < half + 0.02, axis=1)
parallel = np.min(abs(points[:, 0] - points[:, 1]), axis=1) < 0.027
print("Room B display fragments", int((near_side & within & parallel).sum()))
