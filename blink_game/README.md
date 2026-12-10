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
- Vào thẳng một màn để thử: `python main.py levels/ten_man.json`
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
| `level.py` | Đọc màn chơi từ JSON (định dạng script Blender xuất ra), đổi toạ độ Blender sang pixel, vẽ tạm |
| `player.py` | Nhân vật: tự chạy, trọng lực, nhảy, va chạm |
| `world.py` | Luật chơi: chết, hồi sinh, checkpoint, qua màn. **Không vẽ gì**, nên test được không cần cửa sổ |
| `main.py` | `App`: cửa sổ, vòng lặp, webcam, âm thanh, file lưu, chồng các màn hình |
| `scenes.py` | Các màn hình: menu chính, chọn màn, cài đặt, hiệu chỉnh mắt, chơi + tạm dừng, qua màn |
| `ui.py` | Font tiếng Việt, vẽ chữ, khung webcam, `Menu` dùng được bằng phím / chuột / mắt |
| `save_data.py` | Đọc/ghi `save_data.json`, chịu được file hỏng |
| `sfx.py` | Âm thanh tự tạo bằng numpy (nhảy, chết, rơi nước, checkpoint, qua màn, menu, nhạc nền) |
| `effects.py` | Hạt bụi, bọt nước, rung màn hình, chữ nổi |
| `playtest_log.py` | Ghi log mỗi lượt chơi ra CSV |
| `tools/xem_log.py` | Tóm tắt log chơi thử |
| `levels/level_01.json` | Màn chơi mẫu: 3 hố nước, 3 cụm gai, 2 checkpoint, 1 bậc cao |
| `test_gameplay.py` | Kiểm thử luật chơi, gồm một bot tự chơi hết màn |
| `test_eye_input.py` | Kiểm thử điều khiển bằng mắt với webcam giả (khoảng 10 giây) |
| `test_gestures.py` | Kiểm thử logic nhận diện cử chỉ mắt |
| `test_scenes.py` | Kiểm thử các màn hình không cần cửa sổ: chuyển màn hình, lưu/đọc, file hỏng, menu bằng mắt giả, log |

Chạy cả 4 bộ kiểm thử sau mỗi lần sửa code:

```powershell
python test_gameplay.py; python test_eye_input.py; python test_gestures.py; python test_scenes.py
```

`test_scenes.py` tự chạy ở chế độ không cửa sổ, không loa. Muốn xem ảnh từng màn hình mà không mở game: `python test_scenes.py --screenshots thu_muc_anh`.

## Ý tưởng thiết kế quan trọng

**1. Nguồn điều khiển tách rời nhân vật.** Nhân vật chỉ nhận hành động `"jump"`, không biết lệnh đến từ phím hay từ mắt. Ghép mắt vào game không phải sửa dòng nào trong `player.py`, `world.py` hay `level.py`. `App` đọc riêng phím và mắt mỗi khung hình (để log biết lệnh đến từ đâu) rồi đưa cho màn hình đang mở.

**2. Hai trợ giúp cho lệnh nhảy** (rất cần cho điều khiển bằng mắt, vì lệnh luôn đến trễ khoảng 0.3 giây):
- **Jump buffer** (0.15 giây): ra lệnh nhảy hơi sớm, khi chưa chạm đất, thì nhân vật vẫn nhảy ngay khi chạm đất.
- **Coyote time** (0.12 giây): ra lệnh hơi muộn, khi đã chạy quá mép, thì vẫn nhảy được.

Khi chơi thử bằng mắt, nếu thấy hay bị trễ, hãy tăng 2 số này trong `settings.py` trước khi sửa màn chơi.

**3. Luật chơi tách khỏi phần vẽ.** `world.py` chạy được mà không cần cửa sổ, nên `test_gameplay.py` cho bot chơi hàng trăm khung hình trong chưa tới 1 giây. `world.step` trả về sự kiện (`jump`, `death`, `respawn`, `checkpoint`, `complete`); `PlayScene` nghe các sự kiện đó để phát âm thanh, tạo hiệu ứng và ghi log.

## Làm màn chơi mới (dành cho Dev 2)

1. Dựng màn trong Blender theo quy ước trong doc kế hoạch: 1 đơn vị = 64 px, **đáy màn hình = Z 0**, tên object có tiền tố `ground_`, `grass_`, `water_`, `spike_`, `checkpoint_`, cùng 2 object `start` và `goal`.
2. Chạy script xuất JSON trong tab Scripting của Blender, rồi chép file vào thư mục `levels/`.
3. Chạy `python main.py levels/ten_man.json` để chơi thử. Màn mới tự hiện trong "Chọn màn" (xếp theo tên file). Muốn có tên riêng thì thêm `"title": "Đồi gai"` vào file JSON.
4. Đổi `LEVEL_PATH` trong `test_gameplay.py` sang file mới rồi chạy kiểm thử. Bot qua được màn thì chắc chắn người chơi qua được. Bot không qua được thì xem nó chết ở đâu (thường do hố quá rộng hoặc bậc quá cao).

Giới hạn với thông số hiện tại: hố rộng tối đa khoảng **3.5 đơn vị** khi hai bên bằng nhau, **3 đơn vị** nếu phải nhảy lên bậc cao hơn 1 đơn vị. Bậc cao tối đa khoảng **2 đơn vị**.

## Việc tiếp theo (theo kế hoạch)

- [x] Giai đoạn 2: điều khiển bằng mắt, màn hình hiệu chỉnh, khung webcam ở góc, tạm dừng khi mất mặt
- [x] Menu chọn được bằng mắt, chọn màn, tạm dừng, qua màn, lưu tiến độ, cài đặt, âm thanh, hiệu ứng, log chơi thử
- [ ] Nghe thử âm thanh trên loa thật, chỉnh âm lượng từng tiếng trong `Sfx._build` (`sfx.py`) nếu tiếng nào to/nhỏ quá
- [ ] **Chơi thử bằng mắt thật.** Lệnh nhảy đến sau khoảng 0.3 giây kể từ lúc bắt đầu nhắm, nên phải nhắm **trước** mép hố. Nếu thấy quá khó, thử lần lượt: giảm `RUN_SPEED`, tăng `COYOTE_TIME`, hoặc giảm "Nhắm bao lâu để nhảy" trong Cài đặt (giảm quá thì chớp tự nhiên sẽ bị nhầm thành nhảy)
- [ ] Mốc kiểm tra tuần 5: người ngoài nhóm chơi hết màn bằng mắt mà không cần ai hướng dẫn
- [ ] Thay khối màu bằng ảnh PNG từ Blender (sửa `Level.draw` và `Player.draw`)
