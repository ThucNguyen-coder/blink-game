# ============================================================
# main.py - CHẠY GAME
# ------------------------------------------------------------
# Cách chạy:   python main.py                    (menu chính, mắt + bàn phím)
#              python main.py --no-eye           (chỉ bàn phím, lần này thôi)
#              python main.py levels/abc.json    (vào thẳng một màn để thử)
#
# File này chỉ lo phần "khung": cửa sổ, vòng lặp game, âm thanh, webcam,
# file lưu, và chồng các màn hình (scene). Từng màn hình nằm trong scenes.py,
# luật chơi nằm trong world.py.
# ============================================================

import glob
import os
import sys
from collections import namedtuple

import pygame

from settings import WIDTH, HEIGHT, FPS, TITLE, EYE_ENABLED
from input_sources import KeyboardInput, JUMP
from save_data import SaveData, DEFAULT_PATH as DEFAULT_SAVE
from playtest_log import DEFAULT_DIR as DEFAULT_LOG_DIR
from sfx import Sfx
from ui import Fonts, draw_text, WHITE
from scenes import (FrameInput, MenuScene, PlayScene, CalibrationScene, read_level_title)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEVELS_DIR = os.path.join(BASE_DIR, "levels")

# stem: tên file không có đuôi (dùng làm khoá trong file lưu), title: tên hiện trên màn hình
LevelInfo = namedtuple("LevelInfo", "stem path title")


def scan_levels(folder=LEVELS_DIR):
    """Mọi file levels/*.json, xếp theo tên: level_01, level_02, ..."""
    levels = []
    for i, path in enumerate(sorted(glob.glob(os.path.join(folder, "*.json")))):
        stem = os.path.splitext(os.path.basename(path))[0]
        name = read_level_title(path, "")
        levels.append(LevelInfo(stem, path, f"Màn {i + 1}: {name}" if name else f"Màn {i + 1}"))
    return levels


class App:
    def __init__(self, levels_dir=LEVELS_DIR, save_path=DEFAULT_SAVE, log_dir=DEFAULT_LOG_DIR,
                 use_eye=True, eye=None, calibrate_on_start=True):
        """
        use_eye: False = lần chạy này không dùng mắt (cờ --no-eye), không đổi cài đặt đã lưu.
        eye    : truyền đồ giả vào khi kiểm thử, khỏi cần webcam.
        """
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.running = True
        self.message, self.message_timer = "", 0.0

        self.save = SaveData(save_path)
        if self.save.load_error:
            self.show_message("File lưu bị hỏng, đã tạo lại từ đầu", 4)
        self.levels = scan_levels(levels_dir)
        self.log_dir = log_dir
        self.keyboard = KeyboardInput()

        s = self.save.settings
        self.sfx = Sfx(s["volume"], s["music"])

        self.eye = None
        self._fake_eye = eye
        if use_eye and s["eye_enabled"]:
            self.enable_eye()

        self.stack = []
        self.push(MenuScene(self))
        if self.eye is not None and calibrate_on_start:
            self.push(CalibrationScene(self))
        self.apply_settings()
        self.sfx.start_music()

    # ------------------------------------------------------------
    # Chồng scene
    # ------------------------------------------------------------
    @property
    def scene(self):
        return self.stack[-1]

    def push(self, scene):
        self.stack.append(scene)
        scene.on_enter()

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop().on_exit()
            self.scene.on_enter()

    def switch(self, scene):
        self.stack.pop().on_exit()
        self.push(scene)

    def back_to_menu(self):
        while len(self.stack) > 1:
            self.stack.pop().on_exit()
        self.scene.on_enter()

    def quit(self):
        self.running = False

    # ------------------------------------------------------------
    # Màn chơi
    # ------------------------------------------------------------
    def next_level_index(self):
        """Nút "Chơi": màn đầu tiên đã mở mà chưa qua, nếu qua hết thì màn cuối đã mở."""
        names = [lv.stem for lv in self.levels]
        last_open = 0
        for i, lv in enumerate(self.levels):
            if not self.save.is_unlocked(names, lv.stem):
                break
            last_open = i
            if lv.stem not in self.save.records:
                return i
        return last_open

    def start_level(self, index):
        if not self.levels:
            self.show_message("Không có màn chơi nào trong thư mục levels/", 3)
            return
        self.start_level_info(self.levels[index], index)

    def start_level_info(self, info, index=None):
        try:
            scene = PlayScene(self, info, index)
        except Exception as e:        # file màn chơi hỏng: báo lỗi, ở lại màn hình hiện tại
            print(f"Không mở được {info.path}: {e}")
            self.show_message(f"Không mở được {os.path.basename(info.path)}", 4)
            return
        while len(self.stack) > 1:
            self.stack.pop().on_exit()
        self.push(scene)

    def finish_level(self, play, seconds, deaths):
        """Gọi khi qua màn: mở màn tiếp theo, ghi kỷ lục, lưu file. Trả về True nếu kỷ lục mới."""
        self.save.unlock(play.info.stem)
        if play.index is not None and play.index + 1 < len(self.levels):
            self.save.unlock(self.levels[play.index + 1].stem)
        new_record = self.save.submit_result(play.info.stem, seconds, deaths)
        self.save.save()
        return new_record

    # ------------------------------------------------------------
    # Mắt và cài đặt
    # ------------------------------------------------------------
    def enable_eye(self):
        if self.eye is not None:
            return True
        try:
            if self._fake_eye is not None:
                self.eye = self._fake_eye
            else:
                from eye_input import EyeInput   # chỉ nạp MediaPipe khi thật sự dùng mắt
                self.eye = EyeInput()
            self.apply_settings()
            return True
        except Exception as e:
            print("Không bật được điều khiển bằng mắt:", e)
            self.show_message("Không bật được webcam, chơi bằng bàn phím", 4)
            self.eye = None
            return False

    def disable_eye(self, message=None):
        if self.eye is not None:
            self.eye.close()
            self.eye = None
        if message:
            self.show_message(message)

    def eye_active(self):
        return self.eye is not None

    def eye_snapshot(self):
        return self.eye.snapshot() if self.eye is not None else None

    def apply_settings(self):
        s = self.save.settings
        self.sfx.set_volume(s["volume"])
        self.sfx.set_music(s["music"])
        if self.eye is not None:
            self.eye.set_long_close_time(s["eye_close_time"])

    def show_message(self, text, seconds=1.5):
        self.message, self.message_timer = text, seconds

    # ------------------------------------------------------------
    # Vòng lặp
    # ------------------------------------------------------------
    def frame(self, dt, events):
        """Một khung hình: đọc điều khiển, cập nhật scene trên cùng. Kiểm thử gọi thẳng hàm này."""
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False

        if self.eye is not None and getattr(self.eye, "error", None):
            err = self.eye.error
            self.disable_eye(f"Lỗi webcam: {err}")

        key_jump = JUMP in self.keyboard.poll(events)
        eye_jump = self.eye is not None and JUMP in self.eye.poll(events)
        inp = FrameInput(events, key_jump, eye_jump, self.eye_snapshot())
        self.scene.update(dt, inp)
        self.message_timer -= dt

    def draw(self):
        self.scene.draw(self.screen)
        if self.message_timer > 0 and self.message:
            f = self.fonts.normal
            w = f.size(self.message)[0] + 40
            box = pygame.Rect(WIDTH // 2 - w // 2, 118, w, 40)
            pygame.draw.rect(self.screen, (20, 22, 34), box, border_radius=12)
            draw_text(self.screen, self.message, f, box.center, WHITE, center=True)

    def run(self):
        while self.running:
            # Giới hạn dt để khi kéo cửa sổ (game bị đứng hình) nhân vật không "xuyên tường"
            dt = min(self.clock.tick(FPS) / 1000, 1 / 30)
            self.frame(dt, pygame.event.get())
            if not self.running:
                break
            self.draw()
            pygame.display.flip()
        self.close()

    def close(self):
        while self.stack:
            self.stack.pop().on_exit()
        self.disable_eye()
        self.sfx.stop_music()
        pygame.quit()


def self_check():
    """Chạy "GameChopMat.exe --kiem-tra" trên máy khác để xem bản đóng gói có đủ thứ không.
    Không mở cửa sổ, không mở webcam. Kết quả ghi ra kiem_tra.txt cạnh file .exe / main.py."""
    import glob
    import traceback
    import numpy as np
    from level import Level

    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else BASE_DIR
    lines, ok = [], True

    def check(name, fn):
        nonlocal ok
        try:
            lines.append(f"ĐẠT  {name}: {fn()}")
        except Exception:
            ok = False
            lines.append(f"LỖI  {name}:\n{traceback.format_exc()}")

    def levels():
        files = sorted(glob.glob(os.path.join(LEVELS_DIR, "*.json")))
        for f in files:
            Level(f)
        return f"{len(files)} màn"

    def mediapipe():
        from blink_detector import EyeTracker
        tracker = EyeTracker()
        result = tracker.process(np.zeros((480, 640, 3), np.uint8), 0)
        tracker.close()
        return f"nạp model được, ảnh đen -> {result} (đúng: None, vì không có mặt)"

    def font():
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        pygame.init()
        from ui import load_font
        return f"chữ 'Chớp mắt' rộng {load_font(20).size('Chớp mắt')[0]} px"

    check("Màn chơi", levels)
    check("MediaPipe", mediapipe)
    check("Font tiếng Việt", font)
    lines.append("KẾT QUẢ: " + ("ĐẠT" if ok else "CÓ LỖI"))
    with open(os.path.join(base, "kiem_tra.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--kiem-tra" in args:
        sys.exit(self_check())
    use_eye = EYE_ENABLED and "--no-eye" not in args
    paths = [a for a in args if not a.startswith("--")]
    app = App(use_eye=use_eye, calibrate_on_start=not paths)
    if paths:
        path = os.path.abspath(paths[0])
        stem = os.path.splitext(os.path.basename(path))[0]
        known = [i for i, lv in enumerate(app.levels) if os.path.abspath(lv.path) == path]
        if known:
            app.start_level(known[0])
        else:
            app.start_level_info(LevelInfo(stem, path, stem))
        if app.eye is not None:      # hiệu chỉnh trước rồi mới vào màn
            app.push(CalibrationScene(app))
    app.run()
