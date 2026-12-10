# Space Shooter: Project học Pygame đầu tiên

Game bắn máy bay đơn giản, viết bằng Python + Pygame. Mọi hình ảnh đều vẽ bằng code nên **không cần file ảnh/âm thanh**, chạy được ngay.

## Cách chạy

```powershell
pip install pygame-ce
cd D:\Learn_Game_Develop\space_shooter
python main.py
```

**Điều khiển:** Mũi tên / WASD để di chuyển, giữ **Space** để bắn, **Esc** để thoát.

## Cấu trúc project

| File | Nội dung | Kiến thức chính |
|---|---|---|
| `settings.py` | Các hằng số: kích thước, màu, tốc độ… | Tách cấu hình ra riêng |
| `bullet.py` | Viên đạn | Sprite, `image`, `rect`, `kill()` |
| `enemy.py` | Kẻ địch | `random`, vẽ hình đa giác, Surface trong suốt |
| `player.py` | Tàu người chơi | Đọc bàn phím, `Vector2`, `normalize()`, bộ hẹn giờ |
| `main.py` | Game loop, menu, va chạm, điểm | Game loop, `dt`, state, Group, va chạm, JSON |

## Thứ tự nên đọc code

1. `settings.py`: biết game có những thông số gì
2. `bullet.py`: Sprite đơn giản nhất
3. `enemy.py`: Sprite có yếu tố ngẫu nhiên
4. `player.py`: Sprite nhận điều khiển từ bàn phím
5. `main.py`: đọc hàm `run()` ở cuối file **trước**, rồi mới đọc `handle_events()`, `update()`, `draw()`

## Khái niệm quan trọng nhất: Game Loop

```
while đang_chạy:
    dt = thời gian từ khung hình trước
    1. handle_events()  -> đọc bàn phím, chuột
    2. update(dt)       -> di chuyển, va chạm, tính điểm
    3. draw()           -> xóa màn hình, vẽ lại mọi thứ
```

Vòng lặp này chạy **60 lần mỗi giây**. Mọi game, dù là game lớn, đều dựa trên ý tưởng này.

## Bài tập (từ dễ đến khó)

Làm lần lượt. Mỗi bài chỉ cần sửa một ít code.

### Mức 1: Làm quen (chỉ sửa `settings.py`)
- [ ] Đổi màu tàu, màu đạn, màu kẻ địch
- [ ] Cho tàu bay nhanh hơn, bắn nhanh hơn
- [ ] Cho người chơi 5 mạng thay vì 3

### Mức 2: Sửa logic nhỏ
- [ ] Kẻ địch to cho nhiều điểm hơn, kẻ địch nhỏ cho ít điểm hơn (gợi ý: lưu `size` vào `self.size` trong `Enemy`)
- [ ] Bắn 3 viên đạn tỏa ra cùng lúc (gợi ý: `shoot()` trả về một list đạn)
- [ ] Trừ 5 điểm mỗi khi một kẻ địch lọt xuống đáy màn hình
- [ ] Nhấn **P** để tạm dừng game (gợi ý: thêm state `"paused"`)

### Mức 3: Tính năng mới
- [ ] Kẻ địch bay zíc zắc (gợi ý: `math.sin` theo thời gian để đổi `x`)
- [ ] Kẻ địch có máu: phải bắn 2–3 phát mới chết
- [ ] Vật phẩm (power-up) rơi ra: hồi mạng, bắn nhanh
- [ ] Hiệu ứng nổ khi kẻ địch chết (các hạt nhỏ bay ra rồi mờ dần)

### Mức 4: Dùng tài nguyên thật
- [ ] Thay hình vẽ bằng ảnh PNG (`pygame.image.load("ship.png").convert_alpha()`). Ảnh miễn phí có ở **kenney.nl**
- [ ] Thêm âm thanh bắn, nổ (`pygame.mixer.Sound`) và nhạc nền (`pygame.mixer.music`)
- [ ] Thêm boss xuất hiện mỗi 500 điểm

## Mẹo khi học
- Sửa một chút rồi **chạy thử ngay**, đừng sửa nhiều chỗ một lúc
- Dùng `print(...)` để xem giá trị biến khi không hiểu chuyện gì đang xảy ra
- Gặp lỗi: đọc **dòng cuối** của thông báo lỗi trước, nó cho biết lỗi gì và ở file/dòng nào
- Tài liệu Pygame: https://pyga.me/docs/
