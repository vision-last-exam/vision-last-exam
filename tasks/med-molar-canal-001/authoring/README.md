# Reproduction and review

Use the Figshare v5 archive in NOTICE. The first three numerical case IDs were used without testing model performance. Verify the original six NIfTI files with `sha256sum -c /path/to/authoring/source.sha256` from the unpacked DentVoxel_Dataset directory. Run the following from this task with Python 3.12, NumPy, SciPy, Pillow and nibabel.

```sh
python authoring/build.py /path/to/DentVoxel_Dataset
python authoring/audit.py /path/to/DentVoxel_Dataset
python -B authoring/check.py
```

The input retains native posterior voxels, clipped to scanner values −500 through 3000 and uniformly quantized to eight bits. Local coordinates follow the original array axes. Crops are fixed across patients. All target labels fit fully within their crop. No mask, clinical metadata or contour is projected onto the input. The build checks the grid and maps NIfTI labels using dataset_DentVoxel.json. The independent audit checks the sheet round trip and Euclidean distance transforms against the nearest-neighbour solution. The solution is a regression fixture derived from annotations. It does not perform segmentation.

Trace canal cortication across adjacent sections and orthogonal reformats. Follow each tooth continuously from crown to apices, distinguishing distal roots from a neighbouring tooth. A single slice can miss the oblique closest approach. In the reference, each retained candidate has at least one opposite endpoint in the near-minimum band. The judge checks both endpoints against the same admissible pair.

The 2-voxel band allows near-ties. The endpoint and gap allowances exceed a voxel diagonal and accommodate boundary uncertainty. They are proposed engineering tolerances. Independent operator repeatability on these crops has yet to be established. These are discrete label distances without clinical contact, nerve injury or treatment interpretations.

For uniform independent point guessing, even granting the correct tooth inventory, a tooth endpoint must fall inside one of the candidate-centred radius-five balls. An upper bound for that probability is the number of candidate tooth points times 11 cubed divided by the grid volume, capped at one. Multiply over teeth for a joint bound. This is not an anatomical-prior model. The local check also tests identical default points from text and filenames and 10,000 uniform guesses. See `blind-evaluation.md` for blind solver results and post hoc sensitivity checks.
