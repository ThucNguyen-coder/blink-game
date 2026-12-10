# ============================================================
# tools/make_placeholder_assets.py - XUẤT ẢNH TẠM RA FILE PNG
# ------------------------------------------------------------
# Cách chạy (trong thư mục blink_game):
#     python tools/make_placeholder_assets.py              -> xuất vào assets/_mau/
#     python tools/make_placeholder_assets.py thu_muc_khac
#
# Game tự vẽ ảnh tạm bằng code khi thiếu file thật (xem assets.py).
# Script này lưu các ảnh tạm đó thành PNG để Dev 2 mở ra xem:
# đúng tên file, đúng kích thước, chỗ nào trong suốt, chân nhân vật nằm đâu...
# rồi render ảnh thật từ Blender theo đúng mẫu.
#
# Thư mục assets/_mau/ KHÔNG được game đọc. Muốn game dùng ảnh nào thì
# đặt ảnh đó vào assets/<thư mục con>/ đúng tên (VD assets/tiles/ground.png).
# ============================================================

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import pygame  # noqa: E402

import assets  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def export(out_dir, verbose=True):
    pygame.init()
    files = {rel: make() for rel, make in assets.PLACEHOLDERS.items()}
    for prefix, (count, make) in assets.ANIMATED_PLACEHOLDERS.items():
        for i in range(count):
            files[f"{prefix}_{i}.png"] = make(i, count)

    for rel, surf in sorted(files.items()):
        path = os.path.join(out_dir, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        pygame.image.save(surf, path)
        w, h = surf.get_size()
        if verbose:
            print(f"  {rel:32s} {w:4d} x {h:<4d}")
    if verbose:
        print(f"\nĐã xuất {len(files)} ảnh vào {out_dir}")


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE_DIR, "assets", "_mau")
    export(os.path.abspath(target))
    pygame.quit()
