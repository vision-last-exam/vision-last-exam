# Which pieces became the hinged box?

Watch the silent workshop video at `/workspace/input.mp4`. Each of five brief freezes names the loose piece the worker is sanding with the red abrasive at that moment. The name stays with that piece. Four of those pieces become the walls. The plain lid and the small support block are separate, unnamed items. Playback speed varies. Use the camera's point of view throughout.

Reconstruct **one map of the empty frame with its first hinge site marked**.

* `walls` — After the lid, base and support block come out, the worker stands the empty frame on one wall. Look straight at the opening in the last square standing pose before the worker tilts the frame to knock the joints apart. Give the four wall letters clockwise from the top of the opening (top, right, bottom, left).
* `hinge` — Locate the first metal hinge installed earlier on that same frame. Count installation order by the first engagement of the screwdriver with a screw on each hinge, ignoring tape. Give the letter of the wall to which the lid was hinged, followed by the letter of the adjacent wall at the end nearest that first hinge. Keep this order even if the frame later turns.

Write one UTF-8 JSON object to `/workspace/answer.json` (at most 4096 bytes, no byte order mark). Use exactly the keys `walls` and `hinge` in either order. Use strings of four distinct and two distinct uppercase letters respectively, drawn from A through E without separators. Both hinge letters must occur in the wall string. Include nothing else.

Only an exact match on both strings scores 1. All other answers score 0, including missing files, wrong types, duplicate or extra keys and invalid JSON such as NaN or Infinity.
