#!/bin/bash
set -eu
# Reference transcription. The reasoning and construction are documented separately.
cat > /workspace/answer.json <<'END_JSON'
{"A": [["de Genas", 0, 60], ["les belletes", 0, 5], ["de syureu", 35, 0], ["en Ianchet", 0, 16], ["la Rogateri", 0, 16]], "B": [["Acaries charnis", 60, 80], ["en sereins", 60, 80], ["de larmone", 0, 50], ["benoit lessaneur", 0, 30], ["de nuys Reuendeur", 0, 60], ["fontaine de gourgoillan", 0, 30], ["Coson", 0, 20], ["a franchiuille", 0, 20]], "C": [["en sereins", 0, 160], ["Tenouin neyrout", 0, 400], ["clericout", 0, 120], ["martin guiart", 0, 32], ["en veysa", 0, 160]], "D": [["escorchibuef", 0, 30], ["Rue charbonneri", 0, 30], ["pierre de uacieu", 0, 75], ["du treue bessal", 0, 80], ["Teuenet de cruis", 0, 45], ["saint nizies", 0, 912], ["petit pierre", 0, 20], ["mategay", 0, 40], ["curtil martignaz", 0, 15], ["ayme de neuro", 0, 80], ["francois gobet", 0, 80], ["lerberi", 0, 60]]}
END_JSON
