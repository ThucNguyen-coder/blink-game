# ============================================================
# settings.py - CÁC HẰNG SỐ CẤU HÌNH CỦA GAME
# ------------------------------------------------------------
# Gom hết các con số "cứng" vào một chỗ để dễ chỉnh sửa.
# Muốn game khó hơn / dễ hơn? Chỉ cần sửa file này!
# Quy ước: tên hằng số viết HOA.
# ============================================================

# --- Cửa sổ game ---
WIDTH = 480          # chiều rộng cửa sổ (pixel)
HEIGHT = 720         # chiều cao cửa sổ (pixel)
FPS = 60             # số khung hình mỗi giây
TITLE = "Space Shooter - Bài học Pygame đầu tiên"

# --- Màu sắc (R, G, B), mỗi giá trị từ 0 đến 255 ---
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BG_COLOR = (10, 10, 25)        # màu nền vũ trụ (xanh đen)
PLAYER_COLOR = (0, 200, 255)   # xanh dương
BULLET_COLOR = (255, 240, 100) # vàng
ENEMY_COLOR = (255, 80, 80)    # đỏ
TEXT_COLOR = (230, 230, 230)

# --- Người chơi ---
# Lưu ý: tốc độ tính theo "pixel mỗi GIÂY", không phải mỗi khung hình.
# Nhờ nhân với dt (delta time) nên game chạy đều trên máy nhanh lẫn máy chậm.
PLAYER_SPEED = 320
PLAYER_LIVES = 3
SHOOT_COOLDOWN = 0.25   # số giây phải chờ giữa 2 lần bắn
INVINCIBLE_TIME = 1.5   # số giây bất tử sau khi bị trúng đòn

# --- Đạn ---
BULLET_SPEED = 600

# --- Kẻ địch ---
ENEMY_MIN_SPEED = 100
ENEMY_MAX_SPEED = 220
ENEMY_SPAWN_TIME = 1.0      # cứ bao nhiêu giây thì sinh 1 kẻ địch (lúc đầu)
ENEMY_SPAWN_MIN_TIME = 0.3  # thời gian sinh nhanh nhất (khi game khó dần)
ENEMY_SCORE = 10            # điểm nhận được khi bắn hạ 1 kẻ địch

# --- Lưu điểm cao ---
HIGHSCORE_FILE = "highscore.json"
