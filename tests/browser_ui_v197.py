#!/usr/bin/env python3
"""v1.9.7 真实浏览器验收：校准装扮、放松起伏与受控蓄力。

前置：隔离服务（默认 8020，使用 tests/fixtures_v197.py）与 Edge/Chromium
CDP（默认 9333）。只读写隔离库，不触碰真实档案。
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

DEFAULT_OUT = ROOT / ".deepworks" / "tmp" / "v197" / "browser"
C_OUTFIT = {
    "skin": "skin-sky", "hat": "hat-crown", "face": "face-star",
    "chest": None, "neck": "neck-scarf", "hand": None,
    "back": "back-wing", "aura": "aura-glow",
}


class Runner:
    def __init__(self, base, cdp, out, uid_c):
        self.base = base.rstrip("/")
        self.out = Path(out)
        self.out.mkdir(parents=True, exist_ok=True)
        self.uid_c = uid_c
        self.cdp = CDP(cdp, self.base + "/profiles.html")
        self.cdp.preload(
            "sessionStorage.setItem('bf-dev-testing','1');"
            "sessionStorage.setItem('bf-dev-tutorial-done','1');"
            "localStorage.setItem('bf-tutorial-done','1');"
            "localStorage.setItem('bf-dev-tutorial-done','1');"
        )
        self.cdp.viewport(1440, 1000)
        self.passed = 0
        self.failed = []
        self.evidence = {}

    def check(self, name, cond, detail=""):
        if cond:
            self.passed += 1
            print("PASS", name)
        else:
            self.failed.append({"name": name, "detail": detail})
            print("FAIL", name, "—", detail)

    def shot(self, name):
        path = self.out / f"{name}.png"
        self.cdp.shot(path)
        return path

    def choose_c(self):
        self.cdp.goto(self.base + "/profiles.html?next=calibrate.html?test=manual", 1.0)
        self.cdp.eval(f"document.querySelector('[data-id=\"{self.uid_c}\"]')?.click()")
        state = None
        for _ in range(40):
            state = self.cdp.eval("""(() => {
              let active = null;
              try { active = JSON.parse(localStorage.getItem('bf-active-user') || 'null'); } catch (_) {}
              let owned = [];
              try { owned = JSON.parse(localStorage.getItem('bf-owned') || '[]'); } catch (_) {}
              let outfit = null;
              try { outfit = JSON.parse(localStorage.getItem('bf-outfit') || 'null'); } catch (_) {}
              return {uid: active && active.user_id, owned, outfit, path: location.pathname};
            })()""")
            if (state and state["uid"] == self.uid_c
                    and "skin-sky" in (state.get("owned") or [])
                    and (state.get("outfit") or {}).get("skin") == "skin-sky"):
                break
            time.sleep(.15)
        self.check("C 档案的装扮缓存已建立", state and state["uid"] == self.uid_c
                   and "skin-sky" in (state.get("owned") or [])
                   and (state.get("outfit") or {}).get("skin") == "skin-sky", state)
        return state

    def open_calibration(self):
        self.cdp.goto(self.base + "/calibrate.html?test=manual", 1.2)
        # 用手动模拟固定焦点；页面仍走完整自然观察与教学阶段。
        self.cdp.eval("document.getElementById('btn-start').click()")

    def snap(self):
        try:
            return self.cdp.eval("""(() => {
              const d = window.CalibrationDebug;
              if (!d) return null;
              const s = d.snapshot();
              return {
                stage: s.stage, running: s.running, phase: s.phase,
                charge: +Number(s.charge || 0).toFixed(2),
                countdown: document.getElementById('countdown').textContent,
                fill: parseFloat(document.getElementById('tut-fill').style.width || 0),
                zoneWidth: parseFloat(document.getElementById('tut-zone').style.width || 0),
                punched: document.getElementById('tut-track').classList.contains('jumped'),
                scrollY: window.scrollY,
                pond: s.pond, events: s.events,
                windows: s.interactionWindows,
                idleSvg: !!document.querySelector('#calib-idle-frog svg'),
                dress: window.DressUp ? DressUp.wearing() : null,
              };
            })()""")
        except Exception:
            return None

    def wait_stage(self, stage, timeout=45):
        t0 = time.time()
        while time.time() - t0 < timeout:
            s = self.snap()
            if s and s.get("stage") == stage:
                return s
            time.sleep(.12)
        return self.snap()

    def wait_phase(self, phase, timeout=10):
        t0 = time.time()
        while time.time() - t0 < timeout:
            s = self.snap()
            if s and s.get("phase") == phase:
                return s
            time.sleep(.08)
        return self.snap()

    def button_center(self):
        return self.cdp.eval("""(() => {
          const r = document.getElementById('tut-tap').getBoundingClientRect();
          return {x: r.x + r.width / 2, y: r.y + r.height / 2};
        })()""")

    def mouse_button(self):
        p = self.button_center()
        self.cdp.call("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": p["x"], "y": p["y"],
            "button": "left", "clickCount": 1,
        })
        self.cdp.call("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": p["x"], "y": p["y"],
            "button": "left", "clickCount": 1,
        })

    def touch_button(self):
        p = self.button_center()
        self.cdp.call("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 1})
        self.cdp.call("Input.dispatchTouchEvent", {
            "type": "touchStart",
            "touchPoints": [{"x": p["x"], "y": p["y"], "radiusX": 2,
                             "radiusY": 2, "force": 1, "id": 1}],
        })
        self.cdp.call("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

    def key(self, kind, repeat=False):
        self.cdp.call("Input.dispatchKeyEvent", {
            "type": kind, "windowsVirtualKeyCode": 32, "nativeVirtualKeyCode": 32,
            "code": "Space", "key": " ", "text": " ",
            "autoRepeat": bool(repeat),
        })

    def space(self):
        self.key("keyDown")
        self.key("keyUp")

    def scenes(self):
        # 首页 / 成长日记：与校准使用同一份 C 档案穿搭。
        self.cdp.goto(self.base + "/index.html", 1.2)
        home = self.cdp.eval("({wearing: DressUp.wearing(), colors: DressUp.colors()})")
        self.evidence["home"] = home
        self.check("首页读取 C 档案穿搭", home and home["wearing"] == C_OUTFIT, home)
        self.shot("v197-home-c")

        self.cdp.goto(self.base + "/growth.html", 1.6)
        growth = self.cdp.eval("""(() => {
          const canvas = document.getElementById('growth-pond-canvas');
          const snap = window.GrowthScene && GrowthScene.snapshot ? GrowthScene.snapshot() : null;
          return {wearing: DressUp.wearing(), canvas: !!canvas,
                  outfit: snap && snap.outfit, scene: snap && snap.scene};
        })()""")
        self.evidence["growth"] = growth
        self.check("成长日记读取 C 档案穿搭并交给共享池塘", growth and growth["wearing"] == C_OUTFIT
                   and growth["canvas"] and growth["outfit"] == C_OUTFIT
                   and growth["scene"] == "growth", growth)
        self.shot("v197-growth-c")

        self.cdp.goto(self.base + "/calibrate.html?test=manual", 1.2)
        idle = self.snap()
        self.evidence["idle"] = idle
        self.check("校准空闲态显示装扮 SVG", idle and idle["idleSvg"] and idle["dress"] == C_OUTFIT, idle)
        self.shot("v197-calibrate-idle-c")

    def calibration(self):
        self.open_calibration()
        natural = self.wait_stage("natural", 12)
        self.check("自然观察阶段启动", natural and natural["stage"] == "natural", natural)
        self.check("放松池塘使用当前档案装扮", natural and natural["pond"]["outfit"] == C_OUTFIT, natural)
        self.shot("v197-calm-c-1440")

        # 采样 4s 起伏：荷叶与水面中心应分离；水面中心固定。
        samples = []
        for idx in range(5):
            s = self.snap()
            if s:
                samples.append(s["pond"])
            self.shot(f"v197-bob-{idx}")
            time.sleep(1.0)
        bobs = [p["bob"] for p in samples]
        waters = {round(p["waterY"], 1) for p in samples}
        self.evidence["bob"] = {"samples": samples, "bobs": bobs, "waters": sorted(waters)}
        self.check("放松起伏幅度 ±8–12px",
                   max(bobs) - min(bobs) >= 15 and max(abs(x) for x in bobs) <= 12.1, bobs)
        self.check("水波中心固定在水面", len(waters) == 1 and samples[0]["waterY"] > 0, sorted(waters))

        tut = self.wait_stage("tutorial", 40)
        self.check("自然观察后进入教学", tut and tut["stage"] == "tutorial", tut)
        self.check("教学 Canvas 使用当前档案装扮", tut and tut["pond"]["outfit"] == C_OUTFIT, tut)
        self.check("金区宽度固定 6%", tut and abs(tut["zoneWidth"] - 6) < .01, tut)
        self.shot("v197-tutorial-c-1440")

        # 提前鼠标点击：把按钮滚到可见区域；不跳跃、不扣分、不重置。
        self.cdp.eval("document.getElementById('tut-tap').scrollIntoView({block:'center'})")
        time.sleep(.2)
        self.mouse_button()
        time.sleep(.3)
        early = self.snap()
        self.evidence["early"] = early
        self.check("提前鼠标点击不跳跃", early and not early["pond"]["jumping"]
                   and early["phase"] == "charging", early)
        self.check("提前点击不重置蓄力", early and early["charge"] >= 10, early)
        self.check("鼠标输入被记录", early and any(
            e.get("kind") == "input" and e.get("source") == "mouse"
            and e.get("reason") == "early" for e in early["events"]), early)

        # 等待金区，观察中段继续推进。
        zone = self.wait_phase("zone", 8)
        entry_fill = zone["fill"] if zone else 0
        time.sleep(.9)
        mid = self.snap()
        self.check("金区中段持续推进", mid and mid["phase"] == "zone"
                   and mid["fill"] > entry_fill + 1.5, {"entry": entry_fill, "mid": mid})

        # 空格不需要聚焦按钮，且阻止页面滚动。
        self.cdp.eval("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        before_space = self.cdp.eval("window.scrollY")
        self.space()
        time.sleep(.12)
        accepted = self.snap()
        self.evidence["accepted"] = accepted
        self.check("空格触发一次跳跃", accepted and accepted["phase"] == "jump"
                   and accepted["pond"]["jumping"], accepted)
        self.check("空格输入被记录", accepted and any(
            e.get("kind") == "jump_start" and e.get("source") == "keyboard"
            and e.get("accepted") for e in accepted["events"]), accepted)
        self.check("空格操作不滚动页面", self.cdp.eval("window.scrollY") == before_space,
                   (before_space, self.cdp.eval("window.scrollY")))
        self.check("跳跃窗口标记已记录", accepted and accepted["windows"]
                   and any(w.get("kind") == "jump" for w in accepted["windows"]), accepted)

        # 连按/长按/动画期间点击都不得产生第二轮跳跃；先做输入断言，避免截图耗时改变阶段。
        for _ in range(3):
            self.space()
            self.mouse_button()
        time.sleep(.15)
        repeated = self.snap()
        count = sum(1 for e in (repeated or {}).get("events", [])
                    if e.get("kind") == "jump_start" and e.get("accepted"))
        self.check("连按/长按不重复跳跃", repeated and repeated["phase"] == "jump" and count == 1,
                   {"phase": repeated and repeated.get("phase"), "count": count})

        # 连续帧：保留腾空/落地姿态，供报告做对照。
        self.shot("v197-jump-0")
        time.sleep(.18)
        self.shot("v197-jump-1")
        time.sleep(.18)
        self.shot("v197-jump-2")
        time.sleep(.18)
        self.shot("v197-jump-3")

        after_jump = self.wait_phase("charging", 2)
        self.check("跳跃动画结束后回到低蓄力并继续下一轮", after_jump
                   and after_jump["phase"] == "charging" and after_jump["charge"] < 35, after_jump)
        self.check("跳跃动画结束不自动再次跳跃", after_jump and not after_jump["pond"]["jumping"], after_jump)

        # 下一轮触屏：与空格共用同一判定入口。
        zone2 = self.wait_phase("zone", 8)
        self.touch_button()
        time.sleep(.2)
        touch = self.snap()
        self.evidence["touch"] = touch
        self.check("触屏点击触发跳跃", touch and touch["phase"] == "jump"
                   and touch["pond"]["jumping"], touch)
        self.check("触屏输入来源被记录", touch and any(
            e.get("kind") == "jump_start" and e.get("source") == "touch" for e in touch["events"]), touch)
        time.sleep(1.0)

        # 下一轮超时：只平滑重置，不产生自动跳跃。
        self.wait_phase("zone", 8)
        timeout = self.wait_phase("reset", 8)
        self.evidence["timeout"] = timeout
        self.check("超时进入平滑重置", timeout and timeout["phase"] == "reset", timeout)
        self.check("超时不自动跳跃", timeout and not timeout["pond"]["jumping"], timeout)
        self.check("超时事件带脑电窗口", timeout and any(
            e.get("kind") == "timeout" and e.get("eeg_window") for e in timeout["events"]), timeout)
        self.shot("v197-timeout-reset-c")
        time.sleep(.6)
        after_timeout = self.snap()
        self.check("超时重置后不残留跳跃", after_timeout and not after_timeout["pond"]["jumping"]
                   and after_timeout["phase"] == "charging", after_timeout)

        done = self.wait_stage("done", 30)
        self.check("完整校准流程到达结果页", done and done["stage"] == "done", done)
        self.shot("v197-done-c-1440")

    def reduced_and_sizes(self):
        # 减少动态效果偏好：不产生起伏/跳跃动画，但页面仍可用。
        self.cdp.call("Emulation.setEmulatedMedia", {
            "features": [{"name": "prefers-reduced-motion", "value": "reduce"}],
        })
        self.cdp.goto(self.base + "/calibrate.html?test=manual", 1.0)
        self.cdp.eval("document.getElementById('btn-start').click()")
        time.sleep(1.5)
        reduced = self.snap()
        self.check("减少动态偏好下 bob=0", reduced and reduced["pond"]["reduced"]
                   and abs(reduced["pond"]["bob"]) < .01, reduced)
        self.check("减少动态偏好下跳跃不播放", reduced and self.cdp.eval(
            "CalibrationDebug.pond.hop()") is False, reduced)
        self.cdp.call("Emulation.setEmulatedMedia", {"features": []})

        for w, h in [(600, 760), (800, 700), (1024, 768), (1440, 1000)]:
            self.cdp.viewport(w, h)
            self.cdp.goto(self.base + "/calibrate.html?test=manual", 1.0)
            info = self.cdp.eval("({scrollWidth: document.documentElement.scrollWidth, innerWidth: innerWidth})")
            self.check(f"校准页 {w}px 无横向滚动", info["scrollWidth"] <= info["innerWidth"] + 1, info)
            if w in (600, 800):
                self.shot(f"v197-calibrate-idle-c-{w}")

        # 四种主题下空闲页不横向溢出，且可读性样式仍加载。
        for mode in ["dawn", "day", "dusk", "night"]:
            self.cdp.eval(f"localStorage.setItem('bf-sky', '{mode}')")
            self.cdp.goto(self.base + "/calibrate.html?test=manual", .8)
            info = self.cdp.eval("({scrollWidth: document.documentElement.scrollWidth, innerWidth: innerWidth, sky: document.documentElement.dataset.sky})")
            self.check(f"校准页 {mode} 主题无横向滚动", info["scrollWidth"] <= info["innerWidth"] + 1, info)

    def run(self):
        self.choose_c()
        self.scenes()
        self.calibration()
        self.reduced_and_sizes()
        data = {"passed": self.passed, "failed": self.failed, "evidence": self.evidence}
        (self.out / "result.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"passed": self.passed, "failed": self.failed}, ensure_ascii=False))
        return 1 if self.failed else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8020")
    ap.add_argument("--cdp", default="http://127.0.0.1:9333")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--uid-c", required=True)
    args = ap.parse_args()
    runner = Runner(args.base, args.cdp, args.out, args.uid_c)
    try:
        return runner.run()
    finally:
        runner.cdp.close()


if __name__ == "__main__":
    raise SystemExit(main())
