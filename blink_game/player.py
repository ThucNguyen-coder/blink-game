# ============================================================
# player.py - NHÂN VẬT
# ------------------------------------------------------------
# Kiến thức trong file này:
#   - Tự chạy sang phải với tốc độ không đổi
#   - Trọng lực và nhảy
#   - Va chạm với mặt đất, tách riêng trục X và trục Y
#   - Jump buffer và coyote time (giải thích trong settings.py)
#   - Hoạt ảnh theo trạng thái: run, jump, fall, land, dead
# ============================================================

import pygame

import assets

from settings import (PLAYER_W, PLAYER_H, RUN_SPEED, GRAVITY, JUMP_SPEED,
                      MAX_FALL_SPEED, JUMP_BUFFER, COYOTE_TIME)

# Hoạt ảnh: trạng thái -> (số khung mỗi giây, có lặp lại không).
# Ảnh đọc từ assets/player/<trạng thái>_<số>.png (xem assets/HUONG_DAN_ANH.md).
ANIMATIONS = {
    "run": (12, True),     # chạy trên mặt đất
    "jump": (10, False),   # đang bay lên (giữ khung cuối)
    "fall": (8, True),     # đang rơi xuống
    "land": (16, False),   # vừa chạm đất, chạy hết các khung rồi chuyển sang run
    "dead": (6, True),     # vừa chết (main.py báo qua draw(dead=True))
}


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
        # Hoạt ảnh (chỉ để vẽ, không ảnh hưởng vật lý)
        self.anim_state = "run"
        self.anim_time = 0.0
        self.just_placed = True   # khung đầu sau khi đặt: chưa tính là "vừa đáp đất"
        self.dead_since = None    # thời điểm (ms) bắt đầu vẽ hoạt ảnh chết

    def sync_rect(self):
        self.rect.x, self.rect.y = round(self.x), round(self.y)

    def update(self, dt, solids, jump_pressed):
        """Trả về True nếu khung hình này nhân vật vừa bật nhảy."""
        # --- 1. Bộ hẹn giờ cho jump buffer và coyote time ---
        self.buffer_timer = JUMP_BUFFER if jump_pressed else self.buffer_timer - dt
        self.coyote_timer = COYOTE_TIME if self.on_ground else self.coyote_timer - dt

        was_on_ground = self.on_ground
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

        self.update_animation(dt, jumped, was_on_ground)
        return jumped

    # ------------------------------------------------------------
    # Hoạt ảnh
    # ------------------------------------------------------------
    def update_animation(self, dt, jumped, was_on_ground):
        """Chọn trạng thái hoạt ảnh dựa trên kết quả vật lý của khung này."""
        if jumped:
            new = "jump"
        elif not self.on_ground:
            new = "jump" if self.vy < 0 else "fall"
        elif not was_on_ground and not self.just_placed:
            new = "land"
        elif self.anim_state == "land" and not self.anim_finished():
            new = "land"
        else:
            new = "run"
        self.just_placed = False

        if new != self.anim_state:
            self.anim_state, self.anim_time = new, 0.0
        self.anim_time += dt

    @staticmethod
    def anim_frames(state):
        return assets.frames(f"player/{state}")

    def anim_finished(self):
        fps, _ = ANIMATIONS[self.anim_state]
        return self.anim_time >= len(self.anim_frames(self.anim_state)) / fps

    def current_image(self, dead=False):
        """Khung ảnh cần vẽ lúc này."""
        if dead:
            now = pygame.time.get_ticks()
            if self.dead_since is None:
                self.dead_since = now
            state, t = "dead", (now - self.dead_since) / 1000
        else:
            self.dead_since = None
            state, t = self.anim_state, self.anim_time
        frames = self.anim_frames(state)
        fps, loop = ANIMATIONS[state]
        i = int(t * fps)
        i = i % len(frames) if loop else min(i, len(frames) - 1)
        return frames[i]

    def draw(self, screen, camera_x, dead=False):
        """Ảnh có thể lớn hơn hitbox 40x56: căn sao cho đáy-giữa ảnh trùng đáy-giữa hitbox
        (chân nhân vật chạm đúng mặt đất)."""
        img = self.current_image(dead)
        r = self.rect.move(-camera_x, 0)
        screen.blit(img, img.get_rect(midbottom=r.midbottom))
