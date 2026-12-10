# ============================================================
# world.py - LUẬT CHƠI (KHÔNG VẼ GÌ CẢ)
# ------------------------------------------------------------
# World giữ màn chơi + nhân vật + trạng thái (đang chơi, vừa chết, qua màn).
# File này KHÔNG dùng cửa sổ hay bàn phím: nó chỉ nhận "hành động"
# và thời gian, rồi trả về các sự kiện đã xảy ra.
#
# Nhờ tách riêng như vậy:
#   - main.py lo phần nhìn và nghe (vẽ, âm thanh, hiệu ứng theo sự kiện)
#   - test_gameplay.py cho một "bot" tự chơi để kiểm tra màn chơi qua được
# ============================================================

from settings import HEIGHT, PLAYER_W, PLAYER_H, DEATH_PAUSE, FALL_DEATH_MARGIN
from player import Player
from input_sources import JUMP

# Các sự kiện World trả về (main.py dùng để phát âm thanh, hiệu ứng...)
EV_JUMP = "jump"
EV_DEATH = "death"
EV_RESPAWN = "respawn"
EV_CHECKPOINT = "checkpoint"
EV_COMPLETE = "complete"


class World:
    def __init__(self, level):
        self.level = level
        self.restart()

    def restart(self):
        self.respawn_point = self.spawn_from(self.level.start)
        self.player = Player(*self.respawn_point)
        self.state = "playing"        # "playing" | "dead" | "complete"
        self.dead_timer = 0.0
        self.deaths = 0
        self.elapsed = 0.0
        self.reached = set()          # các checkpoint đã chạm (lưu theo vị trí)

    @staticmethod
    def spawn_from(marker):
        """Đặt nhân vật đứng trên đáy của khối đánh dấu (start / checkpoint)."""
        return marker.centerx - PLAYER_W // 2, marker.bottom - PLAYER_H

    def step(self, dt, actions):
        """Tiến thêm dt giây. actions: set hành động, VD {"jump"}. Trả về list sự kiện."""
        events = []

        if self.state == "complete":
            return events

        if self.state == "dead":
            self.dead_timer -= dt
            if self.dead_timer <= 0:
                self.player.place(*self.respawn_point)
                self.state = "playing"
                events.append(EV_RESPAWN)
            return events

        self.elapsed += dt
        p = self.player
        if p.update(dt, self.level.solids, JUMP in actions):
            events.append(EV_JUMP)

        # --- Checkpoint ---
        for cp in self.level.checkpoints:
            if p.rect.colliderect(cp) and cp.topleft not in self.reached:
                self.reached.add(cp.topleft)
                self.respawn_point = self.spawn_from(cp)
                events.append(EV_CHECKPOINT)

        # --- Chết: chạm nước/gai, hoặc rơi khỏi màn hình ---
        hit_hazard = p.rect.collidelist(self.level.hazards) != -1
        fell = p.rect.top > HEIGHT + FALL_DEATH_MARGIN
        if hit_hazard or fell:
            self.state = "dead"
            self.dead_timer = DEATH_PAUSE
            self.deaths += 1
            events.append(EV_DEATH)
            return events

        # --- Đích ---
        if p.rect.colliderect(self.level.goal):
            self.state = "complete"
            events.append(EV_COMPLETE)

        return events
