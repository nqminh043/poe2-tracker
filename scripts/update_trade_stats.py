"""Tải danh sách mod của trang trade PoE 2 (docs/data/trade_stats.json) để nút "Tra giá trên trade" và trang Tìm đồ trade điền sẵn mod.

Chạy tự động bởi GitHub Actions. Lỗi thì giữ bản cũ.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "data" / "trade_stats.json"
OUT_EXTRA = OUT.with_name("trade_stats_extra.json")
URL = "https://www.pathofexile.com/api/trade2/data/stats"


def main() -> int:
    try:
        req = urllib.request.Request(URL, headers={"User-Agent": "poe2-tracker (github.com/nqminh043/poe2-tracker)"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.load(r)
    except Exception as e:  # noqa: BLE001
        print(f"Trade stats: lỗi tải ({e}), giữ bản cũ")
        return 0
    out, extra = {}, {}
    for grp in data.get("result", []):
        for e in grp.get("entries", []):
            sid, text = e.get("id", ""), e.get("text", "")
            if not text:
                continue
            text = re.sub(r"\s+", " ", text.strip())
            if sid.startswith("explicit."):
                out.setdefault(text, sid)
            elif sid.startswith(("pseudo.", "implicit.")):
                extra.setdefault(sid.split(".")[0], {}).setdefault(text, sid)
    if not out:
        print("Trade stats: dữ liệu rỗng, giữ bản cũ")
        return 0
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # mod pseudo (tổng res, tổng life...) và implicit cho trang Tìm đồ trade
    if extra:
        OUT_EXTRA.write_text(json.dumps(extra, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Trade stats: ok ({len(out)} mod)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
