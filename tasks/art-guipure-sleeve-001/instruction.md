# Draw cords for a dismantled lace sleeve

A guipure-inspired sleeve has been taken apart for restoration. Before closing the seams, the restorer needs to know which draw cords can be threaded from a hem and which have to be inserted before closing. Determine the **size of each run** in the original sleeve.

Inspect the silent simulation in `/workspace/drum.mp4`. All 96 square panels pass in arbitrary order on a helical display mount. A new panel is centred every three frames starting with frame zero. Adjacent oblique views can help distinguish neighbouring cords. The mount, lighting, spacing on the mount and adjacent panels in the movie carry no assembly instructions.

## Rejoining the lace

* The finished sleeve is a cylinder of **12 panels around by 8 high**. Each panel is used once. Rows close on themselves with no offset. The two end rims are open. Panels can turn by quarter turns, always face out. Never reflect a panel.
* A hem side has an intact gold leaf border with crossbars. All and only these sides face the two open rims. On each other side the **twelve tips** just inside the edge are joined in pairs by **six thick cream cords**. Trace each cord back to its other tip. The fine mesh underneath, flowers, brasswork, diagonal supports and teal fittings are separate from these cords. At a crossing both cords continue smoothly, with no junction. Each arc is simple and any two arcs on one side cross at most once.
* Lay neighbours side by side as in the unrolled sleeve. Splice each tip straight to the tip directly opposite it. Thus if you read both sides clockwise around their own panels the two lists meet in reverse order. The six arcs from each side **together** have to recreate **three separate rings, each made of four arcs**, at every seam. No other ring sizes were used. Ring identity is by continuous strand, regardless of overpasses.

## Tracing the draw cords

Each panel also has two broad teal draw passages in its centre. Together these pair its four sides. Follow the bends as shown. If they cross, each goes straight through in its own tube. Each passage leads under the lace to the middle of its respective sides. At every internal seam the two facing passage mouths connect. At a hem the mouth is open to the outside.

Trace **all** resulting runs. A run is open if it has two free ends and closed if it forms a circuit. Its size is the number of central passages it uses. Count both passages if it uses both in one panel. Count each run once, regardless of starting end, direction or number of trips around the cylinder. The cream seam rings themselves are not draw passages.

## Submission

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly two keys, `"open"` and `"closed"`. Each value is an array of positive JSON integers giving all the run sizes of that kind, in any order. Repeat a number for every run of that size. Use an empty array for a kind with no runs. The two arrays together account for every passage.

The score is 1 only if both multisets are exact, otherwise 0. Missing, duplicate or extra keys, malformed JSON, booleans, floating point values and non-finite numbers are invalid. No layout or explanation is required.
