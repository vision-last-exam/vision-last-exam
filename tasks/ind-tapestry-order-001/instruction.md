# Restore the loom record

A production archive has split one stretch of tapestry work into 22 excerpts. Restore their order from the evolving workpiece. The area being built is the **sloping teal patch on the white strip**, beside the loose fringe. The rectangular teal and yellow sample farther right is a different area.

The silent files in `/workspace` use single capital letters as IDs. Each MP4 shows the full view in forward order at one observation per second. The matching WebP is an **additional exposure at the end of that same excerpt**, 29/30 second after its final MP4 image. It shows the rectangle from x=920 to 1920 and y=300 to 840 in the 1920 by 1080 view, with right and bottom excluded, resized to 780 by 421 pixels. Coordinates run right and down from the top left. Number frames from zero. X is the known **twelfth** excerpt, counting from one.

Restore the sequence by the first moment of each excerpt. These are successive process segments, not contiguous frames across every cut. Transitions and adjustments can be missing. Treat them as one ongoing build with no replacement of the work, dismantling or unrelated intervening courses. A segment need not contain an entire pass. A loose length can lift again during an adjustment, and the same number of exposed vertical threads can recur. Track which side holds the free length and distinguish a move of the scraper from a change in the edge of the cloth. The hanging ends and parked tools can corroborate a join. Watch where the old loop hangs relative to the orange tuft and the horizontal ties below the cloth. The camera moves, so an apparent size change alone can be misleading.

Write `/workspace/answer.json` as one UTF-8 JSON object, at most 65536 bytes, in a regular file. Its only key must be `"order"`. The value is an array of 21 strings, the uppercase file stems **other than X** exactly once each, earliest first. Omit extensions. Do not insert X. There must be eleven entries before its known position and ten after it. No other fields, duplicate keys, nonstandard constants or whitespace inside identifiers are accepted.

The reward is 1 for the exact order and 0 otherwise.
