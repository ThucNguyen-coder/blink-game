# ============================================================
# settings.py - THÔNG SỐ CỦA GAME
# ------------------------------------------------------------
# Các con số quyết định "cảm giác" khi chơi đều nằm ở đây.
# Khi chơi thử thấy khó/dễ quá, chỉnh ở file này trước.
# ============================================================

# --- Cửa sổ ---
WIDTH = 1280
HEIGHT = 720
FPS = 60
TITLE = "Game chớp mắt - prototype gameplay"

# --- Quy ước với Blender (xem mục "Đưa map Blender vào game" trong doc kế hoạch) ---
UNIT_PX = 64   # 1 đơn vị Blender = 64 pixel. Đáy màn hình = Z 0 trong Blender.

# --- Nhân vật ---
PLAYER_W = 40
PLAYER_H = 56
RUN_SPEED = 380        # tốc độ tự chạy sang phải (pixel/giây)
GRAVITY = 2000         # trọng lực (pixel/giây²)
JUMP_SPEED = 720       # vận tốc lúc bật nhảy (pixel/giây)
MAX_FALL_SPEED = 1200  # rơi nhanh nhất

# Với 3 số trên: nhảy cao ~2 đơn vị (130 px), bay xa ~4 đơn vị (270 px) trên mặt phẳng.

# --- Hai "trợ giúp" giúp lệnh nhảy dễ trúng hơn ---
# Rất quan trọng với điều khiển bằng mắt, vì lệnh nhảy luôn đến trễ
# (phải nhắm mắt đủ 0.3 giây máy mới nhận).
JUMP_BUFFER = 0.15  # bấm nhảy SỚM (khi chưa chạm đất) trong 0.15 giây trước khi chạm đất -> vẫn nhảy
COYOTE_TIME = 0.12  # bấm nhảy MUỘN (đã chạy ra khỏi mép) trong 0.12 giây -> vẫn nhảy

# --- Luật chơi ---
DEATH_PAUSE = 0.7         # dừng bao lâu sau khi chết rồi mới hồi sinh
FALL_DEATH_MARGIN = 200   # rơi quá đáy màn hình bao nhiêu pixel thì tính là chết

# --- Điều khiển bằng mắt ---
EYE_ENABLED = True              # False hoặc chạy "python main.py --no-eye" để chỉ dùng bàn phím
EYE_PAUSE_WHEN_NO_FACE = True   # mất khuôn mặt thì tạm dừng game (người chơi không điều khiển được)
NO_FACE_GRACE = 0.5             # mất mặt bao lâu mới tạm dừng (giây), tránh dừng vì nhiễu 1-2 khung hình
CALIB_PHASE_TIME = 2.5          # mỗi bước hiệu chỉnh (mở mắt / nhắm mắt) kéo dài bao lâu
CALIB_SKIP_TIME = 0.7           # bỏ qua bao lâu đầu mỗi bước (lúc người chơi đang chuyển trạng thái)

# --- Camera ---
CAMERA_LEAD = 320   # nhân vật đứng cách mép trái màn hình bao nhiêu pixel

# --- Màu tạm (sẽ thay bằng ảnh PNG từ Blender) ---
SKY = (150, 195, 245)
COLORS = {
    "ground": (190, 125, 70),
    "grass": (70, 200, 90),
    "water": (40, 160, 235),
    "spike": (120, 120, 135),
    "checkpoint": (255, 210, 60),
    "goal": (240, 70, 70),
}
PLAYER_COLOR = (50, 50, 70)
TEXT_COLOR = (25, 25, 35)
