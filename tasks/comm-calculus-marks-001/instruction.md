Recover the single-tally cancellation register from this page of Leibniz's algebra, and fix the group caption that is inconsistent with the calculation. The edition must keep the written reading distinct from the correction.

In the two overlapping scans, `work.png` sets up two polynomial products. In `table.png` the coefficients are compared by powers, in bands of two rows. In each row there are one or two long braces across the top of groups of expanded terms. The tiny **signed captions above the braces** name the expressions expanded underneath. The common power of the series variable is suppressed. Repeated letters denote multiplication.

Leibniz draws loops around terms and marks them with short tally strokes, sometimes above a loop, sometimes below. For this register take every pair of opposite terms in the two rows of the same band for which **both** term enclosures have exactly one tally stroke. Include a signed term when the sign is immediately outside its loop. Do not count strokes of the letters, long cancellation lines, the outline itself, loops around just a numeral, or groups with multiple tallies. Use the active row, ignoring a struck-out earlier calculation. There is one faulty caption. Restore it using the products before expanding any shorthand. Leave the underlying term register as written.

Write `/workspace/answer.json` with the following five fields.

* `links` is a list of all such pairs, once each, in any order. Use a four-element list for each pair: the integer power (0 for the constant), the upper brace number, the lower brace number and the **signed monomial in the upper row**. Number braces within each row from left to right starting at 1. A row with a single group has brace number 1. The lower term is implied by cancellation.
* `power` and `row` locate the faulty caption. Use the integer power of the band, and 1 for upper or 2 for lower.
* `written` and `corrected` are the signed monomials in that caption before and after correction, omitting the common series power.

For all monomials use a string with a leading + or - and lower-case factors in any order. Repeat a letter for a repeated factor. Spell out Greek letters as `psi`, `omega` or `mu`. Spaces and multiplication stars are optional. The complete register and correction must agree.
