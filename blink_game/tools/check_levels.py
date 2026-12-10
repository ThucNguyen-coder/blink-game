# ============================================================
# tools/check_levels.py - KIỂM TRA CÁC MÀN CHƠI
# ------------------------------------------------------------
# Cách chạy (đứng trong thư mục blink_game):
#     python tools/check_levels.py                       # kiểm tra mọi file trong levels/
#     python tools/check_levels.py levels/level_03.json  # chỉ kiểm tra 1 màn
#     python tools/check_levels.py --chi-tiet            # in cả từng cú nhảy
#
# Với mỗi màn, script kiểm tra:
#   1. File JSON hợp lệ, mỗi object có đủ type/left/top/width/height.
#   2. Có đúng 1 start và 1 goal, start/checkpoint đứng trên đất.
#   3. Không có object chồng lên nhau vô lý (nước/gai nằm trong đất,
#      checkpoint chôn trong đất hay đặt trên gai...).
#   4. Bot phản xạ tức thì (như bấm Space) qua màn mà không chết.
#   5. Bot có ĐỘ TRỄ 0.3 giây (như điều khiển bằng mắt) qua màn mà không chết.
#   6. Với từng cú nhảy của bot trễ: thử nhảy sớm hơn / muộn hơn từng khung hình
#      để đo "cửa sổ bấm": được phép lệch bao nhiêu mà vẫn sống. Cửa sổ hẹp = chỗ khó.
#
# Mã thoát: 0 nếu mọi màn đạt, 1 nếu có màn lỗi (dùng được trong script tự động).
# Các mục "CẢNH BÁO" và "chỗ khó" chỉ để tham khảo, không làm màn bị tính là lỗi.
# ============================================================

import glob
import json
import math
import os
import sys

# Cho phép chạy từ bất kỳ thư mục nào: thêm thư mục blink_game vào đường dẫn import
GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, GAME_DIR)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")   # tắt dòng chào của pygame

from settings import UNIT_PX, HEIGHT, RUN_SPEED, JUMP_BUFFER   # noqa: E402
from level import Level, SOLID_TYPES, HAZARD_TYPES             # noqa: E402
from world import World, EV_DEATH, EV_COMPLETE, EV_JUMP, EV_CHECKPOINT  # noqa: E402
from input_sources import JUMP                                  # noqa: E402
from bot import DT, EYE_DELAY, bot_wants_jump, clone_world, DelayedBot  # noqa: E402

KNOWN_TYPES = SOLID_TYPES | HAZARD_TYPES | {"checkpoint", "start", "goal"}
MAX_SECONDS = 600           # bot chạy quá chừng này mà chưa tới đích thì coi như kẹt

# --- Ngưỡng đánh giá độ khó (giây) ---
HARD_WINDOW = 0.20          # cửa sổ bấm hẹp hơn mức này: KHÓ với người chơi bằng mắt
VERY_HARD_WINDOW = 0.12     # hẹp hơn mức này: RẤT KHÓ
MIN_GAP = 0.45              # 2 lệnh nhảy sát nhau hơn mức này: mắt gần như không kịp mở ra rồi nhắm lại
TIGHT_GAP = 0.60            # sát hơn mức này: dồn dập
RESPAWN_BREATH = 0.6        # sau khi hồi sinh phải chạy được ít nhất chừng này giây mới gặp chướng ngại
HORIZON = 2.0               # sau cú nhảy đang đo, phải sống thêm chừng này giây mới tính là qua


def u(px):
    """Đổi pixel sang đơn vị Blender (để báo cáo dễ đối chiếu với Blender)."""
    return px / UNIT_PX


class Report:
    def __init__(self, name):
        self.name = name
        self.errors = []
        self.warnings = []
        self.lines = []      # thông tin thêm
        self.hard = []       # chỗ khó

    def ok(self):
        return not self.errors


# ------------------------------------------------------------
# 1-3. Kiểm tra dữ liệu và hình học
# ------------------------------------------------------------
def check_data(path, rep):
    """Trả về True nếu dữ liệu đủ tốt để nạp màn chơi."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        rep.errors.append(f"JSON không hợp lệ ở dòng {e.lineno}, cột {e.colno}: {e.msg}")
        return False
    except UnicodeDecodeError:
        rep.errors.append("file không phải UTF-8 (hãy lưu lại bằng UTF-8)")
        return False

    if not isinstance(data, dict) or not isinstance(data.get("objects"), list):
        rep.errors.append('thiếu danh sách "objects"')
        return False
    if data.get("unit_px", UNIT_PX) != UNIT_PX:
        rep.warnings.append(f"unit_px = {data.get('unit_px')}, khác {UNIT_PX} trong settings.py")

    good = True
    names = {}
    for i, o in enumerate(data["objects"]):
        label = f"object #{i} ({o.get('name', '?') if isinstance(o, dict) else '?'})"
        if not isinstance(o, dict):
            rep.errors.append(f"{label}: không phải object JSON")
            good = False
            continue
        missing = [k for k in ("type", "left", "top", "width", "height") if k not in o]
        if missing:
            rep.errors.append(f"{label}: thiếu {', '.join(missing)}")
            good = False
            continue
        if o["type"] not in KNOWN_TYPES:
            rep.errors.append(f"{label}: loại '{o['type']}' không có trong game "
                              f"(chỉ dùng {', '.join(sorted(KNOWN_TYPES))})")
            good = False
        nums = [o[k] for k in ("left", "top", "width", "height")]
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in nums):
            rep.errors.append(f"{label}: left/top/width/height phải là số")
            good = False
            continue
        if o["width"] <= 0 or o["height"] <= 0:
            rep.errors.append(f"{label}: width/height phải lớn hơn 0")
            good = False
        name = o.get("name", "")
        low = str(name).lower()   # Blender cho phép "Start.001", "Ground_01"...
        if name:
            if name in names:
                rep.warnings.append(f"trùng tên object '{name}'")
            names[name] = True
            if o["type"] in ("start", "goal"):
                if not low.startswith(o["type"]):
                    rep.warnings.append(f"'{name}' có type '{o['type']}' nhưng tên không bắt đầu bằng '{o['type']}'")
            elif not low.startswith(o["type"] + "_"):
                rep.warnings.append(f"'{name}' có type '{o['type']}' nhưng tên không bắt đầu bằng '{o['type']}_'")

    for kind in ("start", "goal"):
        n = sum(1 for o in data["objects"] if isinstance(o, dict) and o.get("type") == kind)
        if n != 1:
            rep.errors.append(f"cần đúng 1 '{kind}', đang có {n}")
            good = False
    return good


def check_geometry(level, rep):
    objs = level.objects
    solids = [o for o in objs if o.kind in SOLID_TYPES]
    hazards = [o for o in objs if o.kind in HAZARD_TYPES]

    def overlap(a, b, shrink=2):
        """Chồng lên nhau thật sự (bỏ qua chuyện chỉ chạm cạnh hoặc lệch 1-2 pixel do làm tròn)."""
        return a.inflate(-shrink, -shrink).colliderect(b.inflate(-shrink, -shrink))

    def has_ground_under(r):
        return any(s.rect.collidepoint(r.centerx, r.bottom + 2) for s in solids)

    # Nước / gai nằm lẫn trong đất
    for h in hazards:
        for s in solids:
            if overlap(h.rect, s.rect):
                rep.errors.append(f"'{h.name}' chồng lên '{s.name}' (nước/gai nằm trong đất)")

    # Khối đất trùng hẳn / nằm gọn trong khối đất khác: thừa, có thể do nhân bản (Shift+D) quên dời đi
    for i, a in enumerate(solids):
        for b in solids[i + 1:]:
            if a.rect.contains(b.rect) or b.rect.contains(a.rect):
                rep.warnings.append(f"'{a.name}' và '{b.name}' trùng nhau hoặc nằm gọn trong nhau")

    # Hai khối liền nhau lệch độ cao tí xíu (do kéo tay trong Blender): nhân vật vấp vào "bức tường" 1-2 pixel
    for a in solids:
        for b in solids:
            if abs(a.rect.right - b.rect.left) <= 2 and 0 < abs(a.rect.top - b.rect.top) <= 6 \
                    and a.rect.bottom > b.rect.top and b.rect.bottom > a.rect.top:
                rep.warnings.append(f"'{a.name}' và '{b.name}' liền nhau nhưng lệch {abs(a.rect.top - b.rect.top)} "
                                    f"pixel: bậc tí xíu làm nhân vật khựng lại (hãy cho bằng nhau)")
            elif 0 < b.rect.left - a.rect.right <= 8 and abs(a.rect.top - b.rect.top) <= 6:
                rep.warnings.append(f"'{a.name}' và '{b.name}' hở một khe {b.rect.left - a.rect.right} pixel "
                                    f"(quên ghép liền?)")

    # Start / checkpoint / goal
    for o in objs:
        if o.kind not in ("start", "checkpoint", "goal"):
            continue
        for s in solids:
            if overlap(o.rect, s.rect, 4):
                rep.errors.append(f"'{o.name}' bị chôn trong '{s.name}' (đáy phải đặt đúng mặt đất)")
                break
        for h in hazards:
            if overlap(o.rect, h.rect, 0):
                rep.errors.append(f"'{o.name}' chạm vào '{h.name}' (hồi sinh là chết ngay)")
        if not has_ground_under(o.rect):
            msg = f"'{o.name}' không đứng trên đất (đáy ở Z={level_z(o.rect.bottom):.2f})"
            if o.kind == "goal":
                rep.warnings.append(msg)
            else:
                rep.errors.append(msg + ": nhân vật sẽ rơi khi xuất hiện")

    if level.goal.centerx <= level.start.centerx:
        rep.errors.append("cờ đích nằm bên trái điểm bắt đầu")

    for o in objs:
        if o.rect.bottom <= 0:
            rep.warnings.append(f"'{o.name}' nằm hẳn phía trên màn hình (Z > {HEIGHT / UNIT_PX:.2f})")
        if o.rect.top >= HEIGHT:
            rep.warnings.append(f"'{o.name}' nằm hẳn dưới đáy màn hình (Z < 0)")

    if not level.checkpoints:
        rep.warnings.append("màn chưa có checkpoint nào")


def level_z(y_px):
    """Đổi y pixel của pygame về Z của Blender (đáy màn hình = Z 0)."""
    return (HEIGHT - y_px) / UNIT_PX


# ------------------------------------------------------------
# 4-5. Cho bot chơi
# ------------------------------------------------------------
def play(level, policy):
    """Cho bot chơi hết màn. policy(world) trả về set hành động. Trả về (world, các lần chết, các lần nhảy)."""
    w = World(level)
    deaths, jumps = [], []
    for frame in range(round(MAX_SECONDS / DT)):
        x_before = w.player.rect.centerx
        evs = w.step(DT, policy(w))
        if EV_DEATH in evs:
            deaths.append((frame * DT, u(x_before)))
        if EV_JUMP in evs:
            jumps.append(frame)
        if w.state == "complete" or len(deaths) >= 30:   # chết mãi một chỗ thì dừng sớm
            break
    return w, deaths, jumps


def death_text(deaths):
    places = []
    for _, x in deaths:
        if f"x={x:.1f}" not in places:
            places.append(f"x={x:.1f}")
    count = f"ít nhất {len(deaths)}" if len(deaths) >= 30 else str(len(deaths))
    return f"chết {count} lần, ở {', '.join(places[:6])}"


def check_bots(level, rep, detail):
    # --- Bot phản xạ tức thì ---
    w, deaths, jumps = play(level, lambda wd: {JUMP} if bot_wants_jump(wd) else set())
    if deaths or w.state != "complete":
        why = death_text(deaths) if deaths else f"kẹt ở x={u(w.player.rect.centerx):.1f}"
        rep.errors.append(f"bot phản xạ không qua được màn: {why}")
        return
    cps = len(w.reached)
    rep.lines.append(f"[ĐẠT] Bot phản xạ: qua màn sau {w.elapsed:.1f} giây, {len(jumps)} lần nhảy, "
                     f"chạm {cps}/{len(level.checkpoints)} checkpoint")
    if cps < len(level.checkpoints):
        rep.warnings.append("có checkpoint bot không chạm tới (đặt quá cao hoặc lơ lửng?)")

    # --- Bot có độ trễ ---
    bot = DelayedBot(EYE_DELAY)
    w, deaths, _ = play(level, bot.actions)
    if deaths or w.state != "complete":
        why = death_text(deaths) if deaths else f"kẹt ở x={u(w.player.rect.centerx):.1f}"
        rep.errors.append(f"bot trễ {EYE_DELAY}s không qua được màn: {why}")
        return
    rep.lines.append(f"[ĐẠT] Bot trễ {EYE_DELAY}s: qua màn sau {w.elapsed:.1f} giây, không chết")

    check_windows(bot, rep, detail)
    check_respawn_breath(level, rep)


# ------------------------------------------------------------
# 6. Đo cửa sổ bấm cho từng cú nhảy của bot trễ
# ------------------------------------------------------------
def survives(decision, earlier_cmds, press):
    """Chạy lại từ lúc bot quyết định, nhưng lệnh nhảy đến ở khung `press`. Còn sống không?"""
    start, _, _, snap = decision
    w = clone_world(snap, 3000)
    buffer_frames = math.ceil(JUMP_BUFFER / DT) + 1
    jumped_at = None
    f = start
    while True:
        if jumped_at is None:
            if f > press + buffer_frames:
                return False          # bấm mà không nhảy được (bấm lúc đang bay, quá sớm)
            act = {JUMP} if (f == press or f in earlier_cmds) else set()
        else:
            act = {JUMP} if bot_wants_jump(w) else set()   # sau cú nhảy này, để bot phản xạ lo tiếp
        evs = w.step(DT, act)
        if EV_DEATH in evs:
            return False
        if EV_COMPLETE in evs:
            return True
        if jumped_at is None and EV_JUMP in evs and f >= press:
            jumped_at = f
        if jumped_at is not None and f - jumped_at >= HORIZON / DT:
            return True
        f += 1


def check_windows(bot, rep, detail):
    arrivals = [d[1] for d in bot.decisions]
    max_shift = bot.delay_frames
    rows = []
    for i, dec in enumerate(bot.decisions):
        _, arrive, reason, snap = dec
        earlier = {a for a in arrivals if a < arrive}
        lowest = max(earlier) + 1 if earlier else arrive - max_shift
        early = 0
        while early < max_shift and arrive - early - 1 >= max(lowest, arrive - max_shift) \
                and survives(dec, earlier, arrive - early - 1):
            early += 1
        late = 0
        while late < max_shift and survives(dec, earlier, arrive + late + 1):
            late += 1
        x = u(snap.player.rect.right + RUN_SPEED * EYE_DELAY)
        gap = (arrive - arrivals[i - 1]) * DT if i else None
        rows.append((x, reason, early * DT, late * DT, gap))

    if not rows:
        return
    minutes = (arrivals[-1] - arrivals[0]) * DT / 60 or 1 / 60
    gaps = [r[4] for r in rows if r[4] is not None]
    narrowest = sorted(range(len(rows)), key=lambda k: rows[k][2] + rows[k][3])[:3]
    rep.lines.append(f"      Nhịp: {len(rows)} cú nhảy, {len(rows) / minutes:.0f} cú/phút"
                     + (f", 2 cú sát nhất cách nhau {min(gaps):.2f}s" if gaps else "")
                     + f", cửa sổ bấm hẹp nhất {min(r[2] + r[3] + DT for r in rows):.2f}s")
    rep.lines.append(f"      (cửa sổ bấm = được nhảy sớm/muộn bao nhiêu giây so với lúc bot bấm mà vẫn qua, "
                     f"đo tối đa ±{max_shift * DT:.2f}s)")
    for k, (x, reason, early, late, gap) in enumerate(rows):
        win = early + late + DT
        notes = []
        if win < VERY_HARD_WINDOW:
            notes.append("RẤT KHÓ: cửa sổ quá hẹp")
        elif win < HARD_WINDOW:
            notes.append("KHÓ: cửa sổ hẹp")
        if k in narrowest and not notes:
            notes.append("một trong 3 chỗ hẹp nhất màn")
        if notes or detail:
            if late < 0.05 and early >= 0.1:
                notes.append("nên nhắm mắt SỚM hơn một chút")
            elif early < 0.05 and late >= 0.1:
                notes.append("đừng nhắm sớm, chờ sát mép")
        if gap is not None and gap < MIN_GAP:
            notes.append(f"RẤT KHÓ: chỉ {gap:.2f}s sau cú nhảy trước, mắt không kịp mở ra")
        elif gap is not None and gap < TIGHT_GAP:
            notes.append(f"dồn dập: {gap:.2f}s sau cú nhảy trước")
        line = (f"x={x:6.1f}  {reason:<7} sớm {early:.2f}s / muộn {late:.2f}s"
                + (f"  <- {'; '.join(notes)}" if notes else ""))
        if notes or detail:
            rep.hard.append(line)


def check_respawn_breath(level, rep):
    """Sau khi xuất hiện ở start/checkpoint phải có thời gian chuẩn bị trước chướng ngại đầu tiên."""
    for marker, name in [(level.start, "start")] + [(c, "checkpoint") for c in level.checkpoints]:
        w = World(level)
        w.respawn_point = w.spawn_from(marker)
        w.player.place(*w.respawn_point)
        for frame in range(round(5 / DT)):
            if w.player.on_ground and bot_wants_jump(w):
                if frame * DT < RESPAWN_BREATH:
                    rep.warnings.append(f"{name} ở x={u(marker.centerx):.1f}: chỉ {frame * DT:.2f}s sau khi "
                                        f"xuất hiện đã phải nhảy (nên chừa ≥ {RESPAWN_BREATH}s)")
                break
            w.step(DT, set())
            if w.state != "playing":
                break


# ------------------------------------------------------------
def check_level(path, detail):
    rep = Report(os.path.basename(path))
    if not check_data(path, rep):
        return rep
    try:
        level = Level(path)
    except Exception as e:   # noqa: BLE001 - báo mọi lỗi nạp màn cho người làm màn
        rep.errors.append(f"không nạp được màn: {e}")
        return rep
    rep.lines.append(f"[ĐẠT] JSON hợp lệ: {len(level.objects)} object, dài {u(level.width):.0f} đơn vị, "
                     f"{len(level.checkpoints)} checkpoint")
    check_geometry(level, rep)
    if rep.ok():
        check_bots(level, rep, detail)
    return rep


def print_report(rep):
    print(f"\n=== {rep.name} ===")
    for line in rep.lines:
        print("  " + line)
    if rep.hard:
        print("  Chỗ khó cho người chơi bằng mắt:")
        for line in rep.hard:
            print("    " + line)
    for wmsg in rep.warnings:
        print("  [CẢNH BÁO] " + wmsg)
    for e in rep.errors:
        print("  [LỖI] " + e)
    print(f"  KẾT QUẢ: {'ĐẠT' if rep.ok() else 'LỖI'}")


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")   # in được tiếng Việt trên cửa sổ dòng lệnh Windows
    except (AttributeError, ValueError):
        pass
    detail = "--chi-tiet" in argv
    files = [a for a in argv if not a.startswith("--")]
    if not files:
        files = sorted(glob.glob(os.path.join(GAME_DIR, "levels", "*.json")))
    if not files:
        print("Không tìm thấy file màn chơi nào trong levels/")
        return 1

    reports = []
    for path in files:
        rep = check_level(path, detail)
        print_report(rep)
        reports.append(rep)

    bad = [r.name for r in reports if not r.ok()]
    print(f"\nTổng kết: {len(reports) - len(bad)}/{len(reports)} màn đạt"
          + (f". Màn lỗi: {', '.join(bad)}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
