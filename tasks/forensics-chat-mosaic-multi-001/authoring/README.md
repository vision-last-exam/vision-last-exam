# forensics-chat-mosaic-multi-001 出题说明

合成手机聊天截图的马赛克还原题。6 张截图中，每张都有且仅有一个消息气泡被方块平均马赛克遮挡，随后整张图经过 JPEG 压缩。agent 需要逐字还原被遮挡的文字。

| 项目 | 内容 |
|---|---|
| 领域 | D12 Forensics & Authentication |
| 能力 | III. Super-Decoding |
| 模态 | `multi_image`（6 张 `862x1864` JPEG） |
| 语言 | 简体中文 2 张、英文 2 张、繁体中文 2 张 |
| 来源 | 原创合成渲染，`Original-Synthetic-CC-BY-4.0` |
| 人脸策略 | `strict_zero_face`（只有字母头像） |

## 素材生成方式

1. 用 MIT 许可的 `soloshow-labs/chat-screenshot-generator` 在本地渲染 6 张多轮聊天截图，涵盖深色/浅色主题、群聊/私聊，以及转账、红包、位置、语音等消息类型。所有人名、消息和编号均为虚构。
2. 每张截图选定一个目标气泡（位置见 `generation_params.json` 的 `target_bbox`），按 11 px 方块做平均，网格偏移每张随机（`offset`）。
3. 整张图 JPEG 压缩后保存为 `environment/assets/chat_XX.jpg`，不含 EXIF/GPS 元数据。

`generation_params.json` 记录了每张图的 bbox、块大小、网格偏移、主题、语言和聊天标题，**不包含答案**。机器可读真值位于 `tests/gt.json` 与 `solution/solve.sh`；干净原图也可供作者核对原文。

`clean_originals/` 是打码前的原始渲染图，仅供审核者核对真值，不在 Docker 构建上下文中。

## 判分规则

- `answer.json` 必须包含 `answers.chat_01` 到 `answers.chat_06`，值为字符串。键名也可以写成 `chat_XX.jpg`，但同一张图的两种写法不能同时出现。
- 只去掉首尾空白，其余逐字符比对：大小写、空格、全角半角、标点都必须一致；简体和繁体不能互换。
- 重复的 JSON 键、未知键、非字符串值、非法 Unicode 都直接判 0。
- 6 张全部正确得 1 分，否则 0 分。逐图对错写入 `report.json`。

## 验证结果

| 检查 | 结果 |
|---|---|
| `scripts/validate_tasks.py` | PASSED，0 个警告 |
| 本地 shell Oracle（非 Harbor 容器） | reward 1 |
| 本地 shell Nop（非 Harbor 容器） | reward 0 |
| `authoring/validation/test_prediction_schema.py` | 41/41 用例通过 |

回归测试覆盖：大小写错误、少空格/多空格、制表符、全角字符、零宽空格、繁体写成简体、键名别名、重复键、未知键、JSON 格式错误、缺少答案文件。运行方式：

```bash
python3 tasks/forensics-chat-mosaic-multi-001/authoring/validation/test_prediction_schema.py
```


## Draft 状态与可解性验证范围

这是一道任务的 6 个子样本，不作为 6 道独立贡献计分。
原始案例来自 jimmybai666/VLE；来源、原作者归属及许可声明见 `../NOTICE`。
本次补充判分健壮性、题面规则和素材审计，保留原始输入与真值。

**拟验证的 Solvability Reason（尚未闭合）：** 决定性信号位于每张图唯一的马赛克气泡，方块均值保留了文字笔画的低频空间分布。拟从未遮挡消息估计文字风格与排版，再联合估计网格偏移及字符序列，用正向降质残差比较候选转写。`audit_assets.py` 已验证六张给定干净原图与输入在记录的网格参数下近似一致，但该脚本读取干净原图，不能当作仅凭输入图恢复文字的解题器。尚需提供仅访问 `/workspace/` 的恢复结果及相似字符、空格和标点的区分证据，才能支持唯一性结论。

`audit_assets.py` 不修改输入，只输出哈希、尺寸、EXIF 检查与正向残差；结果见
`validation/asset_audit.json`。原始 JPEG 编码器设置未记录，不宣称逐字节重现。
审计用到 NumPy 和 Pillow：

```bash
python3 authoring/audit_assets.py --report authoring/validation/asset_audit.json
```

GitHub CI 已通过 Harbor Oracle/Nop；新增作者材料后将再次运行 CI。
独立 GPT 子代理自测已保存于 `self_test/gpt_codex_20261228/`，包含输入哈希、原始预测和判分。运行环境未暴露精确模型版本；提示禁止联网，未施加系统级网络隔离。作者主对话读取过真值，不作为盲测。
按最新规范，模型答对也可报告，不强制要求指定型号失败。
本题使用受控合成素材，其意义、真实难度和唯一可解性仍待人工审题确认。

## 2026-12-28 实测证据更新

详见 [可解性审计报告](solvability/REPORT.md)，以及同目录复现脚本、测量记录和结果。

Four Chinese messages: 34 character positions / 290 restricted substitutions retain distinguishable signal (minimum local residual gap 0.7478269 RGB levels). Asset-only native OCR recovered no target bubble. The substitution experiment uses hidden clean glyphs and fixed supplied geometry, so it does **not** establish arbitrary-character uniqueness or an input-only recovery solver.

以上实测区分了真值核查、信号保留和输入逆向求解；没有把失败的估计器或作者侧实验写成唯一可解性的证明。当前任务的完整可解性仍未闭合，维持 Draft。作者来源声明与已核实内容见 `solvability/provenance_report.json`。
