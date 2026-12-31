## Experimental reference

The reference is the local lattice table for Particle 1 in Nature Communications 13, 5957 (2022), not the output of the reconstruction below. The same experiment found that the Pd local cell parameter exceeds that of Pt, reversing the order expected from separate unstrained bulk materials. All 33 released final tilt images are included, without dropping views on the basis of reconstruction performance. They are aligned instrument observations. The orientation calibration comes from the authors' reorientation matrix and supplies no length information.

Read the mean fields from the source fit table. For a separate check, take the 22,344 traced chemical labels, remove the 3,700 exterior Pd sites using the supplied mask, and then select the globally assigned sites. Regrouping the 18,596 local constants by central species gives 7,153 Pd and 11,443 Pt sites. The means are 3.92375597 and 3.87467355 Å. These round to 3.92 and 3.87 in the paper. The published site dispersions are about 0.06 and 0.08 Å. They measure heterogeneity, not uncertainty on an average.

## Solution using the provided data alone

Treat the columns as independent tilt planes. Build a sparse parallel-beam operator with linear detector deposition. Perform nonnegative, accelerated simultaneous algebraic updates with ray-length normalization. Resample the result on nominal cubic axes using the orientation matrix. Detect three-dimensional maxima and estimate subvoxel positions by fitting the logarithm of the local intensity to a quadratic. Cluster local intensity and peak height to estimate species, retaining the compact interior for Pd.

The 12 nearest-neighbor displacement templates have two nonzero coordinates of magnitude half a unit-cell edge. Start at a common 3.90 Å and gate tentative neighbors at one fourth of the initial nearest-neighbor distance, as in the experimental methods. Fit centered similarities to neighborhoods with at least six neighbors. Use the singular values of the cross-covariance to estimate the scale and average by central species. Neither a look-up of bulk constants nor assigning one common period to both materials satisfies the measurement.

## Resolution and reconstruction bias

Select the iteration with the greatest number of usable local fits, without consulting either target. In the sensitivity run the maximum occurs at iteration 12 with 12,446 complete fits. The two estimates are about 3.9272 and 3.8770 Å. The 8, 16 and 20 iteration estimates are also inside both intervals. Excessive iteration overfits the sparse views and loses usable peaks. At 28 and 35 iterations the Pt mean exceeds the upper limit. This is a limitation of the inversion. The independent method does not claim one-to-one agreement with the original atom list. See authoring/evidence.txt for the sweep, including the late iteration stress test.

The operational tolerance is 2 pm, about 0.5% of a cell edge, for each mean. It exceeds the variation across the high-support reconstructions and is smaller than half the measured 4.91 pm separation. It permits local fitting and digitization error while requiring the order and both magnitudes. No individual atomic-coordinate accuracy of 2 pm is implied.

## Reproduction

Use Python 3, NumPy, SciPy and Pillow. Put the ZIP files named by the two authoring scripts from the release in NOTICE in SOURCE_FOLDER. The rebuild exports only images and calibrations to the task input. The verification program independently reads the released assignment tables.

    python authoring/build.py SOURCE_FOLDER new_output
    python authoring/confirm.py SOURCE_FOLDER
    python solution/infer.py environment/assets
    python authoring/audit.py environment/assets
