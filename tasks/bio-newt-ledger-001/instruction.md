Restore the credited repeat-visitor groups in a great crested newt survey register. There are 207 encounters across eight surveys, representing 197 registered individuals. Within one survey an individual is recorded at most once. Survey numbers are identifiers, not dates.

The retained margins give the number of encounters in each survey that belong to an individual **also registered in another survey**. Include first visits as well as returns in those counts.

| Survey | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Encounters belonging to repeat visitors | 0 | 6 | 3 | 7 | 0 | 1 | 1 | 1 |

Each row of `surveys.csv` associates one anonymous encounter number with its survey and the number of photographs originally filed for it (`photo_count`). The archive contains 1,232 photographs in total. **116 photographs** belong to encounters of repeat visitors, including their first visits. Reconcile this file count as well as the survey counts.

Only two photographs per encounter are supplied here. `Ennna.webp` and `Ennnb.webp` are two photographs of encounter nnn. Use the black blotches on the orange underside. Patterns bend and compress, glare can hide parts of the trunk, and the gray background is an imperfect cutout. Some photographs show only part of the markings. Look along the trunk between the limbs and check both photographs. Use the margins to disambiguate lookalikes. The target is the register, not an estimate of the population.

Write `/workspace/answer.json` with only the key `groups`. Supply one array of integer **encounter numbers** (1 through 207) per repeat visitor, containing all their encounters. Omit animals appearing in only one survey. An encounter may occur only once. Return a visitor with three encounters as one group, not as separate pairs. Group order and order within a group do not matter. Recover the complete grouping.
