# Satellite traffic survey under intermittent cover

Track the **40 designated moving signatures** in eight satellite video clips. Identify the surveyed ground in each clip, recover the same vehicles after they disappear, and measure how they move relative to the ground. Other traffic, including close followers, is not necessarily part of the survey.

## Inputs

Read `/workspace/assets/survey.json`. Its two collections are:

- `regions`: each key is a map ID. For example, `region_A` names `/workspace/assets/region_A.png`. Each PNG is a wide-area temporal composite, with square pixels, grid east to the right and grid north up. `gsd_m_per_px` gives metres per map pixel. These are exercise calibrations, not geodetic claims about the original cities. The composites may contain remnants of traffic and differ in contrast from the video.
- `clips`: each key names an MP4 in the same directory, e.g. `seq_01.mp4`. Each clip has 101 monochrome 288 × 256 frames, numbered **0 through 100 in decode order**. `seeds` gives the unique, case-sensitive target IDs and their **frame-0 video centers** `[x,y]`. `query_frames` is an increasing list of five frame indices ending in 100. `seconds_per_frame` is the physical time between successive samples; **do not use the 12.5 fps playback clock** for speed.

In both rasters `(0,0)` is the center of the upper-left pixel, `x` increases right and `y` down. Each clip corresponds to exactly one of the three regions. Multiple clips can belong to the same region. IDs are local to one clip and never need to be transferred.

The vehicles and their road-relative motion come from real imagery. The camera simulation applies a time-varying planar **projective transformation** to the entire scene, including roll, zoom, pointing drift and a possible fixed reflection. Spatially varying gain and haze change over time. Small native registration and brightness residuals remain. Sweeping black corridors simulate complete sensor loss, not physical road features. Vehicles can enter and leave cover at different times. All seeds and requested fixes are outside cover.

Track the compact **bright moving core** indicated by each seed, not its shadow, road markings or a nearby brighter vehicle. Its center is the photocenter of the local positive brightness excess over static ground. The reference measurement emphasizes the core above 40% of its local peak in a recentered 4.5-map-pixel radius. The visible core is often just a few pixels across.

## Measurements

For a clip let `q1,...,q5` be its `query_frames`. Use the six fixes `0,q1,...,q5`. Let `g_t` denote a target's center in map coordinates at frame `t`, and `s` the region's scale.

For each target report:

- `xy`: five `[x,y]` centers in the **original video pixels**, in query order, excluding the seed. Do not report stabilized or unreflected coordinates here.
- `path_m`: `s` times the sum of the five Euclidean distances between successive ground fixes. Bridge each interval with a straight chord. Do not integrate frame-level jitter or infer an unseen arc under cover.
- `net_m`: `s * ||g_100 - g_0||`.
- `heading_deg`: bearing of the **first query to last query** ground chord, clockwise from grid north in `[0,360)`. For `(dx,dy) = g_100 - g_q1`, use `degrees(atan2(dx,-dy)) mod 360`.

For each clip report:

- `region_id`: the matching map ID.
- `mirrored`: JSON `true` if the mapping from that PNG to the video reverses orientation, `false` otherwise. For example, a clockwise triangle of nearby ground landmarks becomes counterclockwise under reflection. Rotation alone is not reflection.
- `closest`: the **two target IDs**, in ascending lexicographic order, that attain the smallest simultaneous ground separation across all pairs and all **five query frames only**. Compare centers in the same frame, excluding frame 0. Do not interpolate or include unseeded vehicles.

For `fastest_first_by_region`, pool the targets from all clips of each region and sort them by **decreasing sampled speed** `path_m / (100 * seconds_per_frame)` in m/s. Use unrounded measurements. There are no ties for the winning pair or the speed orders.

## Submission and scoring

Write one UTF-8 JSON object to `/workspace/answer.json` (regular file, no symlink, at most 65,536 bytes). Schema sketch, showing one clip and one track; replace placeholders and include all clips, targets and regions:

```text
{
  "clips": {
    "<clip ID>": {
      "region_id": "<map ID>",
      "mirrored": <boolean>,
      "closest": ["<smaller ID>", "<larger ID>"],
      "tracks": {
        "<target ID>": {
          "xy": [[<x1>,<y1>], [<x2>,<y2>], [<x3>,<y3>], [<x4>,<y4>], [<x5>,<y5>]],
          "path_m": <number>, "net_m": <number>, "heading_deg": <number>
        }
      }
    }
  },
  "fastest_first_by_region": {
    "region_A": ["<fastest A ID>", ..., "<slowest A ID>"],
    "region_B": ["<fastest B ID>", ..., "<slowest B ID>"],
    "region_C": ["<fastest C ID>", ..., "<slowest C ID>"]
  }
}
```

**Binary score. All conditions must hold.** Every video center must have Euclidean error **≤ 2.5 px**. Nonnegative `path_m` and `net_m` must have absolute errors **≤ 4.0 m** and **≤ 2.5 m**, respectively. Each heading must be in range and have circular error `min(|difference|, 360 - |difference|)` **≤ 5°**. Every region, reflection flag, closest pair and ordered ranking must match the reference exactly. No rounding is applied before testing.

Use finite JSON numbers, not booleans or strings, for all numerical entries (at most 100 coefficient digits, absolute decimal exponent at most 1000 after accounting for fractional places). No missing, extra, blank, whitespace-padded or duplicate keys, or extra array elements. Missing or malformed submissions score zero. Work offline using only the provided materials.
