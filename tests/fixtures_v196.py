#!/usr/bin/env python3
"""v1.9.6 隔离 fixture：在 v1.9.0 成长数据上加入两套档案装扮。

B（小满）保持默认小蛙，用于默认/单件/多件/卸下测试；
C（小禾）使用天空肤色、皇冠、蜻蜓翅膀和荷叶光晕，用于跨档案与三场景一致性。
只写入调用方传入的临时目录，不接触真实用户数据。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from app.storage import StorageManager  # noqa: E402
from fixtures_v190 import build_fixture  # noqa: E402


B_OUTFIT = {}
C_OUTFIT = {
    "skin": "skin-sky",
    "hat": "hat-crown",
    "back": "back-wing",
    "aura": "aura-glow",
}
B_OWNED = ["hat-leaf", "face-star", "neck-scarf", "face-blush"]
C_OWNED = ["skin-sky", "hat-crown", "back-wing", "aura-glow"]


def build(root: Path) -> dict:
    root = Path(root)
    manifest = build_fixture(root)
    store = StorageManager(root)
    b = manifest["users"]["B"]["user_id"]
    c = manifest["users"]["C"]["user_id"]

    # 服饰和档案设置走现有 sync_state 通道，不新增数据库 Schema。
    store.sync_state(b, {
        "settings": {"bf-owned": B_OWNED, "bf-outfit": B_OUTFIT},
        "owned": B_OWNED,
    })
    store.sync_state(c, {
        "settings": {"bf-owned": C_OWNED, "bf-outfit": C_OUTFIT},
        "owned": C_OWNED,
    })

    manifest["version"] = "1.9.6-fixture"
    manifest["outfits"] = {"B": B_OUTFIT, "C": C_OUTFIT}
    manifest["owned"] = {"B": B_OWNED, "C": C_OWNED}
    (root / "fixture.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    return manifest


if __name__ == "__main__":
    target = Path(sys.argv[1] if len(sys.argv) > 1 else ".deepworks/tmp/v196-data")
    print(json.dumps(build(target), ensure_ascii=False, indent=2))
