Restore the line references in an Arabic concordance. A.jpg and B.jpg are two manuscript extracts written in a Maghrebi hand. For each search entry below, report ALL main-text lines on each extract where it occurs. The same expression can appear on several lines. Work from the writing and keep the manuscript spelling, even where you would expect a different wording.

Each image shows 35 main-text lines, numbered 1 to 35 from the top. Count a partial line as a line. Ignore marginal notes and marks outside the main block. Search each line separately from right to left, never joining adjacent lines. Count a matching line only once per entry.

For both query and line, ignore spaces, punctuation, vowel marks, other combining marks and elongation strokes. Fold أ إ آ to ا, ؤ to و, ئ and ى to ي, and ة to ه. Retain the standalone hamza ء. A match means a contiguous substring of the resulting letters, even inside a longer word or across spaces. Include all letters of the search entry. Do not match by meaning or root.

Write /workspace/answer.json as a JSON array of 14 items in the given order. Each item is [lines_in_A, lines_in_B]. Each of those two lists must contain strictly increasing integers from 1 to 35, or be empty if absent. For example, [[3,8],[7]] denotes a single entry occurring on lines 3 and 8 of A and line 7 of B. Across the whole index, each omitted line or extra line for an entry in either image costs one error. At most two errors are allowed.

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

Submit a single UTF-8 JSON file (at most 1 MiB) with unique object keys and finite numbers. Use exactly the stated schema. Object key order and whitespace do not matter.
