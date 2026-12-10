"""Tạo dữ liệu tab Tra cứu: docs/data/lookup.json (bản gốc tiếng Anh) và docs/data/lookup_vi.json (bản dịch).

Nguồn: dữ liệu game trong Path of Building Community (PoE 2), giấy phép MIT, cùng nguồn file game mà poe2db dùng.
Khi game có bản cập nhật, Path of Building cập nhật dữ liệu; Action chạy mỗi 3 giờ sẽ tự thấy và làm lại file.
Câu mới chưa có bản dịch được dịch tự động (xem scripts/dich.py). Không cần sửa file này.

Chạy tay: python scripts/build_lookup.py   (POB_DIR=/thu/muc để đọc file .lua có sẵn trên máy thay vì tải)
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dich  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "lookup.json"
REPO = "PathOfBuildingCommunity/PathOfBuilding-PoE2"
BRANCH = "dev"
RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/src/Data/"
POB_DIR = os.environ.get("POB_DIR")
FORMAT = 3  # tăng số này khi đổi cấu trúc dữ liệu, để Action làm lại file dù nguồn không đổi

# Danh sách dự phòng khi không đọc được danh sách file từ GitHub
FALLBACK = {
    "Skills": ["act_str", "act_dex", "act_int", "sup_str", "sup_dex", "sup_int", "other", "minion"],
    "Uniques": ["amulet", "axe", "belt", "body", "boots", "bow", "claw", "crossbow", "dagger", "flail", "flask", "focus",
                "gloves", "helmet", "jewel", "mace", "quiver", "ring", "sceptre", "shield", "soulcore", "spear", "staff",
                "sword", "talisman", "tincture", "traptool", "wand"],
    "Bases": ["amulet", "axe", "belt", "body", "boots", "bow", "claw", "crossbow", "dagger", "flail", "flask", "focus",
              "gloves", "helmet", "jewel", "mace", "quiver", "ring", "sceptre", "shield", "spear", "staff", "sword",
              "talisman", "traptool", "wand"],
}
SKIP_BASE_FILES = {"fishing", "incursionlimb"}


def now_vn() -> dt.datetime:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))


def http(url: str, timeout: int = 60) -> bytes:
    headers = {"User-Agent": "poe2-tracker"}
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {tok}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def fetch(name: str) -> str:
    if POB_DIR:
        p = Path(POB_DIR) / name
        return p.read_text(encoding="utf-8") if p.exists() else ""
    try:
        return http(RAW + name).decode("utf-8")
    except Exception as e:  # file bị đổi tên/xoá: bỏ qua
        print(f"  bỏ qua {name}: {e}")
        return ""


def source_info() -> dict:
    """Commit mới nhất của Path of Building và danh sách file, để biết khi nào có dữ liệu mới."""
    if POB_DIR:
        return {"sha": "local", "date": now_vn().isoformat(timespec="minutes"), "files": None}
    try:
        c = json.loads(http(f"https://api.github.com/repos/{REPO}/commits/{BRANCH}"))
        sha = c["sha"]
        date = c["commit"]["committer"]["date"]
        tree = json.loads(http(f"https://api.github.com/repos/{REPO}/git/trees/{sha}?recursive=1"))
        files: dict[str, list[str]] = {k: [] for k in FALLBACK}
        for t in tree.get("tree", []):
            m = re.fullmatch(r"src/Data/(Skills|Uniques|Bases)/([a-z_]+)\.lua", t["path"])
            if m and m.group(2) not in SKIP_BASE_FILES:
                files[m.group(1)].append(m.group(2))
        if not all(files.values()):
            files = None
        return {"sha": sha, "date": date, "files": files}
    except Exception as e:
        print(f"  không đọc được thông tin từ GitHub ({e}), dùng danh sách dự phòng")
        return {"sha": "", "date": "", "files": None}


def lua_str(s: str) -> str:
    return s.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8") if "\\" in s else s


def strs(s: str) -> list[str]:
    return [lua_str(x) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', s)]


# ---------- Gem ----------

def parse_gems(skill_files: list[str]) -> list[dict]:
    desc: dict[str, str] = {}
    icons: dict[str, str] = {}
    for f in skill_files:
        text = fetch(f"Skills/{f}.lua")
        starts = [(m.start(), m.group(1)) for m in re.finditer(r'^skills\["([^"]+)"\] = \{', text, re.M)]
        for i, (pos, sid) in enumerate(starts):
            end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
            m = re.search(r'^\tdescription = "((?:[^"\\]|\\.)*)"', text[pos:end], re.M)
            if m:
                desc[sid] = lua_str(m.group(1)).replace("\\n", " ").replace("\n", " ")
            ic = re.search(r'^\ticon = "([^"]+)\.dds"', text[pos:end], re.M)
            if ic and "iconbasicattack" not in ic.group(1).lower():
                icons[sid] = ic.group(1)
    text = fetch("Gems.lua")
    out, seen = [], set()
    for m in re.finditer(r'^\t\["([^"]+)"\] = \{\n(.*?)^\t\},', text, re.M | re.S):
        body = m.group(2)
        get = lambda k: (re.search(rf'^\t\t{k} = "((?:[^"\\]|\\.)*)"', body, re.M) or [None, None])[1]  # noqa: E731
        num = lambda k: int((re.search(rf"^\t\t{k} = (\d+)", body, re.M) or [0, 0])[1])  # noqa: E731
        name, gtype = get("name"), get("gemType") or ""
        if not name or name in seen or "Metadata/Items/Gems/" not in m.group(1):
            continue
        seen.add(name)
        sup = gtype == "Support"
        attr = [f"{k} {num('req' + k)}" for k in ("Str", "Dex", "Int") if num("req" + k)]
        d = desc.get(get("grantedEffectId") or "", "")
        icon = icons.get(get("grantedEffectId") or "")
        e = {"k": "sup" if sup else "gem", "n": name, "c": gtype, "t": get("tagString") or "",
             "tier": num("Tier"), "req": " · ".join(attr)}
        if get("weaponRequirements"):
            e["w"] = get("weaponRequirements")
        if d:
            e["d"] = [d]
        if icon:
            e["ic"] = icon
        out.append(e)
    return out


# ---------- Unique ----------

META = re.compile(r"^(Variant|Implicits|League|Source|Version|Sockets|Selected [A-Za-z ]*Variant[A-Za-z ]*|Has Alt Variant[A-Za-z ]*"
                  r"|Allow Duplicate Variants|Crafted|LevelReq|Requires Level [0-9]+|Limited to|Radius):")


def parse_uniques(files: list[str]) -> list[dict]:
    out = []
    for f in files:
        text = fetch(f"Uniques/{f}.lua")
        for blk in re.findall(r"\[\[(.*?)\]\]", text, re.S):
            lines = [x.strip() for x in blk.strip().split("\n") if x.strip()]
            if len(lines) < 2:
                continue
            name, base = lines[0], lines[1]
            variants = [x.split(":", 1)[1].strip() for x in lines if x.startswith("Variant:")]
            cur = next((i + 1 for i, v in reversed(list(enumerate(variants))) if v.lower() == "current"), None)
            imp_n, league, extra, body = 0, "", [], []
            for ln in lines[2:]:
                if ln.startswith("Implicits:"):
                    imp_n = int(re.sub(r"\D", "", ln) or 0)
                elif ln.startswith("League:"):
                    league = ln.split(":", 1)[1].strip()
                elif ln.startswith(("Limited to:", "Radius:")):
                    extra.append(ln)
                elif META.match(ln):
                    continue
                else:
                    body.append(ln)
            keep, imps = [], []
            for i, ln in enumerate(body):
                vm = re.search(r"\{variant:([\d,]+)\}", ln)
                if vm and cur and str(cur) not in vm.group(1).split(","):
                    continue  # dòng của bản cũ (vẫn được tính trong số dòng implicit)
                clean = re.sub(r"\{[^}]*\}", "", ln).strip()
                if not clean:
                    continue
                (imps if i < imp_n else keep).append(clean)
            keep = list(dict.fromkeys(keep))
            e = {"k": "uni", "n": name, "b": base, "c": f}
            if imps:
                e["im"] = imps
            if extra:
                keep = extra + keep
            e["d"] = keep
            if league:
                e["lg"] = league
            out.append(e)
    return out


# ---------- Mod (affix) ----------

def parse_mods(text: str) -> list[dict]:
    fam: dict[tuple, dict] = {}
    for line in text.splitlines():
        m = re.match(r'\s*\["([^"]+)"\] = \{ type = "(Prefix|Suffix)", affix = "([^"]*)", (.*?)statOrder', line)
        if not m:
            continue
        _mid, typ, affix, lines = m.groups()
        lv = int((re.search(r"level = (\d+)", line) or [0, 1])[1])
        grp = (re.search(r'group = "([^"]+)"', line) or [0, _mid])[1]
        wk = re.search(r"weightKey = \{([^}]*)\}", line)
        wv = re.search(r"weightVal = \{([^}]*)\}", line)
        keys = strs(wk.group(1)) if wk else []
        vals = [int(x) for x in re.findall(r"\d+", wv.group(1))] if wv else []
        on = [k for k, v in zip(keys, vals) if v > 0 and k != "default"]
        if not on:
            continue
        txt = strs(lines)
        key = (typ, grp, dich.template(" / ".join(txt))[0])
        f = fam.setdefault(key, {"k": "mod", "n": " / ".join(txt), "c": typ, "on": [], "tiers": []})
        f["tiers"].append([affix, lv, txt])
        f["on"] = list(dict.fromkeys(f["on"] + on))
    out = []
    for f in fam.values():
        f["tiers"].sort(key=lambda t: t[1])
        f["n"] = " / ".join(f["tiers"][-1][2])
        out.append(f)
    return out


# ---------- Rune, Soul Core ----------

def parse_runes(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r'^\t\["([^"]+)"\] = \{\n(.*?)^\t\},', text, re.M | re.S):
        name, body = m.groups()
        slots = []
        for sm in re.finditer(r'\["([^"]+)"\] = \{(.*?)\n\t\t\},', body, re.S):
            slot, sb = sm.groups()
            lines = [lua_str(x) for x in re.findall(r'^\t\t\t\t"((?:[^"\\]|\\.)*)",', sb, re.M)]
            lv = re.search(r"levelReq = (\d+)", sb)
            if lines:
                slots.append([slot, lines, int(lv.group(1)) if lv else 0])
        if slots:
            typ = re.search(r'type = "([^"]+)"', body)
            out.append({"k": "rune", "n": name, "c": typ.group(1) if typ else "Rune", "sl": slots})
    return out


# ---------- Đồ gốc ----------

STAT_EN = {"Armour": "Armour: {}", "Evasion": "Evasion Rating: {}", "EnergyShield": "Energy Shield: {}",
           "Ward": "Runic Ward: {}", "BlockChance": "Block chance: {}%", "CritChanceBase": "Critical Hit Chance: {}%",
           "AttackRateBase": "Attacks per Second: {}", "ReloadTimeBase": "Reload Time: {} seconds",
           "duration": "Lasts {} seconds", "chargesUsed": "Consumes {} Charges on use", "chargesMax": "Holds {} Charges",
           "life": "Recovers {} Life", "mana": "Recovers {} Mana", "MovementPenalty": None}


def fmt(v: str) -> str:
    f = float(v)
    return str(int(f)) if f == int(f) else f"{f:g}"


def base_stats(st: dict) -> list[str]:
    out = []
    for el in ("Physical", "Fire", "Cold", "Lightning", "Chaos"):
        if st.get(el + "Min"):
            out.append(f"{el} Damage: {fmt(st.pop(el + 'Min'))}-{fmt(st.pop(el + 'Max', '0'))}")
    if st.get("Range"):
        out.append(f"Weapon Range: {fmt(str(float(st.pop('Range')) / 100))} metres")
    for k, v in st.items():
        lab = STAT_EN.get(k, k + ": {}")
        if lab and float(v):
            out.append(lab.format(fmt(v)))
    return out


def parse_bases(files: list[str]) -> list[dict]:
    out, seen = [], set()
    for f in files:
        for m in re.finditer(r'itemBases\["([^"]+)"\] = \{(.*?)\n\}', fetch(f"Bases/{f}.lua"), re.S):
            name, body = m.groups()
            # Từ 10/12/2026 PoB dùng đường dẫn Metadata/... làm khoá, tên thật nằm ở trường name
            nm = re.search(r'^\tname = "((?:[^"\\]|\\.)*)"', body, re.M)
            if nm:
                name = lua_str(nm.group(1))
            if "hidden = true" in body or name in seen or "/" in name:
                continue
            seen.add(name)
            typ = re.search(r'\btype = "([^"]+)"', body)
            sub = re.search(r'subType = "([^"]+)"', body)
            req = re.search(r"req = \{([^}]*)\}", body)
            imp = re.search(r'\bimplicit = "((?:[^"\\]|\\.)*)"', body)
            stats = []
            for grp in ("armour", "weapon", "flask", "charm"):
                g = re.search(rf"\b{grp} = \{{(.*?)\}},\n", body, re.S)
                if g:
                    stats += base_stats(dict(re.findall(r"(\w+) = ([\d.]+)", g.group(1))))
            r = dict(re.findall(r"(\w+) = (\d+)", req.group(1))) if req else {}
            e = {"k": "base", "n": name, "c": typ.group(1) if typ else f, "st": stats,
                 "req": " · ".join(f"{k.capitalize() if k != 'level' else 'Lv'} {v}" for k, v in r.items())}
            if sub:
                e["c"] += f" ({sub.group(1)})"
            if imp:
                e["d"] = [lua_str(x) for x in lua_str(imp.group(1)).split("\\n")]
            out.append(e)
    return out


def wiki_hash(name: str) -> str:
    """Ảnh trên wiki PoE 2 (poe2wiki.net) nằm ở /images/<h[0]>/<h[0:2]>/<Tên>_inventory_icon.png, h = md5 tên file."""
    f = (name[:1].upper() + name[1:]).replace(" ", "_") + "_inventory_icon.png"
    return hashlib.md5(f.encode("utf-8")).hexdigest()[:2]


def main() -> int:
    old = {}
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            old = {}
    info = source_info()
    force = os.environ.get("LOOKUP_FORCE") == "1"
    if info["sha"] and old.get("sha") == info["sha"] and old.get("items") and old.get("v") == FORMAT and not force:
        print("Tra cứu: dữ liệu game không đổi, chỉ kiểm tra bản dịch")
        items = old["items"]
    else:
        files = info["files"] or FALLBACK
        items = parse_gems(files["Skills"]) + parse_uniques(files["Uniques"]) + parse_mods(fetch("ModItem.lua")) \
            + parse_runes(fetch("ModRunes.lua")) + parse_bases(files["Bases"])
        for it in items:
            if it["k"] != "mod":
                it["h"] = wiki_hash(it["n"])
        if len(items) < 500:
            print(f"Tra cứu: chỉ đọc được {len(items)} mục, giữ dữ liệu cũ")
            if not old.get("items"):
                return 1
            items = old["items"]
        else:
            data = {"v": FORMAT, "updated": now_vn().isoformat(timespec="minutes"), "sha": info["sha"], "source_date": info["date"],
                    "source": "Path of Building Community (PoE 2), MIT; dữ liệu game © Grinding Gear Games",
                    "items": items}
            OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            kinds = {}
            for it in items:
                kinds[it["k"]] = kinds.get(it["k"], 0) + 1
            print(f"Tra cứu: {kinds}, {OUT.stat().st_size // 1024} KB")
    dich.translate_all(items)
    return 0


if __name__ == "__main__":
    sys.exit(main())
