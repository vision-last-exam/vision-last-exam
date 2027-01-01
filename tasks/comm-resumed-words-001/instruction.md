A copyist in a fifteenth-century German manuscript sometimes began a word too early, struck it out, inserted other material, and then wrote the same word again. Make a register of this **visible pattern** in the whole run of 22 pages. You need not decide what the copyist was thinking.

Use the following editorial rule.

* In the original running text, look for a **single, fully struck-out word of at least two letters**. A stroke cancelling several successive words together, an incomplete cancellation within a word, or a lone pen start does not qualify.
* On the same handwritten line, find the first later **uncancelled** occurrence of that whole word. At least one complete, uncancelled word must intervene. All intervening words must be uncancelled. Count those words. A point of punctuation does not end the line and does not count as a word. A group of words plainly written on another line does not count even if close to the stroke.
* Read the spelling on the page. Ignore case, the distinction between long and round s, and marks above the base letters. Do not expand abbreviations or modernize vocabulary. Ignore foliation, marginal additions and the strokes pointing to them. Read across an insertion sign on the main line without counting any word written in a margin.

Write `/workspace/answer.json` with one key `returns`. Its value is a list with one entry per qualifying restart. Each entry is `[page, word, gap]`, with the integer page number from the **file name** (1–22), the repeated word as a string, and the integer number of words strictly between its two occurrences. In the returned word either i/j and u/v letter form is accepted. Give all and only the qualifying entries, in any order.
