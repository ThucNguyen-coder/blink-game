// game.js - PHẦN NHÌN bản web: vẽ, menu, hiệu chỉnh mắt, vòng lặp
import { C, parseLevel, makeWorld, step } from "./core.js";
import { startEye } from "./eye.js";

const $ = s => document.querySelector(s);
const canvas = $("#c"), ctx = canvas.getContext("2d"), panel = $("#bang"), video = $("#cam");

// ---------- Lưu tiến độ (trong trình duyệt của người chơi) ----------
let save = { unlocked: 1, best: {}, easy: false, hold: 0.3, sound: true };
try { Object.assign(save, JSON.parse(localStorage.getItem("chopmat") || "{}")); } catch {}
const persist = () => { try { localStorage.setItem("chopmat", JSON.stringify(save)); } catch {} };

// ---------- Âm thanh tự tạo ----------
let audio;
function tone(freq, dur, type = "square", vol = 0.08, to = freq) {
  if (!save.sound) return;
  audio ??= new AudioContext();
  audio.resume();
  const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
  o.type = type; o.frequency.setValueAtTime(freq, t); o.frequency.exponentialRampToValueAtTime(to, t + dur);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.001, t + dur);
  o.connect(g).connect(audio.destination); o.start(); o.stop(t + dur);
}
const SOUND = {
  jump: () => tone(330, .15, "square", .06, 660), death: () => tone(220, .4, "sawtooth", .1, 55),
  checkpoint: () => tone(660, .25, "triangle", .15, 990), complete: () => tone(523, .6, "triangle", .2, 1046),
};

// ---------- Trạng thái ----------
let manifest, images = {}, levels = [];
let screen = "loading", world = null, levelIndex = 0, camX = 0, jumpQueued = false, deadTime = 0;
let eye = null, calib = null;
let buttons = [], selected = 0, scanTime = 0;

// ---------- Menu (bàn phím, chuột, chạm, hoặc mắt: con trỏ tự chạy) ----------
function show(title, lines, items) {
  panel.hidden = false;
  panel.innerHTML = "";
  const add = (tag, text) => { const e = document.createElement(tag); e.textContent = text; panel.append(e); return e; };
  add("h1", title);
  for (const l of lines) add("p", l);
  buttons = items.map(([label, action, disabled]) => {
    const b = add("button", label);
    b.disabled = !!disabled;
    b.onclick = () => { b.blur(); tone(700, .06); action(); };
    return b;
  });
  select(Math.max(0, buttons.findIndex(b => !b.disabled)));
}
function select(i) {
  selected = i; scanTime = 0;
  buttons.forEach((b, k) => b.classList.toggle("chon", k === i));
  buttons[i]?.scrollIntoView({ block: "nearest" });
}
function move(dir) {
  for (let k = 1; k <= buttons.length; k++) {
    const i = (selected + dir * k + buttons.length * k) % buttons.length;
    if (!buttons[i].disabled) return select(i);
  }
}
const EYE_HINT = "Con trỏ tự chạy: nhắm mắt khi nó tới mục bạn muốn.";

function startScreen(error) {
  screen = "start";
  show("GAME CHỚP MẮT", [
    "Nhân vật tự chạy. Nhắm mắt để nhảy qua hố nước và gai.",
    "Hình webcam chỉ được xử lý trên máy của bạn, không lưu và không gửi đi đâu.",
    ...(error ? [error] : []),
  ], [["Chơi bằng mắt (bật webcam)", enableEye], ["Chơi bằng phím Space / chạm màn hình", menu]]);
}

async function enableEye() {
  screen = "loading";
  show("Đang mở webcam…", ["Trình duyệt sẽ hỏi quyền dùng camera. Lần đầu nạp mất vài giây."], []);
  try {
    eye = await startEye(video, onLongClose);
  } catch (err) {
    console.error(err);
    return startScreen("Không bật được webcam hoặc bộ nhận diện. Kiểm tra quyền camera, hoặc chơi bằng phím.");
  }
  eye.recognizer.longCloseTime = save.hold;
  video.classList.remove("an");
  startCalibration();
}

function menu() {
  screen = "menu"; world = null;
  show("Chọn màn", eye ? [EYE_HINT] : [], [
    ...levels.map((lv, i) => [
      `${lv.title || "Màn " + (i + 1)}` + (i >= save.unlocked ? " (khoá)" : save.best[i] ? `  ·  ${save.best[i].toFixed(1)}s` : ""),
      () => play(i), i >= save.unlocked]),
    ["Cài đặt", settings],
    ...(eye ? [["Hiệu chỉnh mắt lại", startCalibration]] : [["Bật điều khiển bằng mắt", enableEye]]),
  ]);
}

function settings(keep = 0) {
  screen = "menu";
  const redo = i => { persist(); if (eye) eye.recognizer.longCloseTime = save.hold; settings(i); };
  show("Cài đặt", eye ? [EYE_HINT] : [], [
    [`Tốc độ: ${save.easy ? "Dễ (80%)" : "Bình thường"}`, () => { save.easy = !save.easy; redo(0); }],
    [`Nhắm bao lâu để nhảy: ${save.hold.toFixed(2)}s`, () => { save.hold = save.hold >= 0.5 ? 0.2 : +(save.hold + 0.05).toFixed(2); redo(1); }],
    [`Âm thanh: ${save.sound ? "Bật" : "Tắt"}`, () => { save.sound = !save.sound; redo(2); }],
    ["Quay lại", menu],
  ]);
  if (keep) select(keep);
}

function play(i) {
  levelIndex = i; world = makeWorld(levels[i]); camX = 0; jumpQueued = false;
  screen = "play"; panel.hidden = true; buttons = [];
}

function pause(reason) {
  screen = "pause";
  show("Tạm dừng", [reason || "", ...(eye ? [EYE_HINT] : [])], [
    ["Chơi tiếp", () => { screen = "play"; panel.hidden = true; buttons = []; jumpQueued = false; }],
    ["Chơi lại màn", () => play(levelIndex)],
    ["Chọn màn", menu],
  ]);
}

function complete() {
  screen = "complete";
  const t = world.elapsed, old = save.best[levelIndex];
  if (!old || t < old) save.best[levelIndex] = t;
  save.unlocked = Math.max(save.unlocked, Math.min(levels.length, levelIndex + 2));
  persist();
  const next = levelIndex + 1 < levels.length;
  show("QUA MÀN!", [`${t.toFixed(1)} giây, chết ${world.deaths} lần.` + (old && t < old ? " Kỷ lục mới!" : "")], [
    ...(next ? [["Màn tiếp theo", () => play(levelIndex + 1)]] : []),
    ["Chơi lại", () => play(levelIndex)], ["Chọn màn", menu],
  ]);
}

// ---------- Hiệu chỉnh mắt: 2.5s mở, 2.5s nhắm ----------
function startCalibration() {
  screen = "calib";
  calib = { phase: 0, t: 0, samples: [[], []] };
  calibText("Bước 1/2: MỞ MẮT bình thường, nhìn vào màn hình");
  tone(880, .15, "sine", .3);
}
const calibText = text => show("Hiệu chỉnh mắt", [text, "Ngồi chính diện webcam, đủ sáng."], []);

function updateCalibration(dt) {
  calib.t += dt;
  if (calib.t > 0.7 && eye.face) calib.samples[calib.phase].push(eye.scores);
  if (calib.t < 2.5) return;
  if (calib.phase === 0) {
    calib.phase = 1; calib.t = 0;
    tone(880, .15, "sine", .3);
    return calibText("Bước 2/2: NHẮM MẮT lại. Nghe tiếng bíp trầm thì mở ra");
  }
  tone(440, .3, "sine", .3);
  const [open, shut] = calib.samples;
  const mean = (s, i) => s.reduce((a, v) => a + v[i], 0) / s.length;
  let error = "";
  if (open.length < 10 || shut.length < 10) error = "Không thấy rõ khuôn mặt. Ngồi chính diện webcam, thêm ánh sáng.";
  else if (!eye.recognizer.calibrate([mean(open, 0), mean(open, 1)], [mean(shut, 0), mean(shut, 1)]))
    error = "Mắt mở và nhắm trông quá giống nhau. Thử thêm ánh sáng.";
  if (!error) return menu();
  screen = "failed";
  show("Hiệu chỉnh chưa thành công", [error], [["Thử lại", startCalibration], ["Chơi bằng phím", disableEye]]);
}

function disableEye() {
  video.srcObject?.getTracks().forEach(t => t.stop());
  video.classList.add("an");
  eye = null;
  menu();
}

// ---------- Điều khiển ----------
function onLongClose() {
  if (screen === "play") jumpQueued = true;
  else if (screen !== "calib" && screen !== "failed") buttons[selected]?.click();
}
addEventListener("keydown", e => {
  if (e.repeat) return;
  if (screen === "play") {
    if (["Space", "KeyW", "ArrowUp"].includes(e.code)) { e.preventDefault(); jumpQueued = true; }
    else if (e.code === "Escape" || e.code === "KeyP") pause();
    else if (e.code === "KeyR") play(levelIndex);
  } else if (e.code === "ArrowDown" || e.code === "ArrowUp") {
    e.preventDefault(); move(e.code === "ArrowDown" ? 1 : -1);
  } else if (e.code === "Enter" || e.code === "Space") {
    e.preventDefault(); buttons[selected]?.click();
  } else if (e.code === "Escape" && screen === "pause") buttons[0].click();
});
canvas.addEventListener("pointerdown", () => { if (screen === "play") jumpQueued = true; });
document.addEventListener("visibilitychange", () => { if (document.hidden && screen === "play") pause(); });

// ---------- Vẽ ----------
const ANIM = { run: [12, true], jump: [10, false], fall: [8, true], land: [16, false], dead: [6, true] };

function tileRow(img, left, right, x, y, w) {
  ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, img.height); ctx.clip();
  const first = Math.max(0, Math.floor(-x / img.width) * img.width);
  for (let dx = first; dx < w && x + dx < C.WIDTH; dx += img.width) ctx.drawImage(img, x + dx, y);
  if (left) ctx.drawImage(left, x, y);
  if (right) ctx.drawImage(right, x + w - right.width, y);
  ctx.restore();
}

function drawObject(o, t) {
  const r = o.rect, x = r.x - camX, im = images;
  if (x + r.w < -128 || x > C.WIDTH + 128) return;
  if (o.kind === "checkpoint" || o.kind === "goal") {
    const img = im[`objects/${o.kind}`];
    ctx.drawImage(img, x + r.w / 2 - img.width / 2, r.y + r.h - img.height);
  } else if (o.kind === "spike") {
    const img = im["objects/spike"];
    tileRow(img, null, null, x, r.y + r.h - img.height, r.w);
  } else if (o.kind === "water") {
    const frames = manifest.water, top = im[frames[Math.floor(t * 8) % frames.length]], deep = im["tiles/water_deep"];
    tileRow(top, null, null, x, r.y, r.w);
    for (let y = r.y + top.height; y < r.y + r.h; y += deep.height) tileRow(deep, null, null, x, y, r.w);
  } else if (o.kind === "ground" || o.kind === "grass") {
    const img = im[`tiles/${o.kind}`];
    ctx.save();
    if (o.kind === "ground") { ctx.beginPath(); ctx.rect(x, r.y, r.w, r.h); ctx.clip(); }
    for (let y = r.y; y < r.y + r.h && y < C.HEIGHT; y += img.height)
      tileRow(img, im[`tiles/${o.kind}_left`], im[`tiles/${o.kind}_right`], x, y, r.w);
    ctx.restore();
  }
}

function text(s, x, y, size = 22, align = "left") {
  ctx.font = `${size}px "Segoe UI", Arial, sans-serif`; ctx.textAlign = align; ctx.fillStyle = "#191923";
  ctx.fillText(s, x, y);
}

function draw(t) {
  ctx.fillStyle = "#96c3f5"; ctx.fillRect(0, 0, C.WIDTH, C.HEIGHT);
  if (!manifest) return;
  const cam = world ? camX : (t * 120);
  for (const [name, factor] of [["sky", .05], ["mountains", .2], ["hills", .45]]) {
    const img = images[`background/${name}`];
    for (let x = -((cam * factor) % img.width); x < C.WIDTH; x += img.width) ctx.drawImage(img, x, C.HEIGHT - img.height);
  }
  if (!world) return;
  for (const kind of ["water", "ground", "grass", "spike", "checkpoint", "goal"])
    for (const o of world.level.objects) if (o.kind === kind) drawObject(o, t);

  const p = world.player, dead = world.state === "dead";
  if (!dead || Math.floor(world.deadTimer * 10) % 2 === 0) {
    const state = dead ? "dead" : p.anim, frames = manifest.player[state], [fps, loop] = ANIM[state];
    let i = Math.floor((dead ? deadTime : p.animTime) * fps);
    i = loop ? i % frames.length : Math.min(i, frames.length - 1);
    const img = images[frames[i]];
    ctx.drawImage(img, p.rect.x - camX + p.rect.w / 2 - img.width / 2, p.rect.y + p.rect.h - img.height);
  }

  text(`Thời gian: ${world.elapsed.toFixed(1)}s    Số lần chết: ${world.deaths}`, 20, 34);
  ctx.fillStyle = "#fff"; ctx.fillRect(20, 50, 300, 10);
  ctx.fillStyle = "#f04646"; ctx.fillRect(20, 50, 300 * Math.min(1, (p.rect.x + p.rect.w) / world.level.goal.x), 10);
  text(eye ? "Nhắm mắt / Space: nhảy    Esc: tạm dừng" : "Space / chạm: nhảy    Esc: tạm dừng", C.WIDTH - 20, 34, 18, "right");
  if (eye) {      // thanh "nhắm lâu": đầy = nhảy
    ctx.fillStyle = "#3c3c50"; ctx.fillRect(1075, 48, 190, 10);
    ctx.fillStyle = "#50aaff"; ctx.fillRect(1075, 48, 190 * eye.recognizer.hold(performance.now() / 1000), 10);
  }
}

// ---------- Vòng lặp: mô phỏng bước cố định 1/60 giây ----------
let last = performance.now(), acc = 0;
function frame(now) {
  const dt = Math.min((now - last) / 1000, 1 / 15);
  last = now;
  if (eye) {
    eye.poll();
    video.classList.toggle("thay", eye.face);
  }
  if (screen === "calib") updateCalibration(dt);
  else if (screen === "play") {
    if (eye && now / 1000 - eye.lastFace > C.NO_FACE_GRACE) pause("Không thấy khuôn mặt. Nhìn vào webcam rồi chơi tiếp.");
    else {
      acc += dt * (save.easy ? 0.8 : 1);
      while (acc >= C.DT && screen === "play") {
        acc -= C.DT;
        const events = step(world, C.DT, jumpQueued);
        jumpQueued = false;
        deadTime = world.state === "dead" ? deadTime + C.DT : 0;
        for (const e of events) SOUND[e]?.();
        if (events.includes("complete")) complete();
      }
      camX = Math.round(Math.max(0, Math.min(world.player.rect.x - C.CAMERA_LEAD, world.level.width - C.WIDTH)));
    }
  } else if (eye && buttons.length && !(eye.recognizer.hold(now / 1000) > 0)) {
    scanTime += dt;                       // con trỏ tự chạy; đang nhắm mắt thì đứng yên
    if (scanTime >= 1.8) move(1);
  }
  draw(now / 1000);
  requestAnimationFrame(frame);
}

// ---------- Nạp dữ liệu ----------
async function load() {
  show("Đang tải…", [], []);
  const json = async url => { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.json(); };
  const m = await json("manifest.json");
  await Promise.all(m.images.map(name => new Promise((ok, fail) => {
    const img = new Image();
    img.onload = () => { images[name] = img; ok(); };
    img.onerror = () => fail(new Error(name));
    img.src = `assets/${name}.png`;
  })));
  levels = await Promise.all(m.levels.map(async f => parseLevel(await json(`levels/${f}`))));
  manifest = m;
  startScreen();
}
requestAnimationFrame(frame);
load().catch(err => { console.error(err); show("Không tải được game", ["Thử tải lại trang."], []); });
