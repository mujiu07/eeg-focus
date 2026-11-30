# 专注小蛙 v1.9.7 验收证据

- 应用版本：`1.9.7`
- 玩法参数：`v1.9.4`
- 校准协议：`daily_v4`
- 刺激条件：`calm_pond_open_eyes_v2`
- 数据库 Schema：`4`

## 自动验收

- `tests/selfcheck_v197.py`：39 passed。
- `tests/browser_ui_v197.py`：39 passed；结果见 `result.json`。
- v1.9.6 装扮回归：20 静态 + 18 浏览器通过。
- v1.9.5 / v1.9.4 及其余既有回归的计数见开发报告。

## 主要截图

- 校准空闲态（C 档案完整装扮）：`v197-calibrate-idle-c.png`
- 放松池塘：`v197-calm-c-1440.png`
- 专注教学（6% 金区）：`v197-tutorial-c-1440.png`
- 超时平滑重置：`v197-timeout-reset-c.png`
- 完成页：`v197-done-c-1440.png`
- 首页同装扮：`v197-home-c.png`
- 成长日记同装扮：`v197-growth-c.png`

## 连续帧 / 动图

- 放松起伏 4 帧：`bob-contact-sheet.png`，单帧在 `frames/bob-*.png`
- 原地跳跃/荷叶回弹 6 帧：`jump-contact-sheet.png`，单帧在 `frames/jump-*.png`
- 组合动图：`calm-jump.gif`

所有连续帧都来自真实 Canvas 页面；`jump-*` 由同一 `CalmPond.hop()` 动画产生。画面为夜间低刺激主题，装扮/水波/跳跃姿态仍清晰可见。

## 说明

- 浏览器测试使用隔离目录 `.deepworks/tmp/v197-data` 和 8020 服务；未写入真实用户数据。
- 真实 8000 服务版本与 8010 状态以开发报告和最终发布核验为准。
