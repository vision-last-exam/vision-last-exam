# Who got which fried eggs?

Two cooks are serving breakfast for themselves and a third person. **Where is each of the six eggs when the movies stop?** Use what was actually served by then, even if someone had a different plan.

The files in `/workspace/` are from the same breakfast.

- The pan photos in cooking order are `D.png`, `FA.png`, `EB.png`, `C.png`. Each letter names one egg. In a two-egg photo the letters go from left to right by yolk position. These are the four batches, in full.
- `rack.png` and `board.png` show the two holding plates partway through loading them, before serving.
- `watch.mp4` and `sleeve.mp4` are simultaneous views of serving, both at 15 fps. The first is worn by the cook with a watch and bare forearms, the second by the cook in dark long sleeves. `serving.wav` starts with both movies and comes from the watch wearer's microphone. `earlier.wav` is a separate remark from earlier in the kitchen. The conversation is in English.

For each egg use **W** for the watch wearer's own breakfast, **S** for the dark-sleeved cook's own breakfast, **G** for the third person's breakfast, or **U** if still on a holding plate. A breakfast plate is the one with that person's bread. Follow the egg with its yolk, ignoring scraps or drips.

Write `/workspace/answer.json` as a JSON object with exactly one key `plates`. Its value must be a string of six uppercase letters from the four codes above, in egg order **A B C D E F**, with no spaces. Only the exact allocation scores 1. Malformed JSON, duplicate or extra keys, and any other answer score 0.
