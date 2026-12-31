# Frontier self-evaluation

The model was configured as GPT-6.3 Astra High in Codex. It used a fresh conversation with hosted inference and a network-disabled Docker shell (2 CPUs, 3072 MiB, 7200 s). Code and visual inspection were enabled. Web search was disabled. There was no access to the grader or solution during the trial.

All five moves on the winning lines were identified (5/5). The solver directly measured 21 entries, bounded five obscured drops, and obtained the same winning moves for six retained histories. An independent full-board enumeration using the looser author bounds retained twelve histories and the same single answer. Without the two fifth-row observations this broader enumeration gives thirteen distinct answers.

The JSON files include the submitted answers and item-level breakdown. Reproduction from the submitted procedure and any recorded readings in a clean input copy checked calculation and serialization. It did not constitute another blind trial. Full program files for this replay remain in the separate local evidence package. No human study is claimed.

The reference and empty submissions were tested using Harbor 0.31.0. Scores were 1 and 0 respectively.
