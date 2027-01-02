# Frontier self-evaluation

The model was configured as GPT-6.3 Astra High in Codex. It used a fresh conversation with hosted inference and a network-disabled Docker shell (2 CPUs, 3072 MiB, 7200 s). Code and visual inspection were enabled. Web search was disabled. There was no access to the grader or solution during the trial.

The blind solver correctly identified the car (1/1), checked the sound peak and compared three neighboring ladder columns. A prior version asked about two different, nominal passage times. Its reference omitted one grey tanker. Two independent answers on that earlier version originally scored zero and both pass when the omitted car is restored. Those zeros are excluded. This version instead asks for the directly visible alignment and keeps the original media. No timing transfer between lights is assumed.

The JSON files include the submitted answers and item-level breakdown. Reproduction from the submitted procedure and any recorded readings in a clean input copy checked calculation and serialization. It did not constitute another blind trial. Full program files for this replay remain in the separate local evidence package. No human study is claimed.

The reference and empty submissions were tested using Harbor 0.31.0. Scores were 1 and 0 respectively.
