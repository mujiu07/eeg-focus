# 专注小蛙 v1.9.6 开发报告：成长日记装扮同步

应用版本：`1.9.6`
玩法参数版本：`v1.9.4`
数据库 Schema：`4`（未变更）
发布日期：2026-11-30

## 1. 目标与结论

v1.9.5 的成长日记主场景和“最近七天”小蛙仍使用 `FrogArt.svg()` 的固定默认形象；首页池塘和游戏画布则通过 `DressUp` 读取当前档案的 `bf-outfit`，因此同一位玩家在成长日记里看不到自己已经装备的肤色、帽子、面饰、围巾、背饰与光效。

v1.9.6 不再为成长日记单独绘制角色，而是直接复用装扮系统的公共 `DressUp.frogSvg()`。成长日记、首页和游戏现在读取同一个当前档案装扮状态、同一套 SVG 图层顺序和同一套装扮几何；没有新增角色状态、图片素材或数据库字段。

## 2. 现有链路与根因

- 初始与头像素材：`FrogArt` 负责通用小蛙原型和页面静态小蛙；它不读取商城装扮。
- 装扮状态：`web/assets/dressup.js` 的 `wearing` 从当前档案缓存 `bf-outfit` 读取，商城购买和成就解锁分别写入 `bf-owned` / `bf-achievements`。
- 档案隔离：`Profile.applyBootstrap()` 在切换档案时先 `clearProfileCache()`，再把目标档案的 `bf-outfit` 写回 localStorage；因此同一浏览器只缓存当前档案的装扮，不会把 B 的帽子串给 C。
- 首页：`applyHeroOutfit()` 把背饰、本体肤色和正饰分别写入首页 SVG 的三个分组。
- 游戏：`drawFrog()` / 转场卡片调用 `DressUp.skinEllipses()`、`skinMouth()` 和 `drawCanvas()`，已经支持完整装扮。
- 成长日记：v1.9.5 的主场景是 `data-frog="growth-scene"`，由 `FrogArt.mountAll()` 挂载固定默认小蛙；“最近七天”也直接调用 `FrogArt.svg()`。这是本版需要修复的唯一根因。

## 3. 实现

### 3.1 复用现有装扮渲染器

`web/assets/dressup.js`：

- `frogSvg(outfit, options)` 增加可选 `options.className` 和 `options.viewBox`，默认仍使用完整装扮视口 `-44 -50 88 92`，不改变现有商城/装扮预览。
- 新增 `DressUp.reload()`：从 `bf-outfit` 重新读取 `wearing`、重新读取 `bf-owned`、复核可穿性，然后刷新首页和已打开面板。
- 导出 `reload`；不新增 `bf-growth-*` 等独立缓存键。

`web/assets/growth-diary.js`：

- 新增 `frogMarkup(className)`：优先调用 `DressUp.frogSvg(null, { className })`，仅在装扮模块不可用时回退到 `FrogArt`。
- 主场景从固定 `data-frog` 宿主改为 `#growth-scene-frog`，在成长日记加载时立即写入当前档案的完整 SVG。
- “最近七天”有数据的日期复用同一函数，迷你小蛙也跟随当前档案装扮。
- `pageshow`、`bf:profile`、`storage`（`bf-outfit`）事件触发 `DressUp.reload()` 并重绘主场景和已渲染的每日小蛙；页面刷新、档案切换和其他标签页换装都不会保留上一位档案的搭配。

### 3.2 页面与尺寸

`web/growth.html`：

- 移除主场景的 `data-frog="growth-scene"`，改为 `id="growth-scene-frog"`。
- 在 `growth.css` 之后加载 `dressup.css`，让星星尾迹、守护神光焰等光效 SVG 的 `.fx-*` 样式可用；只加载样式，不初始化装扮面板。
- 保留原有成长日记布局、背景、导航、统计、最近记录、收藏和成就区域。

`web/assets/growth.css`：

- 主场景 `.dress-frog` 设为 104×104，保持角色与原 92px 容器的视觉大小；`overflow: visible` 允许皇冠、翅膀和光效超出宿主但不超出场景。
- 每日迷你小蛙设为 20×20，仍保留完整 SVG 视口，不裁掉头部装饰。
- 场景本身已有 `overflow: hidden`，本次尺寸在 600px 窄屏仍完整落在池塘场景内。

## 4. 验收

### 4.1 隔离 fixture

`tests/fixtures_v196.py` 在 v1.9.0 的成长数据上生成两套档案：

- B“小满”：默认无装扮，用于默认、单件、多件、卸下、刷新。
- C“小禾”：`skin-sky` 天空肤色、`hat-crown` 皇冠、`back-wing` 蜻蜓翅膀、`aura-glow` 荷叶光晕，用于跨档案和三场景一致性。

数据写入 `.deepworks/tmp/v196-data`，服务使用 8020 端口；不读取或修改 `~/Documents/专注小蛙` 的真实库。

### 4.2 静态契约

```bash
FOCUS_FROG_DATA_DIR="$PWD/.deepworks/tmp/v196-data" \
  .venv/bin/python tests/selfcheck_v196.py
```

结果：**20 passed, 0 failed**。覆盖主场景非固定 `data-frog`、装扮脚本/样式加载、`DressUp.frogSvg` / `reload`、图层顺序、成长页布局保留、无新增装扮缓存键、Schema/价格/起点/休息不变。

### 4.3 真实浏览器

```bash
.venv/bin/python tests/browser_ui_v196.py \
  --base http://127.0.0.1:8020 --cdp http://127.0.0.1:9333 \
  --out .deepworks/tmp/v196/browser \
  --fixture .deepworks/tmp/v196-data/fixture.json
```

结果：**18 passed, 0 failed**。覆盖：

1. 默认小蛙：B 无装扮时完整显示默认小蛙，shapeCount 10。
2. 单件：在首页真实装扮面板穿上 `hat-leaf` 后进入成长日记，立即出现大荷叶帽。
3. 多件：同一档案再穿 `face-star`、`neck-scarf`，帽子/面饰/围巾同时同步。
4. 卸下：面板“全部卸下”后成长日记恢复默认小蛙。
5. 刷新：成长日记刷新后仍保持多件装扮。
6. 跨档案：切换 C 后显示天空肤色、皇冠、翅膀、光晕，B 的面饰/围巾未串入；切回 B 又恢复默认。
7. 一致性：首页、成长日记和游戏页的 `DressUp.frogSvg()` 输出一致；游戏起始卡片画布有非空小蛙，游戏运行画面显示同一套装扮。
8. 窗口：1920×1080、1440×1000、1024×768、800×700、600×760 均无横向滚动，主小蛙完整落在场景内；600px 截图单独留存。
9. 服务重启：隔离服务停止并以同一 fixture 重启后，页面刷新仍能读取同一档案装扮（见下方重启记录）。

自动采样证据：[browser-result.json](../outputs/v1.9.6/browser-result.json)。

### 4.4 既有回归

- `tests/selfcheck_v195.py`：28 passed
- `tests/selfcheck_v194.py`：35 passed
- `tests/selfcheck_v194_charge.js`：11 passed
- `tests/browser_ui_v194.py`：53 passed
- `tests/browser_ui_v194_rest.py`：8 passed
- v1.8.1 / v1.8.2 / v1.8.3 / v1.8.4：33 / 36 / 52 / 53 passed
- v1.9.0 / v1.9.1：29 / 12 passed
- v1.8.3 单轮 / v1.8.4 单轮 / v1.8.4 UI：8 / 14 / 17 passed
- v1.9.2 UI 静态 / v1.9.3 视觉静态 / 基础 UI 静态：10 / 11 / 15 passed
- 单轮逻辑 / 去噪 / 计分映射：36 / 全部 / 全部通过
- `selfcheck_monitor.py`：8 项通过；EDF replay 仍因当前工作区没有 EDF 样本阻塞，和 v1.9.5 相同，不是本版回归。

说明：v1.9.4/v1.9.5 旧测试中的版本断言已同步为当前应用版本 `1.9.6`，只改版本检查，不改变断言业务。

## 5. 证据

- 三场景同装扮对照：[outfit-c-three-scenes.png](../outputs/v1.9.6/outfit-c-three-scenes.png)
- 首页同装扮：[home-profile-c-1440.png](../outputs/v1.9.6/home-profile-c-1440.png)
- 游戏起始卡片：[game-profile-c-start-1440.png](../outputs/v1.9.6/game-profile-c-start-1440.png)
- 游戏运行画面：[game-profile-c-play-1440.png](../outputs/v1.9.6/game-profile-c-play-1440.png)
- 成长日记默认：[growth-default-1440.png](../outputs/v1.9.6/growth-default-1440.png)
- 成长日记单件：[growth-single-1440.png](../outputs/v1.9.6/growth-single-1440.png)
- 成长日记多件：[growth-multi-1440.png](../outputs/v1.9.6/growth-multi-1440.png)
- 成长日记卸下：[growth-cleared-1440.png](../outputs/v1.9.6/growth-cleared-1440.png)
- C 档案成长日记：[growth-profile-c-1440.png](../outputs/v1.9.6/growth-profile-c-1440.png)
- 600px：[growth-profile-c-600.png](../outputs/v1.9.6/growth-profile-c-600.png)
- 完整截图与 JSON：[outputs/v1.9.6/evidence/](../outputs/v1.9.6/evidence/)

## 6. 范围与限制

- 不修改脑电特征、去噪、校准协议、正式游戏计分、10% 初始蓄力、2 秒归零休息、商城价格或 Schema 4。
- 不改变档案头像与游戏角色装扮的独立关系；头像仍由 `AvatarArt` 管理。
- 成长日记的页眉品牌小图标仍是品牌视觉，不参与玩家装扮；玩家形象以主场景和每日小蛙为准。首页页眉品牌图标同理只显示肤色，不叠加配饰。
- 当前没有 Xmuse 真机/EDF 样本，真机硬件链路和 EDF 回放仍不在本轮可验证范围。
- 自动截图基于 Edge headless + CDP 合成环境，不等同于真实显示器、环境光和儿童可用性测试。

## 7. 发布

- 仓库：`https://github.com/mujiu07/eeg-focus`
- 作者：`mujiu07 <mujiu07@users.noreply.github.com>`
- 应用版本：`1.9.6`
- 玩法参数版本：`v1.9.4`
- Schema：`4`
- 不移动 `v1.9.5` 及更早标签；发布时以 `mujiu07` 身份提交、推送 `main` 并创建 `v1.9.6` 标签。
