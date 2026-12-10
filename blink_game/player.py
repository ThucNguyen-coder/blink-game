# ============================================================
# player.py - NHÂN VẬT
# ------------------------------------------------------------
# Kiến thức trong file này:
#   - Tự chạy sang phải với tốc độ không đổi
#   - Trọng lực và nhảy
#   - Va chạm với mặt đất, tách riêng trục X và trục Y
#   - Jump buffer và coyote time (giải thích trong settings.py)
# ============================================================

import pygame

from settings import (PLAYER_W, PLAYER_H, RUN_SPEED, GRAVITY, JUMP_SPEED,
                      MAX_FALL_SPEED, JUMP_BUFFER, COYOTE_TIME)


class Player:
    def __init__(self, x, y):
        self.rect = pygame.Rect(0, 0, PLAYER_W, PLAYER_H)
        self.place(x, y)

    def place(self, x, y):
        """Đặt nhân vật với góc trên-trái ở (x, y), dùng khi bắt đầu và khi hồi sinh."""
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = RUN_SPEED, 0.0
        self.on_ground = False
        self.buffer_timer = 0.0   # còn bao lâu thì lệnh nhảy "đặt trước" hết hạn
        self.coyote_timer = 0.0   # còn bao lâu thì vẫn được nhảy sau khi rời mép
        self.sync_rect()

    def sync_rect(self):
        self.rect.x, self.rect.y = round(self.x), round(self.y)

    def update(self, dt, solids, jump_pressed):
        """Trả về True nếu khung hình này nhân vật vừa bật nhảy."""
        # --- 1. Bộ hẹn giờ cho jump buffer và coyote time ---
        self.buffer_timer = JUMP_BUFFER if jump_pressed else self.buffer_timer - dt
        self.coyote_timer = COYOTE_TIME if self.on_ground else self.coyote_timer - dt

        jumped = False
        if self.buffer_timer > 0 and self.coyote_timer > 0:
            self.vy = -JUMP_SPEED          # âm = đi lên (trục y hướng xuống)
            self.buffer_timer = self.coyote_timer = 0
            self.on_ground = False
            jumped = True

        # --- 2. Trọng lực ---
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)

        # --- 3. Di chuyển theo X rồi xử lý va chạm X ---
        # Tách 2 trục giúp biết va chạm từ hướng nào: X = đâm vào tường, Y = chạm đất/trần.
        self.x += self.vx * dt
        self.sync_rect()
        for s in solids:
            if self.rect.colliderect(s):
                self.rect.right = s.left    # chỉ chạy sang phải nên chỉ cần chặn bên phải
                self.x = self.rect.x

        # --- 4. Di chuyển theo Y rồi xử lý va chạm Y ---
        self.y += self.vy * dt
        self.sync_rect()
        self.on_ground = False
        for s in solids:
            if self.rect.colliderect(s):
                if self.vy > 0:             # đang rơi -> đáp xuống mặt đất
                    self.rect.bottom = s.top
                    self.on_ground = True
                elif self.vy < 0:           # đang bay lên -> cụng đầu
                    self.rect.top = s.bottom
                self.vy = 0
                self.y = self.rect.y

        return jumped

    def draw(self, screen, camera_x):
        r = self.rect.move(-camera_x, 0)
        pygame.draw.rect(screen, (50, 50, 70), r, border_radius=8)
        # Đôi mắt nhỏ để biết nhân vật quay mặt về hướng nào
        pygame.draw.circle(screen, (255, 255, 255), (r.right - 10, r.top + 16), 5)
        pygame.draw.circle(screen, (255, 255, 255), (r.right - 22, r.top + 16), 5)
