Audit a historical collection of three-move chess compositions. The five plate images in /workspace show 20 diagrams in mixed order. Match their Roman numerals to the Arabic entry numbers in the three key images. Only diagrams on the plates are in scope. For each, recover the published first move and measure how many choices the continuation actually permits, including lines the book does not show.

Read each board with White at the bottom, a1 at bottom left, h8 at top right. White moves first. Use orthodox chess with no initial castling rights and no initial en passant square. Count all legal moves, including every promotion choice separately. Ignore claims, repetition and move clocks.

In the corresponding key entry read **only the first White move**, immediately following the small move number 1. The first letter names the moving piece, with K for king, Q for queen, R for rook, B for bishop and S for knight. The remaining letters specify the destination file from White's perspective. QR, QS, QB, Q, K, KB, KS, KR correspond respectively to files a through h. A lone B as the file means c or f, and a lone S means b or g. The final digit is the destination rank. All selected first moves are noncaptures. A plus sign denotes check. For each selected diagram exactly one legal move fits this notation. Each published key is also guaranteed to force mate in at most three White moves including the key.

After playing that key move, consider every legal Black reply. For each such reply consider every legal White second move. Call the resulting ordered pair of moves a branch. Different Black replies always produce separate branches even if White plays the same move. A branch **forces mate within the limit** if White's second move checkmates immediately, or if Black then has at least one legal move and after every such Black move White has at least one immediate checkmate. A stalemate does not win. Count a winning branch once regardless of the number of possible final mates.

Write /workspace/answer.json as an object with one entry per supplied diagram. Use its decimal problem number as a string key without leading zeros. Each value must be a seven-element array in this order.

1. The published White key move as a lowercase source square followed by destination square, such as "a1a3".
2. Number of legal Black replies to that key move.
3. Total number of branches.
4. Branches in which White's second move gives check, including checkmate.
5. Branches in which White's second move checkmates immediately.
6. Branches that force mate within the limit, including immediate checkmates.
7. Number of Black replies to the key move for which at least two distinct White second moves force mate within the limit.

All counts must be nonnegative integers. The entire result must match exactly. The Python chess library is available.
