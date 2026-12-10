# Hướng dẫn làm ảnh cho game (dành cho Dev 2)

Game đọc ảnh PNG trong thư mục `assets/`. **Thiếu file nào thì game tự vẽ ảnh tạm** cho file đó, nên có thể làm dần từng ảnh: thả một file vào đúng chỗ, chạy `python main.py` là thấy ngay.

Muốn xem ảnh tạm (mẫu kích thước, chỗ trong suốt, vị trí chân nhân vật), chạy:

```powershell
python tools/make_placeholder_assets.py
```

Ảnh mẫu được lưu vào `assets/_mau/` với **đúng cây thư mục và tên file** như bên dưới. Game không đọc thư mục `_mau`, nó chỉ để tham khảo.

## Quy ước chung

| Quy ước | Giá trị |
|---|---|
| Tỉ lệ | **1 đơn vị Blender = 64 pixel** (giống `UNIT_PX` trong `settings.py` và màn chơi JSON) |
| Định dạng | PNG, **RGBA** (có kênh trong suốt), 8 bit |
| Nền | **Trong suốt** (trừ ảnh trời `sky.png` có thể đặc) |
| Hướng nhìn | Nhìn ngang từ phía trước: trục X sang phải, trục Z lên trên. Nhân vật **quay mặt sang phải** |
| Kích thước | Đúng từng pixel như bảng dưới. Sai kích thước thì ô ghép sẽ hở hoặc chồng lên nhau |
| Tên file | Chữ thường, không dấu, không khoảng trắng |

## Danh sách đầy đủ các file

### 1. Ô ghép nền đất (`assets/tiles/`)

Game **lặp lại** các ô này để phủ kín từng khối trong màn chơi, nên ô phải **ghép liền mạch**: mép trái khớp mép phải, mép trên khớp mép dưới (với đất và nước sâu).

| File | Kích thước | Bắt buộc | Ghi chú |
|---|---|---|---|
| `ground.png` | 64 x 64 | có | Đất ở giữa khối. Lặp cả ngang lẫn dọc |
| `ground_left.png` | 64 x 64 | không | Cột **đầu tiên** bên trái mỗi khối đất (vách đất, viền tối...) |
| `ground_right.png` | 64 x 64 | không | Cột **cuối cùng** bên phải mỗi khối đất |
| `grass.png` | 64 x **32** | có | Lớp cỏ. **19 px trên cùng** là mặt cỏ (đúng bằng khối `grass_` dày 0.3 đơn vị). 13 px bên dưới để vẽ răng cưa / rễ cỏ rủ xuống phủ lên đất, phần trống để trong suốt |
| `grass_left.png` | 64 x 32 | không | Đầu trái của dải cỏ (bo tròn) |
| `grass_right.png` | 64 x 32 | không | Đầu phải của dải cỏ |
| `water_0.png` ... `water_7.png` | 64 x 64 | có | Mặt nước, **8 khung** hoạt ảnh sóng, game chạy 8 khung/giây. Gợn sóng ở khoảng 10 px trên cùng, phía trên mặt sóng để trong suốt. Ô cuối phải nối tiếp được ô đầu (vòng lặp) |
| `water_deep.png` | 64 x 64 | có | Nước phía dưới hàng mặt nước. Lặp cả ngang lẫn dọc |

Quy tắc ghép ô (code trong `level.py`, hàm `build_sprite`):

- **Đất**: lặp `ground.png` từ góc trên-trái của khối, kín cả khối, phần thừa bị cắt. Có `ground_left.png` thì đè lên cột đầu, có `ground_right.png` thì đè lên cột cuối (đặt sát mép phải, nên khối rộng lẻ như 3.5 đơn vị vẫn có mép đẹp).
- **Cỏ**: lặp `grass.png` theo chiều ngang, căn **mép trên** của ảnh với mặt trên của khối `grass_`. Phần dưới được phép **thò ra ngoài** khối để phủ lên đất.
- **Nước**: hàng trên cùng dùng `water_<số>.png` (đổi khung theo thời gian), các hàng dưới dùng `water_deep.png`, cắt gọn trong khối.
- Thiếu ô mép thì chỉ dùng ô giữa. Nếu ô giữa là ảnh thật mà thiếu ô mép, game **không** trộn với ô mép tạm (tránh lệch màu).
- Chỉ có 1 ảnh nước tĩnh? Đặt tên `water.png`, game dùng nó làm 1 khung.

### 2. Vật thể (`assets/objects/`)

| File | Kích thước | Điểm gốc (chỗ đặt vào màn chơi) | Ghi chú |
|---|---|---|---|
| `spike.png` | 32 x 32 | **giữa-đáy** chạm đất | **Một** cái gai (0.5 đơn vị). Game lặp theo chiều ngang: khối gai rộng 1.5 đơn vị = 3 gai. Vùng chết thật nhỏ hơn hình 8 px mỗi bên |
| `checkpoint.png` | 64 x 96 | **giữa-đáy** = chân cột cờ | Cột cờ nằm giữa ảnh (x = 32), cờ bay sang phải |
| `goal.png` | 64 x 128 | **giữa-đáy** = chân cột cờ | Cờ đích, cao 2 đơn vị |

### 3. Nhân vật (`assets/player/`)

Tất cả các khung: **64 x 80**, nền trong suốt, nhân vật quay sang phải.

- **Điểm gốc = giữa-đáy ảnh = giữa hai bàn chân.** Lòng bàn chân chạm đúng **hàng pixel cuối cùng** của ảnh. Game đặt điểm này trùng đáy-giữa của khung va chạm.
- Khung va chạm thật là **40 x 56** px (0.625 x 0.875 đơn vị). Ảnh được phép to hơn (tóc, tay, mầm lá...) nhưng thân chính nên nằm gọn trong khoảng 40 x 56 ở giữa-đáy ảnh, để người chơi không thấy "chạm gai mà không chết" hay ngược lại. Bấm **F1** trong game để xem khung va chạm (viền hồng).

| Trạng thái | File | Số khung gợi ý | Tốc độ trong game | Lặp | Khi nào |
|---|---|---|---|---|---|
| `run` | `run_0.png`, `run_1.png`, ... | 6 (4–12 đều được) | 12 khung/giây | có | Chạy trên mặt đất |
| `jump` | `jump_0.png`, ... | 2 | 10 khung/giây | không, giữ khung cuối | Đang bay lên |
| `fall` | `fall_0.png`, ... | 2 | 8 khung/giây | có | Đang rơi xuống |
| `land` | `land_0.png`, ... | 2 | 16 khung/giây | không | Vừa chạm đất (bị bẹp xuống), xong thì chuyển sang `run` |
| `dead` | `dead_0.png`, ... | 2 | 6 khung/giây | có | Vừa chết, trước khi hồi sinh |

- Số khung **tuỳ ý**: game đếm số file có thật. Số thứ tự bắt đầu từ 0 hoặc 1 đều được, và nhận cả kiểu tên Blender tự đặt `run_0001.png`.
- Tốc độ và việc lặp chỉnh trong `ANIMATIONS` ở đầu file `player.py`.
- Nhân vật tự chạy 380 px/giây, chu kỳ chạy 6 khung ở 12 khung/giây = 0.5 giây = 3 đơn vị. Bước chân nên dài cỡ đó để không bị "trượt băng".
- Gợi ý vui: game điều khiển bằng **nhắm mắt**, nên khung `jump` cho nhân vật nhắm mắt (ảnh tạm đang làm vậy).

### 4. Nền parallax (`assets/background/`)

Ba lớp, vẽ từ xa đến gần. Mỗi lớp được **lặp theo chiều ngang** (mép trái phải khớp mép phải) và đặt **sát đáy màn hình**. Lớp càng xa cuộn càng chậm.

| File | Kích thước | Tốc độ cuộn so với camera | Ghi chú |
|---|---|---|---|
| `sky.png` | 1280 x 720 | 0.05 | Trời, mặt trời, mây. Được phép đặc (không trong suốt) |
| `mountains.png` | 1280 x 420 | 0.2 | Núi xa. Phần trên đỉnh núi trong suốt |
| `hills.png` | 1280 x 400 | 0.45 | Đồi, cây gần. Phần trên trong suốt |

- Chiều rộng có thể lớn hơn (VD 2560) cho đỡ lặp, chiều cao tuỳ ý (ảnh luôn căn đáy màn hình).
- Mặt đất trong màn chơi thường ở độ cao Z = 4 đến 5 đơn vị (y = 400–464 px tính từ trên màn hình), nên chân đồi nên nằm quanh y = 380–460 của màn hình để không bị đất che hết.
- Thêm/bớt lớp, đổi tốc độ: sửa `LAYERS` trong `background.py`.

## Thiết lập Blender để ra đúng 64 px / đơn vị

Áp dụng cho mọi ảnh. Ví dụ dưới đây cho **ô đất 64 x 64** (1 x 1 đơn vị).

1. **Camera** (chọn camera → tab Object Data, hình máy quay màu xanh):
   - `Type`: **Orthographic**
   - `Orthographic Scale` = **cạnh lớn hơn của ảnh (px) / 64**. Ô 64 x 64 → `1.0`. Nhân vật 64 x 80 → `1.25`. Nền 1280 x 720 → `20`.
   - `Sensor Fit`: **Auto** (Scale tính theo cạnh lớn hơn).
2. **Vị trí camera** (tab Object):
   - `Rotation`: X = **90°**, Y = 0°, Z = 0° (nhìn thẳng theo hướng +Y, thấy mặt phẳng X–Z).
   - `Location`: X, Z = **tâm của khung ảnh**; Y = -10 (đứng trước vật).
   - Ô đất chiếm X 0 → 1, Z 0 → 1: camera ở X = 0.5, Z = 0.5.
   - Nhân vật có gốc (origin) ở giữa hai bàn chân tại (0, 0, 0): camera ở X = 0, Z = 80 / 2 / 64 = **0.625**.
   - Cờ checkpoint gốc ở chân cột (0, 0, 0): camera ở X = 0, Z = 96 / 2 / 64 = **0.75**, scale 1.5.
   - Gai 32 x 32 chiếm X 0 → 0.5: camera ở X = 0.25, Z = 0.25, scale 0.5.
3. **Output Properties** (biểu tượng máy in):
   - `Resolution X / Y` = đúng kích thước trong bảng (VD 64 / 64), `%` = **100%**.
   - `File Format`: **PNG**, `Color`: **RGBA**, `Color Depth`: 8.
4. **Render Properties** (biểu tượng máy ảnh sau):
   - `Film` → bật **Transparent** (nền trong suốt).
   - `Film` → `Filter Size` khoảng 0.75–1.0 px cho viền nét.
   - `Color Management` → `View Transform`: **Standard** (mặc định AgX/Filmic làm màu nhạt đi so với lúc chọn).
5. **Ô ghép liền mạch**: dựng vật thể rộng hơn khung hình (hoặc dùng modifier **Array** 3 bản sao) rồi chỉ render bản ở giữa, để vân ở mép trái nối được với mép phải. Kiểm tra bằng cách đặt 3 ô cạnh nhau trong một phần mềm xem ảnh.
6. **Hoạt ảnh nhân vật**: làm mỗi trạng thái thành một Action riêng (VD `run` dài 6 khung). Đặt `Frame Start/End` theo Action đó, `Output` → đường dẫn `//render/player/run_`, rồi `Render → Render Animation`. Blender lưu `run_0001.png`, `run_0002.png`...; chép cả bộ vào `assets/player/`. **Không** di chuyển nhân vật theo trục X trong lúc chạy: chân giậm tại chỗ, game tự lo việc chạy sang phải.

## Kiểm tra sau khi thêm ảnh

```powershell
python main.py --no-eye
python test_assets.py
python tools/chup_man_hinh.py
```

- Trong game bấm **F1**: viền xanh là mặt đất thật, đỏ là vùng chết, hồng là nhân vật. Hình vẽ nên khớp các viền này.
- `test_assets.py` kiểm tra game vẫn chạy khi thiếu ảnh và dùng đúng ảnh thật khi có.
- `tools/chup_man_hinh.py` lưu ảnh chụp màn hình vào `screenshots/` và in thời gian vẽ một khung (phải dưới 16.7 ms để đạt 60 FPS).
