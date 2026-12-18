"""Xu hướng farm: mỗi 12 giờ so giá poe.ninja với lần chụp trước, tính mức tăng/giảm theo từng cơ chế farm
và viết đề xuất phương án farm khi có biến động lớn.

Đầu vào: docs/data/market-season.json (do update.py lấy).
Đầu ra: docs/data/farm_trends.json (trang Tìm đồ trên trade đọc) và docs/data/farm_snapshots.json (giá đã chụp).
Chạy trong GitHub Actions mỗi 3 giờ nhưng chỉ làm mới khi lần chụp trước đã cũ hơn CHU_KY_GIO.
Có DISCORD_WEBHOOK_URL thì gửi thông báo khi có biến động lớn.
Chỉnh ngưỡng trong config/settings.json, mục "farm_trends" (xem DEFAULTS bên dưới).
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "docs" / "data"
OUT = DATA / "farm_trends.json"
SNAP = DATA / "farm_snapshots.json"
SITE = "https://nqminh043.github.io/poe2-tracker/trade.html"
VN = dt.timezone(dt.timedelta(hours=7))

DEFAULTS = {
    "chu_ky_gio": 12,          # bao lâu làm mới một lần
    "nguong_co_che": 20,       # % thay đổi của cả cơ chế để coi là biến động lớn
    "nguong_mon": 40,          # % thay đổi của một món đắt, bán chạy để coi là biến động lớn
    "mon_toi_thieu_div": 0.1,  # bỏ qua món rẻ hơn mức này
    "volume_toi_thieu": 50,    # bỏ qua món ít giao dịch hơn mức này
}

ABYSS_OMENS = {"Omen of Light", "Omen of Abyssal Echoes", "Omen of Sinistral Necromancy", "Omen of Dextral Necromancy",
               "Omen of the Liege", "Omen of the Sovereign", "Omen of the Blackblooded", "Omen of Putrefaction"}
MAXROLL = "https://maxroll.gg/poe2/currency/"

# Phương án viết sẵn cho từng cơ chế (nguồn: Maxroll, ConquestCapped 1.0, 11–18/12/2026).
# "buy": món tìm trên trade (type, mod id, min). Char người dùng: Explosive Concoction, Life thấp, chỉ damage lửa.
PLANS = {
    "abyss": {
        "name": "Abyss",
        "title": "Farm rương Abyss (phe Ulaman)",
        "steps": [
            "Cây Abyss: Balance of Power chọn Ulaman, Lord of the Pit chọn rải Abyss khắp map.",
            "Atlas Master Jado (Partial Translations). Chạy map vùng nước/biển (Water Mastery: rương thêm 15% currency).",
            "3 Abyss Tablet: 1 cái có 'four additional Abysses', 2 cái có 'Pits twice as likely to have Rewards'.",
            "Giết hết quái Abyss để mở pit, mở rương Abyssal cuối mỗi pit. Gặp Abyssal Depths thì vào.",
            "Char còn yếu: Waystone T15 5 mod, chưa corrupt.",
        ],
        "buy": [{"n": "Abyss Tablet (Pits twice as likely)", "type": "Abyss Tablet", "mods": [["explicit.stat_4256531808", None]]},
                {"n": "Abyss Tablet (four additional Abysses)", "type": "Abyss Tablet", "mods": [["explicit.stat_2890355696", 30]]}],
        "guide": MAXROLL + "abyssal-chest-farming",
    },
    "tablet": {
        "name": "Tablet",
        "title": "Tablet farm (bán tablet rơi ra)",
        "steps": [
            "3 Irradiated Tablet, mỗi cái có 'increased Quantity of Waystones found' 30%+ và 'Monsters have increased Effectiveness' 10%+.",
            "Atlas: Mountain Mastery '50% increased Quantity of Tablets', Nemesis Rising; cây Expedition lấy Cultivate the Sea.",
            "Atlas Master Jado (Partial Translations). Chạy map vùng núi và vùng biển.",
            "Làm hết league mechanic trong map; bán Delirium, Breach, Ritual, Abyss Tablet rơi ra.",
        ],
        "buy": [{"n": "Irradiated Tablet", "type": "Irradiated Tablet",
                 "mods": [["explicit.stat_2777224821", 30], ["explicit.stat_2065500219", 10]]}],
        "guide": MAXROLL + "tablet-farming-strategy",
    },
    "expedition": {
        "name": "Expedition",
        "title": "Expedition chest run",
        "steps": [
            "Cây Expedition: Steady Development, Strategic Advantage chọn Impact, Double or Nothing chọn Nothing.",
            "Map T15 alch, không cần tablet. Nổ hết rương currency vàng, chỉ đánh Remnant đáng tiền.",
            "Bỏ Remnant có mod miễn nhiễm lửa/ailment (build chỉ có damage lửa).",
            "Atlas Master Doryani (Stitch the Flesh).",
        ],
        "buy": [{"n": "Expedition Tablet", "type": "Expedition Tablet", "mods": []}],
        "guide": "https://conquestcapped.com/guides/path-of-exile-2/expedition-farming-atlas/",
    },
    "breach": {
        "name": "Breach",
        "title": "Breach (rare monster / gold)",
        "steps": [
            "Breach Tablet có 'Unstable Breaches in Map spawn an additional Rare Monster when Stabilised'.",
            "Thêm mod Monster Effectiveness / Rarity trên tablet. Đóng Breach nhanh, giết rare để lấy Catalyst, Splinter, Breachlord Sac.",
            "Cần clear nhanh và trụ được nhiều quái cùng lúc.",
        ],
        "buy": [{"n": "Breach Tablet (thêm rare)", "type": "Breach Tablet", "mods": [["explicit.stat_3762913035", None]]}],
        "guide": MAXROLL,
    },
    "delirium": {
        "name": "Delirium",
        "title": "Delirium Boss Rush",
        "steps": [
            "Chạy thẳng tới boss map khi đang trong sương Delirium để lấy Simulacrum Splinter và Liquid Emotion.",
            "Delirium Tablet có 'increased Stack size of Simulacrum Splinters' là tốt nhất.",
            "Sương càng dày quái càng mạnh: char Life thấp nên dừng ở mức sương vừa phải.",
        ],
        "buy": [{"n": "Delirium Tablet (Simulacrum Splinter)", "type": "Delirium Tablet", "mods": [["explicit.stat_3836551197", None]]}],
        "guide": MAXROLL,
    },
    "ritual": {
        "name": "Ritual",
        "title": "Ritual (săn Omen)",
        "steps": [
            "Ritual Tablet có 'Ritual Altars allow rerolling Favours' hoặc 'Favours have increased chance to be Omens'.",
            "Phải đứng trong vòng khi đánh: cần trâu và cap kháng dư.",
            "Bán Omen hiếm qua Currency Exchange, bán dần.",
        ],
        "buy": [{"n": "Ritual Tablet (Omen)", "type": "Ritual Tablet", "mods": [["explicit.stat_4219853180", None]]}],
        "guide": "https://conquestcapped.com/guides/path-of-exile-2/ritual-farming/",
    },
    "temple": {
        "name": "Vaal Temple",
        "title": "Vaal Temple / Soul Core",
        "steps": [
            "Temple Tablet có 'chance to gain an additional Crystal from Vaal Beacons'.",
            "Làm Vaal Beacon trong map, chạy Temple để lấy Soul Core và gặp Atziri.",
        ],
        "buy": [{"n": "Temple Tablet", "type": "Temple Tablet", "mods": []}],
        "guide": MAXROLL,
    },
}


def mechanic_of(group: str, name: str) -> str | None:
    if group == "Abyss" or name in ABYSS_OMENS:
        return "abyss"
    if group == "Ritual":
        return "ritual"
    if group in ("PrecursorTablets", "UniqueTablets"):
        return "tablet"
    if group == "Expedition":
        return "expedition"
    if group == "Breach" or "Breach" in name:
        return "breach"
    if group == "Delirium" or "Simulacrum" in name:
        return "delirium"
    if group == "SoulCores":
        return "temple"
    return None


def now() -> dt.datetime:
    return dt.datetime.now(VN)


def load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def current_prices(market: dict) -> dict:
    """{key: {n, g, d (divine), v (volume), c24}} — món trùng tên (tablet nhiều biến thể) lấy bản giao dịch nhiều nhất."""
    out = {}
    for g in market.get("groups", []):
        for it in g.get("items", []):
            name, d = it.get("name"), it.get("divine")
            if not name or not isinstance(d, (int, float)):
                continue
            key = f"{g.get('type')}|{name}"
            v = it.get("volume") or 0
            if key not in out or v > out[key]["v"]:
                out[key] = {"n": name, "g": g.get("type"), "d": d, "v": v, "c24": it.get("change_24h")}
    return out


def pct(a: float, b: float) -> float | None:
    return None if not b else (a / b - 1) * 100


def analyse(cur: dict, prev: dict | None, cfg: dict) -> dict:
    movers, mech = [], {}
    for key, it in cur.items():
        if it["d"] < cfg["mon_toi_thieu_div"] or it["v"] < cfg["volume_toi_thieu"]:
            continue
        if prev is not None:
            p = prev.get(key)
            ch = pct(it["d"], p["d"]) if p else None
        else:
            ch = it["c24"]  # lần đầu chưa có ảnh chụp cũ: dùng % 24 giờ của poe.ninja
        if ch is None:
            continue
        m = mechanic_of(it["g"], it["n"])
        row = {"n": it["n"], "d": round(it["d"], 4), "v": round(it["v"]), "ch": round(ch, 1), "m": m}
        movers.append(row)
        if m:
            w = it["d"] * max(it["v"], 1)  # trọng số = giá trị giao dịch
            s = mech.setdefault(m, {"w": 0.0, "wc": 0.0, "n": 0})
            s["w"] += w
            s["wc"] += w * max(min(ch, 300), -90)  # chặn số ảo của món nhảy giá bất thường
            s["n"] += 1
    mechanics = []
    for m, s in mech.items():
        top = sorted([r for r in movers if r["m"] == m], key=lambda r: -r["d"] * r["v"])[:5]
        mechanics.append({"id": m, "name": PLANS[m]["name"], "ch": round(s["wc"] / s["w"], 1), "n": s["n"],
                          "value": round(s["w"]), "top": top})
    mechanics.sort(key=lambda x: -x["ch"])
    rising = sorted([r for r in movers if r["ch"] > 0], key=lambda r: -r["ch"])[:15]
    falling = sorted([r for r in movers if r["ch"] < 0], key=lambda r: r["ch"])[:10]
    return {"mechanics": mechanics, "rising": rising, "falling": falling}


def pick_plan(res: dict, cfg: dict) -> dict | None:
    big = [m for m in res["mechanics"] if m["ch"] >= cfg["nguong_co_che"] and m["n"] >= 2]
    mch = {m["id"]: m["ch"] for m in res["mechanics"]}
    # một món đắt nhảy giá chỉ tính khi cả cơ chế của nó cũng đang tăng (tránh đề xuất theo một món jackpot)
    hot_items = [r for r in res["rising"] if r["ch"] >= cfg["nguong_mon"] and r["d"] >= 1 and r["v"] >= 300 and r["m"]
                 and mch.get(r["m"], 0) >= cfg["nguong_co_che"] / 2]
    reasons = []
    target = None
    if big:
        target = big[0]["id"]
        reasons.append(f"Cả nhóm {big[0]['name']} tăng {big[0]['ch']:+.0f}% (tính theo giá trị giao dịch, {big[0]['n']} món).")
    if hot_items:
        h = hot_items[0]
        target = target or h["m"]
        reasons.append(f"{h['n']} tăng {h['ch']:+.0f}% lên {h['d']:.2f} div ({h['v']} lượt giao dịch).")
    if not target:
        return None
    p = PLANS[target]
    top = next((m["top"] for m in res["mechanics"] if m["id"] == target), [])
    return {"mechanic": target, "name": p["name"], "title": p["title"], "why": reasons, "steps": p["steps"],
            "buy": p["buy"], "guide": p["guide"], "sell": [t["n"] for t in top[:4]]}


def discord(trends: dict) -> None:
    hook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    plan = trends.get("plan")
    if not hook or not plan:
        return
    desc = "\n".join(plan["why"]) + "\n\n" + "\n".join(f"• {s}" for s in plan["steps"][:4])
    payload = {"embeds": [{"title": f"📈 Biến động lớn: nên chuyển sang {plan['title']}", "url": SITE,
                           "description": desc[:3900], "color": 0xD9B46A}]}
    try:
        req = urllib.request.Request(hook, data=json.dumps(payload).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "poe2-tracker"})
        urllib.request.urlopen(req, timeout=30).read()
        print("Xu hướng farm: đã gửi Discord")
    except Exception as e:  # noqa: BLE001
        print(f"Xu hướng farm: lỗi gửi Discord ({e})")


def main() -> int:
    settings = load(ROOT / "config" / "settings.json", {})
    cfg = {**DEFAULTS, **(settings.get("farm_trends") or {})}
    market = load(DATA / "market-season.json", None)
    if not market or not market.get("groups"):
        print("Xu hướng farm: chưa có giá, bỏ qua")
        return 0
    snaps = load(SNAP, {"league": market.get("league"), "list": []})
    if snaps.get("league") != market.get("league"):  # league mới: chụp lại từ đầu
        snaps = {"league": market.get("league"), "list": []}
    t = now()
    last = snaps["list"][-1] if snaps["list"] else None
    force = "--force" in sys.argv
    if last and not force:
        age_h = (t - dt.datetime.fromisoformat(last["t"])).total_seconds() / 3600
        if age_h < cfg["chu_ky_gio"] - 0.5 and OUT.exists():
            print(f"Xu hướng farm: lần trước cách {age_h:.1f} giờ, chưa tới {cfg['chu_ky_gio']} giờ")
            return 0
    cur = current_prices(market)
    res = analyse(cur, last["p"] if last else None, cfg)
    plan = pick_plan(res, cfg)
    trends = {"updated": t.isoformat(timespec="minutes"), "league": market.get("league"),
              "prev": last["t"] if last else None, "hours": cfg["chu_ky_gio"],
              "basis": "so với lần chụp trước" if last else "% 24 giờ của poe.ninja (chưa có lần chụp trước)",
              "ex_per_div": market.get("exalted_per_divine"), "alert": bool(plan), "plan": plan, **res}
    save(OUT, trends)
    snaps["list"].append({"t": t.isoformat(timespec="minutes"),
                          "p": {k: {"d": v["d"], "v": v["v"]} for k, v in cur.items()}})
    snaps["list"] = snaps["list"][-14:]  # giữ 7 ngày
    save(SNAP, snaps)
    print(f"Xu hướng farm: ok ({len(res['mechanics'])} cơ chế, biến động lớn: {'có, ' + plan['name'] if plan else 'không'})")
    discord(trends)
    return 0


if __name__ == "__main__":
    sys.exit(main())
