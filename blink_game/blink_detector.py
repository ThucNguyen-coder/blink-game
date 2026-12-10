# ============================================================
# blink_detector.py - BỘ NHẬN DIỆN CHỚP MẮT
# ------------------------------------------------------------
# File này có 2 class, tách riêng để dễ hiểu và dễ kiểm thử:
#
#   1. EyeTracker: đọc 1 khung hình webcam -> trả về 2 con số
#      "mắt trái nhắm bao nhiêu" và "mắt phải nhắm bao nhiêu" (0 đến 1).
#      Phần này dùng MediaPipe (AI của Google) để tìm khuôn mặt.
#
#   2. EyeGestureRecognizer: nhận 2 con số đó theo thời gian -> quyết định
#      người chơi vừa làm gì: chớp tự nhiên, nhắm có chủ ý, hay nháy 1 bên.
#      Phần này là logic thuần Python, không cần webcam, nên test được dễ dàng.
#
# Game sau này chỉ cần dùng 2 class này, không cần quan tâm bên trong.
# ============================================================

import math
import os

import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "face_landmarker.task")

# Tên các sự kiện mà EyeGestureRecognizer có thể trả về
BLINK = "BLINK"            # chớp mắt tự nhiên (ngắn) -> game KHÔNG nên phản ứng
LONG_CLOSE = "LONG_CLOSE"  # nhắm cả 2 mắt có chủ ý -> lệnh chính (VD: nhảy)
WINK_LEFT = "WINK_LEFT"    # chỉ nhắm mắt trái
WINK_RIGHT = "WINK_RIGHT"  # chỉ nhắm mắt phải


class EyeTracker:
    """Dùng MediaPipe Face Landmarker để đo độ nhắm của từng mắt."""

    def __init__(self, model_path=MODEL_PATH):
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Không tìm thấy file model: {model_path}\n"
                "Xem README.md, mục 'Cài đặt', để tải file face_landmarker.task."
            )
        options = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            # VIDEO = xử lý lần lượt từng khung hình, có kèm thời gian
            running_mode=vision.RunningMode.VIDEO,
            # "blendshapes" = 52 chỉ số biểu cảm khuôn mặt (nhắm mắt, há miệng, nhíu mày...)
            output_face_blendshapes=True,
            num_faces=1,
        )
        self.landmarker = vision.FaceLandmarker.create_from_options(options)
        self.last_timestamp_ms = -1

    def process(self, rgb_frame, timestamp_ms):
        """
        rgb_frame: ảnh webcam dạng mảng numpy RGB (CHƯA lật gương).
        timestamp_ms: thời điểm của khung hình, tính bằng mili-giây, phải tăng dần.

        Trả về (left, right): độ nhắm mắt trái / phải từ 0 (mở) đến 1 (nhắm),
        hoặc None nếu không thấy khuôn mặt.
        """
        # MediaPipe bắt buộc timestamp tăng dần, nên chặn trường hợp bị trùng
        if timestamp_ms <= self.last_timestamp_ms:
            timestamp_ms = self.last_timestamp_ms + 1
        self.last_timestamp_ms = timestamp_ms

        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        result = self.landmarker.detect_for_video(image, timestamp_ms)

        if not result.face_blendshapes:
            return None   # không thấy mặt (đi ra khỏi khung hình, quá tối...)

        # Đổi danh sách blendshape thành dict cho dễ tra: {"eyeBlinkLeft": 0.03, ...}
        scores = {b.category_name: b.score for b in result.face_blendshapes[0]}
        # "Left"/"Right" ở đây là mắt trái/phải CỦA NGƯỜI CHƠI
        return scores["eyeBlinkLeft"], scores["eyeBlinkRight"]

    def close(self):
        self.landmarker.close()


class EyeGestureRecognizer:
    """
    Biến chuỗi chỉ số mắt theo thời gian thành các sự kiện.

    Ý tưởng chính:
      - Mỗi mắt có 2 ngưỡng (hysteresis): vượt ngưỡng "nhắm" mới tính là nhắm,
        xuống dưới ngưỡng "mở" mới tính là mở lại. Nhờ khoảng đệm ở giữa,
        chỉ số dao động nhẹ quanh 1 ngưỡng sẽ không làm trạng thái nhảy liên tục.
      - Người ta chớp mắt tự nhiên ~15-20 lần/phút, mỗi lần chỉ ~0.1-0.15 giây.
        Nên chỉ khi nhắm LÂU (mặc định 0.3 giây) mới tính là lệnh có chủ ý.
      - Sự kiện LONG_CLOSE được bắn ra NGAY khi đủ 0.3 giây, không đợi mở mắt,
        để game phản hồi nhanh nhất có thể.
      - "Mức mắt mở bình thường" (baseline) TỰ CẬP NHẬT liên tục trong lúc chơi.
        Khi nói chuyện, cười, cúi đầu hay đổi ánh sáng, mắt mở cũng cho chỉ số
        cao hơn lúc hiệu chỉnh. Nếu ngưỡng đứng yên, mắt có thể bị "kẹt" ở
        trạng thái nhắm dù đang mở. Baseline tự dịch theo sẽ kéo ngưỡng đi theo.
    """

    # Ngưỡng nằm ở bao nhiêu % quãng đường từ "mắt mở" đến "mắt nhắm"
    CLOSE_RATIO = 0.6   # vượt 60% mới tính là nhắm
    OPEN_RATIO = 0.4    # xuống dưới 40% mới tính là mở lại
    MIN_GAP = 0.15      # mở và nhắm phải khác nhau ít nhất chừng này

    # Tốc độ cập nhật baseline (giây). Số càng lớn càng chậm.
    BASELINE_UP_TIME = 4.0     # tăng CHẬM: để 1 lần nhắm ngắn không kéo baseline lên
    BASELINE_DOWN_TIME = 0.3   # giảm NHANH: mắt mở to ra thì theo ngay

    def __init__(self, long_close_time=0.30, wink_time=0.25):
        self.long_close_time = long_close_time
        self.wink_time = wink_time

        # Mức mắt mở bình thường và mức mắt nhắm của từng mắt [trái, phải].
        # Giá trị mặc định cho ra ngưỡng nhắm 0.50 / mở lại 0.35, sẽ được
        # thay bằng kết quả hiệu chỉnh.
        self.baseline = [0.05, 0.05]
        self.closed_level = [0.80, 0.80]
        self.close_thr = [0.0, 0.0]
        self.open_thr = [0.0, 0.0]
        for i in (0, 1):
            self._recompute_thresholds(i)

        self.last_t = None
        self.closed = [False, False]    # trạng thái hiện tại của từng mắt
        self.both_since = None          # thời điểm bắt đầu nhắm cả 2 mắt
        self.both_fired = False         # đã bắn LONG_CLOSE cho lần nhắm này chưa
        self.wink_since = [None, None]  # thời điểm bắt đầu nhắm CHỈ 1 mắt
        self.wink_fired = [False, False]

    def calibrate(self, open_left, closed_left, open_right, closed_right):
        """
        Đặt ngưỡng theo mắt của từng người.
        open_*: chỉ số trung bình khi mở mắt, closed_*: khi nhắm mắt.
        Trả về False nếu 2 trạng thái quá giống nhau (hiệu chỉnh thất bại).
        """
        ok = True
        for i, (lo, hi) in enumerate([(open_left, closed_left), (open_right, closed_right)]):
            lo, hi = float(lo), float(hi)   # đổi kiểu số của numpy về số Python thường
            gap = hi - lo
            if gap < self.MIN_GAP:   # mở và nhắm gần như không khác nhau
                ok = False
                continue
            self.baseline[i] = lo
            self.closed_level[i] = hi
            self._recompute_thresholds(i)
        return ok

    def _recompute_thresholds(self, i):
        gap = self.closed_level[i] - self.baseline[i]
        self.close_thr[i] = self.baseline[i] + gap * self.CLOSE_RATIO
        self.open_thr[i] = self.baseline[i] + gap * self.OPEN_RATIO

    def _adapt_baseline(self, i, score, dt):
        """Kéo baseline của mắt i dần về phía chỉ số hiện tại."""
        tau = self.BASELINE_DOWN_TIME if score < self.baseline[i] else self.BASELINE_UP_TIME
        alpha = 1 - math.exp(-dt / tau)   # dt càng lớn / tau càng nhỏ -> dịch càng nhiều
        new = self.baseline[i] + (score - self.baseline[i]) * alpha
        # Không cho baseline tiến sát mức nhắm, luôn giữ khoảng cách tối thiểu
        self.baseline[i] = min(new, self.closed_level[i] - self.MIN_GAP)
        self._recompute_thresholds(i)

    def update(self, t, left, right):
        """
        Gọi mỗi khung hình. t = thời gian hiện tại (giây), left/right = độ nhắm 0..1.
        Trả về danh sách sự kiện xảy ra ở khung hình này (thường là rỗng).
        """
        events = []
        scores = (left, right)
        dt = 0.0 if self.last_t is None else max(0.0, t - self.last_t)
        self.last_t = t

        # --- 1. Cập nhật trạng thái mở/nhắm của từng mắt (có hysteresis) ---
        for i, score in enumerate(scores):
            if self.closed[i] and score <= self.open_thr[i]:
                self.closed[i] = False
            elif not self.closed[i] and score >= self.close_thr[i]:
                self.closed[i] = True

        both = self.closed[0] and self.closed[1]

        # --- 2. Nhắm cả 2 mắt: chớp tự nhiên hay nhắm có chủ ý? ---
        if both:
            if self.both_since is None:
                self.both_since = t
                self.both_fired = False
            elif not self.both_fired and t - self.both_since >= self.long_close_time:
                events.append(LONG_CLOSE)
                self.both_fired = True
        elif self.both_since is not None:
            # Vừa mở mắt ra. Nếu chưa bắn LONG_CLOSE thì đó là chớp mắt tự nhiên.
            if not self.both_fired:
                events.append(BLINK)
            self.both_since = None

        # --- 3. Nháy 1 bên mắt ---
        # Điều kiện chặt hơn trạng thái "closed": chỉ số của mắt nháy phải ĐANG
        # vượt ngưỡng nhắm, và mắt kia phải ĐANG mở rõ. Nhờ vậy một mắt bị kẹt
        # ở trạng thái nhắm (chỉ số lơ lửng giữa 2 vạch) không thành cú nháy giả.
        for i, name in ((0, WINK_LEFT), (1, WINK_RIGHT)):
            other = 1 - i
            only_this = (self.closed[i] and scores[i] >= self.close_thr[i]
                         and not self.closed[other] and scores[other] <= self.open_thr[other])
            if only_this:
                if self.wink_since[i] is None:
                    self.wink_since[i] = t
                    self.wink_fired[i] = False
                elif not self.wink_fired[i] and t - self.wink_since[i] >= self.wink_time:
                    events.append(name)
                    self.wink_fired[i] = True
            else:
                self.wink_since[i] = None

        # --- 4. Cập nhật baseline cho khung hình sau ---
        # Khi đang nhắm CẢ 2 mắt (có thể là lệnh có chủ ý) thì không học,
        # để giữ mắt nhắm lâu không làm baseline bò lên.
        if not both:
            for i, score in enumerate(scores):
                self._adapt_baseline(i, score, dt)

        return events

    def closed_duration(self, t):
        """Đã nhắm cả 2 mắt được bao lâu (giây), dùng để vẽ thanh tiến trình."""
        return 0.0 if self.both_since is None else t - self.both_since
