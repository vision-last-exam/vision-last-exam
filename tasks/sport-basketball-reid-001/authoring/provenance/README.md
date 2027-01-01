To regenerate from the licensed archive, obtain the video and GT members named in ../PROVENANCE.md and place them under raw/UVY/basketball_V04/ in a separate working directory. In that directory run:
```sh
mkdir -p frames
ffmpeg -v error -i raw/UVY/basketball_V04/vid_HqjBrKOjtDM.mp4 -vf "select='not(mod(n,3))'" -vsync 0 -q:v 2 frames/f%04d.jpg
```
Create empty sport-basketball-reid-001/environment/assets and sport-basketball-reid-001/tests directories there. Run generate.py, pool.py and then detach.py from that working directory using Python 3.11, NumPy, SciPy and Pillow. The last step retains one location per connected component of overlapping crops. The second step renames the 192 follow-up crops and puts the 20 snapshots in a common pool. It records the original sampling order in tests/gt.json. The helper extract.py can retrieve selected archive entries via HTTP byte range if the ZIP central directory index uvy.txt is prepared by listing the archive. The original ZIP is available through DOI 10.5281/zenodo.21303900.

Run archive.py next in the same working directory. It checks the source annotation digest, regenerates the seeded player permutations, verifies every within-clip link and replaces the file names of the 77 detached crops with content identifiers.

Run `python overlap.py sport-basketball-reid-001 raw/UVY/basketball_V04/gt/gt.txt`. It constructs the overlap graph from the original crop rectangles and derives the mask owner sets, paired identities, frame keys and relative offsets from the original annotations.

Next run `python encode_crops.py sport-basketball-reid-001` on this generated copy. This records dimensions before converting all 240 native crops to grayscale thumbnails and records the seeded reflections of the 77 detached crops. The encoder paints the existing privacy rectangles at native intensity 80 using the clipped UVY annotation boxes. The encoder stores the source luminance of each unmirrored detached crop in the private grading key. The exporter records the filters and subpixel trim indices separately for each axis.

Finally run `python axes.py sport-basketball-reid-001` to center the horizontal coordinates, subtract 240 from each vertical coordinate, record the 20 two-axis codes, and round the coordinates to the 50 by 32 pixel grid.
