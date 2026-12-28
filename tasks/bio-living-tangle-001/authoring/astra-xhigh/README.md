# Frontier self-evaluation

GPT-6.3 Astra (`gpt-6.3-astra`, xhigh) received **reward 1** on the original submission (`ab40ccf`). The [Harbor verifier report](report.json) records a valid submission with all 36 clips, 121 pairs and 67 singletons correct. The oracle scored 1 and the empty control scored 0. The subsequent revision clarified the source of the marks, removed the answer size limit and made UTF-8 error handling explicit. The images, coordinates and reference partition are unchanged. The model was not rerun.

## Conditions

The completed trial began at step 1 with an empty conversation. The solver had the task instructions, the 396 images and `points.json`. Its tools were Bash and image viewing in an isolated Linux container with 4 CPUs and 4 GiB of RAM. The task container had no external network access. Web search was disabled. The host handled API requests separately. The solver received no reference labels, earlier attempt history or grading feedback.

The trial used Harbor 0.31.0. Across 90 model responses the solver made 73 image calls and 16 shell calls. It used 48 min 44 s of a 120 min net allowance. Elapsed time was 97 min 52 s, including 49 min 07 s of failed requests and reconnect waits. Durations are rounded independently. Two earlier interrupted attempts produced no submission and are excluded from the assessment of model accuracy.

## How the solver used the images

The solver grouped neighboring marks to make local crops, enhanced contrast and compared image strips with and without point labels. It expanded difficult contacts into longer sequences. At step 64 it wrote a complete answer. It then revisited nearby singletons and reviewed the proposed pairs on enlarged crops. The final submission matched the reference partition in every clip.

This trial shows that a model with image tools can solve the selected set. The [input-only checks](../README.md#checks-against-shortcuts) measure how much the two reconstruction methods lose when restricted to the middle frame.
