#!/usr/bin/env python3
"""v1.9.8 成长日记动态池塘：静态、素材复用与边界契约。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import calibration, difficulty  # noqa: E402
from app.storage import SCHEMA_VERSION  # noqa: E402

passed: list[str] = []
fails: list[str] = []


def check(name: str, cond: bool, detail=""):
    if cond:
        passed.append(name)
        print(f"PASS {name}")
    else:
        fails.append(name)
        print(f"FAIL {name}" + (f" — {detail}" if detail else ""))


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def main():
    growth = read("web/growth.html")
    css = read("web/assets/growth.css")
    diary = read("web/assets/growth-diary.js")
    pond = read("web/assets/calm-pond.js")
    scene_block = growth[growth.index('class="growth-frog-scene"'):growth.index('</section>', growth.index('class="growth-frog-scene"'))]

    check("成长日记主场景保留可重绘宿主与画布",
          'id="growth-scene-frog"' in growth and 'id="growth-pond-canvas"' in growth
          and 'class="growth-pond-canvas"' in growth)
    check("成长日记主场景不再使用 CSS 圆形/占位小蛙",
          "frog-emoji" not in growth and "frog-emoji" not in css
          and "growth-frog-scene .lily" not in css and "growth-frog-scene .ripple" not in css
          and "growth-frog-scene .sun" not in css)
    check("成长日记场景没有 Emoji/Unicode 图标替代角色",
          not re.search(r"[\U0001F000-\U0001FAFF]", scene_block)
          and not re.search(r"[\u2600-\u27BF]", scene_block))
    check("成长日记场景加载共享池塘脚本且顺序正确",
          "assets/calm-pond.js" in growth
          and growth.index("assets/dressup.js") < growth.index("assets/calm-pond.js")
          and growth.index("assets/calm-pond.js") < growth.index("assets/growth-diary.js"))
    check("成长日记主场景直接创建共享 CalmPond 场景",
          "CalmPond.create" in diary and 'scene: "growth"' in diary
          and "growth-pond-canvas" in diary)
    check("成长日记通过场景参数调整起伏幅度",
          "bobMin: 5" in diary and "bobMax: 8" in diary and "breathing: true" in diary)
    check("成长日记保留 DressUp.reload 与当前档案单一来源",
          "DressUp.reload" in diary and "DressUp.wearing" in diary
          and "localStorage.setItem" not in diary and "bf-growth" not in diary)
    check("成长日记不在主场景另绘角色或自动跳跃",
          "frogMarkup(\"growth-diary-frog\")" not in diary
          and "growth-scene-frog\").innerHTML" not in diary
          and "hop(" not in diary)
    check("成长日记在换装/档案/存储/恢复/隐藏时刷新或暂停",
          'addEventListener("bf:profile"' in diary and 'addEventListener("storage"' in diary
          and 'addEventListener("pagehide"' in diary and 'addEventListener("visibilitychange"' in diary
          and 'addEventListener("pageshow"' in diary)
    check("成长日记主场景 Canvas 填满卡片且可裁切",
          "growth-pond-scene" in css and "position: absolute" in css
          and "growth-pond-canvas" in css and "width: 100%" in css and "height: 100%" in css
          and "overflow: hidden" in css)
    check("最近七天迷你小蛙仍复用同一 DressUp SVG",
          'frogMarkup("growth-day-frog")' in diary and ".growth-day .dress-frog" in css)
    check("成长日记保留原有信息结构和加载状态",
          all(x in growth for x in ["growth-loading", "growth-error", "growth-content", "growth-week",
                                    "growth-outfits", "growth-achievements"]))
    check("共享池塘仍复用 PondEffects 荷叶与 DressUp Canvas 角色",
          "PE.paintLily" in pond and "PE.paintFrog" in pond and "DressUp.drawCanvas" in pond
          and "DressUp.skinEllipses" in pond)
    check("共享池塘支持场景化的幅度/尺寸/呼吸参数",
          "opts.bobMin" in pond and "opts.bobMax" in pond and "opts.scaleBoost" in pond
          and "opts.breathing" in pond and "heightFit" in pond
          and "opts.heightFit ?" in pond)
    check("共享池塘保留校准默认参数与跳跃接口",
          "const bobMin = Number.isFinite(opts.bobMin) ? opts.bobMin : BOB_MIN" in pond
          and "const scaleBoost = Number.isFinite(opts.scaleBoost) ? opts.scaleBoost : 1" in pond
          and "function hop()" in pond and "BOB_PERIOD_SEC = 4.0" in pond)
    check("共享池塘支持 ResizeObserver 清理，避免重复循环",
          "new ResizeObserver" in pond and "destroy: function" in pond and "disconnect()" in pond)
    check("水波中心固定在荷叶水面而不是青蛙身体",
          "const waterY = baseLilyY + 8" in pond and "drawRipples(waterY)" in pond)
    check("主场景不新增高频请求、后端接口或数据库字段",
          "fetch(" not in diary and "XMLHttpRequest" not in diary
          and diary.count("C.api(") == 1)
    check("旧标签页不能把旧档案缓存写回新活动档案",
          "pageUserId" in read("web/assets/profile-bridge.js")
          and "pageUserId !== uid" in read("web/assets/profile-bridge.js"))
    check("应用版本提升到 1.9.8", 'version="1.9.8"' in read("app/server.py"))
    check("Schema 仍为 4", SCHEMA_VERSION == 4)
    check("玩法参数仍为 v1.9.4", difficulty.PARAMS_VERSION == "v1.9.4")
    check("校准协议仍为 daily_v4", calibration.PROTOCOL_VERSION == "daily_v4")
    check("校准刺激条件仍为 v2", calibration.STIMULUS_CONDITION.get("version") == "calm_pond_open_eyes_v2")
    check("正式游戏初始蓄力/休息参数未变化",
          "startEnergy: 10" in read("web/assets/focus-round.js")
          and "restAfterSec: 2.0" in read("web/assets/focus-round.js")
          and "restExitEnergy: 2.5" in read("web/assets/focus-round.js"))
    check("未新增成长日记专用角色图片或美术素材",
          not (ROOT / "web/assets/growth").exists()
          and not any((ROOT / "web/assets" / name).exists() for name in ["growth-frog.svg", "growth-pond.png"]))
    check("v1.9.8 开发报告存在", (ROOT / "docs/DEV-REPORT-v1.9.8.md").exists())

    print(f"\n{len(passed)} passed, {len(fails)} failed")
    if fails:
        print("FAILED:", "; ".join(fails))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
