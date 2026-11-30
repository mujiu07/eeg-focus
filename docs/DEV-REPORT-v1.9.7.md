# 专注小蛙 v1.9.7 开发报告：校准体验与交互机制优化

应用版本：`1.9.7`
玩法参数版本：`v1.9.4`
校准协议：`daily_v4`
刺激条件：`calm_pond_open_eyes_v2`
数据库 Schema：`4`（未变更）
发布日期：2026-11-30

## 1. 目标与结论

v1.9.6 已完成成长日记装扮同步，但每日校准仍使用固定的 `FrogArt`/Canvas 默认小蛙；专注教学的金色区域还存在“进入后停止推进”的状态机缺陷，并且旧演示分支会自动触发一次跳跃。v1.9.7 在不改变脑电去噪、正式游戏计分、难度、商城和 Schema 的前提下，完成：

- 放松校准与专注教学都复用当前档案的 `DressUp` 装扮；
- 放松池塘加入 4 秒周期、±8–12px 的小蛙/荷叶同步起伏与固定水面波纹；
- 重做专注教学状态机：10% 起点、6% 金区、2.5 秒持续推进、手动确认跳跃、无自动跳跃；
- 鼠标/触屏/空格统一判定，阻止空格滚屏，处理长按、连按、动画和退出监听；
- 记录金区、输入、跳跃、落地、超时和脑电伪迹窗口；
- 用 `daily_v4` 隔离新的刺激/交互条件，保留旧协议历史与长期参考。

## 2. 根因

### 2.1 校准没有装扮

`web/calibrate.html` 只加载 `PondEffects` 和 `CalmPond`，没有加载 `dressup.js`；`CalmPond.frog()` 中虽然写了 `DressUp.drawCanvas()` 的条件分支，但 `window.DressUp` 实际不可用，所以 Canvas 始终用默认肤色。校准空闲态的 `data-frog="calibrate"` 也只由 `FrogArt` 挂载默认形象。

### 2.2 金区停住

旧 `tutorialTick()` 的 `zone` 分支只计算 `elapsed`，没有更新 `state.tutCharge` 或 `tut-fill`：

```js
} else if (state.tutPhase === "zone") {
  const elapsed = (now - state.tutZoneStart) / 1000;
  if (elapsed > TUT_PRESET.zoneHoldSec) { /* timeout */ }
}
```

因此蓄力条进入 58% 后视觉上停在入口，直到 2.5 秒超时；其它分支也没有持续推进。

### 2.3 自动跳跃

旧 `runTutorialDemo()` 在演示金区自动调用 `calmPond?.hop()`，作为“演示”写入 `accepted=true`。这违反了“所有跳跃必须由儿童确认”的要求。

## 3. 实现

### 3.1 校准装扮同步

`web/calibrate.html`：

- 加载 `assets/dressup.css` 与 `assets/dressup.js`；`CalmPond` 和 `DressUp` 使用同一档案缓存 `bf-outfit`。
- 空闲态 `#calib-idle-frog` 用 `DressUp.frogSvg()` 渲染。
- 开始校准前调用 `DressUp.reload()` 重读当前档案，并锁定 `state.calibrationOutfit`；`CalmPond.setOutfit()` 只使用该快照。校准期间另一标签页换档案不会改变本次画面，避免跨档案串用；刷新/重新进入后读取最新快照。
- 页面加载时通过 `/profiles/{id}/bootstrap` 校正当前档案；失败时保留本地缓存，不阻塞校准。
- `DressUp.drawCanvas(ctx, "back", t, set)` / `"front"` 保持背饰→本体→正饰→光效图层；肤色、头饰、面饰、颈饰、背饰、光效随 `t` 保持动画。

`web/assets/calm-pond.js`：

- 蛙本体使用 `DressUp.skinEllipses(set, ...)`、`DressUp.skinMouth(set)` 和 `DressUp.drawCanvas(..., set)`；
- 影子固定在荷叶上，腾空时变淡；压缩/伸展作用于整只小蛙和装扮，不改变装扮内部图层。

### 3.2 放松池塘

- 周期 `BOB_PERIOD_SEC = 4.0`；振幅 `clamp(h * 0.0228, 8, 12)`，实测 1440 页画布约 ±10px。
- 荷叶中心 `baseLilyY = h * 0.78`，与小蛙共享 `bob`；水面波纹中心固定为 `baseLilyY + 8`，不随青蛙上下。
- 水波每 `3.8s` 生成一圈，寿命 2.8–3.3 秒，半径/透明度自然扩散淡出；起跳与落地分别叠加水波，落地强度 1.0、起跳 0.65。
- 保留 30 秒有效采集、信号质量、异常暂停和背景音乐暂停/恢复；没有剧情、奖励、闪光或追踪任务。
- `prefers-reduced-motion` 下不播放起伏、水波或跳跃。

### 3.3 专注教学状态机

参数：

| 参数 | 值 |
|---|---:|
| 起点 | 10% |
| 金区 | 58%–64%（6%） |
| 金区前速度 | 12%/s |
| 金区通过 | 2.5s，持续推进 |
| 跳跃动画 | 0.9s |
| 超时重置 | 0.45s |
| 输入锁 | 0.12s + 状态锁 |

状态：

```text
charging --进入金区--> zone --正确确认--> jump --0.9s--> charging(10%)
charging --金区走完未确认--> zone --timeout--> reset --0.45s--> charging(10%)
charging --提前输入--> charging（不重置）
```

- 金区内 `charge = zoneLo + (zoneHi - zoneLo) * (elapsed / 2.5)`，因此会从 58% 持续推进到 64%。
- 只有 `phase=zone` 且通过输入锁的操作才记录 `jump_start` 并调用 `CalmPond.hop()`。
- 正确跳跃动画结束后自动记录 `jump_end/land`，平滑回到 10%，开始下一轮。
- 超时只记录 `timeout` 并平滑回到 10%；**校准代码中不存在自动 `hop()` 分支**。
- 提前操作记录 `input/reason=early`，不跳跃、不扣分、不重置蓄力。
- 不产生正式游戏积分、商城积分、成就或难度记录。

### 3.4 输入

`web/calibrate.html`：

- 按钮统一「确认跳跃」，提示「点击按钮或按空格键」；`@media (pointer: coarse)` 显示触屏轻触提示。
- 鼠标 `pointerdown/click`、触屏 `pointerType=touch` 和空格都进入 `recordTutorialTap(source)`；不再给能量条绑定独立按键处理。
- 教学期间窗口捕获 `keydown`：`event.preventDefault()` 阻止空格滚动，即使尚未进入金区；输入框、可编辑区域或打开弹窗不劫持。
- `event.repeat` + `spaceHeld` + `tapLockUntil` + `phase=jump/reset` 防止长按、连按和动画期间重复触发。
- 页面失焦/隐藏、完成、出错或退出校准调用 `unbindCalibrationInput()`，移除窗口监听并释放按键状态。
- 正式游戏保留既有 `tryJumpTap`、`event.repeat` 和输入来源，不改变玩法；本版没有新增正式游戏规则。

### 3.5 原地跳跃与荷叶联动

`CalmPond` 的 0.9 秒时间线：

| 时间 | 动作 |
|---|---|
| 0–0.16s | 身体压缩、荷叶下沉 |
| 0.16–0.62s | 青蛙向上伸展，荷叶轻回弹 |
| 0.62–0.78s | 落地缓冲，荷叶再次下沉 |
| 0.78–0.90s | 自然恢复 |

- 起跳/落地水波中心固定在水面；跳跃不产生水平位移，动画期间 `hop()` 拒绝重复触发。
- 影子随腾空变淡；装扮、肤色、图层跟随小蛙变换。
- 动画不阻塞 SSE/脑电采集，不增加庆祝特效或刺激音效。

### 3.6 协议、记录与兼容

- `app/calibration.py`：`PROTOCOL_VERSION = "daily_v4"`；`STIMULUS_CONDITION` 升级为 `calm_pond_open_eyes_v2`，记录 4s / ±8–12px / 3.8s 波纹、6% 金区、2.5s、0.9s 和无自动跳跃。
- `web/calibrate.html` 提交 `daily_v4`、`stimulus_condition`、`teaching`、`tutorial_events` 和 `interaction_windows`。
- 事件包含 `zone_enter / input / timeout / jump_start / jump_end / land`，每条带 `t、at_ms、perf_ms、charge、zone_lo、zone_hi、in_zone、accepted、source`；确认/超时事件带 `eeg_window`。
- `eeg_window` 只作为伪迹分析定位，不改变 `valid`、去噪或排除策略。
- 旧 `daily_v3` / `daily_v2` 校准保留；`daily_status` 只接受 `daily_v4` 的当日校准。
- 新校准遇到旧协议长期参考时写入 `reference_compat=false` 提示，保留旧参考不覆盖；评估对协议/算法不匹配返回 409，游戏不会挂载不兼容旧参考。
- 不新增数据库列或迁移；Schema 4 不变。

## 4. 验收

### 4.1 自动测试

| 套件 | 结果 |
|---|---:|
| `tests/selfcheck_v197.py` | 39 passed |
| `tests/browser_ui_v197.py` | 39 passed |
| `tests/selfcheck_v196.py` | 20 passed |
| `tests/browser_ui_v196.py` | 18 passed |
| `tests/selfcheck_v195.py` | 28 passed |
| `tests/browser_ui_v195.py` | 74 passed |
| `tests/selfcheck_v194.py` | 36 passed |
| `tests/selfcheck_v194_charge.js` | 11 passed |
| `tests/browser_ui_v194.py` | 53 passed |
| `tests/browser_ui_v194_rest.py` | 8 passed |
| v1.9.3 视觉静态 / v1.9.2 UI 静态 | 11 / 10 passed |
| 基础 UI 静态 | 15 passed |
| v1.9.0 / v1.9.1 | 29 / 12 passed |
| v1.8.1 / v1.8.2 / v1.8.3 / v1.8.4 | 33 / 36 / 52 / 53 passed |
| 单轮逻辑 / 去噪 / 分数映射 | 36 / 全部 / 全部通过 |
| v1.8.3 单轮 / v1.8.4 单轮 / v1.8.4 UI | 8 / 14 / 17 passed |
| `selfcheck_monitor.py` | 8 项通过；EDF replay 1 项因无样本阻塞 |

浏览器验收覆盖：

- 校准空闲态、放松池塘、教学、首页、成长日记五处 C 档案装扮一致；
- 金区入口→中段持续前进；
- 提前鼠标点击不跳跃、不重置；空格跳跃且 `scrollY` 不变；
- 长按/连按/动画期间只有一次 `jump_start`；
- 触屏跳跃、来源记录；
- 2.5s 超时只进入 reset，不自动跳跃；
- 600/800/1024/1440 无横向滚动；
- 四套天空主题无横向滚动；
- `prefers-reduced-motion` 下 bob=0、hop 不播放；
- v1.9.6 的换装/卸下/刷新/双档案/游戏/成长日记回归继续通过。

### 4.2 证据

- 自动结果：`outputs/v1.9.7/result.json`
- 空闲/放松/教学/超时/完成/首页/成长：`outputs/v1.9.7/v197-*.png`
- 起伏连续帧：`outputs/v1.9.7/bob-contact-sheet.png`、`frames/bob-*.png`
- 跳跃/回弹连续帧：`outputs/v1.9.7/jump-contact-sheet.png`、`frames/jump-*.png`
- 组合动图：`outputs/v1.9.7/calm-jump.gif`

## 5. 自主决策

1. **不保留自动演示跳跃**：用户要求“彻底取消自动跳跃”。保留演示会增加误触/双重语义，因此教学直接进入“轮到你了”的练习；30 秒有效采集从教学开始计时。
2. **金区采用线性 2.5 秒推进**：保证完整穿过 6% 的窗口固定为 2.5 秒，便于测试和儿童预期；金区前速度为 12%/s，进入金区明显减速。
3. **锁定开始时的装扮快照**：校准期间不响应另一标签页的 `bf-outfit` 变化，避免跨档案串用；刷新/重新进入后读取新快照。
4. **协议升级而不是兼容伪装**：放松视觉和教学输入都改变，`daily_v4` 与 `daily_v3` 不可比；旧记录和长期参考只保留历史。
5. **事件只做标记**：`eeg_window` 不改变去噪、有效帧或排除策略，避免越权修改脑电算法。
6. **不修改正式游戏**：只检查输入；正式游戏子弹时间、自动跳跃、计分和区域规则保持不变。

## 6. 未验证 / 限制

- 无 Xmuse 真机和 EDF 回放样本，真实硬件时序、电极伪迹和儿童可用性未验证；`selfcheck_monitor` 的 EDF replay 项仍阻塞。
- 自动截图基于 headless Edge/Chromium，不能替代真实屏幕、环境光和触屏设备。
- 连续帧是真实 Canvas 截图的抽帧/GIF，不是高帧率录屏；跳跃姿态已由同一次 `CalmPond.hop()` 动画捕捉。
- 夜间截图在低刺激主题下拍摄；四套主题均有页面溢出检查，但未对每套主题的每一帧做人工美学评审。
- 本版不处理旧浏览器标签页长时间停留后写回旧装扮的通用档案同步问题；校准开始时重新读取当前档案，刷新/重新进入后以最新快照为准。

## 7. 发布核验

- `8000`：重启后 `/openapi.json` 返回 `1.9.7`，数据目录为真实目录 `/Users/fan/Documents/专注小蛙`，Schema 4；核实为 2 个档案、9 个 Session、0 条校准、9 条 rounds、8 个备份。未执行 Schema 迁移，因此没有创建迁移前备份；本轮浏览器测试使用隔离 8020，不写真实库。
- `8010`：核验时没有监听进程（未运行）；没有误杀、误启或把真实数据复制到测试目录。
- `8020`：隔离验收服务，数据目录 `.deepworks/tmp/v197-data`，只用于截图、输入和协议回归。

## 8. 文件

- `web/calibrate.html`：装扮加载、状态机、输入、事件和 `daily_v4` 提交
- `web/assets/calm-pond.js`：起伏、水波、跳跃/荷叶回弹与 outfit 快照
- `app/calibration.py`：`daily_v4`、刺激条件 v2
- `app/server.py`：协议兼容、评估/游戏参考隔离、版本 1.9.7
- `tests/fixtures_v197.py`、`tests/selfcheck_v197.py`、`tests/browser_ui_v197.py`
- `docs/CALIBRATION-PROTOCOL-v1.9.7.md`
- `outputs/v1.9.7/`
