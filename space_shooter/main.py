# ============================================================
# main.py - FILE CHÍNH, CHẠY GAME TỪ ĐÂY
# ------------------------------------------------------------
# Cách chạy:   python main.py
#
# Kiến thức trong file này:
#   - GAME LOOP: Xử lý input -> Cập nhật -> Vẽ, lặp lại 60 lần/giây
#   - Delta time (dt)
#   - Trạng thái game (state): "menu", "playing", "game_over"
#   - Sprite Group và kiểm tra va chạm
#   - Vẽ chữ lên màn hình
#   - Lưu / đọc điểm cao bằng file JSON
# ============================================================

import json
import os
import random
import sys

import pygame

from settings import *          # lấy tất cả hằng số trong settings.py
from player import Player
from enemy import Enemy

# Thư mục chứa file main.py (để lưu highscore.json đúng chỗ dù chạy từ đâu)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()

        # Nạp font hỗ trợ tiếng Việt (xem giải thích trong hàm load_font)
        self.font_big = self.load_font(48, bold=True)
        self.font = self.load_font(24)

        # Nền sao: mỗi ngôi sao là một list [x, y, tốc độ]
        self.stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT),
                       random.randint(20, 120)] for _ in range(80)]

        self.highscore = self.load_highscore()
        self.state = "menu"   # game bắt đầu ở màn hình menu
        self.running = True

    # ------------------------------------------------------------
    # Nạp font hiển thị được tiếng Việt có dấu
    # ------------------------------------------------------------
    def load_font(self, size, bold=False):
        # VÌ SAO KHÔNG DÙNG pygame.font.SysFont("arial")?
        # SysFont tự đoán file font theo tên. Trên một số máy nó chọn nhầm
        # "Arial Narrow" (ARIALN.TTF), font này thiếu chữ có dấu tiếng Việt
        # nên chữ như "ể", "ạ" bị hiện thành ô vuông.
        # Cách chắc chắn hơn: chỉ đích danh FILE font bằng pygame.font.Font(đường_dẫn).
        fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        if bold:
            candidates = ["arialbd.ttf", "segoeuib.ttf", "tahomabd.ttf"]
        else:
            candidates = ["arial.ttf", "segoeui.ttf", "tahoma.ttf"]

        # Thử lần lượt từng file, file nào tồn tại thì dùng
        for name in candidates:
            path = os.path.join(fonts_dir, name)
            if os.path.exists(path):
                return pygame.font.Font(path, size)

        # Không tìm thấy file nào (VD: chạy trên macOS/Linux) -> dùng font mặc định
        return pygame.font.Font(None, size)

    # ------------------------------------------------------------
    # Bắt đầu (hoặc chơi lại) một ván mới
    # ------------------------------------------------------------
    def new_game(self):
        self.player = Player()
        # Group = "danh sách" sprite, giúp update/vẽ/va chạm cả nhóm một lúc
        self.bullets = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.score = 0
        self.spawn_timer = 0.0
        self.state = "playing"

    # ------------------------------------------------------------
    # Lưu và đọc điểm cao
    # ------------------------------------------------------------
    def load_highscore(self):
        path = os.path.join(BASE_DIR, HIGHSCORE_FILE)
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f).get("highscore", 0)
        except (FileNotFoundError, json.JSONDecodeError):
            return 0   # chưa có file (lần chơi đầu) hoặc file hỏng -> 0 điểm

    def save_highscore(self):
        path = os.path.join(BASE_DIR, HIGHSCORE_FILE)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"highscore": self.highscore}, f)

    # ------------------------------------------------------------
    # BƯỚC 1 CỦA GAME LOOP: XỬ LÝ SỰ KIỆN (INPUT)
    # ------------------------------------------------------------
    def handle_events(self):
        # event.get() lấy ra mọi sự kiện xảy ra từ khung hình trước:
        # bấm phím, click chuột, bấm nút X đóng cửa sổ...
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:   # KEYDOWN = vừa nhấn phím (1 lần)
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    if self.state in ("menu", "game_over"):
                        self.new_game()

        # Bắn đạn: dùng get_pressed() để GIỮ phím Space là bắn liên tục
        if self.state == "playing":
            keys = pygame.key.get_pressed()
            if keys[pygame.K_SPACE] and self.player.can_shoot():
                self.bullets.add(self.player.shoot())

    # ------------------------------------------------------------
    # BƯỚC 2 CỦA GAME LOOP: CẬP NHẬT LOGIC
    # ------------------------------------------------------------
    def update(self, dt):
        # Sao luôn trôi, kể cả ở menu, cho đẹp
        for star in self.stars:
            star[1] += star[2] * dt
            if star[1] > HEIGHT:   # trôi hết thì quay lại phía trên
                star[0] = random.randint(0, WIDTH)
                star[1] = 0

        if self.state != "playing":
            return

        # Cập nhật mọi đối tượng (gọi hàm update(dt) của từng sprite)
        self.player.update(dt)
        self.bullets.update(dt)
        self.enemies.update(dt)

        # --- Sinh kẻ địch theo thời gian ---
        # Điểm càng cao thì kẻ địch sinh càng nhanh (game khó dần)
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.enemies.add(Enemy())
            self.spawn_timer = max(ENEMY_SPAWN_MIN_TIME,
                                   ENEMY_SPAWN_TIME - self.score / 1000)

        # --- Va chạm: đạn trúng kẻ địch ---
        # groupcollide trả về dict {kẻ_địch: [các viên đạn trúng nó]}
        # Hai tham số True, True = xóa cả kẻ địch lẫn viên đạn khi trúng
        hits = pygame.sprite.groupcollide(self.enemies, self.bullets, True, True)
        self.score += len(hits) * ENEMY_SCORE

        # --- Va chạm: kẻ địch đâm vào tàu ---
        if not self.player.is_invincible():
            # spritecollide: kiểm tra 1 sprite với cả 1 group
            crashed = pygame.sprite.spritecollide(self.player, self.enemies, True)
            if crashed:
                self.player.hit()
                if self.player.lives <= 0:
                    self.game_over()

    def game_over(self):
        self.state = "game_over"
        if self.score > self.highscore:
            self.highscore = self.score
            self.save_highscore()

    # ------------------------------------------------------------
    # BƯỚC 3 CỦA GAME LOOP: VẼ LÊN MÀN HÌNH
    # ------------------------------------------------------------
    def draw_text(self, text, font, y, color=TEXT_COLOR):
        """Hàm tiện ích: vẽ một dòng chữ căn giữa theo chiều ngang."""
        surface = font.render(text, True, color)   # True = khử răng cưa
        rect = surface.get_rect(center=(WIDTH // 2, y))
        self.screen.blit(surface, rect)

    def draw(self):
        # Luôn xóa màn hình bằng màu nền TRƯỚC, rồi vẽ đè mọi thứ lên
        self.screen.fill(BG_COLOR)

        for x, y, speed in self.stars:
            brightness = 80 + speed            # sao nhanh = sao gần = sáng hơn
            pygame.draw.circle(self.screen, (brightness,) * 3, (int(x), int(y)), 1)

        if self.state == "menu":
            self.draw_text("SPACE SHOOTER", self.font_big, HEIGHT // 3)
            self.draw_text("Mũi tên / WASD: di chuyển", self.font, HEIGHT // 2)
            self.draw_text("Giữ SPACE: bắn", self.font, HEIGHT // 2 + 35)
            self.draw_text("Nhấn SPACE để bắt đầu", self.font, HEIGHT // 2 + 110, BULLET_COLOR)
            self.draw_text(f"Điểm cao: {self.highscore}", self.font, HEIGHT - 60)

        elif self.state == "playing":
            self.bullets.draw(self.screen)   # Group tự vẽ image tại rect của mọi sprite
            self.enemies.draw(self.screen)
            self.player.draw(self.screen)
            # Thông tin góc trên
            score_surf = self.font.render(f"Điểm: {self.score}", True, TEXT_COLOR)
            lives_surf = self.font.render(f"Mạng: {self.player.lives}", True, TEXT_COLOR)
            self.screen.blit(score_surf, (10, 10))
            self.screen.blit(lives_surf, (WIDTH - lives_surf.get_width() - 10, 10))

        elif self.state == "game_over":
            self.draw_text("GAME OVER", self.font_big, HEIGHT // 3, ENEMY_COLOR)
            self.draw_text(f"Điểm: {self.score}", self.font, HEIGHT // 2)
            self.draw_text(f"Điểm cao: {self.highscore}", self.font, HEIGHT // 2 + 35)
            self.draw_text("Nhấn SPACE để chơi lại", self.font, HEIGHT // 2 + 110, BULLET_COLOR)

        # Đưa mọi thứ vừa vẽ lên màn hình thật
        pygame.display.flip()

    # ------------------------------------------------------------
    # GAME LOOP - TRÁI TIM CỦA MỌI GAME
    # ------------------------------------------------------------
    def run(self):
        while self.running:
            # clock.tick(FPS) chờ cho đủ 1/60 giây, trả về số MILI-giây đã trôi qua.
            # Chia 1000 để đổi ra GIÂY -> đây chính là dt (delta time).
            dt = self.clock.tick(FPS) / 1000

            self.handle_events()   # 1. Input
            self.update(dt)        # 2. Logic
            self.draw()            # 3. Vẽ

        pygame.quit()
        sys.exit()


# Chỉ chạy game khi file này được chạy trực tiếp (python main.py),
# không chạy khi file bị import từ file khác.
if __name__ == "__main__":
    Game().run()
