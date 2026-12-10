# ============================================================
# background.py - NỀN PARALLAX NHIỀU LỚP
# ------------------------------------------------------------
# "Parallax" = lớp ở xa cuộn chậm hơn lớp ở gần, tạo cảm giác có chiều sâu.
# Mỗi lớp có một hệ số cuộn:
#   0    : đứng yên (xa vô tận)
#   1    : cuộn cùng tốc độ camera (ngang hàng với mặt đất)
# Ảnh mỗi lớp được lặp lại theo chiều ngang và đặt sát đáy màn hình.
# ============================================================

import assets

# (file ảnh, hệ số cuộn) theo thứ tự vẽ: xa trước, gần sau
LAYERS = [
    ("background/sky.png", 0.05),         # trời + mây, trôi rất chậm
    ("background/mountains.png", 0.2),    # núi xa
    ("background/hills.png", 0.45),       # đồi gần
]


class ParallaxBackground:
    def __init__(self, layers=LAYERS):
        self.layers = layers

    def draw(self, screen, camera_x):
        sw, sh = screen.get_size()
        for rel, factor in self.layers:
            img = assets.image(rel)
            w, h = img.get_size()
            x = -round(camera_x * factor) % w   # vị trí bản sao đầu tiên, trong [0, w)
            if x > 0:
                x -= w
            y = sh - h                           # đặt sát đáy màn hình
            while x < sw:
                screen.blit(img, (x, y))
                x += w
