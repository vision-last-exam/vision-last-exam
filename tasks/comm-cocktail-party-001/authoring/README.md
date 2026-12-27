# Ten four-speaker mixtures

## Recordings and reference

The four speakers recur across clips. All forty original takes, the forty sentences and the ten panel arrangements are distinct. These are new mixtures of individual real utterances in the [GRID Audio-Visual Speech Corpus v1.0](https://zenodo.org/records/3625687). See [NOTICE](../NOTICE) for credits, licensing and changes. The public speech footage is limited to the mouth region to preserve visible articulation. No speaker identification is requested.

[The source manifest](sources.json) specifies the original MPEG path, SHA-256 and crop center for every panel and the final MP4 checksums. The corpus filenames encode the utterances. Keep them out of the task image. The only input files in the working directory are ten MP4s with neutral names. Each has one video stream and one mono audio stream, with no subtitles or speaker IDs.

- For every 25 fps recording, take all 75 frames. Crop 112 × 64 pixels around the specified center. Tile in viewer reading order, enlarge the grid by a factor of three, then encode to H.264 with CRF 15.
- Average the source channels, remove DC, normalize each utterance to unit RMS and pad the tail to 132,300 samples at 44.1 kHz. Add all four, set the peak to 0.85 and encode as mono AAC at 160 kb/s. All inputs keep their original time origins.
- For each MPEG, read the corresponding `alignments/<speaker>/<stem>.align` from the corpus alignment archive. Omit `sil` and `sp`. The remaining six tokens in order give the reference in `tests/gt.json`. The reference solution writes these labels to exercise the grader. The separate reader does not import the labels, source identifiers, original recordings or clip times.

## Recoverability and controls

Frames around the articulations of the letter and number are especially informative. Each panel supplies a separate 75-frame visual signal for the same mono waveform. Resize a square crop of each mouth, padding vertically by replicating the edge rows. Use [AV-MossFormer2](https://huggingface.co/alibabasglab/AV_MossFormer2_TSE_16K) to extract one voice per visual signal. Fit the four gains by least squares, subtract the three other estimates for each target, then extract a second time with the same visual input.

Apply [wav2vec 2.0 phoneme recognition](https://huggingface.co/facebook/wav2vec2-lv-60-espeak-cv-ft) to each estimated voice. Use CTC forward and backward probabilities over the full GRID grammar of 64,000 possible sentences per voice. Pick the most probable word in each slot. There are no per-clip word lists, exclusions across panels or speaker-specific templates.

See [the measurement table](measurements.md) for the synchronized predictions, the same audio with each panel held at its middle frame, the four-cycle of visual inputs and the waveform assignment audit. A cycle moves the old bottom right to top left and shifts the other three forward in reading order. The comparator follows that permutation. For a separate attribution check, compare each estimated track to each withheld original using scale-invariant signal-to-distortion ratio (SI-SDR) and rank all 24 permutations by mean SI-SDR.

**Selection and limits.** We favored sufficiently long letter and digit segments and limited similar-sounding letters in the candidate pool. We screened mixtures against the corpus labels for complete recovery and excluded flat video frames. Accepted takes were retired from the pool. We then reran the same reader in a new process using the selected MP4s, the static models and the complete grammar. This is a construction check on deliberately selected examples. It is not a held-out performance estimate, a proof against every phonetic alternative or a frontier-model evaluation. Overlap of pretraining with GRID cannot be excluded. The model weights and dictionary are author tools outside the solver image.

## Frontier evaluation

GPT-6.3 Astra at xhigh completed one attempt at the ten-clip task in about 38 minutes, within the 120-minute limit. The [run record](frontier.json) includes the literal answer, task file hashes, tool names and exit codes in order, and score. Elapsed time is rounded to minutes. Host identifiers, wall-clock timestamps and local logs are omitted. OpenAI hosted inference. The only model tools were shell commands, PNG viewing and WAV playback in a disposable Docker container with networking disabled, only loopback, no host mounts and only the ten MP4s in the initial workspace. The model received the English task prompt. Web search was disabled. All 227 tool calls returned successfully. No reference files, auxiliary checkpoints or isolated tracks were supplied.

**Reward 0.** The JSON was valid. Only clip02 was fully correct. The answer matched 22/40 instructions and 212/240 words at their assigned positions. The 28 word errors included 15 letters, 4 colors, 3 adverbs and 2 each for commands, prepositions and digits. In clip09 the only error was a letter in the bottom-right panel. Across all clips, optimizing whole-sentence assignments over all 24 permutations per clip raises the word count from 212 to 213. Thus panel swaps alone cannot account for at least 27 mismatches. This diagnosis describes one attempt and does not establish a pass rate or separate all perceptual and inference errors.

The verifier writes a binary `reward` to `reward.txt`. All 40 transcripts must match at their assigned clip and panel for a reward of 1. The additional `continuous_score` in `report.json` is diagnostic only. Each exact transcript contributes 0.25 within its clip. Averaging the ten clips gives the number of exact transcripts divided by 40. Missing or malformed submissions receive zero on both measures.

Replaying the saved answer yielded **0.55** (22/40) and the original reward of 0. The run record preserves the original `score` and `grader_sha256`. The `diagnostic_replay` entry records the updated verifier hash and the added metric. No new model inference was performed.

To verify the score without model access, run from the task root with Python 3.12. This checks the input hashes and compares the current verifier output with the original report plus the diagnostic field.

```sh
python authoring/replay_frontier.py
```

## Reproduce

From the task root, use Python 3.12. The reported run used PyTorch 2.8.0 with CUDA 12.8 on one H100. The ClearVoice module is imported directly to skip its downloader. A device-independent fold implements overlap-add. The weight downloader verifies SHA-256 before inference.

```sh
python -m pip install -r authoring/recovery/requirements.txt
python -m pip install --no-deps clearvoice==0.1.2
W=$(mktemp -d)
R=$(mktemp -d)
python authoring/recovery/weights.py "$W"
```

After preparing the environment, disconnect from the network. Run each control with the same ten MP4s and random seed. CPU is also supported with `--device cpu`. The floating-point outputs can vary with hardware.

```sh
for mode in sync cycle still
do
  python authoring/recovery/solve.py environment/assets "$W" "$R/$mode" --device cuda --control "$mode"
done
python authoring/check_grader.py
python authoring/compare.py "$R"
```

To audit the references separately, put `alignments.zip` and the listed MPEGs from the four speaker archives under `$SOURCE`, preserving paths such as `s1/<stem>.mpg`. Run the following after prediction. Codec builds can produce different bitstreams on regeneration. The audit checks the actual supplied MP4s frame by frame against the original crops, checks the decoded mixture and verifies all source labels.

```sh
python authoring/check_sources.py "$SOURCE" --results "$R/sync"
python authoring/render.py "$SOURCE" "$R/rendered"
```
