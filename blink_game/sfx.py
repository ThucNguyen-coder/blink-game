# ============================================================
# sfx.py - ÂM THANH TỰ TẠO BẰNG NUMPY
# ------------------------------------------------------------
# Không dùng file âm thanh nào (khỏi lo bản quyền): mọi tiếng đều được
# "tổng hợp" từ sóng sin / sóng vuông / tiếng ồn ngẫu nhiên.
#
# Một âm thanh trong máy tính chỉ là một dãy số (mẫu) từ -1 đến 1,
# 44100 mẫu mỗi giây. Ta tạo dãy đó bằng numpy rồi đưa cho pygame phát.
#
# Máy không có loa / thiết bị âm thanh: pygame.mixer không khởi động được,
# khi đó Sfx chuyển sang chế độ im lặng, mọi hàm play() không làm gì cả.
# ============================================================

import numpy as np
import pygame

RATE = 44100

# Tần số các nốt nhạc (Hz) dùng cho nhạc nền
NOTE = {"C4": 261.6, "D4": 293.7, "E4": 329.6, "F4": 349.2, "G4": 392.0, "A4": 440.0,
        "B4": 493.9, "C5": 523.3, "D5": 587.3, "E5": 659.3, "G5": 784.0,
        "C3": 130.8, "F3": 174.6, "G3": 196.0, "A3": 220.0}


# ------------------------------------------------------------
# Các "nguyên liệu" tạo tiếng
# ------------------------------------------------------------
def _t(duration):
    return np.arange(int(RATE * duration)) / RATE


def envelope(n, attack=0.01, release=0.1):
    """Đường bao âm lượng: to dần lúc đầu, nhỏ dần lúc cuối, tránh tiếng 'tách'."""
    env = np.ones(n)
    a, r = min(n, int(RATE * attack)), min(n, int(RATE * release))
    if a:
        env[:a] = np.linspace(0, 1, a)
    if r:
        env[n - r:] *= np.linspace(1, 0, r)
    return env


def sweep(f_start, f_end, duration, shape="sine"):
    """Tiếng trượt tần số từ f_start đến f_end (VD tiếng nhảy 'víu' đi lên)."""
    t = _t(duration)
    freq = np.linspace(f_start, f_end, len(t))
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    wave = np.sin(phase)
    if shape == "square":
        wave = np.sign(wave) * 0.6
    return wave


def tone(freq, duration, shape="sine"):
    return sweep(freq, freq, duration, shape)


def noise(duration, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(RATE * duration))


def lowpass(wave, strength=0.9):
    """Lọc bớt âm cao (làm tiếng ồn 'mềm' như tiếng nước)."""
    out = np.empty_like(wave)
    acc = 0.0
    k = 1 - strength
    for i, x in enumerate(wave):   # vòng lặp đơn giản, chỉ chạy 1 lần lúc khởi động
        acc += k * (x - acc)
        out[i] = acc
    return out


def concat(*waves):
    return np.concatenate(waves)


def to_sound(wave, volume=0.5):
    """Đổi dãy số -1..1 thành pygame.Sound 16 bit, 2 kênh."""
    wave = np.clip(wave * volume, -1, 1)
    data = (wave * 32767).astype(np.int16)
    return pygame.sndarray.make_sound(np.ascontiguousarray(np.column_stack([data, data])))


# ------------------------------------------------------------
# Công thức từng tiếng
# ------------------------------------------------------------
def make_jump():
    w = sweep(300, 700, 0.14, "square")
    return w * envelope(len(w), 0.005, 0.08)


def make_death():
    w = sweep(500, 90, 0.45, "square")
    return w * envelope(len(w), 0.005, 0.25)


def make_splash():
    w = lowpass(noise(0.5, seed=1), 0.85)
    w = w / (np.abs(w).max() + 1e-9)
    t = _t(0.5)
    return w * np.exp(-t * 7) + 0.3 * sweep(400, 120, 0.5) * np.exp(-t * 9)


def make_checkpoint():
    parts = [tone(f, 0.09) * envelope(int(RATE * 0.09), 0.005, 0.05)
             for f in (NOTE["C5"], NOTE["E5"], NOTE["G5"])]
    return concat(*parts)


def make_complete():
    notes = [("C5", 0.12), ("E5", 0.12), ("G5", 0.12), ("C5", 0.08), ("G5", 0.35)]
    parts = []
    for name, d in notes:
        w = tone(NOTE[name], d) + 0.3 * tone(NOTE[name] * 2, d)
        parts.append(w * envelope(len(w), 0.005, d * 0.6))
    return concat(*parts) * 0.8


def make_select():
    w = tone(880, 0.07, "square") * 0.5
    return w * envelope(len(w), 0.002, 0.04)


def make_move():
    """Tiếng 'tích' nhỏ khi con trỏ menu chạy sang mục khác."""
    w = tone(1320, 0.03)
    return w * envelope(len(w), 0.001, 0.025) * 0.5


def make_beep(freq, duration):
    w = tone(freq, duration)
    return w * envelope(len(w), 0.005, 0.03)


def make_music():
    """
    Vòng nhạc nền 8 nhịp (khoảng 6.4 giây), phát lặp lại mãi.
    Gồm giai điệu sóng vuông nhẹ + bè trầm sóng sin. Độ dài vòng chia hết cho
    nhịp nên chỗ nối đầu-cuối không bị hụt.
    """
    beat = 0.2
    melody = ["E4", "G4", "A4", "G4", "E4", "D4", "C4", "D4",
              "E4", "G4", "C5", "B4", "A4", "G4", "E4", None,
              "F4", "A4", "C5", "A4", "G4", "E4", "C4", "E4",
              "D4", "E4", "G4", "E4", "D4", "C4", "D4", None]
    bass = ["C3", "C3", "A3", "A3", "F3", "F3", "G3", "G3"]   # mỗi nốt bè dài 4 phách

    n_beat = int(RATE * beat)
    total = n_beat * len(melody)
    out = np.zeros(total)
    for i, name in enumerate(melody):
        if name is None:
            continue
        w = tone(NOTE[name], beat, "square") * 0.35 + tone(NOTE[name], beat) * 0.3
        w = w[:n_beat] * envelope(n_beat, 0.005, beat * 0.7)
        out[i * n_beat:i * n_beat + len(w)] += w
    for i, name in enumerate(bass):
        n = n_beat * 4
        w = tone(NOTE[name], beat * 4)[:n] * envelope(n, 0.02, 0.3) * 0.5
        out[i * n:i * n + len(w)] += w
    return out


# ------------------------------------------------------------
class Sfx:
    MUSIC_LEVEL = 0.35   # nhạc nền nhỏ hơn tiếng hiệu ứng

    def __init__(self, volume=0.6, music_on=True):
        self.sounds = {}
        self.music = None
        self.music_channel = None
        self.volume = volume
        self.music_on = music_on
        self.enabled = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 2, 512)
            if pygame.mixer.get_init()[0] != RATE:
                raise pygame.error("mixer chạy ở tần số khác")
            self._build()
            self.enabled = True
        except (pygame.error, ValueError) as e:
            print("Không có âm thanh (game vẫn chạy bình thường):", e)

    def _build(self):
        recipes = {
            "jump": (make_jump, 0.35), "death": (make_death, 0.4), "splash": (make_splash, 0.6),
            "checkpoint": (make_checkpoint, 0.4), "complete": (make_complete, 0.45),
            "select": (make_select, 0.4), "move": (make_move, 0.3),
            "beep_high": (lambda: make_beep(880, 0.15), 0.5),
            "beep_low": (lambda: make_beep(440, 0.3), 0.5),
        }
        for name, (fn, vol) in recipes.items():
            self.sounds[name] = to_sound(fn(), vol)
        self.music = to_sound(make_music(), 0.4)
        self.set_volume(self.volume)

    # ------------------------------------------------------------
    def play(self, name):
        sound = self.sounds.get(name)
        if sound is not None:
            sound.play()

    def get(self, name):
        """Trả về pygame.Sound (hoặc None) cho code cần tự giữ âm thanh, như Calibration."""
        return self.sounds.get(name)

    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume))
        for s in self.sounds.values():
            s.set_volume(self.volume)
        if self.music_channel is not None:
            self.music_channel.set_volume(self.volume * self.MUSIC_LEVEL)

    def start_music(self):
        if not self.enabled or not self.music_on:
            return
        if self.music_channel is None or not self.music_channel.get_busy():
            self.music_channel = self.music.play(loops=-1)
            if self.music_channel is not None:
                self.music_channel.set_volume(self.volume * self.MUSIC_LEVEL)

    def stop_music(self):
        if self.music_channel is not None:
            self.music_channel.stop()
            self.music_channel = None

    def set_music(self, on):
        self.music_on = on
        if on:
            self.start_music()
        else:
            self.stop_music()
