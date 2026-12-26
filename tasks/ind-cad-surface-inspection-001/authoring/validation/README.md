# Local validation

Independent RGB-only reference: **52/52, reward 1**. GPT-6.1 Sol High: **1/3, observed pass rate 33.3%** (52/52, 51/52, 51/52). Complete answer JSONs, frozen verifier reports and input/scorer SHA-256 hashes are included here. Two failed runs chose a first-surface depth roughly 60 mm too shallow on Q04; original sensor depth was 702.7 mm and measured-pose CAD first hit was 698.98 mm. The independently solved reference and one blind run pass this query. See authoring/provenance/ray-provenance.json for the sensor cross-check.

From the task root, with NumPy, SciPy, and Pillow:

```bash
python solution/joint_fit.py environment/assets /tmp/poses.json
python solution/ray_answer.py environment/assets /tmp/poses.json /tmp/answer.json
python tests/evaluate.py /tmp/answer.json tests/gt.json environment/assets /tmp/verification
python tests/evaluate.py authoring/validation/sol-high-r2/answer.json tests/gt.json environment/assets /tmp/sol-r2
harbor run -p . --agent oracle --env docker
harbor run -p . --agent nop --env docker
```

Local reference and blind runs use the same frozen scoring code. The final two commands are the official Harbor Oracle and Nop invocations.

Migration note: original blind-run hashes in the manifest are retained. Only CRLF-to-LF normalization was applied to the following runtime wrappers (no policy, prompt, solver, or scoring changes):

- `environment/Dockerfile`: SHA-256 `4290f05a262707b182056bc683f643e2ac9d7c1598c58fe21d7a1b18dd385462` → `6d396b11b2f7683671021fcf0818c71281f4960ba5c6377358ab007ed90cbad3`.
- `solution/solve.sh`: SHA-256 `b5894be9cca8ec82ea06dea96fba7ee4ed12e610789e66b8e07148fee569e8c3` → `81aeb56f0a9491f8d094cd74ad8cf5d9c18c8fdbaba2ad3dba3262b991f168e1`.

The verifier wrapper now checks that both required files exist after the unchanged evaluator returns. `tests/test.sh` SHA-256: `b40545f5b6c30a0a2e87c4afa22a3234142c3e6d50cfa214d5726b9013433825` → `ba095de5ee8b3d423c16f3e6b2569ef7f47f4596d68b6398840b855cff5bd929`.
