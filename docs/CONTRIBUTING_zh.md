> **语言 / Language:** **中文** | [English](CONTRIBUTING.md)

# Contributing to Vision's Last Exam (VLE)

感谢您关注并参与 **Vision's Last Exam (VLE)**。本文档说明提交流程、工程规范、审题机制与署名规则；题目设计与验收标准见 [docs/TASK_DESIGN_zh.md](TASK_DESIGN_zh.md)。如有疑问，欢迎提交 [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new/choose)。

## 基本准则

- **提交者责任与 AI 披露。** 允许使用编程 Agent 辅助编写脚手架与测试，但任务设计、可解性验证、题面定稿及 PR/Issue 说明须由提交者本人审核确认，并在 PR 表单中如实披露所使用的 AI 工具。为保障审题效率，未经人工核实的自动化扫库 Issue 或 PR 将被关闭。
- **启用 `Allow edits by maintainers`。** 从个人 Fork 提交 PR 时，请保持右侧栏该选项处于开启状态（如平台提供），以便维护者在合入前直接协助处理格式修订或细微调整。
- **保持 PR 范围单一与标题规范。** 新增任务须遵循单题单 PR（`1 PR = 1 Task`）原则，不得同时修改现有任务或仓库外层文件；针对现有任务的同类机械性修复应合并为单个 `task-fix` PR 提交，请勿拆分为大量单题 PR。PR 标题建议统一前缀：`[Task] <task-id>: <简述>`、`[Fix] <范围>: <简述>` 或 `[Infra] <简述>`。
- **原创性与利益冲突声明。** 本项目不接收商业数据标注机构代写或买断的任务；如存在机构或商业利益关联，请在 PR 中事先声明。

## 1. 提交新任务

可直接提交 Pull Request；如需提前确认选题方向与范围，亦可先提交 Idea Issue。提交前请先查阅 `tasks/` 目录及当前 Open PR，避免 `<task-id>` 命名冲突。

### 题目设计与验收标准摘要（完整细则与案例见 [docs/TASK_DESIGN_zh.md](TASK_DESIGN_zh.md)）

审题人将在 CI 通过后按 **4 个维度** 评估新任务，动手造题前请先确认满足以下核心要求：

- **定位准确与原创性：** 准确归类 Domain（开拓 12 域之外的新领域请先提交 `[Idea]` Issue）与 Capability（微感知 / 超容量 / 超解码），核心视觉瓶颈须具实质新意，不接收同质化变体。
- **难度门槛、简洁输出与前沿自测：** 超越允许不限时慢放与逐帧查看的人类观察者上限，难度须源自核心视觉/物理瓶颈而非“百里错一”式全对堆叠、十余项派生汇总字段或苛刻格式/容差陷阱（`§2.3`）；需在**断网且支持代码执行的 Agent 环境**（非无代码纯对话 API）下至少自测 **1 个主流前沿模型**（GPT / Claude / Gemini / Qwen 等均可）并汇报结果（多子题须披露逐题 `X/N`）。强烈鼓励展示视觉或推理失分（`reward = 0`），但若模型解出且作者认为题目质量高，仍欢迎说明理由后提交，由审题人与维护者评估。
- **理论可解与客观真值：** 断网下仅凭 `/workspace/` 素材与 `instruction.md` 存在闭合推理链路，真值来自独立客观测量；**PR 必交 3–4 句 `Solvability Reason`**（写清信息源、提取方法、唯一性与容差依据）。
- **防作弊与判分严谨性：** 零泄露、随机打乱样本标签顺序（纯文本无视觉基线 `0` 分，离散题随机猜测通过率 `< 5%`）；判分脚本严格二值 `{0, 1}`，不得提前 `round()` 翻转边界，拒收缺项、重复键、去空白键冲突与多余映射，畸形输入退出 `0` 并输出 `reward = 0`。

### 目录结构（Harbor 1.4）

请参照仓库现有示例任务组织目录（音视频任务见 [tasks/art-av-desync-001/](../tasks/art-av-desync-001/)，静音视频任务见 [tasks/art-camera-revisit-001/](../tasks/art-camera-revisit-001/)）。目录命名为 `tasks/<领域前缀>-<简短英文名>-<3位数字>/`，顶层仅允许包含以下条目：

```text
tasks/<domain>-<slug>-<nnn>/
├── task.toml          # Harbor 1.4 配置与元信息
├── instruction.md     # 完整题面（明确 /workspace/... 路径、输出格式与判分标准）
├── NOTICE             # 可选：第三方开源素材的署名与许可原文
├── environment/
│   ├── Dockerfile     # 镜像构建脚本与 assets/ 复制，末尾保留 CMD ["sleep", "infinity"]
│   └── assets/        # 未压缩输入媒体（<= 30 MiB 直接提交至 Git；超限方案见下文）
├── solution/
│   └── solve.sh       # 参考解（可调用同目录辅助脚本），运行后须稳定获得 1 分
├── tests/
│   ├── test.sh        # 离线判分入口，写出 /logs/verifier/reward.txt 与 report.json
│   ├── evaluate.py    # 离线确定性二值 {0, 1} 判分脚本
│   └── gt.json        # 真值文件（亦可为 masks/ 等目录，严禁放入 environment/）
└── authoring/         # 可选：标定脚本、数据溯源记录与前沿模型实测日志
```

- `environment/` 目录下仅允许放置 `Dockerfile` 与解压后的 `assets/`；禁止提交 `.zip`、`.tar`、`.7z`、`.rar` 等压缩归档文件，`assets/` 内文件名不得包含 `gt`、`ground_truth`、`answer`、`solution` 等敏感字段。
- `Dockerfile`、`solution/solve.sh`、`tests/test.sh` 须统一使用 Linux `LF` 换行符。建议在 `solve.sh` 与 `test.sh` 中沿用示例任务的 `VLE_WORKSPACE_DIR`、`VLE_LOG_DIR`、`VLE_PYTHON` 环境变量默认值，以支持本地免容器验证。

### `task.toml` 必填约束

CI 将对以下字段与取值范围进行严格校验：

- 顶层：`schema_version = "1.4"`，且 `artifacts` 至少声明一项输出路径（如 `/workspace/answer.json`）。
- `[task]`：`name = "vle/<task-id>"`、SemVer 格式 `version`、非空 `description` 与非空 `keywords`。
- `[metadata].domain` 须与目录前缀逐字对应：

| 前缀 | `[metadata].domain` | 前缀 | `[metadata].domain` |
| :--- | :--- | :--- | :--- |
| `phys` | `"D01 Physical Sciences"` | `sport` | `"D07 Competitive Sports"` |
| `med` | `"D02 Clinical Medicine"` | `game` | `"D08 Games & Magic"` |
| `bio` | `"D03 Life Sciences & Agri-Food"` | `music` | `"D09 Music & Acoustics"` |
| `ind` | `"D04 Industrial Engineering"` | `art` | `"D10 Arts & Media"` |
| `geo` | `"D05 Civil & Earth Sciences"` | `comm` | `"D11 Human Communication"` |
| `trans` | `"D06 Transportation & Aerospace"` | `forensics` | `"D12 Forensics & Authentication"` |

  *(如需开拓上述 12 域之外的新 Domain，请先提交 `[Idea]` Issue 与维护者确认新前缀并注册至校验表后再提 PR。)*

- `[metadata].capability`：取值为 `"I. Micro-Perception"`、`"II. Hyper-Capacity"` 或 `"III. Super-Decoding"`。
- `[metadata].modality` 与 `audio_removed`（所有模态均须提供布尔值 `audio_removed`）：
  - `"silent_video"`：`audio_removed = true`，并填写 `video_resolution`（`"WIDTHxHEIGHT"`）、`video_fps`、`video_duration_sec`。
  - `"audio_visual"`：`audio_removed = false`，并填写上述三项视频字段。
  - `"multi_image"`：`audio_removed = true`（必填布尔值），并填写 `image_count` 与 `image_resolution`。
- `[metadata]` 溯源与判分必填字段：`source_platform`、`source_id`、`source_license`、`reward_rule` 均不得为空。
- `[metadata].face_policy`：默认 `"strict_zero_face"`；确因任务需求保留人脸特征时，请在 PR 中说明理由，并选用 `"face_required_physiological"`、`"public_video_exception"`、`"public_speech_exception"`、`"public_broadcast_exception"` 或 `"public_film_exception"`。
- 资源与超时限制：`agent.timeout_sec`（`300..10800`）、`environment.build_timeout_sec`（`60..1800`）、`cpus`（`1..8`）、`memory_mb`（`1024..16384`）、`storage_mb`（`1024..20480`）、`workdir = "/workspace"`、`network_mode = "public"`（Harbor 调度器兼容要求，实际评测断网由外部沙盒实施）、`verifier.timeout_sec`（`10..600`）、可选 `verifier.environment_mode`（默认 `"shared"`，可选 `"separate"`）。

### 媒体托管、许可规范与判分要求

- **30 MiB 媒体分流机制（按单道新任务 `environment/assets/` 总大小计算，`v0.1` 冻结任务豁免）：**
  - `<= 30 MiB`：未压缩媒体直接置于 `environment/assets/` 随 Git 提交，不使用 Git LFS。
  - `> 30 MiB`：请勿将大文件提交至 Git。登录个人免费 Hugging Face 账号后执行以下命令：
    ```bash
    pip install -U huggingface_hub && hf auth login   # 每台设备首次登录一次即可
    python3 scripts/stage_large_assets.py tasks/<task-id> /path/to/local_media_dir --write-dockerfile
    ```
    脚本将自动向 [`vision-last-exam/vle-assets`](https://huggingface.co/datasets/vision-last-exam/vle-assets) 发起 HF Dataset PR，替换 `environment/Dockerfile` 中原有的 `COPY assets/...` 指令，并写入固定 40 位 commit SHA 下载地址及 `sha256sum -c` 完整性校验（如确需同时保留本地小文件与远程大文件，请附加 `--keep-local-copy`）。请将原始大文件置于仓库外的本地目录，或在上传完成后从 `environment/assets/` 中移除已托管文件，避免误提交至 Git。该流程无需事先联系维护者；运行 `harbor run` 时镜像将在构建阶段自动下载并校验素材，评测阶段保持离线执行。提交 GitHub PR 时请将脚本输出的 HF PR 链接填入 PR 描述。
- **素材许可与版权下架：**
  - 原创采集素材填写 `"Original-Capture-CC-BY-4.0"`；开源科学或公共数据集（Zenodo、Wikimedia、Hugging Face 等）填写具体许可协议（如 `"CC-BY-4.0"`、`"CC0-1.0"`、`"MIT"`）并在 `NOTICE` 中保留署名与协议原文；去标识化的学术评测片段填写 `"YouTube-Standard-Academic-Research"` 或 `"Bilibili-Academic-Research"`。
  - 不接受 `unknown`、`unconfirmed`、`none`、`tbd`、`proprietary`、`all rights reserved` 等无效声明。权利人如有版权或隐私异议，可通过 Issue 表单申请核实与下架。
- **元数据脱敏与脚本规范：**
  - 须清除所有音视频与图像中的来源 URL、视频标识（如 `BV1...`）、标题、GPS 坐标及 EXIF/PNG 文本块（可使用 `exiftool -all=` 或 `ffmpeg -map_metadata -1`）。
  - `silent_video` 或 `audio_removed = true` 任务不得包含任何音频轨道或独立音频文件。
  - `Dockerfile` 禁止声明 `FROM --platform=...`、禁止锁定 `apt-get install pkg=version` 具体版本号，且不得引用 `solution/` 或 `tests/` 目录。
  - `instruction.md` 须完整陈述 `evaluate.py` 中执行的所有容差、单位、坐标系与边界规则；JSON 示例中应使用 `<number>` 等占位符，请勿填入真实真值。
  - `evaluate.py` 在断网环境下运行，禁止导入任何网络请求或大模型 SDK 库，且禁止生成 `reward.json`（Harbor 会优先读取该文件并覆盖 `reward.txt`）。面对缺失文件、非法 JSON、错误类型或重复/多余字段时，脚本应正常退出（`exit 0` 并写出 `reward = 0`），不得抛出未捕获异常（CI 会对新任务及改动 `tests/` 的修复运行 `scripts/check_verifier_robustness.py`；`oracle`/`nop` 无法覆盖畸形输入，请按下文先在本地运行）。

### 提交前本地验证

如需免下载 `v0.1` 全量媒体快速克隆仓库，可使用 `git clone --filter=blob:none https://github.com/vision-last-exam/vision-last-exam.git`。首次本地运行容器验证前请确保 Docker 已启动，并安装对应版本的 Harbor CLI：

```bash
uv tool install "harbor==0.31.0"                 # 或：pip install "harbor==0.31.0"
python3 scripts/validate_tasks.py tasks/<task-id>
harbor run -p tasks/<task-id> --agent oracle     # 须稳定获得 1.0
harbor run -p tasks/<task-id> --agent nop        # 须稳定获得 0.0
```

CI 还会向 `tests/test.sh` 输入畸形答案，判分脚本崩溃或给出 `1` 分时 PR 不通过。如需免 Docker 在本地运行同一组检查（`solve.sh` 与 `test.sh` 须支持 `VLE_WORKSPACE_DIR` / `VLE_LOG_DIR`，并已安装所需 Python 包）。检查冻结的 `v0.1` 任务时，请加上 `.github/workflows/ci.yml` 传入的 `--no-strict-*` 参数：

```bash
ws=$(mktemp -d) && cp -r tasks/<task-id>/environment/assets/. "$ws"
python3 scripts/check_verifier_robustness.py --task-root tasks/<task-id> --workspace "$ws" --log-dir "$(mktemp -d)"
```

提交新任务 PR 时，请在 PR 描述（或 `authoring/` 目录）中附上 **定位与差异说明**（`domain`、`capability` 及与现有题库的差异）、**3–4 句 `Solvability Reason`**、**独立客观的 Ground Truth 来源说明**（优先鼓励实拍与真实科研数据，非实拍仿真将在审题阶段单独讨论），以及至少 **1 个主流前沿模型**（GPT / Claude / Gemini / Qwen 等均可）的自测结果与简要分析（鼓励展示 `reward = 0` 失败；若模型做出来但作者仍认为题目质量高，同样欢迎提 PR 并说明理由由审题人评估）。

## 2. 修复现有任务（`task-fix`）

`v0.1` 的 122 道任务已作为基准冻结记录于 `registry.json`（`main` 分支保持 `v0.1` 冻结可复现；通过审核的老题修复合入 **`v0.2-candidates` 暂存分支**，新题 `2 / 2` 通过后按审题意见分流：含 `[Borderline]` 进入 **`v0.2-candidate`** 开放候选池，全票 `[Strong Accept]` / `[Accept]` 进入 **`ready-to-merge`** 由核心管理员终审处理）：

- **常规机械修复（`task-fix` → 合入 `v0.2-candidates`）：** 不改变真值、输入媒体与原定判分语义的修复，包括防崩溃加固、浮点与类型边界修正、元数据勘误及补齐题面遗漏的容差说明。CI 默认阻止修改冻结任务的 `environment/assets/` 与真值文件。
- **涉及真值/设计调整（`design-todo` → `v0.2`）：** 涉及补充标定参照物、更换素材、调整原定判分标准或淘汰欠定任务的建议，请通过 Issue 登记，由核心团队裁定后在 `v0.2` 批次处理，以维持 `v0.1` 榜单结果的可比性。
- 跨多题的同类机械性修复应整合为单个 `task-fix` PR，关联对应 Issue（如 `Fixes #123`），并在 PR 描述中附问题复现说明与改动范围说明（确认未引入新泄露或破坏既有合法解）。

## 3. 审核与发版流程

1. **自动化门禁与 AI 辅助质量预筛：** PR 默认提向 `main` 即可。PR 创建或更新后，工作流将自动标注 `new-task`、`task-fix` 或 `infra`，运行静态规范校验、`harbor==0.31.0` `oracle`/`nop` 验证与判分脚本健壮性检查，并更新置顶状态概览卡（Draft PR 与纯 `infra` PR 不进入审题指派队列）。随着社区投稿量增长，维护团队会在 `new-task` 与 `task-fix` PR 上运行 **AI 辅助质量预筛**，提前发现硬性规范/溯源/判分矛盾问题或低价值噪声改动。若因高置信度质量硬伤触发自动关闭，反馈中会明确原因——若属误判或遗漏说明，只需直接在 PR 留言，维护者会人工复核并立即重开。所有最终录用决定始终由人类审题人完成。
2. **按学科分阶段审题（`new-task` `2 / 2`、`task-fix` `1 / 1`）、分流退回与超时清理：** CI 与初筛通过后，PR 自动标记为 `waiting-on-reviewer`，系统依据 `.github/reviewers.toml` 按学科前缀派审（`new-task` 在对应学科两位审题人间按当前在手待审量均衡指派一审，获 `1 / 2` Approve 后自动补派域内另一位进行二审；单人学科或审题人达上限时在 `1 / 2` 处原地留守，不跨学科外溢；`task-fix` 由专项维护者 `1 / 1` 审批）。若作者推送新 commit，CI 将重新运行，旧提交上的审批不再计入最新 commit 的放行条件。对于**可在原题内直接修复的问题**（缺必需说明/自测、CI 或判分脚本对齐、格式与素材清理等），状态转为 `waiting-on-author`，系统会在无更新满 **2 天**时发出友好提醒、满 **4 天**自动关闭以保持队列整洁；对于**经确认属于根本性题目设计、撞题泄露或客观模板硬伤**（如 `§1.3` 同源撞题/样本重叠、`§2.1` 传统 ML / 高饱和静图套壳 / 未达超人视觉门槛、`§2.3` 独立批量 `p^N` 堆叠或 `§3` 理论不可解）的 PR，审题人给出无分歧的 `[Reject]` 结论后（若同一版本上另一位审题人已批准，PR 将保持开放并标记为 `needs-arbitration`，交由维护者仲裁，暂停作者超时计时）或经维护者核实会直接关闭——关闭后独占性限制自动解除（§4），鼓励作者围绕新设计**重开新 PR**，同时明确保留原贴回复纠错并立即重开的通道。当最新 commit 获得所需 Approve 后：
   - **`new-task` 新题 PR（`2 / 2`）：** 若任一审题人标注 `[Borderline]`（或带有 `v0.2-borderline` 标签），自动进入 **`v0.2-candidate` Open 候选池**并保持 Open 待全量评测筛选；若两位均给出明确 `[Strong Accept]` / `[Accept]`，则转为 **`ready-to-merge`** 由核心管理员统一终审决定合并或打入 `v0.2-candidate` 池；
   - **`task-fix` 老题修复 PR（`1 / 1`）：** 转为 `ready-to-merge`，自动将目标分支切至 **`v0.2-candidates`** 并由维护者 `Squash and merge` 合入，保持 `main` 上的 `v0.1.1` 基线冻结可复现。
3. **批次正式发版（`v0.2-candidate` 候选池 + `v0.2-candidates` 暂存分支 → `main` / `v0.2.0` 正式版）：** 进入 `v0.2-candidate` 候选池（或 `v0.2-candidates` 分支）**仅代表进入预发布评测候选池**（并非最终正式收录）；所有候选任务将按版本周期统一接受全量前沿模型跑榜评测、领域均衡评估与质量终审精选，**仅最终入选的高质量任务才会被正式 Merge 合入 `main`** 连同更新后的 `registry.json` 发布正式 GitHub Release（`v0.2.0`），未入选的候选 PR 将温和关闭并自动解除 §4 独占性。

## 4. 公开署名与共同作者规则

> [!IMPORTANT]
> **须最终入选正式发布版本生效（进入 `v0.2-candidate` / `v0.2-candidates` 仅代表预发布候选池）：**
> Open 的 `v0.2-candidate` 候选池与 `v0.2-candidates` 暂存分支均仅用于预发布评测，**进入候选池不等于直接入选正式发布版本，也不自动计入最终积分或 Paper 共同作者资格**。积分与共同作者署名**仅面向在全量前沿模型评测与发版终审精选后、最终合入 `main` 并随正式发布版本（Official Release `v0.2.0+`）公开收录的高质量任务**。

### 合入后公开记录

为减少署名信息对审题判断的干扰，并避免因署名字段阻塞 PR 合入，贡献者信息在 PR 合入后由维护者统一维护于仓库内：

- **README（`Open-Source Contributors`）：** 随有效 PR 合入持续更新；提交新题 PR 时无需预先填写署名字段，合入后如需登记多人合著（使用 TOML 数组，如 `author_github = ["alice", "bob"]`）或机构主页，在 PR 评论留言即可。
- **[`CITATION.cff`](../CITATION.cff) 与 GitHub Release Notes：** 每次正式发版按只增不减原则追加达标贡献者并按贡献赛道致谢。

### Paper 署名截止时间

- **Paper 贡献截止时间：** **2027 年 1 月 10 日中午 12:00（北京时间 / UTC+8）前提交**完整、通过自动化校验的 PR，且后续通过审核合入 `main` 并最终入选正式发布版本的高质量任务，可计入本次 Paper 署名统计范围（不接受卡点占坑草稿）。
- **截止时间之后的后续贡献：** 2027 年 1 月 10 日 12:00（UTC+8）之后提交的有效贡献将持续开放并合入，但仅计入 **GitHub（README `Open-Source Contributors` / Release Notes / `CITATION.cff`）与公开 Blog 的 Contributor 名单**，不再纳入本次 Paper 署名。

### 激励分层

- **Tier 1（公开贡献者）：** 合入有效 `task-fix` 或基础设施 PR，或有 `>= 1` 道新任务随正式版本（`v0.2+`）发布 → 列入 README `Open-Source Contributors`、Release Notes、公开 Blog 及 `CITATION.cff`。
- **Tier 2（论文与版本共同作者）：** 在上述 Paper 贡献截止时间前提交并满足以下任一条件即可获得资格（署名顺位按实际贡献排序，贡献者亦可自愿选择仅列致谢）：
  - **新任务路径：** 累计达到 **`>= 3.0` 分（至少 3 道多样化独立原创任务）**。每道通过双人审核、前沿模型未饱和且随正式 Release 发布的独立原创任务计 `1.0` 分；源自同一原始素材、同一数据集中的同一条记录或同一判分模板的派生变体任务每道计 `0.25` 分，单数据源全局累计上限 `1.5` 分（以保障任务多样性）；多人合著单题按人数平分该题积分。
  - **领域审题路径：** 受邀担任官方 Domain Reviewer，完成 `>= 12` 道任务的完整审题与失败轨迹核验。
  - **基础设施与系统审计路径：** 主导核心评测基建或系统级质量升级（由核心团队提名）。
- **Tier 3（领域负责人 / 资深共同作者）：** 统筹 12 个学科之一的征题与审题工作，或指导课题组批量贡献入选任务并参与论文审稿的导师/PI（请提前与核心团队沟通确认）。

### 生效前提与学术诚信要求

- **高质量收录生效：** 为保障基准的学术质量与评测信度，积分与论文共同作者资格面向**由贡献者本人参与设计提交、通过审核合入 `main` 并最终收录进正式发布版本（Official Release）**的高质量任务。提交 PR、通过自动化校验或进入 `v0.2-candidate` 候选池 / `v0.2-candidates` 暂存分支均属于发版前筹备阶段；在正式发版前，团队会结合全量前沿模型评测表现、题目质量与领域均衡情况进行统一整理与精选，若任务在发版前被发现存在模型已饱和、真值偏差、评测捷径、质量未达发版标准或版权问题，可能会暂缓或移出该版本。
- **真实个人贡献：** 署名授予实际参与任务设计、实现与验证的贡献者本人（欢迎多人合作贡献，单题积分按合作人数平分）；不接受商业数据标注机构代写或买断。
- **独占性：** 独占性仅约束**提交给 VLE 的具体任务封装**（题面设计、切片组合、真值与评测脚本），不限制底层公开科学数据集本身，也不排斥作者基于自己已有科研数据新构造的 VLE 任务（说明差异即可）。提交至 VLE 的任务封装（审核中及合入正式版后）不得同时投递或收录至其他公开基准、数据集、RL 环境或商业训练集/题库。**若 PR 被撤回、关闭或最终未入选正式发布版本，该独占性限制自动解除。**
- **合入后配合：** Co-author 候选人在目标版本发布及论文截稿前须保持可联系状态，协助修复全量评测中暴露的边界问题并复核前沿模型在所属任务上的失败轨迹。长期失联导致无法维护的任务可能在发版前被移出。
- **保密与利益冲突：** 不得在任务目录外公开隐藏真值或参考解；如存在机构或商业利益关联请事先披露，隐瞒利益冲突将取消收录与署名资格。
