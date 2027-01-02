### Reading the signs

The missing index is a reconstruction exercise. The archive itself still has the original transcription. Compare the first four lines in a.png. In line 2 the two instances of ܫܪ̈ܒܬܐ frame ܡ̣ܢ. In lines 3 and 4 the plural form at the right changes but the same S–D–S pattern recurs. On line 17 the three points in ܡ̣ܢ, ܥܒ̣ܕ and ܕܦܩ̣ܕ are below. The short isolated cue ܕܡܪܝܐ.ܘܕܒܪܗ̇ occurs again at the head of b.png. Counting the cue twice adds one spurious U. The opening line in b.png includes another U on ܚܟܡܗ̇. Compare those two final he forms with the one on the following line. These examples illustrate the local distinctions and reading order.

### Two extraction paths

Use the original page.zip from DOI 10.5281/zenodo.14714089. Run `python verify_serto.py page.zip` to print the line-level check, with vertical centres, symbols and corresponding words. This recomputation selects long lines by position, sorts them geometrically, and matches the decimal code points 775, 776 and 803. It does not read the packaged answer. The builder instead uses the archive's line order, explicit body intervals and a check of the repeated cue. The two extractions agree, with no changes to any manuscript reading. They share a human-corrected edition and cannot test for mistakes made by its editors.

| Main text | Lines | S | U | D | Stream |
| --- | ---: | ---: | ---: | ---: | --- |
| a | 17 | 8 | 7 | 13 | USDSSDSSDSSDDUUUDUUDDDSUDDDD |
| b | 18 | 6 | 6 | 10 | UUUSDSDDUSSSDSDDDDUUDD |

The blind answer was `UUDUSSSSSSSDUDUUDUUDDUUDSUDUDDUUUUDUSDSUSDDUSSSUDSDSDDUUDDDUDUDD`. Pass this as the optional second argument to the script to reproduce the edit distance of 21. No alignment is used by the scorer. A bare stream has no coordinates, so the mismatch does not identify specific glyphs missed by the solver.
