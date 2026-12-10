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
# ============================================================

import json

import pygame

from settings import HEIGHT, UNIT_PX, COLORS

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
    # Vẽ tạm bằng hình khối. Khi có ảnh PNG từ Blender thì thay phần này.
    # ------------------------------------------------------------
    def draw(self, screen, camera_x, debug=False):
        order = ["water", "ground", "grass", "spike", "checkpoint", "goal"]
        for kind in order:
            for o in self.objects:
                if o.kind != kind:
                    continue
                r = o.rect.move(-camera_x, 0)
                if r.right < 0 or r.left > screen.get_width():
                    continue   # ngoài màn hình thì khỏi vẽ
                self.draw_object(screen, o, r)

        if debug:   # F1: hiện khung va chạm thật
            for r in self.solids:
                pygame.draw.rect(screen, (0, 120, 0), r.move(-camera_x, 0), 1)
            for r in self.hazards:
                pygame.draw.rect(screen, (255, 0, 0), r.move(-camera_x, 0), 1)

    @staticmethod
    def draw_object(screen, o, r):
        color = COLORS[o.kind]
        if o.kind == "spike":
            n = max(1, r.width // 16)   # vẽ một hàng tam giác nhọn
            w = r.width / n
            for i in range(n):
                pts = [(r.left + i * w, r.bottom), (r.left + (i + 0.5) * w, r.top),
                       (r.left + (i + 1) * w, r.bottom)]
                pygame.draw.polygon(screen, color, pts)
        elif o.kind in ("checkpoint", "goal"):
            pygame.draw.line(screen, (60, 60, 60), r.midbottom, (r.centerx, r.top), 4)
            flag = [(r.centerx, r.top), (r.centerx + 36, r.top + 14), (r.centerx, r.top + 28)]
            pygame.draw.polygon(screen, color, flag)
        else:
            pygame.draw.rect(screen, color, r)
