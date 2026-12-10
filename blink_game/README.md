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
- Chạy màn khác: `python main.py levels/ten_man.json`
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
| `level.py` | Đọc màn chơi từ JSON (định dạng script Blender xuất ra), đổi toạ độ Blender sang pixel, vẽ bằng ô ghép |
| `player.py` | Nhân vật: tự chạy, trọng lực, nhảy, va chạm, hoạt ảnh (run/jump/fall/land/dead) |
| `assets.py` | Nạp ảnh PNG trong `assets/` (có cache). Thiếu file thì tự vẽ ảnh tạm bằng code |
| `background.py` | Nền parallax 3 lớp: trời, núi xa, đồi gần |
| `assets/HUONG_DAN_ANH.md` | **Dành cho Dev 2**: danh sách ảnh cần render, kích thước, thiết lập camera Blender |
| `tools/make_placeholder_assets.py` | Xuất ảnh tạm ra `assets/_mau/` để xem mẫu kích thước |
| `tools/chup_man_hinh.py` | Chụp màn hình game không cần cửa sổ (vào `screenshots/`) và đo thời gian vẽ 1 khung |
| `world.py` | Luật chơi: chết, hồi sinh, checkpoint, qua màn. **Không vẽ gì**, nên test được không cần cửa sổ |
| `main.py` | Cửa sổ, camera, vẽ, chữ |
| `levels/level_01.json` | Màn chơi mẫu: 3 hố nước, 3 cụm gai, 2 checkpoint, 1 bậc cao |
| `test_gameplay.py` | Kiểm thử luật chơi, gồm một bot tự chơi hết màn |
| `test_assets.py` | Kiểm thử phần ảnh: thiếu ảnh vẫn chạy, có ảnh thì dùng, hoạt ảnh đổi trạng thái đúng |
| `test_eye_input.py` | Kiểm thử điều khiển bằng mắt với webcam giả (khoảng 10 giây) |
| `test_gestures.py` | Kiểm thử logic nhận diện cử chỉ mắt |

Chạy cả 4 bộ kiểm thử sau mỗi lần sửa code:

```powershell
python test_gameplay.py; python test_assets.py; python test_eye_input.py; python test_gestures.py
```

## Ý tưởng thiết kế quan trọng

**1. Nguồn điều khiển tách rời nhân vật.** Nhân vật chỉ nhận hành động `"jump"`, không biết lệnh đến từ phím hay từ mắt. Ghép mắt vào game không phải sửa dòng nào trong `player.py`, `world.py` hay `level.py`: chỉ cần thêm `EyeInput` vào danh sách nguồn trong `main.py`.

**2. Hai trợ giúp cho lệnh nhảy** (rất cần cho điều khiển bằng mắt, vì lệnh luôn đến trễ khoảng 0.3 giây):
- **Jump buffer** (0.15 giây): ra lệnh nhảy hơi sớm, khi chưa chạm đất, thì nhân vật vẫn nhảy ngay khi chạm đất.
- **Coyote time** (0.12 giây): ra lệnh hơi muộn, khi đã chạy quá mép, thì vẫn nhảy được.

Khi chơi thử bằng mắt, nếu thấy hay bị trễ, hãy tăng 2 số này trong `settings.py` trước khi sửa màn chơi.

**3. Luật chơi tách khỏi phần vẽ.** `world.py` chạy được mà không cần cửa sổ, nên `test_gameplay.py` cho bot chơi hàng trăm khung hình trong chưa tới 1 giây.

## Làm màn chơi mới (dành cho Dev 2)

1. Dựng màn trong Blender theo quy ước trong doc kế hoạch: 1 đơn vị = 64 px, **đáy màn hình = Z 0**, tên object có tiền tố `ground_`, `grass_`, `water_`, `spike_`, `checkpoint_`, cùng 2 object `start` và `goal`.
2. Chạy script xuất JSON trong tab Scripting của Blender, rồi chép file vào thư mục `levels/`.
3. Chạy `python main.py levels/ten_man.json` để chơi thử.
4. Đổi `LEVEL_PATH` trong `test_gameplay.py` sang file mới rồi chạy kiểm thử. Bot qua được màn thì chắc chắn người chơi qua được. Bot không qua được thì xem nó chết ở đâu (thường do hố quá rộng hoặc bậc quá cao).

Giới hạn với thông số hiện tại: hố rộng tối đa khoảng **3.5 đơn vị** khi hai bên bằng nhau, **3 đơn vị** nếu phải nhảy lên bậc cao hơn 1 đơn vị. Bậc cao tối đa khoảng **2 đơn vị**.

## Việc tiếp theo (theo kế hoạch)

- [x] Giai đoạn 2: điều khiển bằng mắt, màn hình hiệu chỉnh, khung webcam ở góc, tạm dừng khi mất mặt
- [ ] **Chơi thử bằng mắt thật.** Lệnh nhảy đến sau khoảng 0.3 giây kể từ lúc bắt đầu nhắm, nên phải nhắm **trước** mép hố. Nếu thấy quá khó, thử lần lượt: giảm `RUN_SPEED`, tăng `COYOTE_TIME`, hoặc giảm `long_close_time` trong `blink_detector.py` (giảm quá thì chớp tự nhiên sẽ bị nhầm thành nhảy)
- [ ] Mốc kiểm tra tuần 5: người ngoài nhóm chơi hết màn bằng mắt mà không cần ai hướng dẫn
- [ ] Thay khối màu bằng ảnh PNG từ Blender (sửa `Level.draw` và `Player.draw`)
