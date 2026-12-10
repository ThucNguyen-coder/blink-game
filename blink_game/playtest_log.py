# ============================================================
# playtest_log.py - GHI LẠI MỖI LƯỢT CHƠI THỬ
# ------------------------------------------------------------
# Mỗi lần vào một màn, game tạo 1 file CSV trong playtest_logs/, VD:
#   playtest_logs/2026-12-10_21-30-05_level_01.csv
#
# Mỗi dòng là một sự kiện:
#   thoi_gian  : giây kể từ lúc vào màn (thời gian chơi thật, không tính lúc tạm dừng)
#   su_kien    : bat_dau, lenh_nhay, nhay, chet, hoi_sinh, checkpoint,
#                qua_man, choi_lai, tam_dung, tiep_tuc, thoat
#   x, y       : toạ độ nhân vật (pixel trong màn chơi)
#   nguon      : lệnh đến từ đâu: phim / mat / ca_hai (chỉ có ở lenh_nhay, nhay)
#   chi_tiet   : thêm thông tin, VD nguyên nhân chết: nuoc / gai / roi
#
# Mở được bằng Excel, hoặc chạy:  python tools/xem_log.py
# File CSV ghi bằng utf-8-sig để Excel đọc đúng tiếng Việt.
# ============================================================

import csv
import datetime
import os
import sys

# Bản .exe: ghi log cạnh file .exe (xem giải thích trong save_data.py)
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DIR = os.path.join(BASE_DIR, "playtest_logs")
COLUMNS = ["thoi_gian", "su_kien", "x", "y", "nguon", "chi_tiet"]


class PlaytestLog:
    def __init__(self, level_name, folder=DEFAULT_DIR, info=""):
        self.path = None
        self.file = None
        self.writer = None
        try:
            os.makedirs(folder, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            path = os.path.join(folder, f"{stamp}_{level_name}.csv")
            n = 2
            while os.path.exists(path):          # 2 lượt trong cùng 1 giây
                path = os.path.join(folder, f"{stamp}_{level_name}_{n}.csv")
                n += 1
            self.file = open(path, "w", newline="", encoding="utf-8-sig")
            self.path = path
            self.writer = csv.writer(self.file)
            self.writer.writerow(COLUMNS)
        except OSError as e:     # không ghi được log thì thôi, game vẫn chạy
            print("Không tạo được file log chơi thử:", e)
        self.write(0.0, "bat_dau", detail=f"{level_name};{info}")

    def write(self, t, event, x="", y="", source="", detail=""):
        if self.writer is None:
            return
        try:
            self.writer.writerow([f"{t:.2f}", event, x, y, source, detail])
            self.file.flush()     # game có crash thì log vẫn còn tới dòng cuối
        except (OSError, ValueError):
            pass

    def close(self, t=None, reason="thoat"):
        if self.file is None:
            return
        if t is not None:
            self.write(t, reason)
        try:
            self.file.close()
        except OSError:
            pass
        self.file = self.writer = None
