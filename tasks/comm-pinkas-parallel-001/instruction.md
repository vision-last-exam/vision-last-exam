Find the **longest contiguous sequence of identical Hebrew letters** occurring in a registered line on each of two different manuscript pages. Return the two line addresses. This is a search for a textual parallel, not an attribution of handwriting.

The register is in several hands. The WebP files retain the physical layouts. `lines.csv` lists every eligible line as `page,line,x0,y0,x1,y1`. Page numbers refer to the file names. The line field is the local catalog number, not necessarily a count down the sheet. The boxes are in image pixels from the upper left, with the far bounds excluded. They can overlap near ascenders or flourishes. Only the listed lines are eligible.

Read each line in Hebrew reading order. Retain just the base Hebrew letters א through ת (U+05D0 to U+05EA), including final forms as distinct letters. Ignore spaces, punctuation, abbreviation marks, numerals outside this alphabet and vowel points. Preserve the spelling and do not expand abbreviations. A match can start or stop inside a word. Never join two lines. The maximum is unique at the level of the pair of line addresses.

Write `/workspace/answer.json` as a JSON object with only the key `lines`. Its value must be two arrays, each containing the integer page number and then the integer line number. The order of the two arrays is immaterial. Both addresses must be correct.
