An archive is preparing machine-readable transcriptions of three premodern Japanese book pages. The scans in `/workspace/pages/` show original historical kuzushiji (cursive characters), including ligatures, hentaigana, old handwritten or woodblock glyph forms, and small pronunciation annotations (ruby).

Transcribe the three designated **main-text passages**. Each passage consists of three consecutive vertical columns in a page. The file `/workspace/spans.json` identifies them by page filename and three bounding rectangles `[x,y,width,height]` in native image pixels. The columns are already listed in their correct reading order (right to left); read each from top to bottom and concatenate them. You may view the entire pages for context and crop or magnify the listed regions. Do not include adjoining columns or small ruby glosses.

Provide diplomatic transcriptions, not modern Japanese paraphrases, translations, or romanizations. Preserve the original historical orthography and character sequence, but use the corresponding standard modern kana codepoints for hentaigana glyph forms and ordinary modern equivalents of old kanji forms where appropriate. Iteration marks may be written as either the original marks or their expanded characters. Whitespace, editorial punctuation and a decorative circle at the beginning of a section are disregarded in scoring.

Write one JSON object to `/workspace/answer.json`:

```json
{
  "transcriptions": {
    "passage_01": "<Japanese transcription>",
    "passage_02": "<Japanese transcription>",
    "passage_03": "<Japanese transcription>"
  }
}
```

The archival acceptance criterion is at most 5% character error rate overall and at most 10% on **each** passage, with error measured by minimum single-character insertions, deletions, and substitutions divided by reference character count after normalizing the equivalent character forms described above. Thresholds are inclusive.
