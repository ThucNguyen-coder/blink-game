# ============================================================
# scenes.py - CÁC MÀN HÌNH CỦA GAME
# ------------------------------------------------------------
# Game chia thành nhiều "màn hình" (scene), mỗi lúc chỉ 1 scene điều khiển:
#
#   MenuScene ──► LevelSelectScene ──► PlayScene ──► CompleteScene
#      │                                  │  ▲
#      ├─► SettingsScene                  │  └── tạm dừng (Esc / P) nằm trong PlayScene
#      └─► CalibrationScene ◄─────────────┘ (phím C)
#
# App (trong main.py) giữ một CHỒNG scene: push() đè scene mới lên trên,
# pop() bỏ scene trên cùng để quay về scene bên dưới, switch() thay hẳn.
#
# Mỗi scene có 2 hàm chính:
#   update(dt, inp) : xử lý điều khiển và cập nhật. inp là FrameInput (bên dưới)
#   draw(screen)    : vẽ
# ============================================================

import json
import pygame

from settings import (WIDTH, HEIGHT, SKY, TEXT_COLOR, CAMERA_LEAD, NO_FACE_GRACE, COLORS)
from level import Level
from background import ParallaxBackground
import assets
from world import World, EV_JUMP, EV_DEATH, EV_RESPAWN, EV_CHECKPOINT, EV_COMPLETE
from input_sources import JUMP
from calibration import Calibration, DONE, FAILED
from effects import Effects
from playtest_log import PlaytestLog
from ui import (Menu, MenuItem, draw_text, dim, draw_eye_panel, menu_hint,
                WHITE, GREEN, RED, YELLOW, BLUE)

EASY_SPEED = 0.8       # chế độ dễ: mọi thứ chạy bằng 80% tốc độ
COMPLETE_DELAY = 1.2   # chạm cờ đích xong chờ bao lâu mới hiện bảng kết quả


class FrameInput:
    """Mọi điều khiển của 1 khung hình, gom lại để scene dùng."""

    def __init__(self, events, key_jump=False, eye_jump=False, snap=None):
        self.events = events          # sự kiện pygame (phím, chuột)
        self.key_jump = key_jump      # bàn phím ra lệnh nhảy (Space/W/↑)
        self.eye_jump = eye_jump      # mắt ra lệnh (nhắm đủ lâu)
        self.snap = snap              # dữ liệu mắt hiện tại (None nếu tắt mắt)

    @property
    def eye_holding(self):
        """Người chơi đang nhắm mắt (chưa đủ lâu): menu dừng con trỏ lại."""
        return bool(self.snap) and self.snap.get("hold", 0) > 0

    def key_pressed(self, *keys):
        return any(e.type == pygame.KEYDOWN and e.key in keys for e in self.events)


class Scene:
    def __init__(self, app):
        self.app = app

    def on_enter(self):
        pass

    def on_exit(self):
        pass

    def update(self, dt, inp):
        pass

    def draw(self, screen):
        pass


_backdrop_bg = None


def draw_backdrop(screen, t=0.0):
    """Nền cho các màn hình menu: dùng chung nền parallax, ô đất/cỏ và ảnh nhân vật
    với màn chơi (assets.py), nên khi Dev 2 thay ảnh thì menu cũng đổi theo."""
    global _backdrop_bg
    if _backdrop_bg is None:
        _backdrop_bg = ParallaxBackground()
    cam = t * 160                                   # "camera" trôi chậm sang phải
    screen.fill(SKY)
    _backdrop_bg.draw(screen, cam)

    ground_top = HEIGHT - 100
    for kind, y, h in (("ground", ground_top + 16, HEIGHT - ground_top - 16), ("grass", ground_top, 0)):
        tile = assets.tile_set(kind)[0]
        tw = tile.get_width()
        off = int(cam) % tw
        for x in range(-off, WIDTH, tw):
            if h:   # đất: lặp cả theo chiều dọc
                for yy in range(y, HEIGHT, tile.get_height()):
                    screen.blit(tile, (x, yy))
            else:
                screen.blit(tile, (x, y))

    frames = assets.frames("player/run")
    img = frames[int(t * 12) % len(frames)]
    screen.blit(img, img.get_rect(midbottom=(160, ground_top + 4)))


class MenuBase(Scene):
    """Scene có một Menu ở giữa màn hình. Lớp con chỉ cần tạo self.menu và vẽ thêm."""

    title = ""
    subtitle = ""
    menu_top = 230
    back_on_escape = True

    def __init__(self, app):
        super().__init__(app)
        self.menu = Menu([])
        self.time = 0.0

    def go_back(self):
        self.app.pop()

    def update(self, dt, inp):
        self.time += dt
        if self.back_on_escape and inp.key_pressed(pygame.K_ESCAPE):
            self.app.sfx.play("select")
            self.go_back()
            return
        result = self.menu.update(dt, inp.events, eye_select=inp.eye_jump,
                                  auto_scan=self.app.eye_active(), eye_holding=inp.eye_holding)
        if result:
            self.app.sfx.play(result)

    def draw(self, screen):
        draw_backdrop(screen, self.time)
        dim(screen, 90)
        draw_text(screen, self.title, self.app.fonts.big, (WIDTH // 2, 110), WHITE, center=True)
        if self.subtitle:
            draw_text(screen, self.subtitle, self.app.fonts.normal, (WIDTH // 2, 165), WHITE, center=True)
        self.menu.draw(screen, self.app.fonts, WIDTH // 2, self.menu_top, self.app.eye_active())
        menu_hint(screen, self.app.fonts, self.app.eye_active())
        snap = self.app.eye_snapshot()
        if snap:
            draw_eye_panel(screen, snap, WIDTH - 270, HEIGHT - 260)


# ------------------------------------------------------------
# MENU CHÍNH
# ------------------------------------------------------------
class MenuScene(MenuBase):
    title = "GAME CHỚP MẮT"
    subtitle = "Nhắm mắt để nhảy qua hố nước và gai"
    back_on_escape = False

    def __init__(self, app):
        super().__init__(app)
        self.build()

    def build(self):
        a = self.app
        self.menu = Menu([
            MenuItem("Chơi", lambda: a.start_level(a.next_level_index())),
            MenuItem("Chọn màn", lambda: a.push(LevelSelectScene(a))),
            MenuItem("Hiệu chỉnh mắt", lambda: a.push(CalibrationScene(a)), enabled=a.eye is not None),
            MenuItem("Cài đặt", lambda: a.push(SettingsScene(a))),
            MenuItem("Thoát", a.quit),
        ])

    def on_enter(self):
        # Quay về menu sau khi bật/tắt mắt ở Cài đặt: mục "Hiệu chỉnh mắt" phải cập nhật
        index = self.menu.index
        self.build()
        self.menu.index = index if self.menu.items[index].enabled else 0

    def update(self, dt, inp):
        if inp.key_pressed(pygame.K_ESCAPE):
            self.app.quit()
            return
        super().update(dt, inp)


# ------------------------------------------------------------
# CHỌN MÀN
# ------------------------------------------------------------
class LevelSelectScene(MenuBase):
    title = "CHỌN MÀN"
    subtitle = "Qua một màn để mở khoá màn tiếp theo"
    menu_top = 200

    def __init__(self, app):
        super().__init__(app)
        items = []
        names = [lv.stem for lv in app.levels]
        for i, lv in enumerate(app.levels):
            rec = app.save.records.get(lv.stem)
            note = f"Kỷ lục {rec['time']:.1f}s · chết {rec['deaths']}" if rec else "Chưa qua"
            items.append(MenuItem(lv.title, lambda i=i: app.start_level(i),
                                  enabled=app.save.is_unlocked(names, lv.stem), note=note))
        items.append(MenuItem("Quay lại", self.go_back))
        self.menu = Menu(items, width=640, item_h=50, gap=10, max_visible=7)


# ------------------------------------------------------------
# CÀI ĐẶT
# ------------------------------------------------------------
class SettingsScene(MenuBase):
    title = "CÀI ĐẶT"
    subtitle = "Chọn một mục để đổi giá trị (bàn phím: ← →)"
    menu_top = 200

    VOLUMES = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    CLOSE_TIMES = [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]

    def __init__(self, app):
        super().__init__(app)
        s = app.save.settings
        on_off = lambda key: (lambda: "Bật" if s[key] else "Tắt")
        self.menu = Menu([
            MenuItem("Âm lượng", lambda: self.step_list("volume", self.VOLUMES, +1),
                     value=lambda: f"{round(s['volume'] * 100)}%",
                     adjust=lambda d: self.step_list("volume", self.VOLUMES, d, wrap=False)),
            MenuItem("Nhạc nền", lambda: self.toggle("music"), value=on_off("music"),
                     adjust=lambda d: self.toggle("music")),
            MenuItem("Điều khiển bằng mắt", lambda: self.toggle("eye_enabled"),
                     value=on_off("eye_enabled"), adjust=lambda d: self.toggle("eye_enabled")),
            MenuItem("Tạm dừng khi mất mặt", lambda: self.toggle("pause_no_face"),
                     value=on_off("pause_no_face"), adjust=lambda d: self.toggle("pause_no_face")),
            MenuItem("Nhắm bao lâu để nhảy", lambda: self.step_list("eye_close_time", self.CLOSE_TIMES, +1),
                     value=lambda: f"{s['eye_close_time']:.2f} giây",
                     adjust=lambda d: self.step_list("eye_close_time", self.CLOSE_TIMES, d, wrap=False)),
            MenuItem("Tốc độ chạy", lambda: self.toggle("easy_mode"),
                     value=lambda: "Dễ (80%)" if s["easy_mode"] else "Bình thường",
                     adjust=lambda d: self.toggle("easy_mode")),
            MenuItem("Quay lại", self.go_back),
        ], width=640, item_h=50, gap=10)

    def step_list(self, key, values, step, wrap=True):
        """Chuyển sang giá trị kế tiếp trong danh sách. Chọn bằng mắt thì quay vòng."""
        s = self.app.save.settings
        cur = min(range(len(values)), key=lambda i: abs(values[i] - s[key]))
        nxt = cur + step
        nxt = nxt % len(values) if wrap else max(0, min(len(values) - 1, nxt))
        s[key] = values[nxt]
        self.changed(key)

    def toggle(self, key):
        s = self.app.save.settings
        s[key] = not s[key]
        self.changed(key)

    def changed(self, key):
        app = self.app
        if key == "eye_enabled":
            if app.save.settings["eye_enabled"]:
                if app.enable_eye():
                    app.push(CalibrationScene(app))
                else:
                    app.save.settings["eye_enabled"] = False
            else:
                app.disable_eye("Đã tắt điều khiển bằng mắt")
        app.apply_settings()
        app.save.save()

    def draw(self, screen):
        super().draw(screen)
        s = self.app.save.settings
        tips = {
            4: "Nhắm ngắn quá thì chớp mắt tự nhiên dễ bị nhầm thành nhảy",
            5: "Chế độ dễ: cả game chậm lại, có thêm thời gian để nhắm mắt",
        }
        tip = tips.get(self.menu.index)
        if tip:
            draw_text(screen, tip, self.app.fonts.normal, (WIDTH // 2, HEIGHT - 80), YELLOW, center=True)
        elif self.menu.index == 2 and s["eye_enabled"] and self.app.eye is None:
            draw_text(screen, "Không mở được webcam", self.app.fonts.normal,
                      (WIDTH // 2, HEIGHT - 80), RED, center=True)


# ------------------------------------------------------------
# HIỆU CHỈNH MẮT
# ------------------------------------------------------------
class CalibrationScene(Scene):
    """Đo mắt mở / mắt nhắm của người chơi. Xong thì pop() về scene trước."""

    def __init__(self, app):
        super().__init__(app)
        self.failed_menu = None
        self.start()

    def start(self):
        self.failed_menu = None
        self.cal = Calibration(self.app.eye, self.app.sfx.get("beep_high"), self.app.sfx.get("beep_low"))

    def finish(self):
        if self.app.eye is not None:
            self.app.eye.set_listening(True)
        self.app.pop()

    def on_exit(self):
        if self.app.eye is not None:
            self.app.eye.set_listening(True)

    def use_keyboard(self):
        self.app.save.settings["eye_enabled"] = False
        self.app.save.save()
        self.app.disable_eye("Đã tắt điều khiển bằng mắt, chơi bằng bàn phím")
        self.app.pop()

    def update(self, dt, inp):
        app = self.app
        if app.eye is None:          # webcam lỗi giữa chừng
            app.pop()
            return
        if self.failed_menu is None:
            if inp.key_pressed(pygame.K_ESCAPE):
                self.finish()
                return
            result = self.cal.update(dt)
            if result == DONE:
                app.show_message("Hiệu chỉnh xong! Nhắm mắt để chọn / nhảy", 2.5)
                self.finish()
            elif result == FAILED:
                # Cho mắt ra lệnh lại (với ngưỡng cũ) để người chơi chọn được bằng mắt
                app.eye.set_listening(True)
                self.failed_menu = Menu([
                    MenuItem("Thử lại", self.start),
                    MenuItem("Chơi bằng bàn phím (tắt mắt)", self.use_keyboard),
                    MenuItem("Bỏ qua", self.finish),
                ], width=520)
            return
        if inp.key_pressed(pygame.K_ESCAPE):
            self.finish()
            return
        r = self.failed_menu.update(dt, inp.events, eye_select=inp.eye_jump,
                                    auto_scan=True, eye_holding=inp.eye_holding)
        if r:
            app.sfx.play(r)

    def draw(self, screen):
        fonts = self.app.fonts
        draw_backdrop(screen, 0)
        dim(screen, 190)
        draw_text(screen, "HIỆU CHỈNH MẮT", fonts.big, (WIDTH // 2, 90), WHITE, center=True)
        snap = self.app.eye_snapshot()
        if snap:
            draw_eye_panel(screen, snap, WIDTH // 2 - 175, 140, scale=1.6)
        if self.failed_menu is None:
            draw_text(screen, self.cal.instruction, fonts.normal, (WIDTH // 2, 450), YELLOW, center=True)
            pygame.draw.rect(screen, (80, 80, 100), (WIDTH // 2 - 200, 490, 400, 12), border_radius=6)
            pygame.draw.rect(screen, YELLOW, (WIDTH // 2 - 200, 490, int(400 * self.cal.progress), 12),
                             border_radius=6)
            draw_text(screen, "Esc: bỏ qua", fonts.small, (WIDTH // 2, HEIGHT - 40), WHITE, center=True)
        else:
            draw_text(screen, "Hiệu chỉnh chưa thành công", fonts.normal, (WIDTH // 2, 438), RED, center=True)
            draw_text(screen, self.cal.result_text, fonts.small, (WIDTH // 2, 468), WHITE, center=True)
            self.failed_menu.draw(screen, fonts, WIDTH // 2, 500, auto_scan=True)


# ------------------------------------------------------------
# CHƠI
# ------------------------------------------------------------
class PlayScene(Scene):
    def __init__(self, app, level_info, index=None):
        super().__init__(app)
        self.info = level_info
        self.index = index                    # vị trí trong app.levels (None = màn ngoài danh sách)
        self.level = Level(level_info.path)   # file hỏng -> ném lỗi, App bắt và báo
        self.world = World(self.level)
        self.effects = Effects(app.fonts.mid)
        self.speed = EASY_SPEED if app.save.settings["easy_mode"] else 1.0
        self.camera_x = 0.0
        self.debug = False
        self.paused = False
        self.pause_menu = None
        self.complete_timer = None
        self.new_record = False
        self.old_record = app.save.records.get(level_info.stem)
        self.air_time = 0.0
        self.last_jump_source = ""
        self.log_time = 0.0
        self.water = [o.rect for o in self.level.objects if o.kind == "water"]
        self.canvas = pygame.Surface((WIDTH, HEIGHT))
        s = app.save.settings
        info = (f"toc_do={self.speed:g};mat={'bat' if app.eye else 'tat'};"
                f"nham={s['eye_close_time']:.2f}")
        self.log = PlaytestLog(level_info.stem, app.log_dir, info)
        self.update_camera()

    # ------------------------------------------------------------
    @property
    def play_seconds(self):
        """Thời gian chơi tính theo giây thật (chế độ dễ thì world chạy chậm hơn)."""
        return self.world.elapsed / self.speed

    def log_event(self, event, source="", detail=""):
        p = self.world.player.rect
        self.log.write(self.log_time, event, p.centerx, p.bottom, source, detail)

    def on_exit(self):
        self.log.close(self.log_time, "thoat")

    def face_missing(self, snap):
        return (snap is not None and self.app.save.settings["pause_no_face"]
                and snap["no_face_for"] > NO_FACE_GRACE)

    def restart(self):
        self.log_event("choi_lai")
        self.world.restart()
        self.effects.clear()
        self.complete_timer = None
        self.paused = False
        self.update_camera()

    def pause(self):
        self.paused = True
        self.log_event("tam_dung")
        a = self.app
        self.pause_menu = Menu([
            MenuItem("Tiếp tục", self.resume),
            MenuItem("Chơi lại", self.restart),
            MenuItem("Về menu", a.back_to_menu),
        ], width=420)

    def resume(self):
        self.paused = False
        self.log_event("tiep_tuc")

    # ------------------------------------------------------------
    def update(self, dt, inp):
        app = self.app
        if self.paused:
            if inp.key_pressed(pygame.K_ESCAPE, pygame.K_p):
                app.sfx.play("select")
                self.resume()
                return
            r = self.pause_menu.update(dt, inp.events, eye_select=inp.eye_jump,
                                       auto_scan=app.eye_active(), eye_holding=inp.eye_holding)
            if r:
                app.sfx.play(r)
            return

        if inp.key_pressed(pygame.K_ESCAPE, pygame.K_p) and self.complete_timer is None:
            app.sfx.play("select")
            self.pause()
            return
        if inp.key_pressed(pygame.K_r):
            self.restart()
            return
        if inp.key_pressed(pygame.K_F1):
            self.debug = not self.debug
        if inp.key_pressed(pygame.K_c) and app.eye is not None:
            self.pause()
            app.push(CalibrationScene(app))
            return
        if inp.key_pressed(pygame.K_k) and app.eye is not None:
            app.save.settings["eye_enabled"] = False
            app.save.save()
            app.disable_eye("Đã tắt điều khiển bằng mắt, chơi bằng bàn phím")

        if self.face_missing(inp.snap):
            return      # tạm dừng: không cho world chạy

        self.log_time += dt
        self.step_world(dt, inp)
        self.effects.update(dt)
        self.update_camera()

        if self.complete_timer is not None:
            self.complete_timer -= dt
            if self.complete_timer <= 0:
                app.switch(CompleteScene(app, self))

    def step_world(self, dt, inp):
        w = self.world
        actions = set()
        if inp.key_jump or inp.eye_jump:
            actions.add(JUMP)
            source = "ca_hai" if inp.key_jump and inp.eye_jump else ("mat" if inp.eye_jump else "phim")
            self.last_jump_source = source
            if w.state == "playing":
                self.log_event("lenh_nhay", source)

        p = w.player
        for ev in w.step(dt * self.speed, actions):
            self.on_world_event(ev)

        # Tiếp đất sau khi bay đủ lâu -> bụi (World không có sự kiện riêng cho việc này)
        if w.state == "playing":
            if p.on_ground:
                if self.air_time > 0.25:
                    self.effects.dust(p.rect.centerx, p.rect.bottom, count=6)
                self.air_time = 0.0
            else:
                self.air_time += dt

    def death_cause(self):
        p = self.world.player.rect
        for r in self.water:
            if p.colliderect(r):
                return "nuoc", r
        if p.collidelist(self.level.hazards) != -1:
            return "gai", None
        return "roi", None

    def on_world_event(self, ev):
        app, fx, p = self.app, self.effects, self.world.player.rect
        if ev == EV_JUMP:
            app.sfx.play("jump")
            fx.dust(p.centerx, p.bottom)
            self.log_event("nhay", self.last_jump_source)
        elif ev == EV_DEATH:
            cause, water = self.death_cause()
            if cause == "nuoc":
                app.sfx.play("splash")
                fx.splash(p.centerx, water.top)
            else:
                app.sfx.play("death")
                fx.burst(p.centerx, min(p.centery, HEIGHT - 10), (60, 60, 80))
            fx.shake(9 if cause == "gai" else 6)
            self.log_event("chet", detail=cause)
        elif ev == EV_RESPAWN:
            self.air_time = 0.0
            self.log_event("hoi_sinh")
        elif ev == EV_CHECKPOINT:
            app.sfx.play("checkpoint")
            fx.float_text("Điểm hồi sinh!", p.centerx, p.top - 30)
            self.log_event("checkpoint")
        elif ev == EV_COMPLETE:
            app.sfx.play("complete")
            g = self.level.goal
            for color in ((255, 220, 90), (240, 70, 70), (80, 220, 120)):
                fx.burst(g.centerx, g.top + 20, color, count=12)
            fx.float_text("QUA MÀN!", g.centerx, g.top - 40)
            self.log_event("qua_man", detail=f"{self.play_seconds:.2f}s;chet={self.world.deaths}")
            self.new_record = app.finish_level(self, self.play_seconds, self.world.deaths)
            self.complete_timer = COMPLETE_DELAY

    def update_camera(self):
        target = self.world.player.rect.x - CAMERA_LEAD
        self.camera_x = max(0, min(target, self.level.width - WIDTH))

    # ------------------------------------------------------------
    def draw_world(self, screen):
        """Vẽ màn chơi + nhân vật + hiệu ứng (có rung màn hình)."""
        w = self.world
        cam = int(self.camera_x)
        c = self.canvas
        c.fill(SKY)
        self.level.draw(c, cam, self.debug)
        if w.state != "dead" or int(w.dead_timer * 10) % 2 == 0:   # nhấp nháy khi chết
            w.player.draw(c, cam, dead=w.state == "dead")
        self.effects.draw(c, cam)
        if self.debug:
            pygame.draw.rect(c, (255, 0, 255), w.player.rect.move(-cam, 0), 1)
        dx, dy = self.effects.shake_offset()
        if dx or dy:
            screen.fill((20, 20, 30))
        screen.blit(c, (dx, dy))

    def draw_hud(self, screen):
        w, fonts = self.world, self.app.fonts
        draw_text(screen, f"Thời gian: {self.play_seconds:5.1f}s    Số lần chết: {w.deaths}",
                  fonts.normal, (20, 16), TEXT_COLOR)
        progress = max(0.0, min(1.0, w.player.rect.right / max(1, self.level.goal.left)))
        pygame.draw.rect(screen, (255, 255, 255), (20, 50, 300, 10), border_radius=5)
        pygame.draw.rect(screen, (240, 70, 70), (20, 50, int(300 * progress), 10), border_radius=5)
        tag = self.info.title
        if self.speed != 1.0:
            tag += "  ·  Chế độ dễ"
        draw_text(screen, tag, fonts.small, (20, 68), TEXT_COLOR)
        keys = ("Nhắm mắt / Space: nhảy   Esc/P: tạm dừng   R: chơi lại   C: hiệu chỉnh   K: tắt mắt"
                if self.app.eye else "Space: nhảy   Esc/P: tạm dừng   R: chơi lại   F1: gỡ lỗi")
        draw_text(screen, keys, fonts.small, (WIDTH - 20, 20), TEXT_COLOR, right=True)

        if self.debug:
            p = w.player
            info = (f"FPS {self.app.clock.get_fps():.0f} | x={p.rect.x} y={p.rect.y} "
                    f"vy={p.vy:.0f} chạm đất={p.on_ground} | buffer={max(p.buffer_timer, 0):.2f} "
                    f"coyote={max(p.coyote_timer, 0):.2f}")
            draw_text(screen, info, fonts.normal, (20, HEIGHT - 36), (255, 255, 255))

    def draw(self, screen):
        fonts = self.app.fonts
        self.draw_world(screen)
        self.draw_hud(screen)

        snap = self.app.eye_snapshot()
        # Khung webcam ở góc TRÊN bên phải: chỗ chỉ có trời, không che đường phía trước
        if snap:
            draw_eye_panel(screen, snap, WIDTH - 270, 56)
            if self.face_missing(snap) and not self.paused:
                dim(screen, 140)
                draw_text(screen, "Không thấy khuôn mặt", fonts.big, (WIDTH // 2, HEIGHT // 2 - 30),
                          WHITE, center=True)
                draw_text(screen, "Game tạm dừng. Nhìn vào webcam để chơi tiếp", fonts.normal,
                          (WIDTH // 2, HEIGHT // 2 + 30), WHITE, center=True)

        if self.paused:
            dim(screen, 160)
            draw_text(screen, "TẠM DỪNG", fonts.big, (WIDTH // 2, 200), WHITE, center=True)
            self.pause_menu.draw(screen, fonts, WIDTH // 2, 270, self.app.eye_active())
            menu_hint(screen, fonts, self.app.eye_active())


# ------------------------------------------------------------
# QUA MÀN
# ------------------------------------------------------------
class CompleteScene(MenuBase):
    back_on_escape = False
    menu_top = 400

    def __init__(self, app, play):
        super().__init__(app)
        self.play = play
        self.seconds = play.play_seconds
        self.deaths = play.world.deaths
        self.record = app.save.records.get(play.info.stem)
        items = []
        nxt = None if play.index is None else play.index + 1
        if nxt is not None and nxt < len(app.levels):
            items.append(MenuItem(f"Màn tiếp  ·  {app.levels[nxt].title}", lambda: app.start_level(nxt)))
        items.append(MenuItem("Chơi lại", self.replay))
        items.append(MenuItem("Về menu", app.back_to_menu))
        self.menu = Menu(items, width=480)

    def replay(self):
        if self.play.index is not None:
            self.app.start_level(self.play.index)
        else:
            self.app.start_level_info(self.play.info, None)

    def update(self, dt, inp):
        self.play.effects.update(dt)
        if inp.key_pressed(pygame.K_ESCAPE):
            self.app.back_to_menu()
            return
        super().update(dt, inp)

    def draw(self, screen):
        fonts = self.app.fonts
        self.play.draw_world(screen)
        dim(screen, 160)
        draw_text(screen, "QUA MÀN!", fonts.huge, (WIDTH // 2, 110), YELLOW, center=True)
        draw_text(screen, self.play.info.title, fonts.normal, (WIDTH // 2, 170), WHITE, center=True)

        rows = [("Thời gian", f"{self.seconds:.1f} giây"), ("Số lần chết", str(self.deaths))]
        if self.record:
            rows.append(("Kỷ lục", f"{self.record['time']:.1f} giây · chết {self.record['deaths']}"))
        for i, (k, v) in enumerate(rows):
            y = 215 + i * 40
            draw_text(screen, k, fonts.mid, (WIDTH // 2 - 30, y), WHITE, right=True)
            draw_text(screen, v, fonts.mid, (WIDTH // 2 + 10, y), GREEN if i == 2 else WHITE)
        if self.play.new_record:
            draw_text(screen, "KỶ LỤC MỚI!", fonts.mid, (WIDTH // 2, 350), YELLOW, center=True)

        self.menu.draw(screen, fonts, WIDTH // 2, self.menu_top, self.app.eye_active())
        menu_hint(screen, fonts, self.app.eye_active())


def read_level_title(path, default):
    """Tên màn lấy từ khoá "title" hoặc "name" trong file JSON (nếu nhóm làm màn có ghi)."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        title = data.get("title") or data.get("name")
        return str(title) if title else default
    except (OSError, ValueError, AttributeError):
        return default
