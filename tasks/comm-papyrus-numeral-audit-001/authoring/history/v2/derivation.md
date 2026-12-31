# Restoration method

1. Separate the printed queries by panel and horizontal midpoint. Sorting by top and then left gives station lengths 20, 43, 42 and 52. Keep the original query number on each box.
2. Inspect each crop at original scale beside the keyed instances. Extend the view to either side to see long returning strokes. The dark marks in a rectangle sometimes belong to different neighbouring groups.
3. Assign a visual cost to each plausible reading. Track a state of four counts of consumed boxes. At the next log value, try appending it to the next unused box of each available station, adding that box's cost for that value. Keep the smallest cost per state and ties. The terminal state consumes every query. This is exact for the chosen costs because later choices depend only on the four remaining suffixes.
4. Inspect places where alternative traces change a reading. A short upper stroke over the hook matters for Q15 versus Q42 or Q76. Compare the entire long stroke and its right endpoint for Q20 and Q65, and the steep group in Q78 with its neighbour Q84. Check the other station before changing a value. Recover the values in query order. The four lists must interleave into the printed stream.

The source is the DDD transcription matched to the original polygons. The merge is simulated. Its trace is one witness, with no privileged order among identical values. The oracle replays the source readings. The alignment audit measures how much the log can constrain an imperfect image reading. It does not recover the reference from the log alone.
