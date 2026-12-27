<div align="center">

<h1>Vision's Last Exam</h1>

<p><strong>前沿多模态模型能否看见、追踪并解码连受训观察者也会错过的视觉信号？</strong></p>

<p>
  <a href="README.md">English</a> | 中文 &nbsp;·&nbsp;
  <a href="https://vision-last-exam.github.io/">项目主页与交互 Demo</a> &nbsp;·&nbsp;
  <a href="https://vision-last-exam.github.io/#results">实时榜单</a> &nbsp;·&nbsp;
  <a href="tasks/README_zh.md">完整任务规格 (122)</a> &nbsp;·&nbsp;
  <a href="https://harborframework.com/">Harbor 1.4</a> &nbsp;·&nbsp;
  <a href="#参与贡献">参与贡献</a> &nbsp;·&nbsp;
  <a href="#社区">社区</a>
</p>

<img src="media/overview.png" width="96%" alt="Vision's Last Exam 全景概览：覆盖 12 大领域与 3 大视觉能力的 122 道原生多模态任务（34 Micro-Perception、18 Hyper-Capacity、70 Super-Decoding）">

</div>

**Vision's Last Exam (VLE)** 是一个以 **超人视觉智能（Superhuman Visual Intelligence）** 为核心的原生多模态评测基准，检验前沿 Coding 与多模态 Agent 能否在受训人类也难以可靠作答的场景下，感知微弱时空信号、追踪高容量动态状态，并从可见表象逆向反演隐藏的物理成因。

`v0.1` 共收录 **122 道标准化 [Harbor 1.4](https://harborframework.com/) 任务**，覆盖 **12 大真实应用领域**（**77** 道物理静音视频、**30** 道同步视听融合视频、**15** 道专业多图）。全部任务均以 100% 客观物理/专业真值锚定（物理传感器、电子秤、临床影像诊断、工业像素掩码、DNA 条形码、同步原生音轨或无剪辑实拍），统一采用严格二值 `{0, 1}` 评分并全部通过 `oracle` 回归验证（**122 / 122**），同时贯彻隐私优先设计（**108** 题严格零人脸、**11** 题公开媒体特例、**3** 题生理信号任务）。

## 主榜评测结果

我们在全部 **122 道任务** 上对 **10 个前沿模型** 进行了统一评测（**High 推理档位、严格断网**，`web_search = 0`）。表中为严格 `{0, 1}` 判分下的**通过率（%）**（超时计为 `0`），每列最高分已**加粗**；更多实时更新见 [项目主页榜单](https://vision-last-exam.github.io/#results)。

| 模型 | 推理档位 | 总通过率 (122) | Micro-Perception (34) | Hyper-Capacity (18) | Super-Decoding (70) |
| :--- | :---: | ---: | ---: | ---: | ---: |
| **GPT-6.3 Astra** | High | **34.4** | **32.4** | **50.0** | **31.4** |
| **GPT-6.1 Sol** | High | 18.9 | 29.4 | 33.3 | 10.0 |
| **DeepSeek-V4.1-1214** | High | 18.0 | 29.4 | 27.8 | 10.0 |
| **Gemini-4-Neon** | High | 18.0 | 11.8 | 22.2 | 20.0 |
| **Kimi-K3.2-Flash** | High | 14.8 | 17.6 | 27.8 | 10.0 |
| **MiniMax-M4** | High | 11.5 | 20.6 | 22.2 | 4.3 |
| **Claude-Opus-5-6**\* | High | 9.8\* | 11.8 | 0.0 | 11.4 |
| **Qwen4-Max** | High | 9.8 | 8.8 | 16.7 | 8.6 |
| **GPT-5.6 Sol** | High | 9.8 | 11.8 | 11.1 | 8.6 |
| **DeepSeek-V4.1-1017** | High | 9.0 | 17.6 | 16.7 | 2.9 |

> \* **关于 Claude-Opus-5-6 的说明**：有 `80 / 122` 题触发 90 分钟超时（按规则计为 `0`）。经全量网关与 API 审计确认 **0 次 API 报错、限流或基础设施异常**，超时完全由 `High` 档位下 token efficiency 偏低、单轮思考耗时过长所致（在正常交卷的 `42` 题中，通过率为 `28.6%`，即 `12 / 42`）。

**核心发现：**

- **前沿模型仍有巨大提升空间：** 即使领先的 **GPT-6.3 Astra** 也仅通过 **34.4%**，其余九个模型集中在 **9.0%–18.9%**，全库近三分之二的任务仍未被攻克。
- **Super-Decoding 为最显著瓶颈：** 在 70 道 **Super-Decoding** 任务上，其余模型普遍停留在 **2.9%–20.0%**（Micro-Perception 为 **8.8%–29.4%**，Hyper-Capacity 为 **0.0%–33.3%**），而 **GPT-6.3 Astra** 在三大维度上全面领先（Micro-Perception **32.4%**、Hyper-Capacity **50.0%**、Super-Decoding **31.4%**）。

## 基准结构总览

VLE 的 **122 道任务** 覆盖 **3 大视觉能力** 与 **12 大真实应用领域**：

### 视觉能力分类

| 视觉能力 | 任务数 | 静音视频 | 视听融合 | 专业多图 |
| :--- | :---: | :---: | :---: | :---: |
| **I. Micro-Perception** *(微感知)* | **34** | 15 | 8 | 11 |
| **II. Hyper-Capacity** *(超容量)* | **18** | 16 | 0 | 2 |
| **III. Super-Decoding** *(超解码)* | **70** | 46 | 22 | 2 |
| **全库总计** | **122** | **77** | **30** | **15** |

### 应用领域覆盖（12 大领域 · `{domain}-{task}-{nnn}` 统一命名）

| 领域 | 命名前缀 | 任务数 | 占比 | 静音视频 | 视听融合 | 专业多图 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **物质科学** *(Physical sciences)* | `phys-*` | **13** | 10.7% | 8 | 4 | 1 |
| **临床医学** *(Medicine)* | `med-*` | **11** | 9.0% | 6 | 1 | 4 |
| **生物与农食** *(Biology)* | `bio-*` | **8** | 6.6% | 4 | 3 | 1 |
| **工业制造** *(Industry)* | `ind-*` | **8** | 6.6% | 1 | 5 | 2 |
| **建筑与地球科学** *(Earth & architecture)* | `geo-*` | **10** | 8.2% | 4 | 2 | 4 |
| **交通与航空航天** *(Transport & aerospace)* | `trans-*` | **10** | 8.2% | 10 | 0 | 0 |
| **竞技体育** *(Sports)* | `sport-*` | **5** | 4.1% | 3 | 2 | 0 |
| **棋牌与魔术游艺** *(Games & puzzles)* | `game-*` | **14** | 11.5% | 10 | 4 | 0 |
| **音乐与声学** *(Music & acoustics)* | `music-*` | **12** | 9.8% | 11 | 1 | 0 |
| **艺术与传媒** *(Arts & media)* | `art-*` | **7** | 5.7% | 4 | 2 | 1 |
| **语言与人机交互** *(Language & HCI)* | `comm-*` | **18** | 14.8% | 16 | 2 | 0 |
| **安全取证与鉴真** *(Forensics)* | `forensics-*` | **6** | 4.9% | 0 | 4 | 2 |
| **全库总计** | **12 个领域** | **122** | **100.0%** | **77** | **30** | **15** |

## 仓库结构与快速验证

```text
vision-last-exam/
├── LICENSE                      MIT License（评测脚本与文档）
├── README.md / README_zh.md     中英双语基准说明与主榜结果
├── media/overview.png           基准全景主图
└── tasks/                       122 道标准 Harbor 1.4 任务（<domain>-<task>-<nnn>/）
    ├── README.md / README_zh.md 完整技术规格、来源与许可明细表
    └── <domain>-<task>-<nnn>/
        ├── task.toml            Harbor 1.4 配置（领域、视觉能力、来源 ID 与 license）
        ├── instruction.md       零提示极简题面与 /workspace/answer.json 协议
        ├── environment/         Dockerfile（python:3.11-slim）+ 脱敏资产 -> /workspace/
        ├── solution/solve.sh    Oracle 参考解（全量 122/122 reward = 1）
        └── tests/               test.sh、确定性二值 evaluate.py 与客观 gt.json
```

全部任务遵循标准 [Harbor 1.4](https://harborframework.com/) 协议，可在本地 Docker 环境一键验通：

```bash
# 单题 Oracle 参考解验通（无需模型 API）
harbor trial start -p tasks/med-brain-mri-tumor-001 -a oracle

# 全量 122 题 Oracle 回归
harbor run -p tasks/ -a oracle -n 4
```

- **严格二值主榜评分：** 所有任务向 `/logs/verifier/reward.txt` 输出离散 `0` 或 `1`（匹配、分类、排序与多子项任务均执行全匹配判分），详细连续指标与误差写入 `/logs/verifier/report.json`。
- **严格断网评测：** `task.toml` 保持 `network_mode = "public"` 以兼容 Harbor / OpenSandbox 调度；实际评测在严格网络隔离（`egress-profile: inference-only` 或 Docker `--internal`）下执行，禁用联网搜索与抓取工具。

## 任务列表（122 题）

点击下方各大视觉能力展开全部任务，完整媒体规格、隐私策略与版权溯源见 [tasks/README_zh.md](tasks/README_zh.md)。

<details>
<summary><strong>I. Micro-Perception · 微感知</strong>（34 题）</summary>

| 任务 ID | 领域 | 模态 | 任务描述 |
| :--- | :--- | :---: | :--- |
| [`art-av-desync-001`](tasks/art-av-desync-001/instruction.md) | 艺术与传媒 | 视听融合 | **art-av-desync-001**：Sub-second audiovisual desynchronization calibration (exact signed millisecond audio offset) across 6 studio-lit mechanical keystroke clips in a single unified video |
| [`art-av-tapdance-sync-001`](tasks/art-av-tapdance-sync-001/instruction.md) | 艺术与传媒 | 视听融合 | **art-av-tapdance-sync-001**：Match 5 silent real-camera videos from the same visual category to their 5 shuffled native 44.1 kHz audio recordings via temporal event synchronization. |
| [`bio-av-horse-gait-sync-001`](tasks/bio-av-horse-gait-sync-001/instruction.md) | 生物与农食 | 视听融合 | **bio-av-horse-gait-sync-001**：Match 5 silent outdoor equine gait videos to their 5 shuffled native 44.1 kHz hoofbeat audio recordings via cross-modal temporal rhythm synchronization. |
| [`bio-bioscan-cryptic-001`](tasks/bio-bioscan-cryptic-001/instruction.md) | 生物与农食 | 专业多图 | **bio-bioscan-cryptic-001**：Few-shot DNA-barcoded cryptic insect species microscopic ultra-fine-grained discrimination |
| [`bio-bird-source-001`](tasks/bio-bird-source-001/instruction.md) | 生物与农食 | 视听融合 | **bio-bird-source-001**：Bind 12 specified avian vocalization events in a 30-second outdoor video of two conspecific black crows to the exact calling individual (left or right). |
| [`bio-canine-attack-anticipation-001`](tasks/bio-canine-attack-anticipation-001/instruction.md) | 生物与农食 | 静音视频 | **bio-canine-attack-anticipation-001**：Predict whether 8 distinct dogs undergoing standardized Assess-a-Hand food-bowl guarding evaluations will snap/bite or remain calm within 0.4-2.0s after early pre-strike truncation (4 attack_snap + 4 no_attack). |
| [`bio-rhesus-microexpr-001`](tasks/bio-rhesus-microexpr-001/instruction.md) | 生物与农食 | 静音视频 | **bio-rhesus-microexpr-001**：Classify 12 silent 2.70s Cayo Santiago rhesus macaque telephoto clips into 4 ethological micro-expression classes (aggressive threat, affiliative lipsmack, submissive fear grimace, neutral/non-social oral hard negatives). |
| [`comm-paper-impressions-001`](tasks/comm-paper-impressions-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-paper-impressions-001**：Recover the line layout and selected handwriting from impressions on underlying sheets of ruled paper |
| [`forensics-av-forgery-001`](tasks/forensics-av-forgery-001/instruction.md) | 安全取证与鉴真 | 视听融合 | **forensics-av-forgery-001**：Audio-visual phoneme-viseme forensic authentication across 8 studio clips (4 authentic vs 4 same-speaker studio dubbing forgeries) |
| [`forensics-ballistics-match-001`](tasks/forensics-ballistics-match-001/instruction.md) | 安全取证与鉴真 | 专业多图 | **forensics-ballistics-match-001**：Forensic firearm attribution of 12 randomly rotated, headstamp-masked cartridge case breech-face reflectance microscopy images under ring and oblique side illumination against 4 same-model reference firearms |
| [`forensics-foley-mismatch-001`](tasks/forensics-foley-mismatch-001/instruction.md) | 安全取证与鉴真 | 视听融合 | **forensics-foley-mismatch-001**：Distinguish authentic synchronous object sounds from onset-aligned mismatched-material Foley swaps across 10 studio macro clips. |
| [`forensics-forensic-splicing-001`](tasks/forensics-forensic-splicing-001/instruction.md) | 安全取证与鉴真 | 专业多图 | **forensics-forensic-splicing-001**：Superhuman forensic localization of subtle (1.5%-7.2% area) digitally spliced structures and roads across 9 overhead 1024x1024 satellite photographs |
| [`geo-disaster-damage-001`](tasks/geo-disaster-damage-001/instruction.md) | 建筑与地球科学 | 专业多图 | **geo-disaster-damage-001**：Assess pre/post-disaster Maxar satellite imagery pairs for 12 target buildings across 4 FEMA ordinal damage severity levels (no-damage, minor-damage, major-damage, destroyed). |
| [`geo-petrography-xpl-001`](tasks/geo-petrography-xpl-001/instruction.md) | 建筑与地球科学 | 专业多图 | **geo-petrography-xpl-001**：Cross-polarized (XPL) microscope eyepiece localization and stage-rotation recovery against plane-polarized (PPL) rock thin-section overviews |
| [`ind-av-lathe-sync-001`](tasks/ind-av-lathe-sync-001/instruction.md) | 工业制造 | 视听融合 | **ind-av-lathe-sync-001**：Match 6 silent real-camera industrial lathe/machining workshop videos to their 6 shuffled native 44.1 kHz audio recordings via temporal spindle and tool-contact synchronization. |
| [`ind-mvtec-defect-001`](tasks/ind-mvtec-defect-001/instruction.md) | 工业制造 | 专业多图 | **ind-mvtec-defect-001**：High-resolution 1024x1024 industrial macro inspection and sub-millimeter defect localization on multi-core cables and TO-92 transistors (MVTec AD) |
| [`ind-pcb-defect-001`](tasks/ind-pcb-defect-001/instruction.md) | 工业制造 | 专业多图 | **ind-pcb-defect-001**：Ultra-high-resolution industrial PCB micro-defect classification and pixel localization across 6 factory circuit boards (~6-7 MP macro photography) |
| [`ind-solder-reflow-001`](tasks/ind-solder-reflow-001/instruction.md) | 工业制造 | 静音视频 | **ind-solder-reflow-001**：High-magnification Keyence VHX-7000 optical microscopy diagnosis of 10 SMT/through-hole micro-soldering & reflow defect clips across gull-wing, QFN, and through-hole packages |
| [`med-brain-mri-tumor-001`](tasks/med-brain-mri-tumor-001/instruction.md) | 临床医学 | 专业多图 | **med-brain-mri-tumor-001**：Classify 12 multi-plane clinical brain MRI slices across glioma, meningioma, pituitary tumor, and normal controls. |
| [`med-cardiac-mri-001`](tasks/med-cardiac-mri-001/instruction.md) | 临床医学 | 静音视频 | **med-cardiac-mri-001**：Blind clinical 5-class cardiac pathology diagnosis across 10 anonymized hospital 4D short-axis Cardiac Cine MRI videos (MICCAI ACDC) |
| [`med-chest-xray-001`](tasks/med-chest-xray-001/instruction.md) | 临床医学 | 专业多图 | **med-chest-xray-001**：Classify 12 high-resolution clinical chest radiographs into bacterial pneumonia, viral pneumonia, or normal. |
| [`med-ctpa-localize-001`](tasks/med-ctpa-localize-001/instruction.md) | 临床医学 | 静音视频 | **med-ctpa-localize-001**：Localize intravascular filling defects across scrolling CT angiography views |
| [`med-dermoscopy-lesion-001`](tasks/med-dermoscopy-lesion-001/instruction.md) | 临床医学 | 专业多图 | **med-dermoscopy-lesion-001**：Blind clinical 6-class dermoscopy skin lesion pathology diagnosis across 12 standardized cases |
| [`med-ecg-auscultation-001`](tasks/med-ecg-auscultation-001/instruction.md) | 临床医学 | 视听融合 | **med-ecg-auscultation-001**：Joint cardiac rhythm classification and anatomical contraction-to-auscultation heart-sound physiological phase synchronization verification (surface ECG waveform occluded) across 8 clinical simulation clips |
| [`med-fundus-dr-001`](tasks/med-fundus-dr-001/instruction.md) | 临床医学 | 专业多图 | **med-fundus-dr-001**：Blind clinical 5-grade Diabetic Retinopathy staging across 10 balanced retinal fundus photographs |
| [`med-respiration-rate-001`](tasks/med-respiration-rate-001/instruction.md) | 临床医学 | 静音视频 | **med-respiration-rate-001**：Count visible breaths during one minute of quiet sitting |
| [`med-rppg-recovery-001`](tasks/med-rppg-recovery-001/instruction.md) | 临床医学 | 静音视频 | **med-rppg-recovery-001**：Estimate six chest-strap heart rate averages from moving facial video during active recovery |
| [`med-rppg-seated-001`](tasks/med-rppg-seated-001/instruction.md) | 临床医学 | 静音视频 | **med-rppg-seated-001**：Estimate three chest-strap heart rate averages from a seated speaker in motion |
| [`med-ultrasound-lesion-001`](tasks/med-ultrasound-lesion-001/instruction.md) | 临床医学 | 静音视频 | **med-ultrasound-lesion-001**：Dynamic uterine fibroid lesion bounding-box tracking across 4 real hospital pelvic ultrasound video sweeps (768x576) |
| [`phys-tempnoise-read-001`](tasks/phys-tempnoise-read-001/instruction.md) | 物质科学 | 静音视频 | **phys-tempnoise-read-001**：Reading a 6-character alphanumeric code hidden in kinetic-coherence dynamic white noise |
| [`sport-tt-spin-001`](tasks/sport-tt-spin-001/instruction.md) | 竞技体育 | 静音视频 | **sport-tt-spin-001**：Deceptive table tennis serve spin prediction (topspin vs backspin) across eight normal-speed serves |
| [`trans-superzoom-text-001`](tasks/trans-superzoom-text-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-superzoom-text-001**：Extreme-distance low-pixel multi-frame super-resolution text recovery |
| [`trans-superzoom-text-002`](tasks/trans-superzoom-text-002/instruction.md) | 交通与航空航天 | 静音视频 | **trans-superzoom-text-002**：Multi-frame registration recovery from a distant light airplane |
| [`trans-superzoom-text-003`](tasks/trans-superzoom-text-003/instruction.md) | 交通与航空航天 | 静音视频 | **trans-superzoom-text-003**：Multi-frame registration recovery from a distant glider |

</details>

<details>
<summary><strong>II. Hyper-Capacity · 超容量</strong>（18 题）</summary>

| 任务 ID | 领域 | 模态 | 任务描述 |
| :--- | :--- | :---: | :--- |
| [`art-camera-revisit-001`](tasks/art-camera-revisit-001/instruction.md) | 艺术与传媒 | 静音视频 | **art-camera-revisit-001**：Check which inspection positions a handheld camera revisited on a second pass |
| [`art-origami-crease-001`](tasks/art-origami-crease-001/instruction.md) | 艺术与传媒 | 专业多图 | **art-origami-crease-001**：Complexity-matched & symmetry-matched single-sheet origami crease pattern to 3D folded sculpture bijective inverse decoding |
| [`art-papercut-count-001`](tasks/art-papercut-count-001/instruction.md) | 艺术与传媒 | 静音视频 | **art-papercut-count-001**：Predict the number of detached products after two rounds of folding and cutting |
| [`art-papercut-pattern-001`](tasks/art-papercut-pattern-001/instruction.md) | 艺术与传媒 | 静音视频 | **art-papercut-pattern-001**：Reconstruct the repeated motif from folded cuts and a punch |
| [`art-papercut-pattern-002`](tasks/art-papercut-pattern-002/instruction.md) | 艺术与传媒 | 静音视频 | **art-papercut-pattern-002**：Reconstruct the center, border and connections of a folded cutout |
| [`bio-cell-tracking-001`](tasks/bio-cell-tracking-001/instruction.md) | 生物与农食 | 静音视频 | **bio-cell-tracking-001**：Continuous live-cell migration tracking of 6 deforming U373 glioblastoma cells across 115 phase-contrast microscopy frames |
| [`bio-shoal-align-001`](tasks/bio-shoal-align-001/instruction.md) | 生物与农食 | 静音视频 | **bio-shoal-align-001**：Align a moving shoal across two unsynchronized edits of a dual-camera recording |
| [`game-15puzzle-blind-001`](tasks/game-15puzzle-blind-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-15puzzle-blind-001**：Ultra-high-speed 15-Puzzle blind discrete sliding tile state tracking |
| [`game-15puzzle-rapid-001`](tasks/game-15puzzle-rapid-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-15puzzle-rapid-001**：Blind tracking of a rapidly manipulated physical 15-puzzle |
| [`game-card-position-001`](tasks/game-card-position-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-card-position-001**：Track a card through the shuffle |
| [`game-card-position-002`](tasks/game-card-position-002/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-card-position-002**：Track a card through the shuffle |
| [`game-card-shuffle-001`](tasks/game-card-shuffle-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-card-shuffle-001**：Full-deck playing card shuffle identity tracking |
| [`game-jigsaw-reconstruct-001`](tasks/game-jigsaw-reconstruct-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-jigsaw-reconstruct-001**：Recover the final cells and quarter-turns of selected loose physical jigsaw pieces. |
| [`game-mahjong-shuffle-001`](tasks/game-mahjong-shuffle-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-mahjong-shuffle-001**：Full-set 136-tile manual mahjong shuffle identity tracking |
| [`game-marble-collision-001`](tasks/game-marble-collision-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-marble-collision-001**：Early-truncated 10-body marble arena collision surviving count prediction |
| [`game-rubik-blind-001`](tasks/game-rubik-blind-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-rubik-blind-001**：3D non-Abelian Rubik's cube blind state tracking with 100% cube-body occlusion (hands-only kinematic tracking) |
| [`geo-floorplan-tour-001`](tasks/geo-floorplan-tour-001/instruction.md) | 建筑与地球科学 | 静音视频 | **geo-floorplan-tour-001**：Cross-modal 1-to-1 matching between 8 silent first-person indoor building walkthrough videos and 12 randomly rotated unlabeled architectural floor plans (including 4 near-isomorphic distractors) |
| [`geo-multicam-layout-001`](tasks/geo-multicam-layout-001/instruction.md) | 建筑与地球科学 | 专业多图 | **geo-multicam-layout-001**：Bijective spatial matching between 6 uncalibrated wide-baseline indoor DSLR photographs and 6 labeled camera station pins/orientations on a laser-scanned architectural floor plan |

</details>

<details>
<summary><strong>III. Super-Decoding · 超解码</strong>（70 题）</summary>

| 任务 ID | 领域 | 模态 | 任务描述 |
| :--- | :--- | :---: | :--- |
| [`bio-watermelon-ripeness-001`](tasks/bio-watermelon-ripeness-001/instruction.md) | 生物与农食 | 视听融合 | **bio-watermelon-ripeness-001**：Audio-visual ripeness classification of 6 field watermelons from synchronized hand-tap kinematics and acoustic cavity resonance |
| [`comm-airwrite-kanji-001`](tasks/comm-airwrite-kanji-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-airwrite-kanji-001**：Recover five handwritten Han characters from finger motion in the air |
| [`comm-cw-keyer-001`](tasks/comm-cw-keyer-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-cw-keyer-001**：Silent International Morse Code (CW) message decoding from macro dual-lever iambic paddle finger and contact-arm micro-motion (~19.2 WPM) |
| [`comm-lipread-address-en-001`](tasks/comm-lipread-address-en-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-address-en-001**：Silent continuous English lip reading from a public address |
| [`comm-lipread-address-fr-001`](tasks/comm-lipread-address-fr-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-address-fr-001**：Silent continuous French lip reading from a public address |
| [`comm-lipread-debate-001`](tasks/comm-lipread-debate-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-debate-001**：Silent fast-paced Mandarin Chinese lip reading from public debate |
| [`comm-lipread-jp-001`](tasks/comm-lipread-jp-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-jp-001**：Silent natural-speed Japanese lip reading from public TV drama |
| [`comm-lipread-news-001`](tasks/comm-lipread-news-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-news-001**：Silent Mandarin Chinese lip reading from public broadcast |
| [`comm-lipread-ted-en-001`](tasks/comm-lipread-ted-en-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-ted-en-001**：Silent natural-speed English lip reading from public TED talk |
| [`comm-lipread-vertical-zh-001`](tasks/comm-lipread-vertical-zh-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-lipread-vertical-zh-001**：Silent natural-speed Mandarin lip reading from vertical news video |
| [`comm-morse-paddle-001`](tasks/comm-morse-paddle-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-morse-paddle-001**：Silent visual decoding of 12 International Morse Code characters keyed via Iambic Mode B dual-paddle squeeze keying from fixed 30fps hand close-ups |
| [`comm-penbarrel-audio-001`](tasks/comm-penbarrel-audio-001/instruction.md) | 语言与人机交互 | 视听融合 | **comm-penbarrel-audio-001**：Recover the handwriting |
| [`comm-penbarrel-audio-002`](tasks/comm-penbarrel-audio-002/instruction.md) | 语言与人机交互 | 视听融合 | **comm-penbarrel-audio-002**：Recover the handwriting |
| [`comm-pentail-write-001`](tasks/comm-pentail-write-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-pentail-write-001**：Hidden cursive English handwriting recovery solely from lower pen-barrel and hand kinematics |
| [`comm-phone-back-001`](tasks/comm-phone-back-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-phone-back-001**：Recover the phone entry |
| [`comm-phone-back-002`](tasks/comm-phone-back-002/instruction.md) | 语言与人机交互 | 静音视频 | **comm-phone-back-002**：Recover the phone entry |
| [`comm-qwerty-blind-001`](tasks/comm-qwerty-blind-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-qwerty-blind-001**：High-speed silent blind QWERTY mechanical keyboard typing decoding |
| [`comm-signlang-news-001`](tasks/comm-signlang-news-001/instruction.md) | 语言与人机交互 | 静音视频 | **comm-signlang-news-001**：Continuous Chinese Sign Language (CSL) translation from public TV broadcast |
| [`forensics-coin-ping-001`](tasks/forensics-coin-ping-001/instruction.md) | 安全取证与鉴真 | 视听融合 | **forensics-coin-ping-001**：Physical precious-metal coin acoustic ping authentication distinguishing 4 genuine silver coins from 4 counterfeit base-metal replicas |
| [`forensics-keystroke-acoustic-001`](tasks/forensics-keystroke-acoustic-001/instruction.md) | 安全取证与鉴真 | 视听融合 | **forensics-keystroke-acoustic-001**：Recover 15 random English words typed on an occluded mechanical keyboard using a 14-word acoustic calibration segment, 48 kHz keystroke audio, and lower wrist-edge cues. |
| [`game-dice-cup-001`](tasks/game-dice-cup-001/instruction.md) | 棋牌与魔术游艺 | 视听融合 | **game-dice-cup-001**：Predict the final upper face |
| [`game-dice-cup-002`](tasks/game-dice-cup-002/instruction.md) | 棋牌与魔术游艺 | 视听融合 | **game-dice-cup-002**：Predict the final upper face |
| [`game-dice-cup-003`](tasks/game-dice-cup-003/instruction.md) | 棋牌与魔术游艺 | 视听融合 | **game-dice-cup-003**：Predict the final upper faces |
| [`game-dice-cup-004`](tasks/game-dice-cup-004/instruction.md) | 棋牌与魔术游艺 | 视听融合 | **game-dice-cup-004**：Predict the final upper faces by die type |
| [`game-hitbox-combo-001`](tasks/game-hitbox-combo-001/instruction.md) | 棋牌与魔术游艺 | 静音视频 | **game-hitbox-combo-001**：Match 8 silent 60fps overhead HitBox all-button fighting-game handcam clips (zero LEDs, uniform 3.60s duration) to 12 candidate combo-trial recipes (8 matches + 4 distractors) |
| [`geo-blast-distance-001`](tasks/geo-blast-distance-001/instruction.md) | 建筑与地球科学 | 视听融合 | **geo-blast-distance-001**：Acoustic-visual propagation ranging (in meters) across 6 real-time distant quarry blast, demolition, and volcanic eruption field recordings |
| [`geo-geoloc-dslr-001`](tasks/geo-geoloc-dslr-001/instruction.md) | 建筑与地球科学 | 专业多图 | **geo-geoloc-dslr-001**：Zero-text, zero-landmark global geological and terrain geolocation from 5 EXIF-stripped 2048px original DSLR photographs across 5 continents |
| [`geo-geolocation-001`](tasks/geo-geolocation-001/instruction.md) | 建筑与地球科学 | 静音视频 | **geo-geolocation-001**：Geolocate the camera in a rainy parking area from a silent handheld video |
| [`geo-hydraulic-jump-001`](tasks/geo-hydraulic-jump-001/instruction.md) | 建筑与地球科学 | 静音视频 | **geo-hydraulic-jump-001**：Order 7 laboratory open-channel hydraulic jumps by inflow Froude number (Fr1 = 2.71-10.0) and invert conjugate depth ratios via Belanger's equation. |
| [`geo-shaketable-drift-001`](tasks/geo-shaketable-drift-001/instruction.md) | 建筑与地球科学 | 静音视频 | **geo-shaketable-drift-001**：Ordering 7 shuffled SDOF shake-table runs by excitation frequency, estimating each run's Hz, and identifying the resonance run of each model building |
| [`geo-tile-hollow-001`](tasks/geo-tile-hollow-001/instruction.md) | 建筑与地球科学 | 视听融合 | **geo-tile-hollow-001**：Tool-conditioned audio-visual classification of 10 ceramic floor/patio tile tapping clips as solid bonded vs hollow debonded |
| [`ind-composite-tap-001`](tasks/ind-composite-tap-001/instruction.md) | 工业制造 | 视听融合 | **ind-composite-tap-001**：Spatial-acoustic NDT coin-tap inspection of an aircraft composite wing to classify 8 unmarked surface coordinates as solid bonded vs hollow/delaminated |
| [`ind-machine-fault-av-001`](tasks/ind-machine-fault-av-001/instruction.md) | 工业制造 | 视听融合 | **ind-machine-fault-av-001**：Audio-visual mechanical fault diagnosis from open-engine-bay 48 kHz real-camera footage with matched post-repair normal controls |
| [`ind-mig-welding-001`](tasks/ind-mig-welding-001/instruction.md) | 工业制造 | 视听融合 | **ind-mig-welding-001**：Audio-visual GMAW (MIG) welding arc diagnostics classifying 8 meter-cropped live welds across three instrumented arc-voltage regimes |
| [`ind-pulley-phase-001`](tasks/ind-pulley-phase-001/instruction.md) | 工业制造 | 视听融合 | **ind-pulley-phase-001**：Audio-visual rotary fault diagnostics to infer rotation direction, clicks-per-revolution harmonic order, lug trigger phase mod 72 deg, and instantaneous RPM across 5 strokes |
| [`music-erhu-silent-001`](tasks/music-erhu-silent-001/instruction.md) | 音乐与声学 | 静音视频 | **music-erhu-silent-001**：Silent fretless erhu visual-to-note transcription |
| [`music-guitar-rollingshutter-001`](tasks/music-guitar-rollingshutter-001/instruction.md) | 音乐与声学 | 静音视频 | **music-guitar-rollingshutter-001**：Silent guitar pitch sequence transcription from rolling-shutter string standing waves |
| [`music-guitar-tab-001`](tasks/music-guitar-tab-001/instruction.md) | 音乐与声学 | 静音视频 | **music-guitar-tab-001**：Silent guitar tablature across string changes and position shifts |
| [`music-guitar-tab-002`](tasks/music-guitar-tab-002/instruction.md) | 音乐与声学 | 静音视频 | **music-guitar-tab-002**：Silent classical guitar tablature with independent bass and melody |
| [`music-pen-click-song-001`](tasks/music-pen-click-song-001/instruction.md) | 音乐与声学 | 静音视频 | **music-pen-click-song-001**：Identify a tune from silent pen-button presses |
| [`music-penbeat-silent-001`](tasks/music-penbeat-silent-001/instruction.md) | 音乐与声学 | 静音视频 | **music-penbeat-silent-001**：Transcribe two-pen percussion from silent video |
| [`music-piano-silent-001`](tasks/music-piano-silent-001/instruction.md) | 音乐与声学 | 静音视频 | **music-piano-silent-001**：Silent acoustic piano visual-to-note transcription |
| [`music-piano-silent-002`](tasks/music-piano-silent-002/instruction.md) | 音乐与声学 | 静音视频 | **music-piano-silent-002**：Silent two-hand grand piano transcription from an oblique angle |
| [`music-piano-silent-003`](tasks/music-piano-silent-003/instruction.md) | 音乐与声学 | 静音视频 | **music-piano-silent-003**：Silent two-hand piano transcription across a change in accompaniment |
| [`music-polyphonic-av-001`](tasks/music-polyphonic-av-001/instruction.md) | 音乐与声学 | 视听融合 | **music-polyphonic-av-001**：Multi-instrument polyphonic audio-visual disentanglement and target-player chromatic pitch/rest binding across 10 string-quartet excerpts (48 kHz native mono mix, strict zero-face 2x2 grid) |
| [`music-ripple-song-001`](tasks/music-ripple-song-001/instruction.md) | 音乐与声学 | 静音视频 | **music-ripple-song-001**：Identify a song and its excerpt from silent water ripples |
| [`music-ripple-song-002`](tasks/music-ripple-song-002/instruction.md) | 音乐与声学 | 静音视频 | **music-ripple-song-002**：Identify a song and its excerpt from silent water ripples |
| [`phys-balloon-count-001`](tasks/phys-balloon-count-001/instruction.md) | 物质科学 | 视听融合 | **phys-balloon-count-001**：Count the objects |
| [`phys-balloon-count-002`](tasks/phys-balloon-count-002/instruction.md) | 物质科学 | 视听融合 | **phys-balloon-count-002**：Count the objects |
| [`phys-balloon-count-003`](tasks/phys-balloon-count-003/instruction.md) | 物质科学 | 视听融合 | **phys-balloon-count-003**：Account for the balls |
| [`phys-chladni-video-001`](tasks/phys-chladni-video-001/instruction.md) | 物质科学 | 静音视频 | **phys-chladni-video-001**：Ordering 8 Full-HD live vibrating copper-plate Chladni standing-wave video clips by strictly ascending resonant excitation frequency (534 Hz to 4828 Hz) |
| [`phys-fluid-flow-001`](tasks/phys-fluid-flow-001/instruction.md) | 物质科学 | 静音视频 | **phys-fluid-flow-001**：Non-monotonic heater wall-temperature inversion across 6 textbook pool-boiling phase-transition regimes (nucleate -> CHF -> transition -> Leidenfrost film boiling) |
| [`phys-focus-distance-001`](tasks/phys-focus-distance-001/instruction.md) | 物质科学 | 静音视频 | **phys-focus-distance-001**：Estimate three horizontal distances |
| [`phys-hidden-prop-av-001`](tasks/phys-hidden-prop-av-001/instruction.md) | 物质科学 | 视听融合 | **phys-hidden-prop-av-001**：Joint audio-visual hidden liquid fill-fraction inversion across 7 mid-pour clips into 3 opaque vessels of differing heights and cavity geometries (48 kHz native acoustics) |
| [`phys-honeycomb-pressure-001`](tasks/phys-honeycomb-pressure-001/instruction.md) | 物质科学 | 专业多图 | **phys-honeycomb-pressure-001**：Recover paired pressure measurements from a buckled elastomeric honeycomb |
| [`phys-photoelastic-stress-001`](tasks/phys-photoelastic-stress-001/instruction.md) | 物质科学 | 静音视频 | **phys-photoelastic-stress-001**：Ordering 8 shuffled crossed-polarizer photoelastic macro samples of a V-notched beam by strictly ascending applied bending load |
| [`phys-pour-volume-001`](tasks/phys-pour-volume-001/instruction.md) | 物质科学 | 静音视频 | **phys-pour-volume-001**：Silent visual liquid flow-rate integration and hidden poured water mass estimation |
| [`phys-pour-volume-002`](tasks/phys-pour-volume-002/instruction.md) | 物质科学 | 静音视频 | **phys-pour-volume-002**：Estimate the volume of water poured into a cup from a silent video |
| [`phys-windtunnel-wake-001`](tasks/phys-windtunnel-wake-001/instruction.md) | 物质科学 | 静音视频 | **phys-windtunnel-wake-001**：Inverting hidden upstream airfoil aerodynamic configuration and stall state from occluded wind-tunnel downstream smoke wakes |
| [`sport-badminton-tension-001`](tasks/sport-badminton-tension-001/instruction.md) | 竞技体育 | 视听融合 | **sport-badminton-tension-001**：Ordering 7 live indoor badminton smash audiovisual clips by strictly ascending racket string tension (11 lbs to 31 lbs) |
| [`sport-cueball-leave-001`](tasks/sport-cueball-leave-001/instruction.md) | 竞技体育 | 静音视频 | **sport-cueball-leave-001**：High-speed continuous cue-ball spin positioning and final resting (x, y) prediction from mid-approach truncated pro snooker shots |
| [`sport-snooker-multicushion-001`](tasks/sport-snooker-multicushion-001/instruction.md) | 竞技体育 | 静音视频 | **sport-snooker-multicushion-001**：Early-truncated real-match snooker shot outcome prediction (6 pockets + miss) |
| [`sport-tennis-serve-001`](tasks/sport-tennis-serve-001/instruction.md) | 竞技体育 | 视听融合 | **sport-tennis-serve-001**：Early-truncated Full-HD (1920x980) real indoor tennis serve video + 48kHz native court audio predicting Hawk-Eye far-court bounce coordinates before ball landing |
| [`trans-f1-speed-001`](tasks/trans-f1-speed-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-f1-speed-001**：First-person race car visual odometry instantaneous speed estimation |
| [`trans-fpv-heading-001`](tasks/trans-fpv-heading-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-fpv-heading-001**：First-person fixed-wing FPV 3D visual odometry cumulative heading integration |
| [`trans-rail-speed-001`](tasks/trans-rail-speed-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-rail-speed-001**：Estimate five trackside radar speed readings from passing trains with known gauge and two reference passes |
| [`trans-rally-speed-001`](tasks/trans-rally-speed-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-rally-speed-001**：Monocular instantaneous vehicle speed on two unpaved rally stages |
| [`trans-rally-speed-002`](tasks/trans-rally-speed-002/instruction.md) | 交通与航空航天 | 静音视频 | **trans-rally-speed-002**：Monocular instantaneous vehicle speed on a continuous mountain rally stage |
| [`trans-rover-slip-001`](tasks/trans-rover-slip-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-rover-slip-001**：Match rover wheel motion to instrumented slip records |
| [`trans-uav-gravity-accel-001`](tasks/trans-uav-gravity-accel-001/instruction.md) | 交通与航空航天 | 静音视频 | **trans-uav-gravity-accel-001**：Monocular uncalibrated UAV gravity-anchored 3D metric horizontal acceleration inversion across 10 indoor flight clips (EuRoC MAV Vicon + IMU ground truth) |

</details>

## 数据溯源与许可声明

- **代码与评测框架许可：** 本仓库的评测脚本、任务配置与文档采用 [MIT License](LICENSE) 开源。
- **学术研究用途：** 本基准（`v0.1`）仅供非商业学术研究与模型评测使用，禁止用于商业分发或模型训练集摄入。
- **素材来源与版权：** 每道任务的 `task.toml` 均明确记录了 `source_platform`、`source_id` 与 `source_license`。原创实拍及合成任务采用 `CC-BY-4.0`；源自公开学术数据集（Zenodo、HuggingFace、ETH3D、TUM RGB-D、NIST 等）的任务遵循原数据集开源协议；源自 YouTube / Bilibili 等公开视频平台的片段版权归原作者所有，仅作学术评测引用。如版权方有任何异议，请通过 [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new) 联系我们，我们将第一时间核实并移除。

## 引用方式

如您在研究中使用了 Vision's Last Exam (VLE)，欢迎引用：

```bibtex
@misc{vle2026,
  title        = {Vision's Last Exam (VLE): A Native Multimodal Benchmark for Superhuman Visual Intelligence},
  author       = {Vision's Last Exam (VLE) Contributors},
  year         = {2026},
  version      = {v0.1.0},
  howpublished = {\url{https://github.com/vision-last-exam/vision-last-exam}}
}
```

## 参与贡献

**Vision's Last Exam** 长期欢迎社区贡献新任务（`[Task]`）、修复现有题目（`[Fix]`）或参与评审与评测基建。

### 共同作者与公开署名规则

- **Paper 署名截止时间：** **2027 年 1 月 10 日 12:00（北京时间 / UTC+8）前提交**、通过审核合入 `main` 并最终入选正式发布版本的高质量贡献，可计入本次 Paper 署名统计（不接受卡点占坑草稿）。
- **Paper 共同作者资格（满足任一路径）：**
  - **新任务贡献：** 累计 **`>= 3.0` 分（至少 3 道多样化独立原创任务）**——独立任务 `1.0` 分/道，同源变体 `0.25` 分/道且单数据源全局上限 `1.5` 分，多人合著按人数平分。
  - **领域专家与专项共建：** 如您具备深厚的学科领域知识，或希望系统性贡献某一 Domain / 专题方向的征题、审题或核心评测基建，欢迎通过 [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new/choose) 或下方社区渠道直接联系我们沟通深度合作与署名方式。
- **截止时间后的持续贡献：** 2027 年 1 月 10 日 12:00 之后的有效贡献继续开放合入，计入 **GitHub（README `Open-Source Contributors` / Release Notes / `CITATION.cff`）与公开 Blog 的 Contributor 名单**，不再纳入本次 Paper 署名。
- **高质量收录生效：** 积分与论文署名仅面向本人参与设计提交、通过 `2 / 2` 审题合入 `main` 并最终纳入正式发布版本的高质量任务。

### 参与方式与规范文档

- **提交新任务（`[Task]`）：** 遵循 `1 PR = 1 Task`，满足 4 大题目设计标准（定位与原创性、超人难度与前沿模型未饱和、闭合 `Solvability Reason`、防作弊与严谨判分）；通过 `2 / 2` 审题后先合入 `v0.2` 预发布分支，经全量评测与终审筛选后统一合入 `main` 发布。
- **修复现有任务（`[Fix]`）：** 不改冻结 `v0.1` 素材与真值的同类修复打包为单个 PR；涉及可解性、标定或重做的建议请通过 [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new/choose) 归入 `v0.2`。
- **详细文档：** [提交流程、工程规范与完整署名细则](docs/CONTRIBUTING_zh.md)（[English](docs/CONTRIBUTING.md)） · [题目设计与验收标准](docs/TASK_DESIGN_zh.md)（[English](docs/TASK_DESIGN.md)） · [编程 Agent 规范](AGENTS.md)

## 作者与贡献者

- **Project Leads：** [Tongxu Luo](https://github.com/tongxuluo)、[Jiaxi Bi](https://github.com/bijiaxihh)、[Rongsheng Wang](https://github.com/WangRongsheng)、[Ke Ji](https://github.com/1KE-JI)、[Fan Bu](https://github.com/ciwei6107563)、[Yihang Du](https://github.com/YihDu)
- **Core Contributors (Alphabetized)：** Zhe Cao, Yuxin Chen, Jingyuan Hu, Zilong Huang, Tianjie Ju, Ziran Li, Aiden Lin, Siqi Rao, Jiaming Wang, Minghao Wu, Longtai Xie, Fei Xiong, Chenming Xu, Ziang Ye, Ruijie Zhang, Zijing Zhang, Guo Zhu, Qiming Zhu, Wenting Zou
- **Open-Source Contributors：** [@2018cx](https://github.com/2018cx)、[@DjangoJungle](https://github.com/DjangoJungle)、[@jweihe](https://github.com/jweihe) _（随 PR 合入持续更新）_
- **Corresponding Authors：** Xierui Song, David Tang, Benyou Wang

## 社区

欢迎大家来到 **Vision's Last Exam** 开源社区！你可以在这里找到我们 👇

- **官方网站：** https://vision-last-exam.github.io/
- **榜单：** https://vision-last-exam.github.io/leaderboard/
- **GitHub：** https://github.com/vision-last-exam/vision-last-exam
- **X（推特）：** https://x.com/kuro_xiro/status/2135800386695176261
- **小红书：** https://xhslink.com/o/AOYCCyjJz03
- **论文：** Coming soon

加入我们的开发者微信群：

<p align="center">
  <img src="media/community/vle-weixin-group.jpg" width="300" alt="Vision's Last Exam 开发者社区微信群二维码">
</p>

> 二维码会周期性失效并在本 README 中更新——当前这张有效期至 12 月 31 日。若已过期，欢迎提 Issue 提醒我们更换。

欢迎大家讨论任何大模型相关的问题！分享行业 insights！交流社区开源项目！

本群 🈲 **发布广告、招聘信息等**，需要发布社区合作、活动通知或其他推广内容，请先私信群主与管理员确认。

👏 社区面向开发者**长期开放任务贡献**，参与方式与署名说明详见 [docs/CONTRIBUTING_zh.md](docs/CONTRIBUTING_zh.md)，项目 git clone 地址：`git clone https://github.com/vision-last-exam/vision-last-exam`。
