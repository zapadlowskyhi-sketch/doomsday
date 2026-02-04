import ctypes
import psutil
import win32gui
import win32process
import win32con
import time
import threading
import tkinter as tk

# ================= НАСТРОЙКИ =================
PROCESS_NAME = "doomsday.exe"
MARGIN = 10
CHECK_INTERVAL = 0.3
# =============================================

WIN_W = None
WIN_H = None
layout_mode = "grid"
monitoring_enabled = False

log_box = None
gui_ready = False
monitor_btn = None
size_initialized = False


# ---------- SYSTEM ----------

def get_screen_size():
    user32 = ctypes.windll.user32
    user32.SetProcessDPIAware()
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def get_doomsday_windows():
    hwnds = []

    def enum_cb(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if psutil.Process(pid).name().lower() == PROCESS_NAME.lower():
                hwnds.append(hwnd)
        except Exception:
            pass

    win32gui.EnumWindows(enum_cb, None)
    return hwnds


def init_window_size_from_existing():
    """Берём размер первого найденного окна и используем его как стартовый"""
    global WIN_W, WIN_H, size_initialized

    hwnds = get_doomsday_windows()
    if not hwnds:
        return

    l, t, r, b = win32gui.GetWindowRect(hwnds[0])
    WIN_W = r - l
    WIN_H = b - t
    size_initialized = True
    log(f"📏 Текущий размер окна: {WIN_W}x{WIN_H}")


def enforce_window_size(hwnd):
    if WIN_W is None or WIN_H is None:
        return

    try:
        l, t, r, b = win32gui.GetWindowRect(hwnd)
        if (r - l) != WIN_W or (b - t) != WIN_H:
            win32gui.MoveWindow(hwnd, l, t, WIN_W, WIN_H, True)
    except Exception:
        pass


# ---------- ARRANGE ----------

def arrange_windows():
    global size_initialized

    hwnds = get_doomsday_windows()
    if not hwnds:
        log("❌ Окна не найдены")
        return

    if not size_initialized:
        init_window_size_from_existing()

    screen_w, screen_h = get_screen_size()

    if layout_mode == "grid":
        cols = max(1, screen_w // (WIN_W + MARGIN))
        x = y = col = 0

        for hwnd in hwnds:
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.MoveWindow(hwnd, x, y, WIN_W, WIN_H, True)
            col += 1
            x += WIN_W + MARGIN
            if col >= cols:
                col = 0
                x = 0
                y += WIN_H + MARGIN

        log(f"🧱 Сетка | {WIN_W}x{WIN_H}")

    else:
        x = (screen_w - WIN_W) // 2
        y = (screen_h - WIN_H) // 2

        for hwnd in hwnds:
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            win32gui.MoveWindow(hwnd, x, y, WIN_W, WIN_H, True)

        log(f"🎯 Центр (наложение) | {WIN_W}x{WIN_H}")


# ---------- MONITOR ----------

def monitor_loop():
    global monitoring_enabled
    log("👁 Мониторинг включён")
    while monitoring_enabled:
        for hwnd in get_doomsday_windows():
            enforce_window_size(hwnd)
        time.sleep(CHECK_INTERVAL)
    log("⏹ Мониторинг выключен")


def toggle_monitor():
    global monitoring_enabled

    if monitoring_enabled:
        monitoring_enabled = False
        monitor_btn.config(text="▶ Включить мониторинг", bg=BTN_ON)
    else:
        monitoring_enabled = True
        threading.Thread(target=monitor_loop, daemon=True).start()
        monitor_btn.config(text="⏹ Остановить мониторинг", bg=BTN_OFF)


# ---------- GUI HELPERS ----------

def log(text):
    if not gui_ready or log_box is None:
        return
    log_box.insert(tk.END, text + "\n")
    log_box.see(tk.END)


def set_size(w, h, btn):
    global WIN_W, WIN_H, size_initialized
    WIN_W, WIN_H = w, h
    size_initialized = True

    for b in size_buttons:
        b.config(bg=BTN_BG)
    btn.config(bg=BTN_ACTIVE)

    log(f"📐 Размер установлен: {w}x{h}")
    arrange_windows()


def set_layout(mode, btn):
    global layout_mode
    layout_mode = mode

    for b in layout_buttons:
        b.config(bg=BTN_BG)
    btn.config(bg=BTN_ACTIVE)

    log(f"📦 Режим: {mode}")
    arrange_windows()


# ---------- THEME ----------

BG = "#1e1e1e"
FG = "#dcdcdc"

BTN_BG = "#2d2d30"
BTN_ACTIVE = "#007acc"
BTN_ON = "#107c10"
BTN_OFF = "#a4262c"

LOG_BG = "#111111"


# ---------- GUI ----------

root = tk.Tk()
root.title("Doomsday Window Manager")
root.configure(bg=BG)
root.resizable(False, False)

def on_close():
    global monitoring_enabled
    monitoring_enabled = False
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)


# ---------- SIZE ----------

tk.Label(root, text="Размер окна", bg=BG, fg=FG,
         font=("Segoe UI", 10, "bold")).pack(pady=(10, 4))

size_frame = tk.Frame(root, bg=BG)
size_frame.pack()

size_buttons = []
sizes = [(300, 200), (640, 480), (800, 600), (1152, 864)]

for w, h in sizes:
    btn = tk.Button(
        size_frame,
        text=f"{w} × {h}",
        bg=BTN_BG,
        fg=FG,
        width=14,
        relief="flat"
    )
    btn.pack(side="left", padx=5)
    size_buttons.append(btn)

for btn, (w, h) in zip(size_buttons, sizes):
    btn.config(command=lambda w=w, h=h, b=btn: set_size(w, h, b))


# ---------- LAYOUT ----------

tk.Label(root, text="Расстановка", bg=BG, fg=FG,
         font=("Segoe UI", 10, "bold")).pack(pady=(12, 4))

layout_frame = tk.Frame(root, bg=BG)
layout_frame.pack()

layout_buttons = []

btn_grid = tk.Button(
    layout_frame, text="🧱 Сетка",
    bg=BTN_ACTIVE, fg=FG, width=14,
    relief="flat",
    command=lambda: set_layout("grid", btn_grid)
)
btn_center = tk.Button(
    layout_frame, text="🎯 Центр",
    bg=BTN_BG, fg=FG, width=14,
    relief="flat",
    command=lambda: set_layout("center", btn_center)
)

btn_grid.pack(side="left", padx=5)
btn_center.pack(side="left", padx=5)
layout_buttons.extend([btn_grid, btn_center])


# ---------- MONITOR ----------

monitor_btn = tk.Button(
    root,
    text="▶ Включить мониторинг",
    bg=BTN_ON,
    fg=FG,
    relief="flat",
    height=2,
    command=toggle_monitor
)
monitor_btn.pack(fill="x", padx=15, pady=(15, 10))


# ---------- LOG ----------

log_box = tk.Text(
    root,
    height=7,
    bg=LOG_BG,
    fg=FG,
    insertbackground=FG,
    relief="flat"
)
log_box.pack(fill="both", padx=15, pady=(0, 12))

gui_ready = True
log("🟢 Готово к работе")

root.mainloop()
