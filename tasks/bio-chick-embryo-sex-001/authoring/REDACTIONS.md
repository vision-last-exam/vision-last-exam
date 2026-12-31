# Privacy redactions (2026-12-31)

Five raw Google Antigravity trajectory dumps contained the agent's `permissionConfig.effectiveGrants.allow`
lists. These are permission allowlists carried over from **unrelated earlier sessions** on the author's local
machine. They included personal file paths, document names, a messaging-app ID and unrelated repository
names. Before publishing, each such list was replaced by a single placeholder string giving the number of
entries removed.

Nothing else in these files was changed: steps, tool calls, executed commands, outputs, model metadata,
timestamps and the final answer are intact. The JSON was re-serialised (2-space indent), so byte hashes changed.
The original files and their hashes are retained by the authors off-repo and can be provided to maintainers on
request.

**Relevant to the network disclosure.** The redacted allowlists included network-capable grants
(`command(Invoke-WebRequest)`, `git clone …`) pre-approved in those earlier sessions. In the final Gemini blind
run, none of the 20 executed `commandLine` entries used the network, and no web/search tool call appears. This is
consistent with the existing statement that the run was instructed no-web but was **not OS-airgapped**.

Original sha256 → redacted sha256:

```
final_v3_blind_20261230/antigravity_v3_pro_final_trajectory_20261230_0702.json
  original sha256 a17aae9b2c23db2a0950fc0c28d5d2dc9803e5e3f22207c1fcc1262b962e9ad6
  redacted sha256 322ca14daff66d724f992f1a31f5d89b892399c166b0d4866f365b215d241686
  allow-lists redacted: 13, entries removed: 858, network-capable grants present: ['command (...)', 'command(Invoke-WebRequest)']
final_v3_blind_attempts_20261229/antigravity_v3_pro_current_2127.json
  original sha256 015cb2a92e2f52b7a4ad4b931fb5d15cbdafb96d20a32cc518323cb02cd2645b
  redacted sha256 63d3fcfc52517d815a6a7d0dcd06c6a9204dd805301a1826fef4bdae91201e44
  allow-lists redacted: 10, entries removed: 660, network-capable grants present: ['command (...)', 'command(Invoke-WebRequest)']
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_final_trajectory_20261229_210223.json
  original sha256 1df6fd7fe37a3e065193f94c20485245a62254b7cc87d8b58db20b185a44406e
  redacted sha256 48730469a5b5a9bf39c52b33879b1280ed9032d98268c4df77591f95167d91de
  allow-lists redacted: 9, entries removed: 594, network-capable grants present: ['command (...)', 'command(Invoke-WebRequest)']
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_trajectory_20261229_210031.json
  original sha256 2038c33a75b6c5e24308a02564c8fdfc8e5799524cce5c3d3a978943c9a1c1ae
  redacted sha256 46276e38af61da7fe810e95b7f4d123cb11a496009a62bb06df5a83c0d635b0d
  allow-lists redacted: 4, entries removed: 264, network-capable grants present: ['command (...)', 'command(Invoke-WebRequest)']
final_v3_blind_attempts_20261229/pro_probe_trajectory.json
  original sha256 04973ff2fc8b47b8777a7d7deb822b47f8463cb1a4114b7ea85e5152ea4af38b
  redacted sha256 41a2d5a6e94545d7e5238c5803a43983dbfcd07e4d6a6e010651eb0d60470f82
  allow-lists redacted: 2, entries removed: 132, network-capable grants present: ['command (...)', 'command(Invoke-WebRequest)']
```


# Second privacy pass: author-local path redaction (2026-12-31)

After the first pass, some evidence files still contained absolute paths from the author's local Windows machine
(user-profile root, a personal cloud-sync documents folder, the local application-install folder and per-user
agent config folders). Each such **path root** was replaced by the placeholder `<AUTHOR_LOCAL_PATH>`. The rest of
each path (for example `\.gemini\antigravity\brain\<conversation-id>\...` or a kit-relative image path) was kept,
so the evidence still shows which files the agents read and wrote.

How it was done: a byte-level regex substitution with no JSON re-serialisation. BOMs, indentation, escaping and
every byte outside the replaced roots are unchanged. Every edited JSON file still parses, and its parsed content
equals the pre-pass-2 parsed content with the same substitution applied to each string, including path strings
nested inside escaped `argumentsJson` values. Steps, tool calls, commands, outputs, model metadata, timestamps and
final answers are unchanged. After this pass, a case-sensitive scan of the whole task directory (raw bytes and
UTF-16-decoded text) finds no author user-profile name, cloud-sync folder name, `AppData`, `Downloads`,
`C:\Users` or `/Users/` path.

For the five files listed in the first section, the "pre-pass-2" hash below is the "redacted sha256" recorded
above. 10 tracked files changed, 5621 path roots replaced in total. The authors keep the pre-redaction files off-repo.

```
final_v3_blind_20261230/antigravity_v3_pro_final_trajectory_20261230_0702.json
  pre-pass-2 sha256 322ca14daff66d724f992f1a31f5d89b892399c166b0d4866f365b215d241686
  pass-2 sha256     a64a02e3eb3a4706b7e9f08c20f54feabe6a0de206d0b9ea888a4d407c59ca75
  path roots replaced: 1787
final_v3_blind_20261230/blind_v3_result_20261230.json
  pre-pass-2 sha256 7767086ca26441ba3a229f2ab3df9d8b7e2a73b3e44316ced55fc6264b1ff85d
  pass-2 sha256     7c7e91e70aa8ad4ec301c5f3f42acb366fa954064c4f3b1a35fc4483b2d68fc9
  path roots replaced: 1
final_v3_blind_attempts_20261229/antigravity_v3_pro_current_2127.json
  pre-pass-2 sha256 63d3fcfc52517d815a6a7d0dcd06c6a9204dd805301a1826fef4bdae91201e44
  pass-2 sha256     9a7772b1a52d23e83e2726a10c62e17af785d90b85fc8cd8bfae8772b1e30a66
  path roots replaced: 1485
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_20261229_205823_meta.json
  pre-pass-2 sha256 6f82c3e5f0950c81c5c3e1bf59f5a6a5fbe9501bd40f51b4d223d32657d47271
  pass-2 sha256     8c55b9cb36675bac948e0d519812b0c7f3ef8ea43543edc169669933ff7d5536
  path roots replaced: 2
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_20261229_205823_start.txt
  pre-pass-2 sha256 f5a05bfcd2d586a97d296214db72a051898755b33faaebe7873a8a6628d73d17
  pass-2 sha256     372a85b8c2841907a8911be3c66588364c25a8287e920666a324788b28459c39
  path roots replaced: 1
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_final_trajectory_20261229_210223.json
  pre-pass-2 sha256 48730469a5b5a9bf39c52b33879b1280ed9032d98268c4df77591f95167d91de
  pass-2 sha256     78404467fdc0da8f522c0ce5831e474dfd8f7561c9f78dc91e74ec76a7345315
  path roots replaced: 1401
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1_trajectory_20261229_210031.json
  pre-pass-2 sha256 46276e38af61da7fe810e95b7f4d123cb11a496009a62bb06df5a83c0d635b0d
  pass-2 sha256     5e4ae42092c69d3394f011a1d4d0414dcf2ea2a373799857cc12f1e9bc1d1a34
  path roots replaced: 698
final_v3_blind_attempts_20261229/antigravity_v3_pro_r1c_20261229_210216_meta.json
  pre-pass-2 sha256 00909a545668589765ad87463aa729ef5c9c545f5f2e195ce54c568c49d671c6
  pass-2 sha256     75d8190a02414486c3debea7c1f5eeec55cde930e53d12e39fbf49993b668aff
  path roots replaced: 1
final_v3_blind_attempts_20261229/blind_attempts_20261229_README.md
  pre-pass-2 sha256 4706554ec79e203d4d7afc952ed1ce07b3c844cfe9c7bdd7a5360eec591a2538
  pass-2 sha256     71029856a42e04943c8315ded21ec55bc713caab207bb49c750c4f1d2543d598
  path roots replaced: 2
final_v3_blind_attempts_20261229/pro_probe_trajectory.json
  pre-pass-2 sha256 41a2d5a6e94545d7e5238c5803a43983dbfcd07e4d6a6e010651eb0d60470f82
  pass-2 sha256     606df0f5c1cb65fed6fc56316dfd4651289975d11ef5d6ccbe752d3b93c70e16
  path roots replaced: 243
```
