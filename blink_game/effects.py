# ============================================================
# effects.py - HIỆU ỨNG HÌNH ẢNH NHỎ
# ------------------------------------------------------------
#   - Hạt (particle): bụi khi nhảy / tiếp đất, bọt nước khi rơi xuống nước
#   - Rung màn hình nhẹ khi chết
#   - Chữ nổi bay lên (VD khi chạm checkpoint)
#
# Hiệu ứng chỉ để NHÌN, không ảnh hưởng luật chơi. PlayScene gọi các hàm
# dust(), splash()... khi world.step trả về sự kiện tương ứng.
# Toạ độ hạt là toạ độ TRONG MÀN CHƠI (chưa trừ camera), lúc vẽ mới trừ.
# ============================================================

import math
import random

import pygame


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color", "gravity")

    def __init__(self, x, y, vx, vy, life, size, color, gravity):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.size, self.color, self.gravity = size, color, gravity


class FloatingText:
    def __init__(self, text, x, y, color, life=1.2):
        self.text, self.x, self.y, self.color = text, x, y, color
        self.life = self.max_life = life


class Effects:
    def __init__(self, font=None, seed=None):
        self.particles = []
        self.texts = []
        self.font = font
        self.shake_time = 0.0
        self.shake_strength = 0.0
        self.rng = random.Random(seed)

    def clear(self):
        self.particles.clear()
        self.texts.clear()
        self.shake_time = 0.0

    # ------------------------------------------------------------
    # Tạo hiệu ứng
    # ------------------------------------------------------------
    def dust(self, x, y, count=8, color=(200, 180, 150)):
        """Bụi bay ra hai bên chân (x, y = điểm giữa đáy nhân vật)."""
        r = self.rng
        for _ in range(count):
            self.particles.append(Particle(
                x + r.uniform(-12, 12), y - 2,
                r.uniform(-120, 120), r.uniform(-90, -20),
                r.uniform(0.25, 0.45), r.uniform(3, 6), color, 300))

    def splash(self, x, y, count=22):
        """Bọt nước bắn lên (x, y = chỗ nhân vật chạm mặt nước)."""
        r = self.rng
        for _ in range(count):
            angle = r.uniform(math.pi * 1.15, math.pi * 1.85)    # hướng lên trên
            speed = r.uniform(180, 420)
            color = r.choice([(200, 235, 255), (120, 200, 250), (255, 255, 255)])
            self.particles.append(Particle(
                x + r.uniform(-14, 14), y,
                math.cos(angle) * speed, math.sin(angle) * speed,
                r.uniform(0.5, 0.9), r.uniform(3, 7), color, 1100))

    def burst(self, x, y, color, count=16):
        """Mảnh văng tứ phía (chết vì gai, qua màn)."""
        r = self.rng
        for _ in range(count):
            angle = r.uniform(0, 2 * math.pi)
            speed = r.uniform(100, 320)
            self.particles.append(Particle(
                x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                r.uniform(0.4, 0.8), r.uniform(3, 6), color, 600))

    def shake(self, strength=8, duration=0.3):
        self.shake_strength = max(self.shake_strength if self.shake_time > 0 else 0, strength)
        self.shake_time = max(self.shake_time, duration)

    def float_text(self, text, x, y, color=(255, 230, 90)):
        self.texts.append(FloatingText(text, x, y, color))

    # ------------------------------------------------------------
    def update(self, dt):
        for p in self.particles:
            p.life -= dt
            p.vy += p.gravity * dt
            p.x += p.vx * dt
            p.y += p.vy * dt
        self.particles = [p for p in self.particles if p.life > 0]

        for t in self.texts:
            t.life -= dt
            t.y -= 50 * dt          # bay lên từ từ
        self.texts = [t for t in self.texts if t.life > 0]

        self.shake_time = max(0.0, self.shake_time - dt)

    def shake_offset(self):
        """Độ lệch (dx, dy) để vẽ màn chơi, nhỏ dần về 0."""
        if self.shake_time <= 0:
            return 0, 0
        s = self.shake_strength * min(1.0, self.shake_time / 0.3)
        return round(self.rng.uniform(-s, s)), round(self.rng.uniform(-s, s))

    def draw(self, screen, camera_x):
        for p in self.particles:
            size = max(1, round(p.size * p.life / p.max_life + 1))
            pygame.draw.circle(screen, p.color, (round(p.x - camera_x), round(p.y)), size)

        if self.font is None:
            return
        for t in self.texts:
            alpha = max(0, min(255, int(255 * t.life / t.max_life * 1.5)))
            surf = self.font.render(t.text, True, t.color)
            outline = self.font.render(t.text, True, (30, 30, 40))
            surf.set_alpha(alpha)
            outline.set_alpha(alpha)
            rect = surf.get_rect(center=(round(t.x - camera_x), round(t.y)))
            screen.blit(outline, rect.move(2, 2))
            screen.blit(surf, rect)
