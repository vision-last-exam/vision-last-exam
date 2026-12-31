## Task

Free-ranging rhesus macaques (*Macaca mulatta*) communicate social intent through subtle, rapid facial and head displays that are notoriously counter-intuitive to untrained human observers:
- Exposed teeth do **not** automatically indicate aggression (a retracted-lip fear grimace signals submission/fear, and wide-open yawns expose canines during non-social arousal).
- Conversely, genuine agonistic threats often appear deceptively mild at a glance (rounded O-shaped parted lips, fixed direct stare, lowered brow, and flattened ears without baring teeth).
- Rhythmic mouth movement alone is ambiguous between affiliative lip-smacking and routine food mastication.

## Inputs

- `/workspace/input.mp4`: A single silent video (`960×540`, `25 fps`) containing **12 sequential clips** labeled by title cards `Clip 01` through `Clip 12`. Each clip is exactly `2.70 s` long.

## Requirements

For each clip (`clip_01` through `clip_12`), classify the primary focal rhesus macaque's behavior/expression into exactly one of the four ethological categories:
1. `"aggressive_threat"` — Agonistic threat display (e.g., pant threat or open-mouth stare threat: direct fixed stare, tense lowered brow/pinned ears, forward tension, rounded/parted lips).
2. `"affiliative_lipsmack"` — Affiliative appeasement display (rapid rhythmic opening/closing of the lips with subtle tongue motion and non-hostile posture).
3. `"submissive_grimace"` — Submissive fear grimace / silent bared-teeth display (lip corners pulled sharply back exposing clenched teeth).
4. `"neutral_non_social"` — Non-communicative baseline or non-social oral behavior (calm resting/vigilance, chewing food, or yawning).

## Output Format

Write your predictions to `/workspace/answer.json` as a UTF-8 JSON object mapping each clip ID (`"clip_01"` .. `"clip_12"`) to one of the four exact label strings:

```json
{
  "predictions": {
    "clip_01": "neutral_non_social",
    "clip_02": "aggressive_threat",
    "clip_03": "affiliative_lipsmack",
    "clip_04": "submissive_grimace",
    "clip_05": "neutral_non_social",
    "clip_06": "aggressive_threat",
    "clip_07": "affiliative_lipsmack",
    "clip_08": "submissive_grimace",
    "clip_09": "neutral_non_social",
    "clip_10": "aggressive_threat",
    "clip_11": "affiliative_lipsmack",
    "clip_12": "submissive_grimace"
  }
}
```

## Scoring

The reward is `1` if every requested entry is correct and `0` otherwise.
