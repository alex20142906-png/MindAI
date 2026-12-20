import tkinter as tk
from tkinter import scrolledtext, messagebox, filedialog
import numpy as np
import pymorphy3
from functools import lru_cache
import os, sys, re, json, random, shutil, threading, traceback, struct, zlib
from datetime import datetime

def enable_windows_dpi_awareness():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
    except Exception:
        pass

def _set_win32_window_icon(win, ico_path):
    if sys.platform != "win32" or not ico_path or not os.path.exists(ico_path):
        return
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        user32.LoadImageW.argtypes = [
            wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
            ctypes.c_int, ctypes.c_int, wintypes.UINT
        ]
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.SendMessageW.argtypes = [
            wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
        ]
        user32.SendMessageW.restype = wintypes.LPARAM
        try:
            win.update_idletasks()
        except Exception:
            pass
        hwnd = win.winfo_id()
        hwnd_root = user32.GetAncestor(hwnd, 2) or hwnd
        if not hwnd_root:
            return
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x00000010
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        cx_small = user32.GetSystemMetrics(49) or 16
        cy_small = user32.GetSystemMetrics(50) or 16
        cx_big = user32.GetSystemMetrics(11) or 32
        cy_big = user32.GetSystemMetrics(12) or 32
        h_small = user32.LoadImageW(None, ico_path, IMAGE_ICON, cx_small, cy_small, LR_LOADFROMFILE)
        h_big = user32.LoadImageW(None, ico_path, IMAGE_ICON, cx_big, cy_big, LR_LOADFROMFILE)
        if h_small:
            user32.SendMessageW(hwnd_root, WM_SETICON, ICON_SMALL, h_small)
        if h_big:
            user32.SendMessageW(hwnd_root, WM_SETICON, ICON_BIG, h_big)
    except Exception:
        pass

def _set_titlebar_theme(win, dark=True):
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        dwmapi = ctypes.windll.dwmapi
        user32 = ctypes.windll.user32
        user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
        user32.GetAncestor.restype = wintypes.HWND
        dwmapi.DwmSetWindowAttribute.argtypes = [
            wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD
        ]
        dwmapi.DwmSetWindowAttribute.restype = ctypes.c_long
        try:
            win.update_idletasks()
        except Exception:
            pass
        hwnd = win.winfo_id()
        hwnd_root = user32.GetAncestor(hwnd, 2) or hwnd
        if not hwnd_root:
            return
        val = ctypes.c_int(1 if dark else 0)
        for attr in (20, 19):
            try:
                dwmapi.DwmSetWindowAttribute(hwnd_root, attr, ctypes.byref(val), ctypes.sizeof(val))
            except Exception:
                pass
        color = ctypes.c_int(0x002A170F if dark else 0x00FFFFFF)
        try:
            dwmapi.DwmSetWindowAttribute(hwnd_root, 35, ctypes.byref(color), ctypes.sizeof(color))
        except Exception:
            pass
        text_color = ctypes.c_int(0x00F1F5F9 if dark else 0x0023170F)
        try:
            dwmapi.DwmSetWindowAttribute(hwnd_root, 36, ctypes.byref(text_color), ctypes.sizeof(text_color))
        except Exception:
            pass
    except Exception:
        pass

def _window_ico_for(theme):
    udir = globals().get("user_data_dir")
    if not udir:
        return ""
    if theme == "light":
        cand = os.path.join(udir, "mindai_window_light.ico")
        if os.path.exists(cand):
            return cand
    cand = os.path.join(udir, "mindai_window.ico")
    if os.path.exists(cand):
        return cand
    return os.path.join(udir, "mindai_icon.ico")

def _window_png_for(theme):
    udir = globals().get("user_data_dir")
    if not udir:
        return ""
    if theme == "light":
        cand = os.path.join(udir, "mindai_icon_light.png")
        if os.path.exists(cand):
            return cand
    return os.path.join(udir, "mindai_icon.png")

def _apply_window_icon(win, theme="dark"):
    try:
        win._icon_theme = theme
        udir = globals().get("user_data_dir")
        if not udir:
            return
        png = _window_png_for(theme)
        win_ico = _window_ico_for(theme)
        if win_ico and os.path.exists(win_ico):
            try:
                win.iconbitmap(win_ico)
            except Exception:
                pass
            try:
                win.iconbitmap(default=win_ico)
            except Exception:
                pass
        if png and os.path.exists(png):
            try:
                ph = tk.PhotoImage(file=png)
                try:
                    win.iconphoto(False, ph)
                except Exception:
                    pass
                try:
                    win.iconphoto(True, ph)
                except Exception:
                    pass
                win._icon_photo_ref = ph
            except Exception:
                pass
        _set_win32_window_icon(win, win_ico)
        def reapply(w=win):
            _set_win32_window_icon(w, _window_ico_for(getattr(w, "_icon_theme", "dark")))
        try:
            win.after(60, reapply)
            win.after(250, reapply)
        except Exception:
            pass
    except Exception:
        pass

def show_crash_report(exc_type, exc_value, exc_tb):
    err_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        r = tk.Tk()
        r.withdraw()
        _apply_window_icon(r, "dark")
        messagebox.showerror("Ошибка MindAI", f"Произошла ошибка:\n\n{err_text}")
    except Exception:
        pass
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = show_crash_report

_morph_instance = None

def get_morph():
    global _morph_instance
    if _morph_instance is None:
        _morph_instance = pymorphy3.MorphAnalyzer()
    return _morph_instance

@lru_cache(maxsize=20000)
def parse_word(word):
    return get_morph().parse(word)[0]

@lru_cache(maxsize=20000)
def get_lemma(word):
    return parse_word(word).normal_form

# 1. ПУТИ И АВТО-РАСПАКОВКА ВШИТОГО МОЗГА
BRAIN_VERSION = 4
BRAND_ICON_VERSION = 6

if getattr(sys, 'frozen', False):
    bundled_data = os.path.join(getattr(sys, '_MEIPASS', os.path.dirname(sys.executable)), "data")
    user_data_dir = os.path.join(os.path.dirname(sys.executable), "MindAI_Data")
    app_src_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bundled_data = os.path.join(base_dir, "data")
    user_data_dir = bundled_data
    app_src_dir = os.path.dirname(os.path.abspath(__file__))

os.makedirs(user_data_dir, exist_ok=True)
for fname in ("clause_brain.npz", "knowledge.txt"):
    src_f, dst_f = os.path.join(bundled_data, fname), os.path.join(user_data_dir, fname)
    if os.path.exists(src_f) and not os.path.exists(dst_f):
        shutil.copy2(src_f, dst_f)

brain_file = os.path.join(user_data_dir, "clause_brain.npz")
private_file = os.path.join(user_data_dir, "private_memory.txt")
public_file = os.path.join(user_data_dir, "knowledge.txt")
history_file = os.path.join(user_data_dir, "chat_history.json")
ui_settings_file = os.path.join(user_data_dir, "ui_settings.json")
icon_ver_file = os.path.join(user_data_dir, "icon_version.txt")

# ==========================================
# 1.5. ЛОГОТИП, СУПЕРСЭМПЛИНГ, BMP-DIB ICO
# ==========================================
def _encode_png(width, height, rgba):
    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xffffffff
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y].tobytes())
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )

def _bmp_dib_from_rgba(rgba):
    h, w, _ = rgba.shape
    xor_rows = bytearray()
    for y in range(h - 1, -1, -1):
        row = rgba[y]
        for x in range(w):
            r, g, b, a = int(row[x, 0]), int(row[x, 1]), int(row[x, 2]), int(row[x, 3])
            xor_rows.extend((b, g, r, a))
    and_row_bytes = ((w + 31) // 32) * 4
    and_mask = bytearray(and_row_bytes * h)
    for y in range(h):
        row = rgba[h - 1 - y]
        for x in range(w):
            if row[x, 3] < 128:
                and_mask[y * and_row_bytes + (x // 8)] |= (0x80 >> (x % 8))
    header = struct.pack("<IiiHHIIiiII", 40, w, h * 2, 1, 32, 0, len(xor_rows) + len(and_mask), 0, 0, 0, 0)
    return header + bytes(xor_rows) + bytes(and_mask)

def _write_ico_bmp(path, images):
    count = len(images)
    header = struct.pack("<HHH", 0, 1, count)
    entries = bytearray()
    payload = bytearray()
    offset = 6 + 16 * count
    for size, rgba in images:
        data = _bmp_dib_from_rgba(rgba)
        w_byte = 0 if size >= 256 else size
        h_byte = 0 if size >= 256 else size
        entries.extend(struct.pack("<BBBBHHII", w_byte, h_byte, 0, 0, 1, 32, len(data), offset))
        payload.extend(data)
        offset += len(data)
    with open(path, "wb") as f:
        f.write(header + bytes(entries) + bytes(payload))

def _sdf_segment(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    wx, wy = px - ax, py - ay
    denom = vx * vx + vy * vy + 1e-9
    t = np.clip((wx * vx + wy * vy) / denom, 0.0, 1.0)
    cx, cy = ax + t * vx, ay + t * vy
    return np.sqrt((px - cx) ** 2 + (py - cy) ** 2)

def _blend_over(dst_r, dst_g, dst_b, dst_a, src_r, src_g, src_b, src_a):
    out_a = src_a + dst_a * (1.0 - src_a)
    inv = 1.0 - src_a
    denom = np.maximum(out_a, 1e-6)
    out_r = (src_r * src_a + dst_r * dst_a * inv) / denom
    out_g = (src_g * src_a + dst_g * dst_a * inv) / denom
    out_b = (src_b * src_a + dst_b * dst_a * inv) / denom
    return out_r, out_g, out_b, out_a

def _render_logo_float(size, theme="dark"):
    coords = (np.arange(size, dtype=np.float32) + 0.5) / size * 2.0 - 1.0
    X, Y = np.meshgrid(coords, coords)
    px = 2.0 / max(size, 1)
    aa = max(px * 1.15, 0.014)
    r_sq = (np.abs(X) ** 4.2 + np.abs(Y) ** 4.2) ** (1.0 / 4.2)
    bg_mask = np.clip((0.92 - r_sq) / aa + 0.5, 0.0, 1.0)
    grad_t = np.clip((0.95 - Y) / 1.9, 0.0, 1.0)
    if theme == "light":
        bg_r = 255.0 - grad_t * 20.0
        bg_g = 255.0 - grad_t * 11.0
        bg_b = 255.0 - grad_t * 0.0
        rim_color = (79.0, 140.0, 255.0)
        rim_alpha = 0.80
        cut_color = (246.0, 250.0, 255.0)
    else:
        bg_r = 10.0 + grad_t * 14.0
        bg_g = 17.0 + grad_t * 20.0
        bg_b = 31.0 + grad_t * 36.0
        rim_color = (59.0, 130.0, 246.0)
        rim_alpha = 0.55
        cut_color = (12.0, 19.0, 34.0)
    R = bg_r * bg_mask
    G = bg_g * bg_mask
    B = bg_b * bg_mask
    A = bg_mask
    if size >= 28:
        rim_w = 0.034 if size >= 40 else 0.024
        rim_mask = np.clip(1.0 - np.abs(r_sq - 0.895) / rim_w, 0.0, 1.0) * bg_mask * rim_alpha
        R, G, B, A = _blend_over(R, G, B, A,
            np.full_like(R, rim_color[0]), np.full_like(R, rim_color[1]), np.full_like(R, rim_color[2]), rim_mask)
    scale = 1.07 if size <= 28 else 1.0
    pts = [
        (-0.42 * scale, 0.31 * scale),
        (-0.42 * scale, -0.31 * scale),
        (0.0, 0.08 * scale),
        (0.42 * scale, -0.31 * scale),
        (0.42 * scale, 0.31 * scale),
    ]
    d_m = np.full_like(X, 10.0)
    for (x1, y1), (x2, y2) in zip(pts[:-1], pts[1:]):
        d_m = np.minimum(d_m, _sdf_segment(X, Y, x1, y1, x2, y2))
    hw = 0.122 if size <= 28 else 0.110
    m_mask = np.clip((hw - d_m) / aa + 0.5, 0.0, 1.0)
    mt = np.clip((Y + 0.31) / 0.62, 0.0, 1.0)
    mr = 79.0 * (1.0 - mt) + 56.0 * mt
    mg = 140.0 * (1.0 - mt) + 189.0 * mt
    mb = 255.0 * (1.0 - mt) + 248.0 * mt
    R, G, B, A = _blend_over(R, G, B, A, mr, mg, mb, m_mask)
    sx, sy = 0.42 * scale, -0.31 * scale
    d_dot = np.sqrt((X - sx) ** 2 + (Y - sy) ** 2)
    if size >= 28:
        cut_r = 0.205 if size >= 40 else 0.190
        cut_mask = np.clip((cut_r - d_dot) / aa + 0.5, 0.0, 1.0)
        R, G, B, A = _blend_over(R, G, B, A,
            np.full_like(R, cut_color[0]), np.full_like(R, cut_color[1]), np.full_like(R, cut_color[2]), cut_mask * 0.95)
    dot_r = 0.155 if size <= 24 else (0.145 if size <= 48 else 0.132)
    dot_mask = np.clip((dot_r - d_dot) / aa + 0.5, 0.0, 1.0)
    R, G, B, A = _blend_over(R, G, B, A,
        np.full_like(R, 16.0), np.full_like(R, 185.0), np.full_like(R, 129.0), dot_mask)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 0] = np.clip(R, 0, 255)
    out[..., 1] = np.clip(G, 0, 255)
    out[..., 2] = np.clip(B, 0, 255)
    out[..., 3] = np.clip(A * 255.0, 0, 255)
    return out

def _render_logo_rgba(size, supersample=1, theme="dark"):
    if supersample <= 1:
        return _render_logo_float(size, theme=theme).astype(np.uint8)
    big = _render_logo_float(size * supersample, theme=theme)
    reshaped = big.reshape(size, supersample, size, supersample, 4)
    averaged = reshaped.mean(axis=(1, 3))
    return np.clip(averaged, 0, 255).astype(np.uint8)

def generate_brand_icons(force=False):
    targets = {
        "dark": {
            "png": os.path.join(user_data_dir, "mindai_icon.png"),
            "ico": os.path.join(user_data_dir, "mindai_icon.ico"),
            "win": os.path.join(user_data_dir, "mindai_window.ico"),
        },
        "light": {
            "png": os.path.join(user_data_dir, "mindai_icon_light.png"),
            "ico": os.path.join(user_data_dir, "mindai_icon_light.ico"),
            "win": os.path.join(user_data_dir, "mindai_window_light.ico"),
        },
    }
    need_regen = force
    if not need_regen:
        for th, d in targets.items():
            if not (os.path.exists(d["png"]) and os.path.exists(d["ico"]) and os.path.exists(d["win"])):
                need_regen = True
                break
        if not need_regen:
            try:
                with open(icon_ver_file, "r", encoding="utf-8") as f:
                    ver = int(f.read().strip())
                if ver != BRAND_ICON_VERSION:
                    need_regen = True
            except Exception:
                need_regen = True
    if not need_regen:
        return
    try:
        for th, d in targets.items():
            main_rgba = _render_logo_rgba(256, supersample=2, theme=th)
            with open(d["png"], "wb") as f:
                f.write(_encode_png(256, 256, main_rgba))
            ico_sizes = [16, 24, 32, 48, 64, 128, 256]
            ico_images = []
            for s in ico_sizes:
                ss = 4 if s <= 64 else 2
                ico_images.append((s, _render_logo_rgba(s, supersample=ss, theme=th)))
            _write_ico_bmp(d["ico"], ico_images)
            win_sizes = [16, 24, 32, 48, 64]
            win_images = []
            for s in win_sizes:
                win_images.append((s, _render_logo_rgba(s, supersample=4, theme=th)))
            _write_ico_bmp(d["win"], win_images)
        with open(icon_ver_file, "w", encoding="utf-8") as f:
            f.write(str(BRAND_ICON_VERSION))
        try:
            if os.path.isdir(app_src_dir):
                src_dark = os.path.join(app_src_dir, "mindai_icon.ico")
                src_light = os.path.join(app_src_dir, "mindai_icon_light.ico")
                if os.path.abspath(src_dark) != os.path.abspath(targets["dark"]["ico"]):
                    shutil.copy2(targets["dark"]["ico"], src_dark)
                if os.path.abspath(src_light) != os.path.abspath(targets["light"]["ico"]):
                    shutil.copy2(targets["light"]["ico"], src_light)
        except Exception:
            pass
    except Exception:
        pass

def make_header_logo_file(px_size, theme="dark"):
    px_size = max(24, int(px_size))
    path = os.path.join(user_data_dir, f"mindai_logo_{theme}_{px_size}.png")
    try:
        if not os.path.exists(path):
            rgba = _render_logo_rgba(px_size, supersample=4, theme=theme)
            with open(path, "wb") as f:
                f.write(_encode_png(px_size, px_size, rgba))
    except Exception:
        pass
    return path

if "--make-icons" in sys.argv:
    generate_brand_icons(force=True)
    try:
        src_dark = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mindai_icon.ico")
        dst_dark = os.path.join(user_data_dir, "mindai_icon.ico")
        if os.path.exists(dst_dark):
            shutil.copy2(dst_dark, src_dark)
        src_light = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mindai_icon_light.ico")
        dst_light = os.path.join(user_data_dir, "mindai_icon_light.ico")
        if os.path.exists(dst_light):
            shutil.copy2(dst_light, src_light)
        print("OK: icons generated ->", src_dark)
    except Exception as e:
        print("Icon copy error:", e)
    sys.exit(0)

generate_brand_icons()

# 2. СЛОВАРИ И ФИЛЬТР
STOP_WORDS = {
    "что", "какой", "какую", "какие", "как", "где", "расскажи", "напомни", "про", "о", "об",
    "такое", "у", "или", "нет", "да", "это", "и", "в", "на", "с", "а", "но", "не", "знаешь",
    "привет", "здравствуй", "кем", "чем", "кого", "чего", "кому", "чему", "зачем", "почему",
    "ещё", "еще", "подробнее", "давай", "подробней", "детальнее", "продолжай", "связаны",
    "связано", "общего", "отличается", "отличие", "сравни", "разница", "между", "нужен",
    "нужна", "нужно", "нужны", "работает", "придумай", "идею", "думаешь", "мнение", "пофантазируй",
    "будет", "если", "соединить", "историю", "сюжет", "представь", "сочини", "напиши", "выдумай", "опиши",
    "делает", "делают", "делать", "сделать", "используется", "используют", "служит", "помогает",
    "текст", "рассказ", "сказку", "история"
}

CHAT_STOP_WORDS = {
    "давай", "давайте", "поболтать", "поболтаем", "поговорить", "поговорим",
    "пообщаться", "пообщаемся", "побеседовать", "побеседуем", "болтать", "общаться",
    "разговор", "беседа", "спасибо", "спсибо", "спасиб", "сенкс", "сэнкс",
    "благодарю", "благодарствовать", "благодарствую", "благодарность", "благодарности",
    "спс", "пасиб", "пасибо", "пожалуйста", "пока", "прощать", "прощай", "прощайте",
    "досвидания", "свидание", "встреча", "хай", "салют", "приветствовать", "приветствую",
    "дело", "настроение", "самочувствие", "звать", "зовут", "уметь", "умеешь", "умеет",
    "мочь", "можешь", "может", "помочь", "помоги", "помощь", "выручай", "себя", "себе",
    "думать", "думаешь", "считать", "считаешь", "сказать", "скажешь", "нравиться",
    "нравится", "любить", "любишь", "ок", "окей", "ладно", "хорошо", "понять", "понял",
    "поняла", "ясно", "понятно", "ага", "угу", "конечно", "согласен", "согласна",
    "начать", "начнём", "начнем", "начинать", "начинай", "начинаем", "продолжить",
    "продолжим", "дальше", "извинить", "извини", "простить", "прости", "сорри",
    "плиз", "пжл", "хотеть", "хочу", "хочешь", "хотим", "хотят", "можно", "разрешить",
    "разреши", "разрешите",
    "вообще", "просто", "именно", "конкретно", "например", "вроде", "типа",
    "кстати", "ну", "вот", "там", "тут", "здесь", "сейчас", "теперь", "потом",
    "тогда", "опять", "снова", "уже", "только", "даже", "ведь", "же", "ли", "бы",
    "всё", "все", "всякий", "каждый", "любой", "некоторый", "данный",
    "этот", "эта", "эти", "тот", "та", "то", "те", "такой", "такая", "такие", "такова",
    "свой", "своя", "своё", "свое", "свои",
    "который", "которая", "которое", "которые", "чей", "чья", "чьё", "чьи",
    "сколько", "куда", "откуда", "когда", "отчего", "почём", "насколько", "настолько",
    "кто", "что-нибудь", "что-то", "что-либо", "какой-нибудь", "интересный", "интересно",
    "объяснить", "объясни", "пояснить", "поясни", "сказать", "скажи", "ответить", "ответь",
    "показать", "покажи", "означать", "означает", "значить", "значит", "обозначать",
    "обозначает", "рассказать", "расскажите", "расскажешь", "напомнить", "напомните",
    "описать", "опиши", "перечислить", "перечисли", "назвать", "назови",
    "придумать", "придумал", "придумала", "сочинить", "сочинил", "сочинила",
    "выдумать", "выдумал", "представить", "представь", "пофантазировать",
    "написать", "написал", "написала", "напиши", "представлять", "являться", "называть",
    "собой", "развлеки", "удиви",
}

QUERY_STOP_WORDS = STOP_WORDS | CHAT_STOP_WORDS

QUERY_SYNONYMS = {
    "комп": ["компьютер"],
    "прога": ["программа"],
    "программка": ["программа"],
    "инет": ["интернет"],
    "интернетик": ["интернет"],
    "видюха": ["видеокарта"],
    "видяха": ["видеокарта"],
    "оперативка": ["оперативный", "память"],
    "нейронка": ["нейросеть"],
    "нейросетка": ["нейросеть"],
    "крипта": ["криптография"],
    "ии": ["искусственный", "интеллект"],
    "бд": ["база", "данные"],
    "сервак": ["сервер"],
    "телефончик": ["телефон"],
    "винда": ["windows"],
    "виндовс": ["windows"],
    "линукс": ["linux"],
    "андроид": ["android"],
}

def expand_synonyms(lemmas):
    out = []
    seen = set()
    for l in lemmas:
        if l not in seen:
            seen.add(l)
            out.append(l)
        for syn in QUERY_SYNONYMS.get(l, []):
            if syn not in seen:
                seen.add(syn)
                out.append(syn)
    return out

PRONOUNS = {
    "я", "меня", "мне", "мной", "мой", "моя", "моё", "мое", "мои",
    "ты", "тебя", "тебе", "тобой", "твой", "твоя", "твоё", "твое", "твои",
    "мы", "вы", "наш", "ваш", "он", "она", "оно", "они", "его", "её", "ее", "их", "ним", "ней", "ними"
}

SAFE_PARTICIPLE_MAP = {
    "сохранить": {"pssv": ("сохраняется", "сохраняются")},
    "сохранять": {"pssv": ("сохраняется", "сохраняются"), "actv": ("сохраняет", "сохраняют")},
    "воспринимать": {"pssv": ("воспринимается", "воспринимаются"), "actv": ("воспринимает", "воспринимают")},
    "использовать": {"pssv": ("используется", "используются"), "actv": ("использует", "используют")},
    "создать": {"pssv": ("создаётся", "создаются"), "actv": ("создаёт", "создают")},
    "создавать": {"pssv": ("создаётся", "создаются"), "actv": ("создаёт", "создают")},
    "построить": {"pssv": ("строится", "строятся"), "actv": ("строит", "строят")},
    "связать": {"pssv": ("связывается", "связываются"), "actv": ("связывает", "связывают")},
    "связывать": {"pssv": ("связывается", "связываются"), "actv": ("связывает", "связывают")},
    "основать": {"pssv": ("основывается", "основываются"), "actv": ("основывает", "основывают")},
    "основывать": {"pssv": ("основывается", "основываются"), "actv": ("основывает", "основывают")},
    "предназначить": {"pssv": ("предназначается", "предназначаются")},
    "предназначать": {"pssv": ("предназначается", "предназначаются"), "actv": ("предназначает", "предназначают")},
    "расположить": {"pssv": ("располагается", "располагаются"), "actv": ("располагает", "располагают")},
    "располагать": {"pssv": ("располагается", "располагаются"), "actv": ("располагает", "располагают")},
    "применять": {"pssv": ("применяется", "применяются"), "actv": ("применяет", "применяют")},
    "управлять": {"pssv": ("управляется", "управляются"), "actv": ("управляет", "управляют")},
    "окружить": {"pssv": ("окружается", "окружаются"), "actv": ("окружает", "окружают")},
    "окружать": {"pssv": ("окружается", "окружаются"), "actv": ("окружает", "окружают")},
    "покрыть": {"pssv": ("покрывается", "покрываются"), "actv": ("покрывает", "покрывают")},
    "покрывать": {"pssv": ("покрывается", "покрываются"), "actv": ("покрывает", "покрывают")},
    "наполнить": {"pssv": ("наполняется", "наполняются"), "actv": ("наполняет", "наполняют")},
    "наполнять": {"pssv": ("наполняется", "наполняются"), "actv": ("наполняет", "наполняют")},
    "объединить": {"pssv": ("объединяется", "объединяются"), "actv": ("объединяет", "объединяют")},
    "объединять": {"pssv": ("объединяется", "объединяются"), "actv": ("объединяет", "объединяют")},
    "написать": {"pssv": ("пишется", "пишутся"), "actv": ("пишет", "пишут")},
    "выстроить": {"pssv": ("выстраивается", "выстраиваются"), "actv": ("выстраивает", "выстраивают")},
    "выстраивать": {"pssv": ("выстраивается", "выстраиваются"), "actv": ("выстраивает", "выстраивают")},
    "обусловить": {"pssv": ("обусловливается", "обусловливаются"), "actv": ("обусловливает", "обусловливают")},
    "обусловливать": {"pssv": ("обусловливается", "обусловливаются"), "actv": ("обусловливает", "обусловливают")},
    "зарядить": {"pssv": ("заряжается", "заряжаются"), "actv": ("заряжает", "заряжают")},
    "заряжать": {"pssv": ("заряжается", "заряжаются"), "actv": ("заряжает", "заряжают")},
    "сгорать": {"actv": ("сгорает", "сгорают")},
    "отвечать": {"actv": ("отвечает", "отвечают")},
    "содержать": {"actv": ("содержит", "содержат")},
    "заниматься": {"actv": ("занимается", "занимаются")},
    "сопровождаться": {"actv": ("сопровождается", "сопровождаются")},
    "относиться": {"actv": ("относится", "относятся")},
    "превышать": {"actv": ("превышает", "превышают")},
    "населить": {"pssv": ("населяется", "населяются")},
    "населять": {"pssv": ("населяется", "населяются"), "actv": ("населяет", "населяют")},
    "обеспечивать": {"actv": ("обеспечивает", "обеспечивают"), "pssv": ("обеспечивается", "обеспечиваются")},
    "удерживать": {"actv": ("удерживает", "удерживают"), "pssv": ("удерживается", "удерживаются")},
    "представлять": {"actv": ("представляет", "представляют"), "pssv": ("представляется", "представляются")},
    "представить": {"actv": ("представляет", "представляют"), "pssv": ("представляется", "представляются")},
    "составлять": {"actv": ("составляет", "составляют")},
    "разделять": {"actv": ("разделяет", "разделяют"), "pssv": ("разделяется", "разделяются")},
    "характеризоваться": {"actv": ("характеризуется", "характеризуются")},
    "выполнять": {"actv": ("выполняет", "выполняют"), "pssv": ("выполняется", "выполняются")},
    "обрабатывать": {"actv": ("обрабатывает", "обрабатывают"), "pssv": ("обрабатывается", "обрабатываются")},
}

STORY_VERBS = [
    "заметить", "исследовать", "осветить", "запустить", "наблюдать",
    "увидеть", "открыть", "обнаружить", "отправить", "преодолеть",
    "изучить", "защитить", "ускорить", "достичь", "покинуть", "встретить",
    "разгадать", "активировать", "обогнуть", "перехватить", "просканировать",
    "зафиксировать", "рассчитать", "развернуть", "вычислить", "расшифровать",
    "отразить", "поглотить", "пронзить", "охватить", "освоить",
    "вызвать", "направить", "подготовить", "сформировать", "принять",
    "взлететь", "скользить", "вспыхнуть", "исчезнуть", "приблизиться",
    "подняться", "спуститься", "пролететь", "мелькнуть", "загудеть",
    "скрыться", "появиться", "шагнуть", "промчаться", "пронестись",
    "замереть", "приземлиться", "стартовать", "уклониться", "развернуться",
    "выровняться", "остановиться", "пристыковаться"
]

INTRANSITIVE_VERBS = {
    "взлететь", "скользить", "вспыхнуть", "исчезнуть", "приблизиться",
    "подняться", "спуститься", "пролететь", "мелькнуть", "загудеть",
    "скрыться", "появиться", "шагнуть", "промчаться", "пронестись",
    "замереть", "приземлиться", "стартовать", "уклониться", "развернуться",
    "выровняться", "остановиться", "пристыковаться"
}

# Прилагательные, разделённые по одушевлённости (фикс «отважная атмосфера»)
# Прилагательные: универсальные + одушевлённые + по классам объектов.
STORY_ADJS_ANIMATE_ONLY = [
    "отважный", "смелый", "храбрый", "весёлый", "добрый", "злой",
    "умный", "осторожный", "внимательный", "решительный",
    "любознательный", "хитрый", "спокойный", "настороженный",
]

STORY_ADJS_UNIVERSAL = [
    "серебристый", "ледяной", "кристальный", "металлический",
    "огненный", "прозрачный", "раскалённый", "сияющий",
    "квантовый", "световой",
    "холодный", "глубокий", "бескрайний", "огромный",
    "неподвижный", "тёмный", "лёгкий", "тяжёлый",
    "плотный", "тонкий",
    "яркий", "гигантский", "невидимый", "блестящий",
    "туманный", "автоматический",
    "таинственный", "загадочный",
    "неизвестный", "секретный", "автономный", "мощный",
    "быстрый", "медленный", "стремительный",
]

STORY_ADJS_BY_CLASS = {
    "PLANET": ["звёздный", "орбитальный", "космический", "солнечный",
               "лунный", "марсианский", "далёкий", "древний",
               "дальний", "ближний", "заброшенный", "тихий"],
    "COSMIC": ["звёздный", "орбитальный", "космический", "межзвёздный",
               "далёкий", "дальний", "ближний", "тихий"],
    "VEHICLE": ["орбитальный", "космический", "межзвёздный",
                "далёкий", "древний", "дальний", "ближний", "заброшенный"],
    "STRUCTURE": ["далёкий", "древний", "дальний", "ближний",
                  "заброшенный", "тихий"],
    "DEVICE": ["древний", "заброшенный"],
    "NATURAL": ["тихий", "далёкий"],
}

STORY_ADJS = list(dict.fromkeys(
    STORY_ADJS_ANIMATE_ONLY + STORY_ADJS_UNIVERSAL +
    [a for lst in STORY_ADJS_BY_CLASS.values() for a in lst]
))

def story_adj_pool(animacy="inan", noun_class=None):
    if animacy == "anim":
        return list(STORY_ADJS_ANIMATE_ONLY) + list(STORY_ADJS_UNIVERSAL)
    pool = list(STORY_ADJS_UNIVERSAL)
    if noun_class and noun_class in STORY_ADJS_BY_CLASS:
        pool.extend(STORY_ADJS_BY_CLASS[noun_class])
    return list(dict.fromkeys(pool))

NOUN_CLASS = {
    "планета": "PLANET", "земля": "PLANET", "марс": "PLANET", "юпитер": "PLANET",
    "спутник": "PLANET", "луна": "PLANET", "астероид": "PLANET", "комета": "PLANET",
    "космос": "COSMIC", "галактика": "COSMIC", "туманность": "COSMIC", "звезда": "COSMIC",
    "орбита": "COSMIC", "горизонт": "COSMIC", "сектор": "COSMIC", "маршрут": "COSMIC",
    "корабль": "VEHICLE", "звездолёт": "VEHICLE", "ракета": "VEHICLE",
    "модуль": "VEHICLE", "зонд": "VEHICLE",
    "станция": "STRUCTURE", "база": "STRUCTURE", "завод": "STRUCTURE",
    "шлюз": "STRUCTURE", "купол": "STRUCTURE", "маяк": "STRUCTURE",
    "площадка": "STRUCTURE", "палуба": "STRUCTURE", "борт": "STRUCTURE",
    "реактор": "DEVICE", "двигатель": "DEVICE", "антенна": "DEVICE",
    "панель": "DEVICE", "кристалл": "DEVICE",
    "атмосфера": "NATURAL", "поверхность": "NATURAL", "поток": "NATURAL",
    "луч": "NATURAL", "импульс": "NATURAL", "сигнал": "NATURAL", "звук": "NATURAL",
}

VERB_CLASS_COMPAT = {
    "взлететь": {"STRUCTURE", "PLANET", "VEHICLE"},
    "скользить": {"COSMIC", "STRUCTURE", "PLANET", "NATURAL"},
    "вспыхнуть": {"DEVICE", "COSMIC", "NATURAL"},
    "исчезнуть": {"COSMIC", "NATURAL", "STRUCTURE", "VEHICLE"},
    "приблизиться": {"COSMIC", "PLANET", "STRUCTURE", "VEHICLE", "NATURAL"},
    "подняться": {"STRUCTURE", "PLANET", "COSMIC"},
    "спуститься": {"PLANET", "STRUCTURE", "COSMIC", "VEHICLE"},
    "пролететь": {"COSMIC", "PLANET", "STRUCTURE", "VEHICLE"},
    "мелькнуть": {"COSMIC", "NATURAL", "DEVICE", "VEHICLE"},
    "загудеть": {"DEVICE", "STRUCTURE", "COSMIC"},
    "скрыться": {"COSMIC", "NATURAL", "STRUCTURE", "VEHICLE"},
    "появиться": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "VEHICLE"},
    "шагнуть": {"PLANET", "STRUCTURE", "COSMIC"},
    "промчаться": {"COSMIC", "PLANET", "STRUCTURE", "VEHICLE"},
    "пронестись": {"COSMIC", "PLANET", "STRUCTURE", "VEHICLE"},
    "замереть": {"COSMIC", "NATURAL", "STRUCTURE", "DEVICE"},
    "приземлиться": {"PLANET", "STRUCTURE"},
    "стартовать": {"PLANET", "STRUCTURE", "COSMIC", "VEHICLE"},
    "уклониться": {"COSMIC", "NATURAL", "DEVICE", "VEHICLE"},
    "развернуться": {"COSMIC", "PLANET", "STRUCTURE", "VEHICLE"},
    "выровняться": {"COSMIC", "PLANET"},
    "остановиться": {"PLANET", "STRUCTURE", "COSMIC", "NATURAL"},
    "пристыковаться": {"STRUCTURE", "VEHICLE", "COSMIC"},
    "заметить": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "исследовать": {"PLANET", "COSMIC", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "осветить": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "запустить": {"DEVICE", "VEHICLE"},
    "наблюдать": {"PLANET", "COSMIC", "NATURAL", "DEVICE", "VEHICLE"},
    "увидеть": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "открыть": {"STRUCTURE", "DEVICE", "COSMIC", "PLANET"},
    "обнаружить": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "отправить": {"VEHICLE", "STRUCTURE", "DEVICE"},
    "преодолеть": {"COSMIC", "PLANET", "NATURAL", "STRUCTURE"},
    "изучить": {"PLANET", "COSMIC", "STRUCTURE", "NATURAL", "DEVICE", "VEHICLE"},
    "защитить": {"STRUCTURE", "PLANET", "VEHICLE", "COSMIC"},
    "ускорить": {"VEHICLE", "COSMIC"},
    "достичь": {"PLANET", "COSMIC", "STRUCTURE", "NATURAL"},
    "покинуть": {"PLANET", "STRUCTURE", "COSMIC", "VEHICLE"},
    "встретить": {"PLANET", "STRUCTURE", "VEHICLE", "NATURAL"},
    "разгадать": {"DEVICE", "STRUCTURE", "COSMIC", "NATURAL"},
    "активировать": {"DEVICE", "STRUCTURE"},
    "обогнуть": {"PLANET", "COSMIC", "STRUCTURE"},
    "перехватить": {"VEHICLE", "DEVICE", "NATURAL", "COSMIC"},
    "просканировать": {"PLANET", "COSMIC", "STRUCTURE", "DEVICE", "VEHICLE"},
    "зафиксировать": {"COSMIC", "PLANET", "STRUCTURE", "NATURAL", "DEVICE"},
    "рассчитать": {"COSMIC", "NATURAL", "STRUCTURE"},
    "развернуть": {"VEHICLE", "DEVICE", "STRUCTURE"},
    "вычислить": {"COSMIC", "STRUCTURE"},
    "расшифровать": {"DEVICE", "COSMIC", "NATURAL"},
    "отразить": {"NATURAL"},
    "поглотить": {"COSMIC", "NATURAL", "DEVICE"},
    "пронзить": {"NATURAL", "DEVICE", "COSMIC"},
    "охватить": {"COSMIC", "NATURAL", "PLANET"},
    "освоить": {"PLANET", "COSMIC", "STRUCTURE"},
    "вызвать": {"DEVICE", "STRUCTURE", "NATURAL"},
    "направить": {"DEVICE", "VEHICLE", "STRUCTURE", "NATURAL"},
    "подготовить": {"STRUCTURE", "VEHICLE"},
    "сформировать": {"COSMIC", "NATURAL", "STRUCTURE"},
    "принять": {"STRUCTURE", "VEHICLE", "COSMIC"},
}

ABSTRACT_ENDINGS = (
    "ость", "есть", "ение", "ание", "ие", "тье", "ика", "изм", "ция", "сия",
    "ство", "логия", "графия", "ота", "ина", "ба", "нь", "щь"
)
ABSTRACT_NOUNS = {
    "вид", "часть", "мера", "роль", "форма", "тип", "ряд", "процент", "единица",
    "класс", "уровень", "счёт", "счет", "мощь", "наука", "среда", "масса", "тишина",
    "темнота", "пустота", "время", "место", "дело", "способ", "метод", "процесс", "система"
}
NON_SCENE_NOUNS = {
    "разработка", "обработка", "передача", "тяга", "скорость", "энергия", "частота",
    "температура", "плотность", "мощность", "сила", "связь", "область", "поверхность",
    "жизнь", "память", "информация", "программа", "сеть", "механика", "химия", "физика",
    "биология", "математика", "геометрия", "логарифм", "матрица", "вектор",
    "вероятность", "алгоритм", "текст", "код", "данные", "файл", "база", "интернет",
    "сайт", "игра", "приложение", "устройство", "суперпозиция", "запутанность"
}

VERB_CASE_GOVERNMENT = {
    "достичь": "gent",
    "достигнуть": "gent",
}

DEFAULT_PREP_MODES = ["в", "в_напр", "на", "на_напр", "к", "по", "над", "сквозь", "за", "с", "из", "мимо"]

VERB_PREP_MODES = {
    "взлететь": ["над", "к", "сквозь", "среди"],
    "скользить": ["по", "над", "в", "сквозь"],
    "вспыхнуть": ["в", "на", "над", "среди"],
    "исчезнуть": ["в", "за", "среди"],
    "приблизиться": ["к", "среди"],
    "подняться": ["к", "над", "сквозь", "в_напр", "среди"],
    "спуститься": ["к", "на_напр", "в_напр", "с", "из", "среди"],
    "пролететь": ["над", "сквозь", "по", "мимо", "к"],
    "мелькнуть": ["в", "среди", "над", "за"],
    "загудеть": ["в", "над", "среди"],
    "скрыться": ["за", "в", "среди"],
    "появиться": ["в", "на", "над", "из", "среди"],
    "шагнуть": ["к", "по", "в_напр", "сквозь"],
    "промчаться": ["по", "над", "сквозь", "мимо", "к"],
    "пронестись": ["по", "над", "сквозь", "мимо", "к"],
    "замереть": ["на", "в", "среди", "над"],
    "приземлиться": ["на_напр", "к", "среди"],
    "стартовать": ["с", "из", "к", "над", "сквозь"],
    "уклониться": ["мимо", "за", "сквозь", "среди"],
    "развернуться": ["к", "над", "в", "среди"],
    "выровняться": ["над", "по", "в"],
    "остановиться": ["на", "в", "среди", "к", "над"],
    "пристыковаться": ["к", "на", "в", "среди"],
}

SURFACE_MODE_NOUNS = {
    "планета", "земля", "поверхность", "орбита", "площадка", "палуба", "борт",
    "станция", "база", "завод", "корабль", "модуль", "спутник", "астероид",
    "комета", "маяк", "купол", "шлюз"
}
NA_LOCATION_NOUNS = {
    "завод", "станция", "база", "орбита", "планета", "поверхность", "корабль",
    "борт", "палуба", "площадка", "полигон", "маяк"
}

NOUN_ALLOWED_PREPS = {
    "орбита": {"на", "на_напр", "по", "с", "к", "над"},
    "атмосфера": {"в", "в_напр", "над", "сквозь", "из"},
    "планета": {"на", "на_напр", "к", "над", "с", "среди", "мимо"},
    "спутник": {"на", "на_напр", "к", "над", "по", "среди", "с", "мимо"},
    "звезда": {"к", "над", "среди", "мимо", "с"},
    "корабль": {"в", "в_напр", "на", "на_напр", "к", "над", "среди", "с", "из", "мимо", "сквозь"},
    "горизонт": {"за", "над", "к", "на", "мимо", "сквозь"},
    "звук": {"среди", "сквозь", "в"},
    "земля": {"на", "на_напр", "к", "над", "с", "в", "в_напр", "среди", "мимо", "сквозь"},
    "ракета": {"на", "на_напр", "к", "над", "в", "в_напр", "среди", "мимо", "сквозь"},
    "космос": {"в", "в_напр", "сквозь", "из", "над"},
    "завод": {"на", "на_напр", "к", "над", "с", "из", "мимо", "среди"},
    "станция": {"на", "на_напр", "к", "над", "с", "из", "мимо", "в", "в_напр", "среди"},
    "база": {"на", "на_напр", "к", "над", "с", "из", "мимо", "в", "в_напр", "среди"},
    "модуль": {"в", "в_напр", "на", "на_напр", "к", "над", "с", "из", "мимо", "среди"},
    "шлюз": {"в", "в_напр", "на", "на_напр", "к", "над", "с", "из", "мимо", "сквозь"},
    "купол": {"в", "в_напр", "на", "на_напр", "к", "над", "с", "из", "мимо", "среди"},
    "астероид": {"на", "на_напр", "к", "над", "с", "мимо", "среди", "сквозь"},
    "комета": {"на", "на_напр", "к", "над", "с", "мимо", "среди"},
    "туманность": {"в", "в_напр", "сквозь", "над", "из", "среди"},
    "галактика": {"в", "в_напр", "сквозь", "над", "из", "среди"},
    "маяк": {"на", "на_напр", "к", "над", "с", "мимо", "среди"},
    "сигнал": {"к", "над", "с", "мимо", "среди", "сквозь"},
    "реактор": {"в", "в_напр", "на", "на_напр", "к", "над", "с", "из", "мимо", "среди"},
    "двигатель": {"в", "в_напр", "на", "на_напр", "к", "над", "с", "из", "мимо", "среди"},
    "антенна": {"на", "на_напр", "к", "над", "с", "мимо", "среди"},
    "панель": {"на", "на_напр", "к", "над", "с", "мимо", "среди"},
    "кристалл": {"в", "в_напр", "к", "над", "с", "мимо", "среди"},
    "сектор": {"в", "в_напр", "сквозь", "над", "из", "среди"},
    "маршрут": {"по", "на", "на_напр", "к", "над", "с", "среди"},
    "поток": {"в", "в_напр", "сквозь", "над", "среди", "по"},
    "луч": {"в", "в_напр", "сквозь", "над", "среди", "по"},
    "импульс": {"в", "в_напр", "сквозь", "над", "среди", "по"},
    "зонд": {"на", "на_напр", "к", "над", "с", "мимо", "среди"},
    "поверхность": {"на", "на_напр", "к", "над", "с", "среди"},
    "борт": {"на", "на_напр", "к", "над", "с", "среди"},
    "палуба": {"на", "на_напр", "к", "над", "с", "среди"},
    "площадка": {"на", "на_напр", "к", "над", "с", "среди"},
}

DEFAULT_SCENE_POOL = [
    "орбита", "планета", "спутник", "звезда", "корабль", "горизонт",
    "атмосфера", "станция", "астероид", "комета", "туманность", "галактика",
    "маяк", "сигнал", "модуль", "шлюз", "купол", "реактор", "двигатель",
    "антенна", "панель", "кристалл", "сектор", "маршрут", "поток", "луч",
    "импульс", "зонд", "космос", "завод",
    "звездолёт", "ракета", "земля", "луна",
]

PREDICATE_STARTERS = {
    "имеет", "содержит", "включает", "служит", "используется", "применяется",
    "подходит", "объединяет", "хранится", "записывается", "размещается",
    "обрабатывается", "распознаётся", "определяется", "рассматривается",
    "выполняет", "управляет", "измеряется", "зависит", "обеспечивает",
    "позволяет", "относится", "представляет", "состоит", "находится",
    "работает", "использует", "оперирует", "хранят", "предоставляют",
    "переводит", "берёт", "моделирует", "имитирует", "отслеживает",
    "отвечает", "смешивает", "создаёт", "защищает", "удерживает",
    "вызывает", "образуются", "называют", "поглощает", "выделяет",
    "преобразует", "характеризуется", "достигает", "покрывает", "окружает",
    "сгорает", "населяется", "превышает", "составляет", "разделяет",
    "восходит", "лежат", "строится", "основывается", "предназначается",
    "располагается", "покрывается", "наполняется", "объединяется",
    "пишется", "выстраивается", "обусловливается", "заряжается",
    "удерживается", "воспринимается", "сохраняется", "представляет"
}

def is_physical_scene_noun(lemma):
    if len(lemma) <= 3 or lemma in ABSTRACT_NOUNS or lemma in NON_SCENE_NOUNS or lemma in STOP_WORDS:
        return False
    if lemma.endswith(ABSTRACT_ENDINGS):
        return False
    pw = parse_word(lemma)
    if pw.tag.POS != "NOUN" or pw.normal_form != lemma:
        return False
    if {"Name", "Surn", "Patr", "Geox", "Orgn", "Trad", "Abbr"} & set(pw.tag.grammemes):
        return False
    return True

def clean_words(text):
    return [t for t in re.findall(r'\.?[а-яёa-z0-9#+]+(?:[-.][а-яёa-z0-9#+]+)*', text.lower()) if t not in {".", "-"}]

def split_sentences(text):
    return [p.strip() for p in re.split(r'[!?]+(?:\s+|$)|\.(?=\s+[А-ЯЁA-Z0-9«"]|\s*$)', text) if p.strip()]

def first_person_rewrite(line):
    res = line
    verbs_to_fix = {}
    for m in re.finditer(r'\bты\s+(?:не\s+)?([а-яё]+)', res, flags=re.I):
        w = m.group(1)
        p = parse_word(w.lower())
        if p.tag.POS == "VERB" and "2per" in p.tag:
            inf = p.inflect({"1per", "sing"}) or p.inflect({"1per"})
            if inf:
                verbs_to_fix[w] = inf.word
    for orig, repl in verbs_to_fix.items():
        res = re.sub(
            r'\b' + re.escape(orig) + r'\b',
            lambda m, r=repl: r[0].upper() + r[1:] if m.group(0)[0].isupper() else r,
            res
        )
    pronoun_map = [
        (r'\bты\b', 'я'), (r'\bтебя\b', 'меня'), (r'\bтебе\b', 'мне'),
        (r'\bтобой\b', 'мной'), (r'\bтвой\b', 'мой'), (r'\bтвоя\b', 'моя'),
        (r'\bтвоё\b', 'моё'), (r'\bтвое\b', 'моё'), (r'\bтвои\b', 'мои'),
    ]
    for pat, repl in pronoun_map:
        res = re.sub(pat, lambda m, r=repl: r[0].upper() + r[1:] if m.group(0)[0].isupper() else r, res, flags=re.I)
    return res

RELATIVE_PREFIX_RE = re.compile(
    r'^(?:котор(?:ый|ая|ое|ые|ого|ой|ых|ому|ым|ыми|ую|ее|его|ом|ою)|где|при этом|а также)\s+',
    flags=re.IGNORECASE
)

def strip_relative_prefix(s):
    return RELATIVE_PREFIX_RE.sub('', s.strip()).strip()

def split_top_level_commas(s):
    parts, buf, depth = [], [], 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return [p for p in parts if p]

def split_and_predicates(segment):
    res = []
    start = 0
    for m in re.finditer(r'\s+и\s+', segment, flags=re.IGNORECASE):
        after = segment[m.end():]
        toks = after.split()
        should_split = False
        for tw in toks[:3]:
            raw = re.sub(r'[^а-яёa-z-]', '', tw.lower()).replace("ё", "е")
            if not raw:
                continue
            p = parse_word(raw)
            pos = p.tag.POS
            if pos in ("ADVB", "CONJ", "PRCL", "PREP"):
                continue
            if pos in ("VERB", "INFN", "PRTF", "PRTS"):
                should_split = True
            break
        if should_split:
            res.append(segment[start:m.start()].strip())
            start = m.end()
    res.append(segment[start:].strip())
    return [r for r in res if r]

def has_predicate(text):
    t = strip_relative_prefix(text)
    for w in clean_words(t):
        pos = parse_word(w).tag.POS
        if pos in ("VERB", "INFN", "PRTF", "PRTS"):
            return True
    return False

def starts_with_predicate(text):
    ws = clean_words(text)
    for w in ws[:3]:
        p = parse_word(w)
        pos = p.tag.POS
        if pos in ("ADVB", "CONJ", "PRCL", "PREP"):
            continue
        return (pos in ("VERB", "INFN", "PRTF", "PRTS")) or (w in PREDICATE_STARTERS)
    return False

def _adj_for_case(adj_lemma, case, gender="masc", animacy="inan", plural=False):
    ap = parse_word(adj_lemma)
    if plural:
        inf = ap.inflect({"plur", case})
        return inf.word if inf else ""
    gram = {"sing", case, gender}
    if case == "accs" and gender == "masc" and animacy:
        inf = ap.inflect(gram | {animacy})
        if inf:
            return inf.word
    inf = ap.inflect(gram)
    if inf:
        return inf.word
    inf = ap.inflect({"sing", case})
    return inf.word if inf else ""

def inflect_past_verb(v_lem, gender="masc"):
    vp = parse_word(v_lem)
    inf = vp.inflect({"past", gender}) or vp.inflect({"past", "masc"})
    return inf.word if inf else v_lem

def make_dynamic_prep(noun_lemma, mode=None, adj_lemma=None):
    p = parse_word(noun_lemma)
    if mode is None:
        allowed = [m for m in DEFAULT_PREP_MODES if m in NOUN_ALLOWED_PREPS.get(noun_lemma, DEFAULT_PREP_MODES)]
        mode = random.choice(allowed or ["к"])
    if mode in ("в", "в_напр") and noun_lemma in NA_LOCATION_NOUNS:
        mode = "на" if mode == "в" else "на_напр"
    case_map = {
        "в": ("в", "loct", False), "в_напр": ("в", "accs", False),
        "на": ("на", "loct", False), "на_напр": ("на", "accs", False),
        "к": ("к", "datv", False), "по": ("по", "datv", False),
        "сквозь": ("сквозь", "accs", False), "над": ("над", "ablt", False),
        "за": ("за", "ablt", False), "с": ("с", "gent", False),
        "из": ("из", "gent", False), "мимо": ("мимо", "gent", False),
        "среди": ("среди", "gent", True),
    }
    if mode not in case_map:
        mode = "к"
    prep, case, use_plur = case_map[mode]
    if mode == "среди" and noun_lemma in ("космос", "вакуум", "орбита", "горизонт", "атмосфера"):
        fallback = [m for m in NOUN_ALLOWED_PREPS.get(noun_lemma, DEFAULT_PREP_MODES) if m != "среди"]
        mode = random.choice(fallback or ["к"])
        prep, case, use_plur = case_map[mode]
    if use_plur:
        noun_inf = p.inflect({"gent", "plur"})
        if not noun_inf:
            use_plur = False
            noun_inf = p.inflect({"gent", "sing"})
    else:
        noun_inf = p.inflect({"sing", case})
    if not noun_inf:
        return ""
    word = noun_inf.word
    adj_word = ""
    if adj_lemma:
        adj_word = _adj_for_case(adj_lemma, case, gender=(p.tag.gender or "masc"),
                                 animacy=(p.tag.animacy or "inan"), plural=use_plur)
    if prep == "в" and word.startswith(("вс", "вт", "вл", "вр", "мн", "фл")):
        prep = "во"
    elif prep == "с" and word.startswith(("с", "з", "ш", "ж")) and len(word) > 1 and word[1] not in "аеёиоуыэюя":
        prep = "со"
    parts = [prep]
    if adj_word:
        parts.append(adj_word)
    parts.append(word)
    return " ".join(parts)

def participle_to_verb(phrase, number="sing"):
    words = phrase.split()
    if not words:
        return phrase
    for i, w in enumerate(words[:3]):
        raw = re.sub(r'[^а-яёa-z-]', '', w.lower()).replace("ё", "е")
        if not raw:
            continue
        cands = get_morph().parse(raw)
        if not cands:
            continue
        p = None
        for pp in cands:
            if pp.tag.POS in ("VERB", "INFN", "PRTF", "PRTS"):
                p = pp
                break
        if p is None:
            p = cands[0]
        if p.tag.POS == "VERB":
            return phrase
        if p.tag.POS == "INFN":
            num_tag = "plur" if (("plur" in p.tag) or number == "plur") else "sing"
            inf = p.inflect({"pres", "3per", num_tag}) or p.inflect({"futr", "3per", num_tag})
            if inf:
                words[i] = inf.word
                return " ".join(words)
            continue
        if p.tag.POS in ("PRTF", "PRTS"):
            norm_e = p.normal_form.replace("ё", "е")
            voice = "pssv" if "pssv" in p.tag else "actv"
            plur = ("plur" in p.tag) or (number == "plur")
            idx_voice = 1 if plur else 0
            entry = SAFE_PARTICIPLE_MAP.get(norm_e)
            if entry:
                forms = entry.get(voice) or entry.get("pssv") or entry.get("actv")
                if forms:
                    words[i] = forms[idx_voice]
                    return " ".join(words)
            num_tag = "plur" if plur else "sing"
            for cand in cands:
                if cand.tag.POS == "INFN":
                    inf = cand.inflect({"pres", "3per", num_tag}) or cand.inflect({"futr", "3per", num_tag})
                    if inf:
                        w_res = inf.word
                        if voice == "pssv" and not w_res.endswith(("ся", "сь")):
                            w_res += "ся"
                        words[i] = w_res
                        return " ".join(words)
            return phrase
        if p.tag.POS not in ("ADVB", "CONJ", "PRCL", "PREP"):
            return phrase
    return phrase

def extract_clauses_from_text(text):
    clauses = []

    def add_clause(ctype, subject, txt):
        txt = txt.strip().strip(",").strip()
        if not txt:
            return
        if len(txt.split()) < 2:
            return
        if ctype != "core" and not has_predicate(txt):
            return
        clauses.append({
            "type": ctype, "subject": subject, "text": txt,
            "lemmas": [get_lemma(w) for w in clean_words(txt) if w not in STOP_WORDS]
        })

    for sent in split_sentences(text):
        sent = sent.strip().rstrip(".")
        if not sent:
            continue
        m_def = re.match(r'^([^—-]+?)\s*[—-]\s*это\s+(.+)$', sent)
        if m_def:
            subj = m_def.group(1).strip()
            body = m_def.group(2).strip()
            subj_words = clean_words(subj)
            s_num = "plur" if (subj_words and "plur" in parse_word(subj_words[-1]).tag) else "sing"
            segments = split_top_level_commas(body) or [body]
            core_text = segments[0].strip()
            add_clause("core", subj, core_text)
            for seg in segments[1:]:
                for ch in split_and_predicates(seg):
                    ch = strip_relative_prefix(ch)
                    if len(ch.split()) < 2:
                        continue
                    transformed = participle_to_verb(ch, number=s_num)
                    transformed = strip_relative_prefix(transformed)
                    add_clause("action", subj, transformed)
            continue
        clean_s = re.sub(r'^(?:проще говоря|иными словами|по сути|например),?\s*', '', sent, flags=re.IGNORECASE)
        m_has = re.search(r',\s*у\s+котор(?:ого|ой|ых)\s+есть\s+(.+)$', clean_s, flags=re.IGNORECASE)
        if m_has:
            props = m_has.group(1).strip()
            clean_s = clean_s[:m_has.start()].strip()
            add_clause("action", "", f"имеет {props}")
        m_list = re.search(r'\b(для|из|включая|содержит)\s+([а-яёa-z0-9\s,-]+(?:,\s*[а-яёa-z0-9\s-]+){2,})$', clean_s, flags=re.IGNORECASE)
        if m_list:
            head_part = clean_s[:m_list.start()].strip().rstrip(",")
            prep_word = m_list.group(1).lower()
            items_raw = re.split(r',\s*|\s+или\s+|\s+и\s+', m_list.group(2))
            items = [it.strip() for it in items_raw if it.strip()]
            if len(head_part.split()) >= 2 and head_part.lower() != "это «контейнер»":
                add_clause("detail", "", head_part)
            if len(items) >= 3:
                mid = len(items) // 2
                part1 = ", ".join(items[:mid])
                tail_items = items[mid:]
                part2 = (", ".join(tail_items[:-1]) + " или " + tail_items[-1]) if len(tail_items) > 1 else tail_items[0]
                if prep_word == "для":
                    add_clause("action", "", f"служит для {part1}")
                    add_clause("action", "", f"используется для {part2}")
                else:
                    add_clause("action", "", f"объединяет {part1}")
                    add_clause("action", "", f"включает {part2}")
            continue
        parts = re.split(r';\s*|,\s*(?:где|который|которая|а также|при этом|поэтому)\b', clean_s, flags=re.IGNORECASE)
        for p in parts:
            p = strip_relative_prefix(p.strip().rstrip(","))
            if len(p.split()) >= 2:
                transformed = participle_to_verb(p)
                add_clause("detail", "", transformed)
    return clauses

# ==========================================
# 3. СИНТЕЗАТОР И ИСТОРИИ
# ==========================================
class ClauseSemanticSynthesizer:
    def __init__(self):
        self.embed_dim = 48
        self.vocab = []
        self.word2idx = {}
        self.clauses = []
        self.recent_fragments = set()
        self.trained = False
        self.last_brain_issue = ""
        self._tavt_nouns = set()

    def validate_brain(self):
        if not self.clauses:
            return False, "список смысловых клауз пуст"
        bad_markers = ("тьит", "тьсяит", "сохранится ")
        for c in self.clauses:
            t = c.get("text", "")
            for m in bad_markers:
                if m in t:
                    return False, f"артефакт старой конвертации «{m}» в «{t[:70]}»"
        return True, ""

    def train(self, texts, epochs=22, lr=0.06):
        self.clauses = []
        lemmas_set = set()
        sentences_lemmas = []
        for t in texts:
            extracted = extract_clauses_from_text(t)
            self.clauses.extend(extracted)
            for sent in split_sentences(t):
                lems = [get_lemma(w) for w in clean_words(sent) if len(w) >= 3 and w not in STOP_WORDS and w not in PRONOUNS]
                if len(lems) >= 3:
                    sentences_lemmas.append(lems)
                    lemmas_set.update(lems)
        self.vocab = sorted(list(lemmas_set))
        self.word2idx = {w: i for i, w in enumerate(self.vocab)}
        V = len(self.vocab)
        if V < 10 or not sentences_lemmas:
            self.trained = False
            return
        np.random.seed(42)
        self.E = np.random.randn(V, self.embed_dim) * 0.08
        self.W = np.random.randn(self.embed_dim, V) * 0.08
        pairs = []
        for lems in sentences_lemmas:
            ids = [self.word2idx[w] for w in lems if w in self.word2idx]
            for i in range(len(ids)):
                for j in range(max(0, i - 4), min(len(ids), i + 5)):
                    if i != j:
                        pairs.append((ids[i], ids[j]))
        pairs_arr = np.array(pairs, dtype=np.int32)
        N = len(pairs_arr)
        batch_size = 256
        for _ in range(epochs):
            perm = np.random.permutation(N)
            shuf = pairs_arr[perm]
            for start in range(0, N, batch_size):
                batch = shuf[start:start + batch_size]
                m = len(batch)
                h = self.E[batch[:, 0]]
                logits = np.clip(np.dot(h, self.W), -20.0, 20.0)
                exp_l = np.exp(logits - np.max(logits, axis=1, keepdims=True))
                probs = exp_l / np.sum(exp_l, axis=1, keepdims=True)
                dlogits = probs
                dlogits[np.arange(m), batch[:, 1]] -= 1.0
                dlogits /= m
                dW = np.clip(np.dot(h.T, dlogits), -1.0, 1.0)
                dh = np.clip(np.dot(dlogits, self.W.T), -1.0, 1.0)
                self.W -= lr * dW
                np.add.at(self.E, batch[:, 0], -lr * dh)
        norms = np.linalg.norm(self.E, axis=1, keepdims=True) + 1e-8
        self.E_norm = self.E / norms
        self.trained = True
        np.savez(
            brain_file, E_norm=self.E_norm,
            vocab=np.array(self.vocab, dtype=object),
            clauses=json.dumps(self.clauses, ensure_ascii=False),
            brain_version=np.array(BRAIN_VERSION)
        )

    def load(self):
        self.last_brain_issue = ""
        if not os.path.exists(brain_file):
            self.last_brain_issue = "файл мозга ещё не создан"
            return False
        try:
            d = np.load(brain_file, allow_pickle=True)
            ver = int(d["brain_version"]) if "brain_version" in d.files else 0
            if ver != BRAIN_VERSION:
                self.last_brain_issue = f"версия мозга устарела (файл {ver}, ожидается {BRAIN_VERSION})"
                return False
            self.E_norm = d["E_norm"]
            self.vocab = list(d["vocab"])
            self.word2idx = {w: i for i, w in enumerate(self.vocab)}
            self.clauses = json.loads(str(d["clauses"]))
        except Exception as e:
            self.last_brain_issue = f"ошибка чтения файла мозга: {e}"
            return False
        ok, reason = self.validate_brain()
        if not ok:
            self.last_brain_issue = f"переобучение: {reason}"
            return False
        self.trained = True
        return True

    def vectorize_lemmas(self, lemmas):
        vec = np.zeros(self.embed_dim)
        if not self.trained:
            return vec
        for l in lemmas:
            idx = self.word2idx.get(l, -1)
            if idx >= 0:
                vec += self.E_norm[idx]
        norm = np.linalg.norm(vec)
        return (vec / norm) if norm > 0 else vec

    def score_clauses(self, query_lemmas, candidate_texts):
        q_set = set(query_lemmas)
        q_vec = self.vectorize_lemmas(query_lemmas)
        pool = []
        for t in candidate_texts:
            pool.extend(extract_clauses_from_text(t))
        scored = []
        for cl in pool:
            c_lems = cl["lemmas"]
            if not c_lems:
                continue
            c_set = set(c_lems)
            overlap = len(q_set & c_set) / max(len(q_set), 1)
            c_vec = self.vectorize_lemmas(c_lems)
            sem_sim = float(np.dot(q_vec, c_vec)) if (np.linalg.norm(q_vec) > 0 and np.linalg.norm(c_vec) > 0) else 0.0
            score = 0.65 * overlap + 0.35 * max(0.0, sem_sim)
            if cl["type"] == "core" and overlap > 0.25:
                score += 0.35
            scored.append((score, cl))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored

    def is_redundant(self, new_lemmas, used_lemmas_list, threshold=0.55):
        s_new = set(new_lemmas)
        if not s_new:
            return True
        for s_old in used_lemmas_list:
            inter = len(s_new & s_old) / max(min(len(s_new), len(s_old)), 1)
            if inter > threshold:
                return True
        return False

    def paraphrase_fragment(self, text, force_alt=False):
        swaps = [
            (r'^служит для\b', ["предназначен для", "подходит для", "используется для", "применяется для"]),
            (r'^используется для\b', ["служит для", "применяется для", "подходит для", "рассчитан на"]),
            (r'^имеет\b', ["имеет", "содержит", "включает", "обладает"]),
            (r'^сохраняется\b', ["хранится", "записывается", "размещается", "остаётся"]),
            (r'^воспринимается\b', ["воспринимается", "рассматривается", "распознаётся", "трактуется"])
        ]
        res = text
        for pat, variants in swaps:
            if re.search(pat, res, flags=re.IGNORECASE):
                rep = random.choice(variants[1:]) if (force_alt and len(variants) > 1) else random.choice(variants)
                res = re.sub(pat, rep, res, count=1, flags=re.IGNORECASE)
                break
        return res

    def recombine_fact_response(self, query_lemmas, relevant_texts, expand_mode=False, unseen_only=False, allow_repeat_paraphrase=False):
        scored = self.score_clauses(query_lemmas, relevant_texts)
        if not scored:
            return ""
        pool_limit = 24 if expand_mode else 16
        pool = [c for _, c in scored[:pool_limit]]
        if unseen_only:
            unseen = [c for c in pool if c["text"] not in self.recent_fragments]
            if unseen:
                combined = unseen
            elif allow_repeat_paraphrase:
                combined = list(pool)
                random.shuffle(combined)
            else:
                return ""
        else:
            fresh = [c for c in pool if c["text"] not in self.recent_fragments]
            old = [c for c in pool if c["text"] in self.recent_fragments]
            combined = fresh + old
        core_blocks = [c for c in combined if c["type"] == "core"]
        action_blocks = [c for c in combined if c["type"] != "core" and has_predicate(c["text"])]
        chosen = []
        used_lemmas = []
        if core_blocks:
            chosen.append(core_blocks[0])
            used_lemmas.append(set(core_blocks[0]["lemmas"]))
        target_len = random.randint(3, 5) if expand_mode else random.randint(2, 4)
        red_threshold = 0.78 if expand_mode else 0.55
        for cl in action_blocks:
            if len(chosen) >= target_len:
                break
            if cl in chosen:
                continue
            if not self.is_redundant(cl["lemmas"], used_lemmas, threshold=red_threshold):
                chosen.append(cl)
                used_lemmas.append(set(cl["lemmas"]))
        if not chosen:
            if action_blocks:
                chosen.append(action_blocks[0])
            else:
                return ""
        for c in chosen:
            self.recent_fragments.add(c["text"])
        fallback_subj = None
        for l in query_lemmas:
            if parse_word(l).tag.POS == "NOUN":
                fallback_subj = l.capitalize()
                break
        if not fallback_subj and query_lemmas:
            fallback_subj = query_lemmas[-1].capitalize()
        subj_name = next((c["subject"] for c in chosen if c.get("subject")), None) or fallback_subj or "Объект"
        subj_words = clean_words(subj_name)
        main_noun_w = subj_words[-1] if subj_words else subj_name.lower()
        p_subj = parse_word(main_noun_w)
        is_plur = "plur" in p_subj.tag
        pronoun = "они" if is_plur else ("она" if p_subj.tag.gender == "femn" else ("оно" if p_subj.tag.gender == "neut" else "он"))
        force_alt = bool(allow_repeat_paraphrase)
        sentences = []
        for i, cl in enumerate(chosen):
            cl_subj = cl.get("subject") or subj_name
            raw_txt = cl["text"].strip()
            txt = self.paraphrase_fragment(raw_txt, force_alt=force_alt) if cl["type"] != "core" else raw_txt
            is_verb_start = starts_with_predicate(txt)
            if cl["type"] == "core":
                s = f"{cl_subj} — это {txt}." if i == 0 else f"{cl_subj} — {txt}."
            elif is_verb_start:
                lead = cl_subj if (i == 0 or random.random() < 0.45) else pronoun.capitalize()
                s = f"{lead} {txt}."
            else:
                s = f"{txt[0].upper() + txt[1:]}."
            sentences.append((s, cl["type"]))
        merged = []
        idx = 0
        joiners = [" и ", ", а также ", ", при этом ", ", кроме того "]
        while idx < len(sentences):
            curr_s, curr_t = sentences[idx]
            if idx + 1 < len(sentences):
                next_s, next_t = sentences[idx + 1]
                nxt_low = next_s[0].lower() + next_s[1:]
                lead_prefix = None
                for prefix_w in (subj_name.lower() + " ", pronoun + " "):
                    if nxt_low.startswith(prefix_w):
                        lead_prefix = prefix_w
                        break
                if curr_t != "core" and next_t != "core" and lead_prefix and random.random() < 0.45:
                    nxt_low = nxt_low[len(lead_prefix):]
                    merged.append(f"{curr_s.rstrip('.')}{random.choice(joiners)}{nxt_low}")
                    idx += 2
                    continue
            merged.append(curr_s)
            idx += 1
        return first_person_rewrite(" ".join(merged))

    def _pick_semantic_word(self, candidates, context_vec, used_set, temp=0.65):
        avail = [w for w in candidates if w not in used_set] or candidates
        if not avail:
            return ""
        if not self.trained or np.linalg.norm(context_vec) == 0:
            chosen = random.choice(avail)
            used_set.add(chosen)
            return chosen
        scores = []
        for w in avail:
            idx = self.word2idx.get(w, -1)
            sim = float(np.dot(self.E_norm[idx], context_vec)) if idx >= 0 else 0.0
            scores.append(sim)
        arr = np.array(scores) / max(temp, 0.2)
        exp_s = np.exp(arr - np.max(arr))
        probs = exp_s / np.sum(exp_s)
        chosen = str(np.random.choice(avail, p=probs))
        used_set.add(chosen)
        return chosen

    # --- Тавтология: adj vs уже использованные существительные ---
    def _common_prefix_len(self, a, b):
        a = a.replace("ё", "е")
        b = b.replace("ё", "е")
        n = min(len(a), len(b))
        for i in range(n):
            if a[i] != b[i]:
                return i
        return n

    def _adj_conflicts_nouns(self, adj, nouns):
        if not nouns:
            return False
        for n in nouns:
            if not n:
                continue
            min_len = min(len(adj), len(n))
            threshold = 3 if min_len <= 5 else 4
            if self._common_prefix_len(adj, n) >= threshold:
                return True
        return False

    def _filter_adj_tavt(self, adj_pool, used_nouns):
        if not used_nouns:
            return adj_pool
        filtered = [a for a in adj_pool if not self._adj_conflicts_nouns(a, used_nouns)]
        return filtered or adj_pool

    def _filter_by_class_compat(self, v_lem, nouns):
        compat = VERB_CLASS_COMPAT.get(v_lem)
        if not compat:
            return nouns
        filtered = [n for n in nouns if NOUN_CLASS.get(n) in compat]
        return filtered or nouns

    def _compatible_prep_modes(self, v_lem, noun_lem):
        v_modes = VERB_PREP_MODES.get(v_lem, DEFAULT_PREP_MODES)
        n_modes = NOUN_ALLOWED_PREPS.get(noun_lem, DEFAULT_PREP_MODES)
        common = []
        for m in v_modes:
            if m not in n_modes:
                continue
            if m in ("на", "на_напр") and noun_lem not in SURFACE_MODE_NOUNS:
                continue
            common.append(m)
        return common

    def _build_prep_phrase(self, v_lem, ctx_vec, obj_pool, used_a, used_o,
                           exclude_obj=None, used_classes=None):
        compat = VERB_CLASS_COMPAT.get(v_lem)
        candidates = []
        for n in obj_pool:
            if n == exclude_obj:
                continue
            if compat and NOUN_CLASS.get(n) not in compat:
                continue
            modes = self._compatible_prep_modes(v_lem, n)
            if modes:
                candidates.append((n, modes))
        if not candidates:
            for n in obj_pool:
                if n == exclude_obj:
                    continue
                modes = self._compatible_prep_modes(v_lem, n)
                if modes:
                    candidates.append((n, modes))
        if not candidates:
            for n in obj_pool:
                if n == exclude_obj:
                    continue
                modes = [m for m in NOUN_ALLOWED_PREPS.get(n, DEFAULT_PREP_MODES)
                         if m != "среди" or n not in ("космос", "вакуум", "орбита", "горизонт", "атмосфера")]
                if modes:
                    candidates.append((n, modes))
        if not candidates:
            n = obj_pool[0] if obj_pool else "орбита"
            if used_classes is not None:
                c = NOUN_CLASS.get(n)
                if c:
                    used_classes.add(c)
            return make_dynamic_prep(n, "к"), n, "к"
        if used_classes is not None and len(candidates) > 1:
            fresh = [(n, ms) for n, ms in candidates if NOUN_CLASS.get(n) not in used_classes]
            if fresh:
                candidates = fresh
        nouns_only = [n for n, _ in candidates]
        p_lem = self._pick_semantic_word(nouns_only, ctx_vec, used_o, temp=0.8)
        if used_classes is not None:
            c = NOUN_CLASS.get(p_lem)
            if c:
                used_classes.add(c)
        modes = next(ms for n, ms in candidates if n == p_lem)
        mode = random.choice(modes)
        adj_lem = None
        if random.random() < 0.62:
            p_anim = parse_word(p_lem).tag.animacy or "inan"
            adj_pool = story_adj_pool(p_anim, NOUN_CLASS.get(p_lem))
            adj_pool = self._filter_adj_tavt(adj_pool, used_o)
            adj_lem = self._pick_semantic_word(adj_pool, ctx_vec, used_a, temp=0.75)
        phrase = make_dynamic_prep(p_lem, mode, adj_lem)
        if not phrase:
            phrase = make_dynamic_prep(p_lem, modes[0], None)
        if not phrase:
            phrase = make_dynamic_prep(p_lem, "к", None)
        return phrase, p_lem, mode

    def _build_direct_object(self, v_lem, ctx_vec, obj_pool, used_a, used_o,
                             exclude_obj=None, used_classes=None):
        base = [n for n in obj_pool if n != exclude_obj] or obj_pool
        compat = VERB_CLASS_COMPAT.get(v_lem)
        pool = [n for n in base if NOUN_CLASS.get(n) in compat] if compat else base
        if not pool:
            pool = base
        if used_classes is not None and len(pool) > 1:
            fresh = [n for n in pool if NOUN_CLASS.get(n) not in used_classes]
            if fresh:
                pool = fresh
        o_lem = self._pick_semantic_word(pool, ctx_vec, used_o, temp=0.7)
        if not o_lem:
            return "", None, "accs"
        if used_classes is not None:
            c = NOUN_CLASS.get(o_lem)
            if c:
                used_classes.add(c)
        op = parse_word(o_lem)
        case = VERB_CASE_GOVERNMENT.get(v_lem, "accs")
        inf = op.inflect({"sing", case}) or op.inflect({"sing", "accs"})
        word = inf.word if inf else o_lem
        o_anim = op.tag.animacy or "inan"
        adj_word = ""
        if random.random() < 0.66:
            adj_pool = story_adj_pool(o_anim, NOUN_CLASS.get(o_lem))
            adj_pool = self._filter_adj_tavt(adj_pool, used_o)
            a = self._pick_semantic_word(adj_pool, ctx_vec, used_a, temp=0.75)
            if a:
                adj_word = _adj_for_case(a, case, gender=(op.tag.gender or "masc"),
                                         animacy=o_anim, plural=False)
        phrase = f"{adj_word} {word}".strip()
        return phrase, o_lem, case

    def _build_complement(self, v_lem, ctx_vec, obj_pool, used_a, used_o,
                          exclude_obj=None, force_prep_phrase=False, used_classes=None):
        is_intrans = v_lem in INTRANSITIVE_VERBS or v_lem.endswith(("ся", "сь"))
        if is_intrans:
            prep_phrase, last_obj, _ = self._build_prep_phrase(
                v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
            )
            return "", prep_phrase, last_obj
        obj_phrase, last_obj, _ = self._build_direct_object(
            v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
        )
        prep_phrase = ""
        # ФИКС 1: для переходных глаголов предлог добавляется только если глагол объявил валентность
        if v_lem in VERB_PREP_MODES and (force_prep_phrase or random.random() < 0.28):
            prep_phrase, _, _ = self._build_prep_phrase(
                v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj=last_obj, used_classes=used_classes
            )
        return obj_phrase, prep_phrase, last_obj

    def _build_main_clause(self, subj_word, subj_gender, is_pronoun, ctx_vec, obj_pool,
                           used_v, used_a, used_o, force_prep_front=False, force_adj_subj=False,
                           exclude_v=None, exclude_obj=None, used_classes=None):
        cand_v = [v for v in STORY_VERBS if v != exclude_v] or STORY_VERBS
        if force_prep_front:
            intrans_cand = [v for v in cand_v if v in INTRANSITIVE_VERBS or v.endswith(("ся", "сь"))]
            if intrans_cand:
                cand_v = intrans_cand
        v_lem = self._pick_semantic_word(cand_v, ctx_vec, used_v, temp=0.7)
        if not v_lem:
            v_lem = "исследовать"
        obj_phrase, prep_phrase, last_obj = self._build_complement(
            v_lem, ctx_vec, obj_pool, used_a, used_o,
            exclude_obj=exclude_obj, force_prep_phrase=force_prep_front,
            used_classes=used_classes
        )
        is_intrans = v_lem in INTRANSITIVE_VERBS or v_lem.endswith(("ся", "сь"))
        if is_intrans and not prep_phrase:
            prep_phrase, last_obj, _ = self._build_prep_phrase(
                v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
            )
        if (not is_intrans) and not obj_phrase:
            obj_phrase, last_obj, _ = self._build_direct_object(
                v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
            )
        verb_word = inflect_past_verb(v_lem, subj_gender)
        subj_part = subj_word
        if not is_pronoun and (force_adj_subj or random.random() < 0.58):
            subj_anim = parse_word(subj_word).tag.animacy or "inan"
            adj_pool = story_adj_pool(subj_anim, NOUN_CLASS.get(subj_word))
            adj_pool = self._filter_adj_tavt(adj_pool, used_o)
            a = self._pick_semantic_word(adj_pool, ctx_vec, used_a, temp=0.75)
            if a:
                adj_w = _adj_for_case(a, "nomn", subj_gender)
                if adj_w:
                    subj_part = f"{adj_w} {subj_word}"
        if is_intrans:
            if prep_phrase and (force_prep_front or random.random() < 0.32):
                text = f"{prep_phrase} {subj_part} {verb_word}"
                started_prep = True
            else:
                text = f"{subj_part} {verb_word} {prep_phrase}".strip()
                started_prep = False
        else:
            if prep_phrase and (force_prep_front or random.random() < 0.35):
                text = f"{prep_phrase} {subj_part} {verb_word} {obj_phrase}"
                started_prep = True
            elif prep_phrase:
                text = f"{subj_part} {verb_word} {obj_phrase} {prep_phrase}"
                started_prep = False
            else:
                text = f"{subj_part} {verb_word} {obj_phrase}"
                started_prep = False
        return text.strip(), {"v": v_lem, "last_obj": last_obj, "started_prep": started_prep}

    def _build_predicate_only(self, v_lem, subj_gender, ctx_vec, obj_pool,
                              used_a, used_o, as_infinitive=False,
                              exclude_obj=None, prefer_prep_front=False,
                              used_classes=None):
        obj_phrase, prep_phrase, last_obj = self._build_complement(
            v_lem, ctx_vec, obj_pool, used_a, used_o,
            exclude_obj=exclude_obj,
            force_prep_phrase=(not as_infinitive and prefer_prep_front),
            used_classes=used_classes
        )
        is_intrans = v_lem in INTRANSITIVE_VERBS or v_lem.endswith(("ся", "сь"))
        verb_word = v_lem if as_infinitive else inflect_past_verb(v_lem, subj_gender)
        if is_intrans:
            if not prep_phrase:
                prep_phrase, last_obj, _ = self._build_prep_phrase(
                    v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
                )
            if not prep_phrase:
                return "", None
            if (not as_infinitive) and (prefer_prep_front or random.random() < 0.30):
                return f"{prep_phrase} {verb_word}", last_obj
            return f"{verb_word} {prep_phrase}", last_obj
        if not obj_phrase:
            obj_phrase, last_obj, _ = self._build_direct_object(
                v_lem, ctx_vec, obj_pool, used_a, used_o, exclude_obj, used_classes=used_classes
            )
        if not obj_phrase:
            return "", None
        if as_infinitive:
            if prep_phrase:
                return f"{verb_word} {obj_phrase} {prep_phrase}", last_obj
            return f"{verb_word} {obj_phrase}", last_obj
        if prep_phrase and (prefer_prep_front or random.random() < 0.30):
            return f"{prep_phrase} {verb_word} {obj_phrase}", last_obj
        if prep_phrase:
            return f"{verb_word} {obj_phrase} {prep_phrase}", last_obj
        return f"{verb_word} {obj_phrase}", last_obj

    def synthesize_story_from_clauses(self, query_lemmas, relevant_texts):
        hero = None
        for l in query_lemmas:
            if parse_word(l).tag.POS == "NOUN":
                hero = l
                break
        if not hero:
            hero = query_lemmas[-1] if query_lemmas else "робот"
        p_hero = parse_word(hero)
        h_gender = p_hero.tag.gender or "masc"
        pronoun = "она" if h_gender == "femn" else ("оно" if h_gender == "neut" else "он")
        ctx_vec = self.vectorize_lemmas(query_lemmas)
        extracted_pool = []
        for t in relevant_texts:
            for w in clean_words(t):
                lem = get_lemma(w)
                if lem != hero and is_physical_scene_noun(lem):
                    extracted_pool.append(lem)
        obj_pool = []
        seen_pool = {hero}
        for n in extracted_pool + DEFAULT_SCENE_POOL:
            if n not in seen_pool:
                seen_pool.add(n)
                obj_pool.append(n)
        if not obj_pool:
            obj_pool = ["орбита", "планета", "спутник", "звезда", "корабль", "горизонт"]
        used_v, used_a, used_o = set(), set(), set()
        used_classes = set()
        used_o.add(hero)  # чтобы прилагательные не повторяли основу героя
        num_sentences = random.randint(7, 10)
        coords_conj = [", и ", ", но ", ", а затем "]
        subj_conj = [", и ", ", но ", ", а "]
        story_conj_counts = {}
        story_sentences = []
        last_object = None
        prev_start_word = ""
        prev_start_was_pron = False
        for i in range(num_sentences):
            if last_object and last_object in self.word2idx and self.trained:
                ctx_vec = 0.65 * ctx_vec + 0.35 * self.E_norm[self.word2idx[last_object]]
                norm = np.linalg.norm(ctx_vec)
                if norm > 0:
                    ctx_vec /= norm
            if i == 0:
                subj, is_pron, s_gen = hero, False, h_gender
            else:
                can_switch = bool(last_object) and ("anim" in parse_word(last_object).tag)
                if can_switch and random.random() < 0.28:
                    subj = last_object
                    is_pron = False
                    s_gen = parse_word(last_object).tag.gender or "masc"
                elif random.random() < 0.56:
                    subj, is_pron, s_gen = pronoun, True, h_gender
                else:
                    subj, is_pron, s_gen = hero, False, h_gender
            force_prep_front = False
            force_adj_subj = False
            if i > 0:
                if is_pron and prev_start_was_pron:
                    if random.random() < 0.55:
                        force_prep_front = True
                    else:
                        subj, is_pron, s_gen = hero, False, h_gender
                        force_adj_subj = True
                elif (not is_pron) and clean_words(subj) and clean_words(subj)[0] == prev_start_word:
                    if random.random() < 0.50:
                        force_prep_front = True
                    else:
                        force_adj_subj = True
            main_text, info = self._build_main_clause(
                subj, s_gen, is_pron, ctx_vec, obj_pool,
                used_v, used_a, used_o,
                force_prep_front=force_prep_front,
                force_adj_subj=force_adj_subj,
                used_classes=used_classes
            )
            sentence_text = main_text
            last_v = info["v"]
            if info["last_obj"]:
                last_object = info["last_obj"]
            r_ext = random.random()
            ext_count = 0
            if r_ext < 0.82:
                ext_count += 1
            if r_ext < 0.48:
                ext_count += 1
            if r_ext < 0.18:
                ext_count += 1
            used_ext_types = set()
            for ext_idx in range(ext_count):
                types = ["coord_same", "purpose", "where", "new_subj"]
                weights = [40, 22, 18, 20]
                if "purpose" in used_ext_types or story_conj_counts.get("чтобы", 0) >= 3:
                    weights[1] = 0
                if "where" in used_ext_types:
                    weights[2] = 10
                if sum(weights) <= 0:
                    break
                ext_type = random.choices(types, weights=weights, k=1)[0]
                used_ext_types.add(ext_type)
                if ext_type == "coord_same":
                    cand_v = [v for v in STORY_VERBS if v != last_v] or STORY_VERBS
                    v2 = self._pick_semantic_word(cand_v, ctx_vec, used_v, temp=0.7)
                    pred2, obj2 = self._build_predicate_only(
                        v2, s_gen, ctx_vec, obj_pool, used_a, used_o,
                        as_infinitive=False, exclude_obj=last_object,
                        used_classes=used_classes
                    )
                    if pred2:
                        allowed_conj = coords_conj
                        if story_conj_counts.get("а затем", 0) >= 2:
                            allowed_conj = [c for c in coords_conj if c != ", а затем "]
                        if not allowed_conj:
                            allowed_conj = [", и "]
                        conj = random.choice(allowed_conj)
                        if conj == ", а затем ":
                            story_conj_counts["а затем"] = story_conj_counts.get("а затем", 0) + 1
                        sentence_text += f"{conj}{pred2}"
                        last_v = v2
                        if obj2:
                            last_object = obj2
                elif ext_type == "purpose":
                    cand_v = [v for v in STORY_VERBS if v != last_v] or STORY_VERBS
                    v2 = self._pick_semantic_word(cand_v, ctx_vec, used_v, temp=0.7)
                    pred2, obj2 = self._build_predicate_only(
                        v2, s_gen, ctx_vec, obj_pool, used_a, used_o,
                        as_infinitive=True, exclude_obj=last_object,
                        used_classes=used_classes
                    )
                    if pred2:
                        sentence_text += f", чтобы {pred2}"
                        story_conj_counts["чтобы"] = story_conj_counts.get("чтобы", 0) + 1
                        last_v = v2
                        if obj2:
                            last_object = obj2
                elif ext_type == "where":
                    WHERE_CLASSES = {"PLANET", "COSMIC", "STRUCTURE"}
                    prev_cls = NOUN_CLASS.get(last_object) if last_object else None
                    if prev_cls not in WHERE_CLASSES:
                        # локальная привязка к предыдущему объекту невозможна — пропускаем
                        continue
                    intrans_cand = [v for v in STORY_VERBS if v != last_v and (v in INTRANSITIVE_VERBS or v.endswith(("ся", "сь")))]
                    cand_v = intrans_cand if intrans_cand else ([v for v in STORY_VERBS if v != last_v] or STORY_VERBS)
                    v2 = self._pick_semantic_word(cand_v, ctx_vec, used_v, temp=0.7)
                    pred2, obj2 = self._build_predicate_only(
                        v2, s_gen, ctx_vec, obj_pool, used_a, used_o,
                        as_infinitive=False, exclude_obj=last_object,
                        prefer_prep_front=(random.random() < 0.6),
                        used_classes=used_classes
                    )
                    if pred2:
                        sentence_text += f", где {pred2}"
                        last_v = v2
                        if obj2:
                            last_object = obj2
                elif ext_type == "new_subj":
                    if last_object and ("anim" in parse_word(last_object).tag) and random.random() < 0.5:
                        sub2, pron2 = last_object, False
                    elif random.random() < 0.55:
                        sub2, pron2 = hero, False
                    else:
                        sub2, pron2 = last_object or hero, False
                    gen2 = h_gender if sub2 == hero else (parse_word(sub2).tag.gender or "masc")
                    clause2, info2 = self._build_main_clause(
                        sub2, gen2, pron2, ctx_vec, obj_pool,
                        used_v, used_a, used_o,
                        force_adj_subj=(sub2 == hero and random.random() < 0.5),
                        exclude_v=last_v, exclude_obj=last_object,
                        used_classes=used_classes
                    )
                    if clause2:
                        c2_low = clause2[0].lower() + clause2[1:]
                        sentence_text += f"{random.choice(subj_conj)}{c2_low}"
                        last_v = info2["v"]
                        if info2["last_obj"]:
                            last_object = info2["last_obj"]
            final_sentence = sentence_text[0].upper() + sentence_text[1:] + "."
            story_sentences.append(final_sentence)
            first_toks = clean_words(final_sentence)
            prev_start_word = first_toks[0] if first_toks else ""
            prev_start_was_pron = prev_start_word in ("он", "она", "оно", "они")
        return " ".join(story_sentences)

# ==========================================
# 3.5. ДИАЛОГОВЫЙ СЛОЙ
# ==========================================
SMALLTALK_PATTERNS = [
    ("more_detail", [
        r'^(?:а\s+|ну\s+|давай(?:те)?\s+)?(?:расскажи\s+|скажи\s+)?(?:пожалуйста\s+)?(?:подробнее|подробней|детальнее|больше|дальше|продолжай|продолжи)(?:\s+пожалуйста)?[!.?]*$',
        r'\b(?:подробнее|подробней|детальнее|продолжай|продолжи)\b',
    ]),
    ("more_any", [
        r'^(?:а\s+|ну\s+|давай(?:те)?\s+)?(?:расскажи\s+)?(?:ещё|еще|дальше)(?:\s+(?:что-нибудь|что-то|интересное|ещё|еще))?[!.?]*$',
        r'\bрасскажи\s+(?:ещё|еще|дальше|больше)\b',
        r'^(?:а\s+)?ещё[!.?]*$',
    ]),
    ("who_are_you", [
        r'кто\s+(?:ты|вы)\b',
        r'\b(?:ты|вы)\s+кто\b',
        r'как\s+(?:тебя|вас)\s+зовут\b',
        r'тво[её]\s+имя\b',
        r'представься\b',
        r'расскажи\s+(?:о|про)\s+себ[ея]\b',
        r'что\s+ты\s+такое\b',
    ]),
    ("what_can_you_do", [
        r'что\s+(?:ты\s+)?умеешь\b',
        r'что\s+(?:ты\s+)?можешь\b',
        r'чем\s+(?:ты\s+)?можешь\s+помочь\b',
        r'какие\s+у\s+тебя\s+возможности\b',
        r'твои\s+возможности\b',
        r'для\s+чего\s+ты\b',
        r'что\s+ты\s+делаешь\b',
        r'чем\s+занимаешься\b',
        r'что\s+(?:ты\s+)?знаешь\b',
    ]),
    ("help_request", [
        r'\bпомоги(?:\s+мне)?\b',
        r'\bпомочь(?:\s+мне)?\b',
        r'нужна\s+(?:твоя\s+)?помощь\b',
        r'\bвыручай\b',
    ]),
    ("opinion", [
        r'что\s+(?:ты\s+)?думаешь(?:\s+(?:о|об|про))?',
        r'как\s+(?:ты\s+)?думаешь(?:\s+(?:о|об|про))?',
        r'тво[её]\s+мнение(?:\s+(?:о|об|про))?',
        r'что\s+скажешь(?:\s+(?:о|об|про))?',
        r'как\s+тебе\b',
    ]),
    ("smalltalk_invite", [
        r'(?:давай(?:те)?\s+|хочу\s+|можно\s+|а\s+давай(?:те)?\s+)?(?:поболтать|поболтаем|поговорить|поговорим|пообщаться|пообщаемся|побеседовать|побеседуем)',
    ]),
    ("any_topic", [
        r'расскажи\s+(?:что-нибудь|что-то|что-либо)(?:\s+интересное)?',
        r'расскажи\s+что\s+нибудь',
        r'(?:что-нибудь|что-то)\s+расскажи',
        r'\bразвлеки\b',
        r'\bудиви\b',
    ]),
    ("how_are_you", [
        r'как\s+(?:у\s+тебя\s+)?(?:дела|ты|настроение|самочувствие|жизнь|оно|сам|сама)\b',
    ]),
    ("thanks", [
        r'\b(?:спасибо|спсибо|спасиб\w*|спс|пасиб\w*|сенкс|сэнкс|благодарю|благодарствую)\b',
    ]),
    ("farewell", [
        r'\bпока(?:\s+всего)?\b',
        r'\bпрощай(?:те)?\b',
        r'\bдо\s+свидания\b',
        r'\bдо\s+встречи\b',
        r'\bувидимся\b',
        r'\bбывай\b',
    ]),
    ("greeting", [
        r'\bпривет(?:ик)?\b',
        r'\bздравствуй(?:те)?\b',
        r'\bхай\b',
        r'\bсалют\b',
        r'\bприветствую\b',
        r'\bдобр(?:ый|ое|ой)\s+(?:день|утро|вечер|ночи)\b',
        r'\bдоброго\s+времени\s+суток\b',
    ]),
]

AFFIRM_WORDS = {"ок", "окей", "хорошо", "ладно", "понял", "поняла", "ясно", "понятно", "ага", "угу", "да", "конечно", "согласен", "согласна"}
DENY_WORDS = {"нет", "неа", "не"}

def detect_smalltalk(text):
    remainder = text.strip()
    intents = []
    changed = True
    guard = 0
    while changed and guard < 8:
        changed = False
        guard += 1
        for name, pats in SMALLTALK_PATTERNS:
            for pat in pats:
                m = re.search(pat, remainder, flags=re.I)
                if m and m.end() > m.start():
                    if name not in intents:
                        intents.append(name)
                    remainder = remainder[:m.start()] + " " + remainder[m.end():]
                    remainder = re.sub(r'\s+', ' ', remainder).strip(" ,.!?;:-—")
                    changed = True
                    break
            if changed:
                break
    low_full = text.strip().lower().rstrip(".!?; ")
    if low_full in AFFIRM_WORDS:
        if "affirm" not in intents:
            intents.append("affirm")
        remainder = ""
    elif low_full in DENY_WORDS:
        if "deny" not in intents:
            intents.append("deny")
        remainder = ""
    remainder = re.sub(r'\s+', ' ', remainder).strip(" ,.!?;:-—")
    return intents, remainder

def article_subject_lemmas(fact):
    m = re.match(r'^([^—-]+?)\s*[—-]\s*это\b', fact)
    if m:
        words = clean_words(m.group(1))
    else:
        words = clean_words(fact)[:4]
    return {get_lemma(w) for w in words if w not in STOP_WORDS and w not in PRONOUNS}

def article_definition_text(fact):
    m = re.match(r'^[^—-]+?\s*[—-]\s*это\s+(.+)$', fact)
    if not m:
        return fact
    body = m.group(1)
    sents = split_sentences(body)
    return sents[0] if sents else body

def article_definition_lemmas(fact):
    text = article_definition_text(fact)
    return {get_lemma(w) for w in clean_words(text) if w not in STOP_WORDS and w not in PRONOUNS}

def article_definition_nom_lemmas(fact):
    text = article_definition_text(fact)
    out = set()
    for w in clean_words(text):
        p = parse_word(w)
        if p.tag.POS == "NOUN" and "nomn" in p.tag and "sing" in p.tag:
            out.add(p.normal_form)
    return out

def article_definition_head_noun(fact):
    text = article_definition_text(fact)
    for w in clean_words(text):
        p = parse_word(w)
        if p.tag.POS == "NOUN" and "nomn" in p.tag:
            return p.normal_form
    return ""

def fact_matches_query(fact, q_key_set):
    if not q_key_set:
        return True
    if article_subject_lemmas(fact) & q_key_set:
        return True
    dh = article_definition_head_noun(fact)
    if dh and dh in q_key_set:
        return True
    if article_definition_nom_lemmas(fact) & q_key_set:
        return True
    return False

# ==========================================
# 4. ДВИЖОК
# ==========================================
class DeepMindEngine:
    def __init__(self):
        self.synthesizer = ClauseSemanticSynthesizer()
        self.needs_training = not self.synthesizer.load()
        self.is_busy = self.needs_training
        past = self.load_chat_history()
        self.context_topic_lemmas = past[-1].get("topic", []) if past else []
        self.last_smalltalk = {}
        self.last_response_text = ""

    def get_all_texts(self):
        texts = []
        for p in (private_file, public_file):
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8") as f:
                    texts.extend([l.strip() for l in f if l.strip()])
        return texts

    def search_tfidf(self, query_lemmas, top_k=6):
        memories = []
        for path, tag in [(private_file, "Личное"), (public_file, "База знаний")]:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as f:
                    memories.extend([(l.strip(), tag) for l in f if l.strip()])
        if not memories or not query_lemmas:
            return []
        q_set = set(query_lemmas)
        doc_lemmas = [[get_lemma(w) for w in clean_words(m) if w not in STOP_WORDS] for m, _ in memories]
        all_lems = sorted(list(q_set | {l for d in doc_lemmas for l in d}))
        vocab_sz, num_docs = len(all_lems), len(memories)
        idf = np.array([np.log((num_docs + 1) / (sum(1 for d in doc_lemmas if l in d) + 1)) + 1.0 for l in all_lems])
        q_vec = np.zeros(vocab_sz)
        for l in query_lemmas:
            q_vec[all_lems.index(l)] += 1.0
        q_vec = (q_vec / len(query_lemmas)) * idf
        q_norm = np.linalg.norm(q_vec)
        if q_norm == 0:
            return []
        scored = []
        for i, (mem, tag) in enumerate(memories):
            dlems = doc_lemmas[i]
            if not dlems or not (q_set & set(dlems)):
                continue
            d_vec = np.zeros(vocab_sz)
            for l in dlems:
                d_vec[all_lems.index(l)] += 1.0
            d_vec = (d_vec / len(dlems)) * idf
            d_norm = np.linalg.norm(d_vec)
            if d_norm > 0:
                sim = float(np.dot(q_vec, d_vec) / (q_norm * d_norm))
                subj_lems = article_subject_lemmas(mem)
                def_head = article_definition_head_noun(mem)
                def_nom = article_definition_nom_lemmas(mem)
                def_all = article_definition_lemmas(mem)
                if q_set & subj_lems:
                    sim += 0.85
                elif def_head and def_head in q_set:
                    sim += 0.55
                elif q_set & def_nom:
                    sim += 0.35
                elif q_set & def_all:
                    sim += 0.15
                elif q_set & set(dlems):
                    sim += 0.10
                if sim > 0.05:
                    scored.append((sim, mem, tag))
        scored.sort(key=lambda x: x[0], reverse=True)
        return scored[:top_k]

    def valid_context_topic(self):
        if not self.context_topic_lemmas:
            return None
        hits = self.search_tfidf(self.context_topic_lemmas, top_k=4)
        if not hits:
            self.context_topic_lemmas = []
            return None
        return self.context_topic_lemmas

    def _find_nearest_topics(self, query_lemmas, top_n=5):
        if not self.synthesizer.trained or not self.synthesizer.vocab:
            return []
        q_list = [q for q in query_lemmas if len(q) >= 3]
        if not q_list:
            return []
        scored = []
        for v in self.synthesizer.vocab:
            if v in STOP_WORDS or v in PRONOUNS:
                continue
            pw = parse_word(v)
            if pw.tag.POS not in ("NOUN", "ADJF"):
                continue
            best = 0.0
            for q in q_list:
                if v == q:
                    best = max(best, 1.0)
                    continue
                lcp = 0
                for a, b in zip(v, q):
                    if a == b:
                        lcp += 1
                    else:
                        break
                if lcp >= 4:
                    ratio = lcp / max(len(v), len(q))
                    best = max(best, 0.45 + 0.45 * ratio)
                else:
                    bg_v = {v[i:i+2] for i in range(len(v)-1)}
                    bg_q = {q[i:i+2] for i in range(len(q)-1)}
                    if bg_v and bg_q:
                        inter = len(bg_v & bg_q)
                        union = len(bg_v | bg_q)
                        if union:
                            j = inter / union
                            if j >= 0.45:
                                best = max(best, 0.3 + 0.3 * j)
            if best >= 0.4:
                scored.append((best, v))
        scored.sort(key=lambda x: (-x[0], x[1]))
        out, seen = [], set()
        for _, v in scored:
            if v not in seen:
                seen.add(v)
                out.append(v)
            if len(out) >= top_n:
                break
        return out

    def _self_knowledge_lines(self):
        lines = []
        if os.path.exists(public_file):
            with open(public_file, "r", encoding="utf-8") as f:
                for raw in f:
                    t = raw.strip()
                    if not t:
                        continue
                    low = t.lower()
                    if re.match(r'^(ты|тебя|тебе|тобой|твой|твоя|твоё|твое|твои)\b', low) or 'mindai' in low:
                        lines.append(t)
        return [first_person_rewrite(l) for l in lines]

    def _pick_random_topic_lemmas(self, exclude=None):
        if not self.synthesizer.trained or not self.synthesizer.clauses:
            return []
        core = []
        for c in self.synthesizer.clauses:
            if c.get("type") != "core" or not c.get("subject"):
                continue
            subj = c["subject"].strip()
            if not re.match(r'^[А-ЯЁA-Z][а-яёa-z0-9#+\s-]{1,40}$', subj):
                continue
            lems = []
            for w in clean_words(subj):
                if w in QUERY_STOP_WORDS or w in PRONOUNS:
                    continue
                lem = get_lemma(w)
                if len(lem) < 3 or lem in QUERY_STOP_WORDS:
                    continue
                if lem not in lems:
                    lems.append(lem)
            if lems:
                core.append((subj, lems))
        if not core:
            return []
        exclude_set = set(exclude or [])
        prev = set(self.context_topic_lemmas or []) | exclude_set
        candidates = [(s, ls) for s, ls in core if not (set(ls) & prev)]
        if not candidates:
            candidates = [(s, ls) for s, ls in core if not (set(ls) & exclude_set)]
        if not candidates:
            candidates = core
        _, lems = random.choice(candidates)
        return lems[:4]

    def _find_related_texts(self, clean_topic, exclude_texts=None, top_n=3):
        if not clean_topic or not self.synthesizer.trained:
            return []
        exclude_set = set(exclude_texts or [])
        q_set = set(clean_topic)
        ctx_vec = self.synthesizer.vectorize_lemmas(clean_topic)
        candidates = []
        for t in self.get_all_texts():
            if t in exclude_set:
                continue
            subj_lems = article_subject_lemmas(t)
            if not subj_lems:
                continue
            if subj_lems & q_set:
                continue
            sim = 0.0
            if np.linalg.norm(ctx_vec) > 0:
                t_vec = self.synthesizer.vectorize_lemmas(list(subj_lems))
                if np.linalg.norm(t_vec) > 0:
                    sim = float(np.dot(ctx_vec, t_vec))
            def_all = article_definition_lemmas(t)
            doc_lems = {get_lemma(w) for w in clean_words(t) if w not in STOP_WORDS}
            boost = 0.0
            if q_set & def_all:
                boost += 0.45
            elif q_set & doc_lems:
                boost += 0.15
            total = sim + boost
            if total >= 0.22:
                candidates.append((total, t, subj_lems))
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[:top_n]

    def _sample_smalltalk_word(self, pool, ctx_vec=None, temp=1.0):
        if not pool:
            return ""
        if ctx_vec is not None and self.synthesizer.trained and np.linalg.norm(ctx_vec) > 0:
            scores = []
            for w in pool:
                idx = self.synthesizer.word2idx.get(w, -1)
                sim = float(np.dot(self.synthesizer.E_norm[idx], ctx_vec)) if idx >= 0 else 0.0
                scores.append(sim)
            arr = np.array(scores) / max(temp, 0.2)
            exp_s = np.exp(arr - np.max(arr))
            probs = exp_s / np.sum(exp_s)
            return str(np.random.choice(pool, p=probs))
        return random.choice(pool)

    def _inflect_form(self, lemma, grammemes):
        try:
            p = parse_word(lemma)
            inf = p.inflect(set(grammemes))
            return inf.word if inf else lemma
        except Exception:
            return lemma

    def _np_genitive(self, adj_lemma, noun_lemma, plural=False):
        pn = parse_word(noun_lemma)
        g = pn.tag.gender or "masc"
        gram_n = {"gent", "plur"} if plural else {"gent", "sing"}
        n_inf = pn.inflect(gram_n)
        if not n_inf:
            return ""
        adj = _adj_for_case(adj_lemma, "gent", gender=g, plural=plural)
        return f"{adj} {n_inf.word}".strip()

    def _np_dative(self, noun_lemma, plural=False):
        pn = parse_word(noun_lemma)
        gram_n = {"datv", "plur"} if plural else {"datv", "sing"}
        n_inf = pn.inflect(gram_n)
        return n_inf.word if n_inf else noun_lemma

    def _np_acc(self, noun_lemma):
        pn = parse_word(noun_lemma)
        n_inf = pn.inflect({"accs", "sing"})
        return n_inf.word if n_inf else noun_lemma

    def _synthesize_smalltalk(self, intent):
        ctx_lemmas = self.valid_context_topic() or self.context_topic_lemmas or []
        ctx_vec = self.synthesizer.vectorize_lemmas(ctx_lemmas) if self.synthesizer.trained else np.zeros(48)
        last = self.last_smalltalk.get(intent, "")
        candidate = ""

        def sw(pool, temp=1.0):
            return self._sample_smalltalk_word(pool, ctx_vec, temp)

        for _ in range(15):
            if intent == "how_are_you":
                advs = [
                    "отлично", "чудесно", "прекрасно", "замечательно", "великолепно",
                    "восхитительно", "бодро", "энергично", "радостно", "спокойно",
                    "хорошо", "нормально", "позитивно", "здорово", "вдохновенно",
                    "уверенно", "комфортно", "приятно"
                ]
                adv = sw(advs, 0.95)
                intens = sw(["", "сегодня", "сейчас", "честно говоря", "если честно", "в целом", "прямо сейчас", "как никогда", "по настроению", "пожалуй"], 1.1)
                first = adv.capitalize()
                if intens:
                    if random.random() < 0.5:
                        first = f"{intens.capitalize()}, {adv}"
                    else:
                        first = f"{adv.capitalize()}, {intens}"
                parts = []
                r = random.random()
                if r < 0.30:
                    v_lem = sw(["чувствовать", "ощущать", "держаться", "работать", "мыслить", "настраиваться"], 1.0)
                    v1 = self._inflect_form(v_lem, {"1per", "sing", "pres"}) or self._inflect_form(v_lem, {"1per", "sing", "futr"})
                    adv2 = sw(["бодро", "спокойно", "уверенно", "активно", "продуктивно", "легко", "интересно", "ярко", "собранно", "энергично"], 1.0)
                    if v_lem == "чувствовать":
                        parts.append(f"{v1} себя {adv2}")
                    else:
                        parts.append(f"{v1} {adv2}")
                elif r < 0.58:
                    noun = sw(["настроение", "самочувствие", "настрой", "тонус", "ритм"], 1.0)
                    adj_lem = sw(["отличный", "чудесный", "прекрасный", "бодрый", "ясный", "позитивный", "спокойный", "энергичный", "рабочий", "творческий"], 1.0)
                    pn = parse_word(noun)
                    g = pn.tag.gender or "neut"
                    adj = _adj_for_case(adj_lem, "nomn", g)
                    parts.append(f"{noun} {adj}" if adj else noun)
                elif r < 0.80 and ctx_lemmas:
                    topic = ctx_lemmas[0]
                    verb = sw(["интересоваться", "увлекаться", "разбираться", "думать", "следить"], 1.0)
                    if verb == "думать":
                        parts.append(f"с удовольствием думаю о теме «{topic}»")
                    elif verb == "следить":
                        parts.append(f"с интересом слежу за темой «{topic}»")
                    elif verb == "разбираться":
                        parts.append(f"с увлечением разбираюсь в теме «{topic}»")
                    elif verb == "увлекаться":
                        parts.append(f"с радостью увлекаюсь темой «{topic}»")
                    else:
                        parts.append(f"с интересом интересуюсь темой «{topic}»")
                else:
                    adv_imp = sw(["радостно", "интересно", "приятно", "комфортно", "весело", "любопытно", "спокойно"], 1.0)
                    parts.append(f"мне {adv_imp}")
                if random.random() < 0.65:
                    v_inf = sw(["обсудить", "разобрать", "изучить", "узнать"], 1.0)
                    if ctx_lemmas:
                        topic = ctx_lemmas[0]
                        if v_inf == "узнать":
                            parts.append(f"готов узнать больше о теме «{topic}»")
                        else:
                            parts.append(f"готов {v_inf} тему «{topic}»")
                    else:
                        if v_inf == "узнать":
                            parts.append("готов узнать что-нибудь новое")
                        else:
                            obj = sw(["новую тему", "интересный вопрос", "что-нибудь новое"], 1.0)
                            parts.append(f"готов {v_inf} {obj}")
                candidate = first + (" — " + ", ".join(parts) if parts else "") + "."

            elif intent == "thanks":
                openers = [
                    "пожалуйста", "не за что", "всегда пожалуйста", "мне приятно",
                    "с удовольствием", "всегда рад", "рад был помочь",
                    "не стоит благодарности", "да не за что", "обращайся",
                    "всегда к твоим услугам", "без проблем", "это было несложно",
                    "мне это в радость", "рад, что помог"
                ]
                opener = sw(openers, 1.0)
                cont = []
                v_inf = sw(["помочь", "подсказать", "объяснить", "разобраться", "поделиться", "ответить", "разобрать"], 1.0)
                if v_inf == "разобраться":
                    cont.append(f"готов разобраться в {sw(['новой теме', 'смежном вопросе', 'следующем вопросе'], 1.0)}")
                elif v_inf == "поделиться":
                    cont.append(f"готов поделиться {sw(['знаниями', 'деталями', 'смысловыми фрагментами'], 1.0)}")
                elif v_inf == "ответить":
                    cont.append(f"готов ответить на {sw(['новые вопросы', 'следующий вопрос', 'любые вопросы по базе'], 1.0)}")
                elif v_inf == "разобрать":
                    cont.append(f"готов разобрать {sw(['новую тему', 'следующий вопрос', 'интересную статью'], 1.0)}")
                else:
                    cont.append(f"рад {v_inf}")
                imp_choice = sw(["спрашивать", "обращаться", "писать", "продолжать", "задавать"], 1.0)
                if imp_choice == "спрашивать":
                    imp = self._inflect_form("спрашивать", {"impr", "sing"})
                    suffix = sw(["дальше", "ещё", "если нужно", "в любое время", "о новом", "по новой теме"], 1.0)
                    cont.append(f"{imp} {suffix}")
                elif imp_choice == "обращаться":
                    imp = self._inflect_form("обращаться", {"impr", "sing"})
                    cont.append(f"{imp} {sw(['ещё', 'в любое время', 'с новыми вопросами', 'если появятся вопросы'], 1.0)}")
                elif imp_choice == "писать":
                    imp = self._inflect_form("писать", {"impr", "sing"})
                    cont.append(f"{imp} {sw(['ещё', 'новые вопросы', 'если что-то заинтересует'], 1.0)}")
                elif imp_choice == "продолжать":
                    imp = self._inflect_form("продолжать", {"impr", "sing"})
                    cont.append(f"{imp} {sw(['разговор', 'спрашивать', 'разбираться в новых темах'], 1.0)}")
                else:
                    imp = self._inflect_form("задавать", {"impr", "sing"})
                    cont.append(f"{imp} {sw(['новые вопросы', 'вопросы по базе', 'интересные вопросы'], 1.0)}")
                if random.random() < 0.5:
                    if ctx_lemmas:
                        cont.append(f"тема «{ctx_lemmas[0]}» всегда доступна для продолжения")
                    else:
                        cont.append(f"могу {sw(['подобрать новую тему', 'разобрать другой вопрос', 'рассказать ещё'], 1.0)}")
                candidate = opener.capitalize() + " — " + ", ".join(cont) + "."

            elif intent == "farewell":
                openers = [
                    "пока", "до встречи", "до свидания", "всего доброго",
                    "удачи", "счастливо", "увидимся", "прощай", "доброго пути",
                    "до новых встреч", "хорошего продолжения дня"
                ]
                opener = sw(openers, 1.0).capitalize()
                cont = []
                adj_lem = sw(["хороший", "чудесный", "спокойный", "яркий", "удачный", "приятный", "интересный", "тёплый"], 1.0)
                noun_choice = sw(["день", "вечер", "путь", "настроение", "разговор", "встреча"], 1.0)
                np = self._np_genitive(adj_lem, noun_choice)
                if np:
                    cont.append(np)
                imp_verb = sw(["беречь", "возвращаться", "заходить", "писать", "помнить", "проверять"], 1.0)
                imp = self._inflect_form(imp_verb, {"impr", "sing"})
                if imp_verb == "беречь":
                    cont.append(f"{imp} себя")
                elif imp_verb == "возвращаться":
                    noun = sw(["вопрос", "тема"], 1.0)
                    n_inf = parse_word(noun).inflect({"ablt", "plur"})
                    a_inf = _adj_for_case("новый", "ablt", plural=True)
                    if n_inf and a_inf:
                        cont.append(f"{imp} с {a_inf} {n_inf.word}")
                    else:
                        cont.append(f"{imp} ещё")
                elif imp_verb == "заходить":
                    cont.append(f"{imp} {sw(['ещё', 'почаще', 'с новыми вопросами'], 1.0)}")
                elif imp_verb == "писать":
                    cont.append(f"{imp} {sw(['если появятся вопросы', 'новые вопросы', 'ещё'], 1.0)}")
                elif imp_verb == "проверять":
                    cont.append(f"{imp} {sw(['новые статьи', 'базу знаний', 'смежные темы'], 1.0)}")
                else:
                    cont.append(f"{imp} о новых темах" if random.random() < 0.5 else f"{imp} этот разговор")
                if ctx_lemmas and random.random() < 0.45:
                    cont.append(f"тему «{ctx_lemmas[0]}» можно продолжить в следующий раз")
                candidate = opener + " — " + ", ".join(cont) + "."

            elif intent == "greeting":
                openers = [
                    "привет", "здравствуй", "салют", "приветствую",
                    "добрый день", "добрый вечер", "доброе утро", "хай",
                    "доброго времени суток", "рад тебя видеть"
                ]
                opener = sw(openers, 1.0).capitalize()
                parts = []
                pred = sw(["рад", "готов", "открыт", "настроен"], 1.0)
                if pred == "рад":
                    dat_noun = sw(["диалог", "разговор", "общение", "новая тема", "вопрос", "продолжение"], 1.0)
                    np = self._np_dative(dat_noun)
                    parts.append(f"рад {np}")
                elif pred == "готов":
                    if random.random() < 0.5:
                        dat_noun = sw(["диалог", "разговор", "общение", "обсуждение"], 1.0)
                        np = self._np_dative(dat_noun)
                        parts.append(f"готов к {np}")
                    else:
                        v_inf = sw(["помочь", "обсудить", "разобрать", "ответить"], 1.0)
                        parts.append(f"готов {v_inf}")
                elif pred == "открыт":
                    dat_noun = sw(["диалог", "разговор", "общение", "вопросы"], 1.0)
                    np = self._np_dative(dat_noun)
                    parts.append(f"открыт к {np}")
                else:
                    acc_noun = sw(["разговор", "диалог", "обсуждение", "работа"], 1.0)
                    np = self._np_acc(acc_noun)
                    parts.append(f"настроен на {np}")
                if ctx_lemmas and random.random() < 0.55:
                    topic = ctx_lemmas[0]
                    parts.append(f"продолжим тему «{topic}»")
                q_mode = sw(["спрашивать", "задавать", "выбирать", "обсуждать", "уточнять"], 1.0)
                if q_mode == "спрашивать":
                    imp = self._inflect_form("спрашивать", {"impr", "sing"})
                    parts.append(f"{imp}, что тебя интересует")
                elif q_mode == "задавать":
                    imp = self._inflect_form("задавать", {"impr", "sing"})
                    parts.append(f"{imp} вопрос")
                elif q_mode == "выбирать":
                    imp = self._inflect_form("выбирать", {"impr", "sing"})
                    parts.append(f"{imp} тему")
                elif q_mode == "уточнять":
                    imp = self._inflect_form("уточнять", {"impr", "sing"})
                    parts.append(f"{imp} детали")
                else:
                    parts.append("что разберём")
                candidate = opener + ", " + ", ".join(parts) + "."

            elif intent == "who_are_you":
                lines = self._self_knowledge_lines()
                if lines:
                    random.shuffle(lines)
                    take = lines[:random.randint(1, min(3, len(lines)))]
                    candidate = " ".join(take)
                else:
                    candidate = "Я MindAI — локальный ИИ-движок без внешних моделей."

            elif intent in ("what_can_you_do", "help_request"):
                n_blocks = len(self.synthesizer.clauses) if self.synthesizer.trained else 0
                caps = [
                    f"синтезирую ответы из {n_blocks} смысловых блоков базы",
                    "придумываю истории по словарю и эмбеддингам",
                    "запоминаю личные факты",
                    "ищу ближайшие темы, если точной статьи нет",
                    "поддерживаю диалог и продолжаю тему",
                    "разбираю вопросы с опорой на морфологию",
                    "пересказываю и собираю факты из базы",
                    "ищу связанные статьи по смыслу",
                    "перефразирую и собираю ответ заново",
                    "показываю продолжение и смежные темы"
                ]
                random.shuffle(caps)
                k = random.randint(2, 4)
                verb = sw(["умею", "могу", "способен"], 1.0)
                candidate = f"Я {verb}: " + "; ".join(caps[:k]) + "."

            elif intent in ("affirm", "deny"):
                if intent == "deny":
                    openers = ["хорошо", "понял", "ладно", "как скажешь", "пусть будет так", "ясно", "принято"]
                else:
                    openers = ["хорошо", "ладно", "понял", "ясно", "ок", "принято", "учту", "договорились"]
                base = sw(openers, 1.0).capitalize()
                v = sw(["спрашивать", "выбирать", "продолжать", "уточнять"], 1.0)
                imp = self._inflect_form(v, {"impr", "sing"})
                if v == "спрашивать":
                    base += f" — {imp} дальше"
                elif v == "выбирать":
                    base += f" — {imp} тему"
                elif v == "уточнять":
                    base += f" — {imp} вопрос"
                else:
                    base += f" — {imp} разговор"
                candidate = base + "."

            else:
                openers = [
                    "не совсем понял", "не уловил суть",
                    "пока не разобрался в формулировке",
                    "не могу соотнести это с базой",
                    "пока не понял запрос"
                ]
                base = sw(openers, 1.0).capitalize()
                prompts = [
                    "уточни вопрос", "переформулируй запрос",
                    "назови тему иначе", "спроси про конкретный объект",
                    "попробуй сказать подробнее", "выбери тему из базы"
                ]
                candidate = base + " — " + sw(prompts, 1.0) + "."

            if candidate and candidate != last:
                break

        self.last_smalltalk[intent] = candidate
        return candidate

    def smalltalk_response(self, intents, raw_text=""):
        priority = [
            "more_detail", "more_any", "smalltalk_invite", "any_topic", "opinion",
            "affirm", "how_are_you", "who_are_you", "what_can_you_do",
            "help_request", "thanks", "farewell", "greeting", "deny"
        ]
        primary = next((i for i in priority if i in intents), intents[0] if intents else "unknown")
        if primary in ("smalltalk_invite", "any_topic", "opinion", "affirm"):
            badge, ans, _ = self.expand_topic_response(self.valid_context_topic() or [], mode=primary)
            return badge, ans
        if primary in ("more_detail", "more_any"):
            badge, ans, _ = self.expand_topic_response(self.valid_context_topic() or [], mode=primary)
            return badge, ans
        if primary in (
            "how_are_you", "who_are_you", "what_can_you_do",
            "help_request", "thanks", "farewell", "greeting", "deny"
        ):
            return "Диалог", self._synthesize_smalltalk(primary)
        return "Диалог", self._synthesize_smalltalk("unknown")

    def expand_topic_response(self, topic_lemmas, mode="more_any"):
        if self.is_busy:
            return "Система", "Подожди секунду, я индексирую смысловые фрагменты базы знаний...", False
        if not self.synthesizer.trained:
            return "Система", "Моя база знаний пока пуста — нажми «+ Импорт» в верхней панели!", False
        clean_topic = []
        for l in (topic_lemmas or []):
            if l and l not in QUERY_STOP_WORDS and l not in PRONOUNS and l not in clean_topic:
                clean_topic.append(l)
        prev = getattr(self, "last_response_text", "") or ""

        def accept(cand):
            return bool(cand) and cand != prev

        if clean_topic:
            q_set = set(clean_topic)
            hits = self.search_tfidf(clean_topic, top_k=8)
            primary_texts = []
            seen = set()
            for sc, mem, tag in hits:
                if mem in seen:
                    continue
                if fact_matches_query(mem, q_set) or not primary_texts:
                    seen.add(mem)
                    primary_texts.append(mem)
                if len(primary_texts) >= 2:
                    break
            if primary_texts:
                synth = self.synthesizer.recombine_fact_response(
                    clean_topic, primary_texts, expand_mode=True, unseen_only=True
                )
                if accept(synth):
                    self.context_topic_lemmas = clean_topic[:5]
                    return "База знаний • продолжение", synth, True
                synth_alt = self.synthesizer.recombine_fact_response(
                    clean_topic, primary_texts, expand_mode=True,
                    unseen_only=False, allow_repeat_paraphrase=True
                )
                if accept(synth_alt) and synth_alt != synth:
                    self.context_topic_lemmas = clean_topic[:5]
                    return "База знаний • подробнее", synth_alt, True
            related = self._find_related_texts(clean_topic, exclude_texts=primary_texts, top_n=4)
            for sim, rel_text, rel_lems in related:
                rel_list = list(rel_lems)
                synth_rel = self.synthesizer.recombine_fact_response(
                    rel_list, [rel_text], expand_mode=True, unseen_only=False
                )
                if accept(synth_rel):
                    self.context_topic_lemmas = rel_list[:5]
                    return "База знаний • смежная тема", synth_rel, True
            for sc, mem, tag in hits:
                if mem in primary_texts:
                    continue
                synth_other = self.synthesizer.recombine_fact_response(
                    clean_topic, [mem], expand_mode=True, unseen_only=False
                )
                if accept(synth_other):
                    self.context_topic_lemmas = clean_topic[:5]
                    return "База знаний • смежная тема", synth_other, True
        new_topic = self._pick_random_topic_lemmas(exclude=set(clean_topic))
        if new_topic:
            badge, ans = self.generate_response(new_topic, is_story=False)
            if accept(ans):
                return badge, ans, True
        return "Диалог", self._synthesize_smalltalk("ack"), False

    def generate_response(self, query_lemmas, is_story=False):
        if self.is_busy:
            return "Система", "Подожди секунду, я индексирую смысловые фрагменты базы знаний..."
        if not self.synthesizer.trained:
            return "Система", "Моя база знаний пока пуста — нажми «+ Импорт» в верхней панели!"
        hits = self.search_tfidf(query_lemmas, top_k=6)
        key_nouns_adjs = [w for w in query_lemmas if parse_word(w).tag.POS in ("NOUN", "ADJF")]
        if is_story:
            topic_for_story = key_nouns_adjs or query_lemmas
            relevant_texts = [h[1] for h in hits[:6]]
            story = self.synthesizer.synthesize_story_from_clauses(topic_for_story, relevant_texts)
            if topic_for_story:
                self.context_topic_lemmas = topic_for_story[:5]
            return "Творческий синтез", story
        if not hits:
            nearest = self._find_nearest_topics(query_lemmas)
            q_text = ", ".join(dict.fromkeys(query_lemmas))[:80]
            if nearest:
                return "Размышление", f"Точной статьи про «{q_text}» нет. Ближайшие темы в базе: {', '.join(nearest)}."
            return "Размышление", f"В базе нет информации про «{q_text}»."
        main_fact, tag = hits[0][1].strip(), hits[0][2]
        q_key_set = set(key_nouns_adjs) or set(query_lemmas)
        if not fact_matches_query(main_fact, q_key_set):
            for score, mem, htag in hits[1:]:
                if fact_matches_query(mem, q_key_set):
                    main_fact, tag = mem.strip(), htag
                    break
        fact_lemmas = {get_lemma(w) for w in clean_words(main_fact)}
        missing_words = [w for w in key_nouns_adjs if w not in fact_lemmas]
        prefix = ""
        if missing_words and len(key_nouns_adjs) >= 2:
            prefix = "ℹ️ Точной статьи по всем словам нет, но я собрал ответ из ближайших смысловых фрагментов:\n\n"
        relevant_texts = [main_fact]
        seen = {main_fact}
        top_score = hits[0][0]
        for score, mem, htag in hits[1:4]:
            if mem in seen:
                continue
            if score < 0.55 * top_score:
                continue
            subj_lems = article_subject_lemmas(mem)
            if subj_lems & q_key_set:
                relevant_texts.append(mem)
                seen.add(mem)
        synthesized = self.synthesizer.recombine_fact_response(key_nouns_adjs or query_lemmas, relevant_texts)
        topic_to_save = key_nouns_adjs or query_lemmas
        if topic_to_save:
            self.context_topic_lemmas = topic_to_save[:5]
        if synthesized:
            return f"{tag} • синтез фрагментов", f"{prefix}{synthesized}"
        return tag, f"{prefix}{first_person_rewrite(main_fact)}"

    def is_question(self, text):
        ct = text.strip().lower()
        starters = ("что", "какой", "какую", "какие", "как", "где", "кто", "кем", "чем", "расскажи", "напомни", "зачем", "почему", "а ", "давай", "подробнее", "сравни", "придумай", "пофантазируй", "представь", "сочини", "напиши")
        return ct.endswith("?") or ct.startswith(starters)

    def load_chat_history(self):
        if os.path.exists(history_file):
            try:
                with open(history_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def append_chat_history(self, u, a, badge=""):
        h = self.load_chat_history()
        h.append({
            "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "user": u, "ai": a, "badge": badge, "topic": self.context_topic_lemmas
        })
        with open(history_file, "w", encoding="utf-8") as f:
            json.dump(h[-300:], f, ensure_ascii=False, indent=2)

    def save_line(self, path, line):
        ex = []
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                ex = [l.strip() for l in f]
        if line not in ex:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
            return True
        return False

    def remove_line(self, path, line):
        if not os.path.exists(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip() != line]
        with open(path, "w", encoding="utf-8") as f:
            for l in lines:
                f.write(l + "\n")

    def export_pack(self, fp):
        facts = []
        if os.path.exists(public_file):
            with open(public_file, "r", encoding="utf-8") as f:
                facts = [l.strip() for l in f if l.strip()]
        with open(fp, "w", encoding="utf-8") as f:
            json.dump({"app": "MindAI Facts Pack", "facts": facts}, f, ensure_ascii=False, indent=2)
        return len(facts)

    def import_facts(self, fp):
        raw = None
        for enc in ("utf-8-sig", "utf-8", "cp1251"):
            try:
                with open(fp, "r", encoding=enc) as f:
                    raw = f.read()
                break
            except UnicodeDecodeError:
                continue
        if not raw:
            raise ValueError("Ошибка кодировки файла.")
        if fp.lower().endswith(".txt"):
            inc = [l.strip() for l in raw.splitlines() if len(l.strip()) > 3]
        else:
            data = json.loads(raw)
            inc = data["facts"] if isinstance(data, dict) and "facts" in data else list(data)
        added = sum(1 for f in inc if f and self.save_line(public_file, str(f).strip()))
        if added > 0:
            self.is_busy = True
            self.synthesizer.train(self.get_all_texts())
            self.is_busy = False
        return added, len(inc)

# ==========================================
# 5. ТЕМЫ И ИНТЕРФЕЙС
# ==========================================
PALETTES = {
    "dark": {
        "bg_main": "#0B1220", "bg_surface": "#0F172A", "bg_input": "#1B2742",
        "border": "#22304A", "accent": "#4F8CFF", "accent_hover": "#6B9FFF",
        "emerald": "#22C55E", "emerald_hover": "#16A34A", "teal": "#0D9488",
        "teal_hover": "#0F766E", "amber": "#F59E0B", "danger": "#EF4444",
        "text_main": "#F1F5F9", "text_muted": "#94A3B8", "text_dim": "#64748B",
        "chip_bg": "#17223B", "chip_hover": "#24324F",
        "bubble_user": "#1D3A6E", "bubble_user_border": "#2A4F8F",
        "bubble_ai": "#16233E", "bubble_ai_border": "#22314F",
        "badge_fact_bg": "#064E3B", "badge_fact_fg": "#34D399",
        "badge_story_bg": "#3B0764", "badge_story_fg": "#C4B5FD",
        "badge_other_bg": "#1E3A8A", "badge_other_fg": "#93C5FD",
        "scroll_bg": "#24324F", "scroll_trough": "#0F172A", "scroll_active": "#334155",
        "placeholder": "#64748B",
    },
    "light": {
        "bg_main": "#F3F5FA", "bg_surface": "#FFFFFF", "bg_input": "#FFFFFF",
        "border": "#DCE3EF", "accent": "#2563EB", "accent_hover": "#1D4ED8",
        "emerald": "#059669", "emerald_hover": "#047857", "teal": "#0F766E",
        "teal_hover": "#115E59", "amber": "#D97706", "danger": "#DC2626",
        "text_main": "#0F172A", "text_muted": "#64748B", "text_dim": "#94A3B8",
        "chip_bg": "#EEF2F8", "chip_hover": "#E2E8F0",
        "bubble_user": "#DBEAFE", "bubble_user_border": "#BFDBFE",
        "bubble_ai": "#FFFFFF", "bubble_ai_border": "#E2E8F0",
        "badge_fact_bg": "#D1FAE5", "badge_fact_fg": "#047857",
        "badge_story_bg": "#EDE9FE", "badge_story_fg": "#6D28D9",
        "badge_other_bg": "#DBEAFE", "badge_other_fg": "#1D4ED8",
        "scroll_bg": "#CBD5E1", "scroll_trough": "#F3F5FA", "scroll_active": "#94A3B8",
        "placeholder": "#94A3B8",
    }
}

class MindAIApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MindAI Studio — Локальный ИИ-движок")
        self.root.geometry("1120x760")
        self.root.minsize(980, 620)
        self.theme_name = self._load_theme()
        self.P = PALETTES[self.theme_name]
        self.root.configure(bg=self.P["bg_main"])
        self.messages = []
        self._btns = []
        self._msg_widgets = []
        self._resize_job = None
        self._ui_ready = False
        self._last_canvas_width = 0
        self._status_state = "amber"
        self._entry_focused = False
        self.placeholder_active = False
        self.placeholder_text = "Спроси что-нибудь или попроси придумать историю..."
        self._logo_photos = {}
        self.engine = DeepMindEngine()
        self._setup_ui()
        self.apply_theme()
        self._load_history_into_chat()
        self.root.update_idletasks()
        self.rebuild_all_messages(scroll_bottom=True)
        self._ui_ready = True
        _apply_window_icon(self.root, self.theme_name)
        _set_titlebar_theme(self.root, self.theme_name == "dark")
        self.root.after(100, lambda: _apply_window_icon(self.root, self.theme_name))
        self.root.after(150, lambda: _set_titlebar_theme(self.root, self.theme_name == "dark"))
        if self.engine.needs_training:
            self._status_state = "amber"
            self.status_dot.config(fg=self.P["amber"])
            self.append_sys_msg("⏳ Индексация смысловых фрагментов статей и эмбеддингов (1–2 сек)...")
            if self.engine.synthesizer.last_brain_issue:
                self.append_sys_msg(f"⚠️ Причина переобучения: {self.engine.synthesizer.last_brain_issue}")
            threading.Thread(target=self._initial_train_worker, daemon=True).start()
        else:
            self._set_status_ready()
            self.append_sys_msg("✨ MindAI готов. Задавай вопросы, проси историю или просто поболтай.")

    def _dpi_scale(self):
        try:
            return max(1.0, self.root.winfo_fpixels('1i') / 96.0)
        except Exception:
            return 1.0

    def _load_theme(self):
        if os.path.exists(ui_settings_file):
            try:
                with open(ui_settings_file, "r", encoding="utf-8") as f:
                    d = json.load(f)
                t = d.get("theme", "dark")
                return t if t in ("dark", "light") else "dark"
            except Exception:
                pass
        return "dark"

    def _save_theme(self):
        try:
            with open(ui_settings_file, "w", encoding="utf-8") as f:
                json.dump({"theme": self.theme_name}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def toggle_theme(self):
        self.theme_name = "light" if self.theme_name == "dark" else "dark"
        self._save_theme()
        self.apply_theme()
        _apply_window_icon(self.root, self.theme_name)
        _set_titlebar_theme(self.root, self.theme_name == "dark")
        if self._ui_ready:
            self.rebuild_all_messages(preserve_scroll=True, scroll_bottom=(len(self.messages) <= 1))

    def _style_for_role(self, role):
        P = self.P
        if role == "accent":
            return P["accent"], P["accent_hover"], "#FFFFFF"
        if role == "emerald":
            return P["emerald"], P["emerald_hover"], "#FFFFFF"
        if role == "teal":
            return P["teal"], P["teal_hover"], "#FFFFFF"
        if role == "muted":
            return P["chip_bg"], P["chip_hover"], P["text_muted"]
        if role == "theme":
            return P["chip_bg"], P["chip_hover"], P["text_main"]
        if role == "surface":
            return P["bg_surface"], P["chip_hover"], P["text_main"]
        return P["chip_bg"], P["chip_hover"], P["text_main"]

    def _apply_button_style(self, btn, role):
        normal, hover, fg = self._style_for_role(role)
        try:
            btn.config(bg=normal, fg=fg, activebackground=hover, activeforeground=fg,
                       highlightthickness=0, bd=0, relief=tk.FLAT)
            btn.bind("<Enter>", lambda e, b=btn, h=hover: b.config(bg=h))
            btn.bind("<Leave>", lambda e, b=btn, n=normal: b.config(bg=n))
        except tk.TclError:
            pass

    def _make_btn(self, parent, text, cmd, role, padx=10, pady=6, font_size=9):
        btn = tk.Button(parent, text=text, command=cmd, font=("Segoe UI", font_size, "bold"),
                        bd=0, relief=tk.FLAT, cursor="hand2", padx=padx, pady=pady, highlightthickness=0)
        self._btns.append((btn, role))
        self._apply_button_style(btn, role)
        return btn

    def _setup_ui(self):
        P = self.P
        self.header = tk.Frame(self.root, bg=P["bg_surface"])
        self.header.pack(fill=tk.X, side=tk.TOP)
        self.header.pack_propagate(True)
        self._header_frames = [self.header]
        left = tk.Frame(self.header, bg=P["bg_surface"])
        left.pack(side=tk.LEFT, padx=18, pady=(10, 12))
        self._header_frames.append(left)
        title_row = tk.Frame(left, bg=P["bg_surface"])
        title_row.pack(anchor="w")
        self._header_frames.append(title_row)
        scale = self._dpi_scale()
        logo_px = max(32, int(round(44 * scale)))
        self._logo_px = logo_px
        self._logo_photos = {}
        for th in ("dark", "light"):
            try:
                pth = make_header_logo_file(logo_px, th)
                self._logo_photos[th] = tk.PhotoImage(file=pth)
            except Exception:
                self._logo_photos[th] = None
        logo_photo = self._logo_photos.get(self.theme_name) or self._logo_photos.get("dark") or self._logo_photos.get("light")
        if logo_photo is not None:
            self.logo_lbl = tk.Label(title_row, image=logo_photo, bg=P["bg_surface"], bd=0)
            self.logo_lbl.pack(side=tk.LEFT, padx=(0, 10))
        else:
            self.logo_lbl = tk.Label(title_row, text="◈", font=("Segoe UI", 20, "bold"), bg=P["bg_surface"], fg=P["accent"])
            self.logo_lbl.pack(side=tk.LEFT, padx=(0, 8))
        self.title_lbl = tk.Label(title_row, text="MindAI", font=("Segoe UI", 18, "bold"), bg=P["bg_surface"], fg=P["text_main"])
        self.title_lbl.pack(side=tk.LEFT)
        self.studio_badge = tk.Label(title_row, text="STUDIO", font=("Segoe UI", 8, "bold"), bg=P["accent"], fg="#FFFFFF", padx=7, pady=2)
        self.studio_badge.pack(side=tk.LEFT, padx=(8, 0))
        self.subtitle_lbl = tk.Label(left, text="локальный ИИ-движок • синтез фактов, историй и диалог", font=("Segoe UI", 9), bg=P["bg_surface"], fg=P["text_muted"])
        self.subtitle_lbl.pack(anchor="w", pady=(2, 3))
        stat_row = tk.Frame(left, bg=P["bg_surface"])
        stat_row.pack(anchor="w")
        self._header_frames.append(stat_row)
        self.status_dot = tk.Label(stat_row, text="●", font=("Segoe UI", 9), bg=P["bg_surface"], fg=P["amber"])
        self.status_dot.pack(side=tk.LEFT)
        self.stats_lbl = tk.Label(stat_row, text="Индексация базы...", font=("Segoe UI", 9), bg=P["bg_surface"], fg=P["text_muted"])
        self.stats_lbl.pack(side=tk.LEFT, padx=(5, 0))
        right = tk.Frame(self.header, bg=P["bg_surface"])
        right.pack(side=tk.RIGHT, padx=16, pady=(12, 12))
        self._header_frames.append(right)
        self.theme_btn = self._make_btn(right, "☀ Светлая", self.toggle_theme, "theme", padx=10, pady=6)
        self.theme_btn.pack(side=tk.RIGHT, padx=(8, 0))
        self.clear_btn = self._make_btn(right, "✕ Очистить", self.clear_chat, "muted", padx=9)
        self.clear_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.forget_btn = self._make_btn(right, "－ Забыть", self.open_forget, "surface", padx=9)
        self.forget_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.mem_btn = self._make_btn(right, "☰ Память", self.show_mem, "surface", padx=9)
        self.mem_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.export_btn = self._make_btn(right, "↓ Экспорт", self.export_ui, "teal", padx=9)
        self.export_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.import_btn = self._make_btn(right, "＋ Импорт", self.import_facts_ui, "emerald", padx=9)
        self.import_btn.pack(side=tk.RIGHT, padx=(6, 0))
        self.header_divider = tk.Frame(self.root, bg=P["border"], height=1)
        self.header_divider.pack(fill=tk.X, side=tk.TOP)
        self.bottom_outer = tk.Frame(self.root, bg=P["bg_surface"], pady=12)
        self.bottom_outer.pack(fill=tk.X, side=tk.BOTTOM)
        self.input_box = tk.Frame(self.bottom_outer, bg=P["bg_input"], padx=14, pady=4,
                                  highlightthickness=1, highlightbackground=P["border"], highlightcolor=P["accent"])
        self.input_box.pack(fill=tk.X, padx=20)
        self.entry = tk.Entry(self.input_box, font=("Segoe UI", 12),
                              bg=P["bg_input"], fg=P["text_main"], insertbackground=P["text_main"],
                              relief=tk.FLAT, bd=0, highlightthickness=0)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8)
        self.entry.bind("<Return>", lambda e: self.send())
        self.entry.bind("<FocusIn>", self._on_entry_focus_in)
        self.entry.bind("<FocusOut>", self._on_entry_focus_out)
        self.entry.bind("<Key>", self._on_entry_key)
        self.entry.bind("<<Paste>>", self._on_entry_paste)
        self.send_btn = self._make_btn(self.input_box, "Отправить  ➤", self.send, "accent", padx=18, pady=8, font_size=10)
        self.send_btn.pack(side=tk.RIGHT, padx=(10, 0))
        self.chips_bar = tk.Frame(self.root, bg=P["bg_main"])
        self.chips_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=18, pady=(6, 10))
        self.chips_lbl = tk.Label(self.chips_bar, text="Попробуй:", font=("Segoe UI", 9), bg=P["bg_main"], fg=P["text_muted"])
        self.chips_lbl.pack(side=tk.LEFT, padx=(0, 8))
        sample_prompts = [
            "Что такое файл?",
            "Квантовый компьютер",
            "Как дела?",
            "История про робота",
            "Сюжет про звездолёт",
        ]
        for pr in sample_prompts:
            chip = self._make_btn(self.chips_bar, pr, lambda p=pr: self.send_preset(p), "chip", padx=9, pady=4, font_size=8)
            chip.pack(side=tk.LEFT, padx=(0, 5))
        self.bottom_divider = tk.Frame(self.root, bg=P["border"], height=1)
        self.bottom_divider.pack(fill=tk.X, side=tk.BOTTOM)
        self.chat_wrap = tk.Frame(self.root, bg=P["bg_main"])
        self.chat_wrap.pack(fill=tk.BOTH, expand=True)
        self.chat_canvas = tk.Canvas(self.chat_wrap, bg=P["bg_main"], highlightthickness=0, bd=0)
        self.vbar = tk.Scrollbar(self.chat_wrap, orient=tk.VERTICAL, command=self.chat_canvas.yview, width=10, bd=0, relief=tk.FLAT)
        self.chat_canvas.configure(yscrollcommand=self.vbar.set)
        self.vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chat_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.chat_inner = tk.Frame(self.chat_canvas, bg=P["bg_main"])
        self._chat_window_id = self.chat_canvas.create_window((0, 0), window=self.chat_inner, anchor="nw")
        self.chat_inner.bind("<Configure>", self._on_inner_configure)
        self.chat_canvas.bind("<Configure>", self._on_canvas_configure)
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self._show_placeholder()

    def apply_theme(self):
        self.P = PALETTES[self.theme_name]
        P = self.P
        self.root.configure(bg=P["bg_main"])
        for f in getattr(self, "_header_frames", []):
            try:
                f.config(bg=P["bg_surface"])
            except tk.TclError:
                pass
        self.header.config(bg=P["bg_surface"])
        if hasattr(self, "logo_lbl"):
            self.logo_lbl.config(bg=P["bg_surface"])
            photos = getattr(self, "_logo_photos", {}) or {}
            ph = photos.get(self.theme_name) or photos.get("dark") or photos.get("light")
            if ph is not None:
                try:
                    self.logo_lbl.config(image=ph)
                except Exception:
                    pass
        self.title_lbl.config(bg=P["bg_surface"], fg=P["text_main"])
        self.studio_badge.config(bg=P["accent"], fg="#FFFFFF")
        self.subtitle_lbl.config(bg=P["bg_surface"], fg=P["text_muted"])
        self.status_dot.config(bg=P["bg_surface"], fg=P[self._status_state])
        self.stats_lbl.config(bg=P["bg_surface"], fg=P["text_muted"])
        self.header_divider.config(bg=P["border"])
        self.bottom_outer.config(bg=P["bg_surface"])
        self.bottom_divider.config(bg=P["border"])
        self.input_box.config(bg=P["bg_input"],
                              highlightbackground=(P["accent"] if self._entry_focused else P["border"]),
                              highlightcolor=P["accent"])
        self.entry.config(bg=P["bg_input"],
                          fg=(P["placeholder"] if self.placeholder_active else P["text_main"]),
                          insertbackground=P["text_main"])
        self.chips_bar.config(bg=P["bg_main"])
        self.chips_lbl.config(bg=P["bg_main"], fg=P["text_muted"])
        self.chat_wrap.config(bg=P["bg_main"])
        self.chat_canvas.config(bg=P["bg_main"])
        self.chat_inner.config(bg=P["bg_main"])
        try:
            self.vbar.config(bg=P["scroll_bg"], troughcolor=P["scroll_trough"],
                             activebackground=P["scroll_active"], bd=0, relief=tk.FLAT,
                             highlightthickness=0, width=10)
        except Exception:
            pass
        alive = []
        for w, role in self._btns:
            try:
                if w.winfo_exists():
                    self._apply_button_style(w, role)
                    alive.append((w, role))
            except Exception:
                continue
        self._btns = alive
        if hasattr(self, "theme_btn"):
            self.theme_btn.config(text="☀ Светлая" if self.theme_name == "dark" else "☾ Тёмная")
        if self.placeholder_active:
            self.entry.config(fg=P["placeholder"])

    def _show_placeholder(self):
        if self.entry.get().strip() and not self.placeholder_active:
            return
        self.entry.delete(0, tk.END)
        self.entry.config(fg=self.P["placeholder"])
        self.entry.insert(0, self.placeholder_text)
        self.placeholder_active = True

    def _clear_placeholder(self):
        if self.placeholder_active:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=self.P["text_main"])
            self.placeholder_active = False

    def _on_entry_focus_in(self, event=None):
        self._entry_focused = True
        self.input_box.config(highlightbackground=self.P["accent"], highlightcolor=self.P["accent"])

    def _on_entry_focus_out(self, event=None):
        self._entry_focused = False
        self.input_box.config(highlightbackground=self.P["border"], highlightcolor=self.P["border"])
        if not self.entry.get().strip():
            self._show_placeholder()

    def _on_entry_key(self, event):
        if self.placeholder_active:
            if event.keysym in ("BackSpace", "Delete"):
                self._clear_placeholder()
                return "break"
            ch = getattr(event, "char", "")
            if ch and ch.isprintable():
                self._clear_placeholder()
        return None

    def _on_entry_paste(self, event=None):
        if self.placeholder_active:
            self._clear_placeholder()
        return None

    def _on_inner_configure(self, event=None):
        self.chat_canvas.configure(scrollregion=self.chat_canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        w = event.width
        try:
            self.chat_canvas.itemconfig(self._chat_window_id, width=w)
        except Exception:
            pass
        if not self._ui_ready:
            return
        if abs(w - self._last_canvas_width) > 6:
            self._last_canvas_width = w
            if self._resize_job is not None:
                try:
                    self.root.after_cancel(self._resize_job)
                except Exception:
                    pass
            self._resize_job = self.root.after(180, self._rebuild_on_resize)

    def _rebuild_on_resize(self):
        self._resize_job = None
        if self._ui_ready:
            self.rebuild_all_messages(preserve_scroll=True)

    def _on_mousewheel(self, event):
        w = self.root.winfo_containing(event.x_root, event.y_root)
        inside = False
        while w is not None:
            if w is self.chat_canvas or w is self.chat_inner or w is self.chat_wrap:
                inside = True
                break
            try:
                w = w.master
            except Exception:
                w = None
        if inside:
            delta = event.delta if getattr(event, "delta", 0) else 0
            if delta:
                self.chat_canvas.yview_scroll(int(-1 * (delta / 120)), "units")

    def _bubble_text_width(self):
        try:
            cw = self.chat_canvas.winfo_width()
        except Exception:
            cw = 840
        if cw <= 1:
            cw = 840
        return max(240, min(620, cw - 300))

    def _badge_colors(self, badge):
        P = self.P
        if "Творческий" in badge:
            return P["badge_story_bg"], P["badge_story_fg"]
        if "База" in badge:
            return P["badge_fact_bg"], P["badge_fact_fg"]
        return P["badge_other_bg"], P["badge_other_fg"]

    def _rounded_rect(self, canvas, x1, y1, x2, y2, radius=12, **kwargs):
        r = radius
        points = [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r,
            x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
            x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
        ]
        return canvas.create_polygon(points, smooth=True, splinesteps=24, **kwargs)

    def _render_sys(self, row, text):
        P = self.P
        lbl = tk.Label(row, text=text, bg=P["bg_main"], fg=P["amber"],
                       font=("Segoe UI", 9, "italic"), justify=tk.CENTER,
                       wraplength=max(320, self._bubble_text_width() + 180))
        lbl.pack(fill=tk.X, pady=2, padx=40)

    def _render_bubble_row(self, row, role, text, badge, time_str):
        P = self.P
        is_user = (role == "user")
        cont = tk.Frame(row, bg=P["bg_main"])
        if is_user:
            cont.pack(side=tk.RIGHT, padx=(120, 0))
        else:
            cont.pack(side=tk.LEFT, padx=(0, 120))
        meta = tk.Frame(cont, bg=P["bg_main"])
        meta.pack(fill=tk.X, pady=(0, 3))
        if is_user:
            tk.Label(meta, text=f"Ты  •  {time_str}", bg=P["bg_main"], fg=P["text_dim"], font=("Segoe UI", 8)).pack(side=tk.RIGHT)
        else:
            tk.Label(meta, text="◈ MindAI", bg=P["bg_main"], fg=P["emerald"], font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT)
            if badge:
                bbg, bfg = self._badge_colors(badge)
                tk.Label(meta, text=badge, bg=bbg, fg=bfg, font=("Segoe UI", 8, "bold"), padx=6, pady=1).pack(side=tk.LEFT, padx=(6, 0))
            tk.Label(meta, text=f"•  {time_str}", bg=P["bg_main"], fg=P["text_dim"], font=("Segoe UI", 8)).pack(side=tk.LEFT, padx=(6, 0))
        bubble_bg = P["bubble_user"] if is_user else P["bubble_ai"]
        bubble_border = P["bubble_user_border"] if is_user else P["bubble_ai_border"]
        wrap_w = self._bubble_text_width()
        canvas = tk.Canvas(cont, bg=P["bg_main"], highlightthickness=0, bd=0)
        text_id = canvas.create_text(16, 13, text=text, anchor="nw", width=wrap_w,
                                     fill=P["text_main"], font=("Segoe UI", 11))
        try:
            canvas.update_idletasks()
            bbox = canvas.bbox(text_id)
        except Exception:
            bbox = None
        if bbox:
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        else:
            tw = min(wrap_w, 12 * max(len(text), 10))
            th = 22
        w = max(64, int(tw) + 32)
        h = max(40, int(th) + 26)
        canvas.config(width=w, height=h)
        rect_id = self._rounded_rect(canvas, 1, 1, w - 1, h - 1, radius=14,
                                     fill=bubble_bg, outline=bubble_border, width=1)
        canvas.tag_lower(rect_id)
        canvas.pack(anchor="e" if is_user else "w", pady=(0, 2))

    def _render_one_message(self, msg):
        row = tk.Frame(self.chat_inner, bg=self.P["bg_main"])
        row.pack(fill=tk.X, padx=22, pady=4)
        self._msg_widgets.append(row)
        role = msg.get("role", "ai")
        text = msg.get("text", "")
        if role == "sys":
            self._render_sys(row, text)
        else:
            self._render_bubble_row(row, role, text, msg.get("badge", ""), msg.get("time", ""))

    def rebuild_all_messages(self, preserve_scroll=False, scroll_bottom=False):
        ypos = None
        if preserve_scroll:
            try:
                ypos = self.chat_canvas.yview()[0]
            except Exception:
                ypos = None
        for child in self.chat_inner.winfo_children():
            child.destroy()
        self._msg_widgets = []
        for msg in self.messages:
            self._render_one_message(msg)
        try:
            self.chat_inner.update_idletasks()
            self._on_inner_configure()
        except Exception:
            pass
        if scroll_bottom:
            self.chat_canvas.yview_moveto(1.0)
        elif preserve_scroll and ypos is not None:
            self.chat_canvas.yview_moveto(ypos)

    def add_message(self, role, text, badge="", time_str=None, scroll=True):
        if time_str is None:
            time_str = datetime.now().strftime("%H:%M")
        msg = {"role": role, "text": text, "badge": badge, "time": time_str}
        self.messages.append(msg)
        if len(self.messages) > 300:
            self.messages = self.messages[-300:]
        if self._ui_ready:
            self._render_one_message(msg)
            try:
                self.chat_inner.update_idletasks()
                self._on_inner_configure()
            except Exception:
                pass
            if scroll:
                self.chat_canvas.yview_moveto(1.0)

    def _load_history_into_chat(self):
        try:
            past = self.engine.load_chat_history()
        except Exception:
            past = []
        for item in past[-40:]:
            t = item.get("time", "")
            hm = t[-5:] if len(t) >= 5 else t
            u = item.get("user", "")
            a = item.get("ai", "")
            if u:
                self.messages.append({"role": "user", "text": u, "badge": "", "time": hm})
            if a:
                self.messages.append({"role": "ai", "text": a, "badge": item.get("badge", ""), "time": hm})
        if len(self.messages) > 80:
            self.messages = self.messages[-80:]

    def _set_status_ready(self):
        self._status_state = "emerald"
        self.status_dot.config(fg=self.P["emerald"])
        n_blocks = len(self.engine.synthesizer.clauses) if self.engine.synthesizer.trained else 0
        n_vocab = len(self.engine.synthesizer.vocab) if self.engine.synthesizer.trained else 0
        self.stats_lbl.config(text=f"Активен • {n_blocks} смысловых блоков • {n_vocab} лемм")

    def append_sys_msg(self, text):
        self.add_message("sys", text, scroll=True)

    def _initial_train_worker(self):
        try:
            texts = self.engine.get_all_texts()
            self.engine.synthesizer.train(texts)
            self.engine.is_busy = False
            self.root.after(0, lambda: [
                self._set_status_ready(),
                self.append_sys_msg("✨ Индексация завершена. Задавай вопросы по базе или проси придумать историю.")
            ])
        except Exception:
            self.engine.is_busy = False
            err_msg = traceback.format_exc()
            self.root.after(0, lambda: messagebox.showerror("Ошибка обучения", f"Не удалось проиндексировать базу:\n{err_msg}"))

    def clear_chat(self):
        self.messages = []
        self.rebuild_all_messages(scroll_bottom=True)
        self.append_sys_msg("История окна очищена.")

    def send_preset(self, prompt_text):
        self._clear_placeholder()
        self.entry.delete(0, tk.END)
        self.entry.insert(0, prompt_text)
        self.entry.config(fg=self.P["text_main"])
        self.send()

    def send(self):
        if self.placeholder_active:
            self.entry.focus_set()
            return
        txt = self.entry.get().strip()
        if not txt:
            return
        self.entry.delete(0, tk.END)
        self.add_message("user", txt)
        intents, remainder = detect_smalltalk(txt)
        utok = set(clean_words(txt))
        is_personal = (not self.engine.is_question(txt)) and bool(utok & {"я", "меня", "мне", "мой", "моя", "моё", "мои", "мы", "наш"})
        if is_personal and not intents:
            self.engine.save_line(private_file, txt)
        low = txt.lower()
        story_strong = ("истор", "сюжет", "сказк", "рассказ", "пофантаз", "сочини", "представь", "придумай")
        story_weak = ("напиши",)
        is_story = (
            any(w in low for w in story_strong)
            or (any(w in low for w in story_weak) and any(w in low for w in ("истор", "сюжет", "сказк", "рассказ")))
        )
        query_source = remainder if intents else txt
        q_lemmas = []
        for w in clean_words(query_source):
            if w in QUERY_STOP_WORDS or w in PRONOUNS:
                continue
            lem = get_lemma(w)
            if lem in QUERY_STOP_WORDS or lem in PRONOUNS:
                continue
            if lem not in q_lemmas:
                q_lemmas.append(lem)
        q_lemmas = expand_synonyms(q_lemmas)
        if is_story and not (intents and all(i in ("thanks", "farewell", "greeting", "how_are_you") for i in intents)):
            story_topic = q_lemmas or (self.engine.valid_context_topic() or []) or ["космос"]
            badge, ans = self.engine.generate_response(query_lemmas=story_topic, is_story=True)
        elif ("more_detail" in intents or "more_any" in intents) and not is_story:
            mode = "more_detail" if "more_detail" in intents else "more_any"
            target_topic = q_lemmas if q_lemmas else (self.engine.valid_context_topic() or [])
            badge, ans, _ = self.engine.expand_topic_response(target_topic, mode=mode)
        elif q_lemmas:
            badge, ans = self.engine.generate_response(query_lemmas=q_lemmas, is_story=False)
        elif intents:
            badge, ans = self.engine.smalltalk_response(intents, txt)
        elif self.engine.context_topic_lemmas:
            badge, ans, _ = self.engine.expand_topic_response(
                self.engine.valid_context_topic() or [], mode="more_any"
            )
        else:
            badge, ans = "Диалог", self.engine._synthesize_smalltalk("unknown")
        self.engine.last_response_text = ans
        self.add_message("ai", ans, badge)
        self.engine.append_chat_history(txt, ans, badge)

    def export_ui(self):
        fp = filedialog.asksaveasfilename(defaultextension=".json", initialfile="MindAI_Facts.json", filetypes=[("JSON", "*.json")])
        if fp:
            messagebox.showinfo("Экспорт", f"Выгружено фактов: {self.engine.export_pack(fp)}")

    def import_facts_ui(self):
        fp = filedialog.askopenfilename(title="Загрузить ФАКТЫ в базу знаний", filetypes=[("Базы (*.txt; *.json)", "*.txt *.json")])
        if not fp:
            return
        self.append_sys_msg(f"📥 Импортирую факты из «{os.path.basename(fp)}» и обновляю смысловой индекс...")
        def work():
            try:
                added, tot = self.engine.import_facts(fp)
                self.root.after(0, lambda: [
                    self._set_status_ready(),
                    self.append_sys_msg(f"✅ Готово! Добавлено новых фактов: {added} из {tot}.")
                ])
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def _styled_scrolled_text(self, parent, font=("Segoe UI", 10)):
        P = self.P
        wrap_frame = tk.Frame(parent, bg=P["bg_surface"], highlightthickness=1, highlightbackground=P["border"])
        txt = tk.Text(wrap_frame, wrap=tk.WORD, font=font,
                      bg=P["bg_surface"], fg=P["text_main"], bd=0,
                      highlightthickness=0, padx=16, pady=14,
                      insertbackground=P["text_main"])
        sb = tk.Scrollbar(wrap_frame, orient=tk.VERTICAL, command=txt.yview,
                          width=10, bd=0, relief=tk.FLAT, highlightthickness=0,
                          bg=P["scroll_bg"], troughcolor=P["scroll_trough"],
                          activebackground=P["scroll_active"])
        txt.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        txt.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        return wrap_frame, txt, sb

    def show_mem(self):
        P = self.P
        win = tk.Toplevel(self.root)
        win.title("Память MindAI")
        win.geometry("700x520")
        win.configure(bg=P["bg_main"])
        _apply_window_icon(win, self.theme_name)
        win.after(30, lambda w=win: _set_titlebar_theme(w, self.theme_name == "dark"))
        wrap_frame, box, sb = self._styled_scrolled_text(win, font=("Segoe UI", 10))
        wrap_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        priv = open(private_file, encoding="utf-8").read().strip() if os.path.exists(private_file) else "Пусто."
        pub = open(public_file, encoding="utf-8").read().strip() if os.path.exists(public_file) else "Пусто."
        box.insert(tk.END, f"=== ЛИЧНАЯ ПАМЯТЬ ===\n{priv}\n\n=== БАЗА ЗНАНИЙ (knowledge.txt) ===\n{pub}")
        box.config(state=tk.DISABLED)

    def open_forget(self):
        P = self.P
        entries = [(p, t, l.strip()) for p, t in [(private_file, "Личное"), (public_file, "Факты")] if os.path.exists(p) for l in open(p, encoding="utf-8") if l.strip()]
        if not entries:
            messagebox.showinfo("Память", "Записей для удаления нет.")
            return
        win = tk.Toplevel(self.root)
        win.title("Управление памятью — удалить запись")
        win.geometry("620x450")
        win.configure(bg=P["bg_main"])
        _apply_window_icon(win, self.theme_name)
        win.after(30, lambda w=win: _set_titlebar_theme(w, self.theme_name == "dark"))
        list_wrap = tk.Frame(win, bg=P["bg_surface"], highlightthickness=1, highlightbackground=P["border"])
        list_wrap.pack(fill=tk.BOTH, expand=True, padx=16, pady=16)
        lb = tk.Listbox(list_wrap, font=("Segoe UI", 10),
                        bg=P["bg_surface"], fg=P["text_main"], bd=0,
                        highlightthickness=0,
                        selectbackground=P["accent"], selectforeground="#FFFFFF",
                        activestyle="none")
        sb = tk.Scrollbar(list_wrap, orient=tk.VERTICAL, command=lb.yview,
                          width=10, bd=0, relief=tk.FLAT, highlightthickness=0,
                          bg=P["scroll_bg"], troughcolor=P["scroll_trough"],
                          activebackground=P["scroll_active"])
        lb.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        lb.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        for _, t, txt in entries:
            lb.insert(tk.END, f"[{t}] {txt}")
        def del_sel():
            if lb.curselection():
                p, t, txt = entries[lb.curselection()[0]]
                self.engine.remove_line(p, txt)
                self.append_sys_msg(f"🗑️ Удалено из базы: {txt}")
                win.destroy()
        btn = self._make_btn(win, "Удалить выбранную запись", del_sel, "accent", padx=16, pady=9)
        btn.pack(fill=tk.X, padx=16, pady=(0, 16))

if __name__ == "__main__":
    enable_windows_dpi_awareness()
    root = tk.Tk()
    app = MindAIApp(root)
    root.mainloop()