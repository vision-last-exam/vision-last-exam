# Road monitoring after a recorder lost its timestamps

Audit the silent recording `/workspace/traffic.mp4`. There are eight independent incidents S01–S08. Each contains eleven synchronized sensor snapshots labeled ID 01–11 in display order. Each snapshot occupies four video frames, so there are 44 frames per incident. ID 01 was captured first. The ten others are shuffled. Consecutive captures in true time were 0.4 seconds apart.

## Interpreting a snapshot

The four equal panels are simultaneous. **No road-user position is drawn.** The upper left is a local map. The other three panels give range-free bearings from three active observation posts.

- The map center is (0,0), with x right and y down. The outlined ground square has side 1,000. The 24 evenly spaced posts are on a circle of radius 740 in the same units. The top post is 0, then posts run clockwise at 15° intervals. The three active posts are marked by a triangle, an upright square and a diamond. Use the center holes to locate the posts. Which posts are active can change.
- Each dial is labeled for its post shape. The top of that dial points **from that post toward the map center**. Every bright radial stroke gives one road user's direction relative to this inward axis. The signed angle on the dial from straight up, positive clockwise in the range (−180°, 180°), is **three times** the local bearing offset. Each dial is 896 pixels square with its pivot at (448,466) in that panel, measured from its top left pixel. All strokes have the same length regardless of range.
- A visible road user produces one stroke in **each** dial. The strokes are unordered. The correct one-to-one groups across the three dials meet at common ground locations up to display rounding. Every stroke is used and there are no false returns. For each group, use the point that minimizes the sum of squared perpendicular distances to its three bearing lines. Select the one-to-one grouping with the least total of those squared distances, respecting the pink strokes.
- On ID 01 the pink strokes identify pedestrian P. Name the other road users A, B and C from left to right by their local map positions in ID 01, skipping P. After that all strokes are teal. The first and last chronological snapshots show all four road users. Other snapshots show two to four. Nobody is absent from two consecutive captures in true time.

ID 01 defines the fixed ground axes. In each later snapshot the local map can be rotated relative to those axes by an unknown multiple of 90° about its center. There are no reflections, translations or scale changes. The three dials use the same local map within their snapshot.

## Physical criterion

The correct chronological order, map rotations and road-user identities uniquely minimize the following whole-incident motion cost under those constraints. Use Euclidean ground coordinates and one capture interval as the unit of time.

For one road user let x₁,…,xₘ be its observed positions in chronological order. Let dᵢ be the number of capture intervals between xᵢ and xᵢ₊₁, and let vᵢ = (xᵢ₊₁ − xᵢ) / dᵢ. The cost for this road user is

    sum over i=1..m−1 of dᵢ × ||vᵢ||²
    + 16 × sum over i=2..m−1 of ||vᵢ − vᵢ₋₁||²

The incident cost is the sum over the four road users. The same criterion applies to each incident. It favors short paths and small velocity changes. Use the entire incident to resolve ambiguity.

## Report

For each incident return six strings in this order. Items 2–4 and 6 use Euclidean ground distances between visible positions only.

1. **Chronology.** The eleven two-digit snapshot IDs in increasing capture time, joined with single ASCII hyphens.
2. **Path.** Which of A, B and C passed closest to P's path? Compare every observed P position to every observed position of each candidate, allowing different capture times. Choose the smallest distance.
3. **Encounter.** Which of A, B and C came closest to P at the same capture time, considering only joint detections?
4. **Precedence.** For the closest pair from item 2, which participant arrived at its respective position earlier? Return P or the winner of item 2. The capture times differ.
5. **Exit.** Concatenate all four identities ordered from left to right by x on the **local map** of the last chronological snapshot, before alignment to ID 01.
6. **Reacquisition.** Which of P, A, B and C moved farthest across a single missing observation? Compare the straight-line displacements from the last detection before an absence to the first detection after it, taking the largest individual displacement.

Write one JSON object to `/workspace/answer.json`. Use exactly the keys `S01` through `S08`. Each value must be an array of six case-sensitive strings. A hypothetical value is `["01-09-02-08-11-03-05-10-04-07-06","A","C","P","CBPA","P"]`. No extra or duplicate keys. All eight arrays must match to score 1. Otherwise the score is 0.
