# Trace processes through cortical tissue

Which probe tips lie in the same cell process? Recover the complete partition of 252 probes in a block of mouse cortex. A process can bend back on itself or branch, so several separate profiles in a section can belong to the same process.

## The volume

The files `/workspace/s00.png` through `/workspace/s40.png` are 41 consecutive, registered electron micrographs. Each shows a different physical section of the same tissue. They are 1024 by 1024 pixels, 8-bit grayscale. The sampling is approximately 6 nm per pixel in the image plane and 30 nm between sections. The brightness and contrast vary across the stack. Near-tangential membranes can look blurred.

`/workspace/probes.json` is a list of 252 triples `[x, y, z]`. The probe **ID** is its one-based position in the list. All three **coordinates** are zero-based integers. The origin in each image is its upper left pixel. The column x increases to the right and the row y increases downwards. The section z is the number in the filename. There are 126 probes in section 2 and 126 in section 38. Use the full stack, including the two sections beyond each probe plane.

## Connectivity

Follow the outer cell membrane through the volume. Include intracellular structures such as mitochondria in their enclosing process. Contact between different cells, including at a synapse, does not join them. Some unmarked profiles belong to marked processes, and some belong to processes with no probes at all.

Group two probes together if they lie in a common process connected within this stack, as delineated in an expert reconstruction. Every required connection has a continuous route inside the field of view, including through the intermediate sections. No link requires inferring a continuation outside the volume. The 252 probes belong to exactly 111 groups. Every group has at least one probe in each of the two probe planes. Do not assume a one-to-one matching between the planes.

## Submission

Write a regular UTF-8 JSON file at `/workspace/answer.json`, at most 65,536 bytes. Its sole key must be `"groups"`. Give a list of 111 lists of probe IDs. The order of groups and the order of IDs within a group do not matter.

```text
{"groups": [[<probe ID>, <probe ID>, ...], ...]}
```

Use each integer from 1 through 252 exactly once. Use JSON integers only. Strings, floats, booleans, nonfinite values, duplicate keys and extra keys are invalid. Reward is 1 for the exact partition and 0 otherwise.
