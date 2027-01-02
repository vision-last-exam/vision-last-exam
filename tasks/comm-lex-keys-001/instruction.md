A diplomatic index of a medieval legal manuscript is being built from the red Roman numerals in its table of contents. The archive can use a numeral alone for a cross-reference only when the label uniquely identifies an entry. Recover the complete exception list of labels that require an additional locator. Each repeated key belongs on the list once, regardless of how many entries it indexes.

Use all four scans page1.jpg through page4.jpg in /workspace. The contents run down the left column and then down the right. They end on the fourth page before the main text begins. Count the red numeral beside each numbered entry once, including entries with a repeated caption. Do not count rubric headings, page numbers, the adjoining leaf, or numbers inside sentences.

Read the labels as they stand, including displaced or raised strokes belonging to the label. Ignore punctuation and case. Use I for a unit stroke. Do not repair jumps in the sequence, expand a numeral to an expected value, or merge different spellings of the same value.

Write /workspace/answer.json as a UTF-8 JSON object of at most 65536 bytes with the single key "keys". Use a list of distinct uppercase Roman numeral strings built from I, V, X, L and C. Include exactly the labels used by more than one entry in the archival reading. Order does not matter. Duplicate keys, extra keys or invalid submissions score zero.
