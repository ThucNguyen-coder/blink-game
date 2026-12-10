# ============================================================
# main.py - CHẠY GAME
# ------------------------------------------------------------
# Cách chạy:   python main.py                    (điều khiển bằng mắt + bàn phím)
#              python main.py --no-eye           (chỉ bàn phím)
#              python main.py levels/abc.json    (màn khác)
#
# Phím: Space/W/↑ nhảy · C hiệu chỉnh lại mắt · K tắt mắt, chơi bằng phím
#       R chơi lại màn · F1 gỡ lỗi · Esc thoát
#
# File này lo phần NHÌN: cửa sổ, camera, vẽ, chữ, và các màn hình
# (hiệu chỉnh, tạm dừng). Luật chơi nằm trong world.py.
# ============================================================

import os
import sys

import pygame

from settings import (WIDTH, HEIGHT, FPS, TITLE, SKY, TEXT_COLOR, CAMERA_LEAD,
                      EYE_ENABLED, EYE_PAUSE_WHEN_NO_FACE, NO_FACE_GRACE)
from level import Level
from world import World, EV_DEATH, EV_CHECKPOINT, EV_COMPLETE
from input_sources import InputManager, KeyboardInput
from calibration import Calibration, make_beep, DONE, FAILED

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LEVEL = os.path.join(BASE_DIR, "levels", "level_01.json")

WHITE = (240, 240, 240)
GREEN = (80, 220, 120)
RED = (255, 90, 90)
YELLOW = (255, 220, 90)
BLUE = (80, 170, 255)


def load_font(size, bold=False):
    """Font hỗ trợ tiếng Việt (giải thích trong space_shooter/main.py)."""
    fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    names = ["arialbd.ttf", "segoeuib.ttf"] if bold else ["arial.ttf", "segoeui.ttf"]
    for name in names:
        path = os.path.join(fonts_dir, name)
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Game:
    def __init__(self, level_path, use_eye=EYE_ENABLED, eye=None):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font_small = load_font(17)
        self.font = load_font(22)
        self.font_big = load_font(52, bold=True)
        self.beep_high = make_beep(880, 0.15)
        self.beep_low = make_beep(440, 0.3)

        self.level = Level(level_path)
        self.world = World(self.level)
        self.keyboard = KeyboardInput()
        self.input = InputManager([self.keyboard])

        self.camera_x = 0.0
        self.debug = False
        self.message, self.message_timer = "", 0.0
        self.running = True

        # --- Mắt ---
        # mode: "calibrating" | "calib_failed" | "playing"
        self.eye = None
        self.calibration = None
        self.mode = "playing"
        if use_eye:
            try:
                if eye is None:
                    from eye_input import EyeInput   # chỉ nạp MediaPipe khi thật sự dùng mắt
                    eye = EyeInput()
                self.eye = eye
                self.input.sources.append(eye)
                self.start_calibration()
            except Exception as e:
                print("Không bật được điều khiển bằng mắt:", e)
                self.show_message("Không bật được webcam, chơi bằng bàn phím", 4)

    # ------------------------------------------------------------
    # Mắt: hiệu chỉnh, tắt, tạm dừng khi mất mặt
    # ------------------------------------------------------------
    def start_calibration(self):
        self.calibration = Calibration(self.eye, self.beep_high, self.beep_low)
        self.mode = "calibrating"

    def disable_eye(self):
        if self.eye:
            self.input.sources.remove(self.eye)
            self.eye.close()
            self.eye = None
        self.mode = "playing"
        self.show_message("Đã tắt điều khiển bằng mắt, chơi bằng bàn phím")

    def face_missing(self, snap):
        return (self.eye is not None and EYE_PAUSE_WHEN_NO_FACE
                and snap is not None and snap["no_face_for"] > NO_FACE_GRACE)

    # ------------------------------------------------------------
    def handle_system_keys(self, events):
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.running = False
                elif e.key == pygame.K_r and self.mode == "playing":
                    self.world.restart()
                elif e.key == pygame.K_F1:
                    self.debug = not self.debug
                elif e.key == pygame.K_c and self.eye and self.mode == "playing":
                    self.start_calibration()
                elif e.key == pygame.K_RETURN and self.mode == "calib_failed":
                    self.start_calibration()
                elif e.key == pygame.K_k and self.eye:
                    self.disable_eye()

    def update(self, dt):
        events = pygame.event.get()
        self.handle_system_keys(events)
        self.message_timer -= dt

        if self.eye and self.eye.error:
            self.show_message(f"Lỗi webcam: {self.eye.error}", 5)
            self.disable_eye()

        if self.mode == "calibrating":
            result = self.calibration.update(dt)
            if result == DONE:
                self.mode = "playing"
                self.show_message("Hiệu chỉnh xong! Nhắm mắt để nhảy", 2.5)
            elif result == FAILED:
                self.mode = "calib_failed"
            return
        if self.mode == "calib_failed":
            return

        actions = self.input.poll(events)
        snap = self.eye.snapshot() if self.eye else None
        if self.face_missing(snap):
            return      # tạm dừng: không cho world chạy

        for ev in self.world.step(dt, actions):
            # Chỗ để gắn âm thanh / hiệu ứng sau này
            if ev == EV_CHECKPOINT:
                self.show_message("Đã lưu điểm hồi sinh")
            elif ev == EV_DEATH:
                self.show_message("Ối!")
            elif ev == EV_COMPLETE:
                self.show_message("")

        target = self.world.player.rect.x - CAMERA_LEAD
        self.camera_x = max(0, min(target, self.level.width - WIDTH))

    def show_message(self, text, seconds=1.2):
        self.message, self.message_timer = text, seconds

    # ------------------------------------------------------------
    # Vẽ
    # ------------------------------------------------------------
    def text(self, s, font, pos, center=False, color=TEXT_COLOR):
        surf = font.render(s, True, color)
        rect = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
        self.screen.blit(surf, rect)

    def dim(self, alpha=170):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((0, 0, 0, alpha))
        self.screen.blit(shade, (0, 0))

    def draw_eye_panel(self, snap, x, y, scale=1.0):
        """Khung webcam nhỏ + 2 thanh chỉ số mắt + thanh 'nhắm lâu'."""
        from eye_input import PREVIEW_W, PREVIEW_H
        w, h = int(PREVIEW_W * scale), int(PREVIEW_H * scale)
        pygame.draw.rect(self.screen, (20, 20, 30), (x - 6, y - 6, w + 66, h + 40), border_radius=10)
        if snap["preview"]:
            img = pygame.image.frombuffer(snap["preview"], (PREVIEW_W, PREVIEW_H), "RGB")
            self.screen.blit(pygame.transform.smoothscale(img, (w, h)), (x, y))
        pygame.draw.rect(self.screen, GREEN if snap["face_found"] else RED, (x, y, w, h), 2)

        # Hai thanh dọc: mắt trái, mắt phải (ảnh đã lật gương nên trái ở bên trái)
        for i, key in enumerate(("left", "right")):
            bx = x + w + 12 + i * 24
            pygame.draw.rect(self.screen, (60, 60, 80), (bx, y, 16, h), border_radius=4)
            fill = int(h * min(snap[key], 1.0))
            color = RED if snap["closed"][i] else GREEN
            pygame.draw.rect(self.screen, color, (bx, y + h - fill, 16, fill), border_radius=4)
            for thr, c in ((snap["close_thr"][i], RED), (snap["open_thr"][i], YELLOW)):
                ty = y + h - int(h * thr)
                pygame.draw.line(self.screen, c, (bx - 3, ty), (bx + 19, ty), 2)

        # Thanh "nhắm lâu": đầy = đủ 0.3 giây = nhảy
        pygame.draw.rect(self.screen, (60, 60, 80), (x, y + h + 10, w, 12), border_radius=6)
        pygame.draw.rect(self.screen, BLUE, (x, y + h + 10, int(w * snap["hold"]), 12), border_radius=6)

    def draw_calibration(self, snap):
        self.dim()
        c = self.calibration
        self.text("HIỆU CHỈNH MẮT", self.font_big, (WIDTH // 2, 110), center=True, color=WHITE)
        if snap:
            self.draw_eye_panel(snap, WIDTH // 2 - 175, 170, scale=1.6)
        if self.mode == "calibrating":
            self.text(c.instruction, self.font, (WIDTH // 2, 480), center=True, color=YELLOW)
            pygame.draw.rect(self.screen, (80, 80, 100), (WIDTH // 2 - 200, 520, 400, 12), border_radius=6)
            pygame.draw.rect(self.screen, YELLOW, (WIDTH // 2 - 200, 520, int(400 * c.progress), 12),
                             border_radius=6)
        else:
            self.text("Hiệu chỉnh chưa thành công", self.font, (WIDTH // 2, 480), center=True, color=RED)
            self.text(c.result_text, self.font, (WIDTH // 2, 515), center=True, color=WHITE)
            self.text("Enter: thử lại      K: chơi bằng bàn phím", self.font,
                      (WIDTH // 2, 570), center=True, color=WHITE)

    def draw(self):
        w = self.world
        cam = int(self.camera_x)
        snap = self.eye.snapshot() if self.eye else None

        self.screen.fill(SKY)
        self.level.draw(self.screen, cam, self.debug)
        if w.state != "dead" or int(w.dead_timer * 10) % 2 == 0:   # nhấp nháy khi chết
            w.player.draw(self.screen, cam, dead=w.state == "dead")

        # Thông tin góc trên
        self.text(f"Thời gian: {w.elapsed:5.1f}s    Số lần chết: {w.deaths}", self.font, (20, 16))
        progress = min(1.0, w.player.rect.right / self.level.goal.left)
        pygame.draw.rect(self.screen, (255, 255, 255), (20, 50, 300, 10), border_radius=5)
        pygame.draw.rect(self.screen, (240, 70, 70), (20, 50, int(300 * progress), 10), border_radius=5)
        keys = ("Nhắm mắt / Space: nhảy   C: hiệu chỉnh   K: tắt mắt   R: chơi lại   Esc: thoát"
                if self.eye else "Space: nhảy   R: chơi lại   F1: gỡ lỗi   Esc: thoát")
        self.text(keys, self.font_small, (WIDTH - 20 - self.font_small.size(keys)[0], 20))

        if self.message_timer > 0 and self.message:
            self.text(self.message, self.font, (WIDTH // 2, 120), center=True)

        if w.state == "complete":
            self.text("QUA MÀN!", self.font_big, (WIDTH // 2, HEIGHT // 3), center=True)
            self.text(f"{w.elapsed:.1f} giây, chết {w.deaths} lần. Nhấn R để chơi lại",
                      self.font, (WIDTH // 2, HEIGHT // 3 + 60), center=True)

        if self.debug:
            p = w.player
            pygame.draw.rect(self.screen, (255, 0, 255), p.rect.move(-cam, 0), 1)
            info = (f"FPS {self.clock.get_fps():.0f} | x={p.rect.x} y={p.rect.y} "
                    f"vy={p.vy:.0f} chạm đất={p.on_ground} | buffer={max(p.buffer_timer, 0):.2f} "
                    f"coyote={max(p.coyote_timer, 0):.2f}")
            self.text(info, self.font, (20, HEIGHT - 36), color=(255, 255, 255))

        # Khung webcam ở góc TRÊN bên phải: chỗ chỉ có trời. Đặt ở dưới sẽ che mất
        # phần đường phía trước, đúng nơi hố và gai sắp xuất hiện.
        if snap and self.mode == "playing":
            self.draw_eye_panel(snap, WIDTH - 270, 56)
            if self.face_missing(snap):
                self.dim(140)
                self.text("Không thấy khuôn mặt", self.font_big, (WIDTH // 2, HEIGHT // 2 - 30),
                          center=True, color=WHITE)
                self.text("Game tạm dừng. Nhìn vào webcam để chơi tiếp", self.font,
                          (WIDTH // 2, HEIGHT // 2 + 30), center=True, color=WHITE)

        if self.mode in ("calibrating", "calib_failed"):
            self.draw_calibration(snap)

        pygame.display.flip()

    def run(self):
        while self.running:
            # Giới hạn dt để khi kéo cửa sổ (game bị đứng hình) nhân vật không "xuyên tường"
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            self.update(dt)
            self.draw()
        self.input.close()
        pygame.quit()


if __name__ == "__main__":
    args = sys.argv[1:]
    use_eye = EYE_ENABLED and "--no-eye" not in args
    paths = [a for a in args if not a.startswith("--")]
    Game(paths[0] if paths else DEFAULT_LEVEL, use_eye=use_eye).run()
