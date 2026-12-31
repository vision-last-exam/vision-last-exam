# Recovering the primary program from interferometry

The 162 textile pictures measure the effective program C and contain no information about the split C = U W in isolation. If C alone were given, every one of the 2⁵⁵⁰⁴ possible primary programs U could be paired with the corresponding reversing switches W. The 19 PNGs observe W through state-dependent delay paths. The measured ring R, offsets q and effective signs C set the launch delays. Five of the eight taps of the aperture delay J come from the trim signs X. Three come from C in ring order at offsets of 0, 32 and 96 positions. The station index wraps around the entire 5,504-sign bus.

The following argument is conditional on those four records and the stated imaging model. It separates the exact finite inverse from the numerical calibration of the textile photographs. Files mentioned below are in `solution/reader/` unless otherwise noted.

### 1. Measure the apertures and relays

The dial centers are fixed. Nearest-angle decoding is unique because permitted tip positions are more than 3.13 pixels apart and the localization error is below half a pixel. Check all 32 permutations. The measured maximum tip residual is under 0.264 pixel.

Use the colored centers to undo radial distortion and fit each planar homography. The cyan position gives the readout plate identifier. Round each white spot to its cell and use the direction of its residual for the local socket. The closest two permitted locations in a cell are 0.6 sin(π/8) apart, over 0.229 pitches. Distinct cells are separated by at least 0.40 pitches. The stated 0.04-pitch readout tolerance makes the assignments disjoint. The measured maximum residual is under 0.01638. There are 8,396 usable holes out of 13,057 possible ray coordinates. Keep channels of different relays separate, even when their port numbers match.

### 2. Reconstruct the quantized powers and their correlations

One tile gives the nearest integer to 7776 P by summing all 1,296 native subpixels. Divide by 7776. The error in P is at most δ = 1/15552. The normalized inverse DFT preserves this worst-case absolute bound at each lag. The implementation adds 10⁻⁸ for numerical evaluation.

By expanding the squared magnitudes, the inverse DFT at a lag is a sum of complex phase differences over ordered pairs of holes at that lag, within each open port. The 46-sample grid folds positions modulo 46. Retain one representative of each opposite lag pair and exclude the four self-opposite lags. This leaves (46² − 4)/2 = 1,056 representatives. Each physically possible port consists of three local sockets (i,j,k) on panels L, M and R. The keyed L-R groups allow 8(6²+2²) = 320 triples per relay. For every triple, compute the exact counts of contributing hole pairs at each lag by circular autocorrelation of the aperture occupancy, counting multiplicities. Before the wiring is known, an upper bound must hold for every admissible connection.

For each lag and each allowed L-M combination, maximize its count over compatible R sockets. Maximize the resulting sum over 31 disjoint L-M matches across the relays. This relaxes the R uniqueness condition. Any exposure with fewer than 31 open ports can be extended by opening more of its own physical ports. The implemented assignment adds 33 dummy rows and columns to the 64 by 64 table, disallows dummy-dummy edges and prohibits links between different relays. The largest resulting bound is M = 643.

### 3. Jointly decode two spectral measurements

Write c = cos(π/8) and s = sin(π/8). For a correctly registered red and UV pair, their real correlation components take the form

```
R = A + B/√2 + cD + sE
U = A − B/√2 + sD − cE
```

Each summand has a phase index r modulo 16. Indices 0 and 8 contribute to A with opposite signs. Even indices outside the multiples of four contribute to B. Odd indices contribute to D or E. The two remaining indices, 4 and 12, have zero real part. Thus the coefficients are integers with total absolute value at most the hole-pair bound. The same equations hold for the red imaginary part and the **negative** UV imaginary part by substituting 4 − r for r.

The two errors are small enough to prove uniqueness. Twice the exact red value is an integer polynomial of degree at most three in t = 2cos(π/8), using basis 2, t²−2, t and t³−3t. The polynomial of t is t⁴−4t²+2, irreducible by Eisenstein at 2. A nonzero difference between such coefficient vectors gives a nonzero algebraic integer. Its four real conjugates correspond to harmonics 1, 3, 5 and 7. If the first two measurements allowed both vectors, those conjugate differences would be bounded by 4ε each, where ε = δ + 10⁻⁸. The other two are bounded by 4M each. The absolute norm would be at most (16 M ε)², strictly below one since 16 M ε < 0.662. A nonzero algebraic integer has nonzero integer norm. This rules out two different vectors.

The decoder implements a finite search. Map the two values to ((R+U)/2, (R−U)/√2). For a candidate D,E this leaves an unknown integer translation (A,B). Index the possible odd contributions on a unit torus. The query radius √3 ε plus a small guard includes every feasible candidate. After retrieving them, recheck the individual channel errors and the coefficient bound.

### 4. Recover pairing, registration and the shutters

For the inverse transform B of a recorded scan, the true correlation at lag (x,y) is

```
B[(y+γx) mod 46, x] · exp(2πi(αx+βy)/46).
```

This follows by substituting the recorded scan coordinates in the inverse DFT. For x = 0, the drift and column start drop out. Try every ordered pair of files and both row offsets. The same half-period shift applied to both offsets only changes signs on some lags, preserving the decoding tests and the pair-count parities. Search the first offset modulo 23 and the other modulo 46. The axis filter uses necessary conditions only. Exactly five disjoint ordered pairs survive. Along y = 0 try both drifts and both column offsets, again modulo the shared half-period. Combining both axes gives 32 joint hypotheses. Check all retained lags, including the imaginary components.

Let A′ be the constant coefficient from the imaginary pair. The parity of the number of contributing hole pairs is (A+B+D+E+A′) mod 2 because A′ counts the missing phases 4 and 12 with signs. The unknown three-panel wiring still has to be inferred. For each of 2,560 candidate triples, attach two vectors.

* The visible vector contains 1,056 hole-pair count parities.
* The other vector has 1,536 positions, one for each possible socket pair in each of the three panel pairs and eight relays. A triple marks exactly its three links L-M, L-R and M-R.

Eliminate the visible vectors over the binary field and carry the link vectors through the same operations. The rank of the observed columns is 1,056, and the rank of all latent link vectors is 1,104. The image of the visible dependencies on the link side has dimension 48. Therefore each observable has a 48-dimensional family of possible link vectors before enforcing physical socket constraints.

Project the 48-dimensional ambiguity onto the two-socket groups of the first two relays in sorted direction order. The projection still has rank 48. In one such group, no active port gives one configuration. One active port gives 2 × 8 × 2 = 32 configurations. Two give 8 × 7 × 2 = 112 configurations, since M and R sockets cannot repeat. Enumerating the 145² joint possibilities is exhaustive. The decoder lifts each candidate and tests its actual projected value. A cached necessary test on the third relay speeds this up.

In each setting, each socket can have at most one active partner per other panel. L-M and L-R must use the same L sockets and must reproduce the observed M-R links. Respect the R key and the cap of 31 open ports. Exactly one registration class per spectral pair survives. The union over the five settings consists of consistent permutations covering all sockets. The remaining common half-period shifts require explicit treatment in the next step.

### 5. Reconstruct relative phases

Let H[r] count contributing phase differences of index r, modulo 16, at one oriented lag. Define V[r] = H[r] − H[r+8] for r = 0 through 7. The real coefficients and the primed imaginary coefficients give these eight signed counts in order.

```
A, (D+E′)/2, (B+B′)/2, (E+D′)/2,
A′, (D′−E)/2, (B′−B)/2, (E′−D)/2
```

A common half-period shift of the two scans can negate V at individual lags. The sign is (−1) raised to the dot product of the two unknown shift bits with the lag coordinates modulo two.

Adding a constant phase to an entire port is invisible. Fix the unknown correction at its first aperture to zero (leaving the known quadratic term and J intact). Pair measurements only depend on differences. With five exposure pairs there are only 5,280 ordinary lag rows for 8,332 unknown per-aperture delays relative to these references. The spacing of the drive banks makes it possible to recover the unknowns bit by bit.

1. Each F value is divisible by four. To recover the first two bits of B,C′,G, start with no corrections. For each bit weight 1 then 2, form predicted signed histograms from the known lower bits and the quadratic plate term. Sum measured minus predicted over bins containing this bit, modulo two. A contribution from an ordered hole pair toggles the bit according to the new bit of its two endpoint corrections, with higher bits and signs irrelevant. Its coefficients are the differences of u, v, uv for the two endpoints modulo two. These 5,280 equations have rank 192 on the three coefficients per port, certifying both successive lifts. Subtract the new correction at the port reference from every new correction in that port.
2. The low two bits of each phase difference are now fixed. Split the 1,056 lags of each setting into four rows according to this known residue, preserving the order of the two holes. For residue r, compare measured and predicted signed counts in bin r+4 modulo two. Changing one endpoint by four moves the contribution across the two bins r and r+4. Changing it by eight only negates it. Toggle both endpoint columns in the appropriate row and omit reference columns. This produces 21,120 equations of rank 8,332 for the next bit of every relative correction.
3. Recompute the predicted signed counts with the known low three bits. A remaining change by eight reverses a sign. Subtract measured and predicted counts, divide by two, sum over r and r+4, then reduce modulo two. Use the same endpoint matrix, augmented by two half-period shift columns per scan pair. A shift flips a sign if its coordinate is odd in the lag. Therefore its column equals that coordinate modulo two times the parity of the number of contributions in the residue class. The augmented rank is 8,340 on 8,342 variables. Enumerate all four solutions. On each port they differ by a tilt of eight units in one or both axes, or by zero, relative to the reference aperture. The solver checks this and chooses one gauge. All choices admit the same polarity programs.

### 6. Recover labels and calibrate the 256 drive banks

For each port test all 16³ possible B,C′,G. Subtract the hypothesized polynomial. Every residual must be identical modulo four within that port, and there can be at most three distinct residuals in each bank. The acquisition ordering determines the bank. Each port admits exactly one triple in the chosen gauge, and all 256 banks show three residual levels. Number the observed levels in increasing order. The phase reference can always be restored by subtracting the common residue, producing legal multiples of four. It has no bearing on the label permutation.

Write h = 3A modulo 3. For h = 0,1,2 the observed intensities before the drive stage are (2+√3)/4, (2−√3)/4 and 1/2. The corresponding commands are 2,0,1. Every permutation between observed labels l and h has the form h = b + a l modulo three, with a nonzero. There are 512 slope and offset variables. The 140 serial acquisitions impose h[8256+r] − h[i] − h[j] = r modulo three. In addition every set of phase differences around a line must sum to zero. The four families have 13, 14, 24 and 5 lines respectively, with six incident modes per line. There are 336 closure equations. Altogether this yields 476 equations of rank 476. Ordering offsets first leaves 36 free slopes and no free offsets.

All free slopes must take values 1 or 2. Split them into two groups of 18. Each pivot slope is a known constant minus the contributions of the two halves. For each such slope and each of the three possible forbidden values, precompute the set of right-half choices whose contribution differs from the forbidden value. For a fixed left half, intersect the sets enforcing every pivot slope to be nonzero. This checks all 2³⁶ possibilities in batches with exact bit operations. Only one full calibration survives. The recovered module states reproduce the measured powers at every recorded frequency.

### 7. Determine the reversing switches

Tabulate the 24 launch delays of each possible 16-bit switch word from the relay chart. Each step changes the mode before the next switch is sampled. This gives a table of 65,536 distinct signatures over the field of three elements. Remove the known launch delays from the differences. For each family and line, integrate its six differences along the line and set the first six-component vector to zero. Adding an arbitrary vector to each line still preserves every difference. There are 56 such vectors with 729 choices each.

Modules u and u+172 have identical first and second labels. Subtract their integrated vectors for modes 0 through 11 to cancel the two unknown vectors. For every candidate word at u, use this 12-component difference to look up **all** possible words at u+172. The 172 pairs each admit between 7,823 and 8,324 word pairs. For modes 12 through 17 subtract the integrated values from each pair of signatures. This gives between 7,769 and 8,247 distinct pairs of permissible origins on the two family-2 lines. Store these as a relation on an edge between two of the 24 lines. All 172 edges are distinct.

A feasible pair of origins on an edge must have a common compatible value on **every** neighboring line shared by its endpoints. This necessary test only removes impossible assignments. Starting on edge (0,1), the first six neighboring lines reduce 8,247 possibilities to 1,215, 178, 30, 7, 2 and finally one. Propagate fixed values along edges, intersecting the permitted domains at each vertex. All 24 origins become singletons.

Now each module has a known signature on six modes. Keep every word with that signature. For family 0, compute the possible line origins for each module from these words, intersect across each line, and drop unsupported words. At most three choices per module remain. Repeating with family 1 leaves one word at every module. Check family 3 and recompute all 8,396 acquisitions, including all 140 serial measurements. The reference also reprojects the ten native detector arrays and checks every well sum up to the two half-period shifts. Finally place the switches back in entry order and multiply by the effective signs.

### 8. Scope of the check

Run `python3 -B authoring/reader/check_cycles.py` from the task directory to reproduce the finite check. The independent enumeration uses the programmed switches to generate adjacent differences. It resets the integration origin for every line and checks recovery against the programmed words only at the end. These eliminations establish uniqueness conditional on the calibrated differences, relay chart and textile records. They make no assertion about all possible noisy JPEG inversions. See [the main notes](README.md) for the separate, end-to-end image test. No author files enter the executable reference solution.
