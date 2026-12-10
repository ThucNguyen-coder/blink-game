# ============================================================
# bot.py - BOT TỰ CHƠI (DÙNG CHUNG CHO KIỂM THỬ)
# ------------------------------------------------------------
# Dùng ở:  test_gameplay.py  và  tools/check_levels.py
#
# Có 2 loại bot:
#   1. bot_wants_jump(world): bot "phản xạ tức thì", thấy hố/gai/bậc ngay trước
#      mặt là nhảy. Giống người chơi bấm phím Space rất giỏi.
#   2. DelayedBot: bot "có độ trễ", giống người chơi bằng mắt thật. Lệnh nhảy chỉ
#      đến sau EYE_DELAY giây kể từ lúc bot quyết định (phải nhắm mắt đủ lâu máy
#      mới nhận). Vì vậy bot phải ĐOÁN trước 0.3 giây nữa mình sẽ ở đâu.
#
# Bot không vẽ gì, không cần cửa sổ: chỉ gọi world.step() liên tục.
# ============================================================

import copy

import pygame

from input_sources import JUMP

DT = 1 / 60          # mỗi bước mô phỏng = 1 khung hình ở 60 FPS
EYE_DELAY = 0.3      # độ trễ của điều khiển bằng mắt (giây), xem long_close_time trong blink_detector.py


def bot_wants_jump(world):
    """Bot rất ngây thơ: chỉ nhìn ngay trước mặt."""
    p, lv = world.player, world.level
    if not p.on_ground:
        return False
    # 1. Hố phía trước: không có đất dưới điểm cách mũi chân 6 pixel
    foot = (p.rect.right + 6, p.rect.bottom + 2)
    if not any(s.collidepoint(foot) for s in lv.solids):
        return True
    # 2. Gai hoặc tường trong khoảng 50 pixel phía trước, cùng độ cao với nhân vật
    ahead = pygame.Rect(p.rect.right, p.rect.top, 50, p.rect.height - 2)
    if ahead.collidelist(lv.hazards) != -1 or ahead.collidelist(lv.solids) != -1:
        return True
    return False


def jump_reason(world):
    """Bot nhảy vì cái gì? Dùng để in báo cáo. Trả về 'hố', 'gai' hoặc 'bậc lên'."""
    p, lv = world.player, world.level
    foot = (p.rect.right + 6, p.rect.bottom + 2)
    if not any(s.collidepoint(foot) for s in lv.solids):
        return "hố"
    ahead = pygame.Rect(p.rect.right, p.rect.top, 50, p.rect.height - 2)
    if ahead.collidelist(lv.hazards) != -1:
        return "gai"
    return "bậc lên"


# ------------------------------------------------------------
# Sao chép thế giới để "chơi thử trong đầu"
# ------------------------------------------------------------
class _NearLevel:
    """Bản rút gọn của Level: chỉ giữ các khối ở gần, để mô phỏng nhanh hơn."""

    def __init__(self, level, x0, x1):
        def near(r):
            return r.right >= x0 and r.left <= x1
        self.solids = [r for r in level.solids if near(r)]
        self.hazards = [r for r in level.hazards if near(r)]
        self.checkpoints = [r for r in level.checkpoints if near(r)]
        self.goal = level.goal
        self.start = level.start
        self.width = level.width


def clone_world(world, ahead_px=1600):
    """
    Tạo bản sao của world để chạy thử mà không ảnh hưởng bản thật.
    Chỉ sao chép phần thay đổi khi chơi (nhân vật, trạng thái); màn chơi thì dùng chung.
    ahead_px: chỉ giữ các khối trong khoảng này phía trước nhân vật (cho nhanh).
    """
    w = copy.copy(world)
    root = getattr(world, "_full_level", world.level)
    x = world.player.rect.x
    w._full_level = root
    w.level = _NearLevel(root, x - 300, x + ahead_px)
    w.player = copy.copy(world.player)
    w.player.rect = world.player.rect.copy()
    w.reached = set(world.reached)
    return w


class DelayedBot:
    """
    Bot giống người chơi bằng mắt: quyết định nhảy ở khung hình t,
    nhưng lệnh nhảy chỉ đến game ở khung hình t + delay.

    Cách bot "đoán": ở mỗi khung hình, nó chạy thử thế giới thêm `delay` giây
    (tính cả các lệnh nhảy đang chờ đến). Nếu lúc đó bot phản xạ muốn nhảy,
    nó quyết định ngay bây giờ (bắt đầu nhắm mắt) để lệnh đến đúng lúc.
    """

    def __init__(self, delay=EYE_DELAY):
        self.delay_frames = round(delay / DT)
        self.frame = 0
        self.pending = []      # các khung hình mà lệnh nhảy sẽ đến
        self.decisions = []    # (khung hình quyết định, khung hình lệnh đến, lý do, ảnh chụp world)

    def predict(self, world):
        """Chạy thử delay_frames khung hình. Trả về world tương lai."""
        sim = clone_world(world)
        for f in range(self.frame, self.frame + self.delay_frames):
            if sim.state != "playing":
                break
            sim.step(DT, {JUMP} if f in self.pending else set())
        return sim

    def actions(self, world):
        """Gọi mỗi khung hình TRƯỚC world.step(). Trả về tập hành động cho khung hình này."""
        if world.state == "playing":
            future = self.predict(world)
            if future.state == "playing" and bot_wants_jump(future):
                arrive = self.frame + self.delay_frames
                self.pending.append(arrive)
                self.decisions.append((self.frame, arrive, jump_reason(future), clone_world(world, 3000)))
        act = {JUMP} if self.frame in self.pending else set()
        self.frame += 1
        return act
