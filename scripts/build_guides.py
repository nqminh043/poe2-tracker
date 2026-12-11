"""Tạo trang docs/builds.html: hướng dẫn 5 build dự đoán meta PoE 2 bản 1.0.

Nội dung viết tay ở BUILDS bên dưới. Ảnh gem/item lấy theo docs/data/lookup.json
(icon poe2db + ảnh wiki poe2wiki.net), nên chạy lại script sau khi tab Tra cứu cập nhật:
    python3 scripts/build_guides.py
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
LOOKUP = ROOT / "docs" / "data" / "lookup.json"
OUT = ROOT / "docs" / "builds.html"

UPDATED = "11/12/2026"
PATCH = "https://pathofexile2.com/community/post/683"
PATCH_DB = "https://poe2db.tw/us/Version_1.0.0"


def yt(q: str) -> str:
    # Tìm trên YouTube, sắp theo ngày đăng mới nhất
    return "https://www.youtube.com/results?search_query=" + quote(q) + "&sp=CAI%253D"


# ---------------------------------------------------------------- nội dung
# Mỗi gem/item ghi đúng tên tiếng Anh trong game. "f" = dữ kiện từ patch notes 1.0, "g" = suy luận.
BUILDS = [
    {
        "id": "concoction",
        "review": "Nova Gaming (video tóm tắt patch 08/12) xếp Concoction Pathfinder vào nhóm thắng ngày đầu. Giữ nguyên ★4.",
        "name": "Explosive Concoction Pathfinder",
        "cls": "Ranger → Pathfinder",
        "tag": "Lửa · ném bình · không cầm vũ khí (được cầm Shield)",
        "conf": 4,
        "pitch": "Ném bình thuốc nổ lửa. Skill bắt buộc dùng ở weapon set tay không (không cầm vũ khí), sát thương đến từ gem và mod cộng sát thương vào Attack trên đồ, nên đồ rẻ vẫn mạnh. Bản 1.0 tăng gần gấp đôi sức mạnh của skill này, là ứng viên số 1 để mở league.",
        "pros": ["Không cần vũ khí: sát thương đến từ gem và mod \"Adds # Fire Damage to Attacks\" trên Ring/Gloves/Amulet (1.0 nhân tới 408%)", "Dọn map nhanh nhờ các bình nhỏ tự bay sang quái đang cháy (Ignite)", "Đồ cần thiết rẻ, hợp SSF và người mới"],
        "cons": ["Tốn charge Mana Flask: phải lo nguồn hồi charge", "Thủ thấp lúc đầu (Evasion), dễ chết khi bị dồn", "Skill chỉ có sau lần ascend đầu: lúc leveling phải dùng skill khác", "Concoction cần một weapon set không cầm vũ khí (tay trái vẫn cầm Shield được): không dùng được khi cầm Bow, và Quiver/Widowhail không có tác dụng"],
        "facts": [
            "Explosive Concoction: hiệu quả sát thương cộng thêm tăng từ 70–185% lên <b>100–408%</b>; sát thương lửa gốc lv20 từ 384–576 lên <b>461–691</b>.",
            "Bình nhỏ: 50–145% lên <b>80–327%</b>; bán kính nổ 1.8m → <b>2m</b> (bình nhỏ 1.2 → 1.4m).",
            "Sustainable Practices: giảm sát thương nguyên tố từ 50% → <b>60%</b> Evasion. Running Assault: giảm phạt tốc chạy khi dùng skill 30% → <b>40%</b>.",
            "Glowswarm (Ring) hồi charge Mana Flask 0.17–0.25 → <b>0.3–0.5/giây</b>; thêm 35 node Flask mới ở vùng Ranger/Huntress trên cây passive.",
        ],
        "chart": ["img/concoction-0.5-vs-1.0.png", "Sát thương gốc lv20 tăng khoảng 20% (480 → 576). Phần cộng thêm từ đồ tăng mạnh nhất: mỗi 100 \"Adds # to Attacks\" ở lv20 thành 408 thay vì 185, gấp khoảng 2,2 lần. Số ở lv1 và lv20 lấy từ patch notes, các level giữa là nội suy."],
        "level": [
            ["Act 1 (lv 1–12)", "Lightning Arrow + Lightning Rod là combo dọn quái dễ nhất cho Ranger. Lấy Flame Wall sớm: bắn tên xuyên tường lửa để có thêm sát thương lửa và bắt đầu đốt quái.", ["Lightning Arrow", "Lightning Rod", "Flame Wall"]],
            ["Act 2 → ascend lần 1", "Xong Trial of the Sekhemas (ascend lần 1) thì lấy Brew Concoction. Để trống weapon set II (tay không) và gắn Explosive Concoction vào set đó; set I vẫn cầm Bow nếu muốn dùng Lightning Arrow. Khi Concoction đủ mạnh thì bỏ hẳn Bow.", ["Explosive Concoction"]],
            ["Act 3 → Act 6", "Bình nổ tự gây Ignite mạnh (gem có sẵn 100% more Flammability Magnitude), bình nhỏ bay vào quái đang cháy. Thêm curse Elemental Weakness cho boss. Dùng Herald of Ash khi có Spirit. Nhắm 1–2 Glowswarm (Ring) nếu thiếu charge Mana Flask.", ["Elemental Weakness", "Herald of Ash", "Glowswarm"]],
            ["Endgame", "Không cầm vũ khí, tay trái cầm Shield/Buckler để có Block và mod thủ. Gom mod cộng sát thương lửa/vật lý vào Attack trên Ring, Gloves, Amulet (1.0 nhân tới 408%), tốc đánh và charge Mana Flask. Thêm Wind Dancer/Ghost Dance để thủ. Ưu tiên giữ đủ charge Mana Flask trước khi nghĩ đến sát thương.", ["Glowswarm", "Wind Dancer"]],
        ],
        "gems": [
            ["Skill chính", "Explosive Concoction", ["Fire Penetration", "Magnified Area", "Elemental Focus", "Fire Exposure", "Rapid Attacks"], "Fire Penetration và Fire Exposure tăng sát thương lên boss; Magnified Area cho dọn map; Rapid Attacks tăng tốc ném."],
            ["Curse", "Elemental Weakness", ["Heightened Curse"], "Giảm kháng nguyên tố của quái, dùng cho boss."],
            ["Aura/Buff (Spirit)", "Herald of Ash", [], "Quái chết lan lửa sang quái khác, giúp dọn map."],
            ["Thủ", "Wind Dancer", [], "Giảm sát thương khi không bị đánh trúng một thời gian."],
            ["Thủ", "Ghost Dance", [], "Hồi Energy Shield khi né được đòn (nhờ Evasion)."],
        ],
        "asc": [
            ["Brew Concoction", "Mở bộ skill Concoction (ascend 1).", False],
            ["Sustainable Practices", "Giảm sát thương nguyên tố theo Evasion, 1.0 tăng lên 60%.", False],
            ["Running Assault", "Chạy nhanh hơn khi đánh, 1.0 tăng lên 40%.", False],
            ["Connected Chemistry hoặc Traveller's Wisdom", "Chọn node hồi charge Flask nếu vẫn thiếu, không thì lấy Traveller's Wisdom.", True],
        ],
        "items": [
            ["Sunsplinter", "Shield (Buckler)", "Evasion cao + tới +3 level Fire Skills. Explosive Concoction có tag Fire nên nhiều khả năng được cộng level (kiểm lại trong game). Hợp Pathfinder (Dex/Evasion).", True],
            ["Chernobog's Pillar", "Shield", "Gain 1% of Damage as Extra Fire per 1% Block chance: 30–40% Block là thêm 30–40% Fire. Cần Strength, kèm kháng Fire/Chaos.", True],
            ["Glowswarm", "Ring", "1.0: Mana Flask tự hồi 0.3–0.5 charge/giây. Giải bài toán thiếu charge.", False],
            ["Ultimate Mana Flask", "Mana Flask · Base", "Chọn Mana Flask có mod hồi charge (charges per second / gained). Concoction tốn 5 charge mỗi lần.", False],
            ["Dualstring Bow", "Bow · Base", "Chỉ dùng lúc leveling (Lightning Arrow) ở weapon set I. Concoction KHÔNG dùng được khi cầm Bow: phải chuyển sang set tay không.", False],
        ],
        "stats": "Adds # Fire/Physical Damage to Attacks (Ring, Gloves, Amulet), % sát thương lửa, tốc đánh, kháng nguyên tố 75%, Life, Evasion, charge Mana Flask.",
        "refs": [
            ["Patch notes 1.0 (bản đọc được trên poe2db)", PATCH_DB],
            ["Diễn đàn PoE: Concoction cần weapon set tay không (từ bản 0.2)", "https://www.pathofexile.com/forum/view-thread/3740705"],
            ["Maxroll: Poisonous Concoction Pathfinder (bản cũ: phần Widowhail/Quiver đã lỗi thời)", "https://maxroll.gg/poe2/build-guides/poisonous-concoction-pathfinder-build-guide"],
            ["Video: NuFrontier – Poison Explosive Concoction Pathfinder lv 1–65 (bản cũ, tham khảo leveling)", "https://www.youtube.com/watch?v=GfYUo63F4AQ"],
            ["Tìm video mới nhất trên YouTube", yt("poe2 1.0 explosive concoction pathfinder")],
        ],
    },
    {
        "id": "totem",
        "review": "Hạ ★3 → ★2. Totem ở 1.0 bắt bạn tự trả mana và dùng chung cooldown, nên Nova Gaming và CrimsonCasts (09/12) đều chọn Shield Wall (Smith of Kitava) làm Warrior mở league, hạng S. Muốn chơi Warrior an toàn thì ưu tiên Shield Wall; mình sẽ viết hướng dẫn chi tiết khi có guide 1.0 thật.",
        "name": "Totem Warbringer",
        "cls": "Warrior → Warbringer",
        "tag": "Cận chiến · totem đánh thay · rất trâu",
        "conf": 2,
        "pitch": "Cắm totem đập đất thay mình, đứng sau tường totem để chịu đòn. Lối chơi chậm nhưng an toàn, hợp người thích build trâu, ít chết.",
        "pros": ["Rất trâu: totem gánh 30% sát thương thay bạn (1.0)", "Đánh boss tốt, chỉ cần cắm totem rồi né", "Thêm 37 node totem mới trên cây passive (vùng Warrior/Druid)"],
        "cons": ["1.0: mỗi lần totem dùng skill, BẠN phải trả mana → phải lo mana", "Totem dùng chung cooldown với bạn (1.0)", "Dọn map chậm hơn các build tầm xa"],
        "facts": [
            "Wooden Wall: lấy <b>30%</b> sát thương đòn đánh từ máu totem gần nhất (trước 20%).",
            "Ancestral Warrior Totem: thêm <b>6% tốc đánh cho mỗi totem đang hoạt động</b> (thay cho 50% máu totem).",
            "Ancestral Spirit Turtle cho 1 Endurance Charge mỗi 6 giây; Ancestral Jadecaster làm quái bị Pin nhận thêm 20% sát thương vật lý.",
            "Turtle Charm: còn nhận 15% sát thương từ đòn bị Block (trước 20%); node nhỏ Block tăng 6% → 8%.",
            "Bất lợi: chi phí skill của totem nay do người chơi trả mỗi lần, và totem dùng chung cooldown với skill của bạn.",
        ],
        "level": [
            ["Act 1 (lv 1–12)", "Rolling Slam và Boneshatter để đánh. Có gem cấp 3 thì lấy ngay Shockwave Totem: cắm totem trước pack quái rồi đánh cùng.", ["Rolling Slam", "Boneshatter", "Shockwave Totem"]],
            ["Act 2–3", "Lấy Mace Strike thay Rolling Slam, giữ Shockwave Totem làm skill chính, ưu tiên nâng cấp gem này trước. Dùng Lesser Jeweller's Orb ở Act 3 để có 4 link.", ["Mace Strike", "Sunder"]],
            ["Act 4 → hết campaign", "Có gem cấp 13 thì lấy Ancestral Warrior Totem (gắn Sunder hoặc Boneshatter vào) và Hammer of the Gods cho boss. Ascend lần 2 lấy Wooden Wall sớm cho an toàn.", ["Ancestral Warrior Totem", "Hammer of the Gods"]],
            ["Endgame", "Chạy 2–3 totem cùng lúc, dùng Hammer of the Gods cho boss. Gom mana regen/mana leech vì chi phí totem nay trừ vào mana của bạn.", ["Shockwave Totem"]],
        ],
        "gems": [
            ["Skill chính", "Shockwave Totem", ["Brutality", "Magnified Area", "Prolonged Duration", "Overabundance", "Efficiency"], "Overabundance cho thêm totem; Efficiency giảm chi phí skill (rất quan trọng ở 1.0 vì bạn trả mana thay totem)."],
            ["Totem phụ", "Ancestral Warrior Totem", ["Sunder", "Fist of War", "Concentrated Area"], "Gắn Sunder (skill Mace) vào totem; mỗi totem đang chạy lại tăng tốc đánh (1.0)."],
            ["Boss", "Hammer of the Gods", ["Concentrated Area", "Fist of War"], "Tích Glory bằng Heavy Stun rồi gọi búa trời, sát thương rất lớn."],
            ["Buff", "Herald of Ash", [], "Dọn quái lúc leveling; endgame có thể đổi ra buff thủ."],
        ],
        "asc": [
            ["Anvil's Weight", "Tăng sát thương slam/totem (thứ tự theo guide 0.5).", True],
            ["Wooden Wall", "1.0: 30% sát thương đổ sang totem. Nên lấy sớm nếu hay chết.", False],
            ["Imploding Impacts", "Tăng dọn map cho slam.", True],
            ["Answered Call", "Gọi Ancestral Spirits, 1.0 thêm hiệu ứng mới.", False],
        ],
        "items": [
            ["Idol of Uldurn", "Amulet", "Máu, hồi máu và Dexterity: món leveling/endgame rẻ được guide totem dùng.", False],
            ["Totemic Greatclub", "Two Hand Mace · Base", "Totem đánh theo sát thương vũ khí: chọn Mace item level cao, nhiều sát thương vật lý.", True],
            ["Totemic Greaves", "Boots · Base", "Boots Armour; ưu tiên tốc chạy và kháng.", True],
            ["Oaksworn", "Shield", "Nếu chơi One Hand Mace + Shield để Block (1.0 tăng node Block).", True],
        ],
        "stats": "Sát thương vật lý vũ khí, +level gem melee, mana regen, máu, Armour, kháng 75%.",
        "refs": [
            ["Patch notes 1.0 (bản đọc được trên poe2db)", PATCH_DB],
            ["Maxroll: Shockwave Totem Warbringer leveling (bản 0.5)", "https://maxroll.gg/poe2/build-guides/shockwave-totem-warbringer-leveling-guide"],
            ["Mobalytics: 1.0 Totem Warrior (p4wnyhof, cập nhật 24/11/2026, đang dở)", "https://mobalytics.gg/poe-2/profile/p4wnyhof/builds/1-0-totem-warrior"],
            ["Tìm video mới nhất trên YouTube", yt("poe2 1.0 warbringer totem")],
        ],
    },
    {
        "id": "infernalist",
        "review": "Nova Gaming xếp Infernalist vào nhóm thắng ngày đầu. Witch còn một lựa chọn chắc tay hơn: Lich dùng Essence Drain + Contagion (hạng A, nên mở league ngay). Giữ ★3 vì số liệu node mới chưa đủ.",
        "name": "Minion Infernalist",
        "cls": "Witch → Infernalist",
        "tag": "Triệu hồi · chó lửa + Demon Magus · ít bấm",
        "conf": 3,
        "pitch": "Infernalist được làm lại ở 1.0: thêm 2 chó lửa (tổng 3) và quỷ Demon Magus. Bạn đứng sau, để quân đánh. Hợp người chơi thư thả, ít bấm nút.",
        "pros": ["Rework lớn: Loyal Pack (+2 Infernal Hound), Vassal of K'Tash (Demon Magus)", "Chơi an toàn, đứng xa", "Đồ rẻ lúc đầu: cần +level gem minion là chính"],
        "cons": ["Node mới chưa có số liệu đầy đủ: rủi ro nhất trong 5 build", "Bỏ Bringer of Flame, Grinning Immolation, Seething Body (lối Demon Form cũ yếu đi)", "Minion yếu khi chưa có đồ +level"],
        "facts": [
            "Thêm node <b>Loyal Pack</b>: triệu hồi thêm 2 Infernal Hound. Chó không còn tính là Companion, có Command Skill lao vào quái rồi nổ.",
            "Thêm node <b>Vassal of K'Tash</b>: cho skill Summon Demon Magus.",
            "<b>Infernal Covenant</b>: chọn 1 trong 3 (Beidat / Ghorr / K'Tash). Pyromantic Pact được làm lại (cho 5% sát thương thành lửa thêm).",
            "Beidat's Gaze/Hand/Will giờ giữ 33% máu (trước 25%). Altered Flesh: 15% sát thương vật lý nhận vào thành lửa.",
            "Skeletal Arsonist: +20% Ignite Magnitude; Skeletal Sniper: 25% xuyên; chất lượng gem minion áp dụng cho cả skill Command.",
        ],
        "level": [
            ["Act 1 (lv 1–12)", "Unearth để có xương, Skeletal Sniper rồi 2 Skeletal Arsonist. Contagion + Essence Drain tự đánh khi quân còn yếu.", ["Unearth", "Skeletal Sniper", "Skeletal Arsonist", "Contagion"]],
            ["Act 2 → ascend 1", "Lấy curse Elemental Weakness. Xong Trial of the Sekhemas lấy chó lửa (Loyal Hellhound). Bỏ Essence Drain.", ["Elemental Weakness", "Summon Infernal Hound"]],
            ["Act 3 → hết campaign", "Raging Spirits + Skeletal Cleric để hồi máu cho quân. Ascend 2 lấy Loyal Pack (+2 chó). Nâng cấp support cho Arsonist.", ["Raging Spirits"]],
            ["Endgame", "Lấy Vassal of K'Tash để có Demon Magus, chọn Covenant of K'Tash (tăng sát thương minion). Tìm đồ +level minion gem.", []],
        ],
        "gems": [
            ["Quân chính", "Skeletal Arsonist", ["Fire Penetration", "Heft", "Elemental Focus", "Feeding Frenzy"], "Arsonist ném bom lửa, 1.0 tăng Ignite."],
            ["Chó lửa", "Summon Infernal Hound", ["Fire Exposure"], "Fire Exposure trên chó làm quái nhận thêm sát thương lửa."],
            ["Quân phụ", "Skeletal Sniper", ["Rapid Attacks"], "1.0 cho 25% xuyên mục tiêu."],
            ["Quân phụ", "Raging Spirits", ["Feeding Frenzy"], "Hồn lửa tự lao vào quái."],
            ["Curse", "Elemental Weakness", ["Heightened Curse"], "Giảm kháng lửa của quái cho cả đội quân."],
            ["Thủ", "Grim Feast", ["Clarity"], "Aura thủ khi đủ Spirit."],
        ],
        "asc": [
            ["Loyal Hellhound", "Chó lửa đầu tiên (ascend 1).", False],
            ["Loyal Pack", "Node mới: thêm 2 chó (ascend 2).", False],
            ["Vassal of K'Tash", "Node mới: Demon Magus.", False],
            ["Infernal Covenant (chọn K'Tash)", "Covenant of K'Tash hợp minion nhất (theo tóm tắt hiện có, chưa đủ số).", True],
        ],
        "items": [
            ["Enfolding Dawn", "Body Armour", "+100 Spirit: nuôi thêm quân và aura.", False],
            ["Oaksworn", "Shield", "Shield thủ rẻ, kháng chaos. Guide minion hay dùng Shield thay Wand.", False],
            ["Midnight Braid", "Belt", "Recoup 50% sát thương thành mana: giải bài toán thiếu mana.", False],
            ["Rattling Sceptre", "Sceptre · Base", "Sceptre có mod minion và Spirit; chọn item level cao.", True],
        ],
        "stats": "+level gem minion, Spirit, sát thương minion, máu, Energy Shield/Armour, kháng 75%.",
        "refs": [
            ["Patch notes 1.0 (bản đọc được trên poe2db)", PATCH_DB],
            ["Video: Mynriath – Infernalist Commander Build, 1.0 League Starter (03/12/2026)", "https://www.youtube.com/watch?v=Hw9Xes6LOzU"],
            ["Video: Mynriath – Best Minion Starter for PoE 2 1.0? (29/11/2026)", "https://www.youtube.com/watch?v=eaGBDLpA7CQ"],
            ["Maxroll: Minion Army Infernalist leveling (bản 0.5)", "https://maxroll.gg/poe2/build-guides/minion-army-infernalist-leveling-guide"],
            ["Tìm video mới nhất trên YouTube", yt("poe2 1.0 infernalist minion")],
        ],
    },
    {
        "id": "poison",
        "review": "11/12 (league mở): rà lại theo patch notes 1.0 và guide 1.0 đầu tiên. Sửa 3 lỗi của bản cũ: mây KHÔNG còn nổ khi chạm quái đang Ignite; ascendancy Contagious Contamination không còn; mây chỉ gây đúng 1 Necrotic Poison nên Escalating Poison vô dụng trên Gas Arrow. Lõi build giờ là Gas Arrow + Toxic Growth. Giữ ★4.",
        "name": "Gas Arrow Poison (Pathfinder)",
        "cls": "Ranger → Pathfinder",
        "tag": "Bow · mây độc + bọc độc Toxic Growth · sát thương theo thời gian",
        "conf": 4,
        "pitch": "Bắn Gas Arrow tạo một đám mây độc dưới chân quái, rồi bắn Toxic Growth (một cơn mưa bọc độc) vào trong mây. Bọc độc bị nhiễm độc sẽ nổ gần như ngay lập tức và mạnh hơn, mỗi vụ nổ lại gây thêm lớp Poison. Pathfinder nhân đôi số lớp Poison trên một mục tiêu, nên boss bị độc chồng rất nhanh. Cách chơi: đặt mây, xả bọc, rồi né đòn.",
        "how": [
            "<b>Nguồn 1: mây của Gas Arrow.</b> Đứng trong mây, quái luôn bị đúng <b>1 Necrotic Poison</b> (lv20: 779% sát thương attack). Lớp độc này nằm ngoài giới hạn số lớp độc, nhưng nhiều đám mây chồng nhau vẫn chỉ tính 1, nên bắn 1–2 mây là đủ.",
            "<b>Nguồn 2: Toxic Growth bắn vào mây.</b> Bọc độc bình thường 15 giây mới nổ; bị mây làm nhiễm độc thì nổ ngay và mạnh nhất. 1.0: tối đa <b>12 bọc</b> (trước 5), mana chỉ 16–64. Mỗi vụ nổ gây Poison thường: đây là phần chồng lớp độc chính.",
            "<b>Pathfinder – Overwhelming Toxicity:</b> gấp đôi số lớp Poison một quái có thể chịu cùng lúc, đổi lại độc ngắn đi 50% (4s → 2s). Vì vậy cần bắn liên tục, không bắn một lần rồi đứng chờ.",
            "<b>Vụ nổ lửa của mây</b> (307–876%) giờ chỉ xảy ra khi trúng skill Detonator (với Bow là Detonating Arrow). 1.0 bỏ cách nổ bằng quái đang Ignite, nên không cần Flame Wall như guide cũ. Vụ nổ là phần thưởng thêm, không bắt buộc.",
            "<b>Sát thương độc tính từ sát thương hit</b>: lấy % sát thương vật lý và chaos trên Bow. Sát thương nguyên tố không tạo độc, trừ khi đeo Plaguefinger.",
            "<b>Dọn map:</b> Poisonburst Arrow (nổ độc theo vùng) + Herald of Plague (quái chết lan hết độc sang quái bên cạnh). Gặp rare: 1 Gas Arrow + vài phát Toxic Growth.",
            "<b>Đánh boss:</b> Vine Arrow (dây leo 12s) → Despair → 1 Gas Arrow dưới boss → xả Toxic Growth liên tục vào mây, vừa bắn vừa chạy né (Running Assault giảm phạt tốc chạy khi bắn).",
        ],
        "pros": ["Gas Arrow 1.0 mạnh gấp 2–3 lần (mây 115–218% → 273–779%)", "Toxic Growth tối đa 12 bọc (trước 5) và rẻ mana hơn: boss tan nhanh", "Đồ rẻ: Snakebite, Bow vật lý thường, hợp người mới và SSF", "Chạy nhanh và miễn Slow (Relentless Pursuit), hợp Ritual, Breach, Expedition"],
        "cons": ["Rất tốn mana: Gas Arrow lv20 tốn 62 mana, cần Mana Flask tốt và hồi mana khi giết quái", "Độc chỉ 2 giây sau Overwhelming Toxicity: phải bắn liên tục", "1.0 bỏ node % gây độc trên cây passive và các gem Poison I–III: dựa vào skill chaos có sẵn độc", "Nhiều nút bấm khi đánh boss (Vine Arrow, Despair, Gas Arrow, Toxic Growth)"],
        "facts": [
            "Gas Arrow: mây độc <b>273–779%</b> (trước 115–218%), vụ nổ <b>307–876%</b> (trước 147–281%). Mây luôn gây 1 <b>Necrotic Poison</b>, không tính vào giới hạn lớp độc; nhiều mây không chồng thêm.",
            "Mây độc <b>không còn nổ khi chạm quái đang Ignite</b>: chỉ nổ khi trúng skill Detonator.",
            "Toxic Growth: bắn 4 bọc (trước 5) nhưng tối đa <b>12 bọc</b> (trước 5); mana <b>16–64</b> (trước 24–98).",
            "Poison: thời gian gốc <b>4 giây</b> (trước 2). Bỏ các nguồn gây độc trên cây passive và gem Poison I–III.",
            "Pathfinder: Running Assault giảm phạt tốc chạy khi dùng skill <b>40%</b> (trước 30%); Sustainable Practices <b>60%</b> Evasion thành giảm sát thương nguyên tố (trước 50%).",
            "Vine Arrow: dây leo tồn tại <b>12 giây</b> (trước 8). Icefang Orbit (Ring): <b>+25–35% Magnitude</b> độc. Detonating Arrow: mana gốc giảm 20%.",
        ],
        "level": [
            ["Act 1 (lv 1–12)", "Lightning Rod + Lightning Arrow để dọn quái, đây là cách lên level dễ nhất cho Ranger. Lấy Toxic Growth khi có gem cấp 5 để làm quen.", ["Lightning Arrow", "Lightning Rod", "Toxic Growth"]],
            ["Act 2 (khoảng lv 22)", "Có Uncut Skill Gem cấp 7 thì cắt ra Gas Arrow. Từ đây đánh boss bằng Gas Arrow + Toxic Growth. Spirit đầu tiên cho Wind Dancer hoặc Herald of Plague.", ["Gas Arrow", "Despair", "Wind Dancer"]],
            ["Ascend lần 1", "Xong Trial of the Sekhemas thì lấy Overwhelming Toxicity, reset passive sang cây độc và bỏ hẳn Lightning. Thêm Poisonburst Arrow để dọn map.", ["Poisonburst Arrow", "Herald of Plague"]],
            ["Act 3 → hết campaign", "Ascend 2: Relentless Pursuit + Running Assault. Thêm Vine Arrow cho boss. Ưu tiên kháng, máu, và Bow nhiều sát thương vật lý.", ["Vine Arrow"]],
            ["Endgame", "Bow vật lý cao (Dualstring Bow bắn thêm 1 tên, Tribal Bow cho quái chịu thêm 1 lớp độc). Snakebite (+1 lớp độc), Magnitude độc trên jewel/Ring. Thủ bằng Evasion + Energy Shield với Ghost Dance. Muốn tối ưu hơn thì thử Detonating Arrow để kích nổ mây.", ["Snakebite", "Ghost Dance"]],
        ],
        "gems": [
            ["Đặt mây (boss/rare)", "Gas Arrow", ["Deadly Poison", "Persistent Ground", "Magnified Area", "Efficiency"], "Mây chỉ gây 1 lớp độc nên tăng độ mạnh (Deadly Poison), thời gian và độ rộng mây, giảm mana. Không dùng Escalating Poison ở đây."],
            ["Sát thương chính", "Toxic Growth", ["Concentrated Area", "Deadly Poison", "Escalating Poison", "Swift Affliction"], "Bắn vào trong mây. Escalating Poison thêm lớp độc mỗi hit; Swift Affliction cho độc gây sát thương nhanh hơn."],
            ["Dọn map", "Poisonburst Arrow", ["Fork", "Bursting Plague", "Escalating Poison"], "Bursting Plague: quái nhiễm độc nổ khi chết, kéo theo cả đàn."],
            ["Boss", "Vine Arrow", ["Deadly Poison"], "Dây leo 12 giây, thêm sát thương và hồi máu/mana khi đứng gần."],
            ["Curse", "Despair", [], "Giảm kháng chaos của boss. 1.0: vùng rộng hơn 20%."],
            ["Spirit", "Herald of Plague", [], "Quái nhiễm độc chết thì lan toàn bộ độc sang quái xung quanh."],
            ["Thủ (Spirit)", "Wind Dancer", [], "Giảm sát thương nhận khi chưa bị đánh trúng một lúc."],
            ["Thủ (Spirit)", "Ghost Dance", [], "Hồi Energy Shield khi né được đòn."],
        ],
        "asc": [
            ["Overwhelming Toxicity", "Lần 1 (Trial of the Sekhemas): gấp đôi số lớp Poison trên mục tiêu, độc ngắn đi 50%. Node quan trọng nhất của build.", False],
            ["Relentless Pursuit", "Lần 2: tốc chạy không bị Slow ảnh hưởng.", False],
            ["Running Assault", "Lần 2–3: 1.0 giảm 40% phạt tốc chạy khi vừa chạy vừa bắn, không bị Heavy Stun khi Sprint.", False],
            ["Path Seeker (Path of the Sorceress)", "Lần 4: thêm 4 điểm passive và mở lối vào vùng Sorceress (mana, Energy Shield). Có thể thay bằng Sustainable Practices nếu thiếu thủ.", True],
        ],
        "items": [
            ["Dualstring Bow", "Bow · Base", "Bắn thêm 1 mũi tên. Ưu tiên % và flat sát thương vật lý, +level skill projectile, tốc đánh.", False],
            ["Tribal Bow", "Bow · Base", "Quái chịu thêm 1 lớp độc của bạn cùng lúc.", False],
            ["Snakebite", "Gloves", "Unique rẻ: +1 lớp độc trên mục tiêu, 20–30% gây độc, kháng chaos, hồi máu.", False],
            ["Plaguefinger", "Gloves", "Mọi sát thương hit (cả nguyên tố) đều tính vào độc. Dùng khi Bow có nhiều sát thương nguyên tố.", False],
            ["Icefang Orbit", "Ring", "1.0: +25–35% Magnitude độc, cộng sát thương vật lý.", False],
            ["Toxic Quiver", "Quiver · Base", "Quiver có sẵn % gây độc.", True],
        ],
        "stats": "Bow: sát thương vật lý (flat và %), +level skill projectile, tốc đánh. Đồ khác: Magnitude độc, mana regen/mana khi giết quái, kháng 75%, kháng chaos, máu, Evasion + Energy Shield.",
        "refs": [
            ["Patch notes 1.0 (bản đọc được trên poe2db)", PATCH_DB],
            ["ConquestCapped: Gas Arrow Pathfinder 1.0 (cập nhật 11/12/2026)", "https://conquestcapped.com/guides/path-of-exile-2/gas-arrow-pathfinder-build/"],
            ["Guides Factory: Poison Pathfinder 1.0 (từ build của DeathKing)", "https://guides-factory.com/guides/poe2-pathfinder-poison-build"],
            ["Maxroll: Poison Gas Arrow Pathfinder (bản cũ, phần nổ bằng Ignite đã lỗi thời)", "https://maxroll.gg/poe2/build-guides/poison-gas-arrow-pathfinder-build-guide"],
            ["Maxroll: Gas Arrow Pathfinder leveling (bản cũ)", "https://maxroll.gg/poe2/build-guides/gas-arrow-pathfinder-leveling-guide"],
            ["Tìm video mới nhất trên YouTube", yt("poe2 1.0 gas arrow toxic growth pathfinder")],
        ],
    },
    {
        "id": "invoker",
        "review": "Đổi skill chính sang Glacial Cascade + Whirling Assault theo Nova Gaming và CrimsonCasts (hạng A, nhưng xếp \"chờ\": nên đợi người chơi thử vài ngày). Nâng ★2 → ★3.",
        "name": "Elemental Invoker (Glacial Cascade / Whirling Assault)",
        "cls": "Monk → Invoker",
        "tag": "Quarterstaff · băng/sét · nhanh",
        "conf": 3,
        "pitch": "Monk đánh băng/sét bằng Quarterstaff. Invoker được tăng 50% các bonus nguyên tố, nhưng 1.0 bỏ gần hết crit trên cây passive nên phải chơi theo hướng freeze/shock thay vì crit.",
        "pros": ["I am the Blizzard / I am the Thunder: 10% → 15% sát thương thành băng/sét thêm", "Unbound Avatar: 40% → 50% more sát thương nguyên tố", "Lối chơi nhanh, vui tay"],
        "cons": ["Crit gần như bị bỏ khỏi cây passive: build crit cũ yếu đi rõ", "...and Protect me from Harm giảm Evasion ít hơn (35% → 25%) nhưng thủ vẫn mỏng", "Cận chiến: cần tay tốt hơn 4 build kia"],
        "facts": [
            "I am the Blizzard... và I am the Thunder...: mỗi node 15% sát thương thành băng/sét thêm (trước 10%).",
            "Unbound Avatar: 50% more sát thương nguyên tố khi Unbound (trước 40%), không còn tăng chance gây ailment.",
            "Elemental Expression (từ ...and Scatter Them to the Winds) nay là attack.",
            "Falling Thunder: +20% Magnitude Shock. Charged Staff: 10% không mất charge (trước 20%). Tempest Bell: chuông vỡ sau 5 đòn (trước 10).",
            "Bất lợi: gần như toàn bộ % crit chance bị bỏ khỏi cây passive.",
        ],
        "level": [
            ["Act 1 (lv 1–12)", "Glacial Cascade ngay từ đầu (gem cấp 1, 1.0 thêm 20% more Area) để dọn quái, Falling Thunder cho boss. Lấy Herald of Thunder hoặc Herald of Ice khi có Spirit.", ["Glacial Cascade", "Falling Thunder"]],
            ["Act 2–3", "Giữ Glacial Cascade làm skill chính. Ascend 1 lấy I am the Blizzard (băng). Thêm Herald of Ice khi có Spirit.", ["Glacial Cascade", "Herald of Ice"]],
            ["Act 4 → hết campaign", "Có gem cấp 11 thì lấy Whirling Assault: vừa xoay vừa lướt qua quái, dùng để di chuyển và đánh pack. Thêm Charged Staff cho boss. Ascend 2 lấy Unbound Avatar (node ...and I Shall Rage).", ["Whirling Assault", "Charged Staff"]],
            ["Endgame", "Đủ Spirit thì chạy Herald of Ice + Herald of Thunder. Gom Evasion + Energy Shield và Ghost Dance để sống.", ["Ghost Dance"]],
        ],
        "gems": [
            ["Skill chính", "Glacial Cascade", ["Cold Penetration", "Ice Bite", "Elemental Focus", "Magnified Area", "Rapid Attacks"], "Dọn map theo đường thẳng; đòn cuối gây thêm sát thương lên quái bị Freeze."],
            ["Di chuyển + pack", "Whirling Assault", ["Cold Penetration", "Momentum"], "Lướt xoay qua quái. 1.0: thời gian mỗi đòn 1s → 1.5s."],
            ["Boss", "Falling Thunder", ["Lightning Penetration"], "Tiêu Power Charge bắn đạn sét, 1.0 tăng Shock."],
                        ["Buff (Spirit)", "Herald of Ice", [], "Quái bị đóng băng chết thì nổ lan."],
            ["Buff (Spirit)", "Herald of Thunder", [], "Đánh trúng quái bị Shock gọi sét."],
                    ],
        "asc": [
            ["I am the Blizzard... (hoặc I am the Thunder...)", "15% sát thương thành băng/sét thêm (ascend 1).", False],
            ["...and I Shall Rage", "Mở Unbound Avatar, 1.0 tăng lên 50% more.", False],
            ["...and Protect me from Harm", "Thủ, giờ chỉ trừ 25% Evasion.", False],
            ["Sunder my Enemies...", "Phá kháng/đỡ cho boss.", True],
        ],
        "items": [
            ["Polcirkeln", "Ring", "Tăng sát thương băng + mana, hợp Herald of Ice (bản băng).", True],
            ["Crackling Quarterstaff", "Quarterstaff · Base", "Quarterstaff có sẵn sát thương sét; chọn Quarterstaff nhiều sát thương nguyên tố + tốc đánh.", True],
            ["Waxed Jacket", "Body Armour · Base", "Evasion + Energy Shield, nuôi Ghost Dance.", True],
        ],
        "stats": "Sát thương nguyên tố Quarterstaff, tốc đánh, +level skill melee, Evasion + Energy Shield, kháng 75%, Spirit.",
        "refs": [
            ["Patch notes 1.0 (bản đọc được trên poe2db)", PATCH_DB],
            ["Maxroll: Ice Strike Invoker (bản cũ, lối crit nay yếu đi)", "https://maxroll.gg/poe2/build-guides/ice-strike-invoker-build-guide"],
            ["Maxroll: Tempest Flurry Invoker (bản cũ)", "https://maxroll.gg/poe2/build-guides/tempest-flurry-invoker"],
            ["Tìm video mới nhất trên YouTube", yt("poe2 1.0 invoker")],
        ],
    },
]

GENERAL = [
    "Đây là <b>dự đoán trước khi league mở</b> (11/12/2026). Chưa ai chơi thử bản 1.0, nên số liệu thật có thể khác. Phần đánh dấu <span class=\"tg f\">Patch 1.0</span> lấy từ patch notes chính thức; phần <span class=\"tg g\">Suy luận</span> là đề xuất dựa trên guide bản 0.5 + thay đổi 1.0.",
    "1.0 thêm Act 5–6, nên thời điểm làm Trial (ascend) có thể lệch so với bản 0.5. Ghi \"Act X\" ở dưới chỉ là mốc tương đối.",
    "Support gem nay có cấp (I, II, III). Tên dưới đây ghi không kèm số: lấy bản cao nhất bạn có.",
    "Thay đổi chung cần nhớ: bỏ gần hết % crit chance trên cây passive; totem bắt người chơi trả chi phí; poison gốc 4 giây; 6 ô charm.",
    "<b>Rà soát 10/12:</b> đối chiếu với tier list của CrimsonCasts và video Nova Gaming (09/12), tổng hợp tại <a href=\"https://poe2.evergamer.com/best-1-0-starter-build-for-each-class-as-of-dec-9-2026\" target=\"_blank\" rel=\"noopener\">evergamer</a>. Hạ Totem Warbringer, đổi skill Invoker; 3 build còn lại giữ nguyên. Class mới (Knight Squire, Infiltrator Freezing Trap) nên chờ vài ngày sau khi mở league.",
    "<b>PoB:</b> chưa có file PoB cho 1.0 (Path of Building cập nhật sau khi league mở). Bấm vào các guide Maxroll ở cuối mỗi build để mở planner/PoB bản 0.5 làm khung, rồi chỉnh theo thay đổi ở đây.",
]


# ---------------------------------------------------------------- ảnh
def load_lookup() -> dict:
    try:
        items = json.loads(LOOKUP.read_text(encoding="utf-8"))["items"]
    except Exception:
        return {}
    idx = {}
    for it in items:
        if it.get("k") != "mod":
            idx.setdefault(it["n"].lower(), it)
    return idx


def wiki_url(name: str) -> str:
    f = (name[:1].upper() + name[1:]).replace(" ", "_") + "_inventory_icon.png"
    h = hashlib.md5(f.encode("utf-8")).hexdigest()
    return f"https://www.poe2wiki.net/images/{h[0]}/{h[:2]}/{quote(f)}"


def find(idx: dict, name: str):
    for n in (name, name + " I", name + " II", name + " III"):
        it = idx.get(n.lower())
        if it:
            return it
    return None


def pics(idx: dict, name: str) -> list[str]:
    it = find(idx, name)
    real = it["n"] if it else name
    out = []
    if it and it.get("ic"):
        out.append(f"https://cdn.poe2db.tw/image/{it['ic']}.webp")
    out.append(wiki_url(real))
    return out


def db_link(name: str) -> str:
    return "https://poe2db.tw/us/" + quote(name.replace(" ", "_").replace("'", "%27"), safe="%_")


e = html.escape


def img(idx, name, cls="ic"):
    p = pics(idx, name)
    return (f'<img class="{cls}" src="{e(p[0])}" data-alt="{e(" ".join(p[1:]))}" alt="" loading="lazy" '
            f'referrerpolicy="no-referrer" onerror="nx(this)">')


def chip(idx, name, sup=False):
    it = find(idx, name)
    tip = ""
    if it:
        lines = (it.get("d") or []) + (it.get("im") or []) + (it.get("st") or [])
        tip = " · ".join(lines[:4])
    return (f'<a class="chip{" sup" if sup else ""}" href="{e(db_link(it["n"] if it else name))}" target="_blank" rel="noopener" title="{e(tip)}">'
            f'{img(idx, name)}<span>{e(name)}</span></a>')


def chart_html(b) -> str:
    if not b.get("chart"):
        return ""
    src, cap = b["chart"]
    return (f'<h3>So sánh bản 0.5 và 1.0 theo level gem</h3><figure class="chart"><a href="{e(src)}" target="_blank" rel="noopener"><img src="{e(src)}" '
            f'alt="Biểu đồ sát thương Explosive Concoction bản 0.5 so với 1.0 theo level gem" loading="lazy"></a>'
            f'<figcaption class="meta">{e(cap)} Chạm vào ảnh để xem to.</figcaption></figure>')


def how_html(b) -> str:
    if not b.get("how"):
        return ""
    return '  <h3>Cơ chế &amp; cách chơi</h3>\n  <ul class="facts">' + "".join(f"<li>{x}</li>" for x in b["how"]) + "</ul>"


def render(idx) -> str:
    toc = "".join(f'<a href="#{b["id"]}">{e(b["name"].split(" (")[0])}</a>' for b in BUILDS)
    parts = []
    for b in BUILDS:
        stars = "★" * b["conf"] + "☆" * (5 - b["conf"])
        lv = "".join(
            f'<tr><th>{e(s)}</th><td>{t}<div class="chips">{"".join(chip(idx, g) for g in gs)}</div></td></tr>'
            for s, t, gs in b["level"])
        gems = "".join(
            f'<div class="gem"><div class="gh"><span class="role">{e(r)}</span>{chip(idx, m)}</div>'
            f'<div class="chips">{"".join(chip(idx, s, True) for s in sups) or "<span class=meta>Không cần support</span>"}</div>'
            f'<p class="meta">{e(note)}</p></div>'
            for r, m, sups, note in b["gems"])
        asc = "".join(
            f'<li><b>{e(n)}</b> {"<span class=\"tg g\">Suy luận</span>" if g else ""}<br><span class="meta">{e(d)}</span></li>'
            for n, d, g in b["asc"])
        items = "".join(
            f'<a class="item" href="{e(db_link(n))}" target="_blank" rel="noopener"><div class="pic">{img(idx, n, "big")}</div>'
            f'<div><b>{e(n)}</b> <span class="meta">{e(s)}</span>{" <span class=\"tg g\">Suy luận</span>" if g else ""}<p>{e(w)}</p></div></a>'
            for n, s, w, g in b["items"])
        refs = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a></li>' for t, u in b["refs"])
        parts.append(f"""
<section class="build" id="{b['id']}">
  <h2>{e(b['name'])}</h2>
  <p class="cls">{e(b['cls'])} · <span class="meta">{e(b['tag'])}</span> · <span class="stars" title="Độ chắc chắn của dự đoán">{stars}</span></p>
  {f'<p class="review">🔄 {e(b["review"])}</p>' if b.get("review") else ""}
  <p>{e(b['pitch'])}</p>
{how_html(b)}
  <div class="two"><div class="card"><h4>👍 Điểm mạnh</h4><ul>{"".join(f"<li>{e(x)}</li>" for x in b['pros'])}</ul></div>
  <div class="card"><h4>👎 Điểm yếu</h4><ul>{"".join(f"<li>{e(x)}</li>" for x in b['cons'])}</ul></div></div>
  <h3>Vì sao mạnh ở 1.0 <span class="tg f">Patch 1.0</span></h3>
  <ul class="facts">{"".join(f"<li>{x}</li>" for x in b['facts'])}</ul>
{chart_html(b)}
  <h3>Lộ trình leveling <span class="tg g">Suy luận</span></h3>
  <table class="lv">{lv}</table>
  <h3>Skill gem &amp; support <span class="tg g">Suy luận</span></h3>
  <div class="gems">{gems}</div>
  <h3>Ascendancy (thứ tự lấy)</h3>
  <ol class="asc">{asc}</ol>
  <h3>Đồ quan trọng</h3>
  <div class="items">{items}</div>
  <p><b>Chỉ số cần trên đồ:</b> {e(b['stats'])}</p>
  <h3>Video, PoB &amp; nguồn</h3>
  <ul class="refs">{refs}</ul>
  <p class="top"><a href="#top">↑ Lên đầu trang</a></p>
</section>""")
    general = "".join(f"<li>{x}</li>" for x in GENERAL)
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#14120f">
<title>Build meta PoE 2 bản 1.0 – hướng dẫn chi tiết</title>
<meta name="description" content="5 build dự đoán mạnh ở Path of Exile 2 bản 1.0: leveling, skill gem, ascendancy, đồ cần thiết.">
<link rel="icon" href="icon.svg">
<style>
:root{{--bg:#f6f3ee;--surface:#fff;--surface2:#efe9df;--text:#1f1b16;--muted:#6b6257;--line:#e2dacd;--accent:#9a6b1f;--accent-soft:#f3e6cc;--f:#1d7a46;--g:#8a5a00}}
@media (prefers-color-scheme: dark){{:root{{--bg:#14120f;--surface:#1d1a16;--surface2:#26221c;--text:#ece6dc;--muted:#a39a8d;--line:#332e26;--accent:#d9b46a;--accent-soft:#3a3020;--f:#5cc98a;--g:#f2cf7a}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--text);font:15px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}}
a{{color:var(--accent)}}
.wrap{{max-width:980px;margin:0 auto;padding:0 16px 48px}}
header{{padding:20px 0 4px}}
h1{{font-size:24px;margin:0 0 4px}}
h2{{font-size:22px;margin:0 0 4px}}
h3{{font-size:17px;margin:22px 0 8px}}
h4{{margin:0 0 6px;font-size:15px}}
.meta{{color:var(--muted);font-size:13px}}
nav.toc{{position:sticky;top:0;z-index:5;background:var(--bg);display:flex;gap:6px;overflow-x:auto;padding:8px 0;border-bottom:1px solid var(--line);scrollbar-width:none}}
nav.toc a{{flex:none;text-decoration:none;color:var(--text);background:var(--surface2);padding:6px 12px;border-radius:999px;font-weight:600;font-size:14px}}
.card{{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 14px}}
.note{{background:var(--accent-soft);border-radius:12px;padding:12px 14px;margin:14px 0}}
.note ul{{margin:0;padding-left:20px}}
.build{{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px;margin:22px 0;scroll-margin-top:56px}}
.cls{{margin:0 0 8px;font-weight:600}}
.stars{{color:var(--accent);letter-spacing:1px}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.two .card{{background:var(--surface2);border:0}}
.two ul,.facts,.refs{{margin:0;padding-left:20px}}
.tg{{display:inline-block;font-size:11px;font-weight:700;padding:1px 7px;border-radius:999px;vertical-align:middle;border:1px solid}}
.tg.f{{color:var(--f);border-color:var(--f)}}
.tg.g{{color:var(--g);border-color:var(--g)}}
table.lv{{width:100%;border-collapse:collapse}}
table.lv th{{text-align:left;vertical-align:top;width:150px;padding:8px 10px 8px 0;font-size:14px;color:var(--accent)}}
table.lv td{{padding:8px 0;border-bottom:1px solid var(--line)}}
.chips{{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}}
.chip{{display:inline-flex;align-items:center;gap:6px;text-decoration:none;color:var(--text);background:var(--surface2);border-radius:999px;padding:3px 10px 3px 4px;font-size:13.5px;font-weight:600}}
.chip.sup{{font-weight:500}}
.chip img.ic{{width:26px;height:26px;object-fit:contain}}
.gems{{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:10px}}
.gem{{background:var(--surface2);border-radius:12px;padding:10px}}
.gem .gh{{display:flex;align-items:center;gap:8px;flex-wrap:wrap}}
.gem .gh .chip{{background:var(--surface);font-size:15px}}
.gem p{{margin:6px 0 0}}
.role{{font-size:12px;font-weight:700;color:var(--muted);text-transform:uppercase}}
.asc{{padding-left:22px}}
.asc li{{margin-bottom:6px}}
.items{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:10px}}
.item{{display:flex;gap:12px;text-decoration:none;color:var(--text);background:var(--surface2);border-radius:12px;padding:10px}}
.item p{{margin:4px 0 0;font-size:14px}}
.item .pic{{flex:none;width:72px;height:96px;display:flex;align-items:center;justify-content:center;background:#0d0b09;border-radius:10px}}
.item img.big{{max-width:68px;max-height:92px;object-fit:contain}}
.chart{{margin:0}}.chart img{{width:100%;height:auto;border-radius:12px;border:1px solid var(--line);background:#fff}}
.review{{background:var(--accent-soft);border-left:4px solid var(--accent);padding:8px 12px;border-radius:8px;font-size:14px}}
.top{{text-align:right;margin:10px 0 0;font-size:14px}}
@media (max-width:600px){{.two{{grid-template-columns:1fr}}table.lv th{{width:92px}}.build{{padding:14px}}}}
</style>
</head>
<body>
<div class="wrap" id="top">
<header>
  <p class="meta"><a href="./">← Về PoE 2 Tracker</a></p>
  <h1>⚔️ 5 build dự đoán meta PoE 2 bản 1.0</h1>
  <p class="meta">Cập nhật {UPDATED} · League mở 11/12/2026 · Nguồn chính: <a href="{PATCH}" target="_blank" rel="noopener">patch notes 1.0</a> (<a href="{PATCH_DB}" target="_blank" rel="noopener">bản đọc nhanh trên poe2db</a>). Bấm vào gem/item để mở trang poe2db.</p>
</header>
<nav class="toc">{toc}</nav>
<div class="note"><b>Đọc trước:</b><ul>{general}</ul></div>
{"".join(parts)}
<p class="meta">Ảnh gem/item lấy từ poe2db và poe2wiki. Gem/skill mới của 1.0 (Demon Magus, Shadow…) chưa có ảnh.</p>
</div>
<script>
function nx(i){{const a=(i.dataset.alt||"").split(" ").filter(Boolean);const n=a.shift();if(!n){{(i.parentElement.classList.contains("pic")?i.parentElement:i).remove();return;}}i.dataset.alt=a.join(" ");i.src=n;}}
</script>
</body>
</html>
"""


def main() -> int:
    idx = load_lookup()
    OUT.write_text(render(idx), encoding="utf-8")
    missing = sorted({n for b in BUILDS for n in
                      [g for _, _, gs in b["level"] for g in gs] + [m for _, m, _, _ in b["gems"]]
                      + [s for _, _, ss, _ in b["gems"] for s in ss] + [i[0] for i in b["items"]]
                      if not find(idx, n)})
    print(f"Đã ghi {OUT.relative_to(ROOT)}; tên không có trong dữ liệu tra cứu: {', '.join(missing) or 'không'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
