# Recording and audit

Zhu et al., *Distributed Partial Information Puzzles Lego Task Dataset*, v1,
[Zenodo 18626419](https://zenodo.org/records/18626419), CC BY 4.0.
The scope is the first construction in Group 03, before the team moves to
a different puzzle. The researchers' transcript and records guided source
selection. The turn descriptions, physical placement sequence and later
disassembly were inspected before measurement. This is an annotated
reconstruction of one event. None of its hand-selected readings are claimed
to be automatic recognition or unseen tests.

## Reproduction

The public member is `videos/TB_DPIP_Group_03-master.mp4` in
[videos.zip](https://zenodo.org/records/18626419/files/videos.zip).
The upstream MD5 of the 13,902,883,649-byte archive is
`9ce79d072fc6e6faa123818d33b84825`. It was accessed by byte ranges,
without downloading or claiming verification of the whole archive.
To repeat with the complete member, run `sh export.sh ORIGINAL.mp4 OUTPUT`.
The source already contains the synchronized microphone. No external WAV
alignment, speech edits, time shifts or interior cuts. The native working
region is preserved at 1:1, excluding the people around the table. At one
edge there is a brief view of a digital wristwatch showing the time.
The 1920×1080 master is cropped to 232×210 at (744,650). The clip is
[38,162) s. All frame intervals in that excerpt are nominally 1/30 s.

For a smaller repeat, decompress only the beginning of that member and
retrieve the final MP4 index. The member header starts at archive byte 879.
Fetch 134217728 bytes there, skip the ZIP local header including filename
and extra fields, then decompress with raw DEFLATE. The first 134176765
uncompressed bytes have SHA256
`0de3f1027a1d1d856eb7003b3ecbe63a237f7f294d3a22ef21580ffcd5b41808`.
The final 1049790 bytes of the original 735461043-byte member are its
moov atom, SHA256
`d19775a4ccce4659924ceff68dc23f5127eccd80691a0cca847d6ded1cddd54c`.
These were recovered from the stored DEFLATE block at byte 6315 of archive
range 730943561 through 735138165 inclusive. For this range decode from
that block with the preceding 6315 bytes as the initial DEFLATE dictionary
and verify the moov digest. Write the prefix length minus 40 as a big-endian
uint32 at offset 40 of the local copy and append the moov. The intermediate
is incomplete after the selected interval. Its SHA256 is
`6bb897cb15fd41c6c143c7212848d19cef66204333b69c23460de3e886588025`.
FFmpeg 8.0.1 produced these assets.

| file | bytes | SHA256 |
| --- | ---: | --- |
| build.mp4 | 8797477 | bd0846027576a952cc57096faf3ab8ad041e6ce9daa5659a2f42c8dc639de31b |
| table.wav | 11904044 | 0087ec09e8710d727d224579e06fa8e31622c62adeaf2f573446a9652bdb60e0 |

Run `python record.py` with the following three Zenodo files in the current
directory. It verifies SHA256 on the consumed members and prints checkpoints.

| file | verified archive MD5 |
| --- | --- |
| speech.zip | f85870f8aec50f2d6b54a70200c5255b |
| action.zip | 76172965738a17de2e5efa0f37a02e1b |
| structure.zip | 647c366fc8a70953ef9a8cc7fd4f399c |

## What the public evidence determines

All times below refer to the **excerpt** unless marked original.
The first director uses green/red/green at 3–7 s. The hand loads that
base, then the discussion of shades and the removal at 34–39 s lead to
a replacement. By 50 s the row is green/red/yellow in camera order.
At 58–62 s director two says yellow/green/yellow. The builder moves the
wall intact and extends from its yellow corner with the long red brick
around 70.7–71.4 s. The two square orange blocks arrive separately at
76.2 and 78–79 s. A yellow and a red finish the other end.
At 85–87 s director three says yellow/red/yellow. The plate turns during
the handover. The first wall now heads away from the camera on the left.
The second wall now faces the camera. The third extends away on the right.
The checking rule fixes the shared corner even if a gesture is uncertain.

Read the front stacks bottom up at 89.7 s and again at 122 s. The left
one is yellow/green/yellow, the middle red/orange/orange, the right
red/yellow/red. In particular the first and second instructions disagree
at the front left base and the final build matches only the second.
The outer third call reverses every colour on the right. The right base
also occupies the middle base position. Its length follows from one
continuous placement, the “long” exchange, and its exposed front edge.
The bottom and top left yellows are separated by a single green. At 50 s
all three stand in a one-square-wide end column before the return wall
exists. No invisible extension underneath a later wall is needed.

At 116 s the front top orange square is already on the structure and the
next two roof squares behind it are open. A yellow block is pressed down
in the gap and a separate orange cap fitted behind that original square
at 118.7–120.6 s. The two original orange placements are visible in the
film. There is no replacement of the front one. A two-cell orange cap
extending from the front to the centre would have to displace it. At
x=67, y=72 the median hue of a 5×5 patch moves from 40 to 10 between
116 and 122 s. At y=108 it stays orange (13 to 12). These are OpenCV
hues in half degrees.

## Independent checks and closure

The transcript gives onset times 41.08, 96.46 and 122.88 s in the original.
The action and structure records independently published by the dataset
authors give the first base as gs2, rs2, ys1 after correction. At their
(9,8) are ys1, gs3, ys2. The brick rl1 is centred at (9,5), spanning
(9,4) and (9,6) at a grid pitch of two. The latter has os2 and os3 above
it, the former ys3 and rs7. Use the numeric layers in the action CSV.
Its prose uses an unusual 'below' convention. These are annotations of
the same real event by the source team, not independent sensors. They
end before the final adjustment, so check the uncut roof addition in
the original and the later reveal directly. At original 172.0–174.5 s
the builder lifts the assembly. The front base moves as a long red piece
and left yellow. A separate rear column with a green base stays behind.
The source does not supply a label for the counterfactual repair.

An interfering piece must itself be removed, so close the marked set
upward over footprints. Since all pieces are single-layer, the resulting
set can actually be removed in descending layer order. This proves
necessity and sufficiency independently of support, grasping or friction.
The remaining first-wall base squares match the call. All target bricks
are in the front slice, and none of the blockers cross its rear edge.
Therefore the uncertain interior is immaterial. The four other cells are
the two above the left base and the two above the middle of the base.
The reference script uses the human-readable calls and placement
observations here, measures the public video and computes this closure.

## Controls and limitations

Using radii 1 to 3 and independent horizontal and vertical shifts of
−2 through +2 px, all 75 probe settings returned the same first-wall
base, and all 75 returned the stated stacks at both later checkpoints.
A disconnected-square interpretation loses the two centre cells.
Pairing the front orange square with the one behind adds a spurious cell.
Submission in the earlier plate orientation hits zero of four. The
empty-set guess from text, metadata or a policy that assumes every call
was obeyed scores zero. A silent inventory of the first visible colour
replacement alone gives two of four. A recording of words without the
picture cannot fix the plate's orientation. The WAV is PCM, the video
has no audio packets. These are specific controls, not a claim that all
shortcuts have been ruled out.

Even a mistaken assumption that the original corner base remained green
can give the same extra cells, since then it conflicts with the second
call instead. A test that changed the second corner alone also left the
output unchanged. Neither is evidence of unique hidden history. The
uniqueness claim concerns only the physical extra cells. Random uniform
four-cell guessing gives 1/17550 among the 27 positions. A solver with
the correct geometry and strong priors has much better odds.
