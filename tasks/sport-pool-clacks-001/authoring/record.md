# Reproducing the take and the decision

The capture is Candeadly's own 24 October 2026 recording [Player breaking pool rack.webm](https://commons.wikimedia.org/wiki/File:Player_breaking_pool_rack.webm), Commons page 202197241, CC BY 4.0. The license, credit and changes are in NOTICE. In a clean copy of the task with an empty environment/assets directory, verify the download against NOTICE before running the script.

```sh
curl -fL https://upload.wikimedia.org/wikipedia/commons/d/d1/Player_breaking_pool_rack.webm -o source.webm
sha256sum source.webm
sh authoring/media.sh source.webm
python3 authoring/audit.py
```

With FFmpeg 8.0.1, the two independently produced copies matched byte for byte.

| File | SHA-256 |
| --- | --- |
| table.mp4 | e5ff5dffcb7a5f5caa842e7e12eac74f422c45fa77658d4a01d73afcbecd89b9 |
| room.wav | 5711377cd7720b7617f499f0e5d633849e011ecce16d31d5caecec198d37323a |

The camera is close to cloth height. Source rows 192 through 767 keep the whole width of the shot and every ball visible during the return. Decoded RGB comparisons over the first 360 frames gave mean PSNR 50.37 dB and minimum 48.23 dB. The stereo samples equal the first 288,288 frames of the full source decoded to signed 16-bit PCM, including the recorder's own peak limitations. The retained shot has room sound, cue strike and impacts. There is no music or speech. Both tracks run for 6.006 s. The original WebM may emit a final Opus packet warning on decoding all the way to its end. The selected interval decodes cleanly.

## What establishes the contacts

The ground evidence is a continuous optical record including the emergence after the occlusions, plus the contemporaneous stereo microphone. There is no official referee annotation or second angle. The ball identities are deductions from this original evidence. Neither a tracker label export nor the output of the reference script was used as ground truth. Frames below are zero based. The two sound events were selected by the recorded energy rule, without choosing an easier attribution for the faint third click at the left margin.

1. Use the first sudden scattering around frames 193–194 and the loud attack at 3.238 s (frame 194.09) to check rough agreement. Around frames 208–210 the white ball turns at the right edge of the side pocket and comes back left. Allow a couple of frames between a fitted approach and a microphone transient. This includes exposure, propagation and camera latency. There is no scored timing tolerance.
2. Look at the 960-sample stereo energy maxima. In loudness order the window starts are 4.072542 and 3.750875 s. The energies in squared PCM units are 138753787525 and 97632436347. Backtracking to the steep leading edges gives 4.063042 and 3.750896 s. Comparing the direct arrivals at the two mics gives about one sample of left lead and then almost zero difference, respectively. The next distinct attack at 4.258 s leads by about four samples on the left. These delays give a rough spatial check only.
3. For the earlier event, follow the yellow stripe out of the group. It shows a large pale cap at frames 210 and 240 and a yellow band at 217–222. The solid yellow is much larger in projection and leaves the left side. The returning white disappears behind the stripe and reappears on its left. Then the white crosses behind the purple solid. The number patch on that purple ball progresses continuously from x=795 to 825 in frames 217–228. It shows no impulse comparable to the striped ball's speed change. This distinguishes the two close overlaps.
4. For the later event, follow the pale return behind the central group. See x near 690 at frame 230, then the sliver between foreground balls near x=505 at frame 238. A maroon band on a broad cream cap is visible to the left of the solid blue, especially in frames 232–242. The solid maroon is still behind the orange stripe much farther right. The original rack shows the separate red and purple stripes at its left end. After contact the maroon stripe surges left and the white reappears on its right at frames 244–251. The blue ball's left edge moves only from x=294 to 302 in frames 235–253. The separating balls constrain the identities even though the contact point itself is obscured.

## Measured checks

The guided solution uses short visible rim segments from the public video at y=263. It estimates projected center positions with locally observed radii of about 54–60 pixels, then intersects the before and after fits. Velocities below are signed horizontal pixels per frame. This is a check of contact geometry, with neither exact conservation of image velocity nor exact physical depth assumed.

| Visible track | Frame ranges | Fitted slopes | Projected turning point |
| --- | --- | --- | --- |
| Cue | 215–221, 226–228, 251–258 | −17.82, −28.00, −15.27 | 223.29 and 243.86 |
| Yellow stripe | 215–221, 225–234 | +8.82, +15.50 | 223.54 |
| Maroon stripe | 231–242, 243–246 | −2.20, −22.90 | 242.45 |

At each event one track gains horizontal velocity as the other loses it. The projected center gaps at the striped balls' fitted turning points are about 44 and 114 pixels. Both are consistent with contact at different depths. The microphone attacks project to frames 224.83 and 243.54, with no other comparable attack within either local uncertainty interval. These joint observations exclude both simply crossing behind the yellow stripe without an impulse and hitting the foreground blue instead of the maroon stripe. The same fits on the original decoded pixels give cue slopes −17.79, −28.00, −15.27, yellow +8.89 to +15.50, and maroon −2.13 to −22.60.

The script uses manually identified regions of this take. It does not claim automatic detection on other recordings. It checks a set of visual landmarks, measures both members of each interaction, compares their motion to the attacks and infers the stripe IDs from the footage. There is no separate held-out calibration shot. Twelve nearby combinations of four sample rows and three thresholds kept both opposite changes. The first intersection varied from 223.45 to 223.75 and the second from 242.39 to 243.52. Exploratory use of a single bright edge without isolating the badge or the dark stripe can instead latch onto the foreground number patch or the rotating white cap.

## Shortcuts

* Across 10, 20, 30 and 40 ms with start separation 100, 120 and 150 ms, all 12 orders agree. At 1 or 5 ms the order reverses, illustrating why peak height is unreliable here.
* Even perfect identities returned chronologically score 0/2 in rank position. Replacing one impact with the apparent purple or solid blue overlap scores 1/2 and no reward.
* Only PCM and silent H.264 are supplied. No answer labels occur in metadata. Assuming the cue and the first two numbered balls from the text, or giving their reverse order based on audio alone, scored 0/2. Sound gives the time and relative side but cannot name the painted bands. A successful video-only guess of the ordering remains possible. No claim is made that the correct rank cannot be guessed if both collisions are identified visually.
* A uniform pair at each rank gives 1/14400. Conditioning on both involving the cue and distinct object balls gives 1/210. These are uniform baselines, not estimates for a solver with partial evidence.
