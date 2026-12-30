# 篮球：截断轨迹与完整结果的证据核查

2026-12-28，本地离线解码；没有下载媒体，没有更改任务文件、GT 或 PR。已读 `work/upstream/AGENTS.md`、`docs/CONTRIBUTING_zh.md`、`docs/TASK_DESIGN_zh.md`。

## 截断输入的轨迹证据

`decode.swift` 仅读取 `environment/assets/input.mp4`，以 1/60 s 请求间隔输出源分辨率 PNG，并记录请求时间及 AVFoundation 实际返回 PTS。`requestedTimeToleranceBefore/After=.zero`。所有拟合使用实际 PTS，非假设请求时间等于帧时间。`seed_tracks.json` 是此前仅看截断输入时得到的粗球心，仅用于确定约29×29像素的搜索窗口，不含结果标签。`analyze.py` 对窗口中深色球（1–4）或棕色球（5–6）求质心，得到每球30或36个观测。统一在480×270图像坐标下分析；`measured_tracks.json` 保留测量，`input_geometry.jpg` 显示轨迹和人工近似篮圈中心行。

分析两种**未标定的投影曲线**：普通二次曲线，以及 `x=(e+ft)/(1+dt), y=(a+bt+ct²)/(1+dt)`。后者只是受限透视近似，**不是已知相机、重力、球径和篮圈平面的三维弹道解**。计算其下降支到达近似篮圈中心像素行时的 x。此投影行不等同于真实篮圈平面。

| 球 | 有效观测时间（输入视频s） | 观测数 | 篮圈近似(x,y) | 受限透视拟合RMSE(px) | 预测x | 像素扰动x区间 | 二次模型预测x |
|---|---|---:|---|---:|---:|---|---:|
|1|1.2012–1.6850|30|(285,124)|0.104|278.61|277.47–280.37|260.98|
|2|2.9029–3.4868|36|(218,145)|0.104|222.08|220.08–221.96|224.41|
|3|4.8048–5.2886|30|(285,124)|0.091|283.95|282.89–285.80|269.82|
|4|6.6066–7.0904|30|(260,97)|0.122|260.23|259.02–261.98|240.61|
|5|8.4084–8.9923|36|(262,176)|0.142|252.58|251.75–254.33|220.18|
|6|10.4104–10.9943|36|(263,176)|0.133|259.11|258.31–261.11|233.26|

区间由固定种子20261228的1000次扰动得到：各观测x/y独立均匀±0.75 px，篮圈行±1 px，取2.5/97.5百分位。**这只是明确假设下的数值敏感性，不是经过校准的95%置信区间**；不涵盖镜头畸变、中心检测系统误差、模型不匹配、旋转/空气阻力或碰撞。代数拟合存在误差变量偏差；尤其shot2的拟合点估计略超扰动分位区间，不应将分位数解释为有效统计覆盖率。

实质发现：shot4的外推x几乎正对篮圈中心，像素扰动区间也很窄，但完整视频显示其触框后向左弹出。仅凭“外推球心经过篮圈附近”无法区别进球与前后沿碰撞。两个模型在观测区间的RMSE都低于0.54 px，但外推x相差约2–32 px，表明仅报告观测段拟合误差不足以证明预测边界可靠。二次模型只是敏感性参照，不是与透视模型同样可信的真实物理解。

## 输入与完整片段的身份匹配（作者材料，仅用于核查）

`verify_full.swift` 解码6个作者提供的完整片段，0–2.2 s，每0.05 s一个请求，记录实际PTS。`align.py` 在每个完整片段的0.20、0.50、0.90 s处与拼接输入的相邻候选帧比较，缩放到480×270后逐RGB通道计算MAE，匹配明细见 `alignment.json`。每球三个匹配点的MAE均为0.35–0.70/255，人物动作、球位置与背景一致，支持6段对应关系。该匹配在局部预期时间±0.06 s内搜索，因此是对提供配对的验证，而非全库无约束识别。

`outcome_contact_sheet.jpg` 展示每个完整片段1.5–2.2 s的篮圈局部（标注的是请求时间，精确PTS见 `full_timestamps.csv`）。观察到：

- shot1：1.6 s球进入篮圈/篮网，1.7–1.8 s向篮网下方下降；make。
- shot2：1.7–2.0 s球从篮圈右侧经过并继续右下运动；miss。
- shot3：1.6 s进入篮网，1.7–1.8 s从其下方落出；make。
- shot4：1.6 s触框区域，1.7–2.0 s向左弹出；miss。
- shot5：2.0 s到达篮圈左侧，2.1–2.2 s反弹到左上方；miss。
- shot6：2.0 s篮圈上方，2.1 s经篮圈/篮网，2.2 s从其下方落出；make。

此结果顺序与提供的GT一致。完整片段是独立的结果可视记录，足以支持任务标签，**不等于截断输入可唯一推导这些标签**；这些结果未进入拟合参数、检测阈值或预测公式。

## 可解性结论及仍缺证据

本次补齐了输入球心测量、实际PTS、投影外推的可复算数值敏感性、完整片段身份匹配和实际结果证据。没有得到经过标定的三维交圈位置及相对于篮圈内沿/球半径的误差界，因此不能诚实声称已有六球全对的确定性解算器。

还需要从**仅给定输入**可验证地恢复相机内外参、篮圈平面/内径和球径尺度，或提供另一条闭合的物理约束链；传播检测、几何和模型误差到真实交圈位置，逐球证明区间不跨过进球/碰框边界。需要对碰撞后结果给出足够约束，不能把“接近中心线”当作结果。当前证据也**没有证明任务信息论不可解**：没有构造同时满足所有可见像素、真实相机和物理约束而结果相反的两组解。结论应为“独立完整记录支持GT；截断输入唯一可解性尚未验证”。

## 复现

工作目录为仓库根目录，Python使用 `python3`（numpy、Pillow）。

```sh
swift tasks/sport-basketball-shot-001/authoring/solvability/decode.swift tasks/sport-basketball-shot-001/environment/assets/input.mp4 tasks/sport-basketball-shot-001/authoring/solvability/input_frames 0 11.08 > tasks/sport-basketball-shot-001/authoring/solvability/timestamps.csv
python3 tasks/sport-basketball-shot-001/authoring/solvability/analyze.py
python3 tasks/sport-basketball-shot-001/authoring/solvability/render_evidence.py
swift tasks/sport-basketball-shot-001/authoring/solvability/verify_full.swift tasks/sport-basketball-shot-001/authoring/full_clips tasks/sport-basketball-shot-001/authoring/solvability/full_frames > tasks/sport-basketball-shot-001/authoring/solvability/full_timestamps.csv
python3 tasks/sport-basketball-shot-001/authoring/solvability/align.py
```
