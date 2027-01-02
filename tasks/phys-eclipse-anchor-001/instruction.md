# Where did one observer see the eclipsed Moon?

Two photographs of a lunar eclipse came from **one fixed observing site on Earth**. The camera was repointed. Only one star has a known direction, and its identity in the photographs has been lost. Recover the position of the observer in Earth-fixed coordinates.

## Images and survey

- `/workspace/red.png` and `/workspace/copper.png` are full-resolution crops taken about an hour apart. The photographs retain the original pixel orientation. The lens has a focal length of roughly 32,000 pixels. Expect some lens distortion, atmospheric refraction, a nonuniform lunar disk and noise. Faint stars can be absent in either image and some detections can be spurious. The moon was above the horizon in both exposures.
- In `/workspace/survey.json`, each entry in `images` identifies a photograph by `filename`. Its `principal` gives the approximate optical centre in crop pixels, x right and y down with the top left pixel centre at (0,0). Use a right-handed camera frame with z pointing into the scene.
- `moon` gives the Earth-centred position of the centre of the Moon in kilometres in a common inertial frame at the estimated midpoint of the exposure. For a column vector in this frame, left multiplication by the three-by-three matrix `from_inertial` expresses it in Earth-fixed coordinates at that exposure. Times and ephemerides are approximate.
- `anchor` is a measured unit direction in the same inertial frame as the two Moon positions. It points to one and the same star visible in both images. The star is unmarked. Treat stellar directions as constant during this interval. The camera was repointed with less than 20 degrees of relative roll. There is no orientation reference in the frame borders.
- You may take Earth's radius as approximately 6,371 km. In the Earth-fixed system, the origin is Earth's centre, +X points to the equator at longitude zero, +Y to the equator at 90° east and +Z to the North Pole.

## Answer

Write one UTF-8 JSON object to `/workspace/answer.json` with exactly the key `station`. Give a three-element array of finite JSON numbers [X, Y, Z] in **Earth-fixed kilometres**, each between −10000 and 10000 inclusive.

The reference is the recorded site converted to WGS84 Cartesian coordinates and rounded to 0.001 km. A three-dimensional Euclidean distance of at most 250 km inclusive earns 1. Everything else earns 0. Use a regular file of at most 4096 bytes without a byte order mark. Malformed JSON, duplicate keys, trailing non-whitespace, nonstandard constants, booleans and numeric strings earn 0.
