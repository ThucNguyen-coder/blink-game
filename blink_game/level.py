# ============================================================
# level.py - ĐỌC MÀN CHƠI TỪ FILE JSON
# ------------------------------------------------------------
# File JSON có đúng định dạng mà script Blender (trong doc kế hoạch) xuất ra:
#   {"unit_px": 64, "objects": [{"type": "ground", "name": "ground_left",
#                                "left": 0, "top": 4, "width": 12, "height": 4}, ...]}
#
# Toạ độ trong JSON là của Blender: đơn vị Blender, trục Z hướng LÊN.
# Pygame dùng pixel, trục y hướng XUỐNG. Hàm to_rect() lo việc đổi.
#
# Các loại khối (lấy từ tiền tố tên object trong Blender):
#   ground, grass  : mặt đất, đứng lên được
#   water, spike   : chạm vào là chết
#   checkpoint     : điểm hồi sinh
#   start          : vị trí bắt đầu
#   goal           : cờ đích
#
# Phần vẽ dùng ảnh trong assets/ (xem assets.py và assets/HUONG_DAN_ANH.md).
# ============================================================

import json
import math

import pygame

import assets
from background import ParallaxBackground
from settings import HEIGHT, UNIT_PX

SOLID_TYPES = {"ground", "grass"}
HAZARD_TYPES = {"water", "spike"}


class LevelObject:
    def __init__(self, kind, name, rect):
        self.kind = kind
        self.name = name
        self.rect = rect


class Level:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.unit = data.get("unit_px", UNIT_PX)
        self.bottom_z = data.get("bottom_z", 0)   # Z của đáy màn hình trong Blender

        self.objects = []
        for o in data["objects"]:
            rect = self.to_rect(o["left"], o["top"], o["width"], o["height"])
            self.objects.append(LevelObject(o["type"], o.get("name", o["type"]), rect))

        self.solids = [o.rect for o in self.objects if o.kind in SOLID_TYPES]
        self.hazards = [self.hazard_box(o) for o in self.objects if o.kind in HAZARD_TYPES]
        self.checkpoints = [o.rect for o in self.objects if o.kind == "checkpoint"]

        starts = [o.rect for o in self.objects if o.kind == "start"]
        goals = [o.rect for o in self.objects if o.kind == "goal"]
        if not starts or not goals:
            raise ValueError(f"{path}: màn chơi cần đúng 1 khối 'start' và 1 khối 'goal'")
        self.start = starts[0]
        self.goal = goals[0]
        self.width = max(o.rect.right for o in self.objects)

        # Phần vẽ: nền parallax + bộ nhớ đệm ảnh đã ghép của từng khối
        self.background = ParallaxBackground()
        self._sprites = {}

    def to_rect(self, left, top, width, height):
        """Đổi toạ độ Blender (đơn vị, Z lên) sang pygame.Rect (pixel, y xuống)."""
        x = left * self.unit
        y = HEIGHT - (top - self.bottom_z) * self.unit
        return pygame.Rect(round(x), round(y), round(width * self.unit), round(height * self.unit))

    @staticmethod
    def hazard_box(obj):
        """Thu nhỏ vùng chết của gai một chút cho công bằng: chạm sượt qua không tính."""
        if obj.kind == "spike":
            return obj.rect.inflate(-16, -12)
        return obj.rect

    # ------------------------------------------------------------
    # Vẽ bằng ảnh (assets.py). Thiếu file PNG thì assets.py tự vẽ ảnh tạm.
    #
    # Quy ước ghép ô (chi tiết trong assets/HUONG_DAN_ANH.md):
    #   ground : lặp ô 64x64 kín khối, cột đầu dùng ground_left, cột cuối ground_right
    #   grass  : lặp ô 64x32 theo chiều ngang, căn mép trên; phần dưới lớp cỏ
    #            (răng cưa) được phép thò xuống phủ lên đất
    #   water  : hàng trên cùng là mặt nước có sóng (nhiều khung), bên dưới water_deep
    #   spike  : lặp ô 32x32 theo chiều ngang, căn đáy
    #   checkpoint, goal : 1 ảnh, căn giữa-đáy với khối trong màn chơi
    # Các khối tĩnh được ghép sẵn thành 1 ảnh ở lần vẽ đầu, sau đó chỉ cần 1 lệnh blit.
    # ------------------------------------------------------------
    DRAW_ORDER = ["water", "ground", "grass", "spike", "checkpoint", "goal"]
    WATER_FPS = 8

    def draw(self, screen, camera_x, debug=False, t=None):
        """t: thời gian (giây) cho hoạt ảnh nước; bỏ trống thì lấy đồng hồ của pygame."""
        if t is None:
            t = pygame.time.get_ticks() / 1000
        self.background.draw(screen, camera_x)

        sw = screen.get_width()
        for kind in self.DRAW_ORDER:
            for o in self.objects:
                if o.kind != kind:
                    continue
                img, (ox, oy) = self.sprite_for(o, t)
                x = o.rect.x - camera_x + ox
                if x + img.get_width() < 0 or x > sw:
                    continue   # ngoài màn hình thì khỏi vẽ
                screen.blit(img, (x, o.rect.y + oy))

        if debug:   # F1: hiện khung va chạm thật
            for r in self.solids:
                pygame.draw.rect(screen, (0, 120, 0), r.move(-camera_x, 0), 1)
            for r in self.hazards:
                pygame.draw.rect(screen, (255, 0, 0), r.move(-camera_x, 0), 1)

    def sprite_for(self, o, t):
        """Ảnh đã ghép sẵn của 1 khối + độ lệch (x, y) so với góc trên-trái của khối."""
        frame = 0
        if o.kind == "water":
            frame = int(t * self.WATER_FPS) % len(assets.frames("tiles/water"))
        key = (id(o), frame)
        if key not in self._sprites:
            self._sprites[key] = build_sprite(o, frame)
        return self._sprites[key]


def _tile_row(surf, y, tiles, width):
    """Lặp ô giữa hết chiều ngang, rồi đè ô mép trái/phải (nếu có) lên 2 đầu.
    Ô mép phải đặt sát mép phải, nên khối rộng lẻ (VD 3.5 đơn vị) vẫn có mép đẹp."""
    mid, left, right = tiles
    for x in range(0, width, mid.get_width()):
        surf.blit(mid, (x, y))
    if left is not None:
        surf.blit(left, (0, y))
    if right is not None:
        surf.blit(right, (width - right.get_width(), y))


def build_sprite(o, frame=0):
    w, h = o.rect.size
    if o.kind in ("checkpoint", "goal"):
        img = assets.image(f"objects/{o.kind}.png")
        return img, (w // 2 - img.get_width() // 2, h - img.get_height())

    if o.kind == "spike":
        tile = assets.image("objects/spike.png")
        sh = max(h, tile.get_height())
        surf = pygame.Surface((w, sh), pygame.SRCALPHA)
        _tile_row(surf, sh - tile.get_height(), (tile, None, None), w)
        return assets._finish(surf), (0, h - sh)

    if o.kind == "grass":
        tiles = assets.tile_set("grass")
        th = tiles[0].get_height()
        rows = max(1, math.ceil(h / th))
        surf = pygame.Surface((w, rows * th), pygame.SRCALPHA)   # được thò xuống dưới khối
        for row in range(rows):
            _tile_row(surf, row * th, tiles, w)
        return assets._finish(surf), (0, 0)

    surf = pygame.Surface((w, h), pygame.SRCALPHA)               # cắt gọn trong khối
    if o.kind == "water":
        top = assets.frames("tiles/water")[frame]
        deep = (assets.image("tiles/water_deep.png"), None, None)
        _tile_row(surf, 0, (top, None, None), w)
        for y in range(top.get_height(), h, deep[0].get_height()):
            _tile_row(surf, y, deep, w)
    else:   # ground (và loại khối đặc mới nếu có ảnh tiles/<loại>.png)
        tiles = assets.tile_set(o.kind)
        for y in range(0, h, tiles[0].get_height()):
            _tile_row(surf, y, tiles, w)
    return assets._finish(surf), (0, 0)
