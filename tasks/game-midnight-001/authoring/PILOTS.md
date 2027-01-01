# Exploratory blind evaluation

Four fresh starts on this one wall. Each model saw only the English task and original JPEG as problem material. Model inference was hosted. The shell and image work ran under Docker Engine 29.5.2 in an ARM64 Linux VM with no external network. Participants were instructed to use only the assigned Docker bridge and the PNGs it returned. Each container had an unprivileged user, no bind mounts, no capabilities, no network and a read-only root. Neither prior conversations nor verifier feedback were supplied. Web search was disabled for the task (`web_search = 0`). The isolation of the inference agent's host tool choices relied on instructions. The Docker restrictions were enforced by the runtime.

| Run | Model | Effort | Initial score | Correct digits in first file | Correct fronts | Correct depths | Correct strips |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| T1 | GPT-6.1 Terra | High | 0 | 3/8 | 1/3 | 2/6 | 1/3 |
| A1 | GPT-6.3 Astra | Medium | 0 | 1/8 | 3/3 | 6/6 | 3/3 |
| T2 | GPT-6.1 Terra | High | 0, abstained | 4/8 after continuation | 2/3 | 4/6 | 2/3 |
| A2 | GPT-6.3 Astra | Medium | 1 | 8/8 | 3/3 | 6/6 | 3/3 |

T2 stopped without a file. The missing-file verifier awarded 0. A neutral continuation in the same context asked for a best-effort first answer without any task hint or correctness feedback. Its first file also scored 0. All T2 diagnostics refer to that continuation, which is not an additional independent run. An optional file-type utility failed on T2 because a magic database was absent. The JPEG decoded and image inspection proceeded.

T1 placed every lower-left grid in front, reversing two racks. T2 placed every upper-right grid in front, reversing the remaining rack. In each case substituting the reported directions reproduces the submitted code exactly. A1 grouped all games correctly but called one animal BEAR instead of IBIS. The wrong name changed the order of the first two weights. Its three strips produce the submitted answer in that order and the correct answer after just the name correction. A2 got all cues and the lock right. Every submitted solution used the three correct ordered stick repairs. Only the exact final code is scored. Diagnostics use recorded intermediate outputs and participant reports without evaluator feedback. They describe the recorded solutions and cannot establish internal causes.

## Scope of this evidence

- The runs used the original task prompt (SHA-256 `b1c35b5e4e30dc525031315d7ce8f9490628efa06aa44a131b2fdb5452634ede`). The submission clarifies that the weights apply to the strips, describes the procedural wall as a picture, formats the file paths and explicitly states the file and scoring rules. The puzzle rules are unchanged. The answer key and media are unchanged. Regrading all four files with the submission verifier reproduced the original scores.
- The image SHA-256 is `299c66d85dfaf28bff2029aacd0c8c2a5abde0cd038d6aba703cfb1f473971cb`. The pilots used a separate Linux image with Python 3.12, NumPy, djpeg and PNG I/O. It omitted Pillow, SciPy and OpenCV and allowed 1,750 MiB per container. The submitted Dockerfile provides a richer toolset. These are local pilot observations, not official VLE results.
- Neither configuration was retested on new puzzles. One success in four starts does not estimate a general model pass rate. Different reasoning efforts prevent a controlled model comparison. Trained-human performance remains unmeasured.
- Text-only and metadata-only deterministic controls each scored 0. These read eight decimal digits modulo seven from the instruction or from a file-description string followed by the instruction. They use no pixels and are not extra frontier trials. No auxiliary annotation files or EXIF fields accompany the image.
