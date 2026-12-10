# ============================================================
# ui.py - CÁC MẢNH GIAO DIỆN DÙNG CHUNG
# ------------------------------------------------------------
#   - load_font, màu, hàm vẽ chữ, làm tối màn hình
#   - draw_eye_panel: khung webcam nhỏ + chỉ số mắt
#   - Menu: danh sách lựa chọn dùng được bằng BÀN PHÍM, CHUỘT và CHỈ BẰNG MẮT
#
# Menu bằng mắt hoạt động thế nào?
#   Người chơi chỉ có 1 "nút bấm" là nhắm mắt. Nên con trỏ TỰ CHẠY lần lượt
#   qua từng mục (mỗi mục dừng SCAN_TIME giây, có thanh đếm giờ bên dưới).
#   Khi con trỏ nằm ở mục muốn chọn thì nhắm mắt, đủ thời gian nhắm là chọn.
#   Trong lúc đang nhắm, con trỏ đứng yên để không chạy mất sang mục khác.
# ============================================================

import os

import pygame

from settings import WIDTH, HEIGHT

WHITE = (240, 240, 240)
GREEN = (80, 220, 120)
RED = (255, 90, 90)
YELLOW = (255, 220, 90)
BLUE = (80, 170, 255)
GRAY = (130, 130, 145)
DARK = (25, 25, 35)
PANEL = (30, 34, 52)

SCAN_TIME = 1.8          # con trỏ dừng ở mỗi mục bao lâu (giây) khi chọn bằng mắt
SELECT_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)


def load_font(size, bold=False):
    """
    Font hỗ trợ tiếng Việt. pygame.font.SysFont hay chọn nhầm font thiếu dấu,
    nên nạp thẳng file arial.ttf / segoeui.ttf trong thư mục Fonts của Windows.
    """
    fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    names = ["arialbd.ttf", "segoeuib.ttf"] if bold else ["arial.ttf", "segoeui.ttf"]
    for name in names:
        path = os.path.join(fonts_dir, name)
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


class Fonts:
    def __init__(self):
        self.small = load_font(17)
        self.normal = load_font(22)
        self.mid = load_font(30, bold=True)
        self.big = load_font(52, bold=True)
        self.huge = load_font(72, bold=True)


def draw_text(screen, s, font, pos, color=DARK, center=False, right=False):
    surf = font.render(s, True, color)
    if center:
        rect = surf.get_rect(center=pos)
    elif right:
        rect = surf.get_rect(topright=pos)
    else:
        rect = surf.get_rect(topleft=pos)
    screen.blit(surf, rect)
    return rect


def dim(screen, alpha=170):
    shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    screen.blit(shade, (0, 0))


def draw_eye_panel(screen, snap, x, y, scale=1.0):
    """Khung webcam nhỏ + 2 thanh chỉ số mắt + thanh 'nhắm lâu' (đầy thanh = nhảy/chọn)."""
    from eye_input import PREVIEW_W, PREVIEW_H
    w, h = int(PREVIEW_W * scale), int(PREVIEW_H * scale)
    pygame.draw.rect(screen, (20, 20, 30), (x - 6, y - 6, w + 66, h + 40), border_radius=10)
    if snap.get("preview"):
        img = pygame.image.frombuffer(snap["preview"], (PREVIEW_W, PREVIEW_H), "RGB")
        screen.blit(pygame.transform.smoothscale(img, (w, h)), (x, y))
    pygame.draw.rect(screen, GREEN if snap["face_found"] else RED, (x, y, w, h), 2)

    for i, key in enumerate(("left", "right")):
        bx = x + w + 12 + i * 24
        pygame.draw.rect(screen, (60, 60, 80), (bx, y, 16, h), border_radius=4)
        fill = int(h * min(snap[key], 1.0))
        color = RED if snap["closed"][i] else GREEN
        pygame.draw.rect(screen, color, (bx, y + h - fill, 16, fill), border_radius=4)
        for thr, c in ((snap["close_thr"][i], RED), (snap["open_thr"][i], YELLOW)):
            ty = y + h - int(h * thr)
            pygame.draw.line(screen, c, (bx - 3, ty), (bx + 19, ty), 2)

    pygame.draw.rect(screen, (60, 60, 80), (x, y + h + 10, w, 12), border_radius=6)
    pygame.draw.rect(screen, BLUE, (x, y + h + 10, int(w * snap["hold"]), 12), border_radius=6)


# ------------------------------------------------------------
# MENU
# ------------------------------------------------------------
class MenuItem:
    def __init__(self, label, action=None, enabled=True, value=None, adjust=None, note=None):
        """
        label  : chữ hiện trên nút
        action : hàm gọi khi chọn mục này
        enabled: False = mục bị khoá (hiện mờ, con trỏ bỏ qua)
        value  : hàm trả về chữ giá trị hiện tại, VD lambda: "60%" (dùng cho Cài đặt)
        adjust : hàm adjust(+1 / -1) khi bấm phím ← →
        note   : chữ nhỏ bên phải, VD kỷ lục của màn
        """
        self.label, self.action, self.enabled = label, action, enabled
        self.value, self.adjust, self.note = value, adjust, note


class Menu:
    def __init__(self, items, width=520, item_h=54, gap=12, max_visible=8):
        self.items = items
        self.width, self.item_h, self.gap = width, item_h, gap
        self.max_visible = max_visible
        self.index = 0
        self.scan_timer = 0.0
        self.rects = []            # vị trí từng nút ở lần vẽ gần nhất (cho chuột)
        self.first = 0             # mục đầu tiên đang hiện (khi danh sách dài)
        self.index = self._next_enabled(0, +1, include_start=True)

    # ------------------------------------------------------------
    def _next_enabled(self, start, step, include_start=False):
        n = len(self.items)
        if n == 0:
            return 0
        i = start if include_start else start + step
        for _ in range(n):
            i %= n
            if self.items[i].enabled:
                return i
            i += step
        return start % n

    def move(self, step):
        self.index = self._next_enabled(self.index, step)
        self.scan_timer = 0.0

    @property
    def current(self):
        return self.items[self.index]

    def select(self):
        item = self.current
        if item.enabled and item.action:
            item.action()
            return True
        return False

    def update(self, dt, events, eye_select=False, auto_scan=False, eye_holding=False):
        """
        events     : sự kiện pygame của khung hình
        eye_select : True nếu khung hình này mắt vừa ra lệnh (nhắm đủ lâu)
        auto_scan  : True khi đang dùng mắt -> con trỏ tự chạy
        eye_holding: True khi người chơi đang nhắm mắt -> con trỏ tạm đứng yên
        Trả về "move", "select" hoặc None (để phát âm thanh).
        """
        result = None
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key in UP_KEYS:
                    self.move(-1)
                    result = "move"
                elif e.key in DOWN_KEYS:
                    self.move(+1)
                    result = "move"
                elif e.key in (pygame.K_LEFT, pygame.K_RIGHT) and self.current.adjust:
                    self.current.adjust(-1 if e.key == pygame.K_LEFT else +1)
                    self.scan_timer = 0.0
                    result = "select"
                elif e.key in SELECT_KEYS:
                    if self.select():
                        return "select"
            elif e.type == pygame.MOUSEMOTION:
                for i, r in self.rects:
                    if r.collidepoint(e.pos) and self.items[i].enabled and i != self.index:
                        self.index, self.scan_timer = i, 0.0
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                for i, r in self.rects:
                    if r.collidepoint(e.pos) and self.items[i].enabled:
                        self.index = i
                        if self.select():
                            return "select"

        if eye_select:
            if self.select():
                return "select"

        if auto_scan and not eye_holding:
            self.scan_timer += dt
            if self.scan_timer >= SCAN_TIME:
                self.move(+1)
                result = result or "move"
        return result

    # ------------------------------------------------------------
    def height(self):
        n = min(len(self.items), self.max_visible)
        return n * self.item_h + (n - 1) * self.gap

    def draw(self, screen, fonts, center_x, top, auto_scan=False):
        # Danh sách dài hơn max_visible: chỉ vẽ một "cửa sổ" quanh con trỏ
        n = len(self.items)
        if self.index < self.first:
            self.first = self.index
        elif self.index >= self.first + self.max_visible:
            self.first = self.index - self.max_visible + 1
        self.first = max(0, min(self.first, max(0, n - self.max_visible)))

        self.rects = []
        x = center_x - self.width // 2
        for row, i in enumerate(range(self.first, min(n, self.first + self.max_visible))):
            item = self.items[i]
            r = pygame.Rect(x, top + row * (self.item_h + self.gap), self.width, self.item_h)
            self.rects.append((i, r))
            selected = i == self.index
            bg = (60, 70, 110) if selected else PANEL
            pygame.draw.rect(screen, bg, r, border_radius=12)
            if selected:
                pygame.draw.rect(screen, YELLOW, r, 3, border_radius=12)
            color = WHITE if item.enabled else GRAY
            label = item.label if item.enabled else f"{item.label}  (khoá)"
            if item.value:
                draw_text(screen, label, fonts.normal, (r.left + 22, r.centery - 13), color)
                draw_text(screen, f"‹ {item.value()} ›", fonts.normal,
                          (r.right - 22, r.centery - 13), YELLOW if selected else color, right=True)
            else:
                draw_text(screen, label, fonts.normal, (r.left + 22, r.centery - 13), color)
                if item.note:
                    draw_text(screen, item.note, fonts.small, (r.right - 22, r.centery - 10),
                              (190, 200, 220), right=True)
            if selected and auto_scan:
                # Thanh đếm giờ: hết thanh thì con trỏ chạy sang mục sau
                left = 1 - min(1.0, self.scan_timer / SCAN_TIME)
                pygame.draw.rect(screen, YELLOW, (r.left + 12, r.bottom - 8, int((r.width - 24) * left), 4),
                                 border_radius=2)
        if self.first > 0:
            draw_text(screen, "▲", fonts.small, (center_x, top - 14), WHITE, center=True)
        if self.first + self.max_visible < n:
            draw_text(screen, "▼", fonts.small, (center_x, top + self.height() + 14), WHITE, center=True)


def menu_hint(screen, fonts, eye_active, y=HEIGHT - 40):
    if eye_active:
        s = "Con trỏ tự chạy: nhắm mắt khi tới mục muốn chọn   ·   Bàn phím: ↑ ↓ chọn, Enter xác nhận"
    else:
        s = "↑ ↓: chọn   ·   Enter / Space: xác nhận   ·   ← →: đổi giá trị   ·   Esc: quay lại"
    draw_text(screen, s, fonts.small, (WIDTH // 2, y), WHITE, center=True)
