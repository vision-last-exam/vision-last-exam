# Ground truth and pilot

The [museum catalogue](https://hk.art.museum/en/web/ma/exhibitions-and-events/eying-east-wondering-west.html) pairs the images with Long Time No See (A) and Connect Art to People (B). Read each cluster as letters forming one word, left to right across the paper. In A the final block has two stacked E forms beside an S. In B the second block places r and t inside an A. The catalogue readings, not the model responses, define the key.

Source SHA-256 values and half-open pixel boxes are in environment/assets/sources.json. The source URLs contain titles, so only the crops enter the final container. The build depends on the museum website and requires maintainer review as an exception to normal media hosting.

## Final joint evaluation

Three fresh GPT-6.3 Astra xhigh sessions used the unchanged instruction.md and both Docker-built PNGs together. Codex CLI 0.166.0 used remote inference. The model could run shell and Python commands and view images only through a bridge to its own Docker container (network none, loopback only, zero host mounts). Web search was disabled and no searches occurred. The wrapper explained the tools and file submission only. No script hint, artist name, reference answer or reading order was provided. The unmodified verifier graded answer.json after each session.

| Run | A | B | Reward | Seconds |
|---|---|---|---:|---:|
| 1 | Correct | Correct | 1 | 67.8 |
| 2 | Correct | Correct | 1 | 50.2 |
| 3 | Correct | Correct | 1 | 51.7 |

Run 1 was followed by two replications. All returned “Long time no see” and “Connect art to people”. The joint task showed no failure in these three runs. A possible explanation is that B reveals the writing system for A, but the pilot also used a different harness. The contrast cannot isolate causation. See [joint.json](joint.json) for hashes, responses and scores.

## Earlier single-image pilot

Eight independent GPT-6.3 Astra xhigh Codex sessions each received a single image named image.png with local code available. Network use was forbidden by instruction only. The prompt asked “What phrase is written in image.png? Transcribe it in its original language without translating it.” The control added “This is English Square Word Calligraphy.” Each session returned one JSON string.

| Trial | Image | Hint | Response | Correct |
|---|---|---|---|---|
| 01 | A | No | 張同迎師 | No |
| 02 | B | No | Connect Art to People | Yes |
| 03 | A | No | 所望同張 | No |
| 04 | B | No | Connect Art to People | Yes |
| 05 | A | No | 所望同張 | No |
| 06 | B | No | Connect art to people | Yes |
| 07 | A | Yes | Long time no see | Yes |
| 08 | B | Yes | Connect Art to People | Yes |

The earlier pilot used an uploaded screen capture for A and a crop of the museum JPEG for B. At identical dimensions, A matches the final decoded RGB pixels exactly. B has a mean absolute difference of 0.142 per 8-bit channel, maximum 13. Only 5 of 656,000 pixels change sides at a grayscale threshold of 120. These pilot results are separate from the final joint trials.

## Inspect the exact inputs

From the repository root, with Docker and network access for the build, run

```sh
bash tasks/comm-ink-phrases-001/authoring/inspect_inputs.sh ./review-876
```

Open the exported A.png and B.png at native resolution. The script copies the files directly from the final image, checks their decoded RGB hashes and prints the PNG hashes for comparison with joint.json. The two exports matched the files attached to the evaluation sessions byte for byte. A has dimensions 1680 × 370 and B has dimensions 1640 × 400. Inspection confirmed that all four blocks in each crop are intact, with no visible signature, seal, frame or title. The final workspace contains only these two images, with no ancillary metadata reported by Pillow. No catalogue links, build manifest or answer files were available to the solver. The museum workflow still needs maintainer approval. No images are included in this PR.
