"""Dịch nội dung tab Tra cứu sang tiếng Việt.

Thứ tự ưu tiên cho mỗi câu:
  1. config/dich-tay.txt   (bạn tự sửa: luôn thắng)
  2. bản dịch AI đã lưu trong docs/data/lookup_vi.json (Gemini, gói miễn phí)
  3. dịch theo từ điển config/tu-dien.txt + quy tắc câu (dịch thô, trang đánh dấu ≈)
Câu mới (khi game cập nhật) được Gemini dịch tự động nếu có secret GEMINI_API_KEY; không có thì dùng mục 3.

Số trong câu được thay bằng {1}, {2}... để một bản dịch dùng cho mọi mức số; trang tự điền số lại.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VI_OUT = ROOT / "docs" / "data" / "lookup_vi.json"
GLOSSARY = ROOT / "config" / "tu-dien.txt"
MANUAL = ROOT / "config" / "dich-tay.txt"
SETTINGS = ROOT / "config" / "settings.json"

NUM = re.compile(r"\(-?\d+(?:\.\d+)?--?\d+(?:\.\d+)?\)|(?<![\d)])-?\d+(?:\.\d+)?")


def template(s: str) -> tuple[str, list[str]]:
    """'+(30-40) to maximum Life' -> ('+# to maximum Life', ['(30-40)'])"""
    return NUM.sub("#", s), NUM.findall(s)


def numbered(tpl: str) -> str:
    """'Adds # to # Fire Damage' -> 'Adds {1} to {2} Fire Damage'"""
    n = iter(range(1, 1000))
    return re.sub(r"#", lambda _m: "{%d}" % next(n), tpl)


def placeholders(s: str) -> list[str]:
    return sorted(re.findall(r"\{\d+\}", s))


# ---------- Từ điển ----------

def load_pairs(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if "|" in line and not line.lstrip().startswith("//"):
            en, vi = line.split("|", 1)
            if en.strip() and vi.strip():
                out[en.strip()] = vi.strip()
    return out


def low(s: str) -> str:
    return s[:1].lower() + s[1:] if s[1:2].islower() else s


ENGLISH_OK = {"Mana", "Buff", "Combo", "Totem", "Gem", "Rune", "Unique", "Charge", "Archon", "Infusion", "Herald", "Onslaught",
              "Power", "Frenzy", "Endurance", "Charm", "Rare", "Magic", "Jewel", "Corrupted", "Exposure", "Idol", "Soul", "Core"}


def english_left(vi: str) -> float:
    """Tỉ lệ từ tiếng Anh còn sót (không tính tên riêng viết hoa đã cho phép)."""
    words = re.findall(r"[A-Za-zÀ-ỹ']+", vi)
    if not words:
        return 0.0
    eng = [w for w in words if re.fullmatch(r"[A-Za-z']+", w) and w not in ENGLISH_OK and w.lower() not in VI_ASCII]
    return len(eng) / len(words)


VI_ASCII = {"tay", "sai", "co", "cho", "cap", "nhan", "tan", "mau", "khi", "thanh", "giao", "nhan", "theo", "mana", "phong",
            "va", "cua", "ban", "bao", "con", "an", "lan", "luc", "trung", "nho", "chi", "khoa", "ho", "tro", "so", "rune", "gem"}


class RuleTranslator:
    """Dịch thô: từ điển + vài mẫu câu hay gặp. Dùng khi chưa có bản dịch AI."""

    def __init__(self, glossary: dict[str, str]):
        self.g = glossary
        keys = sorted(glossary, key=lambda k: (-len(k.split()), -len(k)))
        self.rx = re.compile(r"(?<![\w'])(" + "|".join(re.escape(k) for k in keys) + r")(?![\w'])") if keys else None
        sent = [
            (r"Grants Skill: Level # (.+)", lambda m: f"Cho kỹ năng: {m[1]} cấp #"),
            (r"Grants Skill: (.+)", lambda m: f"Cho kỹ năng: {m[1]}"),
            (r"Requires Level #", lambda m: "Yêu cầu cấp #"),
            (r"Has # Charm Slots?", lambda m: "Có # ô Bùa (Charm)"),
            (r"Limited to: #", lambda m: "Giới hạn: #"),
            (r"Lasts # seconds", lambda m: "Kéo dài # giây"),
            (r"Consumes # Charges on use", lambda m: "Tiêu # Charge mỗi lần dùng"),
            (r"Holds # Charges", lambda m: "Chứa # Charge"),
            (r"Recovers # (Life|Mana)", lambda m: f"Hồi # {self.phrase(m[1])}"),
            (r"Recovers # (Life|Mana) over # seconds", lambda m: f"Hồi # {self.phrase(m[1])} trong # giây"),
            (r"([A-Z][A-Za-z ]+): (.+)", lambda m: f"{self.phrase(m[1])}: {self.phrase(m[2])}"),
            (r"Radius: (.+)", lambda m: f"Bán kính: {m[1]}"),
            (r"Minions have (.+)", lambda m: "Tay sai có " + low(self.line(m[1]))),
            (r"Allies in your Presence have (.+)", lambda m: "Đồng minh trong Vùng hiện diện của bạn có " + low(self.line(m[1]))),
            (r"Enemies in your Presence have (.+)", lambda m: "Kẻ địch trong Vùng hiện diện của bạn có " + low(self.line(m[1]))),
            (r"(.+) while (.+)", lambda m: self.line(m[1]) + " khi " + self.phrase(m[2])),
            (r"(.+) if you(?:'ve| have)? (.+)", lambda m: self.line(m[1]) + " nếu bạn " + self.phrase(m[2])),
            (r"(.+) during (.+)", lambda m: self.line(m[1]) + " trong khi " + self.phrase(m[2])),
            (r"([+-]?#%?) to maximum (.+)", lambda m: f"{m[1]} {self.phrase(m[2])} tối đa"),
            (r"([+-]?#%?) to Level of all (.+)", lambda m: f"{m[1]} cấp cho tất cả {self.phrase(m[2])}"),
            (r"([+-]?#%?) to all (.+)", lambda m: f"{m[1]} tất cả {self.phrase(m[2])}"),
            (r"([+-]?#%?) to (.+)", lambda m: f"{m[1]} {self.phrase(m[2])}"),
            (r"#% increased (.+?)( per (.+))?", lambda m: f"Tăng #% {self.phrase(m[1])}" + (f" mỗi {self.phrase(m[3])}" if m[2] else "")),
            (r"#% reduced (.+?)( per (.+))?", lambda m: f"Giảm #% {self.phrase(m[1])}" + (f" mỗi {self.phrase(m[3])}" if m[2] else "")),
            (r"#% more (.+)", lambda m: f"{self.phrase(m[1])} nhiều hơn #%"),
            (r"#% less (.+)", lambda m: f"{self.phrase(m[1])} ít hơn #%"),
            (r"Adds # to # (.+?) to (.+)", lambda m: f"Thêm # đến # {self.phrase(m[1])} cho {self.phrase(m[2])}"),
            (r"Adds # to # (.+)", lambda m: f"Thêm # đến # {self.phrase(m[1])}"),
            (r"# to # (.+)", lambda m: f"# đến # {self.phrase(m[1])}"),
            (r"Gain #% of (.+?) as Extra (.+)", lambda m: f"Nhận thêm #% {self.phrase(m[1])} dưới dạng {self.phrase(m[2])}"),
            (r"Gain # (.+?) per enemy killed", lambda m: f"Nhận # {self.phrase(m[1])} mỗi kẻ địch bị giết"),
            (r"Gain (.+)", lambda m: "Nhận " + self.phrase(m[1])),
            (r"# (.+?) Regeneration per second", lambda m: f"Hồi # {self.phrase(m[1])} mỗi giây"),
            (r"Regenerate #%? (?:of )?(.+?) per second", lambda m: f"Hồi # {self.phrase(m[1])} mỗi giây".replace("Hồi #", "Hồi #%" if "%" in m[0] else "Hồi #")),
            (r"#% chance to (.+)", lambda m: f"#% cơ hội {self.phrase(m[1])}"),
            (r"#% of (.+?) Converted to (.+)", lambda m: f"#% {self.phrase(m[1])} chuyển thành {self.phrase(m[2])}"),
            (r"#% of (.+)", lambda m: f"#% {self.phrase(m[1])}"),
            (r"Cannot (.+)", lambda m: "Không thể " + self.phrase(m[1])),
            (r"Supports (.+)", lambda m: "Hỗ trợ " + self.phrase(m[1])),
        ]
        self.sent = [(re.compile(rf"^{p}$"), f) for p, f in sent]

    def phrase(self, s: str) -> str:
        """Thay từng cụm theo từ điển; các cụm danh từ đứng liền nhau được đảo theo trật tự tiếng Việt."""
        if not self.rx:
            return s
        parts: list[tuple[str, bool]] = []
        pos = 0
        for m in self.rx.finditer(s):
            if m.start() > pos:
                parts.append((s[pos:m.start()], False))
            parts.append((self.g[m.group(1)], True))
            pos = m.end()
        if pos < len(s):
            parts.append((s[pos:], False))
        out: list[str] = []
        run: list[str] = []
        for i, (txt, tr) in enumerate(parts):
            if tr and txt[:1].isupper():
                run.append(txt)
                continue
            if not tr and txt == " " and run and i + 1 < len(parts) and parts[i + 1][1] and parts[i + 1][0][:1].isupper():
                continue
            if run:
                out.append(" ".join(reversed(run)))
                run = []
            out.append(txt)
        if run:
            out.append(" ".join(reversed(run)))
        return re.sub(r"\s+", " ", "".join(out)).strip()

    def line(self, tpl: str) -> str:
        for rx, fn in self.sent:
            m = rx.match(tpl)
            if m:
                return fn(m)
        return self.phrase(tpl)

    def __call__(self, tpl: str) -> str:
        if len(tpl) > 160:  # câu mô tả dài: chỉ thay thuật ngữ, giữ trật tự câu
            out = self.rx.sub(lambda m: self.g[m.group(1)], tpl) if self.rx else tpl
        else:
            out = self.line(tpl)
        out = out[:1].upper() + out[1:] if out else out
        return numbered(out)

    def ok(self, vi: str) -> bool:
        return english_left(vi) <= 0.2


# ---------- Gemini (gói miễn phí) ----------

API = "https://generativelanguage.googleapis.com/v1beta"


def _post(url: str, body: dict, timeout: int = 120) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def pick_model(key: str, wanted: str) -> str | None:
    if wanted:
        return wanted
    try:
        with urllib.request.urlopen(f"{API}/models?key={key}&pageSize=200", timeout=30) as r:
            models = json.loads(r.read()).get("models", [])
    except Exception as e:
        print(f"  Gemini: không đọc được danh sách model ({e})")
        return None
    names = [m["name"].split("/", 1)[1] for m in models if "generateContent" in m.get("supportedGenerationMethods", [])]
    names = [n for n in names if n.startswith("gemini") and not re.search(r"tts|image|live|audio|embed|thinking|exp", n)]

    def score(n: str) -> tuple:
        ver = [float(x) for x in re.findall(r"gemini-(\d+(?:\.\d+)?)", n)] or [0]
        return ("flash-lite" in n, "flash" in n, "preview" not in n, ver[0], "latest" in n)

    names.sort(key=score, reverse=True)
    return names[0] if names else None


PROMPT = """Bạn dịch văn bản trong game Path of Exile 2 (ARPG) từ tiếng Anh sang tiếng Việt.
Yêu cầu:
- Dịch SÁT NGHĨA, đầy đủ, không thêm bớt ý, không giải thích. Văn phong ngắn gọn như dòng chỉ số trong game.
- Giữ nguyên các ký hiệu {1}, {2}, ... (là số) và dấu +, -, % đi kèm.
- Giữ nguyên tiếng Anh: tên kỹ năng, tên gem, tên vật phẩm, tên currency, tên riêng (người, nơi chốn, boss).
- "increased/reduced" = tăng/giảm (cộng dồn); "more/less" = nhiều hơn/ít hơn (nhân riêng) — phải phân biệt rõ.
- Dùng đúng các thuật ngữ sau:
{glossary}
Đầu vào là mảng JSON các đối tượng {"id", "en"}. Trả về mảng JSON cùng độ dài, mỗi phần tử {"id", "vi"}."""


def gemini_batch(key: str, model: str, batch: list[tuple[int, str]], glossary: dict[str, str]) -> dict[int, str]:
    text = " ".join(s for _, s in batch)
    used = [f"{k} = {v}" for k, v in glossary.items() if len(k) > 2 and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", text)]
    body = {
        "systemInstruction": {"parts": [{"text": PROMPT.replace("{glossary}", "\n".join(used[:250]) or "(không có)")}]},
        "contents": [{"role": "user", "parts": [{"text": json.dumps([{"id": i, "en": s} for i, s in batch], ensure_ascii=False)}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    res = _post(f"{API}/models/{model}:generateContent?key={key}", body)
    raw = "".join(p.get("text", "") for p in res["candidates"][0]["content"]["parts"])
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip()).strip()
    out = {}
    for r in json.loads(raw):
        try:
            out[int(r["id"])] = str(r["vi"]).strip()
        except (KeyError, ValueError, TypeError):
            continue
    return out


# ---------- Chạy ----------

def collect(items: list[dict]) -> dict[str, int]:
    """Mọi câu cần dịch -> số lần xuất hiện (để dịch câu hay gặp trước)."""
    cnt: dict[str, int] = {}

    def add(s: str):
        if s and re.search(r"[A-Za-z]{2}", s):
            t = template(s)[0]
            cnt[t] = cnt.get(t, 0) + 1

    for it in items:
        for f in ("d", "im", "st"):
            for s in it.get(f, []):
                add(s)
        for t in it.get("tiers", []):
            for s in t[2]:
                add(s)
        for sl in it.get("sl", []):
            for s in sl[1]:
                add(s)
    return cnt


def translate_all(items: list[dict]) -> None:
    cfg = {}
    try:
        cfg = json.loads(SETTINGS.read_text(encoding="utf-8")).get("dich", {})
    except Exception:
        pass
    glossary = load_pairs(GLOSSARY)
    manual = {numbered(template(k)[0]) if "{" not in k else k: v for k, v in load_pairs(MANUAL).items()}
    rule = RuleTranslator(glossary)
    old = {}
    if VI_OUT.exists():
        try:
            old = json.loads(VI_OUT.read_text(encoding="utf-8"))
        except Exception:
            old = {}
    ai: dict[str, str] = {k: v[0] for k, v in old.get("t", {}).items() if v[1] == "ai"}
    cnt = collect(items)
    todo = [t for t in sorted(cnt, key=lambda t: (-cnt[t], len(t))) if numbered(t) not in manual and t not in ai]

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    model, note = None, ""
    if todo and key and cfg.get("gemini", True):
        model = pick_model(key, cfg.get("gemini_model", ""))
        max_req = int(cfg.get("gemini_max_requests", 40))
        gap = float(cfg.get("gemini_seconds_between", 6))
        stop_at = time.time() + 60 * float(cfg.get("gemini_minutes", 7))
        done, reqs, i = 0, 0, 0
        while i < len(todo) and model and reqs < max_req and time.time() < stop_at:
            batch, size = [], 0
            while i < len(todo) and len(batch) < 40 and size < 6000:
                batch.append((len(batch), numbered(todo[i])))
                size += len(todo[i])
                i += 1
            reqs += 1
            try:
                got = gemini_batch(key, model, batch, glossary)
            except urllib.error.HTTPError as e:
                msg = e.read()[:300].decode(errors="replace")
                print(f"  Gemini lỗi {e.code}: {msg}")
                note = f"Gemini lỗi {e.code}"
                if e.code in (429, 403, 400, 404):
                    break  # hết lượt miễn phí hôm nay / khoá sai: lần chạy sau thử tiếp
                time.sleep(gap)
                continue
            except Exception as e:
                print(f"  Gemini lỗi: {e}")
                note = "Gemini lỗi"
                time.sleep(gap)
                continue
            for j, en in batch:
                vi = got.get(j)
                if vi and placeholders(vi) == placeholders(en):
                    ai[template_from_numbered(en)] = vi
                    done += 1
            time.sleep(gap)
        print(f"  Gemini ({model}): dịch thêm {done} câu trong {reqs} lượt gọi")
    elif todo and not key:
        note = "chưa có GEMINI_API_KEY"

    out: dict[str, list] = {}
    stat = {"tay": 0, "ai": 0, "qt": 0, "en": 0}
    for t in cnt:
        nt = numbered(t)
        if nt in manual:
            out[t] = [manual[nt], "tay"]
        elif t in ai:
            out[t] = [ai[t], "ai"]
        else:
            vi = rule(t)
            if not rule.ok(vi):
                stat["en"] += 1
                continue  # dịch thô còn nhiều chữ Anh: để trang hiện bản gốc, chờ AI dịch
            out[t] = [vi, "qt"]
        stat[out[t][1]] += 1
    data = {"updated": dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).isoformat(timespec="minutes"),
            "model": model or old.get("model", ""), "stat": stat, "note": note, "g": glossary, "t": out}
    VI_OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Bản dịch: {stat} ({note or 'ok'}), {VI_OUT.stat().st_size // 1024} KB")


def template_from_numbered(s: str) -> str:
    return re.sub(r"\{\d+\}", "#", s)
