# Survey a fragmented river atlas

A survey team needs to know which groups of upstream sites could lose their connection to the outlet through the closure of **one** channel. The map covers one connected part of a real river network. Some channels divide and rejoin. This is a question about access along the mapped channels in either direction, irrespective of current, depth or whether a channel is navigable.

## The sheets

The 134 square map sheets in `/workspace/` are numbered 001.png to 134.png. All are 1536 pixels on a side. They have been shuffled and independently turned by multiples of 90 degrees, with no reflection. Originally, each occupied a different cell of a square grid on a common plane. Sheets with no network are omitted. Read the displayed RGB colors at native resolution.

* White is background. Every other pixel is part of the network. On a sheet, pixels touching along a side or at a corner are connected. All black channels, including short branches and tight bends, count.
* Each red pixel (255,0,0) is a distinct upstream site. Number sites consecutively from 1 in **supplied file order**, then from top to bottom and left to right within each supplied image, before any rotation. The one blue pixel (0,0,255) is the outlet.
* Green (0,160,0) marks crossings of a sheet boundary. Only these marks connect different sheets. Ordinary ink can run right up against a margin without crossing it.

Recover the continuations at the margins. Crossing marks along a shared side occur in equal numbers and in the same spatial order, comparing both margins in the same direction once placed. Small sheet distortions mean that each such pair may differ by up to **40 pixels** in position along the side. Connect corresponding green pixels directly, one to one. Every green mark must be paired, and every sheet must be reachable from every other through these continuations. No crossing occurs exactly at a corner. The continuations are uniquely determined even though some individual margins have multiple possible neighbors.

## Single closures

In the intact atlas all sites reach the outlet. Consider cutting **one connection** anywhere, either between two adjacent ink pixels on one sheet or across a paired margin. All other connections stay in place. Record the set of red site numbers that can no longer reach the blue outlet. Restore the connection before considering another cut. Retain every distinct set containing at least two sites, including the full set if it occurs. Different cuts with the same outcome count only once.

## Crossings with a bypass

Independently number the **green** pixels from 1 in supplied file order, then from top to bottom and left to right within each supplied image before any rotation. For each pair of green marks connected across a margin, remove just that connection. Report the pair if its two endpoints can still reach each other along the remaining network. Restore each crossing before testing the next.

## Answer

Write `/workspace/answer.json` as a regular file of at most 65,536 bytes, encoded as UTF-8 without a byte order mark. Symbolic links are invalid. Submit a JSON object with exactly two keys in either order.

* `basins` is an array of arrays. List each retained set once as strictly increasing red site numbers.
* `bypasses` is an array of two-integer arrays. List every qualifying crossing once by its two green numbers, smaller first.

Sort each outer array lexicographically by **integers**, comparing first unequal elements and putting a proper prefix before its extension.

Use JSON integer literals only. Duplicate or additional keys, changes within the keys, strings in place of numbers, booleans, nulls, decimals, exponents and non-finite values are invalid. Only the exact complete result in the required format earns reward 1. Every other result, including missing or invalid files, earns 0.
