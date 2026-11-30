# v1.9.8 成长日记动态池塘验收证据

- 版本：`1.9.8`
- 基线：v1.9.7 / `faf6608172427f1325407b0ac1f7430b71d28522`
- 隔离服务：`8020`
- 测试 fixture：`.deepworks/tmp/v198-data5/fixture.json`（B 默认、C 完整装扮）
- 浏览器：Edge headless CDP

## 结果

- `tests/selfcheck_v198.py`：27 passed
- `tests/browser_ui_v198.py`：32 passed
- v1.9.6 回归：20 + 18 passed
- v1.9.7 回归：39 + 39 passed
- v1.9.5 回归：28 + 74 passed
- v1.9.4 回归：36 + 11 + 53 + 8 passed

`result.json` 是浏览器验收的完整结果与动态采样数据。

## 证据索引

- `v198-growth-c-1440.png`：C 档案完整装扮，白天主题。
- `v198-growth-default-1440.png`：B 档案默认小蛙。
- `v198-growth-single-1440.png`、`v198-growth-multi-1440.png`：单件/多件装扮同步。
- `v198-growth-c-scene.png`、`v198-growth-default-scene.png`：场景裁剪。
- `v198-growth-dawn-1440.png`、`v198-growth-day-1440.png`、`v198-growth-dusk-1440.png`、`v198-growth-night-1440.png`：四套天空主题。
- `v198-growth-1920.png`、`v198-growth-1440.png`、`v198-growth-1024.png`、`v198-growth-800.png`、`v198-growth-600.png`：五档窗口。
- `v198-growth-reduced-1440.png`：减少动态效果。
- `v198-growth-animation.gif`：12 帧真实页面场景动画。
- `v198-growth-animation-contact-sheet.png`：12 帧连续帧。
- `v198-growth-frame-00.png` 至 `v198-growth-frame-11.png`：GIF 原帧。
- `v198-growth-before-after-scene.png`：左为 v1.9.7 旧 CSS 圆形场景，右为 v1.9.8 共享池塘；旧图为 v1.9.7 原场景截图，主题/时间可能与新版不完全一致。
- `v198-growth-compare-c-1440.png`：成长日记 C 档案白天场景。
- `v198-calm-compare-c-1440.png`：同一 C 档案、同一白天主题下的 v1.9.7 放松校准。
- `v198-growth-vs-calm-c.png`：上述两张对照图的并排版本。

## 验收说明

- 主场景没有 `frog-emoji`、`.lily`、`.ripple`、`.sun` 占位元素；只有共享 Canvas。
- 小蛙、荷叶、水波、装扮均来自 `CalmPond` / `PondEffects` / `DressUp`。
- 场景动画约 4 秒起伏、3.8 秒水波、5.6 秒轻微呼吸、5.2–7.8 秒眨眼。
- 页面 `pagehide` 停止动画，`pageshow` 恢复；减少动态效果下 `bob=0` 且呼吸停止。
- 测试只使用隔离数据库；没有向真实库写入数据。
