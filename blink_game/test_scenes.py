# ============================================================
# test_scenes.py - KIỂM THỬ CÁC MÀN HÌNH (KHÔNG MỞ CỬA SỔ, KHÔNG CẦN WEBCAM)
# ------------------------------------------------------------
# Cách chạy:   python test_scenes.py
#
# Chạy game "không đầu" (headless): SDL_VIDEODRIVER=dummy nên không hiện cửa sổ,
# SDL_AUDIODRIVER=dummy nên không cần loa. Mắt được thay bằng FakeEye: test tự
# quyết định lúc nào "nhắm mắt đủ lâu". File lưu và log ghi vào thư mục tạm.
#
# Chụp ảnh từng màn hình để tự xem bố cục:
#   python test_scenes.py --screenshots <thư_mục>
# ============================================================

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import csv
import glob
import json
import shutil
import tempfile

import pygame

from main import App, scan_levels, LEVELS_DIR
from scenes import (MenuScene, LevelSelectScene, SettingsScene, PlayScene, CompleteScene,
                    CalibrationScene)
from save_data import SaveData
from input_sources import JUMP
from ui import SCAN_TIME
from test_gameplay import bot_wants_jump

DT = 1 / 60
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class FakeEye:
    """Thay EyeInput: test gọi close_eyes() để giả lệnh 'nhắm mắt đủ lâu'."""

    def __init__(self):
        self.pending = False
        self.listening = True
        self.long_close_time = 0.3
        self.closed = False
        self.error = None
        self.face = True
        self.calibrated = False

    def close_eyes(self):
        self.pending = True

    def poll(self, events):
        if self.pending and self.listening:
            self.pending = False
            return {JUMP}
        return set()

    def snapshot(self):
        return {"left": 0.06, "right": 0.07, "face_found": self.face,
                "no_face_for": 0.0 if self.face else 5.0, "preview": None,
                "close_thr": [0.5, 0.5], "open_thr": [0.35, 0.35],
                "closed": [False, False], "hold": 0.0}

    def set_listening(self, flag):
        self.listening = flag

    def set_long_close_time(self, seconds):
        self.long_close_time = max(0.2, min(0.5, seconds))
        return self.long_close_time

    def calibrate(self, *values):
        self.calibrated = True
        return True

    def close(self):
        self.closed = True


class Env:
    """Một App chạy trong thư mục tạm riêng (save + log), để các test không đụng nhau."""

    def __init__(self, eye=None, levels_dir=LEVELS_DIR, save=None):
        self.dir = tempfile.mkdtemp(prefix="blink_test_")
        self.save_path = os.path.join(self.dir, "save_data.json")
        self.log_dir = os.path.join(self.dir, "logs")
        if save is not None:
            with open(self.save_path, "w", encoding="utf-8") as f:
                f.write(save if isinstance(save, str) else json.dumps(save))
        self.app = App(levels_dir=levels_dir, save_path=self.save_path, log_dir=self.log_dir,
                       use_eye=eye is not None, eye=eye, calibrate_on_start=False)

    def frames(self, n=1, events=()):
        for i in range(n):
            self.app.frame(DT, list(events) if i == 0 else [])
            self.app.draw()

    def key(self, k):
        self.frames(1, [pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")])

    def close(self):
        self.app.close()
        shutil.rmtree(self.dir, ignore_errors=True)


def two_level_dir():
    """Thư mục tạm có 2 màn (chép level_01 hai lần) để thử mở khoá màn tiếp theo."""
    d = tempfile.mkdtemp(prefix="blink_levels_")
    for name in ("level_01.json", "level_02.json"):
        shutil.copy(os.path.join(LEVELS_DIR, "level_01.json"), os.path.join(d, name))
    return d


def scene_name(env):
    return type(env.app.scene).__name__


def play_to_complete(env, max_seconds=120):
    """Cho bot test_gameplay chơi màn hiện tại tới khi hiện bảng kết quả."""
    play = env.app.scene
    assert isinstance(play, PlayScene), scene_name(env)
    for _ in range(round(max_seconds / DT)):
        events = []
        if bot_wants_jump(play.world):
            events = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ")]
        env.frames(1, events)
        if isinstance(env.app.scene, CompleteScene):
            return play
    raise AssertionError("bot không qua được màn")


# ------------------------------------------------------------
# Chuyển màn hình bằng bàn phím
# ------------------------------------------------------------
def test_starts_at_menu_and_keyboard_navigation():
    env = Env()
    try:
        assert scene_name(env) == "MenuScene"
        env.key(pygame.K_DOWN)                 # Chọn màn
        env.key(pygame.K_RETURN)
        assert scene_name(env) == "LevelSelectScene"
        env.key(pygame.K_ESCAPE)
        assert scene_name(env) == "MenuScene"
        # Không có mắt: mục "Hiệu chỉnh mắt" bị khoá, ↓ hai lần phải nhảy qua nó tới Cài đặt
        env.key(pygame.K_DOWN)
        env.key(pygame.K_RETURN)
        assert scene_name(env) == "SettingsScene", scene_name(env)
    finally:
        env.close()


def test_play_pause_resume_and_back_to_menu():
    env = Env()
    try:
        env.key(pygame.K_RETURN)               # Chơi
        play = env.app.scene
        assert isinstance(play, PlayScene)
        env.frames(30)
        x0 = play.world.player.rect.x
        env.key(pygame.K_p)
        assert play.paused
        env.frames(30)
        assert play.world.player.rect.x == x0, "tạm dừng mà nhân vật vẫn chạy"
        env.key(pygame.K_ESCAPE)               # Esc lần nữa = tiếp tục
        assert not play.paused
        env.frames(10)
        assert play.world.player.rect.x > x0
        env.key(pygame.K_ESCAPE)               # tạm dừng -> chọn "Về menu"
        env.key(pygame.K_DOWN)
        env.key(pygame.K_DOWN)
        env.key(pygame.K_RETURN)
        assert scene_name(env) == "MenuScene" and len(env.app.stack) == 1
    finally:
        env.close()


def test_pause_menu_restart():
    env = Env()
    try:
        env.key(pygame.K_RETURN)
        play = env.app.scene
        env.frames(60)
        env.key(pygame.K_ESCAPE)
        env.key(pygame.K_DOWN)                 # Chơi lại
        env.key(pygame.K_RETURN)
        assert not play.paused and play.world.elapsed < 0.1
    finally:
        env.close()


def test_complete_level_unlocks_next_and_saves_record():
    env = Env(levels_dir=two_level_dir())
    try:
        levels = env.app.levels
        env.key(pygame.K_RETURN)
        play = play_to_complete(env)
        done = env.app.scene
        assert isinstance(done, CompleteScene)
        assert play.new_record

        saved = json.load(open(env.save_path, encoding="utf-8"))
        rec = saved["records"][levels[0].stem]
        assert rec["time"] > 5 and rec["deaths"] == 0, rec
        if len(levels) > 1:
            assert levels[1].stem in saved["unlocked"], saved["unlocked"]
            assert done.menu.items[0].label.startswith("Màn tiếp")
            env.key(pygame.K_RETURN)           # Màn tiếp
            assert isinstance(env.app.scene, PlayScene) and env.app.scene.index == 1
        else:
            env.key(pygame.K_DOWN)
            env.key(pygame.K_RETURN)
            assert scene_name(env) == "MenuScene"
    finally:
        env.close()


def test_log_file_written_for_a_run():
    env = Env()
    try:
        env.key(pygame.K_RETURN)
        play_to_complete(env)
        env.key(pygame.K_ESCAPE)               # về menu -> đóng file log
        files = glob.glob(os.path.join(env.log_dir, "*.csv"))
        assert len(files) == 1, files
        with open(files[0], encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        events = [r["su_kien"] for r in rows]
        assert events[0] == "bat_dau" and "qua_man" in events and "nhay" in events, events
        jumps = [r for r in rows if r["su_kien"] == "nhay"]
        assert all(r["nguon"] == "phim" for r in jumps), jumps[:3]
        assert all(r["x"].isdigit() for r in jumps)
    finally:
        env.close()


def test_xem_log_finds_death_spot():
    """tools/xem_log.py đọc log và chỉ ra chỗ chết (hố nước đầu tiên ở x = 12..15)."""
    import contextlib
    import importlib.util
    import io
    env = Env()
    try:
        for _ in range(2):                      # 2 lượt, không nhảy -> chết ở hố nước đầu
            env.app.start_level(0)
            play = env.app.scene
            while play.world.deaths < 2:
                env.frames(1)
        env.app.back_to_menu()
        spec = importlib.util.spec_from_file_location("xem_log", os.path.join(BASE_DIR, "tools", "xem_log.py"))
        xem_log = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(xem_log)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            xem_log.main(glob.glob(os.path.join(env.log_dir, "*.csv")))
        text = out.getvalue()
        assert "Lượt chơi: 2" in text and "Tổng số lần chết: 4" in text, text
        assert "x =   12 .. 13      4 lần" in text or "x =   13 .. 14      4 lần" in text, text
    finally:
        env.close()


def test_death_is_logged_with_cause_and_triggers_effects():
    env = Env()
    try:
        env.key(pygame.K_RETURN)
        play = env.app.scene
        for _ in range(round(5 / DT)):         # không nhảy -> rơi xuống hố nước đầu tiên
            env.frames(1)
            if play.world.deaths:
                break
        assert play.world.deaths == 1
        assert play.effects.particles, "phải có bọt nước"
        assert play.effects.shake_time > 0, "phải rung màn hình"
        play.log.close()
        rows = list(csv.DictReader(open(play.log.path, encoding="utf-8-sig", newline="")))
        death = [r for r in rows if r["su_kien"] == "chet"]
        assert death and death[0]["chi_tiet"] == "nuoc", death
    finally:
        env.close()


def test_locked_levels_cannot_be_chosen():
    env = Env(levels_dir=two_level_dir())
    try:
        app = env.app
        app.push(LevelSelectScene(app))
        items = app.scene.menu.items
        assert items[0].enabled and not items[1].enabled
        env.key(pygame.K_DOWN)                 # nhảy qua các màn khoá, tới "Quay lại"
        assert app.scene.menu.current.label == "Quay lại"
    finally:
        env.close()


# ------------------------------------------------------------
# Menu chỉ bằng mắt
# ------------------------------------------------------------
def test_menu_auto_scans_and_eye_selects():
    eye = FakeEye()
    env = Env(eye=eye)
    try:
        menu = env.app.scene.menu
        assert menu.index == 0
        env.frames(round(SCAN_TIME / DT) + 2)  # sau SCAN_TIME giây, con trỏ tự sang mục 2
        assert menu.index == 1, menu.index
        eye.close_eyes()                        # nhắm mắt -> chọn "Chọn màn"
        env.frames(1)
        assert scene_name(env) == "LevelSelectScene"
        eye.close_eyes()                        # chọn màn 1 bằng mắt
        env.frames(1)
        assert isinstance(env.app.scene, PlayScene)
        play = env.app.scene
        eye.close_eyes()                        # trong màn chơi, nhắm mắt = nhảy
        env.frames(3)
        assert play.last_jump_source == "mat"
    finally:
        env.close()


def test_menu_does_not_scan_while_eyes_closing():
    from ui import Menu, MenuItem
    menu = Menu([MenuItem("A"), MenuItem("B")])
    for _ in range(round(SCAN_TIME / DT) * 2):
        menu.update(DT, [], auto_scan=True, eye_holding=True)
    assert menu.index == 0


def test_settings_by_eye_cycles_values_and_saves():
    eye = FakeEye()
    env = Env(eye=eye)
    try:
        app = env.app
        app.push(SettingsScene(app))
        vol0 = app.save.settings["volume"]
        eye.close_eyes()                        # mục đầu: Âm lượng -> tăng 1 nấc
        env.frames(1)
        assert app.save.settings["volume"] != vol0

        menu = app.scene.menu
        menu.index = 4                          # Nhắm bao lâu để nhảy: 0.30 -> 0.35
        eye.close_eyes()
        env.frames(1)
        assert abs(app.save.settings["eye_close_time"] - 0.35) < 1e-9
        assert abs(eye.long_close_time - 0.35) < 1e-9, "phải đặt vào EyeInput"

        menu.index = 5                          # chế độ dễ
        eye.close_eyes()
        env.frames(1)
        assert app.save.settings["easy_mode"] is True

        saved = SaveData(env.save_path)
        assert saved.settings["easy_mode"] is True and abs(saved.settings["eye_close_time"] - 0.35) < 1e-9
    finally:
        env.close()


def test_easy_mode_runs_slower():
    def distance(easy):
        env = Env(save={"settings": {"easy_mode": easy}})
        try:
            env.key(pygame.K_RETURN)
            play = env.app.scene
            env.frames(1)
            x0 = play.world.player.rect.x
            env.frames(30)
            return play.world.player.rect.x - x0
        finally:
            env.close()
    normal, easy = distance(False), distance(True)
    assert 0.7 < easy / normal < 0.9, (normal, easy)


def test_turning_eye_off_in_settings_closes_camera():
    eye = FakeEye()
    env = Env(eye=eye)
    try:
        app = env.app
        app.push(SettingsScene(app))
        app.scene.menu.index = 2
        env.key(pygame.K_RETURN)
        assert app.eye is None and eye.closed
        assert SaveData(env.save_path).settings["eye_enabled"] is False
    finally:
        env.close()


def test_calibration_scene_returns_to_menu():
    eye = FakeEye()
    env = Env(eye=eye)
    try:
        app = env.app
        app.push(CalibrationScene(app))
        assert not eye.listening
        env.frames(round(6 / DT))               # 2 bước x 2.5 giây
        assert scene_name(env) == "MenuScene" and eye.calibrated and eye.listening
    finally:
        env.close()


def test_no_face_pauses_game():
    eye = FakeEye()
    env = Env(eye=eye)
    try:
        env.app.start_level(0)
        play = env.app.scene
        env.frames(10)
        eye.face = False
        x0 = play.world.player.rect.x
        env.frames(30)
        assert play.world.player.rect.x == x0
    finally:
        env.close()


def test_eye_set_long_close_time_clamps():
    import threading
    from eye_input import EyeInput
    from blink_detector import EyeGestureRecognizer
    fake = EyeInput.__new__(EyeInput)          # không mở webcam, chỉ thử hàm đặt độ nhạy
    fake.lock = threading.Lock()
    fake.recognizer = EyeGestureRecognizer()
    assert fake.set_long_close_time(0.1) == 0.2 and fake.recognizer.long_close_time == 0.2
    assert fake.set_long_close_time(0.9) == 0.5
    assert fake.set_long_close_time(0.35) == 0.35


# ------------------------------------------------------------
# File lưu
# ------------------------------------------------------------
def test_save_roundtrip():
    d = tempfile.mkdtemp()
    try:
        path = os.path.join(d, "save_data.json")
        s = SaveData(path)
        s.unlock("level_02")
        assert s.submit_result("level_01", 40.0, 3)
        assert not s.submit_result("level_01", 45.0, 0), "chậm hơn thì không phải kỷ lục"
        assert s.submit_result("level_01", 38.5, 5)
        s.settings["volume"] = 0.2
        s.save()
        t = SaveData(path)
        assert t.unlocked == ["level_02"] and t.records["level_01"] == {"time": 38.5, "deaths": 5}
        assert t.settings["volume"] == 0.2 and t.load_error is None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_broken_save_does_not_crash():
    for broken in ("{ không phải json", "[1, 2, 3]", "", '{"records": {"a": "x"}, "settings": {"volume": "to"}}'):
        env = Env(save=broken)
        try:
            app = env.app
            assert scene_name(env) == "MenuScene"
            assert app.save.settings["volume"] == 0.6
            env.key(pygame.K_RETURN)            # vẫn chơi được
            assert isinstance(app.scene, PlayScene)
            if broken.startswith("{\""):        # JSON hợp lệ nhưng sai kiểu: giữ file, bỏ phần sai
                assert app.save.load_error is None and app.save.records == {}
            else:
                assert app.save.load_error and os.path.exists(env.save_path + ".hong")
        finally:
            env.close()


def test_broken_level_file_shows_message_instead_of_crash():
    d = tempfile.mkdtemp()
    try:
        shutil.copy(os.path.join(LEVELS_DIR, "level_01.json"), os.path.join(d, "level_01.json"))
        with open(os.path.join(d, "level_02.json"), "w", encoding="utf-8") as f:
            f.write("{ hỏng")
        env = Env(levels_dir=d, save={"unlocked": ["level_02"]})
        try:
            env.app.start_level(1)
            assert scene_name(env) == "MenuScene" and "level_02" in env.app.message
        finally:
            env.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_scan_levels_sorted():
    levels = scan_levels()
    stems = [lv.stem for lv in levels]
    assert stems == sorted(stems) and stems[0] == "level_01"
    assert levels[0].title.startswith("Màn 1")


# ------------------------------------------------------------
def save_screenshots(folder):
    """Chụp từng màn hình để tự xem bố cục."""
    os.makedirs(folder, exist_ok=True)
    eye = FakeEye()
    env = Env(eye=eye)
    app = env.app
    shot = lambda name: pygame.image.save(app.screen, os.path.join(folder, name + ".png"))
    try:
        env.frames(40); shot("1_menu")
        app.push(LevelSelectScene(app)); env.frames(5); shot("2_chon_man")
        app.pop(); app.push(SettingsScene(app)); app.scene.menu.index = 4; env.frames(5); shot("3_cai_dat")
        app.pop(); app.push(CalibrationScene(app)); env.frames(60); shot("4_hieu_chinh")
        app.pop()
        app.start_level(0)
        play = app.scene
        for i in range(round(40 / DT)):
            if bot_wants_jump(play.world):
                eye.close_eyes()
            env.frames(1)
            if play.world.reached and play.effects.texts:
                shot("5_checkpoint"); break
        eye.face = True
        while not play.world.deaths:
            env.frames(1)
        env.frames(3); shot("6_chet_nuoc")
        env.key(pygame.K_ESCAPE); env.frames(5); shot("7_tam_dung")
        env.key(pygame.K_ESCAPE)
        play.restart()
        for i in range(round(120 / DT)):
            if bot_wants_jump(play.world):
                eye.close_eyes()
            env.frames(1)
            if isinstance(app.scene, CompleteScene):
                break
        env.frames(20); shot("8_qua_man")
    finally:
        env.close()


if __name__ == "__main__":
    if "--screenshots" in sys.argv:
        rest = [a for a in sys.argv[1:] if a != "--screenshots"]
        folder = rest[0] if rest else tempfile.mkdtemp(prefix="blink_shots_")
        save_screenshots(folder)
        print("Đã lưu ảnh vào", folder)
        sys.exit(0)
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ĐẠT   {name}")
        except Exception as e:
            failed += 1
            import traceback
            traceback.print_exc()
            print(f"  LỖI   {name}: {e!r}")
    print(f"\n{len(tests) - failed}/{len(tests)} bài kiểm thử đạt")
    sys.exit(1 if failed else 0)
