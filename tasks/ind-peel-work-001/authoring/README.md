# When a wider opening means less force

In view11 the machine pulls with 138.38 N. Twelve exposures later the opening has more than doubled, yet the force has fallen to 93.68 N. As the adhesive gives way, the free arms lengthen and their stiffness drops.

![Two measured crops and the load path reconstructed from the local opening](evidence.png)

## One opening stroke

[The EPFL archive](https://doi.org/10.5281/zenodo.17415840) contains three quasi-static film specimens. This is the first, DCB_DC_300_1, camera 0. The first excursion opens the starter crack. The second excursion is the first reload. We use every available photograph of its increasing branch from image 0166 through 0430 inclusive. These are 23 exposures at increments of 12 acquisition indices. The next available photograph, 0442, is already on the return. The work stops at the last supplied photograph.

A fixed 384 by 400 pixel window covers about 29 mm along the arms. On the full frames the upper and lower loading pins are near columns 2177 and 2183. Their nominal line of action in the window is column 480. The change of pin separation between 0022 and 0118 is 81.27 pixels. Dividing by the 6.133692 mm machine reading gives 13.25 pixels/mm. Only 0118 supplies a force calibration. Frame 0022 supplies the geometric reference.

[The acquisition manifest](source.json) pairs camera frame numbers with machine rows by the numeric suffix in the image name. The tabular header includes a clock column before the channels. In this file, `Time` is a calendar timestamp, `ai0` is the first numeric channel in kN and `ai1` the second in mm. The opening calibration above cross-checks the channel order. [The 23 machine readings](measurement.json) give 1,684.327397375 mJ by the specified trapezoid rule and 93.684 N at the final exposure.

## Why a short window works

For a uniform arm loaded through a pin, the bending moment at distance s back from the pin is Fs. The opening of the two arms at s follows the integrated cantilever curvature. Subtract the closed outer thickness from the outer-edge separation, then fit the observed opening profile to

```text
g(s) = d [1 - 3s/(2a) + (s/a)^3/2]      0 <= s <= a
F/F_cal = (d/d_cal) (a_cal/a)^3
```

Here a is the effective free span including root compliance and d is the extrapolated separation change at the pins. Over a nonempty open interval, the constant and linear coefficients determine positive d and a separately. Fitting all visible columns estimates both even when the pin and crack front are outside the picture. The force ratio cancels the unknown section rigidity. Each exposure contributes to the same force–opening integral.

[The fit](../solution/solver.py) measures the two outer surfaces at subpixel crossings. In view11 it estimates a 58.6 mm free span. By view23 the span reaches 88.3 mm. [The controls](diagnostic.json) show why the change matters. Keeping a fixed stiffness, even with the fitted opening, predicts 3,542 mJ. None of ten controls based on constant force, constant compliance, area, brightness, width or slope gets both measurements right.

## Scale of the error

We checked the reconstruction on the ten other available photographs of the initial excursion, indices 0034–0154 excluding the calibration at 0118. Their machine records give 6.38 N RMS force error, 9.22 N maximum absolute force error and 0.090 mm maximum opening error. The 10% limits correspond to 9.37 N at the final exposure and 168.43 mJ over the stroke. For scale, 9.22 N across the 17.30 mm travel contributes about 160 mJ. A 0.090 mm error on a 138 N load contributes about 12 mJ. These are empirical scales for the measured fixture.

The released reconstruction gives 1,668.37 mJ and 87.69 N. Changing edge threshold, omitted border width and pin column across 18 settings gives at most 2.00% error in work and 7.55% in end force. [The independent blind answer](visual.json) gives 1,585.17 mJ and 74.5 N. Its speckle tracking and bending fit recovered the integrated work within 5.89%, but underestimated the final load by 20.48%.

## Window sensitivity

During development we compared window widths and the two directions of travel. We chose the rising stroke so that the change of loading direction would stay outside the work integral. All 23 exposures of this stroke enter the target. [Moving the field of view](windows.json) by 32 or 64 pixels in either direction on the original photographs leaves the fitted work between 1,642.76 and 1,668.37 mJ and the end force between 86.72 and 87.70 N. Only the coordinate of the pin changes with the crop.

## Reproduction

Run from this task directory. The last two commands take the directory containing the extracted archive tree.

```sh
python authoring/controls.py
python authoring/evidence.py
python authoring/windows.py /path/to/extracted
python authoring/replay.py /path/to/extracted
```

The first command reconstructs the force path and checks the simpler estimates. The last command verifies the original TIFFs and all 25 crops, matches the machine log, recomputes the work in decimal arithmetic and checks the initial excursion.

## Trial records

[Run records](runs.json) include the tool-enabled visual answer, a prompt-only answer, the file metadata control and the image-only reference. [Input hashes](input_hashes.json) identify the exact images. Run `python authoring/regrade.py` from the task directory to verify the files and score the four answers.
