# Capture and selection

Zenodo version https://doi.org/10.5281/zenodo.17578932, Kumar G, Kumar M N and Anitha M L, Multimodal Dataset for Connect Four. The [dataset paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12926560/) describes the physical games. The source is a single original game from the video archive. No synthetic vectors, move labels, game engine or computationally generated boards were used as media or truth.

The archive is 4,679,146,588 bytes. The repository lists MD5 d2efed2dd812e1243e3ad5ec731ac352. Only selected byte ranges were downloaded, so this archive checksum was not independently verified. Its ZIP directory places member Connect4_Videos/12.mp4 at 63566542 with a 52-byte local header. The following commands recover only that member and reproduce the input from it.

```sh
curl -fLsS --range 63566594-84531156 -o compressed.bin https://zenodo.org/records/17578932/files/Connect4_Videos.zip
python3 - <<'PY'
import zlib, hashlib, pathlib
data = zlib.decompress(pathlib.Path('compressed.bin').read_bytes(), -15)
assert len(data) == 20976657 and zlib.crc32(data) == 1281122320
assert hashlib.sha256(data).hexdigest() == '19d643f3c19576254ed0e2e558067c6289a10a9f4ab736524262e0d5f150a8fc'
pathlib.Path('12.mp4').write_bytes(data)
PY
ffmpeg -threads 1 -filter_threads 1 -i 12.mp4 -an -map_metadata -1 -vf 'crop=720:340:0:140,setpts=N/(30*TB)' -r 30 -c:v libx264 -threads 1 -preset fast -crf 16 -movflags +faststart rail.mp4
python3 authoring/reveal.py 12.mp4
python3 authoring/controls.py environment/assets/rail.mp4
```

Delivered MP4 SHA-256 b69faeaee9505e06102123ed96dea6b4be850996e2635ad63f899f26ca03dbac. Different encoder versions can change this hash. The native 720 × 1280 video has 2,255 frames and lasts about 75.13 s. The top strip includes most of the hand motion, all seven entry points, and sometimes part of the second row down as the camera drifts. The crop excludes the lower board so that the full recording provides separate evidence. Every frame appears once in order. The nominal frame rate changes total duration by about 0.03 s. No time is graded. The source is silent. Two further preselected members from other camera groups (38 and 44) also have one vide track and no soun track in their MP4 moov boxes. Only the leading and trailing ranges of those two were inspected. No inference is made about audio in the remaining archive.

## Independent reveal

Run reveal.py on the original. anchors.json records four aperture centres at each checkpoint, ordered top left, bottom left, top right, bottom right. They were estimated by fitting the visible rim contours to the board grid. They contain no disc labels. Project all 42 cell centres, sample medians with three square sizes (9, 13 and 17 pixels), and separate saturated red and yellow cells from the light background and hands. Every sample size gives the same occupied cells and colours at all 25 checkpoints. The fourth and fifth drops and the final two are paired in the checkpoint differences. In each case the two colours differ and alternation fixes their order. Frames 193–199 also show yellow ahead of the red release. The final red falls at 2165 before the left player's last reach. The full sequence of checkpoint differences is in reveal.txt. The fields after the move number are frame index, colour, column and height, with one-based columns from the left and heights from the bottom.

All 69 possible four-cell segments are tested on the final settled board by looking for four consecutive occupied cells from each occupied origin. Their first completion is given by the largest index along each segment. Two overlapping rising diagonals complete together. One runs from column 1 height 1 through column 4 height 4. The other runs from column 2 height 2 through column 5 height 5. This is a full-record reveal, not a separately instrumented game. It does not depend on the cropped-video solver.

## Public reconstruction

All frame numbers are zero-based. Step through every approach, counting one successful insertion per alternating turn. The right player starts with red. The left player's disc is often invisible in the hand, but emerges yellow. TURNS in solution/solve.py records visual checkpoints in the public clip. They are hand-selected release or reach frames, not automatic timing predictions. In particular red approaches column 1 around 1814 but withdraws with the disc. At 1840 it is still in the air and at 1895 it falls through the hole. Frame 435 locates a red insertion before the incoming hand covers it at 438. For move 25, look at frames 2161–2165. The red reaches x ≈ 279 at y ≈ 312 in frame 2165. The flanking apertures are at x ≈ 225 and 327. This is column four, not the red still held above the rail earlier.

Read each colour flash relative to the moving rightmost hole, using the spacing of about 51 pixels in frame 0. In 21 cases this yields a single nearest column, with the largest residual 0.184 spacings. All 21 columns stay the same for pitches 49 through 53. Overlapping hands and drift mean that the remaining five yellow drops should not be forced to their nearest apparent colour blob. Use the following deliberately broad constraints.

* On turns 18 and 20 only, admit any slot from 4 to 7. Compare the knuckle positions at frames 1288 and 1455 with the third slot at x ≈ 268–274 in frames 1230 and 1308 and x ≈ 291–295 in frames 1425 and 1469. The left forearm covers the left slots but the closed fist is far to the right. Its right edge is at 510 and 558. In the eight earlier visible yellow drops that edge was 78–108 pixels to the right of the disc. Even twice the largest measured offset would not reach column 3. The other three obscured turns may use any column. This is a conservative visual judgement about a consistent grip, not an anatomical limit.
* Compare the seven exposed arcs of the fifth level from the bottom at frames 1498 and 1814. They are all pale at the first checkpoint. At the second, only the fifth is yellow. Its median red minus blue is 0–4 versus 144–152 over 105 nearby samples per image. At that moment red has not yet played again. Thus the yellow disc newly seen on that level must be accounted for by the intervening moves.
* Reject histories with overflowing columns or a first win other than on the final drop. Of 5,488 tentative assignments, 12 meet these checks and every one gives the same union. The complete history is not claimed unique. Removing the fifth-level observations admits 208 histories with 13 different answers. For instance putting yellow into column 5 on turn 18, then column 6 on 20 and column 5 on 22 would put a winning disc in place too early. The pale fifth aperture at 1498 rules this out.

The guess space even with the count, alternating colours, last turn and size of the union supplied is 495 subsets of four of the preceding twelve yellow drops plus the last. This is a uniform subset baseline, not a model of players' preferences. Neither names nor codec fields describe the moves. There is no sound stream. Simple blob and skin-position controls with the benefit of the event frames hit 12 and 5 of the 21 directly observed columns respectively. Both overflow a column. See controls.py. The main limitation is that the checkpoint selection and interpretation of the two right-side reaches depend on visual inspection. No claim of a general-purpose tracker or a measured human limit is made.
