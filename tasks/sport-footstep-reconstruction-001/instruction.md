# Reconstruct a walk around obstacles

A participant walked around obstacles with a camera on each lower leg.
The cameras recorded continuously. An optical motion capture system
exported one local record per footfall, but the last 48 records lost their
order and their common room coordinates. Recover the **48 successive
planted heel positions** on the floor, in millimetres.

## Evidence

- `/workspace/walk.mp4` contains 1,225 consecutive frames at 30 fps.
  Each frame shows the left shank camera in columns 0–511 and the right
  shank camera in columns 512–1023. The cameras move independently. The
  video includes the start and end margins of the walk. There are no cuts
  between steps.
- `/workspace/records.json` describes 60 consecutive footfalls within this
  recording. The first is on the right foot, then feet alternate. Each
  footfall is the midpoint of a low-speed, near-ground heel interval called
  a stance here. Number footfalls 0 through 59 in time order.
- `calibration` contains the first 12 records in order. `packets` contains
  the remaining 48 in random order. Use every record exactly once.
  Camera mounts remain fixed on the shanks. Synchronization of camera
  and motion capture data is approximate.

## Reading the motion capture records

`first_center_frame` gives the nominal video frame of footfall 0, counting
from zero. In every subsequent record, `frame_gap` is the number of video
frames from the preceding footfall's nominal frame to this one's, with 0 for
the first record. These differences are between stance midpoints. They
include time outside the supplied motion samples. Each `stance` field
identifies the newly planted foot (`L` or `R`).

- `L` and `R` are simultaneous 100 Hz records of the left and right shank.
  Each runs through the interior of this stance, with 40 ms removed from
  each end. The midpoint in time is the footfall. Each sample is a pair of
  3D unit vectors derived from tracked markers. The first points from the
  medial to the lateral ankle. The second points from the ankle midpoint
  toward the knee midpoint. The two vectors need not be perpendicular.
  Each leg has its own fixed right-handed frame within each record. These
  frames change between records and are independent of the sole coordinates.
- `soles` contains a floor segment for each shoe, keyed by `L` or `R`.
  One represents the new planted pose and the other the **preceding**
  planted pose of the opposite foot, even if that foot has since lifted.
  The first endpoint is the heel projected onto the floor. The second
  lies 270 mm forward along that shoe's projected heel-to-toe direction.
  Both segments use the same right-handed local frame in millimetres, with
  the second coordinate pointing up. This floor frame changes between
  records. The first record also includes the left heel pose immediately
  preceding the walk's 60 footfalls.

## Coordinates and answer

Set the heel of footfall 11, the final calibration footfall, to the origin.
The fixed positive x-axis follows that shoe's forward direction. The fixed
positive y-axis points along **x cross up**, where up is the floor normal
toward the knees and cross denotes the 3D cross product. Keep these axes
fixed through the rest of the walk.

Write `/workspace/answer.json` as a JSON object with exactly one key,
`heels_mm`. Its value must be an array of 48 ordered pairs `[x, y]` of finite
JSON numbers, one per footfall from 12 through 59. No alignment, rescaling
or reordering is applied by the grader. Duplicate keys are invalid.

Reward is 1 if the root mean square of the 48 Euclidean position errors is
at most **135 mm** and the largest individual error is at most **270 mm**.
Otherwise it is 0. These limits correspond to half and one approximate
heel-to-toe marker span on the calibration walk.
