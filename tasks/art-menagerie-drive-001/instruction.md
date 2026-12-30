# The festival drive

A travelling miniature theatre is being rebuilt. Its original plated relief figures have been replaced by solid wooden puppets. How much peak load will their common drive have to transmit when it plays the original choreography?

Inspect the silent simulated film `/workspace/rehearsal.mp4`. It shows a single company of 1,024 roles. The two workshops use independent arrangements, palettes, proportions and poses. Match **the animal and the object held aloft**. A side-view relief and a front-view carving play the same part if both subjects agree. Handedness, finish, robe and angle have no identifying significance.

Each workshop has exactly one of every combination of the same 32 animals and 32 objects. The motifs, in no particular spatial order, are

* Animals — bat, boar, butterfly, cat, cow, crab, deer, dog, duck, elephant, fish, fox, frog, giraffe, horse, hippopotamus, lion, monkey, mouse, narwhal, octopus, owl, panda, peacock, rabbit, ram, rhinoceros, rooster, snail, toucan, walrus, zebra.
* Objects — anchor, apple, bell, bottle, cactus, candle, carrot, crescent with star, crown, envelope, fish skeleton, flower, gift, hammer, heart, hourglass, ice cream, jug, key, kite, lantern, lyre, mushroom, pinwheel, sailboat, scissors, sheaf of wheat, shovel, sun, teapot, umbrella, violin.

Use the intended emblem across differences of depiction. A candle or mushroom can become a group. The cat has projecting whiskers, the fox a light cheek or muzzle without whiskers. The cow wears a nose ring. The horse has a mane without the zebra's stripes. The eye of the owl has a large sculpted surround. The narwhal bears a single long projecting tooth above its mouth. The peacock has eyespots and the toucan has an oversized bill.

## Reading the film

Count frames from zero, in presentation order. Each cut covers an 8 by 8 bank. The camera looks straight at it. All 16 original banks play **simultaneously**. Their views have been edited back to back with the same starting phase.

* Frames 0 through 783 show the original performance. Each bank occupies 49 frames. Read its low or high lift shelf at offsets 0, 6, 12, 18, 24, 30, 36, 42 and 48 in that cut. The last repeats the first. Stroke 1 takes the first detent to the next, and so on through stroke 8. Ignore the expressive head and staff movements.
* Frames 784 through 1039 show the replacement banks on a test lift, 16 frames per bank. Each puppet has five equal brass washers at the left of its bay. A concealed collar engages some or all of the stack. **Only the washers that rise with the puppet** travel in service. Others remain on the seat. Compare the first and last positions. The test motion tells you the loading only. Each role will be recammed to follow its own original lift motion.

## Mechanics and answer

The replacement moving assembly of each role has a tare of two washer masses, plus the engaged washers. All role lifts are equal. Each cam either dwells, raises through the full lift or lowers through the full lift in one stroke. Within a stroke every active cam uses the same displacement law, with opposite signs for rising and falling. A closed reversible transmission couples them, so lowering helps lift the others. Take the quasistatic limit. Disregard losses, inertia, the balanced decorative movements and any common drive tare.

Rate the drive by the **magnitude of net gravitational work per stroke divided by one full lift**, in units of the weight of one washer. Braking and lifting both count. Find the largest such rating over the cycle and every stroke attaining it.

Write only your result to `/workspace/answer.json` as one JSON object of this form.

```
{"peak": <nonnegative integer>, "strokes": [<integer from 1 to 8>, ...]}
```

Use integers, list each attaining stroke once, in any order, and supply no other fields. Both the exact peak and the exact set of strokes are required.
