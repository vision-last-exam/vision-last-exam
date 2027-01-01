A clerk listed the people present at successive early modern meetings of the council of Bozen. The names often recur in the same order even when many others are absent. An archivist wants an index of **departures from the prevailing order**.

Read the 42 handwritten rolls `R01.webp` through `R42.webp`. A grey join separates successive parts of one roll across a page turn. Read down each list, across line and page breaks, from the mayor and council formula through *Rat gehalten* or its spelling variants. Do not include adjacent business. Use these 23 name entries and ignore others.

| Code | Index entry | Code | Index entry |
|---|---|---|---|
| A | Achtmarckht | M | Locheman |
| B | Azwannger | N | Lun |
| C | Feichtner | O | Pennzinger |
| D | Grebmer | P | Rottenbuecher |
| E | Haim | Q | Hans Schgrafer |
| F | Hehl | R | Jeronimus Schgrafer |
| G | Horwarter | S | Marx Schgrafer |
| H | Ingram | T | Cristoff Waffner |
| I | Kaltenhauser | U | David Waffner |
| J | Kazmair | V | Waldner |
| K | Kueen | W | Zalinger |
| L | Kuepach |  |  |

Read surnames, including short forms, with normal variation in spelling and grammatical endings. Require the specified given name for Q through U. A title without its surname does not count. Wald in a personal name counts for Waldner, but *Gerichtsanwald* is an office. Examples of variants include Khueen, Kiepach, Rotenpuecher, Lacheman, Kazmayr, Schgraf, Dauiden and Jeronimuesen. Use the last legible written mention of each entry in a roll if it occurs more than once. This is about written order, without inferring a seating plan.

For each unordered pair of index entries, use only rolls naming both. Count one observation per such roll, regardless of intervening people. Report every pair seen in **both** orders with a strict majority for one order. For each report give

* the two codes in the majority order,
* how many rolls have them in that order,
* the numbers of all rolls with the reverse order.

Write `/workspace/answer.json` as an object with the single key `changes`. Its value must be an array of records of the form `["X","Y",6,[3,14]]` (illustrative codes only). Use integers, no duplicate records or roll numbers. Report the complete index exactly. Order of records and order within each roll-number list do not matter.
