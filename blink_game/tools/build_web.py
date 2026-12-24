# tools/build_web.py - GOM BẢN WEB vào dist/web (thư mục đưa lên Cloudflare Pages)
# Chạy:  python tools/build_web.py
# Màn chơi, ảnh và model lấy từ bản Python, nên chỉ cần sửa 1 nơi rồi build lại.
# Ảnh thật trong assets/ được ưu tiên hơn ảnh mẫu trong assets/_mau/.
import json
import re
import shutil
from pathlib import Path

GAME = Path(__file__).resolve().parent.parent
OUT = GAME / "dist" / "web"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(GAME / "web", OUT, ignore=shutil.ignore_patterns("package.json"))
    shutil.copytree(GAME / "levels", OUT / "levels")
    (OUT / "model").mkdir()
    shutil.copy(GAME / "models" / "face_landmarker.task", OUT / "model")

    real = {p.relative_to(GAME / "assets").as_posix(): p
            for p in (GAME / "assets").rglob("*.png") if "_mau" not in p.parts}
    files = {p.relative_to(GAME / "assets" / "_mau").as_posix(): p
             for p in (GAME / "assets" / "_mau").rglob("*.png")}
    # Có ô giữa thật thì bỏ mép mẫu (tránh lệch màu); có khung thật thì bỏ khung mẫu
    for name in real:
        if name.startswith("tiles/"):
            stem = name[:-4]
            for side in ("_left", "_right"):
                files.pop(stem + side + ".png", None)
        anim = re.match(r"(player/[a-z]+|tiles/water)(_\d+)?\.png$", name)
        if anim:
            for k in [k for k in files if re.match(anim[1] + r"_\d+\.png$", k)]:
                del files[k]
    files.update(real)

    for name, src in files.items():
        (OUT / "assets" / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, OUT / "assets" / name)

    names = sorted(n[:-4] for n in files)

    def frames(prefix):
        found = [(int(m[1]), n) for n in names if (m := re.match(prefix + r"_(\d+)$", n))]
        return [n for _, n in sorted(found)] or [prefix]

    manifest = {
        "levels": sorted(p.name for p in (GAME / "levels").glob("*.json")),
        "images": names,
        "water": frames("tiles/water"),
        "player": {s: frames("player/" + s) for s in ("run", "jump", "fall", "land", "dead")},
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"Xong: {OUT}  ({size / 1e6:.1f} MB, {len(manifest['levels'])} màn)")


if __name__ == "__main__":
    main()
