One rebuild has reached its service handoff. Use log.mp4 to decide what still needs teardown after job 10. Each second is a post-job snapshot of ONE rig from two separately rolled views. Job 00 is the inherited fully certified starting inventory, regardless of its composition. The chassis stays in place. Exactly seven of eleven removable modules are present in each state. kit.png identifies A-H. In position.png only three otherwise identical drive locations are highlighted on the chassis, J orange, K green, L violet. All are grey in the record. Every job exchanges one to three units for an equal number of different ones. No hidden removal and refit within a job.
Commissioning rule. First remove departing units and erase their flags. Then fit incoming units alphabetically. A and B need no reference. C and D need A, E needs B, F and G need C, H needs D, J needs E, K needs H, L needs J. If an incoming unit lacks its reference at fitting, quarantine that unit with the current job number as origin. If its reference is quarantined, copy its origin instead. Otherwise it is certified. A retained module never changes its status or origin, even when its reference is removed or recertified.
Give a minimum downtime pull sequence starting at the final inventory. Pull all currently quarantined modules plus any necessary blockers. A pull is legal if ALL letters of at least ONE listed alternative are absent immediately before that pull. Blank means free access. Pulls are sequential and no refits occur during teardown. Costs include later restoration and recertification; minimize the sum. Only this teardown is access constrained. Any minimum sequence is accepted.
Unit  minutes   access alternatives
A    10      BD / JG
B    11      DF / K
C    8      FG / HJ
D    7      K / JL
E    11      CK / GH
F    5      L / JK
G    4      H / K
H    5      L
J    7      K
K    6
L    8
Format
HOLD installed quarantined origins sequence minutes
Use sorted concatenated letters for the two sets, comma-separated decimal origin job numbers without padding in quarantine-letter order, and concatenated letters in actual pull order for sequence. The final state contains at least one quarantine.

Submit only the requested plain text in /workspace/answer.txt. Use exactly the indicated single line of space-separated fields, case sensitive, no commentary. Plain decimal integers only for numeric fields. All requirements must hold. Limit 1024 UTF-8 bytes.
