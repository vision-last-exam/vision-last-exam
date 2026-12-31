## Task

Each blind clip contains **exactly one** uppercase English letter (`A`–`Z`) keyed cleanly in isolation. Decode the exact letter sent in each blind clip purely from the subtle finger and paddle deflections.

## Inputs

You are given **14 silent, fixed-camera close-up video clips** (`960×540`, `30000/1001 fps`, 38 decoded frames per clip, about `1.268 s` of video each, audio removed) showing an amateur radio operator's right hand sending single **International Morse Code** characters on a dual-lever **Iambic Mode B** electronic keyer paddle (~16 WPM; nominal `dit` ≈ 70 ms, `dah` ≈ 190 ms):

- **2 labeled calibration references** in `/workspace/`:
  - `/workspace/ref_S.mp4` — sends the letter **`S`** (`...`, three consecutive `dit`s via the thumb-side paddle).
  - `/workspace/ref_O.mp4` — sends the letter **`O`** (`---`, three consecutive `dah`s via the index-finger paddle).
- **12 blind test clips** in `/workspace/`:
  - `/workspace/clip_01.mp4` through `/workspace/clip_12.mp4`

## Requirements

**Keying Mechanics (Iambic Mode B):**

In **Iambic Mode B** squeeze keying:
1. Pressing only the `dit` paddle generates repeating `dit`s; pressing only the `dah` paddle generates repeating `dah`s.
2. **Squeezing both paddles simultaneously** causes the electronic keyer to automatically alternate elements (`dit-dah-dit-dah...` or `dah-dit-dah-dit...`, starting with whichever paddle made contact first).
3. In the timing model for this task, releasing both paddles together while an element is sounding completes that element and appends **one opposite element**, provided neither paddle is pressed again. For a continuous squeeze starting with a `dah`, releasing during the **second** sounding element (`-.` so far) gives `-.-` (**K**). Releasing during the **third** sounding element (`-.-` so far) gives `-.-.` (**C**). Count sounding elements from one. These examples do not describe releases in the gaps between elements.

- Every key `clip_01` through `clip_12` must be present and map to a single uppercase ASCII letter (`A`–`Z`).

## Output Format

Write a JSON file to `/workspace/answer.json` with the following exact schema:

```json
{
  "clips": {
    "clip_01": "A",
    "clip_02": "B",
    "clip_03": "C",
    "clip_04": "D",
    "clip_05": "E",
    "clip_06": "F",
    "clip_07": "G",
    "clip_08": "H",
    "clip_09": "I",
    "clip_10": "J",
    "clip_11": "K",
    "clip_12": "L"
  }
}
```

## Scoring

- Binary pass/fail (`1` or `0`): reward is `1` if and only if **all 12 out of 12** blind clips exactly match the audio-verified ground-truth Morse character.
