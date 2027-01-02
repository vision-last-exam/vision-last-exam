# A broken fireball survey

Three fixed cameras recorded the same atmospheric re-entry. The survey preserves the locations of stations A and B, but only A has a known pointing direction. The location and orientation of C are both missing. **Where is C in the common three-dimensional coordinate system?** The ground need not be level in this frame.

## Compressed sky records

Each station supplies three 1280 by 720 grayscale PNG files in `/workspace`. Each image describes 256 successive exposures. Read the original unsigned 8-bit values. For example, in station A:

- `A_peak.png` stores the brightest value measured at each pixel.
- `A_frame.png` stores an exposure index at which that pixel reached its peak. The index runs from 0 through 255. It is meaningful even when the peak image is saturated, though ties need not select the same part of the luminous trail.
- `A_mean.png` stores the camera's background estimate over those exposures. A faint star can be easier to find here than in the peak image.

The three stations use a common clock. For exposure index j use the approximate time start + j / 25 seconds. Stations can see different portions of the flight. The fireball can be clipped by the edge of the image. Its bright head leaves an extended luminous trail, and some images contain unrelated tracks. Treat the stars as fixed at infinity over these short records. One pair of fields has substantial stellar overlap. Other pairs may share only a small patch near the edges, or none at all. A camera can see the fireball even if its stars are absent in another view.

## Calibration

`/workspace/cameras.json` gives origins in kilometres for A and B and the rotation of A, plus start and lens parameters for all three stations. A rotation matrix multiplies a column vector in camera axes to give its direction in the common orthonormal frame. The local camera axes point right, down and forward. Use zero-based coordinates (x,y) with (0,0) at the centre of the top left pixel.

The lens array is [cx, cy, shear, scale, k0, k1, k2, k3, k4]. To obtain the camera ray, compute

    a = (x - cx) / 900
    b = (y - cy) / 900
    u = a + shear * b
    v = scale * b
    r = u*u + v*v
    g = k0 + k1*r + k2*r^2 + k3*r^3 + k4*r^4
    ray = normalize([g*u, g*v, 1])

Here ^ denotes exponentiation. The lens fits, timing and association of the bright head across views have finite accuracy. Use a common part of the flight, allowing for disagreement between individual rays.

## Submission

Write a single UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `position`. Its value must be an array of three finite JSON numbers [X,Y,Z] in kilometres in the supplied frame. Strings and booleans are invalid. No rotation or timestamps are requested.

The reference station coordinates are rounded to six decimal places. Euclidean error at most 8 km, inclusive, scores 1. All other submissions score 0, including a missing or malformed file, duplicate or extra keys, a byte order mark, trailing non-whitespace or a file larger than 4096 bytes.
