# The four-season turnout register

An inspection archive contains 49 forward-facing railway photographs from different passes. For each exposure, the far and near regions were filed separately. The 49 far panels and 49 near panels are now in different orders. Rebuild the register, keeping the correspondence of the two panels from each exposure and grouping exposures that show the same physical turnout.

## The panels

Each F file is the upper crop of a photograph and each N file its lower crop. The panels are monochrome. The F panels are always in the correct orientation. Some N panels have been reflected left to right. Restore each matching N to the orientation in which the tracks and surroundings continue naturally from F. Between the last row of F and the first row of the matching N, exactly 17 original rows are omitted. The panels can have different horizontal origins. No rotation, vertical flip, rescaling, or contrast adjustment was applied. All requested measurement rows and the target crossing are in F. The near end of the target turnout is in N. Report all measurements in the supplied F panel's own pixels. Pixel centers are numbered from (0, 0) at the top left, with x increasing right and y increasing down.

The 49 exposures show 17 distinct turnouts. Six turnouts occur twice, seven occur three times and four occur four times. Each turnout appears at most once per season. Camera positions and crop boundaries vary. Two different turnouts can be in the same yard. Match the exact trackwork.

## The inspection

The incoming track straddles pixel (216, 290) in N after restoring its orientation. Follow that track away from the camera to its first facing split, where two routes diverge. Ignore any nearer trailing merge, adjacent track or further split.

- At the near end of this split, each movable tapered rail lies inside a fixed outer rail. One tip touches its outer rail and the other has a gap. Report the side with the gap as `left` or `right`, as seen in the restored, forward-facing photo. All observations of a particular turnout have the same setting, so use the clearest views in the group.
- Follow the two inner running rails of this split to their X. In F locate the intersection of their projected rail-head centerlines across the small physical gap at the crossing. Ignore short guard rails.
- Survey the four running rails of the split at the one or two pixel rows listed for F in `rows.json`. Report the four x coordinates of the rail-head centers where that row cuts those rails. Identify the left and right routes by their positions just beyond the crossing, looking away from the camera. Keep each rail assigned to its own route through the X. On the camera side of the X the inner rail of the left route is to the right of the inner rail of the right route. On the far side they have exchanged positions. For each row give the left route's left rail, then its right rail, then the right route's left rail, then its right rail. Use this route order on both sides of the crossing.

## Deliverable

Write `/workspace/answer.json` as a JSON array of 17 objects, one per turnout in any order. Each object has exactly two fields, `open_side` and `surveys`. The value of `open_side` is the side string. The value of `surveys` is an object mapping each F filename in the group, including its .png extension, to an object with exactly four fields.

- `near` is the matching N filename including its .png extension.
- `flip` is the JSON boolean `true` if N must be reflected left to right to restore the original view, or `false` if N is already oriented correctly.
- `crossing` is the pair `[x, y]`.
- `rails` is a list of four-number arrays, one array per listed row in the order given in `rows.json`. For a panel with one row the list contains one array.

Use finite numbers. Every F and N panel must appear exactly once. All pairings, orientations, groups and open sides must be correct. Each crossing must be within 10 pixels in Euclidean distance of its reference. Each rail x coordinate must be within 8 pixels of its reference. Both limits are inclusive. The references use interpolated centerlines from published rail annotations.
