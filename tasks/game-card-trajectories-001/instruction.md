The eight silent recordings `/workspace/A.mp4` through `/workspace/H.mp4`
each show four distinct playing cards. They are displayed, turned face
down and shuffled on a table. No card enters or leaves. Each recording
ends before the reveal.

Restore the chronology and identify the final row in each recording.
Count frames from zero in presentation order. Only the following inclusive
intervals are out of order.

- A through E have 16 blocks in frames 417 through 560.
- F through H have 24 blocks in frames 345 through 560.

Each block contains nine consecutive frames from the same take. The blocks
were permuted, individually played forward or backward, and independently
cropped to the displayed size. Each crop stays fixed within its block.
All original frames of the interval occur exactly once. The preceding
and following footage is in chronological order.

Write `/workspace/answer.json` as a regular UTF-8 JSON file of at most
65536 bytes. Use a single object with exactly the uppercase keys A through
H. Each value is an object with exactly these two keys. No duplicate keys
are allowed.

- `order` is an array of JSON integers. Number the blocks from 1 within
  the interval in the supplied file. List their numbers in original
  chronological order, negating a number if that block must be played
  backward to restore the recording. Use each absolute number exactly once.
- `cards` is an array of four distinct strings giving the cards at frame
  569 from the viewer's left to right by card center. Each string is
  the uppercase rank (A, 2 through 10, J, Q or K) immediately followed by
  the uppercase suit (C for clubs, D for diamonds, H for hearts or S for
  spades).

Every signed block number and every card must match for reward 1.
Otherwise the reward is 0.
