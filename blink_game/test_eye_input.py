# ============================================================
# test_eye_input.py - KIỂM THỬ ĐIỀU KHIỂN BẰNG MẮT (KHÔNG CẦN WEBCAM)
# ------------------------------------------------------------
# Cách chạy:   python test_eye_input.py      (mất khoảng 10 giây)
#
# Dùng "webcam giả" và "mắt giả" chạy theo kịch bản thời gian, để kiểm tra
# luồng webcam, hàng đợi lệnh, hiệu chỉnh và việc tạm dừng khi mất mặt.
# ============================================================

import os
import sys
import time

import numpy as np

from eye_input import EyeInput
from input_sources import JUMP
from calibration import Calibration, RUNNING, DONE, FAILED

OPEN, SHUT = (0.06, 0.07), (0.80, 0.78)


class FakeCamera:
    """Trả về ảnh đen, nhịp 30 hình/giây như webcam thật."""
    def read(self):
        time.sleep(1 / 30)
        return True, np.zeros((480, 640, 3), np.uint8)

    def release(self):
        pass


class ScriptedTracker:
    """
    'Mắt giả': script là danh sách (đến_giây_thứ, giá_trị). Giá trị là (trái, phải)
    hoặc None (không thấy mặt). Thời gian tính từ lúc tạo.
    """
    def __init__(self, script):
        self.script = script
        self.t0 = time.perf_counter()

    def process(self, rgb, timestamp_ms):
        t = time.perf_counter() - self.t0
        for until, value in self.script:
            if t < until:
                return value
        return self.script[-1][1]

    def close(self):
        pass


def collect(eye, seconds):
    """Gọi poll() như game loop (60 lần/giây) trong `seconds` giây, đếm số lệnh nhảy."""
    jumps = 0
    end = time.perf_counter() + seconds
    while time.perf_counter() < end:
        if JUMP in eye.poll([]):
            jumps += 1
        time.sleep(1 / 60)
    return jumps


# ------------------------------------------------------------
def test_long_close_gives_exactly_one_jump():
    eye = EyeInput(FakeCamera(), ScriptedTracker([(0.6, OPEN), (1.3, SHUT), (99, OPEN)]))
    try:
        assert collect(eye, 1.8) == 1
    finally:
        eye.close()


def test_natural_blink_gives_no_jump():
    eye = EyeInput(FakeCamera(), ScriptedTracker([(0.6, OPEN), (0.72, SHUT), (99, OPEN)]))
    try:
        assert collect(eye, 1.2) == 0
    finally:
        eye.close()


def test_no_jump_while_not_listening():
    eye = EyeInput(FakeCamera(), ScriptedTracker([(0.6, OPEN), (1.3, SHUT), (99, OPEN)]))
    try:
        eye.set_listening(False)
        assert collect(eye, 1.8) == 0
    finally:
        eye.close()


def test_snapshot_reports_lost_face():
    eye = EyeInput(FakeCamera(), ScriptedTracker([(0.4, OPEN), (99, None)]))
    try:
        time.sleep(0.3)
        s1 = eye.snapshot()
        time.sleep(1.0)
        s2 = eye.snapshot()
        assert s1["face_found"] and s1["preview"] is not None, s1["face_found"]
        assert not s2["face_found"] and s2["no_face_for"] > 0.5, (s2["face_found"], s2["no_face_for"])
    finally:
        eye.close()


class FakeEye:
    """Thay EyeInput khi kiểm thử Calibration: trả về chỉ số do test đặt."""
    def __init__(self):
        self.value, self.face = OPEN, True
        self.calibrated_with = None
        self.listening = True

    def snapshot(self):
        return {"left": self.value[0], "right": self.value[1], "face_found": self.face}

    def set_listening(self, flag):
        self.listening = flag

    def calibrate(self, *values):
        self.calibrated_with = values
        return (values[1] - values[0]) >= 0.15 and (values[3] - values[2]) >= 0.15


def run_calibration(eye, value_open, value_closed, dt=1 / 60):
    cal = Calibration(eye)
    assert not eye.listening, "phải tắt lệnh nhảy trong lúc hiệu chỉnh"
    result = RUNNING
    while result == RUNNING:
        eye.value = value_open if cal.phase == "open" else value_closed
        result = cal.update(dt)
    return result, cal


def test_calibration_success_uses_averages_and_turns_listening_back_on():
    eye = FakeEye()
    result, cal = run_calibration(eye, OPEN, SHUT)
    assert result == DONE, cal.result_text
    o_l, c_l, o_r, c_r = eye.calibrated_with
    assert abs(o_l - 0.06) < 1e-6 and abs(c_l - 0.80) < 1e-6 and abs(c_r - 0.78) < 1e-6
    assert eye.listening


def test_calibration_fails_when_eyes_look_the_same():
    eye = FakeEye()
    result, cal = run_calibration(eye, (0.3, 0.3), (0.35, 0.36))
    assert result == FAILED and not eye.listening


def test_calibration_fails_without_face():
    eye = FakeEye()
    eye.face = False
    result, cal = run_calibration(eye, OPEN, SHUT)
    assert result == FAILED and "khuôn mặt" in cal.result_text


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
