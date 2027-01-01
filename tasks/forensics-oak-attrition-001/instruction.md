A conservation archive contains cross sections of 40 waterlogged archaeological oak blocks. Link the **air-dried** group to its wet-state records.

* `M01.webp` through `M39.webp` are wet-state magnetic resonance sections before treatment. The archive has one for each block except one.
* `Y01.webp` through `Y40.webp` are X-ray micro-CT sections after conservation. All blocks are represented once, including those treated by other methods.
* The treatment register identifies **Y05, Y18, Y24, Y26 and Y27** as the five air-dried blocks. One of these five lacks an M record.

Each series is independently shuffled. The view convention is shared, but slice position, contrast and scale can differ. Drying can collapse the wood and split it along rays. Use the growth bands, radial features and any evidence of damage before and after treatment. No two post-treatment records come from the same wet block.

Write `/workspace/answer.json` with a single key `wet`. Its value must be an object with exactly the five Y codes above as keys. Return the corresponding M number as an integer from 1 to 39, or JSON `null` for the one absent record. All five links, including the missing record, must be right.
