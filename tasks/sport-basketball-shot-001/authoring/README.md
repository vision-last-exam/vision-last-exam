# `sport-basketball-shot-001` 作者说明

## 1. 题目简介与差异化
本题给出 6 次室外篮球投篮的无声视频（`1280×720 @ 59.94 fps`），每段均在球离开指尖后 **0.68 s（罚球）/ 0.88 s（三分）**（刚过最高点出现一小段下降弧线、但仍远未到达篮筐）处截断，要求判断每一球最终是 `make` 还是 `miss`，6 球全对得 1 分（随机猜中概率 1/64 ≈ 1.56% < 5%）。

与 VISTR / Ego4D `Outcome_Prediction/Basketball_Shot` 相比：
1. 截断早（罚球出手后 0.68 s / 三分出手后 0.88 s），仅可见过最高点后的一小段下降弧线；
2. 全部采用投篮者正背后的固定三脚架视角，深度难以靠肉眼直觉判断；
3. 同一球场与同一投篮机位同时包含进与不进样本，杜绝场景/机位捷径；
4. 全部 6 球必须同时判对，要求通过逐帧轨迹检测与抛物线外推求解。

## 2. 数据来源、许可与去水印合规说明
- **来源平台**：YouTube（原作者频道：`@JavierDunk`）
- **原视频清单**（均实测为 `1920×1080 @ 59.94 fps` 室外单人训练视频）：
  1. `O61QHq3_8R4` — *Sharpshooting At Sunrise: Free Throws & 3-pointers (GoPro Hero 13)*（`https://www.youtube.com/watch?v=O61QHq3_8R4`），用于 4 球（`B01`、`B02`、`B04`、`B05`）
  2. `lFrv2Ea_edM` — *Basketball Training: Free Throws to Deep Threes*（`https://www.youtube.com/watch?v=lFrv2Ea_edM`），用于 2 球（`B03`、`B06`）
- **许可声明**：原片在 YouTube 为 Standard YouTube License；按 VLE 仓库对去标识化学术评测片段的统一规范，在 `task.toml` 中标注为 `source_license = "YouTube-Standard-Academic-Research"`（无需 `NOTICE` 文件），仅截取约 1.16–1.38 s 极短无声截断片段用于非商业学术评测。
- **底部水印去除方式与合规说明**：
  - 原片画面底部居中带有白色文字水印 `"Javier Dunk"`。为防止被测多模态 Agent 通过 OCR 读取频道名并联网检索原片泄题，我们在生成考题视频时采用**纯等比裁边（Crop）**而非涂抹/模糊/AI 擦除，避免引入视觉伪影且不损失顶部飞行轨迹与手部动作：
    - `O61QHq3_8R4` 4 球：`crop=1618:910:151:0,scale=1280:720`（裁去底部 170 px 纯地面区域，保留完整 16:9 画面）
    - `lFrv2Ea_edM` 2 球：`crop=1458:820:231:0,scale=1280:720`（裁去底部 260 px 纯水泥地区域，保留完整 16:9 画面）
  - **署名保留**：原作者频道名 `@JavierDunk`、完整视频 ID 与 URL 均如实记录在 `task.toml`、`authoring/annotations.csv` 与本说明中（不暴露在 `/workspace` 考题目录内）。
- **隐私合规**：`strict_zero_face`（全部 6 球均为固定三脚架正背后视角，全程无任何正脸或侧脸）。

## 3. 选球标准与类别分布
- 仅保留结果由早期飞行轨迹明确决定的投篮：纯空心入网（`swish`）或明确砸框弹出（`front_rim` / `side_miss`），排除多次弹筐滚动、打板进、三不沾与多人干扰球。
- 6 球类别分布：`swish` × 3、`front_rim` × 2、`side_miss` × 1。
- 每球的人工标注（`outcome`、`category`）记录在 `authoring/annotations.csv`，构建脚本据此生成 `tests/gt.json`、`solution/solve.sh`，并把类别写入 `authoring/generation_params.json`。`authoring/` 不在 Docker 构建上下文中，agent 不可见；本说明正文不逐球列出结果。

## 4. 截断与防作弊措施
- 截断参数：罚球统一 `0.68 s`（约 41 帧）、三分统一 `0.88 s`（约 53 帧），同类型内时长完全一致以杜绝时长捷径；所有片段最后一帧球均远离篮筐，无触筐、无篮网晃动、无庆祝/懊恼动作。
- 防作弊：`-an` 彻底移除音轨、`-map_metadata -1 -map_chapters -1` 清除所有元数据、等比裁边移除底部频道水印、固定随机种子 `20260420` 打乱顺序、严格校验 JSON Schema（拒绝重复键、大小写、多余空格和同义词）。

## 5. 复现命令
```bash
# <raw-dir>：仓库外的本地目录，存放第 2 节所列 YouTube 原片（1920x1080 @ 59.94 fps），
# 文件名为视频 ID：O61QHq3_8R4.mp4、lFrv2Ea_edM.mp4（与 annotations.csv 的 source_file 一致）
python -X utf8 authoring/build_input_video.py \
  --raw-dir <raw-dir> \
  --out-full-dir <raw-dir>/final_6_full \
  --out-trunc-dir <raw-dir>/final_6_truncated \
  --seed 20260420
```

## 6. 标准答案证据
`full_clips/` 是 6 球未截断的完整片段（含球入网或弹出的结果），文件名格式为 `shot_XX_<clip_id>_<make|miss>_full.mp4`，可与 `tests/gt.json` 逐球核对。仅供审核，不在 Docker 构建上下文中。

## 2026-12-28 实测证据更新

详见 [可解性审计报告](solvability/REPORT.md)，以及同目录复现脚本、测量记录和结果。

Input/full-clip frame correspondence was measured at three times per shot (RGB MAE 0.35–0.70/255), and the full result clips visually support all six labels. Actual-PTS ball tracks and projected-fit sensitivity are recorded. Shot 4 projects near the rim center yet misses after contact: a 2D fit alone does **not** close the depth/collision inference. No calibrated 3D crossing-position error bound was obtained.

以上实测区分了真值核查、信号保留和输入逆向求解；没有把失败的估计器或作者侧实验写成唯一可解性的证明。当前任务的完整可解性仍未闭合，维持 Draft。作者来源声明与已核实内容见 `solvability/provenance_report.json`。
