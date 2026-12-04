# PoE 2 Tracker

Trang web cá nhân theo dõi Path of Exile 2: giá currency, lời khuyên trade và farm bằng tiếng Việt, video mới, tin tức. Trang tự cập nhật mỗi 3 giờ, miễn phí, không cần Claude hay bất kỳ dịch vụ trả phí nào.

**Mở trang:** https://nqminh043.github.io/poe2-tracker/

Trên điện thoại: mở link, bấm **Chia sẻ → Thêm vào màn hình chính** (iPhone) hoặc **⋮ → Thêm vào màn hình chính** (Android) để dùng như một app.

## Trang có gì

| Tab | Nội dung |
| --- | --- |
| (đầu trang) | Nút chọn league: **mùa hiện tại** (mặc định) hoặc **Standard**. Lời khuyên và bảng giá đổi theo league bạn chọn; trang nhớ lựa chọn của bạn. |
| Lời khuyên | Tỷ giá Divine/Exalted, món nên bán, món nên mua, cơ chế đáng farm, tablet đắt, chi phí craft. Nút sao chép câu hỏi để hỏi AI chat miễn phí. |
| Thị trường | Bảng giá theo nhóm (Currency, Omen, Essence, Catalyst, Rune, Tablet...), % thay đổi 24 giờ và 7 ngày. Bấm một món để xem biểu đồ 7 ngày; nút ⚡ lọc các món đang biến động mạnh. |
| Video | Video PoE 2 mới trong 14 ngày từ các kênh bạn chọn: ô tìm kiếm, từ khoá nổi bật hôm nay hoặc tuần này (bấm để lọc), lọc theo Build / Farm / Craft / Tin tức. |
| Tin tức | Tin chính thức và bài nổi bật trên Reddit. |
| Filter | Tạo loot filter theo giai đoạn chơi (Leveling, Đầu map, Endgame, Farm giàu), nền là filter NeverSink, đồ đắt theo giá hiện tại được làm nổi bật. |
| Craft | Tập craft: chọn đồ gốc và item level, bấm Transmute, Augment, Alchemy, Regal, Exalted, Chaos, Annul, Essence như trong game. Đếm currency đã tiêu theo giá hiện tại, đánh dấu ★ mod đáng tiền theo meta, nút mở trang trade với sẵn đồ vừa craft. Tỉ lệ ra mod là ước lượng. |
| Công cụ | Link công cụ miễn phí và tình trạng từng nguồn dữ liệu. |

Lời khuyên được viết tự động theo quy tắc từ số liệu giá của [poe.ninja](https://poe.ninja/poe2/economy). Đây là gợi ý, không phải lời khuyên chắc chắn đúng.

Đầu tab Lời khuyên có khối **Hôm nay nên biết**: tối đa 5 ý do trang tự chọn từ giá, tin và video (đếm ngược mùa mới lấy từ `next_launch` trong `config/settings.json`), mỗi sáng gửi luôn vào Discord (tắt bằng `"daily": false` trong phần `notify`). Tin và video có 3 ý tóm tắt tự lấy từ phần mô tả, nhãn chủ đề và nhãn độ khó (🟢 Người mới, 🟡 Trung bình, 🔴 Nâng cao) đoán theo tiêu đề; bấm nhãn để lọc. Mục **Tóm tắt từ nhóm Facebook** trong tab Tin tức do Claude viết khi được nhờ (file `docs/data/fb_digest.json`), không tự cập nhật.

## Tự chỉnh (không cần biết code)

Mọi chỉnh sửa làm ngay trên web GitHub: mở file, bấm biểu tượng **cây bút ✏️** ở góc phải, sửa, rồi bấm **Commit changes**. Trang tự chạy lại sau khoảng 2 phút.

### Thêm hoặc bớt kênh YouTube

Sửa file [`config/channels.txt`](config/channels.txt). Mỗi dòng một kênh, viết dạng `@tenkenh` (lấy từ link `youtube.com/@tenkenh`). Muốn bỏ kênh thì xoá dòng hoặc thêm `#` ở đầu dòng.

Mặc định trang chỉ lấy video có chữ "PoE 2", "PoE2" hoặc "Path of Exile 2" trong tiêu đề. Nếu kênh chỉ làm PoE 2, thêm `| tat-ca` sau tên kênh để lấy mọi video.

### Đổi league, chơi Hardcore

Sửa file [`config/settings.json`](config/settings.json):

| Dòng | Ý nghĩa |
| --- | --- |
| `"league": ""` | Để trống = tự chọn league mùa mới nhất. Muốn cố định một league mùa thì ghi tên của nó. |
| `"hardcore": false` | Đổi thành `true` nếu bạn chơi Hardcore: trang sẽ lấy giá HC mùa hiện tại và Hardcore thay cho Standard. |
| `"league_start"` | Ngày mở của từng league (năm-tháng-ngày), để trang biết đang ở giai đoạn nào của mùa. League mới chưa có ở đây thì trang tự lấy ngày đầu tiên nó thấy league đó. |
| `"video_days": 14` | Lấy video trong bao nhiêu ngày gần nhất. |
| `"min_volume_divine": 10` | Bỏ qua món giao dịch ít hơn mức này (tính bằng Divine) khi đưa lời khuyên và đánh dấu biến động, để tránh % ảo. |
| `"alert_change_24h": 20` | Tăng hoặc giảm bao nhiêu % trong 24 giờ thì được coi là "mạnh". |
| `"alert_change_7d": 40` | Như trên, cho 7 ngày. |

Giữ nguyên dấu ngoặc kép, dấu phẩy. Nếu sửa sai, trang báo lỗi; chỉ cần sửa lại cho đúng.

### Thêm trang, nhóm Facebook

Sửa file [`config/facebook.txt`](config/facebook.txt). Mỗi dòng: `Tên hiển thị | link nhóm hoặc trang`. Các link hiện ở đầu tab **Tin tức**, bấm là mở Facebook. Facebook không cho trang ngoài tự đọc bài viết (cả nhóm lẫn trang), nên trang chỉ làm lối tắt, không tự tóm tắt bài được.

### Thêm nguồn tin

Sửa file [`config/feeds.txt`](config/feeds.txt). Mỗi dòng: `Tên hiển thị | link RSS`.

## Tạo loot filter

Tab **Filter**: chọn giai đoạn, chọn loại vũ khí và giáp build bạn dùng, chỉnh vài ô nếu muốn. Mục **Từng nhóm đồ** cho chọn mỗi nhóm (waystone, tablet, omen, rune...) giữ theo NeverSink, làm nổi bật theo màu, cỡ chữ, âm báo bạn chọn, hoặc ẩn; có thể thêm tên đồ bạn muốn luôn thấy. Mục **Xem trước như trong game** cho thấy đồ mẫu sẽ hiện thế nào ở từng cấp khu vực. Xong bấm **Tải file filter** (nên làm trên máy tính). Trang nhớ lựa chọn của bạn trên máy đó.

Muốn filter có sẵn trên tài khoản PoE (không cần chép file): dùng [FilterBlade](https://www.filterblade.xyz/), đăng nhập và bấm Sync. Trang này không đăng nhập tài khoản PoE được vì GGG hiện không nhận đăng ký app mới.

Cài vào game: chép file `.filter` vừa tải vào thư mục `Documents\My Games\Path of Exile 2` (dán `%userprofile%\Documents\My Games\Path of Exile 2` vào thanh địa chỉ của File Explorer), mở game → **Esc → Options → Game → Item Filter** → chọn tên file. Khi giá đổi hoặc bạn lên giai đoạn mới, tải lại file và chép đè.

Nền filter là [NeverSink's filter 2](https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2) (giấy phép MIT), trang tự lấy bản mới mỗi lần cập nhật.

## Thông báo Discord

Trang gửi tin vào kênh Discord của bạn khi: giá một món biến động mạnh (mặc định từ 30% trong 24 giờ, chỉ món giao dịch nhiều), có tin chính thức mới, hoặc có video PoE 2 mới. Miễn phí.

**Cài một lần (khoảng 3 phút):**

1. **Tạo webhook trên Discord** (nên làm trên máy tính):
   - Chưa có server riêng: bấm dấu **+** ở cột trái → **Tự tạo** → **Cho tôi và bạn bè** → đặt tên → **Tạo**.
   - Chuột phải vào kênh muốn nhận tin (ví dụ `#chung`) → **Chỉnh sửa kênh** → **Tích hợp** → **Webhook** → **Webhook mới**.
   - Bấm vào webhook vừa tạo → **Sao chép URL Webhook**.
2. **Dán vào GitHub:** mở [trang thêm secret](https://github.com/nqminh043/poe2-tracker/settings/secrets/actions/new):
   - **Name:** `DISCORD_WEBHOOK_URL`
   - **Secret:** dán URL vừa sao chép
   - Bấm **Add secret**.
3. **Thử:** vào tab [Actions](../../actions) → **Cập nhật dữ liệu** → **Run workflow**. Khoảng 2 phút sau Discord nhận tin "✅ Đã kết nối thông báo PoE 2 Tracker".

URL webhook là bí mật: đừng dán nó vào file nào trong kho, chỉ dán vào mục Secret.

**Bật tắt từng loại thông báo:** sửa phần `"notify"` trong [`config/settings.json`](config/settings.json): đổi `true` thành `false` để tắt; `"price_change_24h": 30` là mức % để báo giá.

**Không nhận được tin?** Xem tab **Công cụ** trên trang, dòng "Thông báo Discord" cho biết lỗi. Nếu báo lỗi 401/404: webhook đã bị xoá, tạo lại và cập nhật secret.

## Khi trang báo dữ liệu cũ

Trang hiện dòng vàng "Dữ liệu cũ" khi hơn 8 giờ không cập nhật. Làm lần lượt:

1. **Chạy lại bằng tay.** Vào tab [Actions](../../actions) → chọn **Cập nhật dữ liệu** bên trái → bấm **Run workflow** → **Run workflow**. Chờ 2 phút rồi tải lại trang.
2. **Nếu Actions báo lịch đã bị tắt** (dòng vàng "This scheduled workflow is disabled..."): bấm **Enable workflow**. GitHub tự tắt lịch khi kho không có thay đổi trong 60 ngày; trang tự lưu dữ liệu mỗi lần chạy nên chuyện này hiếm khi xảy ra.
3. **Nếu lần chạy bị đỏ (❌):** bấm vào lần chạy đó → bấm bước **Lấy giá, video, tin và viết lời khuyên** để xem lỗi.
   - Có chữ `poe.ninja` và `403`, `404` hoặc `500`: poe.ninja tạm lỗi hoặc đã đổi cách cung cấp dữ liệu. Chờ vài giờ. Nếu kéo dài hơn 1 ngày, xem cách nhờ AI ở bước 4.
   - Có chữ `settings.json` hoặc `JSONDecodeError`: bạn vừa sửa file cài đặt bị sai dấu. Sửa lại.
4. **Nhờ AI miễn phí sửa.** Mở [Gemini](https://gemini.google.com/app) hoặc [ChatGPT](https://chatgpt.com/), dán:
   - nội dung lỗi (bôi đen, sao chép từ trang Actions),
   - nội dung file [`scripts/update.py`](scripts/update.py) (mở file → bấm nút **Copy raw file**),
   - câu: *"Đây là script Python lấy dữ liệu Path of Exile 2 từ poe.ninja, chạy trên GitHub Actions. Nó báo lỗi trên. Hãy sửa và đưa tôi toàn bộ file mới."*

   Rồi mở `scripts/update.py` trên GitHub → cây bút ✏️ → xoá hết → dán file AI đưa → **Commit changes**. Trang tự chạy lại.

Video hoặc tin bị lỗi riêng lẻ không làm hỏng trang: tab **Công cụ** cho biết nguồn nào lỗi; thường do sai tên kênh.

## Trang hoạt động thế nào

- `scripts/update.py`: lấy giá từ API công khai của poe.ninja (dự phòng: poe2scout.com khi poe.ninja lỗi), video từ RSS YouTube, tin từ RSS; viết lời khuyên theo quy tắc; lưu vào `docs/data/`.
- `.github/workflows/update.yml`: GitHub Actions chạy script mỗi 3 giờ (miễn phí với kho công khai).
- `docs/index.html`: trang web, đọc dữ liệu trong `docs/data/`, được GitHub Pages phát miễn phí.

Chạy thử trên máy (cần Python 3.10+): `python scripts/update.py`. Chạy với dữ liệu mẫu không cần mạng: `python scripts/update.py --fixture tests/fixture --out /tmp/out`.

Dữ liệu giá thuộc [poe.ninja](https://poe.ninja). Trang gọi API không quá 3 giờ một lần theo [hướng dẫn của poe.ninja](https://poe.ninja/docs/api). Không liên kết với Grinding Gear Games.
