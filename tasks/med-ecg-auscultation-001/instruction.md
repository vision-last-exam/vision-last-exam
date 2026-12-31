## Task

For each of the 8 clips, determine both its cardiac rhythm class (`rhythm`) and its audio-visual synchronization status (`audio_sync`).

## Inputs

The video `/workspace/input.mp4` (`608×270`, `30 fps`, `44.0 s`, with `48 kHz` auscultation audio) contains 8 consecutive cardiac simulation clips (`Clip 1` through `Clip 8`). Each clip is preceded by a `0.7 s` silent title card followed by `4.8 s` showing an anatomical heart-contraction display (with no surface ECG waveform shown), accompanied by clinical auscultation heart sounds:

- `clip_1`: `0.7s – 5.5s`
- `clip_2`: `6.2s – 11.0s`
- `clip_3`: `11.7s – 16.5s`
- `clip_4`: `17.2s – 22.0s`
- `clip_5`: `22.7s – 27.5s`
- `clip_6`: `28.2s – 33.0s`
- `clip_7`: `33.7s – 38.5s`
- `clip_8`: `39.2s – 44.0s`

- Input video (with audio): `/workspace/input.mp4`

## Requirements

Each clip exhibits a distinct cardiac rhythm from the following 8 classes (each class appears **exactly once** across the 8 clips):
- `normal_sinus_rhythm`
- `atrial_fibrillation`
- `sinus_bradycardia`
- `first_degree_av_block`
- `mobitz_type_1`
- `mobitz_type_2`
- `complete_heart_block`
- `premature_ventricular_contraction`

In addition, while most clips preserve normal physiological synchronization between the visual atrial/ventricular mechanical contractions and the acoustic S1/S2 heart sounds (`aligned`), a subset of clips have had their heart-sound audio artificially shifted to violate physiological timing:
- `aligned`: heart sounds are physiologically synchronized with the visual ventricular contraction.
- `early`: heart sounds occur artificially early relative to visual ventricular systole.
- `late`: heart sounds occur artificially late relative to visual ventricular systole.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with this exact schema:

```json
{
  "clips": {
    "clip_1": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_2": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_3": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_4": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_5": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_6": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_7": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"},
    "clip_8": {"rhythm": "<class>", "audio_sync": "<aligned|early|late>"}
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
