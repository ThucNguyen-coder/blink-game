# ============================================================
# bullet.py - VIÊN ĐẠN
# ------------------------------------------------------------
# Đây là class đơn giản nhất, nên đọc file này TRƯỚC để hiểu
# cách một Sprite hoạt động.
#
# Một Sprite trong Pygame cần 2 thứ:
#   - self.image : hình ảnh để vẽ (một Surface)
#   - self.rect  : hình chữ nhật chứa vị trí + kích thước
#                  (dùng để vẽ và kiểm tra va chạm)
# ============================================================

import pygame
from settings import BULLET_SPEED, BULLET_COLOR


class Bullet(pygame.sprite.Sprite):   # kế thừa từ pygame.sprite.Sprite
    def __init__(self, x, y):
        super().__init__()  # gọi hàm khởi tạo của class cha (bắt buộc)

        # Tạo hình ảnh: một hình chữ nhật nhỏ 4x14 pixel màu vàng
        self.image = pygame.Surface((4, 14))
        self.image.fill(BULLET_COLOR)

        # Đặt viên đạn sao cho cạnh dưới-giữa nằm ở (x, y) - tức là mũi tàu
        self.rect = self.image.get_rect(midbottom=(x, y))

        # Lưu vị trí bằng số thực (float) để chuyển động mượt.
        # rect chỉ lưu được số nguyên, nếu cộng trực tiếp vào rect
        # với tốc độ nhỏ thì phần lẻ sẽ bị mất.
        self.y = float(self.rect.y)

    def update(self, dt):
        """Được gọi mỗi khung hình. dt = số giây trôi qua từ khung hình trước."""
        # Trục y hướng XUỐNG, nên muốn bay LÊN thì phải TRỪ y
        self.y -= BULLET_SPEED * dt
        self.rect.y = round(self.y)

        # Bay ra khỏi màn hình thì xóa đi cho đỡ tốn bộ nhớ
        if self.rect.bottom < 0:
            self.kill()   # kill() = xóa sprite khỏi mọi Group chứa nó
