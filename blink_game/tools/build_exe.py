# ============================================================
# tools/build_exe.py - ĐÓNG GÓI GAME THÀNH FILE .EXE
# ------------------------------------------------------------
# Cách chạy (từ thư mục blink_game):
#     pip install pyinstaller
#     python tools/build_exe.py
#
# Kết quả:
#     dist/GameChopMat/GameChopMat.exe   <- chạy được trên máy không cài Python
#     dist/GameChopMat.zip               <- nén cả thư mục để gửi / đăng itch.io
#
# Dùng kiểu "một thư mục" (onedir) thay vì "một file" (onefile):
# MediaPipe nặng, bản một file phải giải nén ra ổ cứng MỖI lần mở game nên
# khởi động rất chậm. Người chơi chỉ cần giải nén file zip rồi mở .exe.
#
# Khi chạy, save_data.json và playtest_logs/ được tạo cạnh file .exe.
# ============================================================

import os
import shutil
import sys

GAME_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "GameChopMat"


def main():
    try:
        import PyInstaller.__main__
    except ImportError:
        print("Chưa cài PyInstaller. Chạy:  pip install pyinstaller")
        sys.exit(1)

    # Mọi đường dẫn đều tuyệt đối, để chạy script từ thư mục nào cũng được
    os.chdir(GAME_DIR)
    g = lambda *p: os.path.join(GAME_DIR, *p)
    sep = os.pathsep   # ";" trên Windows: "nguồn;đích" cho --add-data
    args = [
        g("main.py"),
        "--name", NAME,
        "--noconfirm",
        "--clean",
        "--windowed",                      # không hiện cửa sổ đen (console)
        "--distpath", g("dist"),
        "--workpath", g("build"),
        "--specpath", g("build"),
        "--add-data", f"{g('levels')}{sep}levels",
        "--add-data", f"{g('models')}{sep}models",
        "--collect-all", "mediapipe",      # MediaPipe có file .dll và dữ liệu riêng
    ]
    # Các thư viện lớn có cài trên máy nhưng game KHÔNG dùng. Không loại ra thì
    # PyInstaller kéo theo (torch một mình đã ~360 MB), bản đóng gói lên gần 1 GB.
    # KHÔNG loại matplotlib (và PIL mà nó cần): MediaPipe import nó ngay khi khởi động.
    # Sau mỗi lần sửa danh sách này, chạy "GameChopMat.exe --kiem-tra" để chắc chắn.
    for mod in ("torch", "torchvision", "torchaudio", "tensorflow", "jax", "llvmlite", "numba",
                "scipy", "onnxruntime", "pandas", "tkinter", "IPython", "sklearn", "sympy"):
        args += ["--exclude-module", mod]
    # Ảnh thật của Dev 2 (bỏ qua thư mục _mau chỉ để xem mẫu)
    for entry in os.listdir(g("assets")) if os.path.isdir(g("assets")) else []:
        if os.path.isdir(g("assets", entry)) and entry != "_mau":
            args += ["--add-data", f"{g('assets', entry)}{sep}assets/{entry}"]

    PyInstaller.__main__.run(args)

    out = g("dist", NAME)
    zip_path = shutil.make_archive(out, "zip", g("dist"), NAME)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print()
    print(f"Xong: {os.path.join(out, NAME + '.exe')}")
    print(f"Thư mục: {size / 1e6:.0f} MB · File nén: {zip_path} ({os.path.getsize(zip_path) / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
