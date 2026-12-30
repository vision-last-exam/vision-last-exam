# Rebuilding the observation table

This reference combines recorded visual readings with a fresh calculation on the film. It does not access the ground truth or rendering code. The semantic step uses AI visual inspection of the delivered imagery, with no human review claimed.

`visual.json` is a small dictionary of **individual example crops**. It names 455 out of 4,096 features. It gives no movement, mass, joint correspondence, rating or stroke. To regenerate the sample contact sheets directly from the film, put the movie in an empty writable directory, set VLE_WORKSPACE_DIR to that directory and run

```sh
python3 restore.py atlas --samples
```

Use a different directory for the atlas. The four sets are old heads, old objects, new heads, new objects. Candidate selection favours diverse neighbours in short walks through a patch similarity graph. I inspected the images and recorded their names by eye. Multiple suggestions of the same tile count only once, leaving 128, 98, 128 and 101 exemplars respectively. Different CPU or library versions can propose different exemplars. The recorded tile numbers always refer to the actual movie, independent of that selection. No correction from the sealed ledger was made.

For tile q in either cast, bank b is floor(q/64), row r is floor((q mod 64)/8) and column c is q mod 8, all from zero. The upper-left corner is (192c,192r). For old tiles read frame 49b, adding 32 to the vertical origin when the shelf is low. For new tiles read frame 784+16b+12. The head square covers x=8..99 and y=4..95 from that origin. The object square covers x=106..185, y=25..104. Check the exemplars using these locations or render the full inspection set with

```sh
python3 restore.py atlas
```

In `sorted0.png` through `sorted3.png` each row has the 32 pictures assigned to one feature, in alphabetical order of feature name down the sheet. The row starts with its weakest examples by neighbour agreement. The companion `locations` files give q for each crop in row-major order. `overview` is reduced for quick review. Within a sheet, check every row for a misplaced figure. Compare corresponding rows across workshops. A reviewer can simply tag these motifs directly on the raw film and recover the same two full sets of pairs.

## Visual distinctions

For example, bat wings have a bent trailing membrane and stand beside high ears. Horses have a blunt projecting muzzle and a swept mane. Zebras also have stripes across the face. Cats have fine projecting whiskers above the collar, while foxes have the long light lower cheek. The boar's tusk points up, the walrus's pair down. Look for a dark brow, swept horns and small nose ring on cows, a conical nose horn on rhinos and a stalked pair of horns with spots on giraffes. Deer have branches and sheep-like rams have coils beside the head. Hippos have tiny round ears and a broad muzzle. A round projecting eye above a broad mouth indicates a frog. The owl surround frames the eye on the cheek. Pandas have dark eye patches, mice a round ear and a nose and elephants a trunk. Monkeys have a second, light projecting face and light inner ears. A floppy ear distinguishes the dog. The lion's mane radiates all around its face. The narwhal has flippers in addition to its tooth. Fish have fin lobes, ducks a narrow bill with a horizontal parting and toucans a massive curved hooked bill. The rooster has a wattle and comb, the peacock a crest or fan of eyespots. Check the antennae, folded wings, shell, tentacles and pincers on the remaining animals.

For the ornaments, identify jugs by their upright neck and single handle and teapots by the opposing spout and lid. Separate the shovel's broad blade and ring grip from the key's teeth, and look for the straight bow beside the violin. The bell has a spreading solid skirt. The lantern has a separate carrying loop and bars or tassels. The lyre has a stringed open frame. The crescent has a star in its hollow. Unlike the pointed sun rays, the flower petals are round. A stylized sailboat has a mast and a hull, an umbrella a hooked handle, a kite a bent tail, an envelope a folded flap, a gift a bow and a crown jeweled prongs. Count the exposed roots, leaves and caps when comparing wheat, carrot, cactus, ice cream, apple and mushrooms. A single original candle may become a candelabrum.

## Joint reconstruction

Estimate lift from the relative brightness of the two possible shelf stripes at each detent. Count bright washer rims that end in the high stack at offset 12, above the gap. Angle searches with handedness, centering, local contrast and affine registration provide affinities **within** each rendering tradition. Propagate the visual names on that graph. An independent nearest label may leave duplicates. Optimize one joint assignment of all animals and objects per cast over the full Cartesian product, update evidence from neighbours, and iterate. Check that each pair occurs exactly once. `read.py` gives the exact proposal algorithm.

The image atlas is essential to verify the result. A unique optimum under a similarity score does not establish what an animal depicts. After visual validation, a complete bijection follows from each pair occurring once. No other linkage can preserve every animal and object. This also breaks reflection and rotation ambiguities, because facing is immaterial. In the two motion readings, the detent planes and occupied stack rows are discrete and directly visible. The final computation sums gravitational potential at each detent, differences consecutive sums and takes the largest absolute change with all attaining indices.
