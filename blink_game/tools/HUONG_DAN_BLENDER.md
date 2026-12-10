# Hướng dẫn dựng màn chơi bằng Blender (cho Dev 2)

Quy trình: **dựng khối trong Blender → chạy script xuất JSON → chép vào `levels/` → chạy `check_levels.py` → chơi thử.**

> ⚠️ Script `tools/blender_export.py` **chưa chạy thử trên Blender thật** (máy viết script không có Blender, chỉ kiểm tra bằng Blender giả lập). Lần đầu dùng, hãy làm bài thử ở mục 7 trước khi dựng màn mới.

---

## 1. Chuẩn bị trong Blender

- Blender 2.8 trở lên.
- Xoá Cube, Camera, Light mặc định cũng được (script bỏ qua object có tên lạ, nhưng xoá đi cho gọn).
- Luôn nhìn từ **phía trước**: phím `1` trên bàn phím số (hoặc menu View > Viewpoint > Front). Khi đó **X sang phải, Z lên trên**, đúng như màn hình game.
- Bật bắt dính lưới cho dễ đặt số tròn: biểu tượng nam châm trên thanh công cụ > Snap to **Increment**. Khi kéo giữ `Ctrl` để nhảy từng nấc.

## 2. Quy ước toạ độ

| Quy ước | Giá trị |
|---|---|
| 1 đơn vị Blender | 64 pixel trong game |
| Đáy màn hình | Z = 0 |
| Đỉnh màn hình | Z = 11.25 (720 / 64) |
| Nhân vật | rộng 0.6, cao 0.9 đơn vị |
| Trục Y (chiều sâu) | bị bỏ qua, để Y = 0 cho gọn |

Script lấy **hình hộp bao quanh** mỗi khối khi nhìn từ phía trước: cạnh trái, cạnh phải, cạnh dưới, cạnh trên. Vì vậy:

- **Gốc toạ độ (origin) của khối lưới đặt đâu cũng được.** Không cần "Set Origin".
- **Không xoay khối** (Rotation để 0). Khối bị xoay sẽ có hình hộp bao to hơn khối thật.
- Kéo dãn theo **X và Z**, đừng nhầm sang Y (khối sẽ dẹt khi nhìn từ phía trước, script báo lỗi).
- Modifier Array dùng được (script tính cả modifier), tiện để làm đất dài hoặc hàng gai.

**Mẹo đặt số chính xác:** chọn khối, bấm `N` mở bảng bên phải, tab Item:
- `Dimensions` X = rộng, Z = cao.
- Với Cube mặc định (gốc ở tâm): `Location` X = cạnh trái + rộng/2, Z = cạnh trên − cao/2.
  Ví dụ đất rộng 12, mặt đất ở Z 4, kéo xuống tới Z 0: Dimensions X 12, Z 4; Location X 6, Z 2.

## 3. Đặt tên object (quan trọng nhất)

Loại khối lấy từ **tiền tố tên**. Đổi tên: chọn khối, bấm `F2`.

| Tên | Loại | Kích thước nên dùng | Cách đặt |
|---|---|---|---|
| `ground_01`, `ground_02`... | Đất, đứng lên được | tuỳ | Mặt trên = độ cao mặt đất, kéo xuống tới Z 0 |
| `grass_01`... | Cỏ, đứng lên được | dày 0.3 | Nằm ngay trên đất: từ mặt đất lên thêm 0.3. Nhân vật đứng trên mặt cỏ |
| `water_01`... | Nước, chạm là chết | rộng = bề rộng hố | Lấp hố từ Z 0 lên tới thấp hơn mặt đất 1 đơn vị. Chạm cạnh đất hai bên, **không chồng lên đất** |
| `spike_01`... | Gai, chạm là chết | rộng 1 (hoặc 1.5, 2), cao 0.5 | Đáy đặt đúng trên mặt cỏ |
| `checkpoint_01`... | Điểm hồi sinh | rộng 0.3, cao 1.5 | Đáy đặt đúng trên mặt cỏ |
| `start` | Điểm bắt đầu (đúng 1 cái) | rộng 0.6, cao 1 | Đáy đặt đúng trên mặt cỏ |
| `goal` | Cờ đích (đúng 1 cái) | rộng 0.5, cao 2 | Đáy đặt đúng trên mặt cỏ |

- Không phân biệt hoa thường. Blender tự thêm đuôi khi nhân bản (`ground_01.001`): vẫn đúng loại.
- `start`, `goal`, `checkpoint_...` có thể dùng **Empty** thay cho khối lưới: khi đó gốc của Empty là **điểm giữa đáy**, kích thước lấy theo bảng trên.
- Object đang **ẩn** (tắt con mắt) sẽ **không** được xuất. Muốn xuất cả object ẩn: sửa `EXPORT_HIDDEN = True` đầu script.

Ví dụ đoạn đầu của `levels/level_01.json`: đất `ground_01` từ X 0 đến 12, mặt ở Z 4; cỏ `grass_01` từ Z 4 đến 4.3; hố nước `water_01` từ X 12 đến 15, từ Z 0 lên Z 3.

## 4. Giới hạn khi thiết kế (với thông số trong `settings.py`)

Nhân vật chạy 5.9 đơn vị/giây, nhảy cao khoảng 2 đơn vị, bay xa khoảng 4.2 đơn vị.

| Chướng ngại | Giới hạn an toàn |
|---|---|
| Hố, hai bên bằng nhau | rộng ≤ **3.5** |
| Hố, bên kia cao hơn 1 | rộng ≤ **3** |
| Bậc lên | cao ≤ **1.5** (bậc 2 đơn vị gần như không lên được) |
| Sau bậc xuống / hố xuống | chừa ≥ **5–6** đơn vị đất bằng rồi mới đặt hố, gai tiếp theo |
| "Gai ngay sau hố" (nhảy 1 lần qua cả hai) | hố + khoảng đất + gai ≤ **3** (VD hố 1.5, đất 0.5, gai 1) |
| Sau checkpoint / start | chừa ≥ **4** đơn vị trước chướng ngại đầu tiên (người chơi cần thời gian chuẩn bị nhắm mắt) |

Nhớ: người chơi bằng mắt ra lệnh trễ 0.3 giây, tức nhân vật đã chạy thêm gần **2 đơn vị**. Màn dễ thì để các chướng ngại cách nhau ≥ 8 đơn vị; tham khảo nhịp của `level_02` (dễ) đến `level_05` (khó nhất).

## 5. Chạy script xuất JSON

1. **Lưu file .blend** (`Ctrl+S`). Script ghi JSON cạnh file .blend, cùng tên: `man_06.blend` → `man_06.json`.
2. Mở tab **Scripting** (trên cùng).
3. Ở khung Text Editor: **Open** → chọn `blink_game/tools/blender_export.py`.
4. Bấm nút **▶ (Run Script)** hoặc `Alt+P` khi chuột ở trong khung chữ.
5. Một hộp thông báo nhỏ hiện ra: số object đã xuất, hoặc danh sách lỗi.
   Xem đầy đủ: menu **Window > Toggle System Console** (Windows).

Nếu còn lỗi (thiếu `start`/`goal`, khối dẹt...), script **không ghi file**. Sửa rồi chạy lại.
Muốn ghi thẳng vào thư mục game: sửa dòng `OUTPUT_PATH = ""` đầu script, ví dụ
`OUTPUT_PATH = r"D:\Learn_Game_Develop\blink_game\levels\level_06.json"`.

## 6. Kiểm tra màn chơi

Chép file JSON vào `blink_game/levels/` (đặt tên `level_06.json`, `level_07.json`...), rồi trong thư mục `blink_game`:

```powershell
python tools/check_levels.py levels/level_06.json
```

Script kiểm tra:
- JSON hợp lệ, có đủ `start` và `goal`, tên đúng tiền tố.
- Không có khối chồng vô lý: nước/gai nằm trong đất, checkpoint chôn trong đất hoặc lơ lửng.
- **Bot phản xạ** (như bấm Space giỏi) qua màn không chết.
- **Bot trễ 0.3 giây** (như điều khiển bằng mắt) qua màn không chết.
- **Chỗ khó**: với mỗi cú nhảy, đo "cửa sổ bấm" (được nhảy sớm/muộn bao nhiêu giây mà vẫn qua). Cửa sổ dưới 0.2 giây bị đánh dấu KHÓ.

Đọc báo cáo:
- `[LỖI] bot phản xạ không qua được màn: chết ... ở x=62.2`: mở Blender, nhìn quanh X = 62 (toạ độ trong báo cáo là đơn vị Blender). Thường do hố quá rộng hoặc bậc quá cao.
- `[CẢNH BÁO] checkpoint ở x=22.6: chỉ 0.33s sau khi xuất hiện đã phải nhảy`: dời checkpoint ra xa chướng ngại phía sau nó.
- Thêm `--chi-tiet` để xem cửa sổ bấm của từng cú nhảy.

Cuối cùng chơi thử: `python main.py levels/level_06.json`.

## 7. Bài thử đầu tiên (kiểm tra script trên máy bạn)

Vì script chưa chạy trên Blender thật, hãy dựng lại 3–4 khối đầu của `levels/level_01.json` (đất, cỏ, nước, start, goal), xuất ra, rồi so số liệu với file gốc. Khớp là script dùng được. Không khớp hoặc báo lỗi Python: chụp System Console gửi nhóm.

## 8. Lỗi thường gặp

| Hiện tượng | Nguyên nhân hay gặp |
|---|---|
| "Hãy lưu file .blend trước" | File chưa lưu lần nào |
| "cần đúng 1 object 'start'" | Quên đặt `start`, hoặc nhân bản thành `start.001` |
| "'xxx' dẹt" | Kéo dãn theo Y thay vì Z, hoặc dùng mặt phẳng (Plane) nằm ngang |
| Khối không có trong game | Tên sai tiền tố (VD `Ground01` thiếu dấu `_`), hoặc khối đang ẩn |
| Nhân vật khựng lại giữa đường bằng | Hai khối cỏ/đất cạnh nhau lệch độ cao một chút (VD 4.3 và 4.32), tạo bức tường thấp tí xíu. Bật Snap để số tròn. check_levels báo "bậc tí xíu" |
| Nhân vật rơi qua khe | Hai khối đất không liền nhau (hở một khe nhỏ) |
| check_levels báo "nước nằm trong đất" | Khối nước rộng quá, lấn sang khối đất hai bên |
