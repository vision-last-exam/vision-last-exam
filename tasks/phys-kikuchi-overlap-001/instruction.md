# Separate two crystals in one diffraction pattern

All images in `/workspace` are raw electron backscatter diffraction (EBSD) patterns, also called Kikuchi patterns. A scanning electron microscope recorded them at different points of one polycrystalline nickel sheet. Each is a single exposure of the phosphor screen, 60 × 60 pixels, 8-bit grayscale.

- `clean_01.png` to `clean_20.png`: the beam was well inside one grain. Each image shows the pattern of a single crystal. The 20 orientations are all different.
- `mix_01.png` to `mix_16.png`: the beam was on a grain boundary. Each image shows the patterns of the two neighbouring grains on top of each other, in unknown proportions.

For each mixed image, find the misorientation angle between its two grains.

## What is known

- Nickel is face-centred cubic with lattice parameter 3.524 Å. The beam energy is 20 kV (electron wavelength 0.0859 Å).
- The screen is flat and its pixels are square. All images show the full screen, seen the same way round.
- The point of the screen closest to the diffracting spot (the pattern centre) and the distance from the screen to that spot are not given. They are the same for all 36 images to within 2% of the screen width.
- The smooth bright background, the dark corners and the dark spots come from the screen and camera. They are the same in every image and carry no information about the crystals.
- None of the grains in the mixed images appears in a clean image. The file numbers are random.

## Definition

The misorientation angle is the smallest rotation angle, in degrees, that brings the lattice of one grain into the orientation of the other, over all 24 rotational symmetries of the cubic lattice. It lies between 0 and 62.8. In this set it is always above 5.

## Output

Write `/workspace/answer.json`:

```json
{
  "angles_deg": {
    "mix_01": <number>,
    "mix_02": <number>
  }
}
```

- `angles_deg` must have exactly the 16 keys `mix_01` to `mix_16`. The example shows only two.
- Each value is a finite JSON number in degrees.
- Extra, missing or repeated keys make the answer invalid.

## Scoring

The reference angles come from the indexed orientations of the two grains, measured inside each grain away from the boundary. The reward is 1 if all 16 angles are within 2.0° of the reference. Otherwise it is 0.
