// Cho bot chơi bản web để chắc chắn màn nào cũng qua được, và thử bộ nhận diện mắt.
// Chạy:  node tools/kiem_tra_web.mjs
import { readFileSync, readdirSync } from "node:fs";
import { C, overlap, parseLevel, makeWorld, step } from "../web/js/core.js";
import { EyeRecognizer } from "../web/js/eye.js";

const dir = new URL("../levels/", import.meta.url);
let failed = 0;
const check = (ok, name) => { console.log(`${ok ? "ĐẠT" : "LỖI"}  ${name}`); if (!ok) failed++; };

function botWantsJump(w) {
  const p = w.player, lv = w.level, r = p.rect;
  if (!p.onGround) return false;
  const fx = r.x + r.w + 6, fy = r.y + r.h + 2;
  if (!lv.solids.some(s => fx >= s.x && fx < s.x + s.w && fy >= s.y && fy < s.y + s.h)) return true;
  const ahead = { x: r.x + r.w, y: r.y, w: 50, h: r.h - 2 };
  return lv.hazards.some(h => overlap(ahead, h)) || lv.solids.some(s => overlap(ahead, s));
}

for (const file of readdirSync(dir).filter(f => f.endsWith(".json")).sort()) {
  const w = makeWorld(parseLevel(JSON.parse(readFileSync(new URL(file, dir), "utf8"))));
  for (let i = 0; i < 60 * 200 && w.state !== "complete" && !w.deaths; i++) step(w, C.DT, botWantsJump(w));
  check(w.state === "complete" && !w.deaths, `${file}: bot qua màn (${w.elapsed.toFixed(1)}s, chết ${w.deaths})`);
}

function jumps(closedFor) {
  const r = new EyeRecognizer(0.3);
  let n = 0;
  for (let i = 0; i < 90; i++) {
    const t = i / 30, shut = t >= 1 && t < 1 + closedFor;
    if (r.update(t, shut ? [0.8, 0.8] : [0.06, 0.06])) n++;
  }
  return n;
}
check(jumps(0.6) === 1, "nhắm lâu -> đúng 1 lần nhảy");
check(jumps(0.12) === 0, "chớp tự nhiên -> không nhảy");
process.exit(failed ? 1 : 0);
