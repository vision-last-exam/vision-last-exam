> **[PREVIEW / 未发布预览稿]** 本文档为审阅与预览版本，尚未合入 `main` 分支正式生效；部分细则（如共同作者积分阈值等）将在维护团队最终定稿后正式发布。
>
> **语言 / Language:** **中文** | [English](CONTRIBUTING.md)

# 参与贡献 Vision's Last Exam (VLE)

Vision's Last Exam (VLE) 长期欢迎研究者与各领域专家贡献高难度多模态任务、修复现有任务缺陷或改进评测基建。

## 核心准则（Golden Rules）

1. **对提交内容负全责（拒绝未验证的 AI Slop）：** 欢迎使用编程 Agent 辅助编写脚手架与测试，但任务设计、物理/领域可解性验证、题面定稿及 PR/Issue 说明必须由真人把关，并在 PR 模板中如实披露 AI 辅助情况。未经人工核实的自动化扫库刷单 Issue/PR 将被直接关闭。
2. **保持勾选 `Allow edits by maintainers`：** 从 Fork 仓库提 PR 时请保持右侧栏该选项开启，方便维护者顺手推送微小的格式或元数据修正，加快合入。
3. **新题单题单 PR（`1 PR = 1 Task`），老题同类修复打包提交：**
   - 新增任务严格遵循 **1 个 PR 只提交 1 道新题**，且不得混改已有题目或仓库外层脚本。
   - 针对现有任务的同类机械性评测脚本或元数据修复，请按缺陷类别打包为**单个 `task-fix` Issue / PR**，请勿拆分为大量单题 Issue 或 PR。
4. **原创性与利益冲突披露：** 不接受商业数据标注商代写或付费买断的任务。如有机构利益关联请如实说明；任务合入后，请作者在目标版本正式发布前保持可联系，以便配合复核评测中的边界问题。

---

## 1. 贡献新任务（`new-task`）

可直接提交 PR（若希望在动手做题前先确认选题方向，也可先提 Issue 讨论）。

### 1.1 目录结构契约（Harbor 1.4）

每道题位于 `tasks/<domain-prefix>-<slug>-<3位数字>/`（例如 `tasks/phys-interferogram-phase-001/`），顶层**仅允许**以下文件与目录：

```text
tasks/<domain-prefix>-<slug>-<nnn>/
├── task.toml              # Harbor 1.4 配置与 [metadata] 分类/溯源信息
├── instruction.md         # 自包含题面（明确 /workspace/... 路径、输出格式与满分阈值）
├── NOTICE                 # 可选：第三方开源素材署名与许可证声明
├── environment/
│   ├── Dockerfile         # 跨架构容器构建脚本（仅构建环境与拷贝 assets/）
│   └── assets/            # 未压缩的原始任务媒体（Git 直存总大小 <= 30 MiB）
├── solution/
│   └── solve.sh           # 参考解法（Oracle），运行后必须稳定得 1 分
├── tests/
│   ├── test.sh            # 离线判分入口，写出 /logs/verifier/reward.txt 与 report.json
│   ├── evaluate.py        # 100% 离线确定性二值 {0, 1} 判分脚本
│   └── gt.json            # 客观真值文件（如 gt.json 或 gt_masks/，严禁拷入 environment/）
└── authoring/             # 可选：真值推导/标定脚本、素材出处笔记、前沿模型盲测记录
```

- `environment/` 下仅允许 `Dockerfile` 与解压后的 `environment/assets/`，**禁止**提交 `.zip / .tar / .7z / .rar` 压缩包，**禁止**在 `assets/` 文件名中出现 `gt`、`ground_truth`、`answer`、`solution`。
- `Dockerfile`、`solution/solve.sh`、`tests/test.sh` 必须使用 **Linux `LF` 换行符**（禁止 Windows `CRLF`）。

### 1.2 `task.toml` 字段与资源边界规范

- **顶层与 `[task]`：**
  - `schema_version = "1.4"`
  - `artifacts = [{ source = "/workspace/answer.json", destination = "answer.json" }]`（至少声明 1 个输出产物）
  - `[task].name = "vle/<task-id>"`（与目录名完全一致），`version = "0.1.0"`（SemVer），非空 `description` 与非空列表 `keywords`。
- **12 个领域前缀与 `[metadata].domain` 精确对应表（字符串须逐字一致）：**

| 目录前缀 | `[metadata].domain` 必填值 | 目录前缀 | `[metadata].domain` 必填值 |
| :--- | :--- | :--- | :--- |
| `phys` | `"D01 Physical Sciences"` | `sport` | `"D07 Competitive Sports"` |
| `med` | `"D02 Clinical Medicine"` | `game` | `"D08 Games & Magic"` |
| `bio` | `"D03 Life Sciences & Agri-Food"` | `music` | `"D09 Music & Acoustics"` |
| `ind` | `"D04 Industrial Engineering"` | `art` | `"D10 Arts & Media"` |
| `geo` | `"D05 Civil & Earth Sciences"` | `comm` | `"D11 Human Communication"` |
| `trans` | `"D06 Transportation & Aerospace"` | `forensics` | `"D12 Forensics & Authentication"` |

- **能力、模态与隐私枚举：**
  - `[metadata].capability`：`"I. Micro-Perception"` | `"II. Hyper-Capacity"` | `"III. Super-Decoding"`
  - `[metadata].modality` 及必填媒体参数：
    - `"silent_video"`：`audio_removed = true`，必填 `video_resolution = "宽x高"`、`video_fps`、`video_duration_sec`（单视频题须与实际文件一致）；
    - `"audio_visual"`：`audio_removed = false`，必填 `video_resolution = "宽x高"`、`video_fps`、`video_duration_sec`；
    - `"multi_image"`：必填 `image_count`、`image_resolution`。
  - `[metadata].face_policy`：默认 `"strict_zero_face"`（特殊任务可选 `"face_required_physiological"`、`"public_video_exception"`、`"public_speech_exception"`、`"public_broadcast_exception"`、`"public_film_exception"`）。
  - **出处与判分说明（均不可为空）：** `source_platform`、`source_id`、`source_license`（须为允许再分发或学术研究许可的明确协议，禁止填 `unknown / none / tbd / proprietary / all rights reserved`）、`reward_rule`。
- **容器资源与超时允许范围：**
  - `[agent].timeout_sec`：`300 .. 10800`
  - `[environment]`：`build_timeout_sec` (`60 .. 1800`)、`cpus` (`1 .. 8`)、`memory_mb` (`1024 .. 16384`)、`storage_mb` (`1024 .. 20480`)、`workdir = "/workspace"`、`network_mode = "public"`（Harbor 调度器兼容要求；断网隔离由外部评测沙盒强制执行）
  - `[verifier].timeout_sec`：`10 .. 600`

### 1.3 媒体体积、防泄密与代码规范

- **30 MiB 媒体分流：**
  - 单题媒体总大小 **`<= 30 MiB`**：直接提交未压缩文件至 `environment/assets/`（不使用 Git LFS）。
  - 单题媒体总大小 **`> 30 MiB`**：在 PR 中联系维护者将大文件上传至官方 Hugging Face 数据集 [`vision-last-exam/vle-assets`](https://huggingface.co/datasets/vision-last-exam/vle-assets)，并在 `environment/Dockerfile` 构建阶段下载并校验 SHA256。
- **元数据清洗与音轨要求：**
  - 所有视频、独立音频与图片必须彻底清除来源 URL、原始视频号（如 `BV1...`）、标题、GPS 坐标及 EXIF/PNG 文本块（推荐 `exiftool -all= ` / `ffmpeg -map_metadata -1`）。
  - `silent_video` 或 `audio_removed = true` 的任务必须为 **0 音轨**（不得残留静音轨或独立音频文件）。
- **`Dockerfile` 可移植性：** 禁止写死 `FROM --platform=...`（需同时兼容 `x86_64` 与 `arm64`），禁止锁死 `apt-get install pkg=version` 具体小版本号，禁止出现任何指向 `solution/` 或 `tests/` 的引用。
- **题面与判分严格对齐（二值 `{0, 1}` 离线判分）：**
  - `instruction.md` 必须写明 `/workspace/...` 输入输出路径，并完整披露 `tests/evaluate.py` 中执行的所有数值容差、JSON 字段类型、单位、坐标系及边界规则；**示例 JSON 中严禁使用真实真值数字**（请用 `<number>` 等占位符）。
  - `tests/test.sh` 与 `tests/evaluate.py` 必须同时写出 `/logs/verifier/reward.txt`（仅允许 `0` 或 `1`）和 `/logs/verifier/report.json`（连续误差指标仅写入 `report.json`）；**严禁生成 `reward.json`**。
  - `tests/evaluate.py` 必须 **100% 离线确定性运行**（严禁导入 `requests / urllib / httpx / socket / openai / anthropic / google / litellm` 等网络或大模型库），且面对缺文件、非法 JSON、异常字段类型或非预期 key 时必须安全退出（`exit 0` 并记 `reward = 0`），不得抛出未捕获异常导致评测崩溃。

### 1.4 提交 PR 前的本地必跑自检

在仓库根目录执行以下两条检查并确保全部通过（`0 errors`）：

```bash
# 1. 静态结构、task.toml、代码安全与音视频/图片防泄密检查
python3 scripts/validate_tasks.py tasks/<task-id>

# 2. Harbor 官方容器沙盒验证（oracle 必得 1.0，nop 必得 0.0）
harbor run -p tasks/<task-id> --agent oracle
harbor run -p tasks/<task-id> --agent nop
```

同时建议至少用 1～2 个前沿多模态模型在断网条件下实测，把失败模式分析或日志摘要附在 PR 说明（或 `authoring/`）中，证明题目确实考察了模型的真实视觉短板而非题面歧义。

---

## 2. 修复现有任务（`task-fix`）

`v0.1`（**122 道题**，目录指纹锁定于 `registry.json`）为已冻结的评测基线。

- **允许进 `v0.1.x` 的修复（`task-fix`）：** 确定性评测脚本防崩溃加固、浮点/类型边界缺陷修复、元数据修正、或在不改变原题判分逻辑与真值前提下补齐题面漏写的容差说明。
- **归入 `v0.2` 批次处理的修订：** 涉及补充标定参照物、更换音视频素材、改变原出题人设定的判分标准、或淘汰欠定题目的建议，请在 Issue 中讨论追踪，统一在 `v0.2` 版本修订，以保持 `v0.1` 历史榜单分数的可比性。
- **打包提交原则：** 跨多道老题的同类机械性修复请合并为 **1 个 `task-fix` PR** 并关联对应 Issue（如 `Fixes #123`），请勿提交改变原题设计意图的投机性微改 PR。

---

## 3. 双人审题流程与版本发布节奏

1. **自动 CI 门禁：** PR 提交或更新后自动运行静态校验（`Validate Harbor tasks & registry`）与容器沙盒验证（`Harbor Oracle & Nop Validation`，基于 `harbor==0.31.0`），并生成置顶概览卡片。**CI 全绿之前不会分配或打扰审题人**。
2. **双人学科审题（`2 / 2` Approvals）：** CI 通过后，队列机器人自动标记 `waiting-on-reviewer`，并按 `.github/reviewers.toml` 学科路由表指派 **2 位独立 Reviewer** 核查物理/领域可解性、真值溯源、防作弊与题面一致性。集齐 **2 位 Reviewer 对当前最新 commit 的 Approve** 后自动转为 `ready-to-merge`，由维护者通过 `Squash and merge` 合入 `main`。
3. **持续合入与按批发布（Batched Releases）：** 日常通过双人审核的新题持续合入 `main`（进入 `v0.2+` 候选池），攒够版本批次后统一开展全模型增量评测、锁定 `registry.json`、发布正式 GitHub Release 并刷新榜单。

---

## 4. 分层贡献机制与署名规则

VLE 设立**“任务与数据（Task & Data）”**与**“工程与审题（Engineering & Domain Review）”**双赛道，按实际入选正式 Release 的贡献实行三层署名激励：

### 4.1 三层署名阶梯

| 层级 | 认定标准（预览草案） | 署名与权益 |
| :--- | :--- | :--- |
| **Tier 1：社区贡献者（Release Contributor）** | 合入有效的 `task-fix` 审计修复、评测基建改进，或有 `1` 道新题入选正式发布版本（`v0.2+`） | 列入对应版本 GitHub Release 致谢名单、仓库 `CITATION.cff` 引用账本及项目官网 Contributors 名单 |
| **Tier 2：论文与版本共同作者（Paper & Release Co-Author）** | 在目标版本截稿前累计达到 **`>= 2.0` 个有效任务积分**（或实质性承担核心评测管线开发）：<br>• 每道通过双人盲审并**最终入选正式 Release** 的独立原创高难任务计 **`1.0` 分**；<br>• 基于同一原始素材/同一判分脚手架派生的同源变体题按 **`1/3` 分（`0.33` 分）** 折算；<br>• 多人合著单题的，积分在合著者间均分 | 获得后续技术报告 / 正式论文及对应版本发布的 **Co-author（共同作者）** 署名资格（作者顺位按有效积分、题目质量与分析贡献综合排序；贡献者也可自愿选择仅列入致谢） |
| **Tier 3：学科审题人与资深共同作者（Domain Reviewer & Senior Co-Author）** | • 持续贡献高质量任务的作者可受邀加入 `.github/reviewers.toml` 担任**学科审题人 / 领域负责人（Domain Reviewer / Area Lead）**；<br>• 组织并指导课题组学生批量贡献入选任务、且参与论文审阅定稿的实验室负责人（PI），可提前联系核心团队申请 **Senior Co-Author** | 享有更高顺位的共同作者署名权重、版本准入评审投票权与领域方向规划权 |

### 4.2 共同作者资格与学术诚信硬条款

1. **以正式 Release 收录为准（非 Merge 即锁死）：** 贡献积分仅在任务**正式随 Release 发布**时生效。已合入 `main` 的任务若在全量模型评测或复核中被发现存在真值错误、隐藏捷径（Reward Hacking）、版权瑕疵或违反下述诚信条款，维护团队有权在发版前将其移出并撤回对应积分。
2. **基准独占性（Exclusivity）：** 提交至 VLE 的任务（无论审核中或已合入）**不得**同时投递或已收录于任何其他公开评测基准、公开数据集、RL 训练环境或商业售卖题库中。若基于同一公开科学数据设计了与现有工作完全不同的新问题，须在 PR 中主动说明关联与差异。
3. **合入后维护与失败归因义务（Post-Merge Commitment）：** 作为 Co-author 的必要条件，作者须在目标版本发布及论文截稿前保持可联系（建议在 PR 中保留有效联系方式）：
   - **维护修补：** 配合修复全量评测中暴露的容器环境、题面歧义或判分边界问题；
   - **失败轨迹归因：** 协助阅读前沿模型在自己题目上的失败轨迹（Trajectory），确认模型失分源于真实视觉能力瓶颈而非环境/判分瑕疵，并配合撰写论文案例分析。若多次联系无果，项目组保留将该题移出正式版的权利。
4. **禁止数据外包商与隐瞒利益冲突：** 不接受商业数据标注商代写或受雇买断的任务；严禁在仓库外公开泄露题目的参考答案、真值或判分细节。隐瞒利益冲突或破坏基准公正性的行为将直接取消收录与署名资格。
