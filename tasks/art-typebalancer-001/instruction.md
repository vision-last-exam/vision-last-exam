# Balance the type drum

A restoration shop is about to run a revolving library of engraved Chinese
type. Each insert has a readable face and a concealed pin with brass collars.
The keyed inserts must remain in place. What single pair of trim settings
will give the minimum combined bearing load at operating speed?

This is a controlled simulation. The apparatus is invented. The historical
woodcut shapes and the brush and reference hands come from different open
typefaces. All file paths below are relative to `/workspace`.

## Inspection

* `inspection.mp4` is a silent, perpendicular inspection of one full turn.
  The drum has 36 equally spaced rows around the axle and 16 columns along
  it. The two flanges each have 36 possible trim locations under dark
  circular caps, one centered on every row. On each flange its single
  vermilion ring marks **that flange's own pocket 0**. Number the pockets
  0 through 35, increasing **downward on the near face** when the shaft
  is horizontal in the image. Both sides follow this same convention.
  The two zeros can have different clocking. The inspection drive
  constrains the axle, so there is no wobble to measure.
* `bench1.jpg` and `bench2.jpg` show the parts before installation. In
  each tray cell, the brush label at left identifies the collar assembly
  immediately to its right within that cell. Only the one to six gold
  brass rings on the gray pin count. The end stops and pin are common
  hardware. The order on the bench has no relation to the mounted layout.
* `specimen.png` shows the full shop repertoire in a separate regular hand.
  Each outlined pair has a traditional cut character at left and its
  simplified brush counterpart at right. The same pairs are in
  `repertoire.txt` in the same row-major order. `reading-notes.txt`
  identifies unusual historical forms and distinctive cursive strokes.
  The faces are upright reading copies. Every pair occurs exactly once
  on the drum and once on the bench. Use the specified pairings even if
  another spelling is possible elsewhere. There is no prose to transcribe.

## Mechanics and trim kit

The shaft is rigid and simply supported at axial coordinates 0 and 480 mm.
Coordinates increase from image left to right. The 16 column centers are
90, 110, ... , 390 mm. The left and right trim planes are at 60 and
420 mm. The visible faces, pins, datum paint, caps and the rest of the bare
machine together are dynamically balanced. The **only** added unbalance
before trimming comes from the collars. Each is exactly 1 g. Each symmetric
stack acts at its column center, 100 mm from the axle on its row's radius.

In each trim plane independently either leave it empty, or install **one**
calibrated cartridge in **one** pocket. Available net added masses are
2, 4, ... , 100 g. Each acts exactly at its trim plane and 100 mm from
the axle, on the selected pocket radius. Empty means zero grams and is
always reported with pocket 0. No other changes are allowed.

Minimize the **sum of the squares of the two radial bearing reaction
magnitudes due to rotating unbalance** at constant nonzero angular speed.
Ignore gravity, drag and flexure. Each rotating mass gives an outward radial
load of magnitude mass times radius times angular speed squared. The two
bearings together oppose its force and moment. A load at coordinate x
contributes fractions (480 − x)/480 and x/480 of its vector to the left
and right supported loads. Add vectors before squaring. The common speed
and radius factors do not affect the minimum. The mounting dimensions
and masses are exact in this experiment. There is a unique minimizing kit.

## Delivery

Write `/workspace/answer.json` as one UTF-8 JSON object with exactly
two distinct keys, `left` and `right`. Each value is an array of two
JSON integers in order, pocket number followed by net mass in grams.
Use the ranges and empty convention above. Both settings must be exactly
optimal. No additional fields, comments, duplicate keys, decimal numbers,
booleans or nonfinite values. The reward is binary.
