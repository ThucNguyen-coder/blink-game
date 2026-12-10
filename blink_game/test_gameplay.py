# ============================================================
# test_gameplay.py - KIỂM THỬ LUẬT CHƠI (KHÔNG MỞ CỬA SỔ)
# ------------------------------------------------------------
# Cách chạy:   python test_gameplay.py
#
# Quan trọng nhất là bài "bot chơi hết màn": một bot đơn giản tự nhảy khi thấy
# hố, gai hoặc bậc cao phía trước. Nếu bot qua được màn mà không chết, màn chơi
# chắc chắn qua được với thông số nhảy hiện tại. Mỗi khi Dev 2 làm màn mới hoặc
# khi chỉnh settings.py, chạy lại file này.
# ============================================================

import os
import sys

import pygame

from settings import HEIGHT, UNIT_PX, PLAYER_H
from level import Level
from world import World, EV_DEATH, EV_COMPLETE, EV_CHECKPOINT, EV_JUMP
from input_sources import JUMP

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVEL_PATH = os.path.join(BASE_DIR, "levels", "level_01.json")
DT = 1 / 60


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


def run(world, seconds, policy=lambda w: False):
    """Cho world chạy `seconds` giây, policy quyết định khi nào nhảy. Trả về list (t, sự kiện)."""
    log, t = [], 0.0
    for _ in range(round(seconds / DT)):
        actions = {JUMP} if policy(world) else set()
        for ev in world.step(DT, actions):
            log.append((round(t, 2), ev))
        t += DT
        if world.state == "complete":
            break
    return log


def names(log):
    return [e for _, e in log]


# ------------------------------------------------------------
def test_level_loads_with_blender_coordinates():
    lv = Level(LEVEL_PATH)
    ground = next(o for o in lv.objects if o.name == "ground_01")
    # Blender: top = 4 đơn vị, đáy màn hình = Z 0 -> y = 720 - 4*64 = 464
    assert ground.rect.top == HEIGHT - 4 * UNIT_PX, ground.rect
    assert ground.rect.width == 12 * UNIT_PX
    assert len(lv.checkpoints) == 2 and len(lv.hazards) == 6, (len(lv.checkpoints), len(lv.hazards))


def test_player_starts_standing_on_grass():
    w = World(Level(LEVEL_PATH))
    run(w, 0.5)
    grass_top = HEIGHT - round(4.3 * UNIT_PX)
    assert w.player.on_ground and w.player.rect.bottom == grass_top, w.player.rect


def test_no_jumping_means_falling_into_first_water():
    w = World(Level(LEVEL_PATH))
    log = run(w, 5)
    assert EV_DEATH in names(log), log
    assert 12 * UNIT_PX - 60 < w.player.rect.x < 15 * UNIT_PX, w.player.rect


def test_respawn_after_death_at_start():
    w = World(Level(LEVEL_PATH))
    while w.state != "dead":        # chạy đến khi rơi xuống hố đầu
        w.step(DT, set())
    start = w.respawn_point
    events = []
    for _ in range(120):            # tối đa 2 giây
        events = w.step(DT, set())
        if "respawn" in events:
            break
    assert "respawn" in events, "không hồi sinh sau 2 giây"
    assert w.player.rect.topleft == start, (w.player.rect, start)


def test_bot_finishes_level_without_dying():
    w = World(Level(LEVEL_PATH))
    log = run(w, 60, bot_wants_jump)
    assert names(log).count(EV_DEATH) == 0, [x for x in log if x[1] == EV_DEATH]
    assert w.state == "complete", (w.state, w.player.rect)
    assert names(log).count(EV_CHECKPOINT) == 2, log


def test_jump_buffer_accepts_early_press():
    # Nhảy lên, rồi bấm nhảy lần 2 ngay TRƯỚC khi chạm đất -> phải tự nhảy tiếp khi chạm đất
    w = World(Level(LEVEL_PATH))
    run(w, 0.3)
    run(w, DT, lambda _: True)       # nhảy lần 1
    log = []
    for _ in range(200):
        p = w.player
        # bấm khi đang rơi và còn cách mặt đất < 25 pixel
        near_ground = p.vy > 0 and (HEIGHT - round(4.3 * UNIT_PX)) - p.rect.bottom < 25
        log += w.step(DT, {JUMP} if near_ground else set())
        if log.count(EV_JUMP) >= 1:
            break
    assert EV_JUMP in log, "bấm sớm trước khi chạm đất nhưng không nhảy"


def test_coyote_time_accepts_late_press():
    # Chạy ra khỏi mép hố đầu, đợi 0.06 giây rồi mới bấm -> vẫn phải nhảy được
    w = World(Level(LEVEL_PATH))
    edge = 12 * UNIT_PX
    while w.player.rect.left < edge:          # đi đến khi toàn bộ thân đã rời mép
        w.step(DT, set())
    run(w, 0.06)
    log = run(w, DT, lambda _: True)
    assert EV_JUMP in names(log), "bấm muộn 0.06 giây sau khi rời mép nhưng không nhảy"


def test_press_long_after_leaving_edge_does_nothing():
    w = World(Level(LEVEL_PATH))
    edge = 12 * UNIT_PX
    while w.player.rect.left < edge:
        w.step(DT, set())
    run(w, 0.3)                                # quá thời gian coyote
    log = run(w, DT, lambda _: True)
    assert EV_JUMP not in names(log)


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
    print(f"\n{len(tests) - failed}/{len(tests)} bài kiểm thử đạt")
    sys.exit(1 if failed else 0)
