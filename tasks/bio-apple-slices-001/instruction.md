# Can you put six sliced apples back together?

A machine cut six apples of the same cultivar from the stem toward the blossom end, advancing by about 4 mm per slice. A camera behind the transparent cutting plate photographed each newly exposed face. A suction cup kept each fruit from spinning. These are the central ten consecutive photographs from each run, cropped to the interior. The circular aperture hides the tray and most of the outline.

Some photographs are still filed correctly. The others got mixed up and may have been turned in the plane. Put **every loose photograph** back at the right depth and in its original orientation.

The files in `/workspace` follow these rules.

* The six apples are labeled A through F. Positions 1 through 10 are in cutting order for each apple. Position 1 is the first retained image, not necessarily the first cut.
* Filed photographs carry their apple letter and two-digit position followed by `.png`. Positions 01, 04, 07 and 10 remain in their original orientation for every apple.
* The 36 loose photographs have a Q followed by two digits and `.png`. Each occupies one missing position. Each has independently undergone zero, one, two or three quarter turns. There are no reflections. The central crops preserve the camera scale. The fruit centre and lighting can drift between cuts.

Write `/workspace/answer.json` as a single JSON object. Its keys must be all 36 missing positions in the same letter and two-digit format as the filed photographs, without `.png`. Each value must be a two-element array `[photo, turns]`. Use the loose photo identifier without `.png` as the string `photo`, and an integer from 0 through 3 as `turns`. This is the number of **clockwise quarter turns to apply to the loose image as supplied** to restore the camera orientation. Use each loose photograph once. Reward is 1 only if all positions and rotations are correct. Otherwise it is 0.
