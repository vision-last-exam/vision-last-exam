# Multi-view virtual-marker occlusion and free-space audit

The seven unmodified RGB photographs show one static office scene from seven different camera poses; reference-marked.png is a marked copy of the reference photograph. The 20 lettered anchors identify actual physical scene surfaces at the exact reference pixel positions listed in intrinsics.json. All cameras have the supplied shared intrinsic matrix and Brown-Conrady distortion coefficients. Camera poses, image timestamps, depth maps, metric scale, and other-view correspondences are unavailable.

Reconstruct the scene geometry in the reference camera coordinates: origin at the reference camera optical center, axes x right, y down, z forward. Let X_A, …, X_T be the actual 3D anchor positions. Normalize every length to the same arbitrary scale so X_O's reference-camera z equals 1. In queries.json, each query specifies a virtual 3D marker P via P = sum(weight_l * X_l) over its listed labels and coefficients. The omitted coefficient, if listed weights do not sum to 1, belongs to the reference camera origin (zero vector). Markers are not part of the photographed scene: they may lie in front of or behind physical surfaces.

For each query's specified view, project P into that camera's distorted RGB image. The ray from that camera center through P intersects a first real opaque scene surface. The task is to estimate this actual first surface intersection, which need not coincide with any marked anchor and may be on a foreground object that hides P. Do not mistake the virtual marker for a physical surface, or assume the scene is planar. All queried virtual markers are in front of the camera, project inside the image, have a valid real opaque surface intersection, and have a nonzero clearance comfortably separated from its sign boundary.

Produce /workspace/answer.json as a JSON object mapping every query ID to exactly five fields:

- "pixel": [x,y], the distorted image coordinate of P in the designated photograph (zero-based x right/y down).
- "surface_depth": the optical-axis z of the actual first scene-surface hit in that camera, in normalized length units (not ray length).
- "clearance": surface_depth minus virtual marker P's optical-axis z in that camera, in normalized length units.
- "surface_point": [x,y,z], the first scene-surface hit transformed to the common normalized reference-camera coordinates.
- "status": "front" for positive clearance (virtual point lies before the opaque surface and is visible along that ray); "occluded" for negative clearance (real geometry blocks the virtual marker).

Provide finite real numbers (at least four decimal digits), all query IDs exactly once, no extra keys. Example format only, not an answer: {"Q01":{"pixel":[320.5,240.2],"surface_depth":0.91,"clearance":-0.13,"surface_point":[0.03,0.08,0.87],"status":"occluded"}}.

The verifier checks the 2D pixel error (≤12 px), normalized optical depth error (≤0.065), signed clearance error (≤0.080), normalized 3D surface-hit Euclidean error (≤0.080), and the exact visibility class. All checks must pass. The geometry is measured independently by registered RGB-D and motion capture, with stable surface neighborhoods and substantial clearances. You may reason visually or use image processing and numerical computation; no external dataset lookup is needed.
