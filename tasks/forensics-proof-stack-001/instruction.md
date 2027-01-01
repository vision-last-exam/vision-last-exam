# Recover the proof-room loading log

Twenty different film positives each show ten lines of the **same** printed prefix, `0.9`. Each positive comes from its own intact strip of historical type. The lettering is nominally identical, but the edges, ink density and spacing of individual impressions are not. No film is shown in isolation.

`/workspace/P01.png` through `/workspace/P20.png` are shuffled, lossless grayscale transmission proofs. These are controlled optical composites of real page scans. Each proof used four different films in a pin-registered holder. Light passes through all four; overlapping strokes attenuate it cumulatively. The recorded levels are approximately linear in transmitted light, with slight optical softening and independent read noise. Clear film gives about 251 on an 8-bit scale, with black offset about 3.

The holder has four equally spaced slots A, B, C, D. Under the oblique illumination, moving a given film from A to B moves its projected detail exactly **one pixel to the right** in image coordinates. The same step applies from B to C and C to D. There is no vertical displacement, resizing, flipping or other change to a film between uses.

Each film was used once in each slot, in four distinct proofs. No two proofs share more than one film. Identify each film by the proof where it occupied slot A. For that **same film**, find the three proof numbers where it occupied B, C and D, in that order. Do not list the other films in its A proof.

Write `/workspace/answer.json` as one UTF-8 JSON object with exactly the twenty keys `P01` through `P20` (case-sensitive, no added whitespace in keys). Each value must be a length-three array `[<B proof number>, <C proof number>, <D proof number>]` of JSON integers from 1 through 20 inclusive. Use each number once per column. Key order is immaterial. No duplicate or extra keys, booleans, decimals, exponents, strings in place of numbers, or nonfinite values. Reward is 1 only for all 60 placements exactly correct; otherwise 0.
