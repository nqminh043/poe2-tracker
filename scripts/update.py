"""Lấy dữ liệu PoE 2 và viết lời khuyên tiếng Việt cho trang web.

Chạy tự động bởi GitHub Actions mỗi 3 giờ (xem .github/workflows/update.yml).
Chỉ dùng thư viện có sẵn của Python, không cần cài thêm gì.

Chạy thử trên máy: python scripts/update.py
Chạy với dữ liệu mẫu (không cần mạng): python scripts/update.py --fixture tests/fixture
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
OUT = ROOT / "docs" / "data"

NINJA = "https://poe.ninja/poe2/api/economy"
USER_AGENT = "poe2-tracker/1.0 (+https://github.com/nqminh043/poe2-tracker)"
VN_TZ = dt.timezone(dt.timedelta(hours=7))

# Nhóm giá lấy từ poe.ninja: (mã type, tên tiếng Việt, cơ chế farm, gợi ý atlas/tablet)
EXCHANGE_TYPES = [
    ("Currency", "Currency", None, None),
    ("Ritual", "Omen", "Ritual", "Tablet Ritual + nhánh Ritual trên cây atlas"),
    ("Essences", "Essence", "Essence", "Nhánh Essence trên cây atlas; waystone nhiều mod"),
    ("Breach", "Catalyst (Breach)", "Breach", "Tablet Breach + nhánh Breach trên cây atlas"),
    ("Delirium", "Liquid Emotion (Delirium)", "Delirium", "Tablet Delirium + nhánh Delirium trên cây atlas"),
    ("Expedition", "Expedition", "Expedition", "Tablet Expedition + nhánh Expedition trên cây atlas"),
    ("Abyss", "Abyssal Bones (Abyss)", "Abyss", "Nhánh Abyss trên cây atlas"),
    ("SoulCores", "Soul Core", None, None),
    ("Runes", "Rune", None, None),
    ("Fragments", "Fragment", None, None),
    ("UncutGems", "Uncut Gem", None, None),
]
STASH_TYPES = [
    ("PrecursorTablets", "Precursor Tablet"),
    ("UniqueTablets", "Unique Tablet"),
]

# Từ khoá phân loại video
VIDEO_TAGS = [
    ("build", "Build", r"build|starter|league start|build guide|tier list|ascendan|bossing|mapper"),
    ("farm", "Farm", r"farm|atlas|strateg|tablet|waystone|currency|profit|div(ine)?s? ?(/|per) ?h|money|juice|mapping"),
    ("craft", "Craft", r"craft|omen|essence|recomb|fractur|corrupt"),
    ("news", "Tin tức", r"patch|notes|news|reveal|announce|nerf|buff|hotfix|1\.0|0\.\d"),
]
VIDEO_TAGS.append(("market", "Thị trường", r"price|econom|market|trade|trading|flip|divine orb|exalted orb"))
LV_BEGIN = re.compile(r"beginner|new player|starter|league start|for new|easy|simple|budget|cheap|ssf|step by step|how to|explained|basics|tips|người mới|cơ bản", re.I)
LV_ADV = re.compile(r"advanced|min.?max|mirror|juic|pinnacle|uber|deep dive|math|endgame|100\+? ?div|optimi|theorycraft|nâng cao", re.I)
SKIP_LINE = re.compile(r"https?://|www\.|subscribe|patreon|discord|twitch|twitter|instagram|tiktok|merch|sponsor|affiliate|code |^#|^\d{1,2}:\d{2}|follow me|join the|membership|music|epidemic|♬|song:|credits|gear i use|my pc|my setup|channel member|^chapters|^timestamps|^-+$|^\W*$|e-?mail|business|inquir|contact|►|_{3,}|@\w+\.\w", re.I)


def level_of(text: str) -> str:
    a, b = bool(LV_ADV.search(text)), bool(LV_BEGIN.search(text))
    return "adv" if a and not b else "new" if b and not a else "mid"


def points_of(text: str, n: int = 3) -> list[str]:
    """3 ý đầu tiên có nghĩa trong phần mô tả (bỏ link, hashtag, quảng cáo)."""
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"&nbsp;|&#160;", " ", text)
    text = re.sub(r"&amp;", "&", text)
    out = []
    for line in re.split(r"[\r\n]+|(?<=[.!?])\s+(?=[A-ZÀ-Ỵ])", text):
        line = re.sub(r"\s+", " ", line).strip(" -•*|")
        if len(line) < 18 or SKIP_LINE.search(line) or line in out:
            continue
        out.append(line if len(line) <= 140 else line[:137].rsplit(" ", 1)[0] + "…")
        if len(out) >= n:
            break
    return out


POE2_RE = re.compile(r"poe ?2|path of exile 2|poe2", re.I)
POE1_RE = re.compile(r"path of exile 1|\bpoe ?1\b|\b3\.\d{2}\b|covens of umbra|kingsmarch|settlers of kalguur", re.I)


# ---------------------------------------------------------------- tiện ích

def now_vn() -> dt.datetime:
    return dt.datetime.now(VN_TZ)


def http_get(url: str, accept: str = "*/*", tries: int = 3) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 - mọi lỗi mạng đều thử lại
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"{url}: {last}")


class Source:
    """Đọc từ mạng, hoặc từ thư mục dữ liệu mẫu khi chạy thử."""

    def __init__(self, fixture: Path | None):
        self.fixture = fixture

    def json(self, url: str):
        if self.fixture:
            key = re.sub(r"[^A-Za-z0-9]+", "_", url.split("/economy/")[-1]).strip("_")
            p = self.fixture / f"{key}.json"
            if not p.exists():
                raise RuntimeError(f"thiếu dữ liệu mẫu {p.name}")
            return json.loads(p.read_text(encoding="utf-8"))
        return json.loads(http_get(url, "application/json"))

    def text(self, url: str) -> bytes:
        if self.fixture:
            raise RuntimeError("không đọc RSS khi chạy với dữ liệu mẫu")
        return http_get(url)


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def save_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def pct_24h(data) -> float | None:
    """sparkline.data là % thay đổi cộng dồn so với 7 ngày trước; lấy 2 điểm cuối."""
    pts = [x for x in (data or []) if isinstance(x, (int, float))]
    if len(pts) < 2:
        return None
    a, b = 1 + pts[-2] / 100, 1 + pts[-1] / 100
    if a <= 0:
        return None
    return round((b / a - 1) * 100, 1)


SMALL_WORDS = {"of", "the", "and", "to", "a", "in"}


def pretty_name(item_id) -> str:
    """Đổi mã như "omen-of-light" thành "Omen of Light" khi poe.ninja không gửi tên."""
    words = str(item_id or "?").replace("-", " ").split()
    return " ".join(w if i and w in SMALL_WORDS else w.capitalize() for i, w in enumerate(words))


def fmt_pct(x: float | None) -> str:
    return "?" if x is None else f"{x:+.0f}%"


CHAOS_PER_DIV: float | None = None  # đặt khi lấy giá, để ghi giá theo thứ tự Divine > Chaos > Exalted


def fmt_price(div: float, ex_per_div: float | None) -> str:
    if div >= 1:
        return f"{div:.1f} Divine"
    if CHAOS_PER_DIV and div * CHAOS_PER_DIV >= 1:
        c = div * CHAOS_PER_DIV
        return f"{c:.1f} Chaos" if c < 100 else f"{c:.0f} Chaos"
    if ex_per_div:
        ex = div * ex_per_div
        return f"{ex:.0f} Exalted" if ex >= 1 else f"{ex:.2f} Exalted"
    return f"{div:.3f} Divine"


# ---------------------------------------------------------------- thị trường

def pick_leagues(src: Source, settings: dict) -> list[dict]:
    """Trả về league mùa hiện tại và league vĩnh viễn (Standard hoặc Hardcore)."""
    leagues = src.json(f"{NINJA}/leagues")
    ids = [l.get("id") for l in leagues if l.get("id")]
    hc = bool(settings.get("hardcore"))
    perm = "Hardcore" if hc else "Standard"
    season = settings.get("league") if settings.get("league") in ids else None
    if not season:  # league mới nhất đã mở (theo league_start) mà poe.ninja đã có, ví dụ league của bản 1.0
        today = now_vn().date().isoformat()
        started = sorted(((d, n) for n, d in (settings.get("league_start") or {}).items() if str(d) <= today), reverse=True)
        for _, name in started:
            lid = ("HC " + name) if hc else name
            if lid in ids:
                season = lid
                break
    if not season:
        for lid in ids:  # poe.ninja đặt league mùa hiện tại lên đầu
            is_hc = lid.startswith("HC ") or lid == "Hardcore"
            if is_hc == hc and lid not in ("Standard", "Hardcore"):
                season = lid
                break
    out = []
    if season:
        out.append({"slug": "season", "id": season, "label": season, "note": "league mùa hiện tại"})
    out.append({"slug": "standard", "id": perm, "label": perm, "note": "league vĩnh viễn, giá thường khác mùa hiện tại"})
    return out


def fetch_market(src: Source, league: str, status: dict, tag: str = "") -> dict:
    q = urllib.parse.quote(league)
    rates = {}
    primary = "divine"
    groups = []
    names = {}
    for type_id, label, mechanic, hint in EXCHANGE_TYPES:
        try:
            d = src.json(f"{NINJA}/exchange/current/overview?league={q}&type={type_id}")
        except Exception as e:  # noqa: BLE001
            status[f"poe.ninja{tag} {label}"] = f"lỗi: {e}"
            continue
        core = d.get("core") or {}
        if type_id == "Currency" or not rates:
            rates = core.get("rates") or rates
            primary = core.get("primary") or primary
        for it in core.get("items") or []:
            names[it.get("id")] = it
        to_div = 1.0 if primary == "divine" else (core.get("rates") or {}).get("divine") or 1.0
        items = []
        for ln in d.get("lines") or []:
            meta = names.get(ln.get("id"), {})
            spark = ln.get("sparkline") or {}
            val = (ln.get("primaryValue") or 0) * to_div
            items.append({
                "id": ln.get("id"),
                "name": meta.get("name") or pretty_name(ln.get("id")),
                "icon": ("https://web.poecdn.com" + meta["image"]) if str(meta.get("image", "")).startswith("/") else meta.get("image"),
                "divine": round(val, 5),
                "volume": round((ln.get("volumePrimaryValue") or 0) * to_div, 2),
                "change_7d": spark.get("totalChange"),
                "change_24h": pct_24h(spark.get("data")),
                "spark": spark.get("data") or [],
            })
        items.sort(key=lambda x: -x["divine"])
        groups.append({"type": type_id, "label": label, "mechanic": mechanic, "hint": hint, "items": items})
        status[f"poe.ninja{tag} {label}"] = f"ok ({len(items)} món)"
    for type_id, label in STASH_TYPES:
        try:
            d = src.json(f"{NINJA}/stash/current/item/overview?league={q}&type={type_id}")
        except Exception as e:  # noqa: BLE001
            status[f"poe.ninja{tag} {label}"] = f"lỗi: {e}"
            continue
        items = []
        for ln in d.get("lines") or []:
            spark = ln.get("sparkLine") or ln.get("sparkline") or {}
            items.append({
                "id": ln.get("detailsId") or ln.get("id"),
                "name": ln.get("name") or ln.get("baseType"),
                "icon": ln.get("icon"),
                "divine": round(ln.get("primaryValue") or 0, 5),
                "volume": ln.get("listingCount") or 0,
                "change_7d": spark.get("totalChange"),
                "change_24h": pct_24h(spark.get("data")),
                "spark": spark.get("data") or [],
            })
        items.sort(key=lambda x: -x["divine"])
        groups.append({"type": type_id, "label": label, "mechanic": None, "hint": None, "items": items, "listing": True})
        status[f"poe.ninja{tag} {label}"] = f"ok ({len(items)} món)"
    if not groups:
        raise RuntimeError("không lấy được nhóm giá nào từ poe.ninja")
    ex = rates.get("exalted") if primary == "divine" else None
    ch = rates.get("chaos") if primary == "divine" else None
    return {"league": league, "primary": primary, "exalted_per_divine": ex, "chaos_per_divine": ch, "groups": groups, "source": "poe.ninja"}


# ---------------------------------------------------------------- nguồn dự phòng: poe2scout.com

SCOUT = "https://api.poe2scout.com/poe2"
SCOUT_HINTS = [  # (từ khoá trong mã nhóm, tên cơ chế, gợi ý atlas/tablet)
    ("ritual", "Ritual", "Tablet Ritual + nhánh Ritual trên cây atlas"),
    ("omen", "Ritual", "Tablet Ritual + nhánh Ritual trên cây atlas"),
    ("essence", "Essence", "Nhánh Essence trên cây atlas; waystone nhiều mod"),
    ("breach", "Breach", "Tablet Breach + nhánh Breach trên cây atlas"),
    ("catalyst", "Breach", "Tablet Breach + nhánh Breach trên cây atlas"),
    ("delirium", "Delirium", "Tablet Delirium + nhánh Delirium trên cây atlas"),
    ("emotion", "Delirium", "Tablet Delirium + nhánh Delirium trên cây atlas"),
    ("expedition", "Expedition", "Tablet Expedition + nhánh Expedition trên cây atlas"),
    ("abyss", "Abyss", "Nhánh Abyss trên cây atlas"),
]


def scout_leagues(src: Source) -> list[dict]:
    return src.json(f"{SCOUT}/Leagues")


def fetch_market_scout(src: Source, league: str, status: dict, tag: str = "") -> dict:
    """Giá từ poe2scout.com (tính bằng Exalted), đổi sang cùng dạng với poe.ninja."""
    info = next((l for l in scout_leagues(src) if l.get("Value") == league), None)
    if not info or not info.get("DivinePrice"):
        raise RuntimeError(f"poe2scout không có league {league}")
    ex_per_div = float(info["DivinePrice"])
    chaos_per_div = float(info.get("ChaosDivinePrice") or 0) or None
    q = urllib.parse.quote(league)
    cats = src.json(f"{SCOUT}/Leagues/{q}/Items/Categories").get("CurrencyCategories") or []
    groups = []
    for c in cats:
        api = c.get("ApiId") or ""
        try:
            d = src.json(f"{SCOUT}/Leagues/{q}/Currencies/ByCategory?category={urllib.parse.quote(api)}&perPage=200&dataPoints=8&frequencyHours=24")
        except Exception as e:  # noqa: BLE001
            status[f"poe2scout{tag} {c.get('Label', api)}"] = f"lỗi: {e}"
            continue
        items = []
        for it in d.get("Items") or []:
            logs = [l for l in (it.get("PriceLogs") or []) if l and l.get("Price")]
            logs.sort(key=lambda l: l.get("Time", ""))  # cũ → mới
            cur = it.get("CurrentPrice") or (logs[-1]["Price"] if logs else 0)
            base = logs[0]["Price"] if logs else None
            spark = [round((p / base - 1) * 100, 2) for p in [l["Price"] for l in logs] + [cur]] if base else []
            ch24 = round((cur / logs[-2]["Price"] - 1) * 100, 1) if len(logs) >= 2 and logs[-2]["Price"] else None
            ch7 = round((cur / base - 1) * 100, 1) if base else None
            items.append({
                "id": it.get("ApiId"), "name": it.get("Text") or pretty_name(it.get("ApiId")),
                "icon": (it.get("IconUrl") or "").replace("com//", "com/"),
                "divine": round(cur / ex_per_div, 5),
                "volume": round((it.get("CurrentQuantity") or 0) * cur / ex_per_div, 2),
                "change_7d": ch7, "change_24h": ch24, "spark": spark,
            })
        items.sort(key=lambda x: -x["divine"])
        hint = next(((m, h) for k, m, h in SCOUT_HINTS if k in api.lower()), (None, None))
        label = c.get("Label") or api
        groups.append({"type": api, "label": label, "mechanic": hint[0], "hint": hint[1], "items": items})
        status[f"poe2scout{tag} {label}"] = f"ok ({len(items)} món)"
    groups.sort(key=lambda g: g["type"] != "currency")
    if not groups:
        raise RuntimeError("poe2scout không trả về nhóm giá nào")
    return {"league": league, "primary": "divine", "exalted_per_divine": ex_per_div,
            "chaos_per_divine": chaos_per_div, "groups": groups, "source": "poe2scout.com"}


def scout_meta(src: Source, league: str, status: dict) -> dict:
    """Tên và icon của từng món từ poe2scout (poe.ninja không gửi icon cho đa số món). Có lưu đệm."""
    path = OUT / "item_meta.json"
    cache = load_json(path, {})
    try:
        q = urllib.parse.quote(league)
        cats = src.json(f"{SCOUT}/Leagues/{q}/Items/Categories").get("CurrencyCategories") or []
        n = 0
        for c in cats:
            d = src.json(f"{SCOUT}/Leagues/{q}/Currencies/ByCategory?category={urllib.parse.quote(c.get('ApiId') or '')}&perPage=200&dataPoints=8&frequencyHours=24")
            for it in d.get("Items") or []:
                if it.get("ApiId"):
                    cache[it["ApiId"]] = {"name": it.get("Text"), "icon": (it.get("IconUrl") or "").replace("com//", "com/")}
                    n += 1
        save_json(path, cache)
        status["poe2scout (tên + icon)"] = f"ok ({n} món)"
    except Exception as e:  # noqa: BLE001
        status["poe2scout (tên + icon)"] = f"lỗi: {e} (dùng bản lưu)"
    return cache


def enrich(market: dict, meta: dict) -> None:
    for g in market.get("groups", []):
        for it in g["items"]:
            m = meta.get(it.get("id")) or {}
            if m.get("icon") and not it.get("icon"):
                it["icon"] = m["icon"]
            if m.get("name"):
                it["name"] = m["name"]


def update_history(market: dict, slug: str) -> list:
    path = OUT / f"history-{slug}.json"
    hist = load_json(path, [])
    if market.get("exalted_per_divine"):
        hist.append({
            "t": now_vn().isoformat(timespec="minutes"),
            "league": market["league"],
            "ex": round(market["exalted_per_divine"], 2),
            "chaos": round(market["chaos_per_divine"] or 0, 3),
        })
    hist = [h for h in hist if h.get("league") == market["league"]][-8 * 60:]  # ~60 ngày
    save_json(path, hist)
    return hist


# ---------------------------------------------------------------- lời khuyên theo quy tắc

def divine_change_24h(market: dict, hist: list) -> float | None:
    """% thay đổi giá Divine tính bằng Exalted trong 24 giờ (dương = Divine đắt lên).
    Dùng chung cho "Hôm nay nên biết" và thẻ tỷ giá để hai chỗ không bao giờ ghi ngược nhau."""
    ex = market.get("exalted_per_divine")
    if not ex:
        return None
    cutoff = now_vn() - dt.timedelta(days=1)
    ref = None
    for h in hist:
        try:
            if h.get("ex") and dt.datetime.fromisoformat(h["t"]) <= cutoff:
                ref = h
        except (KeyError, ValueError):
            continue
    # chỉ dùng lịch sử của trang khi mốc so sánh không quá cũ (≤ 30 giờ trước)
    if ref and now_vn() - dt.datetime.fromisoformat(ref["t"]) <= dt.timedelta(hours=30):
        return round((ex / ref["ex"] - 1) * 100, 1)
    line = next((i for g in market.get("groups", []) if g["type"] == "Currency" for i in g["items"] if i["id"] == "exalted"), None)
    if line and line.get("change_24h") is not None:
        return round(-line["change_24h"], 1)  # Exalted rẻ đi = Divine đắt lên
    return None


def league_age(settings: dict, league: str) -> int | None:
    base = league.removeprefix("HC ").strip()
    start = (settings.get("league_start") or {}).get(base)
    state = load_json(OUT / "state.json", {})
    if not start:
        start = (state.get("first_seen") or {}).get(base)
    if not start:
        start = now_vn().date().isoformat()
        state.setdefault("first_seen", {})[base] = start
        save_json(OUT / "state.json", state)
    try:
        return (now_vn().date() - dt.date.fromisoformat(start)).days
    except ValueError:
        return None


def phase_advice(age: int | None) -> dict | None:
    if age is None:
        return None
    if age < 0:
        return {"title": f"League mới mở sau {-age} ngày", "text": "Chuẩn bị build khởi đầu rẻ, xem video build league start. Giá league cũ không còn ý nghĩa với league mới."}
    if age <= 3:
        t = "Tuần đầu: currency có giá trị cao nhất cả mùa. Bán ngay đồ nhặt được có giá, đừng tích trữ. Ưu tiên lên map nhanh hơn là craft."
    elif age <= 14:
        t = "Tuần 1–2: giá đồ giảm nhanh từng ngày. Mua trang bị cần thiết thay vì tự craft; bắt đầu chọn 1 chiến lược farm và đi theo nó."
    elif age <= 42:
        t = "Giữa mùa: thị trường ổn định. Hợp để farm có hệ thống (tablet, waystone cao) và craft đồ để bán."
    else:
        t = "Cuối mùa: người chơi ít dần, đồ cao cấp rẻ đi. Đổi bớt currency lẻ sang Divine; mua đồ mạnh lúc giá thấp nếu còn chơi tiếp."
    return {"title": f"Ngày thứ {age + 1} của league", "text": t + " (kinh nghiệm chung, không phải số liệu)"}


def move_dir(it: dict, a24: float, a7: float) -> str | None:
    """Hướng biến động mạnh của một món: ưu tiên 24 giờ, rồi mới tới 7 ngày (giống badge trên trang)."""
    c24, c7 = it.get("change_24h"), it.get("change_7d")
    if c24 is not None and abs(c24) >= a24:
        return "up" if c24 > 0 else "down"
    if c7 is not None and abs(c7) >= a7:
        return "up" if c7 > 0 else "down"
    return None


def build_advice(market: dict, hist: list, settings: dict, age: int | None) -> list[dict]:
    adv: list[dict] = []
    ex = market.get("exalted_per_divine")
    min_vol = float(settings.get("min_volume_divine", 10))
    a24 = float(settings.get("alert_change_24h", 20))
    a7 = float(settings.get("alert_change_7d", 40))

    p = phase_advice(age)
    if p:
        adv.append({"kind": "phase", **p})

    # 1. Tỷ giá Divine ↔ Exalted
    if ex:
        change = market.get("divine_change_24h")
        text = f"1 Divine = {market['chaos_per_divine']:.2f} Chaos = {ex:.0f} Exalted" if market.get("chaos_per_divine") else f"1 Divine = {ex:.0f} Exalted"
        if change is not None and abs(change) >= 3:
            if change > 0:
                note = f"Divine tăng {change:.0f}% so với Exalted trong 24 giờ: nếu cần mua đồ bằng Exalted, đổi Divine lúc này có lợi."
            else:
                note = f"Divine giảm {-change:.0f}% so với Exalted trong 24 giờ: nên giữ Divine, đổi Exalted sang Divine nếu đang tích nhiều Exalted."
        else:
            note = "Tỷ giá ổn định trong 24 giờ qua."
        adv.append({"kind": "rate", "title": "Tỷ giá", "text": f"{text}. {note}", "note": note})

    # 2. Món tăng/giảm mạnh (có giao dịch đủ lớn)
    risers, fallers = [], []
    for g in market["groups"]:
        if g.get("listing"):
            continue
        for it in g["items"]:
            if it["volume"] < min_vol or it["divine"] <= 0 or it["id"] == market.get("primary"):
                continue
            d = move_dir(it, a24, a7)
            if d == "up":
                risers.append((max(it.get("change_24h") or 0, (it.get("change_7d") or 0) / 2), it, g))
            elif d == "down":
                fallers.append((min(it.get("change_24h") or 0, (it.get("change_7d") or 0) / 2), it, g))
    risers.sort(key=lambda x: -x[0])
    fallers.sort(key=lambda x: x[0])
    def line(it):
        return f"{it['name']}: {fmt_price(it['divine'], ex)} ({fmt_pct(it['change_24h'])} 24h, {fmt_pct(it['change_7d'])} 7 ngày)"
    if risers:
        lst = [line(it) for _, it, _ in risers[:5]]
        adv.append({"kind": "sell", "title": "Đang tăng mạnh: bán nếu đang có", "list": lst,
                    "text": "Nếu bạn đang giữ, bán dần khi giá còn cao. Tránh mua đuổi lúc đang tăng."})
    if fallers:
        lst = [line(it) for _, it, _ in fallers[:5]]
        adv.append({"kind": "buy", "title": "Đang giảm mạnh: mua nếu cần dùng", "list": lst,
                    "text": "Nếu cần để craft hay dùng, đây là lúc mua rẻ. Đừng bán tháo nếu không cần tiền gấp."})

    # 3. Cơ chế đáng farm: giá trị trung bình 5 món đắt nhất có giao dịch
    mech = []
    for g in market["groups"]:
        if not g.get("mechanic"):
            continue
        top = [i for i in g["items"] if i["volume"] >= min_vol / 4][:5]
        if not top:
            continue
        avg = sum(i["divine"] for i in top) / len(top)
        mech.append((avg, g, top))
    mech.sort(key=lambda x: -x[0])
    if mech:
        parts = []
        for avg, g, top in mech[:3]:
            parts.append(f"{g['mechanic']} (trung bình {fmt_price(avg, ex)}): {', '.join(i['name'] for i in top[:3])}. {g['hint']}.")
        adv.append({"kind": "farm", "title": "Cơ chế đáng farm lúc này (theo giá đồ rơi)", "list": parts,
                    "text": "Xếp theo giá trung bình 5 món đắt nhất của mỗi cơ chế. Xem tab Video để tìm hướng dẫn farm cơ chế đứng đầu."})

    # 4. Tablet
    tabs = next((g for g in market["groups"] if g["type"] == "PrecursorTablets"), None)
    if tabs and tabs["items"]:
        top = tabs["items"][:3]
        adv.append({"kind": "tablet", "title": "Tablet đắt nhất", "list": [f"{i['name']}: {fmt_price(i['divine'], ex)}" for i in top],
                    "text": "Tablet đắt nghĩa là nhiều người dùng nó để farm: xem video về cơ chế đó. Nhặt được thì bán sẽ có lời."})

    # 5. Craft: currency craft biến động
    cur = next((g for g in market["groups"] if g["type"] == "Currency"), None)
    if cur:
        moves = [i for i in cur["items"] if i["id"] not in ("divine",) and i.get("change_7d") is not None and abs(i["change_7d"]) >= 15 and i["volume"] >= min_vol]
        moves.sort(key=lambda i: i["change_7d"])
        cheap = [i for i in moves if i["change_7d"] < 0][:3]
        dear = [i for i in moves if i["change_7d"] > 0][-3:]
        if cheap or dear:
            t = []
            if cheap:
                t.append("Rẻ đi (nên mua để craft): " + ", ".join(f"{i['name']} {fmt_pct(i['change_7d'])}" for i in cheap))
            if dear:
                t.append("Đắt lên (craft tốn hơn, cân nhắc mua đồ sẵn): " + ", ".join(f"{i['name']} {fmt_pct(i['change_7d'])}" for i in dear))
            adv.append({"kind": "craft", "title": "Chi phí craft (7 ngày qua)", "list": t, "text": ""})
    return adv


# ---------------------------------------------------------------- video & tin

ATOM = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "media": "http://search.yahoo.com/mrss/"}


def resolve_channel(src: Source, handle: str, cache: dict) -> str | None:
    if handle.startswith("UC"):
        return handle
    if handle in cache:
        return cache[handle]
    html = src.text(f"https://www.youtube.com/{handle}").decode("utf-8", "ignore")
    m = re.search(r'"externalId":"(UC[\w-]{22})"', html) or re.search(r'channel_id=(UC[\w-]{22})', html)
    if m:
        cache[handle] = m.group(1)
        return m.group(1)
    return None


def tag_video(title: str) -> list[str]:
    return [key for key, _, pat in VIDEO_TAGS if re.search(pat, title, re.I)]


def fetch_videos(src: Source, settings: dict, status: dict) -> list[dict]:
    cache_path = OUT / "channels_cache.json"
    cache = load_json(cache_path, {})
    days = int(settings.get("video_days", 14))
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    videos = []
    for line in read_lines(CONFIG / "channels.txt"):
        handle, _, flag = (s.strip() for s in line.partition("|"))
        take_all = flag.lower().replace("ấ", "a").startswith("tat")
        try:
            cid = resolve_channel(src, handle, cache)
            if not cid:
                status[f"YouTube {handle}"] = "lỗi: không tìm thấy kênh, kiểm tra lại tên"
                continue
            root = ET.fromstring(src.text(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"))
            author = root.findtext("a:title", default=handle, namespaces=ATOM)
            n = 0
            for e in root.findall("a:entry", ATOM):
                title = e.findtext("a:title", default="", namespaces=ATOM)
                pub = dt.datetime.fromisoformat(e.findtext("a:published", default="", namespaces=ATOM))
                if pub < since or not (take_all or POE2_RE.search(title)) or (POE1_RE.search(title) and not POE2_RE.search(title)):
                    continue
                vid = e.findtext("yt:videoId", default="", namespaces=ATOM)
                desc = e.findtext("media:group/media:description", default="", namespaces=ATOM)
                videos.append({
                    "id": vid, "title": title, "channel": author,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "thumb": f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg",
                    "published": pub.astimezone(VN_TZ).isoformat(timespec="minutes"),
                    "tags": tag_video(title),
                    "points": points_of(desc),
                    "level": level_of(title + " " + desc[:400]),
                    "short": "#shorts" in (title + desc).lower(),
                })
                n += 1
            status[f"YouTube {handle}"] = f"ok ({n} video PoE 2 mới)"
        except Exception as e:  # noqa: BLE001
            status[f"YouTube {handle}"] = f"lỗi: {e}"
    save_json(cache_path, cache)
    seen = set()
    videos = [v for v in videos if not (v["id"] in seen or seen.add(v["id"]))]
    videos.sort(key=lambda v: v["published"], reverse=True)
    seen_t = set()  # cùng kênh đăng lại cùng tiêu đề (stream hằng ngày): chỉ giữ bản mới nhất
    videos = [v for v in videos if not ((v["channel"], v["title"].lower()) in seen_t or seen_t.add((v["channel"], v["title"].lower())))]
    return videos


def fetch_news(src: Source, status: dict) -> list[dict]:
    items = []
    for line in read_lines(CONFIG / "feeds.txt"):
        parts = [s.strip() for s in line.split("|")]
        name, url = parts[0], parts[1] if len(parts) > 1 else ""
        only2 = len(parts) > 2 and "poe2" in parts[2].lower()
        try:
            try:
                raw = src.text(url)
            except Exception:  # noqa: BLE001 - Reddit hay chặn máy GitHub: thử old.reddit.com
                if "www.reddit.com" not in url:
                    raise
                raw = src.text(url.replace("www.reddit.com", "old.reddit.com"))
            root = ET.fromstring(raw)
            n = 0
            entries = root.findall(".//item") or root.findall("a:entry", ATOM)
            for e in entries[:15]:
                title = (e.findtext("title") or e.findtext("a:title", namespaces=ATOM) or "").strip()
                link = e.findtext("link") or ""
                if not link:
                    le = e.find("a:link", ATOM)
                    link = le.get("href") if le is not None else ""
                date = e.findtext("pubDate") or e.findtext("a:updated", namespaces=ATOM) or e.findtext("a:published", namespaces=ATOM) or ""
                desc = e.findtext("description") or e.findtext("a:summary", namespaces=ATOM) or e.findtext("a:content", namespaces=ATOM) or ""
                source = name
                if "news.google.com" in url:  # tiêu đề dạng "… - Polygon.com": tách tên báo ra
                    m = re.match(r"(.+?)\s+-\s+([^-]{2,40})$", title)
                    if m:
                        title, source = m.group(1).strip(), re.sub(r"\.(com|net|org)$", "", m.group(2).strip())
                both = title + " " + desc[:600]
                if (POE1_RE.search(both) and not POE2_RE.search(title)) or (only2 and not POE2_RE.search(both)):
                    continue  # bỏ tin chỉ về PoE 1
                items.append({"source": source, "title": title, "url": link.strip(), "date": date.strip(),
                              "points": [x for x in points_of(desc) if title[:35].lower() not in x.lower()],
                              "tags": tag_video(title), "level": level_of(title + " " + desc[:400])})
                n += 1
            status[f"Tin: {name}"] = f"ok ({n} tin PoE 2)"
        except Exception as e:  # noqa: BLE001
            status[f"Tin: {name}"] = f"lỗi: {e}"
    for it in items:  # chuẩn hoá ngày về giờ VN để xếp tin mới lên đầu
        d = it.get("date", "")
        try:
            t = email.utils.parsedate_to_datetime(d) if "," in d[:5] or re.match(r"\w{3}, ", d) else dt.datetime.fromisoformat(d.replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=dt.timezone.utc)
            it["date"] = t.astimezone(VN_TZ).isoformat(timespec="minutes")
        except (TypeError, ValueError, IndexError):
            it["date"] = ""
    seen = set()
    items = [i for i in items if not (i["url"] in seen or seen.add(i["url"]))]
    items.sort(key=lambda i: i["date"], reverse=True)
    return items[:60]


# ---------------------------------------------------------------- Reddit (lấy sẵn, vì trình duyệt hay bị Reddit chặn)

REDDIT_LISTS = [  # (mã, subreddit, khoảng thời gian, điểm tối thiểu) — khớp RD_SUBS trong index.html
    ("day", "PathOfExile2", "day", 100),
    ("week", "PathOfExile2", "week", 500),
    ("builds", "pathofexile2builds", "week", 50),
]
REDDIT_P1 = re.compile(r"path of exile 1|\bpoe ?1\b|\b3\.\d{2}\b", re.I)


def reddit_posts(sub: str, t: str) -> list[dict]:
    """Thử lần lượt vài địa chỉ của Reddit; địa chỉ nào trả lời được thì dùng."""
    last = None
    for host in ("www.reddit.com", "old.reddit.com", "api.reddit.com"):
        url = f"https://{host}/r/{sub}/top.json?t={t}&limit=25&raw_json=1" if host != "api.reddit.com" else f"https://{host}/r/{sub}/top?t={t}&limit=25&raw_json=1"
        try:
            d = json.loads(http_get(url, "application/json", tries=1))
            return [c["data"] for c in d["data"]["children"]]
        except Exception as e:  # noqa: BLE001
            last = e
    raise RuntimeError(str(last)[:120])


def fetch_reddit(status: dict) -> None:
    """Ghi docs/data/reddit.json. Lỗi thì giữ bản cũ để trang vẫn có bài để đọc."""
    path = OUT / "reddit.json"
    data = load_json(path, {"lists": {}})
    ok = 0
    for key, sub, t, min_score in REDDIT_LISTS:
        try:
            posts = reddit_posts(sub, t)
        except Exception as e:  # noqa: BLE001
            status[f"Reddit r/{sub} ({t})"] = f"lỗi: {e} (trang dùng bản lấy trước đó, nếu có)"
            continue
        keep = []
        for d in posts:
            if d.get("stickied") or d.get("over_18") or REDDIT_P1.search(d.get("title", "")) or (d.get("score") or 0) < min_score:
                continue
            thumb = d.get("thumbnail") or ""
            keep.append({"title": d.get("title", ""), "url": "https://www.reddit.com" + d.get("permalink", ""),
                         "score": d.get("score", 0), "comments": d.get("num_comments", 0),
                         "flair": d.get("link_flair_text") or "", "thumb": thumb if thumb.startswith("https") else ""})
        data["lists"][key] = {"updated": now_vn().isoformat(timespec="minutes"), "items": keep[:12]}
        status[f"Reddit r/{sub} ({t})"] = f"ok ({len(keep)} bài)"
        ok += 1
    if ok:
        data["updated"] = now_vn().isoformat(timespec="minutes")
    save_json(path, data)


# ---------------------------------------------------------------- hôm nay nên biết

def build_today(results: dict, videos: list, news: list, settings: dict) -> list[dict]:
    items = []
    now = now_vn()
    nl = settings.get("next_launch") or {}
    try:
        t = dt.datetime.fromisoformat(nl["time"])
        left = t - now
        if dt.timedelta(0) < left < dt.timedelta(days=30):
            d, h = left.days, left.seconds // 3600
            items.append({"icon": "🚀", "text": f"{nl.get('name', 'Mùa mới')} mở lúc {t.astimezone(VN_TZ):%H:%M %d/%m} (giờ VN), còn {d} ngày {h} giờ. Chờ patch notes rồi hãy chốt build."})
        elif dt.timedelta(days=-3) < left <= dt.timedelta(0):
            items.append({"icon": "🚀", "text": f"{nl.get('name', 'Mùa mới')} đã mở lúc {t.astimezone(VN_TZ):%H:%M %d/%m}. Giá mấy ngày đầu thay đổi rất nhanh: bán sớm đồ nhặt được, đừng tích trữ."})
    except (KeyError, ValueError, TypeError):
        pass
    market = (results.get("season") or (None, None))[0]
    if market and market.get("groups"):
        ex = market.get("exalted_per_divine")
        if ex:
            c = market.get("divine_change_24h")
            trend = "" if c is None else f", {'tăng' if c > 0 else 'giảm'} {abs(c):.0f}% so với 24 giờ trước" if abs(c) >= 3 else ", ổn định trong 24 giờ qua"
            items.append({"icon": "💱", "text": f"1 Divine = {ex:.0f} Exalted{trend} ({market['league']})."})
        min_vol = float(settings.get("min_volume_divine", 10))
        movers = [i for g in market["groups"] if not g.get("listing") for i in g["items"]
                  if i.get("change_24h") is not None and i["volume"] >= min_vol and i["id"] != market.get("primary")]
        if movers:
            m = max(movers, key=lambda i: abs(i["change_24h"]))
            if abs(m["change_24h"]) >= 10:
                items.append({"icon": "📈" if m["change_24h"] > 0 else "📉",
                              "text": f"{m['name']} {'tăng' if m['change_24h'] > 0 else 'giảm'} {abs(m['change_24h']):.0f}% trong 24 giờ, giờ khoảng {fmt_price(m['divine'], ex)}."})
    off = [n for n in news if ("GGG" in n.get("source", "") or "Steam" in n.get("source", "")) and n.get("title")]
    if off:
        items.append({"icon": "📰", "text": f"Tin chính thức mới nhất: {off[0]['title']}", "url": off[0]["url"]})
    if videos:
        v = next((v for v in videos if v.get("level") == "new"), videos[0])
        items.append({"icon": "▶️", "text": f"Video nên xem: {v['title']} ({v['channel']})", "url": v["url"]})
    return items[:5]


# ---------------------------------------------------------------- câu hỏi cho AI chat

def build_prompt(market: dict, advice: list, videos: list) -> str:
    global CHAOS_PER_DIV
    CHAOS_PER_DIV = market.get("chaos_per_divine")
    ex = market.get("exalted_per_divine")
    lines = [
        "Bạn là chuyên gia Path of Exile 2. Dựa trên số liệu thị trường dưới đây (lấy từ poe.ninja),",
        "hãy trả lời bằng tiếng Việt, ngắn gọn, dễ hiểu cho người chơi bình thường:",
        "1) Nên farm cơ chế nào để kiếm currency (kèm gợi ý cây atlas, tablet, waystone)?",
        "2) Nên bán gì, giữ gì, mua gì lúc này?",
        "3) Có cách craft nào rẻ và đáng làm với giá hiện tại không?",
        "Hãy nói rõ chỗ nào bạn không chắc.",
        "",
        f"League: {market['league']} ({market.get('note', '')}). Thời điểm: {now_vn():%d/%m/%Y %H:%M} (giờ Việt Nam).",
    ]
    if ex:
        lines.append(f"Tỷ giá: 1 Divine = {market.get('chaos_per_divine') or 0:.2f} Chaos = {ex:.0f} Exalted.")
    for g in market["groups"]:
        top = g["items"][:8]
        if not top:
            continue
        lines.append(f"\n{g['label']} (đắt nhất; giá, thay đổi 24h / 7 ngày):")
        for i in top:
            lines.append(f"- {i['name']}: {fmt_price(i['divine'], ex)}, {fmt_pct(i['change_24h'])} / {fmt_pct(i['change_7d'])}")
    lines.append("\nNhận xét tự động của trang:")
    for a in advice:
        lines.append(f"- {a['title']}: {'; '.join(a.get('list') or [])} {a.get('text', '')}".rstrip())
    if videos:
        lines.append("\nVideo mới gần đây:")
        for v in videos[:10]:
            lines.append(f"- {v['channel']}: {v['title']}")
    return "\n".join(lines)


# ---------------------------------------------------------------- thông báo Discord

SITE = "https://nqminh043.github.io/poe2-tracker/"


def post_discord(webhook: str, payload: dict) -> None:
    req = urllib.request.Request(webhook, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        r.read()


def notify(results: dict, videos: list, news: list, settings: dict, status: dict, today_items: list | None = None) -> None:
    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        status["Thông báo Discord"] = "chưa cài (xem README, mục Thông báo Discord)"
        return
    cfg = {"price": True, "news": True, "videos": True, "price_change_24h": 30, **(settings.get("notify") or {})}
    path = OUT / "notify_state.json"
    state = load_json(path, {})
    first = not state.get("connected")
    sent = set(state.get("sent", []))
    today = now_vn().date().isoformat()
    embeds = []

    market = (results.get("season") or (None, None))[0]
    if cfg["price"] and market and market.get("groups"):
        global CHAOS_PER_DIV
        CHAOS_PER_DIV = market.get("chaos_per_divine")
        ex = market.get("exalted_per_divine")
        th = float(cfg["price_change_24h"])
        min_vol = float(settings.get("min_volume_divine", 10))
        lines = []
        for g in market["groups"]:
            if g.get("listing"):
                continue
            for it in g["items"]:
                c = it.get("change_24h")
                if c is None or abs(c) < th or it["volume"] < min_vol or it["id"] == market.get("primary"):
                    continue
                key = f"p:{it['id']}:{today}:{'up' if c > 0 else 'down'}"
                if key in sent:
                    continue
                sent.add(key)
                arrow = "🟢 tăng" if c > 0 else "🔴 giảm"
                lines.append((abs(c), f"{arrow} **{it['name']}** {fmt_pct(c)} trong 24 giờ → {fmt_price(it['divine'], ex)}"))
        lines.sort(key=lambda x: -x[0])
        if lines:
            embeds.append({"title": f"Giá biến động mạnh ({market['league']})", "url": SITE, "color": 0xC8A86B,
                           "description": "\n".join(l for _, l in lines[:10])[:4000]})

    if cfg["news"]:
        fresh = [n for n in news if n.get("url") and f"n:{n['url']}" not in sent]
        for n in fresh:
            sent.add(f"n:{n['url']}")
        if fresh and not first:
            embeds.append({"title": "Tin mới", "color": 0x5865F2,
                           "description": "\n".join(f"• [{n['title'][:150]}]({n['url']}) ({n['source']})" for n in fresh[:8])[:4000]})

    if cfg["videos"]:
        fresh = [v for v in videos if f"v:{v['id']}" not in sent]
        for v in fresh:
            sent.add(f"v:{v['id']}")
        if fresh and not first:
            embeds.append({"title": "Video PoE 2 mới", "color": 0xFF0000,
                           "description": "\n".join(f"• [{v['title'][:120]}]({v['url']}) ({v['channel']})" for v in fresh[:8])[:4000]})

    if cfg.get("daily", True) and today_items and f"d:{today}" not in sent and now_vn().hour >= 7 and not first:
        sent.add(f"d:{today}")
        embeds.insert(0, {"title": f"Hôm nay nên biết ({now_vn():%d/%m})", "url": SITE, "color": 0xE0B04A,
                          "description": "\n".join(f"{i['icon']} {i['text']}" + (f" [mở]({i['url']})" if i.get("url", "").startswith("http") else "") for i in today_items)[:4000]})

    content = None
    if first:
        content = (f"✅ Đã kết nối thông báo PoE 2 Tracker. Từ giờ bạn sẽ nhận tin khi giá biến động mạnh, "
                   f"có tin chính thức mới hoặc video PoE 2 mới. Trang: {SITE}")
    if not embeds and not content:
        status["Thông báo Discord"] = "ok (không có gì mới)"
    else:
        try:
            post_discord(webhook, {"username": "PoE 2 Tracker", "content": content, "embeds": embeds[:10]})
            status["Thông báo Discord"] = f"ok (đã gửi {len(embeds)} mục)"
            state["connected"] = True
        except Exception as e:  # noqa: BLE001
            status["Thông báo Discord"] = f"lỗi: {e} (kiểm tra lại DISCORD_WEBHOOK_URL)"
            return  # không lưu, lần sau gửi lại
    state["sent"] = sorted(sent)[-3000:]
    save_json(path, state)


# ---------------------------------------------------------------- chạy

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixture", type=Path, help="thư mục dữ liệu mẫu, không dùng mạng")
    ap.add_argument("--out", type=Path, help="thư mục ghi kết quả (mặc định docs/data)")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = args.out
    src = Source(args.fixture)
    settings = load_json(CONFIG / "settings.json", {})
    status: dict[str, str] = {}
    OUT.mkdir(parents=True, exist_ok=True)

    try:
        leagues = pick_leagues(src, settings)
    except Exception as e:  # noqa: BLE001
        status["poe.ninja"] = f"lỗi: {e}"
        leagues = load_json(OUT / "leagues.json", {}).get("list", [])
        if not leagues:
            try:  # thử lấy danh sách league từ poe2scout
                cur = next(l["Value"] for l in scout_leagues(src) if l.get("IsCurrent"))
                leagues = [{"slug": "season", "id": cur, "label": cur, "note": "league mùa hiện tại"},
                           {"slug": "standard", "id": "Standard", "label": "Standard", "note": "league vĩnh viễn, giá thường khác mùa hiện tại"}]
            except Exception as e2:  # noqa: BLE001
                status["poe2scout"] = f"lỗi: {e2}"
    results = {}
    meta = scout_meta(src, leagues[0]["id"], status) if leagues and not args.fixture else {}
    for lg in leagues:
        slug = lg["slug"]
        try:
            try:
                market = fetch_market(src, lg["id"], status, f" [{lg['label']}]")
            except Exception as e:  # noqa: BLE001 - poe.ninja hỏng hẳn: dùng poe2scout
                status[f"poe.ninja [{lg['label']}]"] = f"lỗi: {e} → dùng poe2scout"
                market = fetch_market_scout(src, lg["id"], status, f" [{lg['label']}]")
            enrich(market, meta)
            market.update({"slug": slug, "note": lg["note"], "updated": now_vn().isoformat(timespec="minutes"),
                           "thresholds": {"min_volume": float(settings.get("min_volume_divine", 10)),
                                          "h24": float(settings.get("alert_change_24h", 20)),
                                          "d7": float(settings.get("alert_change_7d", 40))}})
            global CHAOS_PER_DIV
            CHAOS_PER_DIV = market.get("chaos_per_divine")
            hist = update_history(market, slug)
            market["divine_change_24h"] = divine_change_24h(market, hist)
            age = league_age(settings, lg["id"]) if slug == "season" else None
            advice = build_advice(market, hist, settings, age)
            save_json(OUT / f"market-{slug}.json", market)
        except Exception as e:  # noqa: BLE001 - giữ dữ liệu cũ của league này
            status[f"poe.ninja [{lg['label']}]"] = f"lỗi: {e}"
            market = load_json(OUT / f"market-{slug}.json", None) or {"league": lg["id"], "groups": []}
            advice = load_json(OUT / f"advice-{slug}.json", {}).get("items", [])
        results[slug] = (market, advice)
    if leagues:
        save_json(OUT / "leagues.json", {"default": leagues[0]["slug"], "list": leagues})

    videos = fetch_videos(src, settings, status) if not args.fixture else []
    if videos or not args.fixture:
        old = load_json(OUT / "videos.json", {}).get("items", [])
        if not videos and old:
            videos = old  # giữ danh sách cũ nếu YouTube lỗi
        save_json(OUT / "videos.json", {"updated": now_vn().isoformat(timespec="minutes"), "items": videos})
    news = fetch_news(src, status) if not args.fixture else []
    if not args.fixture:
        fetch_reddit(status)
    if not args.fixture:
        old = load_json(OUT / "news.json", {}).get("items", [])
        save_json(OUT / "news.json", {"updated": now_vn().isoformat(timespec="minutes"), "items": news or old})

    for slug, (market, advice) in results.items():
        save_json(OUT / f"advice-{slug}.json", {"updated": now_vn().isoformat(timespec="minutes"), "league": market.get("league"),
                                                "items": advice, "prompt": build_prompt(market, advice, videos)})
    today_items = build_today(results, videos, news, settings)
    save_json(OUT / "today.json", {"updated": now_vn().isoformat(timespec="minutes"), "items": today_items})
    if not args.fixture:
        notify(results, videos, news, settings, status, today_items)
    save_json(OUT / "status.json", {"updated": now_vn().isoformat(timespec="minutes"), "sources": status})

    for k, v in status.items():
        print(f"{k}: {v}")
    # Chỉ báo lỗi (đỏ trên GitHub) khi mất hẳn dữ liệu giá
    return 0 if results and any(m.get("groups") for m, _ in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
