Inspect the three silent 30 fps clips F.mp4, G.mp4 and H.mp4. Each clip contains one annotated brief facial movement. Compare the frames over time to recover the complete FACS action unit set for that event. Ignore sustained posture, incidental blinks and head motion. Use only the supplied clips. Do not identify the people.

Report the base action unit numbers only. Omit side and intensity, and write each code as uppercase AU followed by an unpadded positive integer. Do not report emotion labels.

Return a UTF-8 JSON object with exactly the keys "F", "G" and "H". Each value must be a nonempty array of unique AU strings. Order within each array is irrelevant. No duplicate keys or extra fields. Maximum 16384 bytes. Reward is 1 only if all three sets match exactly, otherwise 0. Write your answer to `/workspace/answer.json`.
