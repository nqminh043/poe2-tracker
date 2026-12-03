"""Tạo docs/data/craft.json cho tab Tập craft, từ dữ liệu Path of Building PoE 2 (giấy phép MIT).

Dữ liệu mod, cấp độ và loại đồ trích từ game; trọng số thật không có trong dữ liệu này
(chỉ có 0 hoặc 1), nên trang coi mọi tier đủ điều kiện có cơ hội như nhau.
Chạy tay khi có bản game mới: python scripts/build_craft_data.py
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "craft.json"
RAW = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev/src/Data/"
BASE_FILES = ["body", "helmet", "gloves", "boots", "shield", "ring", "amulet", "belt", "bow", "crossbow", "quiver",
              "spear", "mace", "staff", "wand", "sceptre", "focus", "talisman"]
SKIP_TYPES = {"Claw", "Dagger", "Flail", "One Hand Axe", "One Hand Sword", "Two Hand Axe", "Two Hand Sword", "Jewel"}
TYPE_VN = {"Body Armour": "Giáp thân", "Helmet": "Mũ", "Gloves": "Găng", "Boots": "Giày", "Shield": "Khiên", "Ring": "Nhẫn",
           "Amulet": "Dây chuyền", "Belt": "Thắt lưng", "Bow": "Cung", "Crossbow": "Nỏ", "Quiver": "Ống tên", "Spear": "Giáo",
           "One Hand Mace": "Chuỳ 1 tay", "Two Hand Mace": "Chuỳ 2 tay", "Staff": "Trượng", "Warstaff": "Gậy (Quarterstaff)",
           "Wand": "Đũa", "Sceptre": "Quyền trượng", "Focus": "Focus", "Talisman": "Talisman", "Buckler": "Khiên nhỏ"}


def fetch(name: str) -> str:
    req = urllib.request.Request(RAW + name, headers={"User-Agent": "poe2-tracker"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8")


def strs(s: str) -> list[str]:
    return re.findall(r'"((?:[^"\\]|\\.)*)"', s)


def parse_mods(text: str) -> dict:
    mods = {}
    for line in text.splitlines():
        m = re.match(r'\s*\["([^"]+)"\] = \{ type = "(Prefix|Suffix)", affix = "([^"]*)", (.*?)statOrder', line)
        if not m:
            continue
        mid, typ, affix, lines = m.groups()
        lv = re.search(r"level = (\d+)", line)
        grp = re.search(r'group = "([^"]+)"', line)
        wk = re.search(r"weightKey = \{([^}]*)\}", line)
        wv = re.search(r"weightVal = \{([^}]*)\}", line)
        keys = strs(wk.group(1)) if wk else []
        vals = [int(x) for x in re.findall(r"\d+", wv.group(1))] if wv else []
        mods[mid] = {"t": typ[0], "a": affix, "x": strs(lines), "l": int(lv.group(1)) if lv else 1,
                     "g": grp.group(1) if grp else mid, "w": [[k, v] for k, v in zip(keys, vals)]}
    return mods


def parse_bases(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r'itemBases\["([^"]+)"\] = \{(.*?)\n\}', text, re.S):
        name, body = m.groups()
        if re.search(r"hidden = true", body):
            continue
        typ = re.search(r'\btype = "([^"]+)"', body).group(1)
        sub = re.search(r'subType = "([^"]+)"', body)
        tags = re.search(r"tags = \{([^}]*)\}", body)
        req = re.search(r"req = \{[^}]*level = (\d+)", body)
        imp = re.search(r'\bimplicit = "([^"]+)"', body)
        if typ in SKIP_TYPES:
            continue
        key = "Warstaff" if sub and sub.group(1) == "Warstaff" else typ
        if "buckler" in (tags.group(1) if tags else ""):
            key = "Buckler"
        out.append({"n": name, "k": key, "tags": re.findall(r"(\w+) = true", tags.group(1)) if tags else [],
                    "r": int(req.group(1)) if req else 1, **({"i": imp.group(1)} if imp else {})})
    return out


def main() -> int:
    mods = parse_mods(fetch("ModItem.lua"))
    bases = []
    for f in BASE_FILES:
        bases += parse_bases(fetch(f"Bases/{f}.lua"))
    tagset = {t for b in bases for t in b["tags"]}
    # chỉ giữ mod có thể ra trên ít nhất một base (trọng số > 0 trước khi gặp 0)
    keep = {}
    for mid, m in mods.items():
        w, seen = [], False
        for k, v in m["w"]:
            if k in tagset or k == "default":
                w.append([k, v])
                seen = seen or v > 0
        if seen:
            keep[mid] = {**m, "w": w}
    ess = []
    etext = fetch("Essence.lua")
    for m in re.finditer(r'name = "([^"]+)", type = "([^"]+)", tierLevel = (\d+), mods = \{(.*?)\}, \}', etext):
        name, _typ, lvl, body = m.groups()
        em = {k: v for k, v in re.findall(r'\["([^"]+)"\] = "([^"]+)"', body) if v in mods}
        if not em:
            continue
        for v in em.values():
            if v not in keep:
                keep[v] = {**mods[v], "w": []}
        ess.append({"n": name, "l": int(lvl), "m": em})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    data = {"source": "Path of Building Community (PoE 2), MIT; dữ liệu game © Grinding Gear Games",
            "types": TYPE_VN, "bases": bases, "mods": keep, "essences": ess}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"craft.json: {len(bases)} base, {len(keep)} mod, {len(ess)} essence, {OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
