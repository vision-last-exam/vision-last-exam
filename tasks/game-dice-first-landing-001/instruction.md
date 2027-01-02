# Which clack was each die's first landing?

Watch one slow-motion throw in `/workspace/throw.mp4` with its sound in `/workspace/throw.wav`. The movie runs at 30 frames per second. The files start together. Allow about one frame of uncertainty when linking motion to sound.

Listen to the six distinct clacks in the first two seconds. For each clack, in order, report the **final top number** of the die that first hit the horizontal playing surface at that clack. Only score dice still in view at the end. Write **0** for any other clack, including collisions between dice, repeat bounces, or impacts of a die that rolls out of view. The raised fabric at the back is not the playing surface.

To locate the six sounds precisely, take the samples in those two seconds whose absolute value is at least 3000 in the 16-bit PCM recording. Start a new group after a gap of more than 40 milliseconds between qualifying samples. Each group is one clack.

Write `/workspace/answer.json` as a JSON object with exactly one key, `clacks`. Its value must be an array of six integers from 0 through 6 inclusive. The exact sequence earns 1. All other answers, including malformed JSON, repeated or extra keys, and values of the wrong type, earn 0.
