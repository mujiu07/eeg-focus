# 开发报告 v1.9.8：成长日记动态池塘场景

- 基线：v1.9.7（`faf6608172427f1325407b0ac1f7430b71d28522`）
- 应用版本：`1.9.8`
- 玩法参数版本：`v1.9.4`（未变）
- Schema：`4`（未变）
- 校准协议：`daily_v4`（未变）

## 1. 本轮目标

成长日记右侧原本只有一个静态小蛙和几块 CSS 圆形装饰，小蛙缺少生命感，圆形元素也难以理解。本轮把右侧改成微型动态池塘，并严格复用现有 `CalmPond`、`PondEffects`、`DressUp` 链路，不另画角色、不新增外部素材或 Emoji。

场景只承担视觉陪伴，不创建校准计时、脑电采集、教学状态机、互动按钮、奖励或自动跳跃。

## 2. 原有圆形元素的用途

检查 `web/growth.html` 与 `web/assets/growth.css` 后确认，旧场景里的圆形元素全部是纯装饰 `div`，不是按钮、数据可视化或交互状态：

| 旧元素 | 尺寸/位置 | 实际用途 |
|---|---|---|
| `.growth-frog-scene .lily` | 110×28px，底部居中 | 用 CSS 渐变画的绿色椭圆，本意是荷叶，但形状和位置更像水面上的洞；没有语义或点击行为 |
| `.growth-frog-scene .ripple` | 170×54px，底部居中 | 静态白色边框椭圆，本意是水波；没有动画、状态或点击行为 |
| `.growth-frog-scene .sun` | 58×58px，右上角 | 装饰光斑，不参与任何业务 |
| `.frog-emoji` | 74px 文本容器 | 名称沿用了早期 Emoji 历史，实际由 v1.9.6 注入 `DressUp.frogSvg()`；本轮改为 Canvas 后删除该类名 |

这些元素没有按钮、链接、ARIA 操作或事件监听。替换为共享池塘绘制后，圆形占位和旧类名全部移除。

## 3. 组件复用方式

### 3.1 主绘制

`web/growth.html` 现在包含：

```html
<div class="growth-frog-scene" role="img" aria-label="小蛙坐在池塘的荷叶上，随着水波轻轻呼吸">
  <div class="growth-pond-scene" id="growth-scene-frog">
    <canvas id="growth-pond-canvas" class="growth-pond-canvas" aria-hidden="true"></canvas>
  </div>
</div>
```

`web/assets/growth-diary.js` 直接调用：

```js
CalmPond.create(canvas, {
  scene: "growth",
  bobMin: 5,
  bobMax: 8,
  breathing: true,
  minWidth: 200,
  minHeight: 140,
  scaleMin: 0.86,
  scaleMax: 1.65,
  scaleBoost: 1.9,
  outfit: DressUp.wearing()
});
```

没有复制池塘绘制代码。共享 `calm-pond.js` 负责：

- `PondEffects.paintLily` 绘制荷叶；
- `PondEffects.paintFrog` + `DressUp.skinEllipses/skinMouth` 绘制小蛙本体；
- `DressUp.drawCanvas(ctx, "back"/"front", t, outfit)` 绘制完整装扮；
- 固定水面中心的规律水波；
- 4 秒起伏、自然眨眼、场景化缩放与可选呼吸；
- `ResizeObserver`、减少动态效果监听和 `destroy()` 清理。

### 3.2 场景参数

| 参数 | 校准默认 | 成长日记 |
|---|---:|---:|
| 起伏周期 | 4.0s | 4.0s |
| 起伏幅度 | ±8～12px | ±5～8px（按高度缩放） |
| 水波周期 | 3.8s | 3.8s |
| 水波中心 | `baseLilyY + 8` | 同左，固定水面 |
| 呼吸 | 关闭 | 5.6s 周期，约 ±0.6% 纵向 |
| 眨眼 | 5.2～7.8s 间隔，约 0.2s | 同左 |
| 场景缩放 | v1.9.7 原逻辑 | `scaleBoost=1.9`，按宽高适配，最大 1.65 |
| 跳跃 | `hop()` 可用 | 不调用，无自动/点击跳跃 |

1440px 视口右卡约 362×311px，场景缩放约 1.48；600px 视口约 574×190px，缩放约 1.09。荷叶、青蛙和装扮整体缩放，不拆开绘制。

### 3.3 呼吸与眨眼

- 眨眼沿用 v1.9.7 的轻量 Canvas 眼睑覆盖：肤色覆盖眼白后画一条柔和弧线；不替换 SVG/角色资产，不改变比例。
- 呼吸通过在青蛙整体变换上叠加极小的纵向比例实现，背饰、面饰、颈饰、手持、光效一起变换；幅度约 ±0.6%，不夸张拉伸。
- 减少动态效果时，呼吸比例为 1，起伏为 0，不启动水波/眨眼 RAF。

## 4. 装扮和档案同步

- 主场景只使用 `DressUp.wearing()` 的当前档案快照；没有 `bf-growth` 缓存、独立角色或第二套装扮。
- `DressUp.reload()` 在 `pageshow`、`bf:profile`、`bf-outfit` 存储变化和重新进入时执行。
- 换装、卸下、刷新、服务重启及 B/C 档案切换均通过真实浏览器验证。
- 最近七天迷你小蛙继续调用 `DressUp.frogSvg()`，保持 v1.9.6 的 20px 完整视口和装扮同步；主场景改为 Canvas 不影响迷你小蛙。
- 档案头像、页眉品牌小蛙、首页和游戏场景未改动。

### 4.1 跨标签页防护

检查过程中发现旧标签页可能在另一个标签页切换档案后，把自己的旧缓存写回新活动档案。`web/assets/profile-bridge.js` 增加页面级 `pageUserId`：

- 页面加载时记录当前档案；
- `applyBootstrap` / `setProfile` 更新当前页面绑定；
- `syncNow` 发现 `pageUserId !== 当前活动 user_id` 时停止写回；
- 成长日记收到 `bf-active-user` 存储变化时重新加载到新档案，避免页眉和装扮分属两个档案。

这是防止跨档案串用的边界修复，不改变正常同页换装同步。

## 5. 布局、性能和隐私

- 只替换右侧 `.growth-frog-scene` 内部，保留成长日记统计、最近七天、最近小脚印、收藏、成就、纪念、链接和加载/错误结构。
- Canvas 绝对填满右卡，不覆盖文字或按钮；`contain: paint` 限制绘制边界。
- 使用单一 `ResizeObserver` 和单一 RAF；`pagehide` / `visibilitychange` 停止动画，`pageshow` 恢复；`destroy()` 清理监听。
- 不新增网络请求、后端接口、数据库字段或成长日记专属缓存键。
- 四套天空主题继续从 `SkyTheme.palette()` 取色；白天、黎明、傍晚、黑夜均检查无横向滚动和空画布。
- 无 Emoji、Unicode 图标、系统表情、网络图片或新美术资源。

## 6. 修改文件

- `web/growth.html`
- `web/assets/growth.css`
- `web/assets/growth-diary.js`
- `web/assets/calm-pond.js`
- `web/assets/profile-bridge.js`
- `app/server.py`（版本号）
- `tests/selfcheck_v198.py`
- `tests/browser_ui_v198.py`
- `tests/fixtures_v198.py`
- `tests/selfcheck_v196.py` / `tests/browser_ui_v196.py`（适配 Canvas 场景并保留装扮回归）
- `tests/browser_ui_v197.py`、v1.9.3/v1.9.4/v1.9.5/UI 版本断言
- `CHANGELOG.md`、`README.md`、`docs/ARCHITECTURE.md`

## 7. 验收

### 7.1 v1.9.8

- `tests/selfcheck_v198.py`：27 passed。
- `tests/browser_ui_v198.py`：32 passed。
- 覆盖：默认/单件/多件/C 档案、切回 B 不串用、换装/卸下/刷新、起伏/固定水面/水波/眨眼/呼吸、页面隐藏恢复、减少动态效果、四主题、1920/1440/1024/800/600px、Canvas 实际像素非空。

### 7.2 回归

- v1.9.7：`selfcheck_v197.py` 39、`browser_ui_v197.py` 39。
- v1.9.6：`selfcheck_v196.py` 20、`browser_ui_v196.py` 18。
- v1.9.5：28 + 74。
- v1.9.4：36 + 11 + 53 + 8。
- v1.9.3 视觉静态 11；v1.9.2 UI 静态 10；基础 UI 静态 15。
- v1.9.0/1.9.1：29/12；v1.8.1/1.8.2/1.8.3/1.8.4：33/36/52/53。
- 单轮逻辑 36；v1.8.3 单轮 8；v1.8.4 单轮 14、UI 17；去噪与映射测试通过。
- `selfcheck_monitor.py` 8 项通过，EDF replay 因无样本阻塞。

### 7.3 证据

- `outputs/v1.9.8/v198-growth-c-1440.png`
- `outputs/v1.9.8/v198-growth-600.png`、`v198-growth-800.png`、`v198-growth-1024.png`、`v198-growth-1920.png`
- `outputs/v1.9.8/v198-growth-animation.gif`、`v198-growth-animation-contact-sheet.png`
- `outputs/v1.9.8/v198-growth-c-scene.png`、`v198-growth-default-scene.png`
- `outputs/v1.9.8/v198-growth-before-after-scene.png`
- `outputs/v1.9.8/v198-growth-compare-c-1440.png` 与 `v198-calm-compare-c-1440.png`
- 四主题：`v198-growth-dawn-1440.png`、`day`、`dusk`、`night`
- `outputs/v1.9.8/result.json`

修改前后场景对照使用 v1.9.7 的 `outputs/v1.9.7/v197-growth-c.png` 作为旧版输入，仅裁剪右卡；旧截图的主题/时间可能与新版不完全一致，新版主对照采用白天主题。

## 8. 未验证事项

- 自动化截图基于 Edge headless/CDP，不能替代真实显示器、环境光和触屏/儿童可用性测试。
- GIF 为 12 帧、约 180ms/帧的连续帧，不是高帧率录屏；不逐帧评审所有主题的美学。
- 无 Xmuse 真机与 EDF 回放样本；校准硬件时序不在本轮重新验证。
- 8010 在核验时没有监听进程，未验证其旧服务运行版本。
- 跨标签页 `pageUserId` 防护做了实现、单页回归和双标签页 C→B 隔离实测：旧页收到 `bf-active-user` 后重载为 B，C 的服务端装扮保持；不代表所有 BFCache 场景均已覆盖。

## 9. 发布状态

- 应用版本已提升到 `1.9.8`。
- 本轮不迁移 Schema，不创建迁移备份；真实库不写入测试数据。
- 发布提交、`origin/main` 和 `v1.9.8` 标签以验收后的仓库记录为准。
