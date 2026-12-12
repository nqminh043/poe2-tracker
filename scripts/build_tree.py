"""Tạo docs/data/tree.json cho trang docs/tree.html (cây passive xem trực tiếp).

Nguồn: file cây passive chính thức GGG công bố
  https://github.com/grindinggear/poe2-skilltree-export (data.json)
Build (các node đã chọn) viết tay trong config/tree-builds.json.
Chạy:  python3 scripts/build_tree.py
Khi GGG cập nhật cây (bản vá mới), Action chạy lại script này và tự lưu.
"""
from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = ROOT / "config" / "tree-builds.json"
OUT = ROOT / "docs" / "data" / "tree.json"
SRC = "https://raw.githubusercontent.com/grindinggear/poe2-skilltree-export/master/data.json"

TAG = re.compile(r"\[([^\]|]*\|)?([^\]]*)\]")


def clean(s: str) -> str:
    s = TAG.sub(r"\2", s)
    return re.sub(r"<[^>]*>|[{}]", "", s)


def kind(v: dict) -> int:
    # 0 node nhỏ, 1 notable, 2 keystone, 3 ô jewel, 5 điểm bắt đầu class, 6 bắt đầu ascendancy, 7 node attribute
    if v.get("isKeystone"):
        return 2
    if v.get("isJewelSocket"):
        return 3
    if v.get("classStartIndex") is not None:
        return 5
    if v.get("isAscendancyStart"):
        return 6
    if v.get("isNotable"):
        return 1
    if v.get("isGenericAttribute"):
        return 7
    return 0


def main() -> int:
    req = urllib.request.Request(SRC, headers={"User-Agent": "poe2-tracker"})
    data = json.loads(urllib.request.urlopen(req, timeout=60).read())
    src = data["nodes"]
    keep = {k for k, v in src.items()
            if k != "root" and "x" in v and isinstance(v.get("x"), (int, float))
            and not v.get("isMastery") and not v.get("isOnlyImage") and not v.get("isProxy")}
    nodes = {}
    for k in keep:
        v = src[k]
        stats = [clean(s) for s in v.get("stats", [])]
        for ve in v.get("variantEffects", []) or []:
            # node chọn 1 trong nhiều (vd Brew Concoction): ghi từng lựa chọn
            stats.append("Lựa chọn: " + " / ".join(clean(s) for s in ve.get("stats", [])))
        # [x, y, loại, tên, chỉ số, ascendancy, mã GGG dùng cho file .build]
        nodes[k] = [round(v["x"]), round(v["y"]), kind(v), v.get("name", ""),
                    stats, v.get("ascendancyId", ""), v.get("id", "")]
    edges = []
    for k in keep:
        for o in src[k].get("out", []):
            if o in keep and o != k:
                edges.append([k, o])
    asc = {}
    for c in data.get("classes", []):
        for i, a in enumerate(c.get("ascendancies", []) or []):
            if a and a.get("name"):
                asc[a.get("id", "")] = a["name"]

    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    bad = 0
    for b in cfg["builds"]:
        for s in b["stages"]:
            for n in s["nodes"]:
                if n not in nodes:
                    print(f"[cảnh báo] build {b['id']}: node {n} không còn trong cây mới", file=sys.stderr)
                    bad += 1
    out = {"source": SRC, "nodes": nodes, "edges": edges, "ascendancies": asc, "builds": cfg["builds"]}
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    if OUT.exists() and OUT.read_text(encoding="utf-8") == text:
        print("tree.json không đổi")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"Đã ghi {OUT} ({len(nodes)} node, {len(edges)} cạnh, {bad} node build bị thiếu)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
