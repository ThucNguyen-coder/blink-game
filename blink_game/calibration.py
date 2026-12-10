# ============================================================
# calibration.py - HIỆU CHỈNH MẮT KHI VÀO GAME
# ------------------------------------------------------------
# Đo chỉ số mắt của TỪNG người chơi: 2.5 giây mở mắt, 2.5 giây nhắm mắt.
# Người chơi không nhìn được màn hình lúc nhắm mắt, nên dùng tiếng bíp báo:
#   bíp cao  -> bắt đầu nhắm mắt
#   bíp trầm -> mở mắt ra, xong
# ============================================================

import numpy as np
import pygame

from settings import CALIB_PHASE_TIME, CALIB_SKIP_TIME

# Kết quả của update()
RUNNING, DONE, FAILED = "running", "done", "failed"


def make_beep(freq, duration):
    """Tạo tiếng bíp bằng sóng sin. Trả về None nếu máy không có thiết bị âm thanh."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init(44100, -16, 2)
        rate = pygame.mixer.get_init()[0]
        t = np.linspace(0, duration, int(rate * duration), endpoint=False)
        wave = (np.sin(2 * np.pi * freq * t) * 0.4 * 32767).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([wave, wave]))
    except pygame.error:
        return None


class Calibration:
    def __init__(self, eye, beep_high=None, beep_low=None):
        """eye: đối tượng có snapshot() và calibrate() (EyeInput, hoặc đồ giả khi kiểm thử)."""
        self.eye = eye
        self.beep_high, self.beep_low = beep_high, beep_low
        self.phase = "open"
        self.elapsed = 0.0
        self.samples = {"open": [], "closed": []}
        self.result_text = ""
        self.eye.set_listening(False)   # đang hiệu chỉnh thì không cho nhảy
        self._play(self.beep_high)

    def _play(self, sound):
        if sound is not None:
            sound.play()

    @property
    def instruction(self):
        if self.phase == "open":
            return "Bước 1/2: MỞ MẮT bình thường, nhìn vào màn hình"
        return "Bước 2/2: NHẮM MẮT lại. Nghe tiếng bíp trầm thì mở ra"

    @property
    def progress(self):
        return min(1.0, self.elapsed / CALIB_PHASE_TIME)

    def update(self, dt):
        self.elapsed += dt
        snap = self.eye.snapshot()
        if self.elapsed > CALIB_SKIP_TIME and snap["face_found"]:
            self.samples[self.phase].append((snap["left"], snap["right"]))

        if self.elapsed < CALIB_PHASE_TIME:
            return RUNNING
        if self.phase == "open":
            self.phase, self.elapsed = "closed", 0.0
            self._play(self.beep_high)
            return RUNNING

        self._play(self.beep_low)
        return self._finish()

    def _finish(self):
        opened, closed = self.samples["open"], self.samples["closed"]
        if len(opened) < 10 or len(closed) < 10:
            self.result_text = "Không thấy rõ khuôn mặt. Ngồi chính diện webcam, thêm ánh sáng"
            return FAILED
        o = np.mean(opened, axis=0)
        c = np.mean(closed, axis=0)
        if not self.eye.calibrate(o[0], c[0], o[1], c[1]):
            self.result_text = "Mắt mở và nhắm trông quá giống nhau. Thử thêm ánh sáng"
            return FAILED
        self.eye.set_listening(True)
        self.result_text = f"Mở: {o[0]:.2f}/{o[1]:.2f}  ·  Nhắm: {c[0]:.2f}/{c[1]:.2f}"
        return DONE
