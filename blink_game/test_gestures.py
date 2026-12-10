# ============================================================
# test_gestures.py - KIỂM THỬ LOGIC NHẬN DIỆN (KHÔNG CẦN WEBCAM)
# ------------------------------------------------------------
# Cách chạy:   python test_gestures.py
#
# Ý tưởng: tự "bịa" ra chuỗi chỉ số mắt theo thời gian (như thể đang
# chớp mắt, nhắm lâu, nháy 1 bên...) rồi xem EyeGestureRecognizer có
# trả về đúng sự kiện không. Sửa logic xong thì chạy lại file này để
# chắc chắn không làm hỏng chỗ khác.
# ============================================================

from blink_detector import EyeGestureRecognizer, BLINK, LONG_CLOSE, WINK_LEFT, WINK_RIGHT

FPS = 30
OPEN, SHUT = 0.05, 0.85   # chỉ số điển hình khi mở / nhắm mắt


def simulate(segments, recognizer=None):
    """
    segments: danh sách (số_giây, chỉ_số_trái, chỉ_số_phải).
    Trả về danh sách (thời_gian, sự_kiện).
    """
    rec = recognizer or EyeGestureRecognizer()
    t, out = 0.0, []
    for duration, left, right in segments:
        for _ in range(round(duration * FPS)):
            for e in rec.update(t, left, right):
                out.append((round(t, 3), e))
            t += 1 / FPS
    return out


def names(events):
    return [e for _, e in events]


def test_natural_blink_is_ignored():
    ev = simulate([(1, OPEN, OPEN), (0.13, SHUT, SHUT), (1, OPEN, OPEN)])
    assert names(ev) == [BLINK], ev


def test_long_close_fires_once_without_waiting_for_open():
    ev = simulate([(1, OPEN, OPEN), (0.8, SHUT, SHUT), (1, OPEN, OPEN)])
    assert names(ev) == [LONG_CLOSE], ev
    fired_at = ev[0][0]
    # Bắt đầu nhắm ở giây 1.0 -> phải bắn trong vòng 1 khung hình sau mốc 0.3 giây
    assert 1.3 <= fired_at <= 1.3 + 1.5 / FPS, fired_at


def test_two_long_closes_give_two_events():
    ev = simulate([(0.5, OPEN, OPEN), (0.5, SHUT, SHUT), (0.5, OPEN, OPEN),
                   (0.5, SHUT, SHUT), (0.5, OPEN, OPEN)])
    assert names(ev) == [LONG_CLOSE, LONG_CLOSE], ev


def test_wink_left_and_right():
    ev = simulate([(0.5, OPEN, OPEN), (0.4, SHUT, OPEN), (0.5, OPEN, OPEN),
                   (0.4, OPEN, SHUT), (0.5, OPEN, OPEN)])
    assert names(ev) == [WINK_LEFT, WINK_RIGHT], ev


def test_short_one_eye_close_is_not_a_wink():
    # Chớp tự nhiên đôi khi 1 mắt nhắm trước 1 mắt một chút
    ev = simulate([(0.5, OPEN, OPEN), (0.07, SHUT, OPEN), (0.1, SHUT, SHUT), (0.5, OPEN, OPEN)])
    assert names(ev) == [BLINK], ev


def test_hysteresis_ignores_jitter_near_threshold():
    # Chỉ số dao động 0.42 <-> 0.55 quanh ngưỡng nhắm 0.5: đã nhắm thì phải
    # xuống dưới 0.35 mới tính là mở lại, nên không được sinh ra nhiều sự kiện
    jitter = []
    for i in range(30):
        v = 0.55 if i % 2 == 0 else 0.42
        jitter.append((1 / FPS, v, v))
    ev = simulate([(0.5, OPEN, OPEN)] + jitter + [(0.5, OPEN, OPEN)])
    assert names(ev) == [LONG_CLOSE], ev


def test_calibration_sets_thresholds_per_eye():
    rec = EyeGestureRecognizer()
    assert rec.calibrate(0.10, 0.60, 0.20, 0.90)
    assert abs(rec.close_thr[0] - 0.40) < 1e-9 and abs(rec.open_thr[0] - 0.30) < 1e-9
    assert abs(rec.close_thr[1] - 0.62) < 1e-9 and abs(rec.open_thr[1] - 0.48) < 1e-9


def test_calibration_rejects_when_open_and_closed_look_the_same():
    rec = EyeGestureRecognizer()
    assert not rec.calibrate(0.30, 0.35, 0.30, 0.36)


def test_calibrated_weak_eyes_still_detected():
    # Người đeo kính: chỉ số nhắm chỉ lên tới 0.45 -> ngưỡng mặc định 0.5 sẽ bỏ lỡ,
    # nhưng sau khi hiệu chỉnh thì phải nhận được
    assert simulate([(0.5, 0.1, 0.1), (0.6, 0.45, 0.45), (0.5, 0.1, 0.1)]) == []
    rec = EyeGestureRecognizer()
    rec.calibrate(0.10, 0.45, 0.10, 0.45)
    ev = simulate([(0.5, 0.1, 0.1), (0.6, 0.45, 0.45), (0.5, 0.1, 0.1)], rec)
    assert names(ev) == [LONG_CLOSE], ev


def screenshot_recognizer():
    """Bộ nhận diện với số hiệu chỉnh ước lượng từ ảnh chụp lỗi ngày 1/12/2026."""
    rec = EyeGestureRecognizer()
    rec.calibrate(0.07, 0.47, 0.065, 0.59)
    return rec


def test_squinting_after_close_does_not_get_stuck_or_fake_a_wink():
    # Tái hiện lỗi: nhắm mắt có chủ ý, rồi mở ra nhưng đang nói chuyện nên mắt
    # hơi híp (trái 0.16, phải 0.31). Trước khi sửa: mắt phải kẹt "NHẮM" và
    # sinh ra "Nháy mắt phải" giả.
    rec = screenshot_recognizer()
    ev = simulate([(1, 0.07, 0.065), (0.5, 0.50, 0.60), (3, 0.16, 0.31)], rec)
    assert names(ev) == [LONG_CLOSE], ev
    assert rec.closed == [False, False], rec.closed


def test_baseline_follows_squinting_open_eyes():
    rec = screenshot_recognizer()
    before = rec.close_thr[1]
    simulate([(3, 0.16, 0.31)], rec)
    assert rec.baseline[1] > 0.15, rec.baseline   # từ 0.065 đã dịch lên rõ rệt
    assert rec.close_thr[1] > before, (before, rec.close_thr)


def test_commands_still_work_after_baseline_moved():
    rec = screenshot_recognizer()
    ev = simulate([(3, 0.16, 0.31),                 # mắt híp, baseline dịch lên
                   (0.5, 0.50, 0.60), (1, 0.16, 0.31),   # nhắm có chủ ý
                   (0.4, 0.16, 0.60), (1, 0.16, 0.31)],  # nháy mắt phải thật
                  rec)
    assert names(ev) == [LONG_CLOSE, WINK_RIGHT], ev


def test_holding_eyes_closed_does_not_raise_baseline():
    rec = screenshot_recognizer()
    before = list(rec.baseline)
    simulate([(0.5, 0.07, 0.065), (3, 0.50, 0.60)], rec)
    assert all(abs(a - b) < 0.01 for a, b in zip(rec.baseline, before)), (before, rec.baseline)


def test_baseline_never_reaches_closed_level():
    rec = screenshot_recognizer()
    simulate([(30, 0.40, 0.55)], rec)   # mắt híp rất lâu
    for i in (0, 1):
        assert rec.closed_level[i] - rec.baseline[i] >= rec.MIN_GAP - 1e-9, rec.baseline


if __name__ == "__main__":
    tests = [(n, f) for n, f in globals().items() if n.startswith("test_")]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  ĐẠT   {name}")
        except AssertionError as e:
            failed += 1
            print(f"  LỖI   {name}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} bài kiểm thử đạt")
