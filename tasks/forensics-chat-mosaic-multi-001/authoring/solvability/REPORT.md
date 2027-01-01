# Mosaic recoverability evidence

**Closed input-only solvability was not established.** This directory records completed local experiments; no input/task/PR files were changed. Author confirmation and oracle replay are not counted as evidence of inverse recovery.

## Input-only recovery check

`ocr.swift` invokes the installed offline Apple Vision text recognizer (`accurate`, Chinese simplified/traditional + English, language correction disabled). Its executable reads only the JPEG path supplied. It was run on all six environment JPEGs; full observations are saved in `ocr01.json` ... `ocr06.json`. `ocr_target_results.json` cross-checks those observations against the author-provided target rectangles: **zero OCR observations intersect any of the six target bubbles**. Clear surrounding messages are recognized. This is a real failed input-only computational attempt, not evidence of impossibility. The agent had previously inspected GT, so this is not an independent blind model test.

Reproduce on macOS:

```sh
swiftc tasks/forensics-chat-mosaic-multi-001/authoring/solvability/ocr.swift -o tasks/forensics-chat-mosaic-multi-001/authoring/solvability/ocr
tasks/forensics-chat-mosaic-multi-001/authoring/solvability/ocr tasks/forensics-chat-mosaic-multi-001/environment/assets/chat_03.jpg
```

## Renderer calibration experiment

`render.swift` uses native AppKit to render a supplied string/font/size into PNG. `visible_font_fit.py` reads **only chat_04.jpg** and calibrates against its unmasked line “Just cleared customs, grabbing” (manually verified OCR); it sweeps system, Arial, Helvetica, and Helvetica Neue over ten font sizes. The metric aligns ink bounding boxes at top-left and compares grayscale coverage on a zero-padded common canvas. It is a coarse calibration diagnostic, not an optimized registration or likelihood model. The best candidate was system font 37 with coverage MAE about 0.236; there is no exact renderer fit. `visible_font_fit.json` preserves all scores. In particular, using locally available system fonts cannot presently be claimed to reproduce the original browser screenshot renderer.

`font_fit.py` is a **separate author-only** diagnostic that reads one clean target and its known transcription. Its best tested candidate was Arial 36 (coverage MAE 0.194). It does not recover text; it must not be reported as image-only evidence. Native rendering samples and these diagnostics are retained for reproduction.

```sh
swiftc tasks/forensics-chat-mosaic-multi-001/authoring/solvability/render.swift -o tasks/forensics-chat-mosaic-multi-001/authoring/solvability/render
python3 tasks/forensics-chat-mosaic-multi-001/authoring/solvability/visible_font_fit.py
python3 tasks/forensics-chat-mosaic-multi-001/authoring/solvability/font_fit.py
```

## Controlled signal distinguishability (author-only)

`controlled_substitutions.py` reads GT, generation parameters, and all four Chinese clean originals. It holds all other clean pixels fixed, replaces each target character cell by every different character cell already present in that *same hidden message*, and also tries a blank cell. It then applies the recorded 11px block-average operator and measures local RGB MAE to the actual JPEG. Character advance (34px), tile placement and crop dimensions are explicit in the script/output.

Across **34 target positions and 290 alternative substitutions**, the unchanged reference beats every tested alternative. The smallest local MAE increase is **0.7478269 RGB levels** (0–255 scale); full candidate residuals are in `controlled_substitutions.json`. This establishes that these particular substitutions are distinguishable under the supplied exact geometry/background and empirical raw-residual metric. It shows real retained glyph signal beyond mere forward consistency.

It does **not** search arbitrary Chinese characters, alternate renderers, Latin text, variable-width spaces, punctuation, wrapping, or joint multi-character alternatives. Glyphs are taken directly from hidden clean targets and are unavailable to solvers. The smallest margin is not a calibrated significance bound, since JPEG/model errors are not probabilistically modeled. Therefore this result does not prove uniqueness or supply a solver.

```sh
python3 tasks/forensics-chat-mosaic-multi-001/authoring/solvability/controlled_substitutions.py
```

## Missing calibration and concrete next step

The task environment contains only six JPEGs. `instruction.md` says block-average mosaic followed by JPEG and exact transcription, but supplies no font file/fallback stack, font size, rendering engine/platform, text origin/advance/layout rules, block size/grid phase, target rectangles, or JPEG reconstruction settings. Some geometric quantities may be inferable from the images; their omission alone does not prove insolubility. However no completed image-only estimation and reconstruction chain is currently available.

The most useful author-side addition is the original **reproducible renderer and font assets**, together with a calibration procedure fitted on unmasked messages and an explicit supported character alphabet. A solver can then estimate mask/grid/layout from the JPEG, perform beam/dynamic-programming sequence search under forward degradation, output all six transcriptions, and enumerate close alternative characters/spaces/punctuation with residual margins. If a finite candidate set is intended, it must be supplied to the solver rather than selected from GT during evaluation. This is a task-design decision, not an already-authorized change to frozen assets.

Acceptance evidence remains: a successful executable that reads only environment assets/instruction, independent adjudication against held-out GT, and explicit competing hypotheses for all exact-match-sensitive distinctions. None is fabricated here. The completed experiments strengthen signal evidence while leaving the task marked **solvability not closed**.
