#!/usr/bin/env python3
"""v1.9.7 校准体验静态与存储回归（不触碰真实数据目录）。

覆盖：
  * daily_v4 协议、刺激条件 v2、旧 daily_v3/v2 不可混用；
  * 校准装扮读取 DressUp.frogSvg/Canvas 与开始时的档案快照；
  * 放松池塘 4s / ±8–12px 起伏、固定水面波纹；
  * 教学 10% 起点、6% 金区、2.5s 金区窗口、无自动跳跃；
  * 空格/鼠标/触屏统一入口、preventDefault、长按/连按锁；
  * Schema 4、游戏玩法参数与正式游戏子弹时间不变。
"""
from __future__ import annotations

import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import calibration as ce  # noqa: E402
from app import difficulty  # noqa: E402
from app.storage import SCHEMA_VERSION, StorageManager  # noqa: E402

passed = []
failed = []


def check(name, cond, detail=""):
    if cond:
        passed.append(name)
        print(f"PASS {name}")
    else:
        failed.append(name)
        print(f"FAIL {name} — {detail}")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def main():
    tmp = Path(tempfile.mkdtemp(prefix="focus-frog-v197-"))
    store = StorageManager(tmp)

    check("应用版本提升到 1.9.7", 'version="1.9.7"' in read("app/server.py"))
    check("校准协议为 daily_v4", ce.PROTOCOL_VERSION == "daily_v4", ce.PROTOCOL_VERSION)
    check("刺激条件版本为 v2", ce.STIMULUS_CONDITION.get("version") == "calm_pond_open_eyes_v2")
    check("刺激条件记录固定水面与 4s 起伏",
          ce.STIMULUS_CONDITION.get("natural_motion", {}).get("bob_period_sec") == 4
          and ce.STIMULUS_CONDITION.get("natural_motion", {}).get("bob_amplitude_px") == "8-12"
          and ce.STIMULUS_CONDITION.get("natural_motion", {}).get("center") == "lily_waterline")
    check("协议明确无自动跳跃与 6% / 2.5s 金区",
          ce.STIMULUS_CONDITION.get("no_auto_jump") is True
          and ce.STIMULUS_CONDITION.get("zone_width_pct") == 6
          and ce.STIMULUS_CONDITION.get("zone_sec") == 2.5)
    check("Schema 仍为 4", SCHEMA_VERSION == 4 and store.status()["schema_version"] == 4)

    at = 1_800_000_000_000
    today = ce.local_date(at, -480)
    dev = "hardware|7000,8000|256|"
    base = {"is_valid": True, "kind": "daily", "source_name": "hardware",
            "device_key": dev, "calibration_date": today, "at": at,
            "range": {"low": .3, "high": .7}}
    v4 = dict(base, id="v4", protocol_version="daily_v4")
    v3 = dict(base, id="v3", protocol_version="daily_v3")
    v2 = dict(base, id="v2", protocol_version="daily_v2")
    check("daily_v4 当日校准可复用",
          ce.daily_status([v4], now_ms=at + 1000, mode="hardware",
                          device=dev, tz_offset_min=-480)["valid"])
    check("daily_v3 不当作 daily_v4",
          not ce.daily_status([v3], now_ms=at + 1000, mode="hardware",
                              device=dev, tz_offset_min=-480)["valid"])
    check("daily_v2 不当作 daily_v4",
          not ce.daily_status([v2], now_ms=at + 1000, mode="hardware",
                              device=dev, tz_offset_min=-480)["valid"])

    u = store.create_user("v197", "frog")["user_id"]
    old = store.add_calibration(u, {
        "baseline": .5, "range": {"low": .3, "high": .7},
        "quantiles": {"q15": .3, "q50": .5, "q85": .7},
        "protocol_version": "daily_v3", "mapping_version": "map_v2", "status": "ok",
        "calibration_date": today, "timezone_offset_min": -480,
        "device_key": dev, "effective_sec": 60,
    }, source={"name": "hardware", "osc_ports": "7000,8000", "osc_fs": 256})
    ref_before = store.reference_baseline(u)
    new = store.add_calibration(u, {
        "baseline": .6, "range": {"low": .4, "high": .8},
        "quantiles": {"q15": .4, "q50": .6, "q85": .8},
        "protocol_version": "daily_v4", "mapping_version": "map_v2", "status": "ok",
        "calibration_date": today, "timezone_offset_min": -480,
        "device_key": dev, "effective_sec": 60,
    }, source={"name": "hardware", "osc_ports": "7000,8000", "osc_fs": 256,
               "stimulus_condition": ce.STIMULUS_CONDITION,
               "teaching": {"no_auto_jump": True, "zone_width_pct": 6, "zone_sec": 2.5},
               "tutorial_events": [
                   {"kind": "zone_enter", "accepted": False},
                   {"kind": "timeout", "accepted": False, "reason": "timeout"},
                   {"kind": "jump_start", "accepted": True, "source": "keyboard"},
               ]})
    ref_after = store.reference_baseline(u)
    check("旧 daily_v3 记录保留", old["protocol_version"] == "daily_v3")
    check("新校准写入 daily_v4", new["protocol_version"] == "daily_v4")
    check("校准记录带刺激/教学上下文",
          (new["source"].get("stimulus_condition") or {}).get("version") == "calm_pond_open_eyes_v2"
          and len(new["source"].get("tutorial_events") or []) == 3
          and (new["source"].get("teaching") or {}).get("no_auto_jump") is True)
    check("旧长期参考不被静默覆盖", ref_before and ref_after and ref_before["id"] == ref_after["id"])
    with sqlite3.connect(store.db_path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(calibrations)").fetchall()}
    check("未新增数据库列", "stimulus_json" not in cols and "protocol_version" in cols)

    # ---- 放松池塘 / 原地跳跃 ----
    pond = read("web/assets/calm-pond.js")
    check("池塘使用 4s 起伏与 0.9s 原地跳跃",
          "BOB_PERIOD_SEC = 4.0" in pond and "JUMP_SEC = 0.9" in pond)
    check("起伏幅度按画布缩放并限制 8–12px",
          "BOB_MIN = 8" in pond and "BOB_MAX = 12" in pond and "bobAmplitude" in pond)
    check("水波中心固定在水面而不是青蛙身体",
          "const waterY = baseLilyY + 8" in pond and "drawRipples(waterY)" in pond)
    check("池塘复用小蛙装扮 Canvas 图层",
          "DressUp.drawCanvas(ctx, \"back\"" in pond
          and "DressUp.drawCanvas(ctx, \"front\"" in pond
          and "DressUp.skinEllipses" in pond and "DressUp.skinMouth" in pond)
    check("荷叶与小蛙共享起伏及跳跃 dip",
          "const lilyY = baseLilyY + bob + pose.dip" in pond and "pose.lift" in pond)
    check("跳跃期间拒绝重复触发",
          "if (jumpT >= 0) return false" in pond and "JUMP_LAND_SEC" in pond)
    check("提供固定档案 outfit 快照接口",
          "setOutfit" in pond and "outfit: Object.assign({}, currentOutfit())" in pond)

    # ---- 校准页 ----
    cal = read("web/calibrate.html")
    check("校准页加载 DressUp 装扮与 CSS",
          "assets/dressup.js" in cal and "assets/dressup.css" in cal)
    check("空闲小蛙也使用 DressUp.frogSvg",
          "id=\"calib-idle-frog\"" in cal and "DressUp.frogSvg()" in cal)
    check("开始校准时重读当前档案并锁定 outfit 快照",
          "DressUp.reload" in cal and "calibrationOutfit" in cal
          and "calmPond?.setOutfit(state.calibrationOutfit)" in cal)
    check("教学从 10% 起、金区 6%、2.5s 通过",
          "start: 10" in cal and "zoneLo: 58" in cal and "zoneHi: 64" in cal
          and "zoneSec: 2.5" in cal and "preZonePerSec: 12" in cal)
    check("金区持续推进而不是停在入口",
          "const progress = Math.min(1, elapsed / TUT_PRESET.zoneSec)" in cal
          and "(TUT_PRESET.zoneHi - TUT_PRESET.zoneLo) * progress" in cal)
    check("超时只平滑重置、不自动跳跃",
          "addTutorialEvent(\"timeout\"" in cal and "错过了也没关系，再试一次" in cal
          and "state.tutPhase = \"reset\"" in cal)
    check("正确操作才触发一次原地跳跃",
          "addTutorialEvent(\"jump_start\"" in cal and "calmPond?.hop()" in cal)
    check("鼠标/触屏/按钮共用一个判定入口",
          "recordTutorialTap(source" in cal and "pointerdown" in cal
          and "lastPointerType" in cal)
    check("空格全局监听、preventDefault 与无需聚焦",
          "onCalibrationKeyDown" in cal and "e.preventDefault()" in cal
          and "window.addEventListener(\"keydown\", onCalibrationKeyDown, true)" in cal)
    check("长按/连按/失焦锁",
          "e.repeat" in cal and "spaceHeld" in cal and "onCalibrationBlur" in cal)
    check("退出校准解除键盘监听",
          "function unbindCalibrationInput" in cal and "removeEventListener(\"keydown\"" in cal)
    check("记录输入来源、金区与动画伪迹窗口",
          "eeg_window" in cal and "interaction_windows" in cal
          and "jump_end" in cal and "land" in cal)
    check("提交 daily_v4 与 v2 刺激条件",
          'protocol: "daily_v4"' in cal and 'version: "calm_pond_open_eyes_v2"' in cal
          and "no_auto_jump: true" in cal)

    # 正式游戏仅做输入冲突检查，不改玩法。
    game = read("web/game.html")
    focus_round = read("web/assets/focus-round.js")
    check("正式游戏子弹时间仍为 2.5s", "bulletTimeSec: 2.5" in focus_round)
    check("正式游戏起始蓄力/休息未改",
          "startEnergy: 10" in focus_round and "restAfterSec: 2.0" in focus_round
          and "restExitEnergy: 2.5" in focus_round)
    check("玩法参数版本仍为 v1.9.4", difficulty.PARAMS_VERSION == "v1.9.4")
    check("游戏正式跳跃入口仍保留", "function tryJumpTap" in game)
    check("评估协议兼容门已加入",
          "长期参考基线与当前校准协议不匹配" in read("app/server.py"))

    print()
    print(f"{len(passed)} passed, {len(failed)} failed")
    if failed:
        print("failed:", ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
