## Task

All audio has been removed. Using only the visual finger and mechanical contact-arm motion, decode the complete transmitted CW message into uppercase ASCII text (separating words with single spaces; represent the ITU `.-.-.` prosign as `+` or `<AR>`).

## Inputs

The silent close-up video `/workspace/input.mp4` (`1440x900`, `18.0 s`) shows a right-handed amateur radio operator sending an International Morse Code (CW) message on a physical dual-lever iambic paddle (standard right-handed polarity: thumb lever = `dit`, index-finger lever = `dah`).

- Input video: `/workspace/input.mp4`

## Requirements

Use uppercase ASCII text and separate words with single spaces.

## Output Format

- Output file: `/workspace/answer.json`

Write a JSON object to `/workspace/answer.json` with the following exact schema:

```json
{
  "text": "<decoded CW message>"
}
```

## Scoring

The verifier assigns a binary reward of `0` or `1`.
