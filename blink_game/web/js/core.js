// core.js - LUẬT CHƠI bản web (chuyển từ settings.py, level.py, player.py, world.py)
// Không đụng tới trình duyệt, nên tools/kiem_tra_web.mjs chạy được bằng Node.
// SỬA THÔNG SỐ Ở ĐÂY THÌ SỬA CẢ settings.py (và ngược lại).
export const C = {
  WIDTH: 1280, HEIGHT: 720, UNIT_PX: 64, PLAYER_W: 40, PLAYER_H: 56,
  RUN_SPEED: 380, GRAVITY: 2000, JUMP_SPEED: 720, MAX_FALL_SPEED: 1200,
  JUMP_BUFFER: 0.15, COYOTE_TIME: 0.12, DEATH_PAUSE: 0.7, FALL_DEATH_MARGIN: 200,
  CAMERA_LEAD: 320, NO_FACE_GRACE: 0.5, DT: 1 / 60,
};

export const overlap = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

export function parseLevel(data) {
  const unit = data.unit_px ?? C.UNIT_PX, bottom = data.bottom_z ?? 0;
  const objects = data.objects.map(o => ({
    kind: o.type,
    rect: { x: Math.round(o.left * unit), y: Math.round(C.HEIGHT - (o.top - bottom) * unit),
            w: Math.round(o.width * unit), h: Math.round(o.height * unit) },
  }));
  const of = (...kinds) => objects.filter(o => kinds.includes(o.kind)).map(o => o.rect);
  const start = of("start")[0], goal = of("goal")[0];
  if (!start || !goal) throw new Error("Màn chơi cần có 'start' và 'goal'");
  // gai: thu nhỏ vùng chết (rộng -16, cao -12) cho công bằng
  const hazards = objects.filter(o => o.kind === "water" || o.kind === "spike").map(o =>
    o.kind === "spike" ? { x: o.rect.x + 8, y: o.rect.y + 6, w: o.rect.w - 16, h: o.rect.h - 12 } : o.rect);
  return { title: data.title, objects, solids: of("ground", "grass"), hazards,
           checkpoints: of("checkpoint"), start, goal,
           width: Math.max(...objects.map(o => o.rect.x + o.rect.w)) };
}

const spawnFrom = m => ({ x: m.x + Math.floor(m.w / 2) - C.PLAYER_W / 2, y: m.y + m.h - C.PLAYER_H });

export function makePlayer({ x, y }) {
  return { rect: { x, y, w: C.PLAYER_W, h: C.PLAYER_H }, x, y, vy: 0, onGround: false,
           buffer: 0, coyote: 0, anim: "run", animTime: 0, justPlaced: true };
}

function updatePlayer(p, dt, solids, jumpPressed) {
  p.buffer = jumpPressed ? C.JUMP_BUFFER : p.buffer - dt;
  p.coyote = p.onGround ? C.COYOTE_TIME : p.coyote - dt;
  const wasOnGround = p.onGround;
  let jumped = false;
  if (p.buffer > 0 && p.coyote > 0) {
    p.vy = -C.JUMP_SPEED; p.buffer = p.coyote = 0; p.onGround = false; jumped = true;
  }
  p.vy = Math.min(p.vy + C.GRAVITY * dt, C.MAX_FALL_SPEED);

  const r = p.rect;
  p.x += C.RUN_SPEED * dt; r.x = Math.round(p.x); r.y = Math.round(p.y);
  for (const s of solids) if (overlap(r, s)) { r.x = s.x - r.w; p.x = r.x; }

  p.y += p.vy * dt; r.x = Math.round(p.x); r.y = Math.round(p.y);
  p.onGround = false;
  for (const s of solids) {
    if (!overlap(r, s)) continue;
    if (p.vy > 0) { r.y = s.y - r.h; p.onGround = true; }
    else if (p.vy < 0) r.y = s.y + s.h;
    p.vy = 0; p.y = r.y;
  }

  // hoạt ảnh (chỉ để vẽ)
  let next = "run";
  if (jumped) next = "jump";
  else if (!p.onGround) next = p.vy < 0 ? "jump" : "fall";
  else if (!wasOnGround && !p.justPlaced) next = "land";
  else if (p.anim === "land" && p.animTime < 2 / 16) next = "land";
  p.justPlaced = false;
  if (next !== p.anim) { p.anim = next; p.animTime = 0; }
  p.animTime += dt;
  return jumped;
}

export function makeWorld(level) {
  const respawn = spawnFrom(level.start);
  return { level, respawn, player: makePlayer(respawn), state: "playing",
           deadTimer: 0, deaths: 0, elapsed: 0, reached: new Set() };
}

export function step(w, dt, jump) {
  const events = [];
  if (w.state === "complete") return events;
  if (w.state === "dead") {
    w.deadTimer -= dt;
    if (w.deadTimer <= 0) { w.player = makePlayer(w.respawn); w.state = "playing"; events.push("respawn"); }
    return events;
  }
  w.elapsed += dt;
  const p = w.player, lv = w.level;
  if (updatePlayer(p, dt, lv.solids, jump)) events.push("jump");
  for (const cp of lv.checkpoints) {
    const key = cp.x + "," + cp.y;
    if (overlap(p.rect, cp) && !w.reached.has(key)) { w.reached.add(key); w.respawn = spawnFrom(cp); events.push("checkpoint"); }
  }
  if (lv.hazards.some(h => overlap(p.rect, h)) || p.rect.y > C.HEIGHT + C.FALL_DEATH_MARGIN) {
    w.state = "dead"; w.deadTimer = C.DEATH_PAUSE; w.deaths++; events.push("death");
    return events;
  }
  if (overlap(p.rect, lv.goal)) { w.state = "complete"; events.push("complete"); }
  return events;
}
