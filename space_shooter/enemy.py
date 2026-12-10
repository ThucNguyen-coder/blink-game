# ============================================================
# enemy.py - KẺ ĐỊCH
# ------------------------------------------------------------
# Kẻ địch xuất hiện ở vị trí ngẫu nhiên phía trên màn hình
# và bay thẳng xuống với tốc độ ngẫu nhiên.
# ============================================================

import random
import pygame
from settings import WIDTH, HEIGHT, ENEMY_COLOR, ENEMY_MIN_SPEED, ENEMY_MAX_SPEED


class Enemy(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()

        # Kích thước ngẫu nhiên từ 28 đến 48 pixel
        size = random.randint(28, 48)

        # SRCALPHA = Surface có nền trong suốt, để vẽ hình không phải chữ nhật
        self.image = pygame.Surface((size, size), pygame.SRCALPHA)

        # Vẽ hình thoi (4 đỉnh: trên, phải, dưới, trái)
        half = size // 2
        points = [(half, 0), (size, half), (half, size), (0, half)]
        pygame.draw.polygon(self.image, ENEMY_COLOR, points)
        # Vẽ thêm "con mắt" ở giữa cho sinh động
        pygame.draw.circle(self.image, (60, 0, 0), (half, half), size // 6)

        # Vị trí x ngẫu nhiên, y nằm phía trên màn hình (âm) để trượt vào từ từ
        x = random.randint(half, WIDTH - half)
        self.rect = self.image.get_rect(center=(x, -size))

        self.y = float(self.rect.y)
        self.speed = random.randint(ENEMY_MIN_SPEED, ENEMY_MAX_SPEED)

    def update(self, dt):
        self.y += self.speed * dt   # cộng y = đi xuống
        self.rect.y = round(self.y)

        # Ra khỏi đáy màn hình thì xóa
        if self.rect.top > HEIGHT:
            self.kill()
