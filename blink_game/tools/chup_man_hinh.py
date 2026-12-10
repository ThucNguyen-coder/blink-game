# ============================================================
# tools/chup_man_hinh.py - CHỤP ẢNH MÀN HÌNH GAME (KHÔNG MỞ CỬA SỔ)
# ------------------------------------------------------------
# Cách chạy (trong thư mục blink_game):
#     python tools/chup_man_hinh.py                 -> lưu vào screenshots/, tên bắt đầu "sau_"
#     python tools/chup_man_hinh.py truoc           -> tên bắt đầu "truoc_"
#
# Script cho bot (trong test_gameplay.py) tự chơi, dừng ở vài thời điểm
# để chụp màn hình, rồi đo thời gian vẽ trung bình một khung hình.
# Dùng để so sánh hình ảnh trước/sau khi đổi đồ hoạ.
# ============================================================

import os
import sys
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")   # không mở cửa sổ thật
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")   # không cần loa

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import pygame  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")   # in được chữ tiếng Việt trên mọi console

from settings import WIDTH, CAMERA_LEAD  # noqa: E402
from main import Game, DEFAULT_LEVEL  # noqa: E402
from test_gameplay import bot_wants_jump  # noqa: E402
from input_sources import JUMP  # noqa: E402

DT = 1 / 60


def step(game, seconds, use_bot=True):
    for _ in range(round(seconds / DT)):
        w = game.world
        actions = {JUMP} if use_bot and bot_wants_jump(w) else set()
        w.step(DT, actions)
        target = w.player.rect.x - CAMERA_LEAD
        game.camera_x = max(0, min(target, game.level.width - WIDTH))


def shoot(game, out_dir, name):
    game.draw()
    path = os.path.join(out_dir, name + ".png")
    pygame.image.save(game.screen, path)
    print("  đã lưu", os.path.relpath(path, BASE_DIR))


def measure_draw_ms(game, frames=300):
    """Thời gian trung bình để vẽ 1 khung (ms), gồm cả lúc nhân vật chạy."""
    start = time.perf_counter()
    for _ in range(frames):
        step(game, DT)
        game.draw()
    return (time.perf_counter() - start) * 1000 / frames


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else "sau"
    out_dir = os.path.join(BASE_DIR, "screenshots")
    os.makedirs(out_dir, exist_ok=True)

    g = Game(DEFAULT_LEVEL, use_eye=False)
    step(g, 0.5)
    shoot(g, out_dir, f"{prefix}_1_bat_dau")
    step(g, 1.45)                       # đang nhảy qua hố nước đầu tiên
    shoot(g, out_dir, f"{prefix}_2_nhay_qua_nuoc")
    step(g, 1.1)                        # gần cụm gai đầu + checkpoint
    shoot(g, out_dir, f"{prefix}_3_gai")
    g.debug = True
    shoot(g, out_dir, f"{prefix}_4_go_loi_F1")
    g.debug = False

    g2 = Game(DEFAULT_LEVEL, use_eye=False)   # không nhảy -> rơi xuống nước
    while g2.world.state != "dead":
        step(g2, DT, use_bot=False)
    step(g2, 0.05, use_bot=False)
    while int(g2.world.dead_timer * 10) % 2:   # main.py cho nhân vật nhấp nháy khi chết
        step(g2, DT, use_bot=False)
    shoot(g2, out_dir, f"{prefix}_5_chet")

    g3 = Game(DEFAULT_LEVEL, use_eye=False)
    measure_draw_ms(g3, 30)             # khởi động (nạp/tạo ảnh lần đầu)
    ms = measure_draw_ms(g3)
    print(f"  thời gian vẽ 1 khung: {ms:.2f} ms (60 FPS cần dưới 16.7 ms)")
    pygame.quit()


if __name__ == "__main__":
    main()
