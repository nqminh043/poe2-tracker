"""Tải bộ loot filter NeverSink cho PoE 2 (giấy phép MIT) về docs/filters/.

Trang web dùng các file này làm nền, rồi thêm phần tuỳ chỉnh của bạn lên trên.
Chạy tự động bởi GitHub Actions. Chạy tay: python scripts/update_filters.py
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "filters"
REPO = "https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2"
LEVELS = ["0-SOFT", "1-REGULAR", "2-SEMI-STRICT", "3-STRICT", "4-VERY-STRICT", "5-UBER-STRICT", "6-UBER-PLUS-STRICT"]


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "ns"
        try:
            subprocess.run(["git", "clone", "-q", "--depth", "1", REPO, str(src)], check=True, timeout=120)
        except Exception as e:  # noqa: BLE001
            print(f"Filter NeverSink: lỗi tải ({e}), giữ bản cũ")
            return 0
        first = (src / f"NeverSink's filter 2 - {LEVELS[0]}.filter").read_text(encoding="utf-8", errors="replace")
        m = re.search(r"#\s*VERSION:\s*(\S+)", first)
        version = m.group(1) if m else "?"
        meta_path = OUT / "meta.json"
        old = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
        if old.get("version") == version and all((OUT / f"ns-{i}.filter").exists() for i in range(len(LEVELS))):
            print(f"Filter NeverSink: ok (đã có bản {version})")
            return 0
        OUT.mkdir(parents=True, exist_ok=True)
        names: set[str] = set()
        for i, lv in enumerate(LEVELS):
            text = (src / f"NeverSink's filter 2 - {lv}.filter").read_text(encoding="utf-8", errors="replace")
            (OUT / f"ns-{i}.filter").write_text(text, encoding="utf-8")
            for line in text.splitlines():
                line = line.strip().lstrip("#").strip()
                if line.startswith("BaseType"):
                    names.update(re.findall(r'"([^"]+)"', line))
        shutil.copy(src / "LICENSE", OUT / "NEVERSINK-LICENSE.txt")
        meta = {"version": version, "levels": LEVELS, "source": REPO, "basetypes": sorted(names)}
        meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        print(f"Filter NeverSink: ok (cập nhật bản {version}, {len(names)} tên đồ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
