# Current prompt, exact scoring

Codex (GPT-6), fresh context, web_search = 0. The solver used only the revised prompt and 16 PNGs with local tools. The no-network restriction was by instruction, without OS-level isolation. No TEI, generator, enhancement script or full-line trial was supplied. Both strings failed exact comparison, reward 0.

{"L2":"τησυποσται","L3":"τουτονσ"}
I used the 445 nm band to locate the later ink, then fit the 365 nm intensities away from the three horizontal text lines using blurred versions of that mask and a local parchment estimate. I inspected the residuals alongside the original ultraviolet image, comparing repeated forms across the lines and counting the bodies in each specified window.

These are tentative readings. L2 is particularly uncertain at positions 2–7, where several joins and loops disappear under the later strokes. I read the end as σται. In L3 I am more confident in τουτο than in the final two letters. The last loop may be ο instead of σ.

The earlier Opus answer contains both exact sequences as substrings. This is evidence of recoverability, not an independent confirmation of the chosen boundaries. Its surrounding words were incorrect. We chose these spans after inspecting that trial. The new blind attempt does not independently confirm all letters.

For regression testing, removing four final letters from both targets or deleting one letter at any of the 17 positions must score 0. Case, Greek diacritics, spacing, punctuation and final sigma variants must still pass.

## Code-enabled follow-up with network isolation

We reran the two spans on commit `635955238567fdb63ee496246f2f951be3918662` in a fresh Codex CLI session with `gpt-6.3-astra` at high effort, local code execution enabled, web search disabled, and the workspace-write sandbox configured with network access disabled. Before reading the images, the solver ran a Python socket probe to the documentation address 192.0.2.1 port 443. The OS returned errno 1 (EPERM). The orchestration client still needed its connection to the model service. The restriction applied to the solver's execution tools.

I verified the SHA-256 digests of the prompt and all 16 images. The solver received neither the reference answers nor earlier trial results. I ran the unmodified verifier from that commit after the evaluation.

| Evaluation | L2 | L3 | Exact reward |
|---|---|---|---|
| Codex CLI sandbox | ηκουτωστοε ❌ | τουτουσ ✓ | 0 |
| Separate blind session, Python under macOS Seatbelt | τησουτωστο ❌ | τουτουσ ✓ | 0 |

The second session used a local Python wrapper with a deny-network policy. All 19 logged Python invocations checked for OS denial before running the solver's code. Local image viewing was available in both sessions. Both answers were valid JSON with the expected letter counts. Both methods used multispectral residuals and struggled with the beginning of L2 under the later ink. The spans were unchanged for both evaluations. These are additional results on the existing selected spans, not a held-out test of new spans.

The CLI recorded 31 commands and 46 image views. To check the isolation probe, the solver ran the following before inspecting the images. The printed result was 1.

```python
import socket
s = socket.socket()
s.settimeout(1)
print(s.connect_ex(("192.0.2.1", 443)))
s.close()
```

Input SHA-256 values, with band paths relative to environment/assets

```text
d58bb2a58c9f446c5fec71829ba8dfdc719ba03b0fc02de35a9d429b6878d37c  bands/band_365nm.png
c9b6a9fb7004827ee1b900dbda2cd0ce8051605b412739433a4c213fb972e569  bands/band_445nm.png
713d19816b41439e96eb3826ad00cecdd26acad8db8bb65d98520607a9a6de5d  bands/band_470nm.png
8f63038d7e3214c605cba47bf8f90251adaf85426e51e95306559c6bf914f4a9  bands/band_505nm.png
219d2537e09bf46e386b5ed415bab94a6831ecc2278b07e54267e3196bd9632e  bands/band_530nm.png
6b238ca82efc190dbdb82d1340e8767d73f2ba471a61ebbbc5fa892c43ea6c14  bands/band_570nm.png
689c04e9352c083288e28581cdc8aa4ae27dbc6dff03b6904f247fa26e623a01  bands/band_617nm.png
1ed6e994412bc7d7b2b185eaff41be60eb2bb2f06a394e0d41e6661ac3165e4d  bands/band_625nm.png
bb71f8b8e9e17ddd8ea6b4dfef05c65663ab824b0335c633e58aac1c01c3cbfd  bands/band_700nm.png
cade1d767018f1a014ebafba4a4ce2837537c12e50290f5218289f156757bc64  bands/band_735nm.png
bffcc0e4e2c1fb0b1e6557df86c8a60b30eff0ac78e8d14066023a6239036058  bands/band_870nm.png
f7499ffe013f1286107f2119ada46f48caa2a97889bcadba69fc4f69cb143a71  bands/band_raking_blue_left.png
978d5e8d10a8c50b87461081501c44d042554ba97f0b6afe87d01905627542bb  bands/band_raking_blue_right.png
e03bdad6e15d71f47d81cae1d54e40f456226907ac2b3d99db9a17973056c307  bands/band_raking_ir_left.png
47f1330e9cb03be6ef6929910c99ba6a75940697925c368b85a3fb5539ef4b3d  bands/band_raking_ir_right.png
4568940cbae00ddc1d0641f7d7cece2983efd6fb65cd9eac8a62be4fd2f1eb32  bands/band_tungsten.png
cd08bb935c34b77ced5ab0498b2ca7cc694de29a18d4eee4e3387ed85dd6a87f  instruction.md
```
