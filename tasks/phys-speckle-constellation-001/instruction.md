## Task

Map the 17 stationary luminous disks hidden behind a scattering screen. The only camera recording is /workspace/input.mp4. The disks are about 41 display pixels across. A small, bright star also moves across the display in 27 equal-time exposures. Its center in exposure i is (155.5 + 10i, 155.5 + 10i) for i = 0 through 26. Do not include the star in your map.

## Inputs

Video: `/workspace/input.mp4`

## Requirements

The display is 512 × 512. Both display and sensor use integer pixel centers with (0,0) at the upper left, x rightward and y downward. Over short distances, displacements on the display correspond approximately to a rotation and uniform scaling of displacements in the speckle field, without reflection. The rotation and scale are unknown.

## Output Format

Write /workspace/answer.json with the single key `centers` containing 17 [x,y] pairs in display pixels, in any order.

## Scoring

Each center must be within Euclidean distance 8 of its corresponding true center, with each disk represented exactly once.
