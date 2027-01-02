# Frontier self-evaluation

The model was configured as GPT-6.3 Astra High in Codex. It used a fresh conversation with hosted inference and a network-disabled Docker shell (2 CPUs, 3072 MiB, 7200 s). Code and visual inspection were enabled. Web search was disabled. There was no access to the grader or solution during the trial.

The solver attributed both sound peaks to the correct ball pairs and ordered both correctly (2/2). It combined two-channel energy measurements with reflection tracks and changes in cue-ball speed. A second implementation of the energy measurement gave the same ordering over eight window sizes using both channels. This take did not defeat the tested model.

The JSON files include the submitted answers and item-level breakdown. Reproduction from the submitted procedure and any recorded readings in a clean input copy checked calculation and serialization. It did not constitute another blind trial. Full program files for this replay remain in the separate local evidence package. No human study is claimed.

The reference and empty submissions were tested using Harbor 0.31.0. Scores were 1 and 0 respectively.
