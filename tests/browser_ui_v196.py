#!/usr/bin/env python3
"""v1.9.6 真实浏览器验收：成长日记同步当前档案装扮。

前置：隔离服务（默认 8020，使用 tests/fixtures_v196.py 的数据）和
Edge/Chromium CDP（默认 9333）。只读写隔离库，不触碰真实档案。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from browser_ui_v192 import CDP  # noqa: E402

DEFAULT_OUT = ROOT / ".deepworks" / "tmp" / "v196" / "browser"
SIZES = [(1920, 1080), (1440, 1000), (1024, 768), (800, 700), (600, 760)]


def get(url):
    return json.loads(urllib.request.urlopen(url, timeout=10).read().decode())


class Runner:
    def __init__(self, base, cdp, out, uid_b, uid_c):
        self.base = base.rstrip("/")
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.uid_b = uid_b
        self.uid_c = uid_c
        self.cdp = CDP(cdp, self.base + "/profiles.html?next=growth.html")
        self.cdp.preload("sessionStorage.setItem('bf-dev-testing','1');"
                         "sessionStorage.setItem('bf-dev-tutorial-done','1');"
                         "localStorage.setItem('bf-dev-tutorial-done','1');")
        self.cdp.viewport(1440, 1000)
        self.passed = 0
        self.failed = []
        self.evidence = {}

    def check(self, name, cond, detail=""):
        if cond:
            self.passed += 1
            print(f"PASS {name}")
        else:
            self.failed.append({"name": name, "detail": detail})
            print(f"FAIL {name}" + (f" — {detail}" if detail else ""))

    def shot(self, name):
        self.cdp.shot(self.out / f"{name}.png")

    def choose(self, uid, next_page="growth.html"):
        self.cdp.goto(self.base + "/profiles.html?next=" + next_page, 1.0)
        for _ in range(30):
            if self.cdp.eval(f"!!document.querySelector('[data-id=\"{uid}\"]')"):
                break
            time.sleep(.1)
        self.cdp.eval(f"document.querySelector('[data-id=\"{uid}\"]')?.click()")
        # 不能只判断 href 里是否含 next_page：profiles.html?next=growth.html
        # 本身就包含该字符串。等 applyBootstrap 写入当前 uid 后再跳转。
        for _ in range(40):
            state = self.cdp.eval("""(() => {
              let active = null;
              try { active = JSON.parse(localStorage.getItem('bf-active-user') || 'null'); } catch (_) {}
              return {path: new URL(location.href).pathname,
                      uid: active && active.user_id};
            })()""")
            if state and state["uid"] == uid and state["path"].endswith("/" + next_page):
                break
            time.sleep(.15)
        self.cdp.goto(self.base + "/" + next_page, 1.2)
        for _ in range(30):
            if self.cdp.eval("!!(window.GrowthScene && GrowthScene.snapshot && document.getElementById('growth-pond-canvas'))"
                             " && !document.getElementById('growth-content')?.classList.contains('hidden')"):
                break
            time.sleep(.1)

    def wearing(self):
        return self.cdp.eval("window.DressUp && DressUp.wearing ? DressUp.wearing() : null")

    def open_wear(self):
        self.cdp.eval("window.DressUp && DressUp.open('wear')")
        time.sleep(.45)

    def close_wear(self):
        self.cdp.eval("document.getElementById('dress-close')?.click()")
        time.sleep(.25)

    def click_wear(self, item_id):
        ok = self.cdp.eval(
            f"(() => {{ const b=document.querySelector('.wear-opt[data-id=\"{item_id}\"]');"
            "if (!b) return false; b.click(); return true; })()"
        )
        time.sleep(.35)
        return ok

    def growth_state(self):
        return self.cdp.eval("""(() => {
          const host = document.getElementById('growth-scene-frog');
          const canvas = document.getElementById('growth-pond-canvas');
          const scene = document.querySelector('.growth-frog-scene');
          if (!host || !canvas || !window.GrowthScene || !GrowthScene.snapshot) return null;
          const h = host.getBoundingClientRect();
          const c = canvas.getBoundingClientRect();
          const sc = scene.getBoundingClientRect();
          const snap = GrowthScene.snapshot();
          const dots = [...document.querySelectorAll('.growth-day .dress-frog')];
          return {
            name: document.getElementById('growth-name')?.textContent || '',
            wearing: window.DressUp ? DressUp.wearing() : null,
            outfit: snap && snap.outfit,
            sceneName: snap && snap.scene,
            canvasPainted: (() => {
              try {
                const x = canvas.getContext('2d');
                const d = x.getImageData(0, 0, canvas.width, canvas.height).data;
                let n = 0;
                for (let i = 0; i < d.length; i += 160) if (d[i] !== 255 || d[i + 1] !== 255 || d[i + 2] !== 255) n++;
                return n > 20;
              } catch (_) { return false; }
            })(),
            host: {w: Math.round(h.width), h: Math.round(h.height)},
            canvas: {w: Math.round(c.width), h: Math.round(c.height),
                     left: Math.round(c.left), right: Math.round(c.right),
                     top: Math.round(c.top), bottom: Math.round(c.bottom)},
            scene: {left: Math.round(sc.left), right: Math.round(sc.right),
                    top: Math.round(sc.top), bottom: Math.round(sc.bottom)},
            mini: dots.length,
            miniSizes: dots.map(x => Math.round(x.getBoundingClientRect().width)),
            overflow: document.documentElement.scrollWidth > innerWidth + 1
          };
        })()""")

    def run(self):
        B, C = self.uid_b, self.uid_c
        # B 默认档案：无装扮也必须有完整小蛙。
        self.choose(B)
        default = self.growth_state()
        self.evidence["default"] = default
        self.check("默认档案显示小蛙且不串用其他档案装扮",
                   default and default["name"] == "小满"
                   and all(v is None for v in default["wearing"].values()), default)
        self.check("默认小蛙在共享池塘 Canvas 中完整可见",
                   default and default["sceneName"] == "growth" and default["canvasPainted"]
                   and default["canvas"]["w"] > 100, default)
        self.shot("growth-default-1440")

        # 单件：通过首页真实装扮面板穿一件。
        self.cdp.goto(self.base + "/index.html", 1.2)
        self.open_wear()
        self.check("单件装扮选项存在", self.click_wear("hat-leaf"), "hat-leaf")
        self.close_wear()
        self.cdp.goto(self.base + "/growth.html", 1.5)
        single = self.growth_state()
        self.evidence["single"] = single
        self.check("换装后成长日记立即同步单件", single and single["wearing"].get("hat") == "hat-leaf", single)
        self.check("单件装扮同步到池塘快照且未改变角色视口",
                   single and single["outfit"].get("hat") == "hat-leaf"
                   and single["canvas"] == default["canvas"], single)
        self.shot("growth-single-1440")

        # 多件：同一档案再穿面饰、颈饰。
        self.cdp.goto(self.base + "/index.html", 1.2)
        self.open_wear()
        ok_face = self.click_wear("face-star")
        ok_neck = self.click_wear("neck-scarf")
        self.check("多件兼容装扮可穿戴", ok_face and ok_neck, (ok_face, ok_neck))
        self.close_wear()
        self.cdp.goto(self.base + "/growth.html", 1.5)
        multi = self.growth_state()
        self.evidence["multi"] = multi
        wm = multi["wearing"] if multi else {}
        self.check("多件装扮完整同步", wm.get("hat") == "hat-leaf" and wm.get("face") == "face-star"
                   and wm.get("neck") == "neck-scarf", multi)
        self.shot("growth-multi-1440")

        # 刷新后仍保持。
        self.cdp.goto(self.base + "/growth.html", 1.2)
        refreshed = self.growth_state()
        self.check("页面刷新后装扮保持", refreshed and refreshed["wearing"] == wm, refreshed)

        # 卸下全部，重新进入成长日记。
        self.cdp.goto(self.base + "/index.html", 1.2)
        self.open_wear()
        self.cdp.eval("document.getElementById('wear-clear')?.click()")
        time.sleep(.35)
        self.close_wear()
        self.cdp.goto(self.base + "/growth.html", 1.4)
        cleared = self.growth_state()
        self.evidence["cleared"] = cleared
        self.check("更换及卸下后成长日记回到默认小蛙",
                   cleared and all(v is None for v in cleared["wearing"].values()), cleared)
        self.shot("growth-cleared-1440")

        # 另一档案：C 的肤色、皇冠、翅膀、光晕必须整套出现，不能沿用 B。
        self.choose(C)
        c = self.growth_state()
        self.evidence["profile_c"] = c
        wc = c["wearing"] if c else {}
        self.check("切换档案展示对应档案装扮",
                   c and c["name"] == "小禾" and wc.get("skin") == "skin-sky"
                   and wc.get("hat") == "hat-crown" and wc.get("back") == "back-wing"
                   and wc.get("aura") == "aura-glow", c)
        self.check("另一档案未沿用 B 的默认帽子/肤色",
                   wc.get("hat") != "hat-leaf" and wc.get("skin") is not None, c)
        self.check("跨档案主场景无裁切且居中",
                   c and c["canvas"]["left"] >= c["scene"]["left"] - 1
                   and c["canvas"]["right"] <= c["scene"]["right"] + 1
                   and c["canvas"]["top"] >= c["scene"]["top"] - 1
                   and c["canvas"]["bottom"] <= c["scene"]["bottom"] + 1, c)
        self.shot("growth-profile-c-1440")

        # 首页 SVG 与成长日记 Canvas 读取同一份 DressUp 装扮。
        self.cdp.goto(self.base + "/index.html", 1.4)
        home_wear = self.wearing()
        home_svg = self.cdp.eval("DressUp.frogSvg()")
        home_outfit_nodes = self.cdp.eval("document.getElementById('pondFrogOutfit')?.querySelectorAll('path,ellipse,circle,rect,line').length || 0")
        self.evidence["home"] = {"wearing": home_wear, "svg_len": len(home_svg or ""),
                                 "outfit_nodes": home_outfit_nodes}
        self.check("首页使用当前档案完整装扮", home_wear == wc and home_svg, home_wear)
        self.shot("home-profile-c-1440")

        self.cdp.goto(self.base + "/growth.html", 1.4)
        growth_wear = self.cdp.eval("DressUp.wearing()")
        growth_scene = self.cdp.eval("GrowthScene.snapshot().outfit")
        self.check("首页与成长日记读取同一份 DressUp 装扮",
                   growth_wear == wc and growth_scene == wc)

        # 游戏：开发者演示使用同一档案，检查画布/起始卡片有非空小蛙。
        self.cdp.eval("sessionStorage.setItem('bf-dev-testing','1');sessionStorage.setItem('bf-dev-tutorial-done','1');")
        self.cdp.goto(self.base + "/game.html?demo=1&dev=1&sec=60", 2.4)
        game = self.cdp.eval("""(() => {
          const c = document.querySelector('#start-cue .cue-frog');
          let opaque = 0;
          if (c) {
            const x = c.getContext('2d'), d = x.getImageData(0, 0, c.width, c.height).data;
            for (let i = 3; i < d.length; i += 4) if (d[i] > 10) opaque++;
          }
          return {href: location.href, wearing: window.DressUp ? DressUp.wearing() : null,
                  svg: window.DressUp ? DressUp.frogSvg() : '',
                  cue: !!c, opaque, start: document.getElementById('start-cue')?.className || ''};
        })()""")
        self.evidence["game"] = {k: v for k, v in game.items() if k != "svg"}
        self.check("游戏使用当前档案完整装扮", game["wearing"] == wc and game["svg"] == home_svg, game)
        self.check("游戏起始卡片绘制了非空小蛙", game["cue"] and game["opaque"] > 150, game)
        self.shot("game-profile-c-start-1440")
        time.sleep(4.2)
        self.shot("game-profile-c-play-1440")

        # 多个窗口尺寸：不横向溢出，主小蛙完整落在场景内。
        size_ok = True
        size_rows = []
        for w, h in SIZES:
            self.cdp.viewport(w, h)
            self.cdp.goto(self.base + "/growth.html", 1.1)
            s = self.growth_state()
            row = {"size": [w, h], "overflow": s["overflow"] if s else None,
                   "canvas": s["canvas"] if s else None, "mini": s["miniSizes"][:3] if s else None}
            size_rows.append(row)
            if not s or s["overflow"] or s["canvas"]["left"] < s["scene"]["left"] - 1 \
                    or s["canvas"]["right"] > s["scene"]["right"] + 1 \
                    or s["canvas"]["top"] < s["scene"]["top"] - 1 \
                    or s["canvas"]["bottom"] > s["scene"]["bottom"] + 1:
                size_ok = False
            if w in (1024, 800, 600):
                self.shot(f"growth-profile-c-{w}")
        self.evidence["sizes"] = size_rows
        self.check("1920/1440/1024/800/600 均无横向溢出且主小蛙不裁切", size_ok, size_rows)
        self.cdp.viewport(1440, 1000)

        # 切回 B 再确认一次，防止测试过程把 C 装扮缓存串到 B。
        self.choose(B)
        back_b = self.growth_state()
        self.check("切回 B 后恢复 B 的默认装扮",
                   back_b and all(v is None for v in back_b["wearing"].values()), back_b)

        result = {"passed": self.passed, "failed": self.failed, "evidence": self.evidence}
        (self.out / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"passed": self.passed, "failed": len(self.failed)}, ensure_ascii=False))
        return 1 if self.failed else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8020")
    ap.add_argument("--cdp", default="http://127.0.0.1:9333")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--fixture", default=str(ROOT / ".deepworks/tmp/v196-data/fixture.json"))
    ap.add_argument("--user-b", default="")
    ap.add_argument("--user-c", default="")
    args = ap.parse_args()
    manifest = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
    b = args.user_b or manifest["users"]["B"]["user_id"]
    c = args.user_c or manifest["users"]["C"]["user_id"]
    runner = Runner(args.base, args.cdp, args.out, b, c)
    try:
        return runner.run()
    finally:
        runner.cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
