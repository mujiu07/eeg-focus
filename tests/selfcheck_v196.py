#!/usr/bin/env python3
"""v1.9.6 静态契约：成长日记复用装扮系统，不新建角色状态。"""
from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import difficulty  # noqa: E402
from app.storage import SCHEMA_VERSION, StorageManager  # noqa: E402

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
    diary = read("web/assets/growth-diary.js")
    dress = read("web/assets/dressup.js")
    growth_css = read("web/assets/growth.css")

    check("成长日记主场景使用可重绘宿主而非固定 data-frog",
          'id="growth-scene-frog"' in growth and 'data-frog="growth-scene"' not in growth)
    check("成长日记加载装扮公共脚本",
          "assets/dressup.js" in growth and growth.index("assets/dressup.js") < growth.index("assets/growth-diary.js"))
    check("成长日记加载装扮光效样式",
          "assets/dressup.css" in growth)
    check("成长日记主场景由共享 CalmPond + DressUp Canvas 渲染",
          "CalmPond.create" in diary and "DressUp.wearing" in diary
          and "growth-pond-canvas" in growth and "DressUp.drawCanvas" in read("web/assets/calm-pond.js"))
    check("成长日记迷你小蛙也复用同一渲染器",
          'frogMarkup("growth-day-frog")' in diary and "FrogArt.svg({ className: \"growth-day-frog\" })" not in diary)
    check("成长日记在 pageshow/档案切换/存储变化后重读穿搭",
          "DressUp.reload" in diary and 'addEventListener("pageshow"' in diary
          and 'addEventListener("bf:profile"' in diary and 'addEventListener("storage"' in diary)
    check("装扮公共模块暴露 reload 且读取 bf-outfit",
          "function reload()" in dress and "reload: reload" in dress
          and "wearing = readWear();" in dress)
    check("frogSvg 复用完整装扮视口并支持场景 class",
          "function frogSvg(outfit, options)" in dress and "opts.className" in dress
          and 'viewBox="${viewBox}"' in dress and 'back.join("") + frogBodySvg(set) + front.join("") + fx' in dress)
    check("成长日记主场景画布完整承载头饰/背饰/光效且不裁切",
          ".growth-pond-canvas" in growth_css and "width: 100%" in growth_css
          and "height: 100%" in growth_css and ".growth-day .dress-frog" in growth_css)
    check("不新增成长日记专属装扮缓存键",
          "bf-growth" not in diary and "localStorage.setItem" not in diary
          and 'event.key === "bf-outfit"' in diary)
    check("成长日记保留原有布局与隐藏加载逻辑",
          "growth-content" in growth and "growth-loading" in growth
          and "growth-first-empty" in diary and "growth-error" in growth)
    check("装扮图层顺序保持 背饰→本体→正饰→光效",
          'back.join("") + frogBodySvg(set) + front.join("") + fx' in dress)
    check("成长日记不新增头像/角色图片素材",
          not list((ROOT / "web/assets/growth").glob("*")) if (ROOT / "web/assets/growth").exists() else True)

    # 业务红线：只做显示同步，不改算法、Schema、价格、起点和休息。
    check("应用版本提升到 v1.9.8",
          'version="1.9.8"' in read("app/server.py"))
    check("Schema 仍为 4", SCHEMA_VERSION == 4)
    check("玩法参数仍为 v1.9.4", difficulty.PARAMS_VERSION == "v1.9.4")
    round_js = read("web/assets/focus-round.js")
    check("初始蓄力仍为 10%", "startEnergy: 10" in round_js)
    check("休息机制仍为 2 秒 / 2.5% 退出",
          "restAfterSec: 2.0" in round_js and "restExitEnergy: 2.5" in round_js)
    prices = [int(m.group(1)) for m in re.finditer(r'id:\s*"[^"]+",.*?price:\s*(\d+)', dress, re.S)]
    check("商城价格未被本次改动重定价", prices and min(prices) == 24 and max(prices) == 240)

    with tempfile.TemporaryDirectory() as td:
        store = StorageManager(td)
        user = store.create_user("装扮同步测试", "avatar_01")
        store.sync_state(user["user_id"], {
            "settings": {"bf-owned": ["hat-leaf"], "bf-outfit": {"hat": "hat-leaf"}},
            "owned": ["hat-leaf"],
        })
        boot = store.bootstrap(user["user_id"])
        check("装扮仍通过现有 user_settings 保存",
              boot["settings"].get("bf-outfit") == {"hat": "hat-leaf"},
              boot["settings"].get("bf-outfit"))

    print()
    print(f"{len(passed)} passed, {len(fails)} failed")
    if fails:
        print("failed:", ", ".join(fails))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
