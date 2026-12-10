# ============================================================
# demo.py - CHƯƠNG TRÌNH THỬ NHẬN DIỆN CHỚP MẮT
# ------------------------------------------------------------
# Cách chạy:   python demo.py
#
# Phím tắt:
#   C      : hiệu chỉnh (nên làm đầu tiên, mất khoảng 6 giây)
#   T      : kiểm tra độ chính xác 10 lần (mốc "đúng 9/10" của kế hoạch)
#   Space  : giả lập lệnh "nhắm mắt" bằng bàn phím (để so sánh)
#   Esc    : thoát
#
# Quả bóng bên phải: nhắm 2 mắt thì nhảy, nháy 1 bên thì đi sang bên đó.
# ============================================================

import csv
import os
import random
import sys
import time
from datetime import datetime

import cv2
import numpy as np
import pygame

from blink_detector import (EyeTracker, EyeGestureRecognizer,
                            BLINK, LONG_CLOSE, WINK_LEFT, WINK_RIGHT)

WIDTH, HEIGHT = 1280, 720
CAM_W, CAM_H = 640, 480
FPS = 30

# File lưu kết quả mỗi lần kiểm tra T (mở được bằng Excel)
RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ket_qua_kiem_tra.csv")
RESULTS_HEADER = ["thoi_gian", "dung_tren_10", "nhan_nham", "nhay_nham", "bo_qua_chop_tu_nhien",
                  "ket_qua", "mo_trai", "nham_trai", "mo_phai", "nham_phai", "ghi_chu"]

BG = (18, 18, 30)
WHITE = (235, 235, 235)
GREY = (140, 140, 155)
GREEN = (80, 220, 120)
RED = (255, 90, 90)
YELLOW = (255, 220, 90)
BLUE = (80, 170, 255)

# Tên hiển thị của từng sự kiện
EVENT_NAMES = {
    BLINK: "Chớp tự nhiên (bỏ qua)",
    LONG_CLOSE: "NHẮM CÓ CHỦ Ý -> nhảy",
    WINK_LEFT: "Nháy mắt trái",
    WINK_RIGHT: "Nháy mắt phải",
}


def load_font(size, bold=False):
    """Nạp font hỗ trợ tiếng Việt (giải thích chi tiết trong space_shooter/main.py)."""
    fonts_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    names = ["arialbd.ttf", "segoeuib.ttf"] if bold else ["arial.ttf", "segoeui.ttf"]
    for name in names:
        path = os.path.join(fonts_dir, name)
        if os.path.exists(path):
            return pygame.font.Font(path, size)
    return pygame.font.Font(None, size)


def make_beep(freq=880, duration=0.15):
    """Tạo tiếng bíp bằng code (sóng sin), không cần file âm thanh."""
    rate = 44100
    t = np.linspace(0, duration, int(rate * duration), endpoint=False)
    wave = (np.sin(2 * np.pi * freq * t) * 0.4 * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])   # 2 kênh trái/phải
    return pygame.sndarray.make_sound(stereo)


class Demo:
    def __init__(self):
        pygame.mixer.pre_init(44100, -16, 2)
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Prototype nhận diện chớp mắt")
        self.clock = pygame.time.Clock()
        self.font_big = load_font(34, bold=True)
        self.font = load_font(20)
        self.font_small = load_font(16)
        self.beep = make_beep()
        self.beep_low = make_beep(440, 0.3)

        # --- Webcam ---
        # CAP_DSHOW giúp mở webcam nhanh hơn trên Windows
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
        if not self.cap.isOpened():
            print("Không mở được webcam. Kiểm tra webcam có đang bị ứng dụng khác dùng không.")
            sys.exit(1)

        self.tracker = EyeTracker()
        self.recognizer = EyeGestureRecognizer()
        self.start_time = time.perf_counter()

        self.cam_surface = None
        self.left = self.right = 0.0
        self.face_found = False
        self.process_ms = 0.0     # thời gian AI xử lý 1 khung hình (trung bình)
        self.log = []             # danh sách (thời gian, sự kiện) gần đây
        self.calibrated = False
        self.calib_values = None  # (mở trái, nhắm trái, mở phải, nhắm phải) lần hiệu chỉnh gần nhất

        # Trạng thái chương trình: "running", "calibrate", "test"
        self.mode = "running"
        self.calib = None
        self.test = None

        # Quả bóng thử nghiệm
        self.ball_x, self.ball_y, self.ball_vy = 1000.0, 0.0, 0.0

    def now(self):
        return time.perf_counter() - self.start_time

    # ------------------------------------------------------------
    # Đọc webcam + chạy AI
    # ------------------------------------------------------------
    def read_camera(self):
        ok, frame = self.cap.read()
        if not ok:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)   # OpenCV dùng BGR, MediaPipe cần RGB

        t0 = time.perf_counter()
        scores = self.tracker.process(rgb, int(self.now() * 1000))
        ms = (time.perf_counter() - t0) * 1000
        self.process_ms = self.process_ms * 0.9 + ms * 0.1   # trung bình trượt cho số đỡ nhảy

        self.face_found = scores is not None
        if scores:
            self.left, self.right = scores

        # Lật gương ảnh để hiển thị (như soi gương, dễ điều khiển hơn)
        mirrored = np.ascontiguousarray(rgb[:, ::-1])
        h, w = mirrored.shape[:2]
        surf = pygame.image.frombuffer(mirrored.tobytes(), (w, h), "RGB")
        self.cam_surface = pygame.transform.smoothscale(surf, (CAM_W, CAM_H))

    # ------------------------------------------------------------
    # Hiệu chỉnh: đo chỉ số khi mở mắt và khi nhắm mắt của TỪNG người
    # ------------------------------------------------------------
    def start_calibration(self):
        self.mode = "calibrate"
        self.calib = {"phase": "open", "since": self.now(), "open": [], "closed": []}
        self.beep.play()

    def update_calibration(self, t):
        c = self.calib
        elapsed = t - c["since"]
        # Bỏ 0.7 giây đầu mỗi pha (lúc người chơi đang chuyển trạng thái)
        if elapsed > 0.7 and self.face_found:
            c[c["phase"]].append((self.left, self.right))

        if c["phase"] == "open" and elapsed >= 2.5:
            c["phase"], c["since"] = "closed", t
            self.beep.play()            # bíp: nhắm mắt lại
        elif c["phase"] == "closed" and elapsed >= 2.5:
            self.beep_low.play()        # bíp trầm: mở mắt ra, xong
            self.finish_calibration()

    def finish_calibration(self):
        c = self.calib
        self.mode = "running"
        if len(c["open"]) < 10 or len(c["closed"]) < 10:
            self.add_log("Hiệu chỉnh thất bại: không thấy rõ khuôn mặt")
            return
        open_avg = np.mean(c["open"], axis=0)     # [trái, phải]
        closed_avg = np.mean(c["closed"], axis=0)
        ok = self.recognizer.calibrate(open_avg[0], closed_avg[0], open_avg[1], closed_avg[1])
        self.calib_values = (open_avg[0], closed_avg[0], open_avg[1], closed_avg[1])
        if ok:
            self.calibrated = True
            self.add_log(f"Hiệu chỉnh xong. Mở: {open_avg[0]:.2f}/{open_avg[1]:.2f}, "
                         f"nhắm: {closed_avg[0]:.2f}/{closed_avg[1]:.2f}")
        else:
            self.add_log("Hiệu chỉnh thất bại: mở và nhắm quá giống nhau, thử thêm ánh sáng")

    # ------------------------------------------------------------
    # Kiểm tra độ chính xác: 10 lần nhắc "NHẮM MẮT!"
    # ------------------------------------------------------------
    def start_test(self):
        self.mode = "test"
        self.test = {"round": 0, "hits": 0, "false": 0, "winks": 0, "blinks": 0,
                     "state": "wait", "until": self.now() + random.uniform(2, 4)}

    def update_test(self, t, events):
        s = self.test
        s["blinks"] += events.count(BLINK)
        # Bài kiểm tra không bao giờ yêu cầu nháy 1 bên, nên mọi cú nháy đều là nhầm
        s["winks"] += events.count(WINK_LEFT) + events.count(WINK_RIGHT)
        if s["state"] == "wait":
            if LONG_CLOSE in events:
                s["false"] += 1          # nhận lệnh khi KHÔNG được nhắc = nhận nhầm
            if t >= s["until"]:
                s["state"], s["until"] = "prompt", t + 2.0
                s["round"] += 1
                self.beep.play()
        elif s["state"] == "prompt":
            if LONG_CLOSE in events:
                s["hits"] += 1
                self.next_test_round(t)
            elif t >= s["until"]:        # hết 2 giây mà không nhận được
                self.next_test_round(t)

    def next_test_round(self, t):
        s = self.test
        if s["round"] >= 10:
            s["state"] = "done"
            self.mode = "running"
            passed = s["hits"] >= 9 and s["false"] == 0
            self.add_log(f"KẾT QUẢ: đúng {s['hits']}/10, nhận nhầm {s['false']}, "
                         f"nháy nhầm {s['winks']}, bỏ qua {s['blinks']} lần chớp tự nhiên -> "
                         + ("ĐẠT" if passed else "CHƯA ĐẠT"))
            self.save_result(s, passed)
        else:
            s["state"], s["until"] = "wait", t + random.uniform(2, 4)

    def save_result(self, s, passed):
        """Ghi thêm 1 dòng kết quả vào file CSV (tạo file nếu chưa có)."""
        calib = self.calib_values or ("", "", "", "")
        row = [datetime.now().strftime("%Y-%m-%d %H:%M"), s["hits"], s["false"], s["winks"],
               s["blinks"], "ĐẠT" if passed else "CHƯA ĐẠT",
               *[f"{v:.2f}" if v != "" else "" for v in calib],
               "" if self.calibrated else "chưa hiệu chỉnh"]
        new_file = not os.path.exists(RESULTS_FILE)
        try:
            # utf-8-sig để Excel hiển thị đúng tiếng Việt
            with open(RESULTS_FILE, "a", newline="", encoding="utf-8-sig" if new_file else "utf-8") as f:
                writer = csv.writer(f)
                if new_file:
                    writer.writerow(RESULTS_HEADER)
                writer.writerow(row)
            self.add_log("Đã lưu kết quả vào ket_qua_kiem_tra.csv")
        except PermissionError:
            # Hay gặp nhất khi file đang mở trong Excel
            self.add_log("KHÔNG lưu được: hãy đóng file ket_qua_kiem_tra.csv trong Excel rồi thử lại")

    # ------------------------------------------------------------
    # Cập nhật mỗi khung hình
    # ------------------------------------------------------------
    def add_log(self, text):
        self.log.append((self.now(), text))
        self.log = self.log[-6:]

    def handle_action(self, event):
        """Phản ứng của quả bóng thử nghiệm."""
        if event == LONG_CLOSE and self.ball_y == 0:
            self.ball_vy = 650
        elif event == WINK_LEFT:
            self.ball_x = max(760, self.ball_x - 80)
        elif event == WINK_RIGHT:
            self.ball_x = min(1240, self.ball_x + 80)

    def update(self, dt):
        t = self.now()
        self.read_camera()

        events = []
        if self.face_found and self.mode != "calibrate":
            events = self.recognizer.update(t, self.left, self.right)

        for e in events:
            self.add_log(EVENT_NAMES[e])
            self.handle_action(e)

        if self.mode == "calibrate":
            self.update_calibration(t)
        elif self.mode == "test":
            self.update_test(t, events)

        # Vật lý quả bóng: trọng lực kéo xuống
        self.ball_vy -= 1800 * dt
        self.ball_y = max(0.0, self.ball_y + self.ball_vy * dt)
        if self.ball_y == 0:
            self.ball_vy = 0

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_c and self.mode == "running":
                    self.start_calibration()
                if event.key == pygame.K_t and self.mode == "running":
                    self.start_test()
                if event.key == pygame.K_SPACE:
                    self.add_log("Phím Space (giả lập nhắm mắt)")
                    self.handle_action(LONG_CLOSE)
        return True

    # ------------------------------------------------------------
    # Vẽ
    # ------------------------------------------------------------
    def text(self, s, font, pos, color=WHITE, center=False):
        surf = font.render(s, True, color)
        rect = surf.get_rect(center=pos) if center else surf.get_rect(topleft=pos)
        self.screen.blit(surf, rect)

    def draw_eye_bar(self, x, label, score, idx, closed):
        y0, h, w = 120, 300, 50
        pygame.draw.rect(self.screen, (50, 50, 70), (x, y0, w, h), border_radius=6)
        fill = int(h * min(score, 1.0))
        pygame.draw.rect(self.screen, RED if closed else GREEN,
                         (x, y0 + h - fill, w, fill), border_radius=6)
        # Vạch ngưỡng: đỏ = ngưỡng "nhắm", vàng = ngưỡng "mở lại"
        for thr, color in ((self.recognizer.close_thr[idx], RED),
                           (self.recognizer.open_thr[idx], YELLOW)):
            ty = y0 + h - int(h * thr)
            pygame.draw.line(self.screen, color, (x - 8, ty), (x + w + 8, ty), 2)
        self.text(label, self.font_small, (x + w // 2, y0 + h + 18), center=True)
        self.text(f"{score:.2f}", self.font, (x + w // 2, y0 + h + 42), center=True)
        self.text("NHẮM" if closed else "mở", self.font_small, (x + w // 2, y0 - 16),
                  RED if closed else GREY, center=True)

    def draw(self):
        self.screen.fill(BG)
        t = self.now()

        # --- Webcam ---
        if self.cam_surface:
            self.screen.blit(self.cam_surface, (20, 20))
        pygame.draw.rect(self.screen, GREEN if self.face_found else RED, (20, 20, CAM_W, CAM_H), 3)
        if not self.face_found:
            self.text("Không thấy khuôn mặt", self.font_big, (20 + CAM_W // 2, 260), RED, center=True)

        # --- Thanh chỉ số 2 mắt (ảnh đã lật gương: mắt trái của bạn ở bên trái) ---
        self.draw_eye_bar(700, "Mắt trái", self.left, 0, self.recognizer.closed[0])
        self.draw_eye_bar(800, "Mắt phải", self.right, 1, self.recognizer.closed[1])

        # Thanh tiến trình "nhắm lâu": đầy = đủ 0.3 giây = lệnh nhảy
        progress = min(self.recognizer.closed_duration(t) / self.recognizer.long_close_time, 1.0)
        pygame.draw.rect(self.screen, (50, 50, 70), (700, 500, 150, 14), border_radius=7)
        pygame.draw.rect(self.screen, BLUE, (700, 500, int(150 * progress), 14), border_radius=7)
        self.text("Nhắm lâu", self.font_small, (700, 520), GREY)

        # --- Quả bóng thử nghiệm ---
        ground = 440
        pygame.draw.line(self.screen, GREY, (900, ground), (1260, ground), 2)
        pygame.draw.circle(self.screen, BLUE, (int(self.ball_x), int(ground - 20 - self.ball_y)), 20)
        self.text("Nhắm 2 mắt: nhảy · Nháy 1 bên: đi ngang", self.font_small, (900, ground + 10), GREY)

        # --- Thông tin ---
        status = "Đã hiệu chỉnh" if self.calibrated else "CHƯA hiệu chỉnh (nhấn C)"
        self.text(status, self.font, (900, 40), GREEN if self.calibrated else YELLOW)
        self.text(f"AI xử lý: {self.process_ms:.1f} ms/khung   FPS: {self.clock.get_fps():.0f}",
                  self.font_small, (900, 72), GREY)
        self.text("C: hiệu chỉnh   T: kiểm tra 10 lần   Space: giả lập   Esc: thoát",
                  self.font_small, (20, 690), GREY)

        # --- Nhật ký sự kiện ---
        self.text("Sự kiện gần đây", self.font, (20, 515))
        for i, (when, msg) in enumerate(reversed(self.log)):
            age = t - when
            color = WHITE if age < 1.5 else GREY
            self.text(f"{when:6.1f}s  {msg}", self.font_small, (20, 548 + i * 20), color)

        # --- Lớp phủ khi hiệu chỉnh / kiểm tra ---
        if self.mode == "calibrate":
            phase = self.calib["phase"]
            msg = ("Bước 1/2: MỞ MẮT bình thường, nhìn vào màn hình" if phase == "open"
                   else "Bước 2/2: NHẮM MẮT lại, nghe tiếng bíp trầm thì mở ra")
            self.overlay(msg, YELLOW)
        elif self.mode == "test":
            s = self.test
            if s["state"] == "prompt":
                self.overlay(f"Lần {s['round']}/10: NHẮM MẮT!", RED)
            else:
                self.overlay(f"Kiểm tra: mở mắt bình thường, chờ tiếng bíp  "
                             f"(đúng {s['hits']}, nhầm {s['false']}, nháy nhầm {s['winks']})", WHITE)

        pygame.display.flip()

    def overlay(self, msg, color):
        band = pygame.Surface((CAM_W, 60), pygame.SRCALPHA)
        band.fill((0, 0, 0, 170))
        self.screen.blit(band, (20, 20))
        self.text(msg, self.font, (20 + CAM_W // 2, 50), color, center=True)

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000
            running = self.handle_events()
            self.update(dt)
            self.draw()
        self.cap.release()
        self.tracker.close()
        pygame.quit()


if __name__ == "__main__":
    Demo().run()
