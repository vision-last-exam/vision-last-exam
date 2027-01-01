# trans-odometry-track-001 出题说明

长时程单目视觉里程计题。一段无声前视行车视频依次包含 3 段互不相连的驾驶片段，agent 需要从 8 张随机旋转、无标注的俯视轨迹图中，为每段驾驶找出对应的真实轨迹。

| 项目 | 内容 |
|---|---|
| 领域 | D06 Transportation & Aerospace |
| 能力 | III. Super-Decoding（从前视画面反演隐藏的平面运动轨迹） |
| 模态 | `silent_video`（1 个 `960x720` / 20 fps / 183 s MP4）+ 8 张 `768x768` PNG |
| 来源 | comma2k19（Hugging Face `commaai/comma2k19`），MIT，见 `NOTICE` |
| 人脸策略 | `strict_zero_face`（前视道路画面，无可识别人脸） |

## 开源数据与处理

使用的 3 个 comma2k19 一分钟片段：

| 视频中 | comma2k19 路径 |
|---|---|
| Drive 1 | `Chunk_3/99c94dc769b5d96e\|2018-06-02--21-21-45/14` |
| Drive 2 | `Chunk_9/99c94dc769b5d96e\|2018-10-25--20-02-58/35` |
| Drive 3 | `Chunk_5/99c94dc769b5d96e\|2018-07-05--16-30-16/13` |

处理流程（`build_task_assets.py`、`design_maps.py`）：

1. **选段**：从候选片段中按路径曲率、左右转不对称性（手性）筛选，剔除 GNSS/位姿有跳变或长时间停车的片段。
2. **视频**：原始 HEVC（20 fps）转为 H.264，缩放到 960x720，去音轨，`-fflags +bitexact` 去除容器元数据（CRF 默认 27，可用环境变量 `VLE_CRF` 调整）。3 段前各插入 1 s 黑底 `Drive k` 字卡后拼接成 `environment/assets/input.mp4`（3660 帧）。
3. **真实轨迹图**：官方 `global_pose/frame_positions`（ECEF）转换到局部 ENU，投影到水平面，平滑、按弧长重采样、尺度归一化、随机平面旋转后，在 768x768 白底上绘制成黑色折线。
4. **干扰项**：由同一批轨迹生成 3 张比例扭曲图（段长与转角扰动约 ±25%，转向序列不变）和 2 张镜像图，与 3 张真图一起打乱编号为 `map_01`..`map_08`。
5. **唯一性检查**：`design_maps.py` 对每段真实轨迹与 8 张图计算无镜像的 chamfer 对齐误差，要求真图误差明显小于最近干扰项。当前 margin 为 +0.089 / +0.107 / +0.052（3 段均正确匹配到自己的真图）。

不分发 comma2k19 的其他内容（CAN、IMU、原始 GNSS 日志）。PNG 无文本块，MP4 无音轨、无编码器标签。

## 复现

原始数据缓存在仓库外的 `<comma2k19-cache>` 目录（含 `candidates/`、`_cache/`、`design_report.json`），不提交到 Git。

```bash
cd authoring
# <comma2k19-cache>：本地缓存目录，脚本自动从 Hugging Face commaai/comma2k19 下载所需的
# global_pose/frame_positions 与选中片段的 video.hevc
export VLE_COMMA2K19_DIR=<comma2k19-cache>
VLE_PICK=cand_01,cand_02,cand_05 python build_task_assets.py build   # 重建 input.mp4、8 张图、tests/gt.json、solution/solve.sh
```

## 标准答案来源

标准答案由构建脚本直接从 comma2k19 官方位姿真值导出：每张真图都由对应片段的 `frame_positions` 绘制，构建时记录映射关系并写入 `tests/gt.json` 和 `solution/solve.sh`，不依赖人工标注。

`answer_key.png` 是标准答案对照图：每行一段驾驶，依次为正确地图、镜像干扰项、比例扭曲干扰项，并标出起点、终点、行驶方向与转弯顺序。仅供审核，不在 Docker 构建上下文中。

## 判分规则

- `answer.json` 顶层只能有 `matches`，其中恰好包含 `drive_01`、`drive_02`、`drive_03`，每项为 `{"map_id": "map_XX"}`。
- `map_id` 必须属于 `map_01`..`map_08`，且 3 个值互不相同。
- 重复 JSON 键、缺键、多键、类型错误、空文件、JSON 格式错误一律判 0；评测器始终以 0 退出，只写 `reward.txt` 和 `report.json`。
- 3 段全部匹配正确得 1 分，否则 0 分。随机猜测的期望得分为 1/(8x7x6) ≈ 0.3%。

## 可解性说明（草稿）

每段视频有 60 s 连续前视画面，转弯顺序、转角大小和各直线段长度都能从车道线和场景运动中观察到。真实轨迹直接由同一片段的官方位姿真值生成，因此一定与视频中的运动一致。镜像干扰项可以通过左右转方向排除，比例扭曲干扰项需要定量估计段长和转角之比才能排除。唯一性检查表明，真图与最近干扰项之间的形状差异 margin 均为正。

## 验证结果

| 检查 | 结果 |
|---|---|
| `scripts/validate_tasks.py` | PASSED，0 个警告 |
| Oracle（`solution/solve.sh` → `tests/test.sh`） | reward 1 |
| Nop（不交答案） | reward 0 |
| `authoring/validation/test_prediction_schema.py` | 21/21 用例通过 |
| `environment/assets` 大小 | 约 18 MB（< 30 MiB） |

```bash
python3 tasks/trans-odometry-track-001/authoring/validation/test_prediction_schema.py
```

## 2026-12-28 实测证据更新

详见 [可解性审计报告](solvability/REPORT.md)，以及同目录复现脚本、测量记录和结果。

Implemented video-only SIFT ground-plane motion, integrated planar path and rotation-only map matching on a 5 Hz extraction of the full video. Three explicit unprovided camera-horizon assumptions produce incorrect joint assignments; the discrete assignment changes under those assumptions. This validates an attempted computational chain, **not** successful reconstruction or unique solvability. The supplied comma2k19 MIT notice text matches the official upstream license.

以上实测区分了真值核查、信号保留和输入逆向求解；没有把失败的估计器或作者侧实验写成唯一可解性的证明。当前任务的完整可解性仍未闭合，维持 Draft。作者来源声明与已核实内容见 `solvability/provenance_report.json`。
