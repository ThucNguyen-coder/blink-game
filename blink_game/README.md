# Game chớp mắt: prototype gameplay

Game thật của nhóm: nhân vật tự chạy sang phải, **nhắm mắt để nhảy** qua hố nước và gai, có điểm hồi sinh và cờ đích. Bàn phím luôn dùng được song song, làm cách điều khiển dự phòng.

## Chạy

```powershell
pip install pygame-ce mediapipe opencv-python numpy
python main.py
```

Vào game sẽ có màn hình **hiệu chỉnh mắt** (khoảng 5 giây): mở mắt, nghe tiếng bíp thì nhắm mắt, nghe bíp trầm thì mở ra. Sau đó là **menu chính**.

## Các màn hình

| Màn hình | Có gì |
|---|---|
| Menu chính | Chơi (vào màn đầu tiên chưa qua) · Chọn màn · Hiệu chỉnh mắt · Cài đặt · Thoát |
| Chọn màn | Mọi file `levels/*.json`, xếp theo tên. Màn chưa mở hiện "(khoá)". Qua một màn thì mở màn sau. Bên phải mỗi màn là kỷ lục |
| Chơi | Như cũ, thêm âm thanh và hiệu ứng (bụi khi nhảy/tiếp đất, bọt nước, rung màn hình khi chết, chữ nổi ở checkpoint) |
| Tạm dừng (Esc / P) | Tiếp tục · Chơi lại · Về menu |
| Qua màn | Thời gian, số lần chết, kỷ lục ("KỶ LỤC MỚI!" nếu nhanh hơn) · Màn tiếp · Chơi lại · Về menu |

**Menu dùng được chỉ bằng mắt:** khi bật mắt, con trỏ (khung vàng) **tự chạy** lần lượt qua các mục, mỗi mục dừng 1.8 giây (thanh vàng bên dưới đếm ngược). Tới mục muốn chọn thì **nhắm mắt** như lúc nhảy. Trong lúc đang nhắm, con trỏ đứng yên. Đổi thời gian dừng ở `SCAN_TIME` trong `ui.py`.

## Phím

| Phím | Ở đâu | Việc |
|---|---|---|
| Nhắm mắt / Space / W / ↑ | Chơi | Nhảy |
| Esc / P | Chơi | Tạm dừng (bấm lần nữa để chơi tiếp) |
| R | Chơi | Chơi lại màn |
| C | Chơi | Hiệu chỉnh mắt lại (khi đổi chỗ ngồi, đổi ánh sáng) |
| K | Chơi | Tắt điều khiển bằng mắt, chơi bằng bàn phím |
| F1 | Chơi | Chế độ gỡ lỗi: hiện khung va chạm, vận tốc, bộ hẹn giờ |
| ↑ ↓ (hoặc W S) | Menu | Chọn mục |
| Enter / Space / chuột trái | Menu | Xác nhận |
| ← → | Cài đặt | Đổi giá trị |
| Esc | Menu | Quay lại (ở menu chính: thoát game) |

- Chỉ chơi bằng bàn phím lần này: `python main.py --no-eye` (không đổi cài đặt đã lưu)
- Vào thẳng một màn để thử: `python main.py levels/level_03.json` (danh sách màn ở mục "Các màn chơi")
- Không có webcam: game tự chuyển sang bàn phím và báo trên màn hình.
- Mất khuôn mặt quá 0.5 giây (quay đi, che mặt): game **tự tạm dừng**, nhìn lại webcam là chơi tiếp. Tắt trong **Cài đặt**.
- Khung webcam nhỏ ở góc cho biết máy có thấy mặt không (viền xanh/đỏ), chỉ số 2 mắt, và thanh xanh "nhắm lâu": đầy thanh là nhảy / chọn.

## Cài đặt

Chọn bằng mắt thì mỗi lần chọn, giá trị chuyển sang nấc tiếp theo (hết thì quay vòng). Bàn phím dùng ← →. Mọi thay đổi được lưu ngay.

| Mục | Giá trị |
|---|---|
| Âm lượng | 0% - 100%, mỗi nấc 20% |
| Nhạc nền | Bật / Tắt |
| Điều khiển bằng mắt | Bật / Tắt. Bật lại sẽ mở webcam và hiệu chỉnh |
| Tạm dừng khi mất mặt | Bật / Tắt |
| Nhắm bao lâu để nhảy | 0.20 - 0.50 giây (mặc định 0.30). Ngắn quá thì chớp mắt tự nhiên dễ thành nhảy |
| Tốc độ chạy | Bình thường / Dễ (80%): cả game chậm lại, đường nhảy giữ nguyên nên màn nào cũng vẫn qua được, chỉ có thêm thời gian để nhắm mắt |

Thời gian và kỷ lục luôn tính bằng giây thật, nên chơi chế độ dễ sẽ ra thời gian dài hơn.

## File lưu

Tiến độ nằm trong `save_data.json` (không đưa lên git): các màn đã mở, kỷ lục từng màn, cài đặt. Muốn chơi lại từ đầu thì xoá file này. Nếu file bị hỏng (sai cú pháp), game không crash: file hỏng được đổi tên thành `save_data.json.hong` và game bắt đầu lại với giá trị mặc định.

## Log chơi thử

Mỗi lần vào một màn, game ghi một file `playtest_logs/<ngày-giờ>_<màn>.csv` (không đưa lên git), mở được bằng Excel:

| Cột | Ý nghĩa |
|---|---|
| `thoi_gian` | Giây kể từ lúc vào màn (không tính lúc tạm dừng) |
| `su_kien` | `bat_dau`, `lenh_nhay`, `nhay`, `chet`, `hoi_sinh`, `checkpoint`, `qua_man`, `choi_lai`, `tam_dung`, `tiep_tuc`, `thoat` |
| `x`, `y` | Toạ độ chân nhân vật (pixel) |
| `nguon` | Lệnh nhảy từ `phim`, `mat` hay `ca_hai` |
| `chi_tiet` | Nguyên nhân chết (`nuoc`, `gai`, `roi`), thời gian qua màn, cài đặt lúc bắt đầu |

`lenh_nhay` là lúc người chơi ra lệnh, `nhay` là lúc nhân vật thật sự nhảy. Nhiều `lenh_nhay` mà không có `nhay` theo sau nghĩa là người chơi nhắm mắt lúc đang bay (quá sớm).

Tóm tắt mọi log, xem người chơi hay chết ở đâu:

```powershell
python tools/xem_log.py
```

Kết quả in số lượt chơi, số lượt qua màn, nguyên nhân chết, tỉ lệ lệnh nhảy bằng mắt/phím, và **các điểm chết nhiều nhất theo toạ độ x tính bằng đơn vị Blender**, để mở Blender sửa đúng chỗ.

Hình webcam chỉ được xử lý ngay trên máy, không lưu lại và không gửi đi đâu.

## Các file

| File | Nội dung |
|---|---|
| `settings.py` | Mọi thông số: tốc độ chạy, lực nhảy, trọng lực, jump buffer, coyote time, màu |
| `input_sources.py` | Các nguồn điều khiển: `KeyboardInput`, `InputManager` gộp nhiều nguồn |
| `eye_input.py` | `EyeInput`: webcam + AI chạy ở **luồng riêng**, đưa lệnh nhảy vào hàng đợi cho game lấy |
| `blink_detector.py` | Bộ nhận diện mắt (chép từ `blink_prototype`, từ giờ sửa ở đây) |
| `calibration.py` | Màn hình hiệu chỉnh mắt và tiếng bíp |
| `models/face_landmarker.task` | Model AI nhận diện khuôn mặt của Google MediaPipe |
| `level.py` | Đọc màn chơi từ JSON (định dạng script Blender xuất ra), đổi toạ độ Blender sang pixel, vẽ bằng ô ghép |
| `player.py` | Nhân vật: tự chạy, trọng lực, nhảy, va chạm, hoạt ảnh (run/jump/fall/land/dead) |
| `assets.py` | Nạp ảnh PNG trong `assets/` (có cache). Thiếu file thì tự vẽ ảnh tạm bằng code |
| `background.py` | Nền parallax 3 lớp: trời, núi xa, đồi gần |
| `assets/HUONG_DAN_ANH.md` | **Dành cho Dev 2**: danh sách ảnh cần render, kích thước, thiết lập camera Blender |
| `tools/make_placeholder_assets.py` | Xuất ảnh tạm ra `assets/_mau/` để xem mẫu kích thước |
| `tools/chup_man_hinh.py` | Chụp màn hình game không cần cửa sổ (vào `screenshots/`) và đo thời gian vẽ 1 khung |
| `world.py` | Luật chơi: chết, hồi sinh, checkpoint, qua màn. **Không vẽ gì**, nên test được không cần cửa sổ |
| `main.py` | `App`: cửa sổ, vòng lặp, webcam, âm thanh, file lưu, chồng các màn hình |
| `scenes.py` | Các màn hình: menu chính, chọn màn, cài đặt, hiệu chỉnh mắt, chơi + tạm dừng, qua màn |
| `ui.py` | Font tiếng Việt, vẽ chữ, khung webcam, `Menu` dùng được bằng phím / chuột / mắt |
| `save_data.py` | Đọc/ghi `save_data.json`, chịu được file hỏng |
| `sfx.py` | Âm thanh tự tạo bằng numpy (nhảy, chết, rơi nước, checkpoint, qua màn, menu, nhạc nền) |
| `effects.py` | Hạt bụi, bọt nước, rung màn hình, chữ nổi |
| `playtest_log.py` | Ghi log mỗi lượt chơi ra CSV |
| `tools/xem_log.py` | Tóm tắt log chơi thử |
| `levels/level_01.json` … `level_05.json` | 5 màn chơi, khó dần (xem mục "Các màn chơi") |
| `bot.py` | Bot tự chơi: bot phản xạ tức thì và bot có độ trễ 0.3 giây như mắt thật |
| `test_gameplay.py` | Kiểm thử luật chơi, gồm một bot tự chơi hết màn 1 |
| `tools/check_levels.py` | Kiểm tra mọi màn trong `levels/`: dữ liệu, khối chồng nhau, bot qua màn, chỗ khó |
| `tools/blender_export.py` | Script chạy trong Blender, xuất scene ra JSON (chưa chạy thử trên Blender) |
| `tools/HUONG_DAN_BLENDER.md` | Hướng dẫn dựng màn bằng Blender cho Dev 2 |
| `test_assets.py` | Kiểm thử phần ảnh: thiếu ảnh vẫn chạy, có ảnh thì dùng, hoạt ảnh đổi trạng thái đúng |
| `test_eye_input.py` | Kiểm thử điều khiển bằng mắt với webcam giả (khoảng 10 giây) |
| `test_gestures.py` | Kiểm thử logic nhận diện cử chỉ mắt |
| `test_scenes.py` | Kiểm thử các màn hình không cần cửa sổ: chuyển màn hình, lưu/đọc, file hỏng, menu bằng mắt giả, log |

Chạy cả 5 bộ kiểm thử sau mỗi lần sửa code:

```powershell
python test_gameplay.py; python test_assets.py; python test_eye_input.py; python test_gestures.py; python test_scenes.py
```

Sửa màn chơi hoặc `settings.py` (tốc độ, lực nhảy...) thì chạy thêm:

```powershell
python tools/check_levels.py
```

`test_scenes.py` tự chạy ở chế độ không cửa sổ, không loa. Muốn xem ảnh từng màn hình mà không mở game: `python test_scenes.py --screenshots thu_muc_anh`.

## Đóng gói file .exe (gửi cho người không cài Python)

```powershell
pip install pyinstaller
python tools/build_exe.py
```

Mất khoảng 5 phút. Kết quả nằm trong `dist/` (không đưa lên git):
- `dist/GameChopMat/GameChopMat.exe`: game. Phải để nguyên cả thư mục `GameChopMat` (có thư mục `_internal` bên cạnh), không chép riêng file .exe đi.
- `dist/GameChopMat.zip` (~150 MB): gửi file này cho người chơi thử hoặc đăng lên itch.io. Người chơi giải nén rồi mở `GameChopMat.exe`.

Khi chạy, file lưu `save_data.json` và thư mục `playtest_logs/` được tạo **cạnh file .exe**.

**Kiểm tra bản đóng gói trên máy khác:** mở PowerShell trong thư mục game và chạy `.\GameChopMat.exe --kiem-tra`. Game không mở cửa sổ, chỉ kiểm tra màn chơi, MediaPipe và font tiếng Việt, rồi ghi kết quả ra `kiem_tra.txt`. Nếu có dòng `LỖI`, gửi file đó cho dev chính.

Script đã loại các thư viện lớn mà game không dùng (torch, scipy...). Thiếu bước này thì bản đóng gói nặng gần 1 GB. Sửa danh sách loại trừ trong `tools/build_exe.py` thì luôn chạy `--kiem-tra` lại, vì MediaPipe cần vài thư viện không ngờ tới (ví dụ matplotlib).

## Ý tưởng thiết kế quan trọng

**1. Nguồn điều khiển tách rời nhân vật.** Nhân vật chỉ nhận hành động `"jump"`, không biết lệnh đến từ phím hay từ mắt. Ghép mắt vào game không phải sửa dòng nào trong `player.py`, `world.py` hay `level.py`. `App` đọc riêng phím và mắt mỗi khung hình (để log biết lệnh đến từ đâu) rồi đưa cho màn hình đang mở.

**2. Hai trợ giúp cho lệnh nhảy** (rất cần cho điều khiển bằng mắt, vì lệnh luôn đến trễ khoảng 0.3 giây):
- **Jump buffer** (0.15 giây): ra lệnh nhảy hơi sớm, khi chưa chạm đất, thì nhân vật vẫn nhảy ngay khi chạm đất.
- **Coyote time** (0.12 giây): ra lệnh hơi muộn, khi đã chạy quá mép, thì vẫn nhảy được.

Khi chơi thử bằng mắt, nếu thấy hay bị trễ, hãy tăng 2 số này trong `settings.py` trước khi sửa màn chơi.

**3. Luật chơi tách khỏi phần vẽ.** `world.py` chạy được mà không cần cửa sổ, nên `test_gameplay.py` cho bot chơi hàng trăm khung hình trong chưa tới 1 giây. `world.step` trả về sự kiện (`jump`, `death`, `respawn`, `checkpoint`, `complete`); `PlayScene` nghe các sự kiện đó để phát âm thanh, tạo hiệu ứng và ghi log.

## Các màn chơi

Độ dài là thời gian bot chơi hết màn không chết; người chơi thật sẽ lâu hơn.

| Màn | Dài | Checkpoint | Nội dung |
|---|---|---|---|
| `level_01` | ~10 giây | 2 | Màn mẫu ngắn: 3 hố, 3 gai, 1 bậc |
| `level_02` | ~53 giây | 3 | Dễ: hố 2–3 đơn vị, gai đơn, vài bậc thấp. Các chướng ngại cách nhau xa (≥ 1.1 giây giữa 2 cú nhảy) |
| `level_03` | ~59 giây | 3 | Bậc lên xuống cao 1–1.5, hố rộng 3.5, gai ngay sau hố (nhảy 1 lần qua cả hai) |
| `level_04` | ~68 giây | 4 | Chuỗi 3–4 hố liên tiếp, cầu thang, nhảy lên bậc cao bên kia hố, nhịp nhanh hơn |
| `level_05` | ~78 giây | 5 | Khó nhất: tổ hợp mọi thứ, nhịp dồn dập (~59 cú nhảy/phút) |

## Làm màn chơi mới (dành cho Dev 2)

Hướng dẫn đầy đủ: [`tools/HUONG_DAN_BLENDER.md`](tools/HUONG_DAN_BLENDER.md). Tóm tắt:

1. Dựng màn trong Blender: 1 đơn vị = 64 px, **đáy màn hình = Z 0**, nhìn từ phía trước (X phải, Z lên). Tên object có tiền tố `ground_`, `grass_`, `water_`, `spike_`, `checkpoint_`, cùng 2 object `start` và `goal`.
2. Lưu file .blend, mở tab Scripting, chạy `tools/blender_export.py`. File JSON được ghi cạnh file .blend.
3. Chép file JSON vào `levels/` (VD `level_06.json`), rồi kiểm tra:
   ```powershell
   python tools/check_levels.py levels/level_06.json
   ```
   Script báo màn có qua được không (bot phản xạ và bot trễ 0.3 giây như mắt thật), chết ở toạ độ X nào, và những chỗ "cửa sổ bấm" hẹp, khó với người chơi bằng mắt. Thêm `--chi-tiet` để xem từng cú nhảy.
4. Chơi thử: `python main.py levels/level_06.json`. Màn mới tự hiện trong "Chọn màn" (xếp theo tên file). Muốn có tên riêng thì thêm `"title": "Đồi gai"` vào file JSON.

Giới hạn với thông số hiện tại: hố rộng tối đa khoảng **3.5 đơn vị** khi hai bên bằng nhau, **3 đơn vị** nếu phải nhảy lên bậc cao hơn 1 đơn vị. Bậc lên cao tối đa **1.5 đơn vị** (bậc 2 đơn vị thì bot kẹt). Sau bậc xuống chừa ≥ 5–6 đơn vị trước chướng ngại tiếp theo, sau checkpoint chừa ≥ 4 đơn vị.

## Việc tiếp theo (theo kế hoạch)

- [x] Giai đoạn 2: điều khiển bằng mắt, màn hình hiệu chỉnh, khung webcam ở góc, tạm dừng khi mất mặt
- [x] Menu chọn được bằng mắt, chọn màn, tạm dừng, qua màn, lưu tiến độ, cài đặt, âm thanh, hiệu ứng, log chơi thử
- [ ] Nghe thử âm thanh trên loa thật, chỉnh âm lượng từng tiếng trong `Sfx._build` (`sfx.py`) nếu tiếng nào to/nhỏ quá
- [ ] **Chơi thử bằng mắt thật.** Lệnh nhảy đến sau khoảng 0.3 giây kể từ lúc bắt đầu nhắm, nên phải nhắm **trước** mép hố. Nếu thấy quá khó, thử lần lượt: giảm `RUN_SPEED`, tăng `COYOTE_TIME`, hoặc giảm "Nhắm bao lâu để nhảy" trong Cài đặt (giảm quá thì chớp tự nhiên sẽ bị nhầm thành nhảy)
- [ ] Mốc kiểm tra tuần 5: người ngoài nhóm chơi hết màn bằng mắt mà không cần ai hướng dẫn
- [ ] Thay khối màu bằng ảnh PNG từ Blender (sửa `Level.draw` và `Player.draw`)

## Bản web (chơi ngay trên trình duyệt)

Mã nguồn ở `web/`: luật chơi (`js/core.js`) và nhận diện mắt (`js/eye.js`) được chuyển từ bản Python sang JavaScript. Màn chơi, ảnh và model dùng chung.

```powershell
python tools/build_web.py
```
```powershell
node tools/kiem_tra_web.mjs
```

Lệnh đầu gom bản web vào `dist/web` (đưa nguyên thư mục này lên Cloudflare Pages). Lệnh sau cho bot chơi cả 5 màn.

- Sửa màn chơi hoặc ảnh: chỉ cần build lại.
- Sửa **thông số vật lý hoặc luật chơi**: phải sửa cả `settings.py` và `web/js/core.js`.
- Webcam chỉ hoạt động trên địa chỉ `https` (hoặc `localhost`), không chạy khi mở thẳng file `index.html`.
- Bản web chưa có: nhạc nền, hiệu ứng bụi/bọt nước, log chơi thử.
- Thư viện MediaPipe được tải từ `cdn.jsdelivr.net`, nên người chơi cần có mạng.
