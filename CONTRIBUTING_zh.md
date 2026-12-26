> **[PREVIEW / 未发布预览稿]** 本文档位于 `Infra-Governance` 开发分支供团队内部核对，合入 `main` 后正式生效。
>
> **语言 / Language:** **中文** | [English](CONTRIBUTING.md)

# Contributing to Vision's Last Exam (VLE)

本文档规定 VLE 的新题提交、现有题目修复、双人审题工作流及公开署名规则。

## 基本原则

1. **人工对内容负责：** 可用编程 Agent 辅助编写代码与测试，但题目设计、物理/领域可解性验证、题面定稿与 PR/Issue 说明须由提交者本人核实并在 PR 表单如实填写 AI 辅助情况。未经人工复核的批量扫库 Issue 或 PR 直接关闭。
2. **开启 `Allow edits by maintainers`：** 从 Fork 仓库提 PR 时保持右侧栏该选项勾选，便于维护者在合入前修正微小格式或补充署名元数据。
3. **提交粒度：**
   - **新题严格 `1 PR = 1 Task`**：每个新题 PR 仅新增一个 `tasks/<task-id>/` 目录，不得混改现有题目或仓库外层文件。
   - **老题修复按类打包（`task-fix`）**：跨多道现有题目的同类评测脚本或元数据修复，合并为**单个 `task-fix` Issue / PR** 提交，勿拆分为大量单题 PR。
4. **原创与利益冲突：** 不接收商业数据标注公司代写或付费采购的题目。存在机构利益关联须提前声明；题目合入后，作者须在目标版本发布前保持可联系以配合复核评测边界情况。

---

## 1. 提交新题（`new-task`）

可直接提 PR；若需先确认选题方向，也可先提 Issue 讨论。提 PR 前请检查现有目录与 Open PR，避免 `<task-id>` 重名。

### 1.1 目录结构（Harbor 1.4）

新题目录命名为 `tasks/<domain-prefix>-<slug>-<3位数字>/`（如 `tasks/phys-interferogram-phase-001/`），顶层**仅允许**以下条目：

```text
tasks/<domain-prefix>-<slug>-<nnn>/
├── task.toml              # Harbor 1.4 配置与 [metadata] 分类/溯源
├── instruction.md         # 题面（写明 /workspace/... 输入输出路径、格式与判分阈值）
├── NOTICE                 # 可选：第三方开源素材署名与许可证原文
├── environment/
│   ├── Dockerfile         # 跨架构构建脚本（仅构建运行环境并放入媒体）
│   └── assets/            # 未压缩的输入媒体（<= 30 MiB 直存 Git；> 30 MiB 见 1.3 节）
├── solution/
│   └── solve.sh           # 参考解（Oracle，可调用同目录辅助脚本，须稳定得 1 分）
├── tests/
│   ├── test.sh            # 离线判分入口，写出 /logs/verifier/reward.txt 与 report.json
│   ├── evaluate.py        # 离线确定性二值 {0, 1} 判分脚本
│   └── gt.json            # 真值数据（如 gt.json 或 masks/，严禁拷入 environment/）
└── authoring/             # 可选：真值标定脚本、出处记录、前沿模型盲测日志
```

- `environment/` 下仅允许 `Dockerfile` 与解压后的 `environment/assets/`；禁止提交 `.zip / .tar / .7z / .rar` 压缩包，禁止在 `assets/` 文件名中出现 `gt`、`ground_truth`、`answer`、`solution`。
- `Dockerfile`、`solution/solve.sh`、`tests/test.sh` 须使用 **Linux `LF` 换行符**。

### 1.2 `task.toml` 与脚本最小参考模板

```toml
schema_version = "1.4"
artifacts = [{ source = "/workspace/answer.json", destination = "answer.json" }]

[task]
name = "vle/<task-id>"
version = "0.1.0"
description = "One-line task summary"
keywords = ["vle", "<domain-prefix>", "<topic>"]

[metadata]
benchmark = "Vision's Last Exam (VLE)"
domain = "D01 Physical Sciences"          # 须与下方 12 领域前缀表逐字一致
capability = "I. Micro-Perception"        # I. Micro-Perception | II. Hyper-Capacity | III. Super-Decoding
modality = "silent_video"                 # silent_video | audio_visual | multi_image
source_platform = "zenodo"
source_id = "10.5281/zenodo.1234567"
source_license = "CC-BY-4.0"
face_policy = "strict_zero_face"
audio_removed = true                      # silent_video 必为 true；audio_visual 必为 false
video_resolution = "1920x1080"            # multi_image 改为 image_count 与 image_resolution
video_fps = 30
video_duration_sec = 15.0
reward_rule = "binary {0, 1}: exact pass condition"

[agent]
timeout_sec = 7200                        # 允许范围: 300 .. 10800

[environment]
build_timeout_sec = 600                   # 允许范围: 60 .. 1800
cpus = 4                                  # 允许范围: 1 .. 8
memory_mb = 8192                          # 允许范围: 1024 .. 16384
storage_mb = 10240                        # 允许范围: 1024 .. 20480
workdir = "/workspace"
network_mode = "public"                   # Harbor 调度兼容要求；评测断网由外部沙盒强制执行

[verifier]
timeout_sec = 120                         # 允许范围: 10 .. 600
environment_mode = "shared"
user = "root"
```

- **12 个领域前缀与 `[metadata].domain` 必填字符串对照：**

| 前缀 | `[metadata].domain` | 前缀 | `[metadata].domain` |
| :--- | :--- | :--- | :--- |
| `phys` | `"D01 Physical Sciences"` | `sport` | `"D07 Competitive Sports"` |
| `med` | `"D02 Clinical Medicine"` | `game` | `"D08 Games & Magic"` |
| `bio` | `"D03 Life Sciences & Agri-Food"` | `music` | `"D09 Music & Acoustics"` |
| `ind` | `"D04 Industrial Engineering"` | `art` | `"D10 Arts & Media"` |
| `geo` | `"D05 Civil & Earth Sciences"` | `comm` | `"D11 Human Communication"` |
| `trans` | `"D06 Transportation & Aerospace"` | `forensics` | `"D12 Forensics & Authentication"` |

- **`[metadata].face_policy` 允许值：** 默认 `"strict_zero_face"`；确需保留人物特征的任务须在 PR 中说明理由并使用 `"face_required_physiological"`、`"public_video_exception"`、`"public_speech_exception"`、`"public_broadcast_exception"` 或 `"public_film_exception"`。
- **最小 `Dockerfile` 与支持本地免容器秒测的 `tests/test.sh` 约定：**

```dockerfile
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /workspace
COPY assets/ /workspace/
CMD ["sleep", "infinity"]
```

```bash
#!/usr/bin/env bash
set -uo pipefail
tests_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
log_dir="${VLE_LOG_DIR:-/logs/verifier}"
mkdir -p "$log_dir" && rm -f "$log_dir/reward.txt" "$log_dir/report.json"
"${VLE_PYTHON:-python3}" "$tests_dir/evaluate.py" \
  --gt "$tests_dir/gt.json" --pred "$workspace/answer.json" \
  --reward "$log_dir/reward.txt" --report "$log_dir/report.json"
```

### 1.3 大文件无感托管（30 MiB 分流）、许可证与防泄密规则

- **媒体体积分流（上传与评测全程无感）：**
  - **`<= 30 MiB`**：直接将未压缩文件放入 `tasks/<task-id>/environment/assets/` 随 Git 提交（不使用 Git LFS）。
  - **`> 30 MiB`**：不要把大文件放入 Git。本地登录个人免费 Hugging Face 账号后运行 **1 条命令**：
    ```bash
    pip install -U huggingface_hub && hf auth login   # 仅首次需要
    python3 scripts/stage_large_assets.py tasks/<task-id> /path/to/local_media_dir --write-dockerfile
    ```
    该脚本自动通过 Hugging Face PR 将媒体上传至官方 [`vision-last-exam/vle-assets`](https://huggingface.co/datasets/vision-last-exam/vle-assets) 仓库，并把锁定 `<commit_sha>` 与 `sha256sum -c` 校验的下载指令自动写入 `environment/Dockerfile`（无需联系维护者开权限；评测端运行 `harbor run` 时在镜像构建期自动拉取并断网运行）。请在 GitHub PR 描述中附上脚本输出的 HF PR 链接。
- **合规许可证类别与版权下架通道：**
  1. 原创拍摄或自制实验数据：填 `"Original-Capture-CC-BY-4.0"`；
  2. 开放科学/公共数据集（Zenodo、Wikimedia、HF 等）：填具体开源协议（如 `"CC-BY-4.0"`、`"CC0-1.0"`、`"MIT"`），并在 `NOTICE` 中保留原作者署名；
  3. 公开学术评测剪辑片段：在严格脱敏去元数据且符合非商业学术评测前提下填 `"YouTube-Standard-Academic-Research"` 或 `"Bilibili-Academic-Research"`。
  - 禁止填 `unknown / unconfirmed / none / tbd / proprietary / all rights reserved`。权利人如对仓库内任何素材有版权或隐私异议，可直接提 [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new)，维护团队核实后将第一时间移除替换。
- **元数据清洗与代码硬门槛：**
  - 清除所有音视频与图片的 URL、原始视频号（如 `BV1...`）、标题、GPS 坐标及 EXIF/PNG 文本块（`exiftool -all= ` / `ffmpeg -map_metadata -1`）。
  - `silent_video` 或 `audio_removed = true` 任务须为 **0 音轨**（不含静音流或独立音频文件）。
  - `Dockerfile` 禁止写 `FROM --platform=...`、禁止锁 `apt-get install pkg=version` 小版本号、禁止引用 `solution/` 或 `tests/`。
  - `instruction.md` 须完整写明 `evaluate.py` 中的所有容差、单位、坐标系与边界规则；**JSON 示例严禁包含真实真值数值**（请用 `<number>` 等占位符）。
  - `evaluate.py` 必须 **100% 离线确定性**（禁止导入任何网络或大模型 SDK 库）、**严禁写 `reward.json`**，且遇到缺文件、非法 JSON、错误类型或重复/多余字段时须安全返回 `exit 0` 与 `reward = 0`，不得抛异常崩溃。

### 1.4 提 PR 前必跑的两步自检

```bash
# 1. 静态结构、schema、代码安全与媒体元数据防泄密检查
python3 scripts/validate_tasks.py tasks/<task-id>

# 2. Harbor 容器验证（oracle 必得 1.0，nop 必得 0.0）
harbor run -p tasks/<task-id> --agent oracle
harbor run -p tasks/<task-id> --agent nop
```

新题须同时附上至少 **2 个主流前沿多模态模型**在断网条件下的实测结果与失败原因简析（写在 PR 描述或放入 `authoring/`），确认主流模型尚未饱和且失分源于视觉能力瓶颈而非题面歧义。

---

## 2. 修复现有题目（`task-fix`）

`v0.1`（**122 题**，目录指纹锁定于 `registry.json`）为已冻结基线：

- **可合入 `v0.1.x` 的修复：** 不改变真值、媒体与原题既定判分语义的评测脚本防崩溃、浮点/类型边界修复、元数据修正或漏写容差补充。
- **留入 `v0.2` 的修订：** 补充标定物、更换媒体、改动原题评分标准或淘汰欠定题目的建议，在 Issue 中登记追踪并归入 `v0.2` 批次处理，保证 `v0.1` 榜单分数可比。
- **打包要求：** 跨多题的同类机械性修复须合并为 **1 个 `task-fix` PR** 并关联 Issue（如 `Fixes #123`）；擅自改变原题设计意图的微改 PR 将被关闭。

---

## 3. 双人审题与版本发布工作流

1. **自动门禁：** PR 打开或更新时自动贴上 `new-task` / `task-fix` / `infra` 标签，运行静态检查与 `harbor==0.31.0` `oracle/nop` 容器验证，并维护置顶概览卡片。CI 未全绿前不指派审题人。
2. **双人盲审（`2 / 2` Approvals）：** CI 全绿后自动标记 `waiting-on-reviewer`，从 `.github/reviewers.toml` 按学科指派 **2 位独立 Reviewer** 核查可解性、真值溯源与防作弊。集齐当前最新 commit 上的 **2 个 Approve** 后自动转为 `ready-to-merge`，由维护者 `Squash and merge` 合入 `main`。
3. **批次发版：** 合入 `main` 的新题进入 `v0.2+` 候选池，攒够版本批次后统一跑全模型榜单、更新 `registry.json` 并发布正式 GitHub Release。

---

## 4. 多赛道贡献记载与署名规则

### 4.1 公开贡献记载机制（Merge 后统一更新）

为避免审题阶段刷名头或因元数据格式卡住 PR，作者署名信息在 **PR 合入后**统一入账并公开记录于仓库内三个位置：
1. **[`CONTRIBUTORS.md`](CONTRIBUTORS.md) 分赛道公开账本**：合入后由 `python3 scripts/update_contributors.py` 自动从 Git 合并记录与 `task.toml`（合入后可补充 `author_name`、`author_github`、`author_organization`、`author_profile`）提取，分列 **Core Team & Maintainers**、**Domain Reviewers**、**Task Authors（含入选题目 ID 与有效积分）**、**Auditors / Task Fixers / Infra Contributors（含合入 PR 链接）** 四栏。
2. **[`CITATION.cff`](CITATION.cff)**：每次正式 Release 发布时，将达标贡献者按只增不减原则追加至仓库引用文件。
3. **GitHub Release Notes**：每次发版按赛道点名致谢。

### 4.2 三层激励与共同作者（Co-Author）标准

| 层级 | 覆盖赛道与量化标准 | 署名权益 |
| :--- | :--- | :--- |
| **Tier 1：公开贡献者（Listed Contributor）** | 合入有效的 `task-fix` 审计修复、评测基建改进，或有 `>= 1` 道新题随正式版本（`v0.2+`）发布 | 记入 `CONTRIBUTORS.md` 对应赛道专栏、GitHub Release 致谢与 `CITATION.cff` |
| **Tier 2：论文与版本共同作者（Co-Author）** | 在版本截稿前满足以下**任一路径**：<br>• **路径 A（新题赛道）**：累计 **`>= 5.0` 个有效任务积分**——每道通过双人审核、前沿模型未饱和且**最终随正式 Release 发布**的独立原创题计 **`1.0` 分**；同一原始视频/同一公开数据集/同一判分模板派生的变体题每道计 **`0.25` 分**，且**单数据源累计封顶 `1.5` 分**；合著题目积分均分。<br>• **路径 B（审题赛道）**：受邀担任官方 `Domain Reviewer`，高质量完成 **`>= 12` 道**任务的完整审题与失败轨迹核验。<br>• **路径 C（核心基建 / 系统审计）**：主导关键评测基建或经核心团队认定的系统级质量升级。 | 上述全部公开记载 + **技术报告 / 正式论文及对应 Release 的 Co-author 署名**（顺位按有效贡献综合排序；支持自愿选择仅列致谢） |
| **Tier 3：领域负责人 / 资深共同作者（Area Lead & Senior Co-Author）** | • 统筹某一学科审题与征题的 **Area Lead**；<br>• 组织课题组批量贡献入选任务并参与论文审稿定稿的 **PI / 导师**（须提前与核心团队沟通确认） | 靠前顺位或 **Senior Co-Author** 署名 + 版本评审决策权 |

### 4.3 资格生效与诚信红线

1. **发版生效制：** 任务积分以**最终随正式 Release 发布**为准（非 PR 合入即锁定）。发版前若在全量评测中发现真值错误、作弊捷径（Reward Hacking）、版权问题或违规行为，维护团队有权撤回该题及对应积分。
2. **独占性：** 提交至 VLE 的任务（审阅中或合入后）不得同时投递、收录于其他基准/公开数据集/RL 环境，亦不得用于商业售卖。基于公开科学数据设计的新问题须主动说明与既有工作的差异。
3. **合入后维护与失败归因配合：** Co-author 候选人须在目标版本发布与论文截稿前保持可联系，配合修复全量评测暴露的环境/判分边界问题，并协助复核前沿模型在该题上的失败轨迹。长期失联导致题目无法维护的，项目组保留撤题权利。
4. **数据外包禁令與保密：** 严禁提交商业数据商代写任务，严禁在仓库外泄露隐藏真值或参考解，隐瞒利益冲突将直接取消资格。
