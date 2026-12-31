## Task

Transcribe the three designated **main-text passages**. Each passage consists of three consecutive vertical columns in a page. The file `/workspace/spans.json` identifies them by page filename and three bounding rectangles `[x,y,width,height]` in native image pixels. The columns are already listed in their correct reading order (right to left); read each from top to bottom and concatenate them. You may view the entire pages for context and crop or magnify the listed regions. Do not include adjoining columns or small ruby glosses.

## Inputs

An archive is preparing machine-readable transcriptions of three premodern Japanese book pages. The scans in `/workspace/pages/` show original historical kuzushiji (cursive characters), including ligatures, hentaigana, old handwritten or woodblock glyph forms, and small pronunciation annotations (ruby).

## Requirements

Provide diplomatic transcriptions, not modern Japanese paraphrases, translations, or romanizations. Preserve the original historical orthography and character sequence, but use the corresponding standard modern kana codepoints for hentaigana glyph forms and ordinary modern equivalents of old kanji forms where appropriate. Iteration marks may be written as either the original marks or their expanded characters. Whitespace, editorial punctuation and a decorative circle at the beginning of a section are disregarded in scoring.

## Output Format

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

Include exactly the three passage IDs shown above, each once, with a string of at most 4096 Unicode code points. Use exactly one top-level key, `transcriptions`. All three passages must match the archive text exactly after normalization. A single remaining insertion, deletion or substitution in any passage earns 0. Character error rate is reported for diagnosis only.

## Scoring

Scoring applies Unicode NFKC, ignores whitespace, Unicode punctuation and the decorative circles ○ and ◯, and maps unambiguous hentaigana to their modern hiragana. The old forms 壹錢帶體舊國會學發變澤處廣氣畫樂藝實讀來兩 map respectively to 壱銭帯体旧国会学発変沢処広気画楽芸実読来両. The marks 々 and ゝ repeat the preceding character. The mark ゞ repeats it with voicing when a single voiced character exists. The result is normalized to NFC. Preserve distinctions such as ゐ versus い and ゑ versus え.
