# Provenance and reconstruction

The source is Steel Monsters' recording at Kosteryovo. The second train, including the turning shot and the tail, is continuous in this excerpt. Wikimedia Commons records a license review on 26 July 2017. See NOTICE for the credit, permanent page version and CC BY 3.0 terms. To reproduce the source retrieval and processing from the task directory with FFmpeg 8.0.1, run

```sh
curl -fL -o source.webm 'https://upload.wikimedia.org/wikipedia/commons/transcoded/0/02/VL11-226_and_VL10-1535_freight_trains.webm/VL11-226_and_VL10-1535_freight_trains.webm.480p.vp9.webm'
sh authoring/process.sh source.webm environment/assets
```

SHA-256 for this Wikimedia rendition, then for the two released files

```text
40086f910d49a20f5beb7e3b8ed8337fc6a9f68a1d0ae3246d22a0a4bd19e8ad  source.webm
75ccc4c1e101d5e18211c09a5a411838fd65927a0c4a39a35da23422aeae931e  pass.mp4
f3a842534d1da0a32d3130869a1106f279b77c635c3b278313680bf26aa75071  platform.wav
```

Source video frame 8400 is public frame zero. The last source frame used is 11299. To recover a source coordinate, add 74 to the public y value and leave x unchanged. The fixed crop removes a lower-left source identifier and trims peripheral content. The audio uses the corresponding 168 through 226 s of decoded samples, with stereo preserved and 24 kHz sampling. Any container start rounding is below one video frame. Time in this task is defined on the supplied files. The figures in this note use zero-based frame numbers. Platform walkers face away from the camera. No personal screen or readable private vehicle plate is needed.

## Version 1.1.0 and direct observation

The original two-light exercise missed a grey tanker and overestimated support for an assumed transit between directions. The present task asks about one directly recorded frame after the sound. There is no transit estimate, no red-light query and no claim about true track coordinates. The two media files are byte-identical to the first exercise. The prompt and grading key have changed, so earlier scores are not comparable.

## Reconstruct the identity

The WAV has 480 stereo samples per frame. A symmetric 2,400-sample Hann window gives 10 Hz FFT spacing. The unique maximum of the summed squared magnitudes in bins 75 through 90 is frame 1369, 27.38 s. Add 750 frames. The low signal is visible at frame 2119, 42.38 s, corresponding to frame 10519 of the source. Use zero-based coordinates.

The visual checkpoints in solution/roster.tsv give a frame and distinguishing cue for every tanker in train order. They are observations from this clip, not an external manifest. Run `python authoring/audit.py review` from the task directory to render the four frame sheets. Each tile contains part of the neighboring sequence. Follow the specified hull through intervening frames, especially around the zoom and camera turn. The time gaps between checkpoints do not encode the number of cars.

1. Start behind both engine sections. The first four bodies are buff, dark with yellow emblem, wine and blue. The next four end with the burgundy hull just before the lateral yellow band. The yellow band, two separate dark tanks, sky blue, maroon, cream, brown and rusty end-ladder car take the count to 16. Zoom changes make a single car linger near the edge.
2. Mint, dark green, indigo and teal with large yellow lettering bring the count to 20. The tank marked 51561538 followed by the one marked 51659183 spans the camera turn. Check frames 1325, 1340, 1370, 1385 and 1415. At 1370 the ends separate clearly. Their order stays fixed as the photographer turns.
3. There are **three** grey cars between the teal and bronze bodies. Compare frames 1460, 1490 and 1520, source frames 9860, 9890 and 9920. Their white markings have distinct endings 982, 283 and 842. At 1540, source 9940, the roof rails, rounded ends, ladder columns near 503, 560 and 686 and separate underframes are visible together. At 1560 the bronze car follows. Collapsing the last pair would remove a whole tank body.
4. Bronze is car 24. Two yellow cars precede three distinct grey or violet cars, one with the round yellow logo and another with a rectangular label. The ochre tank is 30. It is followed by the cool blue car with continuous dark ladder rails and two yellows, then the long olive car. Follow this same run from frames 1779 and 1859 through 1910, 2000, 2060 and 2119. Use the neighboring warm colors to disambiguate the blue at a distance.
5. Checking backward, the light-blue rear with green end is at 2736. Rows 49–64 include a second olive, two successive rusty tanks at 2430 and 2460, a plain bright red tank and another yellow-lettered teal. There are 33 tankers behind the cool blue car. The uncut video supplies the recorded sequence and the soundtrack supplies the event, with no independent list of serial numbers.

## Projection, controls and limitations

The bright core of the low lamp at frame 2119 occupies x 129–130, with strongest column 130 around y 206. The cool blue tank has a dark curved end near x 127. Follow the vertical run of rungs near x 131, distinct from that edge. In rows 151–173 the three neighboring ladder centers have dark columns at 122, 131 and 140. Their absolute gaps to the lamp are 8, 1 and 10 pixels. More distant ladders are outside this bracket. The middle ladder belongs to the cool blue hull at index 31. The nominal advantage over the closest alternative is seven pixels.

Shifting each vertical bound independently by up to three rows, using a two- or three-column search radius and moving the signal center by one pixel either way leaves all 294 local tests with the same winner. Minimum advantage is five pixels. The original Wikimedia rendition gives the same ladder columns. This tests local measurement conditional on identifying the rungs. The reference uses scene-specific checkpoints to do that identification.

Both audio channels separately peak at the same frame. The expanded 740–910 Hz and narrowed 770–880 Hz bands also give 1369. Broadband energy peaks at 722 and the largest compressed frame is 500. With no audio, using a side-on view at frame 1350 instead takes the observer to 2100, where the preceding ochre car is closer. Some nearby times still yield the correct car. The camera turn gives a visual timing prior.

An audio-only count starting at frame 631, the first of 50 consecutive full windows above one quarter of peak broadband RMS, gives 50 at the observation time under a fixed 0.6 s per car. Neither PCM block sizes nor file metadata identify the car. With 64 positions a uniform guess succeeds with probability 1/64. Guessing near the middle is a stronger prior. The challenge is an ordinal along one continuous sequence, not a set of independent subquestions.
