# The missing motion record

A handheld optical fingertip slid over the rigid housing of a power drill fixed in a vise. The camera looks at the inside of a soft, coloured pad. Changes in illumination show how the surface presses into the pad. A separate motion capture system tracked the fingertip. **Which of the 24 measured motion logs belongs to the tactile video?**

The recordings are in `/workspace`. The silent video `touch.mp4` contains 61 consecutive retained pictures, numbered 0 through 60, sampled at about 15 Hz and retimed for viewing. The geometry and direction of travel can change during the stroke. The gel can deform and slip. A bright patch need not follow one material point.

In `poses.csv` each letter A through X names one candidate log. Some logs overlap in the original recording. For each candidate, compare row k to picture k. A common registration correction based on separate recordings has already been applied. Treat synchronization as approximate to about one retained frame. The camera mounting and pad are the same throughout.

Each log is expressed in the sensor coordinate system at its own first observation. For row k, p = (x,y,z) is the location in mm of the nominal pad centre. R, given by r00 through r22 in row-major order, rotates current local vectors into that log's initial coordinate system. A point with current local coordinates s therefore has coordinates p + R s in the log. The local x axis follows image right and y follows image up. The nominal pad surface is near local z = 0 and the local axes are right-handed. The active field spans approximately 16 mm horizontally and 19 mm vertically across the 240 by 320 image. Use these as scale estimates, allowing for distortion and gel compliance.

Write a single UTF-8 JSON object with exactly the key `log` to `/workspace/answer.json`. Its value must be the one uppercase letter of the matching record. Only the exact letter earns 1. Any other submission earns 0, including an absent or invalid file, duplicate or extra keys, a byte order mark or more than 4096 bytes.
