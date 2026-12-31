# Which drops made the first four in a row?

Watch the players' hands and the top of the rack in `/workspace/rail.mp4`. This silent video shows a complete game. Most of the rack is outside the frame.

The upright rack starts empty. It has seven columns, each six cells high. Each disc falls straight to the lowest empty cell in its column. The players take turns, each playing one colour. Number successful drops from 1 across both players. A disc moved over a slot and pulled back without being dropped does not count.

Play ends on the first drop that forms a line of four discs of the same colour horizontally, vertically or diagonally. **Which drop numbers belong to the winning line?** If multiple lines of four form on that turn, include all the discs in those lines, each just once.

Write `/workspace/answer.json` as a JSON object with exactly one key, `moves`. Its value must be an array of distinct integers from 1 to 42. The exact set in any order earns 1. Anything else, including duplicate keys, earns 0.
