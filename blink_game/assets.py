# ============================================================
# assets.py - NẠP ẢNH PNG (VÀ TỰ VẼ ẢNH TẠM KHI CHƯA CÓ)
# ------------------------------------------------------------
# Mọi ảnh của game nằm trong thư mục assets/ (xem assets/HUONG_DAN_ANH.md):
#   assets/tiles/       ô ghép 64x64: đất, cỏ, nước
#   assets/objects/     gai, cờ checkpoint, cờ đích
#   assets/player/      các khung hoạt ảnh nhân vật
#   assets/background/  các lớp nền parallax
#
# Cách dùng:
#   import assets
#   img = assets.image("objects/spike.png")       # 1 ảnh
#   khung = assets.frames("player/run")           # list ảnh: run_0.png, run_1.png, ...
#
# Nếu file chưa có (Dev 2 chưa render xong), hàm tự VẼ ẢNH TẠM bằng code
# với đúng kích thước quy định. Nhờ vậy game luôn chạy được, kể cả khi
# thư mục assets/ trống. Có file thật thì file thật luôn được ưu tiên.
#
# Ảnh chỉ nạp/vẽ MỘT lần rồi giữ trong bộ nhớ đệm (cache), lần sau lấy ra ngay.
# ============================================================

import math
import os
import random
import re

import pygame

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")

_asset_dir = ASSET_DIR
_cache = {}          # đường dẫn tương đối -> Surface (hoặc None nếu không có file)


# ------------------------------------------------------------
# Nạp file
# ------------------------------------------------------------
def set_asset_dir(path):
    """Đổi thư mục ảnh (dùng trong kiểm thử). Xoá cache để nạp lại từ đầu."""
    global _asset_dir
    _asset_dir = path
    clear_cache()


def clear_cache():
    _cache.clear()


def _finish(surf):
    """convert_alpha() giúp vẽ nhanh hơn nhiều, nhưng chỉ làm được khi đã mở cửa sổ."""
    if pygame.display.get_init() and pygame.display.get_surface() is not None:
        return surf.convert_alpha()
    return surf


def has_file(rel):
    """True nếu ảnh thật có trong thư mục assets/."""
    return os.path.isfile(os.path.join(_asset_dir, rel))


def load_file(rel):
    """Nạp ảnh thật. Trả về None nếu không có file."""
    key = ("file", rel)
    if key not in _cache:
        path = os.path.join(_asset_dir, rel)
        _cache[key] = _finish(pygame.image.load(path)) if os.path.isfile(path) else None
    return _cache[key]


def image(rel):
    """Lấy 1 ảnh: file thật nếu có, không thì ảnh tạm vẽ bằng code."""
    surf = load_file(rel)
    if surf is not None:
        return surf
    key = ("placeholder", rel)
    if key not in _cache:
        if rel not in PLACEHOLDERS:
            raise KeyError(f"Không có ảnh '{rel}' và cũng không có ảnh tạm cho nó")
        _cache[key] = _finish(PLACEHOLDERS[rel]())
    return _cache[key]


def numbered_files(prefix):
    """Các file prefix_<số>.png có thật, sắp theo số (run_2 trước run_10).
    Nhận cả kiểu Blender đặt tên: run_0001.png, run_0002.png..."""
    folder, base = os.path.split(prefix)
    full = os.path.join(_asset_dir, folder)
    if not os.path.isdir(full):
        return []
    pattern = re.compile(re.escape(base) + r"_(\d+)\.png$", re.IGNORECASE)
    found = []
    for name in os.listdir(full):
        m = pattern.match(name)
        if m:
            found.append((int(m.group(1)), f"{folder}/{name}" if folder else name))
    return [rel for _, rel in sorted(found)]


def frames(prefix):
    """List ảnh của một hoạt ảnh, VD frames("player/run").
    Thứ tự tìm: prefix_0.png, prefix_1.png... -> prefix.png (1 khung) -> ảnh tạm."""
    key = ("frames", prefix)
    if key not in _cache:
        files = numbered_files(prefix)
        if files:
            result = [load_file(rel) for rel in files]
        elif has_file(prefix + ".png"):
            result = [load_file(prefix + ".png")]
        elif prefix in ANIMATED_PLACEHOLDERS:
            count, make = ANIMATED_PLACEHOLDERS[prefix]
            result = [_finish(make(i, count)) for i in range(count)]
        else:
            raise KeyError(f"Không có hoạt ảnh '{prefix}' và cũng không có ảnh tạm cho nó")
        _cache[key] = result
    return _cache[key]


def tile_set(kind):
    """Bộ ô ghép (giữa, mép trái, mép phải) cho đất/cỏ/nước.
    Mép trái/phải là tuỳ chọn: thiếu thì trả về None và chỉ dùng ô giữa.
    Nếu ô giữa là ảnh thật thì KHÔNG trộn với mép tạm (trông sẽ lệch màu)."""
    mid_rel = f"tiles/{kind}.png"
    mid_is_real = has_file(mid_rel)

    def edge(side):
        rel = f"tiles/{kind}_{side}.png"
        if has_file(rel):
            return load_file(rel)
        if not mid_is_real and rel in PLACEHOLDERS:
            return image(rel)
        return None

    return image(mid_rel), edge("left"), edge("right")


# ============================================================
# ẢNH TẠM VẼ BẰNG CODE
# ------------------------------------------------------------
# Mỗi hàm dưới đây trả về một Surface có nền trong suốt, đúng kích thước
# mà ảnh thật phải có. Muốn xem chúng dưới dạng file PNG, chạy:
#     python tools/make_placeholder_assets.py
# ============================================================

def _surf(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _lerp(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def _wrap_blit(target, piece, x, y):
    """Vẽ `piece` ở (x, y) và cả các bản sao lệch đúng 1 ô, để ô ghép liền mạch
    (hòn sỏi bị cắt ở mép phải sẽ hiện tiếp ở mép trái)."""
    w, h = target.get_size()
    for dx in (-w, 0, w):
        for dy in (-h, 0, h):
            target.blit(piece, (x + dx, y + dy))


# --- Đất ---
GROUND = (168, 108, 62)
GROUND_DARK = (128, 78, 44)
GROUND_LIGHT = (196, 138, 86)


def _ground_mid():
    s = _surf(64, 64)
    s.fill(GROUND)
    rng = random.Random(7)           # số ngẫu nhiên cố định -> lần nào chạy cũng giống nhau
    for y in (21, 47):               # vân đất nằm ngang
        for x in range(64):
            yy = y + round(1.5 * math.sin(x / 64 * 2 * math.pi * 2 + y))
            s.set_at((x, yy), _lerp(GROUND, GROUND_DARK, 0.45))
    for _ in range(30):              # lấm tấm
        dot = _surf(2, 2)
        dot.fill(rng.choice([GROUND_DARK, GROUND_LIGHT]))
        _wrap_blit(s, dot, rng.randrange(64), rng.randrange(64))
    for _ in range(3):               # sỏi nhỏ
        w, h = rng.randint(6, 10), rng.randint(4, 7)
        p = _surf(w, h)
        pygame.draw.ellipse(p, (140, 128, 118), p.get_rect())
        pygame.draw.ellipse(p, (178, 166, 152), (1, 0, w - 3, h - 2))
        _wrap_blit(s, p, rng.randrange(64), rng.randrange(64))
    return s


def _ground_left():
    s = _ground_mid()
    pygame.draw.rect(s, GROUND_DARK, (0, 0, 5, 64))
    pygame.draw.line(s, (90, 55, 30), (0, 0), (0, 63), 2)
    return s


def _ground_right():
    return pygame.transform.flip(_ground_left(), True, False)


# --- Cỏ ---
GRASS = (88, 196, 82)
GRASS_LIGHT = (140, 228, 112)
GRASS_DARK = (56, 150, 64)
GRASS_BAND = 19          # = độ dày lớp cỏ trong màn chơi (0.3 đơn vị * 64 px)


def _grass_mid():
    s = _surf(64, 32)
    # Răng cưa rủ xuống, phủ lên mép trên của đất
    for i in range(8):
        x0 = i * 8
        depth = 10 if i % 2 == 0 else 6
        pygame.draw.polygon(s, GRASS_DARK, [(x0, GRASS_BAND - 1), (x0 + 8, GRASS_BAND - 1),
                                            (x0 + 4, GRASS_BAND - 1 + depth)])
    pygame.draw.rect(s, GRASS, (0, 0, 64, GRASS_BAND))
    pygame.draw.rect(s, GRASS_LIGHT, (0, 0, 64, 4))
    pygame.draw.line(s, GRASS_DARK, (0, GRASS_BAND - 1), (63, GRASS_BAND - 1))
    rng = random.Random(3)
    for _ in range(10):              # vài ngọn cỏ sáng hơn
        x, y = rng.randrange(2, 62), rng.randrange(6, GRASS_BAND - 4)
        pygame.draw.line(s, GRASS_LIGHT, (x, y + 3), (x + 1, y))
    return s


def _grass_left():
    s = _grass_mid()
    s.fill((0, 0, 0, 0), (0, 0, 8, 32))
    pygame.draw.rect(s, GRASS_DARK, (0, 0, 16, GRASS_BAND + 2),
                     border_top_left_radius=8, border_bottom_left_radius=8)
    pygame.draw.rect(s, GRASS, (1, 0, 16, GRASS_BAND),
                     border_top_left_radius=8, border_bottom_left_radius=8)
    pygame.draw.rect(s, GRASS_LIGHT, (4, 0, 14, 4), border_top_left_radius=4)
    return s


def _grass_right():
    return pygame.transform.flip(_grass_left(), True, False)


# --- Nước (mặt nước có sóng chuyển động: nhiều khung) ---
WATER_TOP = (70, 175, 240)
WATER_DEEP = (28, 100, 180)
FOAM = (225, 245, 255)


def _water_frame(i, count):
    s = _surf(64, 64)
    phase = 2 * math.pi * i / count
    for x in range(64):
        # 2 con sóng trên 1 ô; lệch pha theo khung -> sóng trôi sang trái
        surface = 7 + 3 * math.sin(2 * math.pi * x * 2 / 64 + phase)
        top = round(surface)
        for y in range(top, 64):
            s.set_at((x, y), _lerp(WATER_TOP, WATER_DEEP, (y - top) / 60))
        s.set_at((x, top), FOAM)
        if top + 1 < 64:
            s.set_at((x, top + 1), _lerp(FOAM, WATER_TOP, 0.5))
    rng = random.Random(11)
    for _ in range(4):               # vệt sáng lấp lánh trôi theo sóng
        x0, y0 = rng.randrange(64), rng.randrange(18, 56)
        x = round(x0 - i * 64 / count / 2) % 64
        pygame.draw.line(s, (150, 210, 250), (x, y0), (min(63, x + 5), y0))
    return s


def _water_deep():
    s = _surf(64, 64)
    s.fill(WATER_DEEP)
    rng = random.Random(5)
    for _ in range(5):
        x, y = rng.randrange(64), rng.randrange(64)
        line = _surf(7, 1)
        line.fill((45, 125, 200))
        _wrap_blit(s, line, x, y)
    return s


# --- Gai kim loại (1 gai = 32x32, game lặp theo chiều ngang) ---
def _spike():
    s = _surf(32, 32)
    pygame.draw.rect(s, (85, 85, 100), (0, 27, 32, 5), border_radius=2)
    tip, bl, br, mid = (16, 1), (2, 28), (30, 28), (16, 28)
    pygame.draw.polygon(s, (214, 218, 228), [tip, bl, mid])   # mặt sáng
    pygame.draw.polygon(s, (138, 142, 160), [tip, mid, br])   # mặt tối
    pygame.draw.polygon(s, (55, 55, 70), [tip, bl, br], 1)
    pygame.draw.line(s, (255, 255, 255), (15, 5), (9, 22))   # vệt bóng
    return s


# --- Cờ ---
def _pole(s, top, bottom):
    cx = s.get_width() // 2
    pygame.draw.rect(s, (70, 70, 80), (cx - 12, bottom - 6, 24, 6), border_radius=2)
    pygame.draw.rect(s, (150, 150, 160), (cx - 2, top, 4, bottom - top))
    pygame.draw.line(s, (210, 210, 220), (cx - 1, top), (cx - 1, bottom - 6))
    pygame.draw.circle(s, (250, 200, 60), (cx, top), 5)
    pygame.draw.circle(s, (255, 240, 170), (cx - 1, top - 1), 2)


def _checkpoint():
    s = _surf(64, 96)
    _pole(s, 8, 96)
    flag = [(34, 12), (48, 9), (62, 14), (52, 23), (62, 33), (48, 30), (34, 34)]
    pygame.draw.polygon(s, (255, 205, 60), flag)
    pygame.draw.polygon(s, (200, 145, 30), flag, 2)
    pygame.draw.circle(s, (255, 250, 230), (45, 22), 4)
    return s


def _goal():
    s = _surf(64, 128)
    _pole(s, 6, 128)
    cell = 7
    for row in range(3):
        for col in range(4):
            color = (30, 30, 35) if (row + col) % 2 == 0 else (250, 250, 250)
            wave = round(2 * math.sin(col * 1.2))
            pygame.draw.rect(s, color, (34 + col * cell, 10 + row * cell + wave, cell, cell))
    pygame.draw.rect(s, (240, 70, 70), (34, 8, 28, 2))
    return s


# --- Nhân vật (64x80, chân chạm đáy ảnh) ---
BODY = (60, 66, 104)
BODY_DARK = (36, 38, 62)
BELLY = (98, 108, 158)


def _draw_player(squash_w=1.0, squash_h=1.0, bob=0.0, eyes="open", step=None, tilt=0.0):
    """Vẽ một khung nhân vật tròn trịa nhìn sang phải.
    squash_w/h: bóp dẹt/kéo dài thân · bob: nhún lên (px) · step: pha bước chân (radian)
    eyes: "open" | "closed" | "wide" | "x" · tilt: nghiêng (độ)."""
    W, H = 64, 80
    s = _surf(W, H)
    cx = W // 2

    # Chân
    if step is None:
        feet = [(cx - 10, 0), (cx + 8, 0)]
    else:
        dx = 5 * math.sin(step)
        feet = [(cx - 9 + dx, max(0, math.sin(step)) * 4),
                (cx + 7 - dx, max(0, -math.sin(step)) * 4)]
    for fx, lift in feet:
        pygame.draw.ellipse(s, BODY_DARK, (round(fx - 7), round(H - 9 - lift), 15, 9))

    # Thân
    bw, bh = round(44 * squash_w), round(52 * squash_h)
    bottom = H - 5 - bob
    body = pygame.Rect(0, 0, bw, bh)
    body.midbottom = (cx, round(bottom))
    pygame.draw.ellipse(s, BODY_DARK, body)
    pygame.draw.ellipse(s, BODY, body.inflate(-4, -4))
    belly = pygame.Rect(0, 0, bw // 2, bh // 2)
    belly.midbottom = (cx + 4, body.bottom - 5)
    pygame.draw.ellipse(s, BELLY, belly)
    pygame.draw.ellipse(s, (130, 140, 190), (body.left + 8, body.top + 6, 8, 5))   # bóng sáng

    # Mầm lá trên đầu
    pygame.draw.line(s, (60, 140, 60), (cx, body.top + 2), (cx + 2, body.top - 5), 2)
    pygame.draw.ellipse(s, (110, 210, 90), (cx + 1, body.top - 10, 10, 6))

    # Mắt (nhìn sang phải)
    ey = body.top + round(bh * 0.36)
    for ex in (cx + 4, cx + 16):
        if eyes == "closed":
            pygame.draw.arc(s, (240, 240, 250), (ex - 6, ey - 3, 12, 8), math.pi, 2 * math.pi, 2)
        elif eyes == "x":
            pygame.draw.line(s, (240, 240, 250), (ex - 4, ey - 4), (ex + 4, ey + 4), 2)
            pygame.draw.line(s, (240, 240, 250), (ex - 4, ey + 4), (ex + 4, ey - 4), 2)
        else:
            r = 8 if eyes == "wide" else 7
            pygame.draw.circle(s, (250, 250, 255), (ex, ey), r)
            pygame.draw.circle(s, (20, 20, 30), (ex + 2, ey), 2 if eyes == "wide" else 3)
            pygame.draw.circle(s, (255, 255, 255), (ex + 3, ey - 2), 1)
    pygame.draw.circle(s, (230, 120, 140), (cx + 20, ey + 9), 3)    # má hồng

    if tilt:
        rotated = pygame.transform.rotate(s, tilt)
        s2 = _surf(W, H)
        s2.blit(rotated, rotated.get_rect(midbottom=(cx, H)))
        s = s2
    return s


def _player_run(i, count):
    step = 2 * math.pi * i / count
    return _draw_player(bob=abs(math.sin(step)) * 4, step=step,
                        squash_h=1.0 - 0.04 * abs(math.cos(step)))


def _player_jump(i, count):
    # Nhắm mắt để nhảy, đúng như người chơi!
    stretch = 0.12 if i == 0 else 0.07
    return _draw_player(squash_w=1 - stretch, squash_h=1 + stretch, eyes="closed", bob=3)


def _player_fall(i, count):
    return _draw_player(eyes="wide", step=math.pi / 2 + i * math.pi)


def _player_land(i, count):
    if i == 0:
        return _draw_player(squash_w=1.18, squash_h=0.8, eyes="closed")
    return _draw_player(squash_w=1.07, squash_h=0.93)


def _player_dead(i, count):
    return _draw_player(squash_w=1.1, squash_h=0.85, eyes="x", tilt=10 if i % 2 == 0 else -10)


# --- Nền parallax (ghép liền mạch theo chiều ngang) ---
SKY_TOP = (105, 165, 240)
SKY_HORIZON = (205, 232, 250)


def _seamless(x, width, waves):
    """Độ cao đường viền núi/đồi = tổng các sóng sin. Số chu kỳ là số nguyên
    nên x = 0 và x = width khớp nhau -> ghép liền không thấy mối nối."""
    return sum(a * math.sin(2 * math.pi * x * n / width + p) for a, n, p in waves)


def _sky():
    w, h = 1280, 720
    s = _surf(w, h)
    for y in range(h):
        pygame.draw.line(s, _lerp(SKY_TOP, SKY_HORIZON, y / (h * 0.75)), (0, y), (w, y))
    for r, a in ((110, 30), (80, 50), (55, 255)):      # mặt trời + quầng sáng
        glow = _surf(r * 2, r * 2)
        pygame.draw.circle(glow, (255, 245, 200, a), (r, r), r)
        s.blit(glow, (960 - r, 130 - r))
    rng = random.Random(2)
    for _ in range(6):                                  # mây
        cloud = _surf(200, 80)
        for _ in range(5):
            cw, ch = rng.randint(60, 110), rng.randint(36, 56)
            pygame.draw.ellipse(cloud, (255, 255, 255, 225),
                                (rng.randint(0, 200 - cw), rng.randint(10, 80 - ch), cw, ch))
        _wrap_blit_x(s, cloud, rng.randrange(w), rng.randint(30, 300))
    return s


def _wrap_blit_x(target, piece, x, y):
    w = target.get_width()
    for dx in (-w, 0, w):
        target.blit(piece, (x + dx, y))


def _mountains():
    w, h = 1280, 420
    s = _surf(w, h)
    waves = [(70, 2, 0.5), (40, 5, 1.3), (16, 11, 0.2)]
    ridge = [(x, 130 + _seamless(x, w, waves)) for x in range(0, w + 1, 8)]
    pygame.draw.polygon(s, (128, 148, 190), ridge + [(w, h), (0, h)])
    snow = [(x, max(y, min(y + 30, 95))) for x, y in ridge]   # tuyết chỉ trên đỉnh cao
    pygame.draw.polygon(s, (240, 245, 255), ridge + snow[::-1])
    pygame.draw.lines(s, (110, 128, 172), False, snow, 2)
    haze = _surf(w, 120)                                       # sương mờ chân núi
    for y in range(120):
        pygame.draw.line(haze, (200, 225, 245, round(y * 1.2)), (0, y), (w, y))
    s.blit(haze, (0, h - 120))
    return s


def _hills():
    w, h = 1280, 400
    s = _surf(w, h)
    waves = [(30, 3, 0.0), (18, 7, 2.0)]
    ridge = [(x, 100 + _seamless(x, w, waves)) for x in range(0, w + 1, 8)]
    pygame.draw.polygon(s, (86, 160, 92), ridge + [(w, h), (0, h)])
    pygame.draw.lines(s, (120, 190, 110), False, ridge, 3)
    rng = random.Random(4)
    for _ in range(14):                                         # cây tròn
        x = rng.randrange(w)
        y = 100 + _seamless(x, w, waves)
        tree = _surf(40, 60)
        pygame.draw.rect(tree, (110, 80, 50), (18, 34, 5, 24))
        pygame.draw.circle(tree, (52, 120, 66), (20, 24), 17)
        pygame.draw.circle(tree, (74, 148, 80), (16, 19), 9)
        _wrap_blit_x(s, tree, x - 20, round(y) - 52)
    return s


# Danh sách ảnh tạm: tên file -> hàm vẽ. Kích thước ảnh thật phải giống hệt.
PLACEHOLDERS = {
    "tiles/ground.png": _ground_mid,
    "tiles/ground_left.png": _ground_left,
    "tiles/ground_right.png": _ground_right,
    "tiles/grass.png": _grass_mid,
    "tiles/grass_left.png": _grass_left,
    "tiles/grass_right.png": _grass_right,
    "tiles/water_deep.png": _water_deep,
    "objects/spike.png": _spike,
    "objects/checkpoint.png": _checkpoint,
    "objects/goal.png": _goal,
    "background/sky.png": _sky,
    "background/mountains.png": _mountains,
    "background/hills.png": _hills,
}

# Hoạt ảnh: tiền tố -> (số khung, hàm vẽ khung thứ i)
ANIMATED_PLACEHOLDERS = {
    "tiles/water": (8, _water_frame),
    "player/run": (6, _player_run),
    "player/jump": (2, _player_jump),
    "player/fall": (2, _player_fall),
    "player/land": (2, _player_land),
    "player/dead": (2, _player_dead),
}
