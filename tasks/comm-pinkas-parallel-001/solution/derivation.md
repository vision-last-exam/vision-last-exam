## The repeated wording

The sought parallel runs through a personal name, a patronymic, a surname and a communal title. In the two long versions the last abbreviation diverges. Shorter occurrences of the same name end before the office title or vary an abbreviation. In particular, page 20 line 44 has the shorter form. Matching just the surname, the introductory formula or the overall lengths does not determine the answer.

Inspect page 16 line 29 in the rectangle (532,1330)–(1158,1404) and page 20 line 27 at (555,1030)–(1126,1118). The maximal normalized string in reading order is

    יששכרבןלאאמהרמשהרמענדלשזלבכרךגבאיקהלי

The last letter of that string is the first letter of the final abbreviation. The next letters differ. The maximal length is 37. Both also share the first eleven complete normalized words. This is a textual observation, not a claim that two signatures must be by the same person.

## Establishing the maximum

The archive has 30 page XMLs and 1,013 line records. Three page XMLs have no line elements. Of the 1,013 records, 944 contain at least one Hebrew base letter. All 944 are eligible. The other records are blank or contain no letters in the specified alphabet. The original page arrangements are preserved. No glyph has been detached and assigned a synthetic neighbor. There are 427,318 eligible cross-page pairs.

The generator indexes all substrings by decreasing length from the line transcripts. The verifier grades just the resulting pair. As a separate check, authoring/confirm.py reconstructs line strings from word polygons sorted right to left, compares shared suffix prefixes, and repeats the ranking after folding final forms. Word and line readings agree fully on both winning lines and on 900 of 944 lines overall. They are two annotation layers of the same release, not two independent experts. Both complete searches find 37 versus 31 for the next distinct pair, even though some lower ranks change. Folding final forms retains the pair at 38 versus 31. No entries were removed for disagreement.

The solution script is a worked reference collation of decisive readings, not a claim that the other pages can be ignored during blind search. With `--show` it exports the reading strips for human inspection. The exhaustive maximum is reproducible with the original ZIP. The coordinate-only, normalized image and column-ink checks in authoring/audit.py rank many wrong pairs higher. They test shortcuts, not a bound on all recognition methods.

    python authoring/build.py RELEASE_FOLDER new_folder
    python authoring/confirm.py RELEASE_FOLDER
    python authoring/audit.py environment/assets
    python solution/infer.py environment/assets --show
