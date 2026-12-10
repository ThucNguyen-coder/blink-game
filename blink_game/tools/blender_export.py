# ============================================================
# tools/blender_export.py - XUẤT MÀN CHƠI TỪ BLENDER RA JSON
# ------------------------------------------------------------
# !!! CHƯA CHẠY THỬ TRÊN BLENDER !!!
# Script được viết cho Blender 2.8 trở lên (đã kiểm tra phần tính toán bằng
# một bpy giả lập, nhưng chưa chạy trong Blender thật). Lần đầu dùng, hãy xuất
# thử level_01 dựng lại trong Blender rồi so với levels/level_01.json.
# Nếu lỗi, chụp màn hình cửa sổ System Console gửi cho nhóm.
#
# CÁCH DÙNG (chi tiết trong tools/HUONG_DAN_BLENDER.md):
#   1. Lưu file .blend trước (Ctrl+S).
#   2. Mở tab "Scripting" > Open > chọn file này > bấm nút ▶ (Run Script).
#   3. File JSON được ghi cạnh file .blend, cùng tên. VD: man_06.blend -> man_06.json
#      (muốn ghi chỗ khác thì sửa OUTPUT_PATH bên dưới).
#   4. Chép file JSON vào blink_game/levels/ rồi chạy:  python tools/check_levels.py
#
# QUY ƯỚC (khớp với level.py):
#   - 1 đơn vị Blender = 64 pixel. Đáy màn hình = Z 0. Trục Z hướng lên.
#   - Nhìn từ phía trước (phím số 1 trên bàn phím số): X sang phải, Z lên trên.
#     Trục Y (chiều sâu) bị bỏ qua.
#   - Loại khối lấy từ TIỀN TỐ tên object (không phân biệt hoa thường):
#       ground_...  grass_...  water_...  spike_...  checkpoint_...
#       start       goal       (đúng 1 cái mỗi loại)
#     Object có tên khác (Camera, Light, trang trí...) bị bỏ qua.
#   - Với khối lưới (Mesh): lấy hình hộp bao quanh khối (bounding box) theo X và Z,
#     tính cả modifier (VD Array). Vì vậy gốc toạ độ (origin) đặt đâu cũng được.
#   - Với Empty: gốc của Empty = điểm GIỮA ĐÁY của khối, kích thước lấy mặc định
#     (start 0.6 x 1, goal 0.5 x 2, checkpoint 0.3 x 1.5).
#
# Định dạng xuất ra (giống levels/level_01.json):
#   {"unit_px": 64, "objects": [{"type": "ground", "name": "ground_01",
#                                "left": 0, "top": 4, "width": 12, "height": 4}, ...]}
#   left = cạnh trái (X nhỏ nhất), top = cạnh trên (Z lớn nhất), đơn vị Blender.
# ============================================================

import json
import os

# ---------------- CẤU HÌNH (sửa ở đây nếu cần) ----------------
OUTPUT_PATH = ""        # "" = cạnh file .blend, cùng tên. Hoặc đường dẫn đầy đủ, VD r"D:\blink_game\levels\level_06.json"
EXPORT_HIDDEN = False   # False: bỏ qua object đang bị ẩn (con mắt tắt). True: xuất cả object ẩn
UNIT_PX = 64            # phải giống UNIT_PX trong settings.py
DECIMALS = 3            # làm tròn toạ độ, tránh số kiểu 3.9999999

# Loại khối mà game hiểu (giống level.py)
PREFIX_TYPES = ("ground", "grass", "water", "spike", "checkpoint")
SINGLE_TYPES = ("start", "goal")

# Kích thước mặc định khi dùng Empty (rộng, cao) theo đơn vị Blender
EMPTY_SIZE = {
    "start": (0.6, 1.0),
    "goal": (0.5, 2.0),
    "checkpoint": (0.3, 1.5),
    "spike": (1.0, 0.5),
}
GEOMETRY_TYPES = {"MESH", "CURVE", "SURFACE", "META", "FONT"}


# ============================================================
# PHẦN 1: TÍNH TOÁN THUẦN (không dùng bpy, nên kiểm tra được ngoài Blender)
# ============================================================
def classify(name):
    """Tên object -> loại khối, hoặc None nếu không phải khối của game.
    'ground_01' -> 'ground', 'ground_01.001' -> 'ground', 'start' / 'Start.001' -> 'start'."""
    low = name.lower()
    for t in PREFIX_TYPES:
        if low.startswith(t + "_"):
            return t
    for t in SINGLE_TYPES:
        if low == t or low.startswith(t + ".") or low.startswith(t + "_"):
            return t
    return None


def box_from_corners(corners):
    """Các góc (x, y, z) trong toạ độ thế giới -> (left, top, width, height) theo X và Z."""
    xs = [c[0] for c in corners]
    zs = [c[2] for c in corners]
    left, right = min(xs), max(xs)
    bottom, top = min(zs), max(zs)
    return left, top, right - left, top - bottom


def box_from_empty(kind, location):
    """Empty: gốc là điểm giữa đáy. Trả về (left, top, width, height)."""
    w, h = EMPTY_SIZE.get(kind, (1.0, 1.0))
    x, _, z = location
    return x - w / 2, z + h, w, h


def build_level(items):
    """
    items: list (tên, loại, (left, top, width, height)).
    Trả về (dữ liệu JSON, danh sách lỗi, danh sách cảnh báo).
    """
    errors, warnings = [], []

    def r(v):
        v = round(v, DECIMALS)
        return int(v) if v == int(v) else v    # 4.0 -> 4 cho file JSON gọn

    objects = []
    for name, kind, (left, top, width, height) in items:
        if width <= 1e-6 or height <= 1e-6:
            errors.append(f"'{name}' dẹt (rộng hoặc cao bằng 0) khi nhìn từ phía trước. "
                          f"Có thể bạn kéo dãn theo trục Y thay vì Z?")
            continue
        if top - height < -0.01:
            warnings.append(f"'{name}' thò xuống dưới Z 0 (dưới đáy màn hình)")
        objects.append({"type": kind, "name": name, "left": r(left), "top": r(top),
                        "width": r(width), "height": r(height)})

    for t in SINGLE_TYPES:
        n = sum(1 for o in objects if o["type"] == t)
        if n != 1:
            errors.append(f"cần đúng 1 object '{t}', đang có {n}")
    if not any(o["type"] == "checkpoint" for o in objects):
        warnings.append("màn chưa có checkpoint nào")

    names = [o["name"] for o in objects]
    for n in sorted({n for n in names if names.count(n) > 1}):
        warnings.append(f"trùng tên '{n}'")

    # start lên đầu, goal xuống cuối, còn lại xếp từ trái sang phải cho dễ đọc
    order = {"start": 0, "goal": 2}
    objects.sort(key=lambda o: (order.get(o["type"], 1), o["left"], -o["top"]))
    return {"unit_px": UNIT_PX, "objects": objects}, errors, warnings


def to_json_text(data):
    """Mỗi object một dòng, giống levels/level_01.json, dễ xem bằng git diff."""
    lines = ",\n".join("    " + json.dumps(o, ensure_ascii=False) for o in data["objects"])
    return '{\n  "unit_px": %d,\n  "objects": [\n%s\n  ]\n}\n' % (data["unit_px"], lines)


# ============================================================
# PHẦN 2: ĐỌC SCENE BLENDER (cần bpy)
# ============================================================
def collect_items(bpy, mathutils):
    """Đọc mọi object trong scene hiện tại. Trả về (items, tên bỏ qua vì ẩn, tên không rõ loại)."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    items, hidden, unknown = [], [], []
    for obj in bpy.context.scene.objects:
        kind = classify(obj.name)
        if kind is None:
            if obj.type in GEOMETRY_TYPES:
                unknown.append(obj.name)
            continue
        if not EXPORT_HIDDEN and not obj.visible_get():
            hidden.append(obj.name)
            continue

        if obj.type in GEOMETRY_TYPES:
            ev = obj.evaluated_get(depsgraph)      # bản đã áp modifier (Array, Mirror...)
            mw = ev.matrix_world
            corners = [mw @ mathutils.Vector(c) for c in ev.bound_box]
            box = box_from_corners([(v.x, v.y, v.z) for v in corners])
        elif obj.type == "EMPTY":
            loc = obj.matrix_world.translation
            box = box_from_empty(kind, (loc.x, loc.y, loc.z))
        else:
            unknown.append(f"{obj.name} (loại {obj.type})")
            continue
        items.append((obj.name, kind, box))
    return items, hidden, unknown


def output_path(bpy):
    if OUTPUT_PATH:
        return bpy.path.abspath(OUTPUT_PATH)
    if not bpy.data.filepath:
        return None
    blend = bpy.data.filepath
    return os.path.splitext(blend)[0] + ".json"


def show_popup(bpy, title, lines, icon="INFO"):
    """Hiện thông báo nhỏ trong Blender (ngoài ra mọi thứ đều in ra System Console)."""
    def draw(self, context):
        for line in lines[:15]:
            self.layout.label(text=line)
    try:
        bpy.context.window_manager.popup_menu(draw, title=title, icon=icon)
    except Exception:   # noqa: BLE001 - popup chỉ để tiện, lỗi thì thôi
        pass


def main():
    import bpy
    import mathutils

    print("\n========== XUẤT MÀN CHƠI ==========")
    path = output_path(bpy)
    if path is None:
        msg = "Hãy lưu file .blend trước (Ctrl+S), rồi chạy lại script."
        print("LỖI: " + msg)
        show_popup(bpy, "Chưa xuất được", [msg], "ERROR")
        return

    items, hidden, unknown = collect_items(bpy, mathutils)
    data, errors, warnings = build_level(items)
    if hidden:
        warnings.append(f"bỏ qua {len(hidden)} object đang ẩn: {', '.join(hidden[:5])}"
                        + (" ..." if len(hidden) > 5 else ""))
    if unknown:
        warnings.append(f"bỏ qua {len(unknown)} object không có tiền tố hợp lệ: {', '.join(unknown[:5])}"
                        + (" ..." if len(unknown) > 5 else ""))

    for w in warnings:
        print("CẢNH BÁO: " + w)
    for e in errors:
        print("LỖI: " + e)

    if errors:
        print("=> KHÔNG ghi file vì còn lỗi. Sửa xong chạy lại.")
        show_popup(bpy, "Chưa xuất được: còn lỗi", errors + warnings, "ERROR")
        return

    with open(path, "w", encoding="utf-8") as f:
        f.write(to_json_text(data))
    counts = {}
    for o in data["objects"]:
        counts[o["type"]] = counts.get(o["type"], 0) + 1
    summary = ", ".join(f"{n} {t}" for t, n in sorted(counts.items()))
    print(f"Đã ghi {len(data['objects'])} object ({summary})")
    print(f"vào: {path}")
    print("Tiếp theo: chép file vào blink_game/levels/ rồi chạy  python tools/check_levels.py")
    show_popup(bpy, "Đã xuất màn chơi", [f"{len(data['objects'])} object: {summary}", path] + warnings)


if __name__ == "__main__":
    main()
