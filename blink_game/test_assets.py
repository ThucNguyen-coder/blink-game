# ============================================================
# test_assets.py - KIỂM THỬ PHẦN ẢNH (KHÔNG MỞ CỬA SỔ)
# ------------------------------------------------------------
# Cách chạy:   python test_assets.py
#
# Kiểm tra:
#   - thư mục assets/ trống: game vẫn vẽ được bằng ảnh tạm
#   - có file PNG thật: game dùng file thật (ô đất, khung nhân vật, nền)
#   - nhân vật đổi trạng thái hoạt ảnh đúng: run -> jump -> fall -> land -> run, dead
#   - nền parallax cuộn chậm hơn camera, nước có sóng chuyển động
#   - F1 vẫn hiện khung va chạm
#   - vẽ 1 khung đủ nhanh cho 60 FPS
# Mỗi bài dùng một thư mục ảnh tạm thời riêng, không đụng vào assets/ thật.
# ============================================================

import atexit
import os
import shutil
import sys
import tempfile
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

import assets  # noqa: E402
from background import ParallaxBackground  # noqa: E402
from level import Level  # noqa: E402
from world import World  # noqa: E402
from input_sources import JUMP  # noqa: E402
from settings import WIDTH, HEIGHT, PLAYER_W, PLAYER_H  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVEL_PATH = os.path.join(BASE_DIR, "levels", "level_01.json")
DT = 1 / 60
MAGENTA = (255, 0, 255, 255)

pygame.init()
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))


_temp_dirs = []
atexit.register(lambda: [shutil.rmtree(d, ignore_errors=True) for d in _temp_dirs])


def fresh_dir():
    """Thư mục ảnh trống mới, và bảo assets.py dùng nó."""
    d = tempfile.mkdtemp(prefix="blink_assets_")
    _temp_dirs.append(d)
    assets.set_asset_dir(d)
    return d


def save_png(folder, rel, size, color):
    path = os.path.join(folder, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    pygame.image.save(surf, path)


def step(world, n=1, jump=False):
    for _ in range(n):
        world.step(DT, {JUMP} if jump else set())


# ------------------------------------------------------------
def test_empty_assets_dir_uses_placeholders():
    fresh_dir()
    for rel, _ in assets.PLACEHOLDERS.items():
        assert not assets.has_file(rel)
        assert assets.image(rel).get_width() > 0, rel
    for prefix, (count, _) in assets.ANIMATED_PLACEHOLDERS.items():
        assert len(assets.frames(prefix)) == count, prefix
    assert assets.image("tiles/ground.png").get_size() == (64, 64)
    assert assets.image("tiles/grass.png").get_size() == (64, 32)
    assert assets.frames("player/run")[0].get_size() == (64, 80)

    # Vẽ trọn một khung hình không lỗi
    w = World(Level(LEVEL_PATH))
    step(w, 30)
    w.level.draw(SCREEN, 0)
    w.player.draw(SCREEN, 0)
    w.player.draw(SCREEN, 0, dead=True)


def test_real_ground_tile_is_used():
    d = fresh_dir()
    save_png(d, "tiles/ground.png", (64, 64), MAGENTA)
    assert assets.has_file("tiles/ground.png")
    mid, left, right = assets.tile_set("ground")
    assert left is None and right is None, "ô giữa thật thì không được trộn mép tạm"
    lv = Level(LEVEL_PATH)
    SCREEN.fill((0, 0, 0))
    lv.draw(SCREEN, 0)
    ground = next(o for o in lv.objects if o.name == "ground_01").rect
    assert SCREEN.get_at((300, ground.top + 100)) == MAGENTA


def test_edge_tiles_go_on_first_and_last_column():
    d = fresh_dir()
    save_png(d, "tiles/ground.png", (64, 64), (100, 100, 100, 255))
    save_png(d, "tiles/ground_left.png", (64, 64), (255, 0, 0, 255))
    save_png(d, "tiles/ground_right.png", (64, 64), (0, 0, 255, 255))
    lv = Level(LEVEL_PATH)
    water = next(o for o in lv.objects if o.name == "water_03").rect   # rộng 3.5 đơn vị
    ground = next(o for o in lv.objects if o.name == "ground_04").rect
    SCREEN.fill((0, 0, 0))
    cam = ground.left - 100
    lv.draw(SCREEN, cam)
    y = ground.top + 100
    assert SCREEN.get_at((ground.left - cam + 10, y))[:3] == (255, 0, 0)
    assert SCREEN.get_at((ground.left - cam + 200, y))[:3] == (100, 100, 100)
    assert water.width == 224   # khối rộng lẻ: ô mép phải vẫn phải sát mép phải
    g3 = next(o for o in lv.objects if o.name == "ground_03").rect
    cam = g3.right - 600
    SCREEN.fill((0, 0, 0))
    lv.draw(SCREEN, cam)
    assert SCREEN.get_at((g3.right - cam - 5, g3.top + 100))[:3] == (0, 0, 255)


def test_real_player_frames_sorted_by_number():
    d = fresh_dir()
    # Tên kiểu Blender, và số 10 phải đứng SAU số 2
    save_png(d, "player/run_0001.png", (64, 80), (255, 0, 0, 255))
    save_png(d, "player/run_0002.png", (64, 80), (0, 255, 0, 255))
    save_png(d, "player/run_0010.png", (64, 80), (0, 0, 255, 255))
    frames = assets.frames("player/run")
    assert [f.get_at((5, 5))[:3] for f in frames] == [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
    assert len(assets.frames("player/jump")) == 2     # trạng thái khác vẫn dùng ảnh tạm

    w = World(Level(LEVEL_PATH))
    step(w, 5)
    assert w.player.anim_state == "run"
    SCREEN.fill((0, 0, 0))
    w.player.draw(SCREEN, 0)
    r = w.player.rect
    # ảnh 64x80 căn giữa-đáy với hitbox 40x56: đáy trùng nhau, rộng hơn 12 px mỗi bên
    assert SCREEN.get_at((r.centerx, r.bottom - 1))[:3] in [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
    assert SCREEN.get_at((r.left - 11, r.bottom - 1))[:3] != (0, 0, 0)
    assert SCREEN.get_at((r.left - 13, r.bottom - 1))[:3] == (0, 0, 0)
    assert SCREEN.get_at((r.centerx, r.bottom))[:3] == (0, 0, 0)   # không lấn xuống dưới chân
    assert SCREEN.get_at((r.centerx, r.bottom - 80))[:3] != (0, 0, 0)


def test_single_file_animation_fallback():
    d = fresh_dir()
    save_png(d, "tiles/water.png", (64, 64), MAGENTA)
    assert len(assets.frames("tiles/water")) == 1


def test_animation_states_follow_physics():
    fresh_dir()
    w = World(Level(LEVEL_PATH))
    p = w.player
    step(w, 10)
    assert p.on_ground and p.anim_state == "run", p.anim_state
    t0 = p.anim_time
    step(w, 3)
    assert p.anim_time > t0, "hoạt ảnh chạy phải tiến theo thời gian"

    step(w, 1, jump=True)
    assert p.anim_state == "jump" and p.vy < 0
    seen = [p.anim_state]
    for _ in range(120):
        step(w)
        if p.anim_state != seen[-1]:
            seen.append(p.anim_state)
        if seen[-1] == "run":
            break
    assert seen == ["jump", "fall", "land", "run"], seen

    # Ảnh vẽ ra phải đúng là khung của trạng thái hiện tại
    assert p.current_image() in assets.frames("player/run")
    dead_img = p.current_image(dead=True)
    assert dead_img in assets.frames("player/dead")
    assert p.current_image() in assets.frames("player/run"), "hết chết phải quay lại run"


def test_land_only_when_falling_onto_ground_not_after_respawn():
    fresh_dir()
    w = World(Level(LEVEL_PATH))
    while w.state != "dead":       # không nhảy -> rơi xuống nước
        step(w)
    assert w.player.anim_state == "fall"
    while w.state == "dead":
        step(w)
    step(w)
    assert w.player.anim_state == "run", w.player.anim_state


def test_animation_does_not_change_physics():
    """Hitbox vẫn 40x56 và bot vẫn qua màn y hệt (test_gameplay.py kiểm kỹ hơn)."""
    fresh_dir()
    w = World(Level(LEVEL_PATH))
    assert w.player.rect.size == (PLAYER_W, PLAYER_H)


def test_parallax_scrolls_slower_than_camera():
    d = fresh_dir()
    img = pygame.Surface((100, 10), pygame.SRCALPHA)
    img.fill((0, 0, 255, 255))
    img.fill((255, 0, 0, 255), (0, 0, 1, 10))          # vạch đỏ ở x = 0 của ảnh
    os.makedirs(os.path.join(d, "background"))
    pygame.image.save(img, os.path.join(d, "background", "test.png"))
    bg = ParallaxBackground([("background/test.png", 0.5)])
    surf = pygame.Surface((250, 10))
    bg.draw(surf, 40)                                   # camera 40 -> lớp lùi 20 px
    reds = [x for x in range(250) if surf.get_at((x, 5))[:3] == (255, 0, 0)]
    assert reds == [80, 180], reds                      # lặp mỗi 100 px


def test_real_sky_is_used():
    d = fresh_dir()
    save_png(d, "background/sky.png", (1280, 720), MAGENTA)
    lv = Level(LEVEL_PATH)
    lv.draw(SCREEN, 500)
    assert SCREEN.get_at((640, 10)) == MAGENTA


def test_water_waves_move():
    fresh_dir()
    lv = Level(LEVEL_PATH)
    water = next(o for o in lv.objects if o.kind == "water")
    a, _ = lv.sprite_for(water, 0.0)
    b, _ = lv.sprite_for(water, 0.2)
    assert a is not b
    assert any(a.get_at((x, y)) != b.get_at((x, y)) for x in range(64) for y in range(16))
    assert lv.sprite_for(water, 0.0)[0] is a, "khung đã ghép phải được dùng lại (cache)"


def test_debug_hitboxes_still_drawn():
    fresh_dir()
    lv = Level(LEVEL_PATH)
    lv.draw(SCREEN, 0, debug=True)
    ground = next(o for o in lv.objects if o.name == "ground_01").rect
    water = next(o for o in lv.objects if o.name == "water_01").rect
    assert SCREEN.get_at((100, ground.top))[:3] == (0, 120, 0)
    assert SCREEN.get_at((water.left + 50, water.top))[:3] == (255, 0, 0)


def test_exported_placeholders_load_as_real_files():
    """Ảnh mẫu do tools/make_placeholder_assets.py xuất ra phải nạp lại được như ảnh thật."""
    sys.path.insert(0, os.path.join(BASE_DIR, "tools"))
    import make_placeholder_assets
    d = tempfile.mkdtemp(prefix="blink_export_")
    _temp_dirs.append(d)
    make_placeholder_assets.export(d, verbose=False)
    assets.set_asset_dir(d)
    for rel in assets.PLACEHOLDERS:
        assert assets.has_file(rel), rel
    for prefix, (count, _) in assets.ANIMATED_PLACEHOLDERS.items():
        assert len(assets.numbered_files(prefix)) == count, prefix
    lv = Level(LEVEL_PATH)
    lv.draw(SCREEN, 0)


def test_draw_fast_enough_for_60_fps():
    fresh_dir()
    w = World(Level(LEVEL_PATH))
    for _ in range(30):            # khởi động: tạo ảnh lần đầu
        step(w)
        w.level.draw(SCREEN, 0)
        w.player.draw(SCREEN, 0)
    n = 300
    start = time.perf_counter()
    for i in range(n):
        step(w)
        cam = max(0, w.player.rect.x - 320)
        w.level.draw(SCREEN, cam)
        w.player.draw(SCREEN, cam)
    ms = (time.perf_counter() - start) * 1000 / n
    print(f"        (vẽ màn chơi + nhân vật: {ms:.2f} ms/khung)")
    assert ms < 8, f"{ms:.2f} ms/khung: quá chậm (cả game chỉ có 16.7 ms mỗi khung)"


if __name__ == "__main__":
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ĐẠT   {name}")
        except AssertionError as e:
            failed += 1
            print(f"  LỖI   {name}: {e}")
    assets.set_asset_dir(assets.ASSET_DIR)
    print(f"\n{len(tests) - failed}/{len(tests)} bài kiểm thử đạt")
    sys.exit(1 if failed else 0)
