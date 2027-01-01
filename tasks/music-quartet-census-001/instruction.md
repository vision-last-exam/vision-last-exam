A quartet analyst needs a time-weighted profile of the harmony **between players**. Read the seven score images in /workspace. Each system has four staves, from top to bottom Violin I, Violin II, viola and cello. All four are at concert pitch. Use the clef in effect at each note. The small numbers at the start of systems identify measures.

Use only these inclusive measure ranges. Read each written bar once, without taking repeats.

| File | Measures |
|---|---|
| score-02.png | 20–39 |
| score-03.png | 40–57 |
| score-04.png | 63–74 |
| score-05.png | 81–98 |
| score-06.png | 99–118 |
| score-07.png | 119–138 |
| score-08.png | 139–153 |

Every bar is in 4/4. Sample the sounding pitches at the **start** of each of its 16 sixteenth notes. A note counts at its onset and throughout its written duration, excluding its endpoint. Count a tied note continuously, once at a time. Count each note of a double stop separately. Ignore expressive timing, articulation, dynamics and slurs. Grace notes occupy no time and never contribute a pitch. The continuous groups of three eighth notes in the viola in bars 140–153 are eighth-note triplets, three equal notes per quarter beat.

Apply key signatures and written accidentals. A local accidental applies to that pitch letter in that octave on that staff for the remainder of the bar, until changed. A tie across a barline retains the tied pitch for the continuation. All pitches entering the selected ranges on ties agree with the key signature in force.

At each sample take every unordered pair of **different staves**. Form all pairs of sounding pitches across the two staves, with multiplicity. A silent staff contributes none. For each pitch pair, take the absolute semitone difference modulo 12 to get d. Increment bin min(d, 12 − d) by one. Thus C and the G above it contribute to bin 5, and two Cs an octave apart contribute to bin 0. Accumulate across all samples in the specified range of each image.

Write /workspace/answer.json as a JSON object with exactly the keys "02", "03", "04", "05", "06", "07", "08". Each value must be an array of seven nonnegative integer counts in bin order 0 through 6. All seven profiles must be exact.
