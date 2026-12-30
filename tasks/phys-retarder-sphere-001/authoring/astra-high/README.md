# Frontier self-evaluation

The model was configured as GPT-6.3 Astra High in Codex. It used a fresh conversation with hosted inference and a network-disabled Docker shell (2 CPUs, 3072 MiB, 7200 s). Code and visual inspection were enabled. Web search was disabled. There was no access to the grader or solution during the trial.

All three clutches were correct. The solver inferred a unique delay assignment and the only triple consistent with all 60 readings, with 19 mismatches for the closest alternative. The validator gave a near-static warning. Frames 31, 95, 159, 223 and 287 all sample the same stop phase. An independent scan of all 319 frame transitions found mean absolute luma differences of 12.47–22.84 levels across the 240 moving transitions at native resolution.

The JSON files include the submitted answers and item-level breakdown. Reproduction from the submitted procedure and any recorded readings in a clean input copy checked calculation and serialization. It did not constitute another blind trial. Full program files for this replay remain in the separate local evidence package. No human study is claimed.

The reference and empty submissions were tested using Harbor 0.31.0. Scores were 1 and 0 respectively.
