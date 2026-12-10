# ============================================================
# input_sources.py - CÁC NGUỒN ĐIỀU KHIỂN
# ------------------------------------------------------------
# Nhân vật KHÔNG biết lệnh đến từ bàn phím hay từ mắt.
# Mỗi nguồn điều khiển chỉ cần trả về tập hợp "hành động" ở mỗi khung hình,
# ví dụ {"jump"}. Muốn thêm nguồn mới (mắt, tay cầm, nút trên màn hình cảm ứng)
# thì viết thêm 1 class có hàm poll(), không phải sửa nhân vật hay màn chơi.
# ============================================================

import pygame

JUMP = "jump"


class InputSource:
    """Khuôn mẫu cho mọi nguồn điều khiển."""

    def poll(self, events):
        """events: danh sách sự kiện pygame của khung hình này. Trả về set hành động."""
        return set()

    def close(self):
        pass


class KeyboardInput(InputSource):
    """
    Space / W / mũi tên lên = nhảy.
    Dùng KEYDOWN (vừa nhấn xuống, 1 lần) chứ không dùng giữ phím,
    để giống với mắt: mỗi lần nhắm mắt chỉ ra đúng 1 lệnh nhảy.
    """

    KEYS = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)

    def poll(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key in self.KEYS:
                return {JUMP}
        return set()


# ------------------------------------------------------------
# Giai đoạn 2 (tuần 4-5): thêm class EyeInput ở đây, đại ý:
#
#   class EyeInput(InputSource):
#       def __init__(self):
#           self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
#           self.tracker = EyeTracker()            # từ blink_prototype/blink_detector.py
#           self.recognizer = EyeGestureRecognizer()
#       def poll(self, events):
#           ... đọc webcam, tracker.process(), recognizer.update() ...
#           return {JUMP} if LONG_CLOSE in gestures else set()
#
# rồi trong main.py thêm EyeInput() vào danh sách nguồn. Xong.
# ------------------------------------------------------------


class InputManager:
    """Gộp nhiều nguồn: hành động từ nguồn nào cũng được tính."""

    def __init__(self, sources):
        self.sources = sources

    def poll(self, events):
        actions = set()
        for source in self.sources:
            actions |= source.poll(events)
        return actions

    def close(self):
        for source in self.sources:
            source.close()
