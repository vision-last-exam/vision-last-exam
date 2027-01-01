# The Midnight Club · The last train

The clock in the abandoned station reads 23:54. The last train leaves at midnight. Your ticket is in locker 07, behind eight seven-position wheels. Only one thing survived the closure of the station's games club, a picture of the founders' puzzle wall at `/workspace/club.jpg`.

Inside your coat you find the conductor's note.

> I split the combination among three founders. Each left one game on every shelf. Their brass nameplates travel with them. Trust the animal, not the column. I engraved a second, misleading word into the stripes.
>
> Restore what cannot stand. Turn the cage the right way round. Then let the hidden stones speak.

Follow the club rules below. The story clock is not a real time limit. There is only one question. **What eight digits open locker 07?**

### The founders

Each striped plate below a game hides a four-letter English animal. Match the three games for each founder using that animal. Each founder has one game per row. Sort the founders’ names alphabetically. Assign their digit strips weights 1, 2 and 3 in that order.

### I · The broken rule

Each straight stick is marked with the same letter at both ends. In this club's version of pick-up sticks, each stick occupies a single fixed height. At a crossing the uninterrupted stick is higher. One crossing in each game has been drawn the wrong way round. Reverse exactly one crossing to make the entire arrangement consistent with a strict height ordering. There is only one repair. Use the two letters of the repaired crossing. The upper stick AFTER repair gives the red address, the lower one the yellow address. A means 1, B means 2, through J meaning 10.

### II · The turn

The rack is a 4 × 4 × 4 game of four in a row without gravity. The four parallel rectangular grids are displaced diagonally between L (lower left) and U (upper right). Decide which one is in front from the overlaps. Number the grids 1 through 4 from nearest to farthest. Brass joints are empty. The loose balls outside the rack are spares.

Red and yellow each have exactly one winning move. Consider them independently from the position shown. Place one ball on an empty joint to make a straight line of four in any direction, including face and space diagonals. The depth of each winning move gives that colour's value.

### III · The reserve

Each game has its own double-six domino set. It contains every unordered pair from 0 to 6 exactly once, including doubles. The twelve small tiles below the divider are unused. The sixteen large tiles form one matching chain. Follow the arrows from the upper left and reverse direction each row. At each turn the last half in one row matches the first half in the next. A blank is zero.

Number the fifteen joins between successive tiles from 1 through 15 in that order. Two chips covering the two matching halves at a join conceal ONE value. Ten joins are concealed. At the red address the concealed value must equal the red depth from the same founder. Apply the yellow clue in the same way. Complete the chain. Cross out both addressed joins and all unmasked joins. Read the remaining eight hidden values in chain order.

### The lock

Align the three eight-digit strips. At each position add the first founder's digit, twice the second's and three times the third's, in alphabetical order of the animal names. Take the remainder after division by seven, with no carry. Write the resulting eight digits, preserving zeros, to `/workspace/answer.json` as a JSON object with exactly one key "code" and a string value. No intermediate answers are requested.

### Submission and scoring

Submit a regular UTF-8 JSON file without a byte order mark, at most 4,096 bytes. The only key must be exactly `"code"`. Its string value must consist of eight ASCII digits from 0 to 6. The score is 1 only for the exact combination in the correct order. Every other submission scores 0, including a missing file, a symbolic link, invalid JSON, duplicate or extra keys, nonstandard numeric constants, or any other schema violation. A count of matching positions is diagnostic only. There is no partial credit.
