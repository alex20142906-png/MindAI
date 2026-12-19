import os
import sys
import glob
import shutil
import subprocess

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
EXE_NAME = "MindAI"
ICON_NAME = "mindai_icon.ico"

def run(cmd, check=True):
    print(">", " ".join(cmd))
    return subprocess.run(cmd, cwd=SRC_DIR, check=check)

def clear_explorer_icon_cache():
    if sys.platform != "win32":
        return
    try:
        subprocess.run(["ie4uinit.exe", "-show"], check=False)
    except Exception:
        pass
    try:
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            for pat in (
                os.path.join(local, "IconCache.db"),
                os.path.join(local, "Microsoft", "Windows", "Explorer", "iconcache_*.db"),
            ):
                for f in glob.glob(pat):
                    try:
                        os.remove(f)
                    except Exception:
                        pass
        subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], check=False)
        subprocess.Popen(["explorer.exe"])
    except Exception:
        pass

def main():
    # 1. Генерируем свежий BMP-DIB mindai_icon.ico прямо в src
    run([sys.executable, os.path.join(SRC_DIR, "mindai_gui.py"), "--make-icons"])
    ico_path = os.path.join(SRC_DIR, ICON_NAME)
    if not os.path.exists(ico_path):
        raise SystemExit(f"Не найден {ico_path}")

    # 2. Чистим старую сборку
    for p in ("build", "dist", f"{EXE_NAME}.spec"):
        full = os.path.join(SRC_DIR, p)
        if os.path.isdir(full):
            shutil.rmtree(full, ignore_errors=True)
        elif os.path.exists(full):
            os.remove(full)

    # 3. PyInstaller с --icon ДО имени скрипта
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", EXE_NAME,
        "--icon", ICON_NAME,
        "--collect-all", "numpy",
        "--collect-all", "pymorphy3",
        "--collect-all", "pymorphy3_dicts_ru",
        "--add-data", r"..\data;data",
        "mindai_gui.py",
    ]
    run(cmd)

    exe_path = os.path.join(SRC_DIR, "dist", EXE_NAME, f"{EXE_NAME}.exe")
    print("Built:", exe_path)

    # 4. Проверяем, что в exe реально есть RT_ICON / наш BMP-DIB (не дефолт)
    try:
        with open(exe_path, "rb") as f:
            data = f.read()
        has_bmp_icon = b"BM" in data  # грубая проверка наличия BMP-заголовка в ресурсах
        print(f"EXE size: {len(data)} bytes, contains BMP icon block: {has_bmp_icon}")
    except Exception as e:
        print("Check error:", e)

    # 5. Сбрасываем кэш иконок Проводника
    clear_explorer_icon_cache()
    print("Готово. Проводник перезапущен, иконка MindAI.exe должна обновиться.")

if __name__ == "__main__":
    main()
import hashlib
h = hashlib.sha256()
with open(exe_path, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
sums = os.path.join(os.path.dirname(exe_path), "SHA256SUMS.txt")
with open(sums, "w", encoding="ascii") as f:
    f.write(f"{h.hexdigest()}  {EXE_NAME}.exe\n")
print("SHA256SUMS:", sums, h.hexdigest())