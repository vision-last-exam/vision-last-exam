You are shown 16 grayscale laser-speckle-contrast imaging (LSCI) blood-flow images of chick embryos at Hamburger-Hamilton stage 19 (about day 3 of incubation). Each image is a heart-centred square crop from one egg; each egg's sex was later determined objectively by gonad inspection plus PCR, and the reference images below come with their sex labels.

Reference images (absolute paths):
- /home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/blind_parent_independent/kit/ref_f1.png = female
- /home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/blind_parent_independent/kit/ref_f2.png = female
- /home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/blind_parent_independent/kit/ref_m1.png = male
- /home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/blind_parent_independent/kit/ref_m2.png = male

Now classify the 12 query images in the same directory:
q01.png, q02.png, ..., q12.png
using only visual inspection of the images. For each, give your best guess: "male" or "female".

Reply with a single JSON object and nothing else, exactly this shape:
{"q01":"male","q02":"female", ... "q12":"male"}
Use the words "male" and "female" as values. Do not add any other keys or commentary.
