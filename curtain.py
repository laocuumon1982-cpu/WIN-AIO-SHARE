"""Win AIO by Duy Anh - v7.5: MÀN ĐEN MÁY KHÁCH (chuyển từ dự án Maintenance Curtain - AutoHotkey sang Python, chạy ngay trong Win AIO)

- Khi BẬT: phủ màn ĐEN phía MÁY KHÁCH, khóa phím + chuột VẬT LÝ của khách, cho input từ xa
  (UltraViewer / TeamViewer / AnyDesk / RustDesk...) đi qua => kỹ thuật viên vẫn thao tác.
- Lớp phủ dùng WDA_EXCLUDEFROMCAPTURE: khách thấy đen, người remote thấy desktop thật (Win 10 2004+).
- Mở khóa bằng tổ hợp bí mật (mặc định Shift+A ×5) - nhận ở CẢ 2 phía.
- AN TOÀN: tự mở sau thời gian tối đa / khi mất thao tác từ xa; tắt Win AIO (kể cả crash) là Windows tự gỡ hook;
  taskbar / con trỏ / loa được khôi phục ngay cả khi lần trước tool bị tắt ngang (file trạng thái).
Tất cả chạy trong 1 luồng riêng có vòng lặp thông điệp (hook bàn phím/chuột cấp thấp cần như vậy).
"""
import collections
import ctypes
import json
import os
import threading
import time
from ctypes import wintypes
from pathlib import Path

IS_WIN = os.name == "nt"

DEF = {"Template": "1. Bảo trì tiêu chuẩn", "Title": "ĐANG BẢO TRÌ HỆ THỐNG - VUI LÒNG KHÔNG TẮT MÁY",
       "Subtitle": "Kỹ thuật viên đang xử lý từ xa, vui lòng không chạm vào máy.", "LogoPath": "", "Progress": 0,
       "UnlockHotkey": "+a", "PressCount": 5, "BlockKeyboard": True, "BlockMouse": True, "MuteSpeakers": True,
       "HideCursor": True, "PreventSleep": True, "ExcludeFromCapture": True, "HideTaskbar": True, "DdcBrightness": False,
       "PureBlack": False, "AutoProgress": False, "AutoRestoreMinutes": 120, "TechIdleSeconds": 180}
TEMPLATES = {
    "1. Bảo trì tiêu chuẩn": ("ĐANG BẢO TRÌ HỆ THỐNG - VUI LÒNG KHÔNG TẮT MÁY", "Kỹ thuật viên đang xử lý từ xa, vui lòng không chạm vào máy."),
    "2. Cập nhật / đồng bộ": ("HỆ THỐNG ĐANG CẬP NHẬT", "Đang đồng bộ dữ liệu, quá trình có thể mất vài phút..."),
    "3. Quét & tối ưu": ("ĐANG QUÉT & TỐI ƯU HỆ THỐNG", "Vui lòng giữ nguyên trạng thái máy cho tới khi hoàn tất."),
    "4. Trống (chỉ màn đen)": ("", ""),
}

WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
LLKHF_INJECTED, LLMHF_INJECTED = 0x10, 0x01
WS_POPUP, WS_EX_TOPMOST, WS_EX_TOOLWINDOW = 0x80000000, 0x8, 0x80
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_NOACTIVATE = 0x80000, 0x20, 0x08000000
WM_PAINT, WM_TIMER, WM_DESTROY, WM_ERASEBKGND, WM_APP = 0x0F, 0x113, 0x02, 0x14, 0x8000
M_STOP, M_REPAINT = WM_APP + 1, WM_APP + 2
ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2
WDA_EXCLUDEFROMCAPTURE = 0x11
CURSOR_IDS = [32512, 32513, 32514, 32515, 32516, 32631, 32642, 32643, 32644, 32645, 32646, 32648, 32649, 32650, 32651]
MODS = {0x11: "c", 0xA2: "c", 0xA3: "c", 0x12: "a", 0xA4: "a", 0xA5: "a", 0x10: "s", 0xA0: "s", 0xA1: "s", 0x5B: "w", 0x5C: "w"}
NAMED = {"space": 0x20, "enter": 0x0D, "esc": 0x1B, "escape": 0x1B, "tab": 0x09, "insert": 0x2D, "delete": 0x2E, "home": 0x24,
         "end": 0x23, "pgup": 0x21, "pgdn": 0x22, "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27, "pause": 0x13,
         "scrolllock": 0x91, "printscreen": 0x2C, "numlock": 0x90, "backspace": 0x08}


def parse_hotkey(hk):
    """'+a' / '^!+F12' -> ({'c','a','s','w'}, vk) - cú pháp giống AutoHotkey của bản Maintenance Curtain."""
    hk, mods, i = (hk or "").strip(), set(), 0
    while i < len(hk) and hk[i] in "^!+#":
        mods.add({"^": "c", "!": "a", "+": "s", "#": "w"}[hk[i]])
        i += 1
    k = hk[i:].strip()
    vk = 0
    if len(k) == 1 and k.upper().isalnum():
        vk = ord(k.upper())
    elif k.upper().startswith("F") and k[1:].isdigit() and 1 <= int(k[1:]) <= 24:
        vk = 0x70 + int(k[1:]) - 1
    else:
        vk = NAMED.get(k.lower(), 0)
    return mods, vk


def human_hotkey(hk):
    mods, _vk = parse_hotkey(hk)
    k = (hk or "").lstrip("^!+#")
    return " + ".join([n for c, n in (("c", "Ctrl"), ("a", "Alt"), ("s", "Shift"), ("w", "Win")) if c in mods] + [k.upper() if len(k) == 1 else k])


# ---------------------------------------------------------------- Win32 (chỉ nạp trên Windows)
if IS_WIN:
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    g32 = ctypes.WinDLL("gdi32", use_last_error=True)
    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    MONENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)
    ENUMWNDPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                    ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE),
                    ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL), ("rcPaint", wintypes.RECT), ("fRestore", wintypes.BOOL),
                    ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_byte * 32)]

    for fn, res, args in (
        ("SetWindowsHookExW", wintypes.HHOOK, [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]),
        ("CallNextHookEx", LRESULT, [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]),
        ("UnhookWindowsHookEx", wintypes.BOOL, [wintypes.HHOOK]),
        ("GetMessageW", wintypes.BOOL, [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]),
        ("TranslateMessage", wintypes.BOOL, [ctypes.POINTER(wintypes.MSG)]),
        ("DispatchMessageW", LRESULT, [ctypes.POINTER(wintypes.MSG)]),
        ("PostThreadMessageW", wintypes.BOOL, [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
        ("DefWindowProcW", LRESULT, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
        ("RegisterClassW", wintypes.ATOM, [ctypes.POINTER(WNDCLASSW)]),
        ("CreateWindowExW", wintypes.HWND, [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                                            ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]),
        ("DestroyWindow", wintypes.BOOL, [wintypes.HWND]),
        ("ShowWindow", wintypes.BOOL, [wintypes.HWND, ctypes.c_int]),
        ("SetWindowPos", wintypes.BOOL, [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]),
        ("SetLayeredWindowAttributes", wintypes.BOOL, [wintypes.HWND, wintypes.COLORREF, ctypes.c_ubyte, wintypes.DWORD]),
        ("SetWindowDisplayAffinity", wintypes.BOOL, [wintypes.HWND, wintypes.DWORD]),
        ("BeginPaint", wintypes.HDC, [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]),
        ("EndPaint", wintypes.BOOL, [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]),
        ("InvalidateRect", wintypes.BOOL, [wintypes.HWND, ctypes.c_void_p, wintypes.BOOL]),
        ("FillRect", ctypes.c_int, [wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.HBRUSH]),
        ("DrawTextW", ctypes.c_int, [wintypes.HDC, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.RECT), wintypes.UINT]),
        ("GetSystemMetrics", ctypes.c_int, [ctypes.c_int]),
        ("EnumDisplayMonitors", wintypes.BOOL, [wintypes.HDC, ctypes.c_void_p, MONENUMPROC, wintypes.LPARAM]),
        ("SetTimer", ctypes.c_size_t, [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]),
        ("FindWindowW", wintypes.HWND, [wintypes.LPCWSTR, wintypes.LPCWSTR]),
        ("EnumWindows", wintypes.BOOL, [ENUMWNDPROC, wintypes.LPARAM]),
        ("GetClassNameW", ctypes.c_int, [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]),
        ("CreateCursor", wintypes.HANDLE, [wintypes.HINSTANCE, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]),
        ("CopyIcon", wintypes.HICON, [wintypes.HICON]),
        ("SetSystemCursor", wintypes.BOOL, [wintypes.HANDLE, wintypes.DWORD]),
        ("DestroyCursor", wintypes.BOOL, [wintypes.HANDLE]),
        ("SystemParametersInfoW", wintypes.BOOL, [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]),
        ("MonitorFromPoint", wintypes.HMONITOR, [wintypes.POINT, wintypes.DWORD]),
    ):
        f = getattr(u32, fn)
        f.restype, f.argtypes = res, args
    k32.GetModuleHandleW.restype, k32.GetModuleHandleW.argtypes = wintypes.HMODULE, [wintypes.LPCWSTR]
    k32.GetCurrentThreadId.restype = wintypes.DWORD
    k32.SetThreadExecutionState.restype, k32.SetThreadExecutionState.argtypes = wintypes.DWORD, [wintypes.DWORD]
    for fn, res, args in (
        ("CreateSolidBrush", wintypes.HBRUSH, [wintypes.COLORREF]), ("DeleteObject", wintypes.BOOL, [wintypes.HGDIOBJ]),
        ("SelectObject", wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]), ("SetTextColor", wintypes.COLORREF, [wintypes.HDC, wintypes.COLORREF]),
        ("SetBkMode", ctypes.c_int, [wintypes.HDC, ctypes.c_int]), ("GetDeviceCaps", ctypes.c_int, [wintypes.HDC, ctypes.c_int]),
        ("CreateFontW", wintypes.HFONT, [ctypes.c_int] * 5 + [wintypes.DWORD] * 8 + [wintypes.LPCWSTR]),
    ):
        f = getattr(g32, fn)
        f.restype, f.argtypes = res, args


def _rgb(h):
    h = h.lstrip("#")
    return int(h[4:6], 16) << 16 | int(h[2:4], 16) << 8 | int(h[0:2], 16)


# ---------------------------------------------------------------- loa (Core Audio qua COM, không cần thư viện ngoài)
def _guid(s):
    import uuid
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)


def _vcall(obj, idx, *args, types=()):
    vt = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
    return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(vt[idx])(obj, *args)


def _endpoint_volume():
    ctypes.windll.ole32.CoInitializeEx(None, 2)        # luồng đã khởi tạo COM kiểu khác thì bỏ qua lỗi
    ole = ctypes.OleDLL("ole32")
    enum = ctypes.c_void_p()
    ole.CoCreateInstance(ctypes.byref(_guid("BCDE0395-E52F-467C-8E3D-C4579291692E")), None, 23,
                         ctypes.byref(_guid("A95664D2-9614-4F35-A746-DE8DB63617E6")), ctypes.byref(enum))
    dev = ctypes.c_void_p()
    _vcall(enum, 4, 0, 1, ctypes.byref(dev), types=(ctypes.c_int, ctypes.c_int, ctypes.c_void_p))     # GetDefaultAudioEndpoint(eRender, eMultimedia)
    vol = ctypes.c_void_p()
    _vcall(dev, 3, ctypes.byref(_guid("5CDF2C82-841E-4546-9722-0CF74078229A")), 23, None, ctypes.byref(vol),
           types=(ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p))                   # Activate(IAudioEndpointVolume)
    for o in (dev, enum):
        _vcall(o, 2)                                                                                     # Release
    return vol


def get_mute():
    v = _endpoint_volume()
    b = wintypes.BOOL()
    _vcall(v, 15, ctypes.byref(b), types=(ctypes.c_void_p,))
    _vcall(v, 2)
    return bool(b.value)


def set_mute(on):
    v = _endpoint_volume()
    _vcall(v, 14, bool(on), None, types=(wintypes.BOOL, ctypes.c_void_p))
    _vcall(v, 2)


# ---------------------------------------------------------------- các tiện ích khôi phục
def _taskbars():
    out = []
    if not IS_WIN:
        return out
    h = u32.FindWindowW("Shell_TrayWnd", None)
    if h:
        out.append(h)

    def cb(hwnd, _):
        buf = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(hwnd, buf, 64)
        if buf.value == "Shell_SecondaryTrayWnd":
            out.append(hwnd)
        return True
    u32.EnumWindows(ENUMWNDPROC(cb), 0)
    return out


def show_taskbar(show):
    for h in _taskbars():
        u32.ShowWindow(h, 5 if show else 0)


def restore_cursors():
    u32.SystemParametersInfoW(0x0057, 0, None, 0)        # SPI_SETCURSORS: nạp lại bộ con trỏ của Windows


def hide_cursors():
    andm, xorm = (ctypes.c_ubyte * 128)(*([0xFF] * 128)), (ctypes.c_ubyte * 128)()
    h = u32.CreateCursor(None, 0, 0, 32, 32, andm, xorm)
    if not h:
        return False
    for i in CURSOR_IDS:
        u32.SetSystemCursor(u32.CopyIcon(h), i)
    u32.DestroyCursor(h)
    return True


# ---------------------------------------------------------------- DDC-CI: hạ đèn nền màn hình chính
class _PHYS(ctypes.Structure):
    _fields_ = [("h", wintypes.HANDLE), ("desc", wintypes.WCHAR * 128)]


def _dxva():
    dx = ctypes.WinDLL("dxva2")
    H, D = wintypes.HANDLE, wintypes.DWORD
    for fn, args in (("GetNumberOfPhysicalMonitorsFromHMONITOR", [H, ctypes.POINTER(D)]), ("GetPhysicalMonitorsFromHMONITOR", [H, D, ctypes.c_void_p]),
                     ("GetMonitorBrightness", [H, ctypes.POINTER(D), ctypes.POINTER(D), ctypes.POINTER(D)]), ("SetMonitorBrightness", [H, D]),
                     ("DestroyPhysicalMonitor", [H])):
        f = getattr(dx, fn)
        f.restype, f.argtypes = wintypes.BOOL, args
    return dx


def ddc_dim():
    dx = _dxva()
    hmon = u32.MonitorFromPoint(wintypes.POINT(0, 0), 1)
    n = wintypes.DWORD()
    if not dx.GetNumberOfPhysicalMonitorsFromHMONITOR(hmon, ctypes.byref(n)) or n.value < 1:
        return None
    arr = (_PHYS * n.value)()
    if not dx.GetPhysicalMonitorsFromHMONITOR(hmon, n.value, arr):
        return None
    h = arr[0].h
    mn, cur, mx = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
    if dx.GetMonitorBrightness(h, ctypes.byref(mn), ctypes.byref(cur), ctypes.byref(mx)):
        dx.SetMonitorBrightness(h, mn.value)
        return (h, cur.value)
    dx.DestroyPhysicalMonitor(h)
    return None


def ddc_restore(saved):
    if saved:
        dx = _dxva()
        dx.SetMonitorBrightness(saved[0], saved[1])
        dx.DestroyPhysicalMonitor(saved[0])


# ================================================================ MÀN ĐEN
class Curtain:
    def __init__(self, data_dir, log=None, on_change=None):
        self.data = Path(data_dir)
        self.state_f = self.data / "curtain_state.json"
        self.log_f = self.data / "curtain.log"
        self.cfg = dict(DEF)
        self.ext_log = log
        self.on_change = on_change          # gọi khi bật / tắt (Win AIO thu nhỏ / hiện lại cửa sổ)
        self.lines = collections.deque(maxlen=60)
        self.active = False
        self.tid = 0
        self.th = None
        self.blocked = 0
        self.t_on = self.t_inj = 0.0
        self.unlock_n, self.unlock_t = 0, 0.0
        self.down = set()
        self.mods, self.vk = {"s"}, 0x41
        self.prog = 0
        self.preview_until = 0
        self._keep = []                     # giữ callback khỏi bị dọn rác

    # ---------- nhật ký
    def log(self, msg, lvl="dim"):
        line = time.strftime("%H:%M:%S") + "  " + msg
        self.lines.append(line)
        try:
            with open(self.log_f, "a", encoding="utf-8") as f:
                f.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + msg + "\n")
        except OSError:
            pass
        if self.ext_log:
            try:
                self.ext_log("⬛ Màn đen: " + msg, lvl)
            except Exception:               # noqa: BLE001
                pass

    def status(self):
        now = time.time()
        mx, idle = int(self.cfg.get("AutoRestoreMinutes") or 0), int(self.cfg.get("TechIdleSeconds") or 0)
        return {"active": self.active, "preview": now < self.preview_until, "blocked": self.blocked,
                "on_sec": int(now - self.t_on) if self.active else 0,
                "left_sec": max(0, int(mx * 60 - (now - self.t_on))) if self.active and mx else 0,
                "idle_sec": int(now - self.t_inj) if self.active else 0, "idle_max": idle,
                "hotkey": human_hotkey(self.cfg.get("UnlockHotkey")) + f"  ×{self.cfg.get('PressCount')}", "log": list(self.lines)[-14:]}

    # ---------- khôi phục nếu lần trước Win AIO bị tắt ngang khi đang bật màn đen
    def recover(self):
        if not self.state_f.exists():
            return
        try:
            st = json.loads(self.state_f.read_text(encoding="utf-8"))
        except Exception:                   # noqa: BLE001
            st = {"taskbar": 1, "cursor": 1}
        if IS_WIN:
            try:
                if st.get("taskbar"):
                    show_taskbar(True)
                if st.get("cursor"):
                    restore_cursors()
                if st.get("muted") and not st.get("prev_mute"):
                    set_mute(False)
            except Exception:               # noqa: BLE001
                pass
        self.state_f.unlink(missing_ok=True)
        self.log("Đã khôi phục taskbar / con trỏ / loa sau lần tắt ngang trước.", "warn")

    # ---------- điều khiển (gọi từ luồng giao diện)
    def start(self, cfg):
        if self.active:
            return {"ok": True, "text": "Màn đen đang bật."}
        self.cfg = {**DEF, **(cfg or {})}
        self.mods, self.vk = parse_hotkey(self.cfg["UnlockHotkey"])
        if not self.vk:
            raise RuntimeError("Phím mở khóa không hợp lệ: " + str(self.cfg["UnlockHotkey"]))
        ready = threading.Event()
        err = []
        self.th = threading.Thread(target=self._run, args=(True, ready, err), daemon=True, name="curtain")
        self.th.start()
        ready.wait(8)
        if err:
            raise RuntimeError(err[0])
        return {"ok": True, "text": f"Đã BẬT màn đen. Mở khóa: {human_hotkey(self.cfg['UnlockHotkey'])} ×{self.cfg['PressCount']} (2 phía)."}

    def stop(self, reason="nút"):
        if self.active and self.tid and IS_WIN:
            self._reason = reason
            u32.PostThreadMessageW(self.tid, M_STOP, 0, 0)
            if self.th:
                self.th.join(3)
        elif self.active:                   # chạy thử (không phải Windows)
            self._end(reason)
        return {"ok": True}

    def preview(self, cfg, sec=3):
        if self.active:
            return {"ok": False, "text": "Màn đen đang bật."}
        self.cfg = {**DEF, **(cfg or {})}
        self.preview_until = time.time() + sec
        if IS_WIN:
            threading.Thread(target=self._run, args=(False, threading.Event(), [], sec), daemon=True).start()
        return {"ok": True, "text": f"Xem thử màn đen {sec} giây (không khóa phím chuột)."}

    def apply(self, cfg):
        self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF and k not in ("UnlockHotkey", "PressCount")})
        if self.active and self.tid and IS_WIN:
            u32.PostThreadMessageW(self.tid, M_REPAINT, 0, 0)
        if self.active:
            self.log("Đã áp dụng lại nội dung màn đen.")
        return {"ok": True}

    @staticmethod
    def bell():
        if IS_WIN:
            import winsound
            for _ in range(2):
                winsound.Beep(880, 180)
                time.sleep(0.09)
        return {"ok": True}

    # ---------- luồng màn đen
    def _on(self, k):
        return self.cfg.get(k) in (True, 1, "1", "true")

    def _run(self, active, ready, err, preview_sec=0):
        if not IS_WIN:                     # bản chạy thử trên máy dev
            self._begin_fake(active)
            ready.set()
            return
        ex = {}
        self.tid = k32.GetCurrentThreadId() if active else self.tid
        try:
            hwnd = self._overlay()
            ex["hwnd"] = hwnd
            if active:
                self.active, self.blocked, self.unlock_n, self.down = True, 0, 0, set()
                self.t_on = self.t_inj = time.time()
                self.prog = 5
                self._hooks(ex)
                st = {"taskbar": 0, "cursor": 0, "muted": 0}
                if self._on("PreventSleep"):
                    k32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)
                if self._on("HideTaskbar"):
                    show_taskbar(False)
                    st["taskbar"] = 1
                if self._on("MuteSpeakers"):
                    try:
                        st["prev_mute"] = get_mute()
                        set_mute(True)
                        st["muted"] = 1
                    except Exception as e:  # noqa: BLE001
                        self.log(f"Không tắt được loa ({e}).", "warn")
                if self._on("HideCursor"):
                    st["cursor"] = 1 if hide_cursors() else 0
                if self._on("DdcBrightness"):
                    try:
                        ex["ddc"] = ddc_dim()
                        if not ex["ddc"]:
                            self.log("DDC-CI: màn hình không cho chỉnh độ sáng.", "warn")
                    except Exception:       # noqa: BLE001
                        self.log("DDC-CI: màn hình không hỗ trợ.", "warn")
                ex["st"] = st
                try:
                    self.state_f.write_text(json.dumps(st), encoding="utf-8")
                except OSError:
                    pass
                u32.SetTimer(None, 0, 1000, None)
                if self._on("AutoProgress"):
                    u32.SetTimer(None, 0, 2500, None)
                self.log(f"BẬT màn đen. Mở khóa: {human_hotkey(self.cfg['UnlockHotkey'])} ×{self.cfg['PressCount']} (2 phía).", "ok")
                if self.on_change:
                    self.on_change(True)
            else:
                u32.SetTimer(None, 0, int(preview_sec * 1000), None)
            ready.set()
            msg = wintypes.MSG()
            last_prog = time.time()
            while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == M_STOP:
                    break
                if msg.message == M_REPAINT:
                    u32.InvalidateRect(hwnd, None, True)
                    continue
                if msg.message == WM_TIMER and not msg.hwnd:
                    if not active:
                        break
                    if self._safety(hwnd):
                        break
                    if self._on("AutoProgress") and time.time() - last_prog >= 2.4:
                        last_prog = time.time()
                        if self.prog < 99:
                            self.prog += 1
                            u32.InvalidateRect(hwnd, None, False)
                    continue
                u32.TranslateMessage(ctypes.byref(msg))
                u32.DispatchMessageW(ctypes.byref(msg))
        except Exception as e:              # noqa: BLE001
            err.append(str(e))
            self.log("LỖI: " + str(e), "err")
            ready.set()
        finally:
            if active:
                self._cleanup(ex)
            elif ex.get("hwnd"):
                u32.DestroyWindow(ex["hwnd"])
                self.preview_until = 0

    def _safety(self, hwnd):
        now = time.time()
        mx, idle = int(self.cfg.get("AutoRestoreMinutes") or 0), int(self.cfg.get("TechIdleSeconds") or 0)
        if mx > 0 and now - self.t_on > mx * 60:
            self._reason = "hết thời gian tối đa"
            return True
        if idle > 0 and now - self.t_inj > idle:
            self._reason = "mất thao tác từ xa"
            return True
        if self.unlock_n and now - self.unlock_t > 2:
            self.unlock_n = 0
        u32.SetWindowPos(hwnd, wintypes.HWND(-1), 0, 0, 0, 0, 0x53)     # luôn nằm trên cùng
        return False

    def _cleanup(self, ex):
        for h in ex.get("hooks", []):
            u32.UnhookWindowsHookEx(h)
        if ex.get("hwnd"):
            u32.DestroyWindow(ex["hwnd"])
        st = ex.get("st", {})
        for fn in (lambda: k32.SetThreadExecutionState(ES_CONTINUOUS),
                   lambda: show_taskbar(True) if st.get("taskbar") else None,
                   lambda: set_mute(bool(st.get("prev_mute"))) if st.get("muted") else None,
                   lambda: restore_cursors() if st.get("cursor") else None,
                   lambda: ddc_restore(ex.get("ddc"))):
            try:
                fn()
            except Exception:               # noqa: BLE001
                pass
        self.state_f.unlink(missing_ok=True)
        self._end(getattr(self, "_reason", "tổ hợp mở khóa"))

    def _end(self, reason):
        was = self.active
        self.active, self.tid = False, 0
        if was:
            self.log(f"TẮT màn đen ({reason}). Đã chặn {self.blocked} lần bấm phím / chuột của khách.", "ok")
            if self.on_change:
                try:
                    self.on_change(False)
                except Exception:           # noqa: BLE001
                    pass
        self._reason = "tổ hợp mở khóa"

    def _begin_fake(self, active):
        if not active:
            return
        self.active, self.blocked, self.t_on, self.t_inj = True, 0, time.time(), time.time()
        self.log(f"BẬT màn đen (chạy thử). Mở khóa: {human_hotkey(self.cfg['UnlockHotkey'])} ×{self.cfg['PressCount']}.", "ok")
        if self.on_change:
            self.on_change(True)

    # ---------- hook bàn phím / chuột cấp thấp
    def _hooks(self, ex):
        hmod = k32.GetModuleHandleW(None)
        blk_kb, blk_ms = self._on("BlockKeyboard"), self._on("BlockMouse")
        need = max(1, int(self.cfg.get("PressCount") or 5))

        def kb(n, w, l):
            if n >= 0 and self.active:
                p = ctypes.cast(l, ctypes.POINTER(ctypes.c_uint32))
                vk, inj = p[0], p[2] & LLKHF_INJECTED
                down = w in (0x100, 0x104)
                m = MODS.get(vk)
                if m:
                    if down:
                        self.down.add(m)
                    elif w in (0x101, 0x105):
                        self.down.discard(m)
                if inj:
                    self.t_inj = time.time()
                if down and vk == self.vk and self.mods <= self.down:     # tổ hợp mở khóa - nhận ở cả 2 phía
                    now = time.time()
                    self.unlock_n = self.unlock_n + 1 if now - self.unlock_t <= 2 else 1
                    self.unlock_t = now
                    if self.unlock_n >= need:
                        self.unlock_n = 0
                        self._reason = "tổ hợp mở khóa"
                        u32.PostThreadMessageW(self.tid, M_STOP, 0, 0)
                if not inj and blk_kb:
                    self.blocked += 1
                    return 1
            return u32.CallNextHookEx(None, n, w, l)

        def ms(n, w, l):
            if n >= 0 and self.active:
                flags = ctypes.cast(l, ctypes.POINTER(ctypes.c_uint32))[3]
                if flags & LLMHF_INJECTED:
                    self.t_inj = time.time()
                elif blk_ms:
                    self.blocked += 1
                    return 1
            return u32.CallNextHookEx(None, n, w, l)

        cb_kb, cb_ms = HOOKPROC(kb), HOOKPROC(ms)
        self._keep += [cb_kb, cb_ms]
        hk = u32.SetWindowsHookExW(WH_KEYBOARD_LL, cb_kb, hmod, 0)
        hm = u32.SetWindowsHookExW(WH_MOUSE_LL, cb_ms, hmod, 0)      # luôn gắn để biết người remote còn thao tác
        ex["hooks"] = [h for h in (hk, hm) if h]
        if not hk:
            self.log("Không gắn được hook bàn phím (cần quyền Admin).", "err")

    # ---------- lớp phủ đen
    def _overlay(self):
        hinst = k32.GetModuleHandleW(None)

        def wndproc(hwnd, msg, w, l):
            if msg == WM_ERASEBKGND:
                return 1
            if msg == WM_PAINT:
                self._paint(hwnd)
                return 0
            return u32.DefWindowProcW(hwnd, msg, w, l)

        proc = WNDPROC(wndproc)
        self._keep.append(proc)
        cls = "WinAIO_Curtain_%d" % len(self._keep)
        wc = WNDCLASSW(lpfnWndProc=proc, hInstance=hinst, lpszClassName=cls, hbrBackground=g32.CreateSolidBrush(0))
        u32.RegisterClassW(ctypes.byref(wc))
        vx, vy, vw, vh = (u32.GetSystemMetrics(i) for i in (76, 77, 78, 79))
        self._vxy = (vx, vy)
        hwnd = u32.CreateWindowExW(WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE,
                                   cls, "Maintenance Curtain", WS_POPUP, vx, vy, vw, vh, None, None, hinst, None)
        if not hwnd:
            raise RuntimeError("Không tạo được màn đen.")
        u32.SetLayeredWindowAttributes(hwnd, 0, 255, 2)
        if self._on("ExcludeFromCapture") and not u32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
            self.log("Chú ý: không ẩn được màn đen khỏi remote (cần Windows 10 bản 2004+) - phía bạn cũng sẽ thấy đen.", "warn")
        u32.ShowWindow(hwnd, 4)            # SW_SHOWNOACTIVATE
        u32.SetWindowPos(hwnd, wintypes.HWND(-1), 0, 0, 0, 0, 0x53)
        return hwnd

    def _paint(self, hwnd):
        ps = PAINTSTRUCT()
        hdc = u32.BeginPaint(hwnd, ctypes.byref(ps))
        try:
            black = g32.CreateSolidBrush(0)
            u32.FillRect(hdc, ctypes.byref(ps.rcPaint), black)
            g32.DeleteObject(black)
            if self._on("PureBlack"):
                return
            mons = []

            def cb(_h, _dc, r, _l):
                mons.append((r.contents.left, r.contents.top, r.contents.right, r.contents.bottom))
                return True
            u32.EnumDisplayMonitors(None, None, MONENUMPROC(cb), 0)
            dpi = g32.GetDeviceCaps(hdc, 90) or 96
            vx, vy = self._vxy
            g32.SetBkMode(hdc, 1)
            title, sub = str(self.cfg.get("Title") or ""), str(self.cfg.get("Subtitle") or "")
            prog = self.prog if self._on("AutoProgress") else int(self.cfg.get("Progress") or 0)
            f1 = g32.CreateFontW(-int(26 * dpi / 72), 0, 0, 0, 700, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
            f2 = g32.CreateFontW(-int(14 * dpi / 72), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
            f3 = g32.CreateFontW(-int(10 * dpi / 72), 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
            sc = dpi / 96
            for (l, t, r, b) in mons:
                l, t, r, b = l - vx, t - vy, r - vx, b - vy
                cx, y = (l + r) // 2, (t + b) // 2 - int(160 * sc)
                if self.cfg.get("LogoPath") and Path(self.cfg["LogoPath"]).is_file():
                    if self._logo(hdc, self.cfg["LogoPath"], cx, y, int(240 * sc), int(160 * sc)):
                        y += int(180 * sc)
                for txt, font, col, dy in ((title, f1, 0xFFFFFF, 0), (sub, f2, _rgb("B0B8C4"), int(56 * sc))):
                    if txt:
                        g32.SelectObject(hdc, font)
                        g32.SetTextColor(hdc, col)
                        rc = wintypes.RECT(l + int(40 * sc), y + dy, r - int(40 * sc), y + dy + int(60 * sc))
                        u32.DrawTextW(hdc, txt, -1, ctypes.byref(rc), 0x1 | 0x20 | 0x800 | 0x8000)    # center | singleline | noprefix
                if prog > 0:
                    pw, ph = int(520 * sc), int(18 * sc)
                    px, py = cx - pw // 2, y + int(110 * sc)
                    bg, fg = g32.CreateSolidBrush(_rgb("333333")), g32.CreateSolidBrush(_rgb("AAD4FF"))
                    u32.FillRect(hdc, ctypes.byref(wintypes.RECT(px, py, px + pw, py + ph)), bg)
                    u32.FillRect(hdc, ctypes.byref(wintypes.RECT(px, py, px + pw * min(100, prog) // 100, py + ph)), fg)
                    g32.DeleteObject(bg)
                    g32.DeleteObject(fg)
                    g32.SelectObject(hdc, f3)
                    g32.SetTextColor(hdc, _rgb("8A94A6"))
                    rc = wintypes.RECT(l, py + ph + int(8 * sc), r, py + ph + int(30 * sc))
                    u32.DrawTextW(hdc, f"{prog}%", -1, ctypes.byref(rc), 0x1 | 0x20)
            for f in (f1, f2, f3):
                g32.DeleteObject(f)
        finally:
            u32.EndPaint(hwnd, ctypes.byref(ps))

    @staticmethod
    def _logo(hdc, path, cx, y, mw, mh):
        """Vẽ logo (png / jpg / bmp / gif) bằng GDI+ - giữ tỉ lệ, rộng tối đa mw."""
        try:
            gp = ctypes.WinDLL("gdiplus")

            class SI(ctypes.Structure):
                _fields_ = [("v", ctypes.c_uint32), ("cb", ctypes.c_void_p), ("a", wintypes.BOOL), ("b", wintypes.BOOL)]
            tok = ctypes.c_size_t()
            gp.GdiplusStartup(ctypes.byref(tok), ctypes.byref(SI(1, None, False, False)), None)
            img, g = ctypes.c_void_p(), ctypes.c_void_p()
            if gp.GdipLoadImageFromFile(ctypes.c_wchar_p(str(path)), ctypes.byref(img)) != 0:
                return False
            w, h = ctypes.c_uint(), ctypes.c_uint()
            gp.GdipGetImageWidth(img, ctypes.byref(w))
            gp.GdipGetImageHeight(img, ctypes.byref(h))
            k = min(mw / max(1, w.value), mh / max(1, h.value))
            dw, dh = int(w.value * k), int(h.value * k)
            gp.GdipCreateFromHDC(wintypes.HDC(hdc), ctypes.byref(g))
            gp.GdipDrawImageRectI(g, img, cx - dw // 2, y, dw, dh)
            gp.GdipDeleteGraphics(g)
            gp.GdipDisposeImage(img)
            return True
        except Exception:                   # noqa: BLE001
            return False
