#!/usr/bin/env python3
"""v1.9.8 隔离 fixture：成长日记池塘场景验收。

复用 v1.9.7 的 B/C 档案数据，但写入独立的 v1.9.8 临时目录；
B 为默认无装扮，C 为天空肤色/皇冠/星星墨镜/围巾/翅膀/光晕。
只写入调用方传入的临时目录，不接触真实用户数据。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from fixtures_v197 import build as build_v197  # noqa: E402


def build(root: Path) -> dict:
    root = Path(root)
    manifest = build_v197(root)
    manifest["version"] = "1.9.8-fixture"
    (root / "fixture.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    return manifest


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else ".deepworks/tmp/v198-data")
    print(json.dumps(build(target), ensure_ascii=False, indent=2))
