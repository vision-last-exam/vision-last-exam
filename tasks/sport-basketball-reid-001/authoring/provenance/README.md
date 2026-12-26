To regenerate from the licensed archive, obtain the video and GT members named in ../PROVENANCE.md and place them under raw/UVY/basketball_V04/ in a separate working directory. In that directory run:
```sh
mkdir -p frames
ffmpeg -v error -i raw/UVY/basketball_V04/vid_HqjBrKOjtDM.mp4 -vf "select='not(mod(n,3))'" -vsync 0 -q:v 2 frames/f%04d.jpg
```
Create the sport-basketball-reid-001/environment/assets and sport-basketball-reid-001/tests directories there and run generate.py from that working directory using Python, NumPy and Pillow. The helper extract.py can retrieve selected archive entries via HTTP byte range if the ZIP central directory index uvy.txt is prepared by listing the archive. It is not required for local task reconstruction. The actual original ZIP is available through DOI 10.5281/zenodo.21303900.
