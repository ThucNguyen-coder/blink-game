# ============================================================
# save_data.py - LƯU TIẾN ĐỘ VÀ CÀI ĐẶT
# ------------------------------------------------------------
# Mọi thứ cần nhớ giữa các lần chơi nằm trong 1 file save_data.json:
#   - unlocked : tên các màn đã mở, VD ["level_01", "level_02"]
#   - records  : kỷ lục từng màn, VD {"level_01": {"time": 41.2, "deaths": 3}}
#   - settings : âm lượng, bật/tắt mắt, độ nhạy mắt, chế độ dễ...
#
# File có thể bị hỏng (tắt máy giữa chừng, ai đó sửa tay sai cú pháp).
# Khi đó game KHÔNG được crash: ta đổi tên file hỏng thành
# save_data.json.hong để còn xem lại, rồi dùng giá trị mặc định.
# ============================================================

import copy
import json
import os
import sys

# Khi chạy bằng file .exe (PyInstaller), code nằm trong thư mục _internal;
# file lưu phải nằm cạnh file .exe để người chơi thấy và xoá được.
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PATH = os.path.join(BASE_DIR, "save_data.json")

DEFAULT_SETTINGS = {
    "volume": 0.6,            # âm lượng chung 0..1
    "music": True,            # nhạc nền bật/tắt
    "eye_enabled": True,      # điều khiển bằng mắt
    "pause_no_face": True,    # mất khuôn mặt thì tạm dừng
    "eye_close_time": 0.30,   # phải nhắm bao lâu mới nhảy (0.2 - 0.5 giây)
    "easy_mode": False,       # chế độ dễ: cả game chạy chậm lại còn 80%
}


class SaveData:
    def __init__(self, path=DEFAULT_PATH):
        self.path = path
        self.unlocked = []
        self.records = {}
        self.settings = dict(DEFAULT_SETTINGS)
        self.load_error = None       # chuỗi mô tả lỗi nếu file hỏng, để game báo
        self.load()

    # ------------------------------------------------------------
    def load(self):
        if not os.path.exists(self.path):
            return
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("nội dung không phải một đối tượng JSON")
        except (OSError, ValueError) as e:     # json.JSONDecodeError là con của ValueError
            self.load_error = str(e)
            self._backup_broken_file()
            return

        # Đọc từng phần, bỏ qua phần nào sai kiểu thay vì vứt cả file
        unlocked = data.get("unlocked", [])
        if isinstance(unlocked, list):
            self.unlocked = [u for u in unlocked if isinstance(u, str)]

        records = data.get("records", {})
        if isinstance(records, dict):
            for name, r in records.items():
                try:
                    self.records[name] = {"time": float(r["time"]), "deaths": int(r["deaths"])}
                except (TypeError, KeyError, ValueError):
                    pass

        settings = data.get("settings", {})
        if isinstance(settings, dict):
            for key, default in DEFAULT_SETTINGS.items():
                value = settings.get(key, default)
                # Chỉ nhận giá trị đúng kiểu với mặc định (bool phải là bool, số phải là số)
                if isinstance(default, bool):
                    ok = isinstance(value, bool)
                else:
                    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
                self.settings[key] = value if ok else default
        self.settings["volume"] = max(0.0, min(1.0, float(self.settings["volume"])))
        self.settings["eye_close_time"] = max(0.2, min(0.5, float(self.settings["eye_close_time"])))

    def _backup_broken_file(self):
        try:
            os.replace(self.path, self.path + ".hong")
        except OSError:
            pass

    def save(self):
        """Ghi ra file tạm rồi mới đổi tên: tắt máy giữa chừng cũng không làm hỏng file cũ."""
        data = {"unlocked": self.unlocked, "records": self.records, "settings": self.settings}
        tmp = self.path + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
            return True
        except OSError as e:
            print("Không lưu được tiến độ:", e)
            return False

    # ------------------------------------------------------------
    def is_unlocked(self, level_names, name):
        """Màn đầu tiên luôn mở. Các màn khác mở khi đã qua màn trước nó."""
        return bool(level_names) and (name == level_names[0] or name in self.unlocked)

    def unlock(self, name):
        if name not in self.unlocked:
            self.unlocked.append(name)

    def submit_result(self, name, seconds, deaths):
        """Ghi kết quả 1 lượt qua màn. Trả về True nếu là kỷ lục mới (nhanh hơn)."""
        old = self.records.get(name)
        if old is None or seconds < old["time"]:
            self.records[name] = {"time": round(seconds, 2), "deaths": int(deaths)}
            return True
        return False

    def snapshot(self):
        return copy.deepcopy({"unlocked": self.unlocked, "records": self.records,
                              "settings": self.settings})
