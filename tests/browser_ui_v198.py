#!/usr/bin/env python3
"""v1.9.8 真实浏览器验收：成长日记动态池塘场景。

前置：隔离服务（默认 8020，使用 tests/fixtures_v198.py）与 Edge/Chromium
CDP（默认 9333）。只读写隔离库，不接触真实档案。
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from browser_ui_v192 import CDP  # noqa: E402

DEFAULT_OUT = ROOT / ".deepworks" / "tmp" / "v198" / "browser"
C_OUTFIT = {
    "skin": "skin-sky", "hat": "hat-crown", "face": "face-star",
    "chest": None, "neck": "neck-scarf", "hand": None,
    "back": "back-wing", "aura": "aura-glow",
}
B_OUTFIT = {key: None for key in C_OUTFIT}


class Runner:
    def __init__(self, base: str, cdp: str, out: Path, uid_b: str, uid_c: str):
        self.base = base.rstrip("/")
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.uid_b = uid_b
        self.uid_c = uid_c
        self.cdp = CDP(cdp, self.base + "/profiles.html")
        self.cdp.preload(
            "sessionStorage.setItem('bf-dev-testing','1');"
            "sessionStorage.setItem('bf-dev-tutorial-done','1');"
        )
        self.cdp.viewport(1440, 1000)
        self.passed = 0
        self.failed: list[dict] = []
        self.evidence: dict = {}

    def check(self, name, cond, detail=""):
        if cond:
            self.passed += 1
            print("PASS", name)
        else:
            self.failed.append({"name": name, "detail": detail})
            print("FAIL", name, "—", detail)

    def shot(self, name, full=False):
        path = self.out / f"{name}.png"
        self.cdp.shot(path, full=full)
        return path

    def scene_rect(self):
        return self.cdp.eval("""(() => {
          const r = document.querySelector('.growth-frog-scene').getBoundingClientRect();
          return {x: r.x, y: r.y, width: r.width, height: r.height};
        })()""")

    def shot_scene(self, name):
        r = self.scene_rect()
        result = self.cdp.call("Page.captureScreenshot", {
            "format": "png",
            "captureBeyondViewport": True,
            "clip": {"x": r["x"], "y": r["y"], "width": r["width"], "height": r["height"], "scale": 1},
        })
        path = self.out / f"{name}.png"
        path.write_bytes(base64.b64decode(result["data"]))
        return path

    def state(self):
        return self.cdp.eval("""(() => {
          const host = document.getElementById('growth-scene-frog');
          const canvas = document.getElementById('growth-pond-canvas');
          const scene = document.querySelector('.growth-frog-scene');
          const s = window.GrowthScene && window.GrowthScene.snapshot ? GrowthScene.snapshot() : null;
          const rect = el => {
            if (!el) return null;
            const r = el.getBoundingClientRect();
            return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
                    h: Math.round(r.height), left: Math.round(r.left), right: Math.round(r.right),
                    top: Math.round(r.top), bottom: Math.round(r.bottom)};
          };
          return {
            name: document.getElementById('growth-name')?.textContent || '',
            wearing: window.DressUp ? DressUp.wearing() : null,
            snapshot: s,
            host: rect(host), canvas: rect(canvas), scene: rect(scene),
            legacy: document.querySelectorAll('.frog-emoji,.lily,.ripple,.sun').length,
            svgInHost: !!(host && host.querySelector('svg')),
            overflow: document.documentElement.scrollWidth > innerWidth + 1,
            sky: document.documentElement.dataset.sky,
            mini: [...document.querySelectorAll('.growth-day.has-data .dress-frog')].length,
            miniSizes: [...document.querySelectorAll('.growth-day .dress-frog')].map(x => Math.round(x.getBoundingClientRect().width)),
            canvasPainted: (() => {
              if (!canvas || !canvas.getContext) return false;
              try {
                const ctx = canvas.getContext('2d');
                const d = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
                let nonwhite = 0;
                for (let i = 0; i < d.length; i += 160) if (d[i] !== 255 || d[i + 1] !== 255 || d[i + 2] !== 255) nonwhite++;
                return nonwhite > 20;
              } catch (_) { return false; }
            })()
          };
        })()""")

    def wait_scene(self, timeout=8):
        t0 = time.time()
        while time.time() - t0 < timeout:
            s = self.state()
            if s and s.get("snapshot") and s.get("canvas") and s["canvas"]["w"] > 20:
                if self.cdp.eval("!document.getElementById('growth-content')?.classList.contains('hidden')"):
                    return s
            time.sleep(.12)
        return self.state()

    def choose(self, uid, expected):
        self.cdp.goto(self.base + "/profiles.html?next=growth.html", 1.0)
        self.cdp.eval("localStorage.setItem('bf-sky-mode','day')")
        self.cdp.eval(f"document.querySelector('[data-id=\"{uid}\"]')?.click()")
        state = None
        for _ in range(60):
            state = self.cdp.eval("""(() => {
              let active = null, outfit = null;
              try { active = JSON.parse(localStorage.getItem('bf-active-user') || 'null'); } catch (_) {}
              try { outfit = JSON.parse(localStorage.getItem('bf-outfit') || 'null'); } catch (_) {}
              return {uid: active && active.user_id, outfit, path: location.pathname,
                      scene: !!(window.GrowthScene && GrowthScene.snapshot)};
            })()""")
            if (state and state["uid"] == uid and state["path"].endswith("/growth.html")
                    and (expected is None or state.get("outfit") == expected) and state.get("scene")):
                break
            time.sleep(.15)
        time.sleep(.35)
        s = self.wait_scene()
        self.check(f"档案 {uid[-6:]} 进入成长日记并初始化池塘", s and s.get("snapshot")
                   and s["snapshot"].get("scene") == "growth", s)
        return s

    def set_outfit(self, outfit):
        self.cdp.eval("localStorage.setItem('bf-outfit', %s)" % json.dumps(json.dumps(outfit)))
        self.cdp.eval("window.dispatchEvent(new StorageEvent('storage', {key: 'bf-outfit'}))")
        time.sleep(.35)
        return self.state()

    def run(self):
        b = self.choose(self.uid_b, B_OUTFIT)
        self.evidence["default"] = b
        self.check("默认档案在动态池塘中无残留装扮",
                   b and b["wearing"] == B_OUTFIT
                   and b["snapshot"]["outfit"] == B_OUTFIT, b)
        self.check("主场景使用 Canvas 而非独立 SVG/CSS 小蛙",
                   b and b["host"] and b["canvas"] and not b["svgInHost"]
                   and b["legacy"] == 0 and b["canvasPainted"], b)
        self.check("场景画布尺寸正确且页面无横向溢出",
                   b and b["canvas"]["w"] > 100 and b["canvas"]["h"] >= 140
                   and not b["overflow"], b)
        self.shot("v198-growth-default-1440")
        self.shot_scene("v198-growth-default-scene")

        b_single = self.set_outfit({"hat": "hat-leaf"})
        self.check("单件装扮同步到动态池塘", b_single and b_single["wearing"].get("hat") == "hat-leaf"
                   and b_single["snapshot"]["outfit"].get("hat") == "hat-leaf", b_single)
        self.shot("v198-growth-single-1440")

        multi = {"hat": "hat-leaf", "face": "face-star", "neck": "neck-scarf"}
        b_multi = self.set_outfit(multi)
        wm = b_multi["snapshot"]["outfit"] if b_multi and b_multi["snapshot"] else {}
        self.check("多件装扮完整同步且不裁切",
                   b_multi and wm.get("hat") == "hat-leaf" and wm.get("face") == "face-star"
                   and wm.get("neck") == "neck-scarf"
                   and b_multi["canvas"]["left"] >= b_multi["scene"]["left"] - 1
                   and b_multi["canvas"]["right"] <= b_multi["scene"]["right"] + 1, b_multi)
        self.shot("v198-growth-multi-1440")

        c = self.choose(self.uid_c, C_OUTFIT)
        self.evidence["profile_c"] = c
        self.check("切到 C 档案整套装扮进入池塘且不串用 B",
                   c and c["snapshot"]["outfit"] == C_OUTFIT
                   and c["wearing"] == C_OUTFIT, c)
        self.check("C 档案装扮视口完整落在场景内",
                   c and c["canvas"]["left"] >= c["scene"]["left"] - 1
                   and c["canvas"]["right"] <= c["scene"]["right"] + 1
                   and c["canvas"]["top"] >= c["scene"]["top"] - 1
                   and c["canvas"]["bottom"] <= c["scene"]["bottom"] + 1, c)
        self.shot("v198-growth-c-1440")
        self.shot_scene("v198-growth-c-scene")

        # 换回 B，确认没有沿用 C 的装扮。
        back_b = self.choose(self.uid_b, None)
        wb = back_b["snapshot"]["outfit"] if back_b and back_b["snapshot"] else {}
        self.check("切回 B 档案不会串用 C 的皇冠/翅膀/肤色/光晕",
                   back_b and wb.get("hat") != "hat-crown" and wb.get("skin") is None
                   and wb.get("back") is None and wb.get("aura") is None, back_b)
        self.shot("v198-growth-back-b-1440")

        # C 场景的动态采样：起伏、固定水面、水波、眨眼、呼吸。
        self.choose(self.uid_c, C_OUTFIT)
        samples = []
        for idx in range(12):
            s = self.state()
            if s:
                samples.append(s["snapshot"])
            time.sleep(.52)
        bobs = [p["bob"] for p in samples]
        waters = {round(p["waterY"], 1) for p in samples}
        breaths = [p["breath"] for p in samples]
        self.evidence["motion"] = {"samples": samples, "bobs": bobs,
                                   "waters": sorted(waters), "breaths": breaths}
        self.check("小蛙与荷叶约 4 秒周期缓慢起伏", max(bobs) - min(bobs) > 4
                   and all(abs(p["bobPeriod"] - 4) < .01 for p in samples), samples)
        self.check("水波中心固定在荷叶水面，不随身体上下移动", len(waters) == 1, sorted(waters))
        self.check("水波周期扩散且场景持续运行", any(p["ripples"] > 0 for p in samples)
                   and all(p["running"] for p in samples), samples)
        self.check("呼吸幅度轻微且可采样", max(breaths) - min(breaths) > .003
                   and max(breaths) < 1.01 and min(breaths) > .99, breaths)
        time.sleep(8.2)
        blinked = self.state()["snapshot"]
        self.check("场景会自然眨眼且不改变角色素材",
                   blinked and blinked["blinkCount"] >= 1 and not blinked["jumping"], blinked)
        self.shot_scene("v198-growth-c-blink-scene")

        # GIF / 连续帧：真实页面裁剪场景，不合成角色。
        frames = []
        for idx in range(12):
            p = self.shot_scene(f"v198-growth-frame-{idx:02d}")
            frames.append(p)
            time.sleep(.34)
        self.make_gif(frames, self.out / "v198-growth-animation.gif")

        # 页面隐藏/恢复：pagehide 停止，pageshow 继续。
        self.cdp.eval("window.dispatchEvent(new Event('pagehide'))")
        time.sleep(.2)
        hidden = self.state()
        self.cdp.eval("window.dispatchEvent(new PageTransitionEvent('pageshow', {persisted: true}))")
        time.sleep(.4)
        resumed = self.state()
        self.check("页面隐藏时暂停不必要的池塘动画",
                   hidden and hidden["snapshot"] and not hidden["snapshot"]["running"], hidden)
        self.check("页面恢复后重新启动池塘", resumed and resumed["snapshot"]["running"], resumed)

        # 减少动态效果：静态场景，bob=0，呼吸=1。
        self.cdp.call("Emulation.setEmulatedMedia", {
            "features": [{"name": "prefers-reduced-motion", "value": "reduce"}],
        })
        self.cdp.goto(self.base + "/growth.html", 1.2)
        reduced = self.wait_scene()
        self.check("减少动态偏好下主场景保持可见", reduced and reduced["canvasPainted"], reduced)
        self.check("减少动态偏好下 bob=0 且呼吸停止",
                   reduced and reduced["snapshot"]["reduced"]
                   and abs(reduced["snapshot"]["bob"]) < .01
                   and abs(reduced["snapshot"]["breath"] - 1) < .001, reduced)
        self.shot("v198-growth-reduced-1440")
        self.cdp.call("Emulation.setEmulatedMedia", {"features": []})

        # 同装扮/同主题对照：成长日记 vs v1.9.7 放松校准。
        self.choose(self.uid_c, C_OUTFIT)
        self.cdp.eval("localStorage.setItem('bf-sky-mode','day')")
        self.cdp.goto(self.base + "/growth.html", 1.2)
        self.shot("v198-growth-compare-c-1440")
        self.cdp.goto(self.base + "/calibrate.html?test=manual", 1.2)
        self.cdp.eval("document.getElementById('btn-start').click()")
        natural = None
        for _ in range(100):
            natural = self.cdp.eval("""(() => {
              const d = window.CalibrationDebug;
              if (!d) return null;
              const s = d.snapshot();
              return {stage: s.stage, outfit: s.pond && s.pond.outfit,
                      scene: s.pond && s.pond.scene};
            })()""")
            if isinstance(natural, dict) and natural.get("stage") == "natural":
                break
            time.sleep(.15)
        self.shot("v198-calm-compare-c-1440")
        self.check("对照截图使用同一 C 档案装扮",
                   natural and natural["outfit"] == C_OUTFIT, natural)

        # 四套主题。
        theme_rows = []
        for mode in ["dawn", "day", "dusk", "night"]:
            self.cdp.eval(f"localStorage.setItem('bf-sky-mode', '{mode}')")
            self.cdp.goto(self.base + "/growth.html", 1.1)
            s = self.wait_scene()
            row = {"mode": mode, "sky": s["sky"] if s else None,
                   "overflow": s["overflow"] if s else None,
                   "painted": s["canvasPainted"] if s else None}
            theme_rows.append(row)
            self.check(f"成长日记 {mode} 主题无横向溢出且画布已绘制",
                       s and s["sky"] == mode and not s["overflow"] and s["canvasPainted"], s)
            self.shot(f"v198-growth-{mode}-1440")
        self.evidence["themes"] = theme_rows
        self.cdp.eval("localStorage.setItem('bf-sky-mode','day')")

        # 多窗口：画布始终在场景内，页面无横向滚动。
        size_rows = []
        for w, h in [(1920, 1080), (1440, 1000), (1024, 768), (800, 700), (600, 760)]:
            self.cdp.viewport(w, h)
            self.cdp.goto(self.base + "/growth.html", 1.2)
            s = self.wait_scene()
            row = {"size": [w, h], "overflow": s["overflow"] if s else None,
                   "scene": s["scene"] if s else None, "canvas": s["canvas"] if s else None,
                   "scale": s["snapshot"]["sceneScale"] if s and s["snapshot"] else None}
            size_rows.append(row)
            self.check(f"成长日记 {w}px 场景无横向溢出且画布完整",
                       s and not s["overflow"] and s["canvas"]["left"] >= s["scene"]["left"] - 1
                       and s["canvas"]["right"] <= s["scene"]["right"] + 1
                       and s["canvas"]["top"] >= s["scene"]["top"] - 1
                       and s["canvas"]["bottom"] <= s["scene"]["bottom"] + 1, s)
            if w in (600, 800, 1024, 1440, 1920):
                self.shot(f"v198-growth-{w}", full=(w in (600, 800)))
        self.evidence["sizes"] = size_rows

        data = {"passed": self.passed, "failed": self.failed, "evidence": self.evidence}
        (self.out / "result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"passed": self.passed, "failed": self.failed}, ensure_ascii=False))
        return 1 if self.failed else 0

    @staticmethod
    def make_gif(frames, path):
        try:
            from PIL import Image
            imgs = [Image.open(p).convert("RGB") for p in frames]
            if not imgs:
                return
            imgs[0].save(path, save_all=True, append_images=imgs[1:], duration=180, loop=0)
            cols = 4
            rows = (len(imgs) + cols - 1) // cols
            w, h = imgs[0].size
            sheet = Image.new("RGB", (w * cols, h * rows), (238, 247, 244))
            for i, im in enumerate(imgs):
                sheet.paste(im, ((i % cols) * w, (i // cols) * h))
            sheet.save(path.with_name(path.stem + "-contact-sheet.png"))
        except Exception as exc:  # 证据生成失败不应掩盖功能结果
            print("WARN GIF/连续帧生成失败:", exc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8020")
    ap.add_argument("--cdp", default="http://127.0.0.1:9333")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--uid-b", required=True)
    ap.add_argument("--uid-c", required=True)
    args = ap.parse_args()
    runner = Runner(args.base, args.cdp, args.out, args.uid_b, args.uid_c)
    try:
        return runner.run()
    finally:
        runner.cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
