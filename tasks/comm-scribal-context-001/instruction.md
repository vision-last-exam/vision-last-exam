Restore the abbreviation concordance of two medieval Latin manuscript excerpts. For every abbreviation sign in each requested line, recover the sign type and its local written context. A concordance entry is five ASCII characters long, two base letters before the sign, a single uppercase code for the sign, then two base letters after it.

Read the underlying letters in lowercase, joining across words and punctuation within a line. Keep the base letter of a struck or hooked letter. Treat long s as s, i and j as i, u and v as u. Resolve ordinary ligatures to their component letters. Exclude spaces, punctuation, all abbreviation marks, superscripts and standalone shorthand from the base letters. Never expand an abbreviation or modernize spelling. The visible writing, including odd spellings, controls.

Insert a sign immediately after its host base letter, or where it occurs between letters for an independent sign. Ignore all other signs when taking the two base letters to either side. Use underscores to pad missing letters only at the line boundaries. For instance a hypothetical line 'aꝑte ⁊ ro' has base letters 'aptero'. Its entries in order are "apSte" and "teEro". An independent con sign at the start before 'ab' would give "__Cab". When a marked base also has a superscript, record the stroke first, then the superscript. Record two struck letters even if the pen stroke is shared.

Sign codes
- S — abbreviation stroke or attached hook on p, q, l or s (ꝑ, ꝙ, ł or ẜ). Count a q with the attached sweeping right loop. Exclude normal descenders, ascenders and ordinary long s.
- M — horizontal abbreviation bar or r-like raised curl. Count one for a continuous abbreviation mark spanning several letters. Exclude ordinary i ticks and decoration.
- V — superscript vowel. A raised a can look like two small strokes or a little wave, distinct from a plain overbar.
- E — Tironian et, an independent 7-shaped sign ⁊.
- C — independent 9-shaped con sign ꝯ on the writing line.
- U — raised 9-shaped us sign ꝰ at a word end.
- D — baseline or descending 3-shaped abbreviation tail, for example after b or s.
- R — 2-like rum ending ꝵ with a long stroke across its tail.

Use the following attachment offsets for all signs, including floating marks. Each number is the count of normalized base letters before one sign in that line. Count a struck base itself before its sign. Independent signs add no base letter. Read marks with equal offsets in written order, stroke before superscript. The numbers locate context windows only. Infer the sign types and letters from the images. For example, offset 2 in the hypothetical base string "abcd" places a sign between "ab" and "cd".

Line 1   3 4 7 10 15 15 22 22 23 33 41 45 46 46
Line 2   4 12 15 25 28 30 36 40 40 42 42 47
Line 3   7 8 8 9 10 10 28 34 37
Line 4   1 15 30 35 39 42
Line 5   2 3 5 8 14 17 26 32 34 37 38 40 40 44 46
Line 6   1 9 14 17 21 34 36 42 47 51
Line 7   5 27 27 35 36 46 52 54 55
Line 8   6 18 30 30 38 42

Index the entire line identified by the approximate baseline endpoints below. Coordinates are original pixels in A.jpg and B.jpg, measured rightward and downward from the upper left. Ignore other lines, including stray ascenders or descenders.

Write /workspace/answer.json as a JSON array of eight arrays in the order given. Give one five-character entry per offset in the stated order, with no extra or missing entries. All 81 sign types and their four context letters must match exactly in reading order.

1. A (171,176) to (2988,261)
2. A (171,337) to (2921,418)
3. A (171,512) to (2880,602)
4. A (171,678) to (2993,763)
5. B (155,207) to (2931,185)
6. B (159,337) to (2967,306)
7. B (164,481) to (2918,458)
8. B (164,633) to (2936,602)

Submit a single UTF-8 JSON file (at most 1 MiB) with unique object keys and finite numbers. Use exactly the stated schema. Object key order and whitespace do not matter.
