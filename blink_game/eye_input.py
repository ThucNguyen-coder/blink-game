# ============================================================
# eye_input.py - ĐIỀU KHIỂN BẰNG MẮT
# ------------------------------------------------------------
# EyeInput là một nguồn điều khiển giống KeyboardInput: game gọi poll()
# mỗi khung hình và nhận về {"jump"} khi người chơi nhắm mắt có chủ ý.
#
# Điểm khác: webcam chỉ cho ~30 hình/giây, mỗi lần đọc phải CHỜ ~33 ms.
# Nếu đọc webcam ngay trong game loop, game sẽ tụt từ 60 xuống 30 FPS.
# Nên webcam + AI chạy ở một LUỒNG RIÊNG (thread) song song với game:
#
#   Luồng webcam:  đọc hình -> MediaPipe -> EyeGestureRecognizer -> bỏ lệnh vào hàng đợi
#   Luồng game:    mỗi khung hình lấy hết lệnh trong hàng đợi ra (poll)
#
# Hai luồng dùng chung vài biến (chỉ số mắt, ảnh xem trước), nên phải có
# "khoá" (lock) để không đọc dở khi luồng kia đang ghi.
# ============================================================

import queue
import threading
import time

import cv2
import numpy as np

from blink_detector import EyeTracker, EyeGestureRecognizer, LONG_CLOSE
from input_sources import InputSource, JUMP

PREVIEW_W, PREVIEW_H = 192, 144   # kích thước ảnh webcam nhỏ ở góc màn hình


def open_camera(index=0):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)   # CAP_DSHOW: mở nhanh hơn trên Windows
    if not cap.isOpened():
        raise RuntimeError("Không mở được webcam (đang bị ứng dụng khác dùng, hoặc máy không có webcam)")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


class EyeInput(InputSource):
    def __init__(self, camera=None, tracker=None):
        # camera / tracker truyền vào được để kiểm thử bằng đồ giả, không cần webcam thật
        self.camera = camera if camera is not None else open_camera()
        self.tracker = tracker if tracker is not None else EyeTracker()
        self.recognizer = EyeGestureRecognizer()

        self.lock = threading.Lock()
        self.commands = queue.Queue()   # hàng đợi lệnh, an toàn khi dùng từ 2 luồng
        self.t0 = time.perf_counter()

        # Dữ liệu dùng chung giữa 2 luồng (luôn đọc/ghi trong `with self.lock`)
        self.left = self.right = 0.0
        self.face_found = False
        self.last_face_time = 0.0
        self.preview = None             # ảnh nhỏ dạng bytes RGB, đã lật gương
        self.listening = True           # False trong lúc hiệu chỉnh: không sinh lệnh
        self.error = None

        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def now(self):
        return time.perf_counter() - self.t0

    # ------------------------------------------------------------
    # LUỒNG WEBCAM (chạy song song, không bao giờ gọi từ game loop)
    # ------------------------------------------------------------
    def _loop(self):
        try:
            while self.running:
                ok, frame = self.camera.read()
                if not ok:
                    time.sleep(0.01)
                    continue
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                t = self.now()
                scores = self.tracker.process(rgb, int(t * 1000))

                small = cv2.resize(rgb, (PREVIEW_W, PREVIEW_H))
                preview = np.ascontiguousarray(small[:, ::-1]).tobytes()   # lật gương

                gestures = []
                with self.lock:
                    self.preview = preview
                    self.face_found = scores is not None
                    if scores is not None:
                        self.left, self.right = scores
                        self.last_face_time = t
                        gestures = self.recognizer.update(t, *scores)
                    listening = self.listening

                if listening and LONG_CLOSE in gestures:
                    self.commands.put(JUMP)
        except Exception as e:      # lỗi trong luồng phụ không tự hiện ra, nên lưu lại để game báo
            self.error = str(e)

    # ------------------------------------------------------------
    # CÁC HÀM GAME GỌI (từ game loop)
    # ------------------------------------------------------------
    def poll(self, events):
        actions = set()
        while True:
            try:
                actions.add(self.commands.get_nowait())
            except queue.Empty:
                return actions

    def snapshot(self):
        """Bản sao dữ liệu hiện tại để vẽ khung webcam và hiệu chỉnh."""
        with self.lock:
            r = self.recognizer
            return {
                "left": self.left, "right": self.right,
                "face_found": self.face_found,
                "no_face_for": self.now() - self.last_face_time,
                "preview": self.preview,
                "close_thr": list(r.close_thr), "open_thr": list(r.open_thr),
                "closed": list(r.closed),
                "hold": min(1.0, r.closed_duration(self.now()) / r.long_close_time),
            }

    def set_listening(self, flag):
        with self.lock:
            self.listening = flag
        if flag:
            self.poll(None)   # bỏ các lệnh cũ còn sót trong hàng đợi

    def set_long_close_time(self, seconds):
        """
        Độ nhạy: phải nhắm bao lâu mới tính là nhảy. Giới hạn 0.2 - 0.5 giây.
        Luồng webcam đọc biến này liên tục, nên phải đổi trong `with self.lock`.
        """
        seconds = max(0.2, min(0.5, float(seconds)))
        with self.lock:
            self.recognizer.long_close_time = seconds
        return seconds

    def calibrate(self, open_left, closed_left, open_right, closed_right):
        with self.lock:
            return self.recognizer.calibrate(open_left, closed_left, open_right, closed_right)

    def close(self):
        self.running = False
        self.thread.join(timeout=1.0)
        self.camera.release()
        self.tracker.close()
