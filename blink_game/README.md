# Game chớp mắt: prototype gameplay

Game thật của nhóm: nhân vật tự chạy sang phải, **nhắm mắt để nhảy** qua hố nước và gai, có điểm hồi sinh và cờ đích. Bàn phím luôn dùng được song song, làm cách điều khiển dự phòng.

## Chạy

```powershell
pip install pygame-ce mediapipe opencv-python numpy
python main.py
```

Vào game sẽ có màn hình **hiệu chỉnh mắt** (khoảng 5 giây): mở mắt, nghe tiếng bíp thì nhắm mắt, nghe bíp trầm thì mở ra. Sau đó nhắm mắt khoảng nửa giây để nhảy.

| Phím | Việc |
|---|---|
| Nhắm mắt / Space / W / ↑ | Nhảy |
| C | Hiệu chỉnh mắt lại (khi đổi chỗ ngồi, đổi ánh sáng) |
| K | Tắt điều khiển bằng mắt, chơi bằng bàn phím |
| R | Chơi lại màn |
| F1 | Chế độ gỡ lỗi: hiện khung va chạm, vận tốc, bộ hẹn giờ |
| Esc | Thoát |

- Chỉ chơi bằng bàn phím: `python main.py --no-eye`
- Chạy màn khác: `python main.py levels/level_03.json` (danh sách màn ở mục "Các màn chơi")
- Không có webcam: game tự chuyển sang bàn phím và báo trên màn hình.
- Mất khuôn mặt quá 0.5 giây (quay đi, che mặt): game **tự tạm dừng**, nhìn lại webcam là chơi tiếp. Tắt tính năng này bằng `EYE_PAUSE_WHEN_NO_FACE = False` trong `settings.py`.
- Khung webcam nhỏ ở góc trên bên phải cho biết máy có thấy mặt không (viền xanh/đỏ), chỉ số 2 mắt, và thanh xanh "nhắm lâu": đầy thanh là nhảy.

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
| `main.py` | Cửa sổ, camera, vẽ, chữ |
| `levels/level_01.json` … `level_05.json` | 5 màn chơi, khó dần (xem mục "Các màn chơi") |
| `bot.py` | Bot tự chơi: bot phản xạ tức thì và bot có độ trễ 0.3 giây như mắt thật |
| `test_gameplay.py` | Kiểm thử luật chơi, gồm một bot tự chơi hết màn 1 |
| `tools/check_levels.py` | Kiểm tra mọi màn trong `levels/`: dữ liệu, khối chồng nhau, bot qua màn, chỗ khó |
| `tools/blender_export.py` | Script chạy trong Blender, xuất scene ra JSON (chưa chạy thử trên Blender) |
| `tools/HUONG_DAN_BLENDER.md` | Hướng dẫn dựng màn bằng Blender cho Dev 2 |
| `test_eye_input.py` | Kiểm thử điều khiển bằng mắt với webcam giả (khoảng 10 giây) |
| `test_gestures.py` | Kiểm thử logic nhận diện cử chỉ mắt |

Chạy cả 3 bộ kiểm thử sau mỗi lần sửa code:

```powershell
python test_gameplay.py; python test_eye_input.py; python test_gestures.py
```

Sửa màn chơi hoặc `settings.py` (tốc độ, lực nhảy...) thì chạy thêm:

```powershell
python tools/check_levels.py
```

## Ý tưởng thiết kế quan trọng

**1. Nguồn điều khiển tách rời nhân vật.** Nhân vật chỉ nhận hành động `"jump"`, không biết lệnh đến từ phím hay từ mắt. Ghép mắt vào game không phải sửa dòng nào trong `player.py`, `world.py` hay `level.py`: chỉ cần thêm `EyeInput` vào danh sách nguồn trong `main.py`.

**2. Hai trợ giúp cho lệnh nhảy** (rất cần cho điều khiển bằng mắt, vì lệnh luôn đến trễ khoảng 0.3 giây):
- **Jump buffer** (0.15 giây): ra lệnh nhảy hơi sớm, khi chưa chạm đất, thì nhân vật vẫn nhảy ngay khi chạm đất.
- **Coyote time** (0.12 giây): ra lệnh hơi muộn, khi đã chạy quá mép, thì vẫn nhảy được.

Khi chơi thử bằng mắt, nếu thấy hay bị trễ, hãy tăng 2 số này trong `settings.py` trước khi sửa màn chơi.

**3. Luật chơi tách khỏi phần vẽ.** `world.py` chạy được mà không cần cửa sổ, nên `test_gameplay.py` cho bot chơi hàng trăm khung hình trong chưa tới 1 giây.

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
4. Chơi thử: `python main.py levels/level_06.json`.

Giới hạn với thông số hiện tại: hố rộng tối đa khoảng **3.5 đơn vị** khi hai bên bằng nhau, **3 đơn vị** nếu phải nhảy lên bậc cao hơn 1 đơn vị. Bậc lên cao tối đa **1.5 đơn vị** (bậc 2 đơn vị thì bot kẹt). Sau bậc xuống chừa ≥ 5–6 đơn vị trước chướng ngại tiếp theo, sau checkpoint chừa ≥ 4 đơn vị.

## Việc tiếp theo (theo kế hoạch)

- [x] Giai đoạn 2: điều khiển bằng mắt, màn hình hiệu chỉnh, khung webcam ở góc, tạm dừng khi mất mặt
- [ ] **Chơi thử bằng mắt thật.** Lệnh nhảy đến sau khoảng 0.3 giây kể từ lúc bắt đầu nhắm, nên phải nhắm **trước** mép hố. Nếu thấy quá khó, thử lần lượt: giảm `RUN_SPEED`, tăng `COYOTE_TIME`, hoặc giảm `long_close_time` trong `blink_detector.py` (giảm quá thì chớp tự nhiên sẽ bị nhầm thành nhảy)
- [ ] Mốc kiểm tra tuần 5: người ngoài nhóm chơi hết màn bằng mắt mà không cần ai hướng dẫn
- [ ] Thay khối màu bằng ảnh PNG từ Blender (sửa `Level.draw` và `Player.draw`)
