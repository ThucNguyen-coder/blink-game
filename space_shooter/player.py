# ============================================================
# player.py - TÀU CỦA NGƯỜI CHƠI
# ------------------------------------------------------------
# Kiến thức trong file này:
#   - Đọc bàn phím liên tục bằng pygame.key.get_pressed()
#   - Dùng Vector2 để di chuyển (kể cả đi chéo)
#   - Hẹn giờ (timer) bằng cách trừ dt: hồi chiêu bắn, thời gian bất tử
# ============================================================

import pygame
from settings import (WIDTH, HEIGHT, PLAYER_COLOR, PLAYER_SPEED,
                      PLAYER_LIVES, SHOOT_COOLDOWN, INVINCIBLE_TIME)
from bullet import Bullet


class Player(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()

        # Vẽ con tàu hình tam giác lên một Surface trong suốt 40x44
        self.image = pygame.Surface((40, 44), pygame.SRCALPHA)
        pygame.draw.polygon(self.image, PLAYER_COLOR, [(20, 0), (40, 44), (20, 34), (0, 44)])
        # Buồng lái
        pygame.draw.circle(self.image, (200, 255, 255), (20, 22), 5)

        # Bắt đầu ở giữa, gần đáy màn hình
        self.rect = self.image.get_rect(midbottom=(WIDTH // 2, HEIGHT - 30))

        # Vị trí dạng Vector2 (số thực) - xem giải thích trong bullet.py
        self.pos = pygame.math.Vector2(self.rect.center)

        self.lives = PLAYER_LIVES
        self.shoot_timer = 0.0       # còn bao nhiêu giây nữa mới được bắn tiếp
        self.invincible_timer = 0.0  # còn bao nhiêu giây bất tử

    def update(self, dt):
        # ---- 1. Đọc phím để biết hướng di chuyển ----
        keys = pygame.key.get_pressed()
        direction = pygame.math.Vector2(0, 0)
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            direction.x -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            direction.x += 1
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            direction.y -= 1
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            direction.y += 1

        # Chuẩn hóa (normalize) để đi chéo không nhanh hơn đi thẳng.
        # Nếu không: đi chéo = căn(1² + 1²) ≈ 1.41 lần nhanh hơn!
        if direction.length() > 0:
            direction = direction.normalize()

        # ---- 2. Di chuyển: vị trí mới = vị trí cũ + hướng * tốc độ * thời gian ----
        self.pos += direction * PLAYER_SPEED * dt

        # ---- 3. Giữ tàu không bay ra ngoài màn hình ----
        half_w = self.rect.width / 2
        half_h = self.rect.height / 2
        self.pos.x = max(half_w, min(WIDTH - half_w, self.pos.x))
        self.pos.y = max(half_h, min(HEIGHT - half_h, self.pos.y))

        self.rect.center = (round(self.pos.x), round(self.pos.y))

        # ---- 4. Đếm ngược các bộ hẹn giờ ----
        self.shoot_timer -= dt
        self.invincible_timer -= dt

    def can_shoot(self):
        return self.shoot_timer <= 0

    def shoot(self):
        """Tạo và trả về một viên đạn mới ở mũi tàu."""
        self.shoot_timer = SHOOT_COOLDOWN
        return Bullet(self.rect.centerx, self.rect.top)

    def is_invincible(self):
        return self.invincible_timer > 0

    def hit(self):
        """Bị trúng đòn: mất 1 mạng và được bất tử một lúc."""
        self.lives -= 1
        self.invincible_timer = INVINCIBLE_TIME

    def draw(self, screen):
        # Khi bất tử thì nhấp nháy: cứ 0.1 giây ẩn/hiện xen kẽ
        if self.is_invincible() and int(self.invincible_timer * 10) % 2 == 0:
            return
        screen.blit(self.image, self.rect)
