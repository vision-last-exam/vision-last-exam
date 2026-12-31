# Recover three shredded records

The 28 color scans in `/workspace/images/` show cross-cut pieces of handwritten documents on a magenta backing. Each directory is a separate case. Pieces from the same document can be on different scans within a case. The order of the scans and the positions of pieces on the backing do not give their order on the original pages. Use the scans offline.

1. **A — Collaborators** — `a/01.webp` through `a/07.webp`. What names or initials identify the collaborators who annotated the document? Include every collaborator exactly once. Keep a single surname initial with its given name, separated by a space. The final period in a name such as `Alex R.` is optional. For initials alone, omit all periods and spaces.
2. **B — Handwritten note** — `b/01.webp`. Transcribe three items visible on the note. Give the opening salutation (the word addressing the recipient, without punctuation), the four-digit year in the body as a string, and the director’s surname exactly as written, without trailing punctuation. No film identification is required.
3. **C — Messages** — `c/01.webp` through `c/20.webp`. The records contain three transmissions. Translate each separately into text. Preserve the recorded boundaries, including incomplete words and punctuation. Return three strings in any order. Do not join, rotate or complete them. Use a double quote for a quotation mark and escape it as `\"` in JSON. Do not add spaces between individual letters.

## Submission

Write one UTF-8 JSON object to `/workspace/answer.json` (maximum 16,384 bytes). Use exactly the keys shown at each level. The placeholders below stand for your answers. The length of the collaborators array is for illustration only.

```json
{
  "collaborators": ["<name or initials>", "<name or initials>"],
  "note": {
    "salutation": "<word>",
    "year": "<four digits>",
    "surname": "<surname>"
  },
  "fragments": ["<fragment>", "<fragment>", "<fragment>"]
}
```

Each leaf value must be a nonempty string. The grader ignores ASCII letter case, strips surrounding whitespace, collapses internal whitespace runs to one space and treats typographic double quotes as straight double quotes. Other punctuation and word boundaries matter. The two arrays are unordered and must contain no duplicates or extra guesses. Duplicate keys, additional fields, malformed JSON and missing answers are invalid.

All three questions must be correct for a reward of 1. Any other submission scores 0. Only the JSON file is graded.
