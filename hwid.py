"""Win AIO by Duy Anh - Mã máy (Hardware ID) dạng XXXX-XXXX-XXXX-XXXX, để sau này khóa bản quyền theo máy (v7.8).

Cách tính (giống các tool bản quyền theo thiết bị):
  - Đọc thẳng bảng SMBIOS của máy (GetSystemFirmwareTable 'RSMB', không cần WMI / PowerShell, chạy < 10 ms):
      UUID mainboard (type 1), serial máy (type 1), serial mainboard (type 2), mã CPU (type 4).
  - Bỏ các giá trị rác hãng để mặc định ("To be filled by O.E.M.", "Default string", UUID toàn 0 / F...).
  - Ghép lại, băm SHA-256 kèm chuỗi riêng của Win AIO, lấy 16 ký tự đầu -> BDDA-1394-5D78-6D39.
Cùng máy thì lần nào cũng ra đúng mã đó, cài lại Windows vẫn giữ nguyên; thay mainboard thì mã đổi.
Không dùng ổ cứng, card mạng, RAM: thay / cắm thêm không làm đổi mã máy.
Máy lắp ráp có SMBIOS toàn giá trị rác: dùng thêm MachineGuid của Windows (khi đó cài lại Win mã sẽ đổi - "weak").
"""
import ctypes
import hashlib
import os
import re
import struct
import sys

SALT = "WinAIO|DuyAnh|HWID|v1"
JUNK = {"", "none", "n/a", "na", "null", "0", "00000000", "123456789", "1234567890", "default string", "default", "not specified",
        "not applicable", "to be filled by o.e.m.", "to be filled by oem", "o.e.m.", "oem", "system serial number", "base board serial number",
        "chassis serial number", "serial number", "invalid", "unknown", "empty", "xxxxxxxxxx", "sys. serial number", "system product name"}
JUNK_UUID = {"03000200-0400-0500-0006-000700080009", "00020003-0004-0005-0006-000700080009"}
_CACHE = {}


def _ok(v):
    v = (v or "").strip().strip("\0").strip()
    if v.lower() in JUNK or len(v) < 3:
        return ""
    if len(set(v.replace("-", "").replace(" ", "").upper())) <= 1:      # 000000 / FFFFFF / ......
        return ""
    return v


def read_smbios():
    """Bảng SMBIOS thô (bytes) hoặc None."""
    if sys.platform != "win32":
        return None
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetSystemFirmwareTable.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32]
    k.GetSystemFirmwareTable.restype = ctypes.c_uint32
    sig = struct.unpack(">I", b"RSMB")[0]
    n = k.GetSystemFirmwareTable(sig, 0, None, 0)
    if not n:
        return None
    buf = ctypes.create_string_buffer(n)
    if k.GetSystemFirmwareTable(sig, 0, buf, n) != n:
        return None
    raw = buf.raw
    ln = struct.unpack_from("<I", raw, 4)[0]
    return raw[1:3], raw[8:8 + ln]          # (major, minor), dữ liệu


def parse(ver, d):
    """Đọc các mã cần thiết từ SMBIOS: uuid, sys_serial, board_serial, cpu_id, maker, model."""
    out = {}
    major, minor = ver[0], ver[1]
    i = 0
    while i + 4 <= len(d):
        t, ln = d[i], d[i + 1]
        if ln < 4:
            break
        fmt = d[i:i + ln]
        j = i + ln                          # vùng chuỗi, kết thúc bằng 2 byte 0
        while j + 1 < len(d) and not (d[j] == 0 and d[j + 1] == 0):
            j += 1
        strs = d[i + ln:j].split(b"\0")
        s = lambda off: (strs[fmt[off] - 1].decode("latin-1", "ignore").strip()      # noqa: E731
                         if off < len(fmt) and 0 < fmt[off] <= len(strs) else "")
        if t == 1 and "uuid" not in out:
            out["maker"], out["model"], out["version"], out["sys_serial"], out["family"] = s(4), s(5), s(6), s(7), s(0x1A)
            if ln >= 0x19:
                u = fmt[8:24]
                if (major, minor) >= (2, 6):          # 3 trường đầu little-endian (giống Win32_ComputerSystemProduct.UUID)
                    u = u[3::-1] + u[5:3:-1] + u[7:5:-1] + u[8:]
                h = u.hex().upper()
                out["uuid"] = f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:]}"
        elif t == 2 and "board_serial" not in out:
            out["board_serial"] = s(7)
        elif t == 4 and "cpu_id" not in out and ln >= 0x10:
            eax, edx = struct.unpack_from("<II", fmt, 8)
            if eax or edx:
                out["cpu_id"] = f"{edx:08X}{eax:08X}"   # giống Win32_Processor.ProcessorId
        elif t == 127:
            break
        i = j + 2
    return out


def _friendly(v, maker, model):
    v = _ok(v)
    if not v or v.lower() in (maker or "").lower() or v.lower() == (model or "").lower():
        return ""
    if not re.search(r"[A-Za-z]{3}", v) or re.fullmatch(r"(?i)(rev\.?\s*)?v?[\d.]+[a-z]?|[\w.]*\d+\.\d+[\w.]*", v):
        return ""                           # "1.0", "Rev 1.02", "A01"... là số phiên bản, không phải tên máy
    return v


def friendly_model(info):
    """Tên máy dễ đọc. Lenovo (và vài hãng) ghi mã máy vào Model (83CV, 20XW00ABUS), tên bán ra nằm ở Version / System Family
    -> "Yoga Air 14 IMH9 (83CV)". Hãng khác giữ nguyên Model."""
    maker, model = (info.get("maker") or "").strip(), (info.get("model") or "").strip()
    code = bool(re.fullmatch(r"[0-9A-Z]{4,12}", model or "") and re.search(r"\d", model or ""))
    if not (code or "lenovo" in maker.lower()):
        return model
    name = _friendly(info.get("version"), maker, model) or _friendly(info.get("family"), maker, model)
    if not name:
        return model
    return f"{name} ({model})" if model and model.lower() not in name.lower() else name


def machine_guid():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return winreg.QueryValueEx(k, "MachineGuid")[0]
    except OSError:
        return ""


def fmt_id(h):
    h = h[:16].upper()
    return "-".join(h[i:i + 4] for i in range(0, 16, 4))


def compute(info, guid=""):
    """Từ các mã phần cứng -> {"id", "parts", "weak"}. Tách riêng để kiểm tra được trên mọi máy."""
    uuid = _ok(info.get("uuid"))
    if uuid.upper() in JUNK_UUID:
        uuid = ""
    parts = [("UUID mainboard", uuid.upper()), ("Serial máy", _ok(info.get("sys_serial")).upper()),
             ("Serial mainboard", _ok(info.get("board_serial")).upper()), ("Mã CPU", _ok(info.get("cpu_id")).upper())]
    used = [(n, v) for n, v in parts if v]
    weak = not any(v for n, v in used if n != "Mã CPU")      # mã CPU giống nhau trên mọi CPU cùng đời -> chưa đủ riêng
    if weak:
        g = (guid or "").strip().upper()
        if g:
            used.append(("MachineGuid Windows", g))
    if not used:
        used = [("Tên máy", (os.environ.get("COMPUTERNAME") or "PC").upper())]
    raw = SALT + "|" + "|".join(f"{n}={v}" for n, v in used)
    return {"id": fmt_id(hashlib.sha256(raw.encode("utf-8")).hexdigest()), "parts": [n for n, _ in used], "weak": weak}


def get(refresh=False):
    """Mã máy hiện tại: {"id", "name", "parts", "weak", "maker", "model"} (có cache)."""
    if _CACHE and not refresh:
        return dict(_CACHE)
    info = {}
    try:
        r = read_smbios()
        if r:
            info = parse(*r)
    except Exception:                       # noqa: BLE001
        info = {}
    res = compute(info, machine_guid() if sys.platform == "win32" else "")
    res.update({"name": (os.environ.get("COMPUTERNAME") or "").upper(), "maker": info.get("maker", ""), "model": info.get("model", ""),
                "family": info.get("family", ""), "version": info.get("version", ""), "friendly": friendly_model(info)})
    _CACHE.clear()
    _CACHE.update(res)
    return dict(res)


def check(hw_id):
    """Sau này dùng khóa bản quyền: mã máy hiện tại có khớp mã được cấp không."""
    return (hw_id or "").strip().upper().replace(" ", "") == get()["id"]


if __name__ == "__main__":
    r = get()
    print(f"Mã máy (Hardware ID): {r['id']}  ·  Tên máy: {r['name']}  ·  tính từ: {', '.join(r['parts'])}" + ("  (yếu)" if r["weak"] else ""))
