# Breakfast service

## Acquisition

The CoMind team at ETH Zurich releases the dataset at https://comind.ethz.ch/ under CC BY 4.0. See NOTICE for authors and terms. The `sources.json` file identifies the v1 recording, official download URLs, full lengths and SHA-256 values from the team's manifest (fields `size` and `hash`), locally verified SHA-256 values for each downloaded inclusive byte range (field `spans`), and checksums of the final exercise files. Only the required parts of the large sources were retrieved. The originals' full-file hashes are publisher values. No original authors evaluated or endorsed this task.

For each source, use the manifest URL to verify the MP4 path, then request each listed interval with HTTP Range, for instance `curl -fLsS -r "$interval" "$url" -o "$interval"`. Verify the interval digest. Write each response at its original byte offset in a sparse file of the listed length, one file per camera. The first and last ranges cover the header and MP4 index. Missing intervals are outside the selected material. Seeking directly to each selected GOP avoids decoding across gaps. An unabridged verified original works as well. A decoder inspecting frame zero on sparse input may report unavailable packets there.

The native streams are 1408 square, 30 Hz. Use zero-based frames. The pan tags are a seeded shuffle of A through F applied in cooking order, left to right within a batch (Python random.Random(83).sample). The helper stream h supplies the snapshots. Decode the indicated keyframe at full resolution, e.g. seek to frame number divided by 30 plus 0.012 s with FFmpeg input flags `-noaccurate_seek -skip_frame nokey` and output `-frames:v 1`. Crop with Pillow, no resizing.

|File stem|h frame|left|top|side|
|---|---:|---:|---:|---:|
|D|15181|446|410|490|
|FA|21464|670|421|490|
|EB|29469|644|448|490|
|C|34566|440|550|490|
|rack|23920|321|334|840|
|board|36121|304|240|840|

For each camera take the same continuous interval [1551,1603) s. Leader l is watch, helper h is sleeve. Retain the lower hand area throughout to exclude faces. Encode with FFmpeg 8.0.1 using the following options.

```sh
ffmpeg -threads 1 -filter_threads 1 -ss 1551 -i "$source" -t 52 \
  -vf fps=15,crop=1088:768:320:640,scale=748:528:flags=lanczos,setsar=1 \
  -map_metadata -1 -an -c:v mpeg4 -q:v 4 -threads 1 -bitexact "$view.mp4"
ffmpeg -threads 1 -ss 1551 -i "$leader" -t 52 -vn -af aresample=16000 \
  -ac 1 -map_metadata -1 -bitexact serving.wav
ffmpeg -threads 1 -ss 25 -i "$leader" -t 16 -vn -af aresample=16000 \
  -ac 1 -map_metadata -1 -bitexact earlier.wav
```

The earlier remark supplies context on the different bread. No simulated action, retiming, overlays, muting or visual occlusion was introduced. The separate earlier clip contains only audio. The stream labels, speech and positions in the solution refer to this particular recording.

## Checkpoints and independent evidence

The target is the state at the end of serving, before the cooks continue with the sausages and tomatoes. It says nothing about who eventually eats any egg. The team's automated transcripts were useful to locate the episode but do not supply the answer. Ground truth uses the actual synchronized films, including the uncut pan transfer, an alternate camera, and later independent views of the servings. No marked egg IDs or external diner list exist. In particular the plate owners depend on the cooks' own speech.

The six crops in witness.jpg are unscored corroboration. Read across each row. Times refer to source seconds unless identified as frames.

1. h frame 30190 shows the completed rack group. Its single D has acquired a satellite drop. The broad damaged yolk on A and the dark edge on F match the pair still in the pan in rack.png.
2. h frame 30689 shows compact E moving first. Crescent B is still in the pan.
3. h 1236.2 shows the final single C leaving the pan. Follow 1228–1240 s for the whole transfer.
4. h 1237.8 shows C landing on the open side nearest the scissors, beside E and B. This independently rules out interchanging the last two eggs taken toward the toaster.
5. h 1605.2 looks back at the two eggs on the window serving.
6. l 1604.8 sees both stove servings after the spatula has moved away. One has two eggs, the other has one.

Public solution, with movie frame numbers in the 15 Hz files:

- The earlier remark contrasts the third person's bread cut in two with the speakers' toast. The close voice takes the window plate for himself. In sleeve frames 104–201 the square slices are put on the near plate and the cut bread on the far one. This binds the three servings to people.
- At watch 174 the right egg with a drop is D. The prior photograph by the rack shows it already plated below the two eggs still in the pan. Follow it to the window toast by frame 260. In sleeve 342–357 the remaining two change hands together. The unbroken one goes on the near toast around frame 458. The spatula goes back under that egg and withdraws. The broad marbled yolk follows at 741–779.
- In board.png the larger crescent B has a thin extension on one side and a browned fork on the other. E is compact. The missing last single C takes the open side. Use the red scissors at the counter edge to rotate this view into watch 350, then follow the triangle during the lift to 382. The two upper yolks belong to E on the left and B on the right. C is the lower one. The approximate plate registration is a check on the matching of shapes. By itself it assumes no unobserved spin in place.
- The left hand lifts E to the window plate in watch 408–423. The bare right hand takes C from below B in 486–532, setting it onto the smaller bread. The speaker had offered both. B alone returns to the counter at 570 and remains there at 750. The other camera also shows it at sleeve 690. Sleeve 765 shows all stove yolks, with the last one being eased off the turner. Ignore the orange smears on the vacated plate.

The reference uses these semantic observations, approximate image landmarks, and listening annotations. It checks yolk locations on the released pixels, estimates registration and propagates the observed plate changes. It does not automatically recognize speech. A sweep varying saturation cutoffs (90, 110, 130), brightness floors (45, 55, 65), both scissors positions by up to 12 pixels on each axis (three choices on each), and registration scales (0.39, 0.44, 0.49) gave the same two nearest yolks in all 2,187 combinations. The smallest advantage over the runner-up was 33 pixels at movie resolution. This is a sensitivity check on one case, not an error bound for new recordings.

## Controls

The exercise offers four states per egg. Even knowing the four occupancy totals leaves 180 labeled allocations. This is a uniform reference distribution only. Speech alone with two eggs per person in cooking order gives 3/6. Even granting the correct staging and all other deliveries, assigning both proposed eggs to the guest gives 5/6. Swapping which of those two remains behind gives 4/6. With no speech, exchanging ownership of the two stove plates preserves the movements but scores 3/6. The bread difference makes a visual guess possible. All these allocations fail exact scoring. File order, packet sizes and durations supply no egg or diner identifiers. Videos are silent and speech is PCM. A constant U guess using only metadata gives 1/6 and equal shares in alphabetical order W,W,S,S,G,G give 0/6.
