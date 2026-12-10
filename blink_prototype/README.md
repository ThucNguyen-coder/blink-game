# Prototype nhận diện chớp mắt

Bản thử để trả lời câu hỏi quan trọng nhất của game: **nhận diện mắt qua webcam có đủ chính xác để điều khiển nhân vật không?** Mốc trong kế hoạch: đúng ít nhất 9/10 lần nhắm có chủ ý và không nhận nhầm chớp mắt tự nhiên.

## Cài đặt

```powershell
pip install mediapipe opencv-python pygame-ce numpy
```

Cần thêm file model `models/face_landmarker.task` (khoảng 3.7 MB, đã có sẵn trong thư mục này). Nếu bị mất, tải lại từ kho model chính thức của Google MediaPipe:

```powershell
Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task" -OutFile models\face_landmarker.task
```

## Chạy

```powershell
python demo.py
```

| Phím | Việc |
|---|---|
| **C** | Hiệu chỉnh: mở mắt 2.5 giây, nghe bíp thì nhắm 2.5 giây, nghe bíp trầm thì mở ra |
| **T** | Kiểm tra 10 lần: mỗi lần nghe bíp và thấy chữ "NHẮM MẮT!" thì nhắm mắt khoảng nửa giây |
| **Space** | Giả lập lệnh nhắm mắt bằng bàn phím |
| **Esc** | Thoát |

Hình webcam đi qua MediaPipe ngay trên máy, không lưu lại và không gửi đi đâu.

## Các file

| File | Nội dung |
|---|---|
| `blink_detector.py` | `EyeTracker` đọc độ nhắm từng mắt (0–1) bằng MediaPipe; `EyeGestureRecognizer` biến chỉ số đó thành sự kiện |
| `demo.py` | Màn hình thử: webcam, thanh chỉ số, hiệu chỉnh, kiểm tra 10 lần, quả bóng nhảy |
| `test_gestures.py` | Kiểm thử logic bằng dữ liệu giả, không cần webcam: `python test_gestures.py` |

## Cách nhận diện hoạt động

1. MediaPipe tìm khuôn mặt và trả về chỉ số `eyeBlinkLeft`, `eyeBlinkRight` (0 = mở, 1 = nhắm).
2. Mỗi mắt có 2 ngưỡng: vượt **vạch đỏ** mới tính là nhắm, xuống dưới **vạch vàng** mới tính là mở lại. Khoảng đệm giữa 2 vạch giúp trạng thái không nhảy liên tục khi chỉ số dao động.
3. **Hai vạch tự dịch chuyển theo mức "mắt mở bình thường"**, được cập nhật liên tục trong lúc chơi. Khi bạn nói chuyện, cười hay cúi đầu, mắt mở cũng cho chỉ số cao hơn lúc hiệu chỉnh. Mức này tăng chậm (khoảng 4 giây) để một lần nhắm mắt không kéo nó lên, và giảm nhanh khi mắt mở to ra. Trong lúc nhắm cả hai mắt thì nó đứng yên. Bạn sẽ thấy hai vạch trên màn hình nhích lên xuống: đó là tính năng này đang chạy.
4. Theo thời gian nhắm, chương trình phân loại thành các sự kiện:

| Sự kiện | Điều kiện | Dùng trong game |
|---|---|---|
| `BLINK` | Nhắm cả 2 mắt dưới 0.3 giây (chớp tự nhiên) | Bỏ qua |
| `LONG_CLOSE` | Nhắm cả 2 mắt từ 0.3 giây trở lên. Báo ngay khi đủ 0.3 giây, không chờ mở mắt | Nhảy |
| `WINK_LEFT` / `WINK_RIGHT` | Chỉ nhắm 1 mắt từ 0.25 giây trở lên. Mắt nháy phải đang vượt vạch đỏ và mắt kia phải đang dưới vạch vàng | Để dành cho tính năng sau |

Các con số 0.3 và 0.25 giây nằm ở `EyeGestureRecognizer.__init__`. Nếu khi chơi thử thấy phản hồi chậm, có thể giảm xuống, nhưng giảm quá thì chớp mắt tự nhiên sẽ bị nhận nhầm.

## Dùng trong game

```python
from blink_detector import EyeTracker, EyeGestureRecognizer, LONG_CLOSE

tracker = EyeTracker()
recognizer = EyeGestureRecognizer()
# ... trong game loop, sau khi đọc webcam thành ảnh RGB:
scores = tracker.process(rgb, timestamp_ms)
if scores:
    for event in recognizer.update(time_seconds, *scores):
        if event == LONG_CLOSE:
            player.jump()
```

## Kết quả kiểm tra được lưu ở đâu?

Mỗi lần làm xong bài **T**, chương trình tự ghi thêm một dòng vào file **`ket_qua_kiem_tra.csv`** trong thư mục này. File mở được bằng Excel, mỗi dòng gồm:

| Cột | Ý nghĩa |
|---|---|
| `thoi_gian` | Ngày giờ kiểm tra |
| `dung_tren_10` | Số lần nhắm khi được nhắc và máy nhận ra (cần ≥ 9) |
| `nhan_nham` | Số lần máy tưởng bạn nhắm có chủ ý khi không được nhắc (cần = 0) |
| `nhay_nham` | Số lần máy tưởng bạn nháy 1 bên mắt. Bài kiểm tra không bao giờ yêu cầu nháy, nên mọi lần đều là nhầm |
| `bo_qua_chop_tu_nhien` | Số lần chớp bình thường đã được bỏ qua đúng (chỉ để tham khảo) |
| `ket_qua` | ĐẠT / CHƯA ĐẠT |
| `mo_trai` … `nham_phai` | Chỉ số mắt lúc hiệu chỉnh |
| `ghi_chu` | Để trống: tự gõ vào Excel (ai thử, ánh sáng, có đeo kính không) |

Nhớ **đóng file trong Excel trước khi kiểm tra tiếp**, vì khi Excel đang mở thì chương trình không ghi thêm vào được. Gửi file này cho Claude là đủ, không cần chụp màn hình.

## Việc cần làm khi thử (tuần 2–3 của kế hoạch)

- [ ] Nhấn **C** hiệu chỉnh, rồi **T** kiểm tra.
- [ ] Thử lại trong 3 điều kiện: đủ sáng, thiếu sáng, đeo kính.
- [ ] Nhờ cả 3 người trong nhóm thử, vì mắt mỗi người cho chỉ số khác nhau.
- [ ] Xem "AI xử lý ... ms/khung" trên màn hình. Thời gian từ lúc nhắm đủ 0.3 giây đến lúc bóng nhảy khoảng 1 khung hình (~33 ms) cộng với thời gian xử lý này.
- [ ] Nháy mắt trái và xem thanh **Mắt trái** có nhảy lên không. Nếu bị ngược, báo lại để sửa.
