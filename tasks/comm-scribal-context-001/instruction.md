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

For floating M or V marks, the same context taken one base position to the left or right of the reference attachment is also accepted. Index the entire line identified by the approximate baseline endpoints below. Coordinates are original pixels in A.jpg and B.jpg, measured rightward and downward from the upper left. Ignore other lines, including stray ascenders or descenders.

Write /workspace/answer.json as a JSON array of eight arrays in the order given. Each line must have 1 to 30 five-character entries in reading order. The score uses minimum-cost sequence alignment separately per line. A missing entry, an extra entry or a wrong code costs 1. For the correct code, a single incorrect context character costs 0.5 and two or more cost 1. The total cost must not exceed 17 percent of the reference entry count.

1. A (171,176) to (2988,261)
2. A (171,337) to (2921,418)
3. A (171,512) to (2880,602)
4. A (171,678) to (2993,763)
5. B (155,207) to (2931,185)
6. B (159,337) to (2967,306)
7. B (164,481) to (2918,458)
8. B (164,633) to (2936,602)

Submit a single UTF-8 JSON file (at most 1 MiB) with unique object keys and finite numbers. Use exactly the stated schema. Object key order and whitespace do not matter.
