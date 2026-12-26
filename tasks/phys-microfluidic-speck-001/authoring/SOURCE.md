# Microfluidic speck

Adapted from [Video S2, Step emulsification at a high magnification](https://doi.org/10.3390/mi14030622), © 2023 Guangchong Ji, Yusuke Kanno and Takasi Nisisako, *Micromachines* 14(3), 622 (MDPI). The adapted video and benchmark annotations are shared under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Input

The excerpt contains frames 313 through 833 inclusive (one-based) of `VideoS2.mp4` from the [supplementary archive](https://mdpi-res.com/d_attachment/micromachines/micromachines-14-00622/article_deploy/micromachines-14-00622-s001.zip). It was re-encoded at the original resolution and frame rate without audio or source metadata.

## Ground truth

The six queries correspond to original frames 470, 500, 520, 729, 759 and 779. These are image measurements made for this task. They do not identify the physical composition of the speck.

On the original green channel, subtract a Gaussian blur with sigma 0.7 from one with sigma 2.8. Within columns 475–544 and rows 500–581 (zero-based), find the peak away from one-sided edges. To reject edges, require all eight surrounding samples at axial offsets of four pixels and diagonal offsets of three pixels per axis to exceed the center by more than nine intensity units after smoothing with sigma 0.65. Cross-check against neighboring frames, four scale pairs and a local contrast-weighted centroid on both original and decoded images. All twelve coordinates must be within two pixels of their references.

## Reference solution

The reference solution uses the central channel region and compares smoothed intensity to the surrounding pixels to locate isolated minima. It reads only the delivered clip.
