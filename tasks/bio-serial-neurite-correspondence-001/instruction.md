# Trace neurites through serial electron microscopy

Reconstruct the identity of each marked neurite profile across a stack of real mouse cortex sections. The tissue is sampled at 6 nm per pixel in-plane and 30 nm between adjacent sections.

Each field named in /workspace/manifest.json has its own directory under /workspace. Files 00.png through 18.png are consecutive grayscale micrographs. The two 16-bit PNGs anchor-00.png and anchor-18.png label the corresponding endpoint sections. Zero means background. The nonzero instance IDs were independently reassigned in each map. Their numeric order and equality across maps carry no information.

Each manifest entry maps a point ID to [x, y] on section 09.png in that field. Coordinates are zero-based, x to the right and y down. Trace the process containing the point to each endpoint using the intervening sections. A correct link follows the same 3D neurite, even when other profiles pass nearby. All marked processes remain inside their field, with one connected profile per section and nonzero overlap between consecutive profiles. Other profiles may enter, leave or split. The marked processes are distinct within each field.

Write /workspace/answer.json as a UTF-8 JSON object mapping each of the 73 point IDs to [ID in anchor-00, ID in anchor-18]. Both values must be JSON integers. Include every point exactly once and no other keys. The reward is 1 if every pair matches the annotated identities and 0 otherwise.
