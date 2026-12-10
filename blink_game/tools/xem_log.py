# ============================================================
# tools/xem_log.py - TÓM TẮT LOG CHƠI THỬ
# ------------------------------------------------------------
# Cách chạy (trong thư mục blink_game):
#     python tools/xem_log.py                  (đọc mọi file trong playtest_logs/)
#     python tools/xem_log.py a.csv b.csv      (chỉ đọc vài file)
#     python tools/xem_log.py --top 5          (chỉ in 5 điểm chết nhiều nhất mỗi màn)
#
# In ra cho từng màn:
#   - số lượt chơi, số lượt qua màn, thời gian qua màn nhanh nhất / trung bình
#   - tổng số lần chết, chia theo nguyên nhân (nước / gai / rơi)
#   - lệnh nhảy đến từ mắt hay phím
#   - CÁC ĐIỂM CHẾT NHIỀU NHẤT, theo toạ độ x tính bằng đơn vị Blender
#     (1 đơn vị = 64 px), để nhóm làm màn mở Blender ra sửa đúng chỗ.
# ============================================================

import csv
import glob
import os
import sys
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(BASE_DIR, "playtest_logs")
UNIT_PX = 64
CAUSE_NAMES = {"nuoc": "nước", "gai": "gai", "roi": "rơi"}


def read_run(path):
    """Đọc 1 file log. Trả về (tên màn, danh sách dòng) hoặc None nếu file không đọc được."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
    except (OSError, csv.Error, UnicodeDecodeError) as e:
        print(f"Bỏ qua {os.path.basename(path)}: {e}")
        return None
    if not rows or rows[0].get("su_kien") != "bat_dau":
        print(f"Bỏ qua {os.path.basename(path)}: không đúng định dạng log")
        return None
    level = rows[0].get("chi_tiet", "").split(";")[0] or "?"
    return level, rows


def summarize(paths, top=10):
    runs = defaultdict(list)
    for p in paths:
        r = read_run(p)
        if r:
            runs[r[0]].append(r[1])
    if not runs:
        print("Chưa có log nào. Chơi vài lượt rồi chạy lại.")
        return

    for level in sorted(runs):
        all_rows = runs[level]
        deaths = Counter()
        causes = Counter()
        sources = Counter()
        finish_times = []
        for rows in all_rows:
            for r in rows:
                ev = r.get("su_kien")
                if ev == "chet":
                    try:
                        unit = int(float(r["x"]) // UNIT_PX)
                    except (TypeError, ValueError):
                        continue
                    deaths[unit] += 1
                    causes[r.get("chi_tiet") or "?"] += 1
                elif ev == "nhay":
                    sources[r.get("nguon") or "?"] += 1
                elif ev == "qua_man":
                    try:
                        finish_times.append(float(r["chi_tiet"].split("s;")[0]))
                    except (ValueError, KeyError, AttributeError):
                        pass

        total_deaths = sum(deaths.values())
        print("=" * 60)
        print(f"MÀN {level}")
        print("=" * 60)
        print(f"Lượt chơi: {len(all_rows)}    Qua màn: {len(finish_times)}")
        if finish_times:
            avg = sum(finish_times) / len(finish_times)
            print(f"Thời gian qua màn: nhanh nhất {min(finish_times):.1f}s, trung bình {avg:.1f}s")
        print(f"Tổng số lần chết: {total_deaths}"
              + (f"  (trung bình {total_deaths / len(all_rows):.1f} mỗi lượt)" if all_rows else ""))
        if causes:
            print("Nguyên nhân: " + ", ".join(f"{CAUSE_NAMES.get(c, c)} {n}" for c, n in causes.most_common()))
        if sources:
            total = sum(sources.values())
            print("Lệnh nhảy: " + ", ".join(f"{s} {n} ({n * 100 // total}%)" for s, n in sources.most_common()))

        if deaths:
            print(f"\nĐiểm chết nhiều nhất (x theo đơn vị Blender):")
            biggest = deaths.most_common(1)[0][1]
            for unit, n in deaths.most_common(top):
                bar = "#" * max(1, round(n * 30 / biggest))
                print(f"  x = {unit:4d} .. {unit + 1:<4d} {n:4d} lần  {bar}")
        print()


def main(argv):
    top = 10
    if "--top" in argv:
        i = argv.index("--top")
        try:
            top = int(argv[i + 1])
        except (IndexError, ValueError):
            print("Cách dùng: --top <số>")
            return 1
        argv = argv[:i] + argv[i + 2:]
    paths = argv or sorted(glob.glob(os.path.join(LOG_DIR, "*.csv")))
    summarize(paths, top)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
