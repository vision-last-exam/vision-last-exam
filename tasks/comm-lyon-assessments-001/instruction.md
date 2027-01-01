Restore the property index for a Middle French assessment register from Lyon, 1388. The four scans show excerpts from the manuscript. For each lookup below, recover the specified words and reconcile them with the principal assessment in francs written to the RIGHT of the description. Distinguish that assessment from the annual rents, debts, areas and other quantities in the body text, from marginal duplicates on the left, and from totals below the accounts.

A record is [text, canceled, standing]. The last two fields are nonnegative integers. If the right-hand assessment was crossed out, report that amount as canceled, otherwise use 0. For standing give the surviving amount, including a replacement when present. If the whole item and assessment are canceled without replacement, use 0 for standing. Corrections in the body alone do not cancel the assessment. A brace can apply one amount to more than one line.

Read the Roman numerals using ordinary values, including ix for nine and xl for forty, and allow repeated unit strokes as in iiii for four. A raised xx multiplies the preceding count by twenty and a raised c by one hundred. Add any following ordinary numeral. Ignore the abbreviation for francs. Use each written assessment as it stands even if a page total seems inconsistent.

Use the manuscript spellings for names and places. Join split words across lines. Do not translate or modernize. Use only unaccented Latin letters, spaces, apostrophes and hyphens. Ignore letter case, apostrophes and hyphens. Separate words with spaces. Leading, trailing and repeated spaces are ignored, but word boundaries matter. Every letter must match the archival transcription, including the distinctions between u and v and between i, j and y. No spelling errors are allowed. Text requested after a word excludes that word unless the clue says to include it. Quoted locator spellings in the clues are approximate.

A.jpg
1. Opening name. Take the two words after the given name.
2. Vineyard with a debt of wine. Take the last two words on the line with the vineyard.
3. Canceled inheritance. Take its final two words.
4. Vineyard of ten units. Take the two-word place phrase starting with en.
5. Last piece of land, five units. Take the place including la but omit the preceding en.

B.jpg
1. Copy the opening two words naming the taxpayer.
2. The vineyard where the property type was changed. Take the final two words of the line with the correction.
3. Corner house. Copy the two words immediately after Rue.
4. House behind the saint's church. Copy the two words naming the tenant after loyet a.
5. House on the same street. Copy the last three words of the line naming the tenant.
6. House opposite a fountain. Start with the noun for fountain and copy three words.
7. Vineyard in two locations. Copy just the replacement place name following the deleted name.
8. Last land entry. Copy the two words following the initial Item abbreviation.

C.jpg
1. First vineyard. Take the two words after the abbreviation for located, up to the slash.
2. House with market stalls. Take the two words of the tenant name that breaks across two lines, omitting the preposition.
3. House on Rue longe. Take the final word in the line above the street.
4. House with three francs and three smaller coins in its pension. Take the two words following mayson.
5. Mill. Take the two words after the Item abbreviation.

D.jpg
1. Opening half house. Take the place name at the start of the second written line.
2. Three little houses. Take the street including Rue.
3. Half house on a corner. Copy three words naming the resident, including the name split across the line break.
4. House rented for eight francs. Take the three words immediately after Ruete.
5. Adjoining house. Take the tenant name in three words before the annual amount.
6. Square house facing a saint's church. Take the final two words on the first line.
7. House rented for two francs. Copy the two words following fil.
8. House and yard with no numerical rent in the text. Take the final word.
9. Yard with a pension. Copy the word for yard and the immediately following word.
10. First house in the final run of four referring to the same man. Take his full three-word name after mayson.
11. The next of these houses. Copy the two-word tenant name that breaks across the line, after tient.
12. Last house. Take the place name starting the line that mentions the resident.

Write /workspace/answer.json as an object with exactly the keys "A", "B", "C", "D". The respective values are lists of 5, 8, 5 and 12 records in the stated order. Each record must contain exactly the three fields [text, canceled, standing]. All 30 records must match exactly in all three fields after the stated text normalization. One incorrect record fails the task.

Submit a single UTF-8 JSON file (at most 1 MiB) with unique object keys and finite numbers. Use exactly the stated schema. Object key order and whitespace do not matter.
