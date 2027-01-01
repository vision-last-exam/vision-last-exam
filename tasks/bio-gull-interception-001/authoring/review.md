# Mid-air gull interceptions

One unbroken 30 fps crop in time, source frames 285–779 inclusive (9.5 to 26.0 seconds). Full 720×1280 spatial resolution and original speed, silent H.264. The contributor confirmed authorship, reviewed all seven outcomes and four contact annotations, and authorized CC BY 4.0 distribution. No external sensor or independent camera was available.

Track the dominant chunk from release, compare its motion to candidate bills and seek continuing co-motion after contact versus a growing gap. Distinguish a temporary silhouette crossing from a transfer by checking where the piece reappears. Use the first contact of the decisive encounter, not the initial occluder. The 2-frame and 40-pixel tolerances are pilot settings for motion blur and repeated source frames, not calibrated inter-rater bounds.

| Throw | Zero-based clip frames | Evidence |
|---|---|---|
| 1 | 8–13 | Leaves left before interception. |
| 2 | 91–122 | Reappears right of first bird at 108–111. Right bird takes it near 112. Still held at 117–122. |
| 3 | 148–173 | Reaches bill around 163, then falls below at 165–169. Exclude crumbs. |
| 4 | 218–222 | Main chunk exits left clear of bill. |
| 5 | 301–323 | Left bird turns with chunk after 318. Check 320–322, not just repeated frames. |
| 6 | 394–416 | Passes above two competing gulls. Piece stays separate near wingtip and exits right. No inference beyond frame. |
| 7 | 450–479 | Piece grazes top boundary, returns among crumbs, approaches bird from right at 468. Bill closes near 469, piece moves with bird through turn at 472–475. |

## Contact annotation and audit

Frame indices start at zero. Estimate the chunk center where its trajectory first meets the bill in the decisive encounter. If obscured by the bill, use the last approach and first overlap to estimate the center. These are approximate image annotations, not physical measurements. An earlier draft used (550,305) and (200,490) at frames 112 and 163. Reviewing contact overlays after model testing led to recentering those two points at (557,320) and (206,493). Frame indices and tolerances did not change. The original pilot key SHA-256 was c94e7ddaae8204b6de515dc746b91212f3fc49705a1643a7ae858460b6e7012f.

## Solvability Reason

After release, follow the dominant piece until it leaves view or reaches a bill. In frames 108–122 it crosses one bird and is intercepted by another, while frames 161–169 show a growing gap between the bill and the falling piece. The combination of approach, contact and subsequent separation or shared motion distinguishes the outcomes even when one frame is ambiguous. At 30 fps the two-frame tolerance covers a one-frame onset ambiguity and repeated imagery, and the 40 px radius exceeds the largest overlay adjustment (about 17 px), without constituting a measured confidence bound.

## Blind evaluation

Magpie, high reasoning requested, no web tools (web_search = 0), online inference, offline Docker extraction. No answers, demonstrations, prior responses, shell or web access were supplied to either solver. These are frame-sheet evaluations, not native-video or fully airgapped agent runs. The same instructions and MP4 were used throughout (clip SHA-256 9a3b438f3fa259668b70c1681ca1e0e373823b8e22dca471e78d46f01d7a7b36).

Each model received three independent requests per protocol. Selected mode provided every third frame plus up to ten model-selected crops [start frame, x, y, width, height], each 12 frames. All mode provided all 495 frames resized to 264 by 469 on 21 sheets. The answer strings in experiments.json were scored without repairs. Each score below counts trials where the entire field was correct, including nulls.

| Model | Count | Outcomes | Contacts | Full reward |
|---|---:|---:|---:|---:|
| GPT-6.3 Astra | 6/6 | 6/6 | 6/6 | 6/6 |
| Gemini 4 Neon | 1/6 | 0/6 | 0/6 | 0/6 |

Astra passed on both the initial and recentered key. Neon missed the third and seventh outcomes in five trials each. Its one correct count resulted from offsetting errors. Of 24 non-null reference contacts, 11 were localized within both tolerances by Neon. An Astra text-only baseline predicted four and scored zero. The media-free metadata baseline has identical inputs because no sidecar data are provided. This small comparison does not establish beyond-human difficulty. A separate pilot with identity tracking was excluded because the question was different.

Harbor 0.31.0 used an image built directly from the submitted Dockerfile via a build proxy, selected locally as a prebuilt image. Oracle scored 1 and nop 0. All malformed input checks passed.
