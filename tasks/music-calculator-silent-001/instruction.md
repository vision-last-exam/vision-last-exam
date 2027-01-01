Watch the silent video at `/workspace/input.mp4`.

A performer plays a song on a setup of five horizontally arranged musical desktop calculators. All audio tracks, top banners, and bottom lyric captions have been removed.

Identify what song is being performed from the visual sequence and timing of the button presses in `/workspace/input.mp4`. Work only with the supplied silent video, using your prior musical knowledge if needed; do not use the internet or search for the source recording.

Write a UTF-8 JSON object to `/workspace/answer.json` with exactly one key, `"title"`. Replace the placeholder below with one song title:

```json
{
  "title": "<one song title>"
}
```

Scoring rules:
- Score is `1` if `"title"` matches the reference song title or an accepted equivalent (including the title of the original composition, transliteration, or a recognized English title), and `0` otherwise.
- Comparison uses Unicode NFKC and case-folding; whitespace and the following punctuation are ignored: `."':!?()[]{}“”‘’《》〈〉「」『』【】。·•‐‑–—-_~～/\`.
- The file must be a nonempty UTF-8 JSON object of at most 65,536 bytes with exactly the key `"title"`, appearing once. Its value must be a nonempty string of at most 256 Unicode characters. Duplicate or extra keys, malformed JSON, non-string values, missing files, and invalid UTF-8 score `0`.
- Submit one composition only. An artist/performer name alone or multiple unrelated guesses score `0`; a recognized bilingual title of the same composition may be accepted.
