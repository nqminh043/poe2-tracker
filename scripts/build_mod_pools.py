"""Danh sách mod có thể ra trên từng loại Tablet và Waystone, kèm khoảng chỉ số, để trang Tìm đồ trade
cho chọn mod từ danh sách thay vì gõ tay.

Nguồn: dữ liệu game xuất bởi RePoE (github.com/repoe-fork/poe2, tự cập nhật khi game có bản mới).
Ghép với docs/data/trade_stats.json (mod id của trang trade) nên phải chạy sau update_trade_stats.py.
Chỉ tải lại khi RePoE có commit mới. Lỗi thì giữ bản cũ.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
OUT = DATA / "mod_pools.json"
RAW = "https://raw.githubusercontent.com/repoe-fork/poe2/master/data/"
API = "https://api.github.com/repos/repoe-fork/poe2/commits/master"
UA = {"User-Agent": "poe2-tracker (github.com/nqminh043/poe2-tracker)"}
FORMAT = 1

FLIP = [("reduced", "increased"), ("less", "more"), ("slower", "faster")]


def fetch(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return json.load(r)


def clean(t: str) -> str:
    t = re.sub(r"\[([^\]|]*)\|([^\]]*)\]", r"\2", t)
    return re.sub(r"\[([^\]]*)\]", r"\1", t)


def tpl(t: str) -> str:
    t = re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", "#", t)
    t = re.sub(r"(?<![\w#])-?\d+(\.\d+)?", "#", t)
    return t.replace("+#", "#")


def fuzzy(t: str) -> str:
    w = re.sub(r"[#%+(),]", " ", t.lower()).split()
    w = [x[:-1] if x.endswith("s") and len(x) > 3 else x for x in w if x not in ("an", "a", "1", "this")]
    return " ".join(w).replace(" area", " map")


def ranges(line: str) -> list[tuple[float, float]]:
    out = [(float(a), float(b)) for a, b in re.findall(r"\((-?[\d.]+)-(-?[\d.]+)\)", line)]
    if not out:
        out = [(float(x), float(x)) for x in re.findall(r"(?<![\w#])(\d+(?:\.\d+)?)", line)]
    return [(min(a, b), max(a, b)) for a, b in out]


class Matcher:
    def __init__(self, trade: dict):
        self.exact, self.fz = {}, {}
        for text, sid in trade.items():
            self.exact.setdefault(text.replace("+#", "#"), sid)
            self.fz.setdefault(fuzzy(text), sid)

    def find(self, line: str) -> tuple[str | None, bool]:
        t = tpl(line)
        for c in (t, t.replace(" Area", " Map"), t.replace(" Map", " Area"), t.replace("in this Area", "in Map")):
            if c in self.exact:
                return self.exact[c], False
        f = fuzzy(t)
        if f in self.fz:
            return self.fz[f], False
        for a, b in FLIP:  # "reduced" trên đồ = số âm của dòng "increased" trên trade
            if f" {a}" in f" {f} ":
                g = re.sub(rf"\b{a}\b", b, f)
                if g in self.fz:
                    return self.fz[g], True
        return None, False


def main() -> int:
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    try:
        sha = fetch(API).get("sha")
    except Exception as e:  # noqa: BLE001
        sha = None
        print(f"Mod tablet/waystone: không kiểm được bản mới ({e})")
    if old and old.get("format") == FORMAT and (sha is None or old.get("sha") == sha):
        print("Mod tablet/waystone: không đổi")
        return 0
    try:
        trade = json.loads((DATA / "trade_stats.json").read_text(encoding="utf-8"))
        mods, bases = fetch(RAW + "mods.json"), fetch(RAW + "base_items.json")
    except Exception as e:  # noqa: BLE001
        print(f"Mod tablet/waystone: lỗi tải ({e}), giữ bản cũ")
        return 0
    tablets = {v["name"]: [t for t in v.get("tags", []) if t.startswith("tower_augment_")]
               for v in bases.values() if v.get("item_class") == "TowerAugmentation" and v.get("release_state") == "released"}
    m = Matcher(trade)
    entries, index = [], {}
    pools = {name: set() for name in tablets} | {"Waystone": set()}
    miss = 0
    for mod in mods.values():
        if mod.get("generation_type") not in ("prefix", "suffix"):
            continue
        tags = [w["tag"] for w in mod.get("spawn_weights", []) if w["weight"] > 0]
        dom = mod.get("domain")
        if dom == "tablet" and tags:
            targets = [n for n, tt in tablets.items() if "default" in tags or set(tags) & set(tt)]
            kind = "tablet"
        elif dom in ("area", "desecrated") and ("map" in tags or any(t.startswith("map_key") for t in tags)):
            targets, kind = ["Waystone"], "waystone"
        else:
            continue
        for line in clean(mod.get("text") or "").split("\n"):
            # dòng "more ..." là phần thưởng ẩn đã cộng vào Item Rarity / Waystone drop chance của waystone
            if not line.strip() or (kind == "waystone" and " more " in f" {line} " and "(" not in line):
                continue
            sid, neg = m.find(line)
            if not sid:
                miss += 1
                continue
            r = ranges(line)
            lo, hi = r[0] if r else (None, None)
            key = (kind, sid, neg)
            if key not in index:
                index[key] = len(entries)
                entries.append({"t": tpl(line), "id": sid, "lo": lo, "hi": hi, "neg": neg, "k": kind,
                                "g": mod["generation_type"], "d": dom == "desecrated"})
            e = entries[index[key]]
            if lo is not None:
                e["lo"] = lo if e["lo"] is None else min(e["lo"], lo)
                e["hi"] = hi if e["hi"] is None else max(e["hi"], hi)
            for tname in targets:
                pools[tname].add(index[key])
    for e in entries:
        for k in ("lo", "hi"):
            if isinstance(e[k], float) and e[k].is_integer():
                e[k] = int(e[k])
        if not e["neg"]:
            del e["neg"]
        if not e["d"]:
            del e["d"]
    out = {"format": FORMAT, "sha": sha, "updated": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="minutes"),
           "source": "RePoE (github.com/repoe-fork/poe2), dữ liệu game © Grinding Gear Games",
           "mods": entries, "pools": {k: sorted(v, key=lambda i: entries[i]["t"]) for k, v in pools.items() if v}}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Mod tablet/waystone: ok ({len(entries)} mod, {len(out['pools'])} loại, {miss} dòng không có trên trade)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
