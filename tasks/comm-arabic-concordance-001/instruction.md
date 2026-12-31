Restore a damaged photographic register and its missing line references for a Maghrebi Arabic manuscript.

This is a conservation simulation. Two real handwritten pages represent the front and back of a virtual sheet. The texts differ. No historical pairing is assumed. Turn the sheet about its vertical axis to see the back upright. The paper shows some faint mirrored ink from its opposite face.

The sheet was divided into 16 rows and 16 columns of rectangular fragments without overlaps. Both faces of every fragment were photographed separately. Each photograph is a direct view, possibly upside down, with slight variations in camera alignment and exposure. The photographs are mixed in folio.jpg. It has 32 rows of 16 photographs each, with no gutters. Number them 1 through 512 from left to right within each row, top row first. The first photo is the upright front of the top-left fragment.

Reassemble the sheet and locate every occurrence of the search entries below in the recovered pages. Each page contains 35 main-text lines numbered 1 through 35 from the top, including partial lines. Ignore marginal notes and marks outside the main block. Read each line separately from right to left. Never join adjacent lines. Match the manuscript spelling, including unusual wording.

For the entry and the line, fold أ إ آ to ا, ؤ to و, ئ and ى to ي, and ة to ه. Keep standalone hamza ء. Ignore vowel marks, other combining marks, punctuation, spaces, digits and elongation strokes. A match means a contiguous substring after normalization, even inside a longer word or across word boundaries. Count each matching line only once per entry. Do not match by root or meaning.

Write /workspace/answer.json as one UTF-8 JSON object with exactly two keys.

- "register" is a 16 by 16 array of [front_photo_ID, back_photo_ID] pairs, one pair for each physical fragment. Both photos in a pair must belong to the same fragment. Report positions as seen from the upright FRONT, left to right within each row and top row first. Use every photo ID exactly once. Do not include rotation angles.
- "index" is an array in query order. For each entry give [front_lines, back_lines]. Each is a strictly increasing array of matching line numbers in the upright view of that page, empty if there are none.

All IDs and line numbers must be JSON integers. All photo placements must be correct. Across the entire index, at most two missing or extra (entry, face, line) associations in total are allowed. A reference on the wrong line costs two errors, one missing and one extra. This allowance applies only to line references, never to malformed output or incorrect photo IDs. No extra fields or repeated object keys. Limit 1 MiB.

Search entries

1. التناقض
2. بن عطية الوانشريسي
3. الفقهاء
4. عدول الصداق
5. احتمال
6. لا يتطرق إليها
7. رحمه الله
8. الطلاق
9. وفقني الله واياه
10. التوفيق
11. شهادة النساء
12. على البلوغ
13. البلوغ في
14. الى الحرة لا يجوز
15. البلوغ
16. البناء
17. الصداق
18. القاضي
19. المجيب
20. المدونه
21. المراه
22. النساء
23. النكاح
24. الوانشريسي
25. بالبينه
26. بالنكاح
27. بمحوله
28. بينهما
