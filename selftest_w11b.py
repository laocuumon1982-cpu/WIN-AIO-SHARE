"""Tự kiểm tra Win11 Builder trong Win AIO (w11b.py) trên máy Windows của GitHub - chạy thật, không giả lập.

Tạo 1 "ISO Windows" nhỏ (install.wim 2 phiên bản Home/Pro + boot.wim, hive registry thật, file boot BIOS/UEFI),
build bằng w11b.Builder như lúc bấm "Tạo Windows ISO" (giữ bản Pro, driver RST + driver khác, tweak, gỡ app, thư mục kèm
+ shortcut, script, Wi-Fi, font, autounattend), rồi mở ISO xuất ra kiểm tra từng thứ đã vào đúng chỗ.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom

import w11b

ROOT = os.path.join(os.environ.get("RUNNER_TEMP") or tempfile.gettempdir(), "w11b_selftest")
LOG = []


def sh(cmd, ok=(0,)):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="oem", errors="replace", shell=isinstance(cmd, str))
    if r.returncode not in ok:
        raise SystemExit(f"LỆNH LỖI ({r.returncode}): {cmd}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def hive(path, key, vals):
    """Tạo file hive registry thật bằng reg save."""
    k = "HKCU\\Software\\W11BT_" + key
    sh(f'reg add "{k}\\Init" /v x /t REG_DWORD /d 1 /f')
    for n, v in vals:
        sh(f'reg add "{k}" /v {n} /t REG_SZ /d {v} /f')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sh(f'reg save "{k}" "{path}" /y')
    sh(f'reg delete "{k}" /f')


def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    img, isosrc, inp = os.path.join(ROOT, "img"), os.path.join(ROOT, "isosrc"), os.path.join(ROOT, "input")
    cfg = os.path.join(img, r"Windows\System32\config")
    hive(os.path.join(cfg, "SOFTWARE"), "SOFT", [("Mark", "soft")])
    hive(os.path.join(cfg, "SYSTEM"), "SYS", [("Mark", "sys")])
    hive(os.path.join(cfg, "DEFAULT"), "UDEF", [("Mark", "udef")])
    hive(os.path.join(img, r"Users\Default\NTUSER.DAT"), "DEF", [("Mark", "def")])
    for d in (r"Windows\Fonts", r"Windows\servicing\Packages", r"Users\Public\Desktop", r"ProgramData\Microsoft\Windows\Start Menu\Programs"):
        os.makedirs(os.path.join(img, d), exist_ok=True)
    open(os.path.join(img, r"Windows\readme.txt"), "w").write("fake windows image for Win AIO selftest")
    src = os.path.join(isosrc, "sources")
    os.makedirs(src)
    wim = os.path.join(src, "install.wim")
    sh(f'dism /English /Capture-Image /ImageFile:"{wim}" /CaptureDir:"{img}" /Name:"Windows 11 Home" /Compress:fast')
    sh(f'dism /English /Append-Image /ImageFile:"{wim}" /CaptureDir:"{img}" /Name:"Windows 11 Pro"')
    pe = os.path.join(ROOT, "pe")
    os.makedirs(os.path.join(pe, r"Windows\System32"))
    open(os.path.join(pe, r"Windows\System32\pe.txt"), "w").write("pe")
    sh(f'dism /English /Capture-Image /ImageFile:"{os.path.join(src, "boot.wim")}" /CaptureDir:"{pe}" /Name:"Microsoft Windows Setup (amd64)"')
    win = os.environ.get("SystemRoot", r"C:\Windows")
    for rel, cands in ((r"boot\etfsboot.com", [r"Boot\DVD\PCAT\etfsboot.com"]), (r"efi\microsoft\boot\efisys.bin", [r"Boot\DVD\EFI\en-US\efisys.bin"])):
        dst = os.path.join(isosrc, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        f = next((os.path.join(win, c) for c in cands if os.path.isfile(os.path.join(win, c))), None)
        if f:
            shutil.copyfile(f, dst)
        else:
            open(dst, "wb").write(b"\0" * (2048 if rel.endswith(".com") else 1474560))
        print("boot file", rel, "từ", f or "(giả)")
    # driver thật trong DriverStore (gói nhỏ)
    pk = sorted(glob.glob(os.path.join(win, r"System32\DriverStore\FileRepository\machine.inf_amd64_*")) or
                glob.glob(os.path.join(win, r"System32\DriverStore\FileRepository\*.inf_amd64_*")), key=lambda d: sum(
                    os.path.getsize(os.path.join(r, n)) for r, _, fs in os.walk(d) for n in fs))[0]
    drv = os.path.join(inp, "drv")
    shutil.copytree(pk, drv)
    print("driver mẫu:", os.path.basename(pk))
    fonts = os.path.join(inp, "fonts")
    os.makedirs(fonts)
    shutil.copyfile(os.path.join(win, r"Fonts\arial.ttf"), os.path.join(fonts, "W11BTestFont.ttf"))
    pkg = os.path.join(inp, "WinAIO")
    os.makedirs(pkg)
    open(os.path.join(pkg, "Win AIO by Duy Anh.exe"), "wb").write(b"MZ")
    scr = os.path.join(inp, "WinAIO_LanDau.cmd")
    open(scr, "w").write("@echo off\r\necho ok\r\n")

    # ISO gốc: dùng chính phần tạo ISO của Win11 Builder (IMAPI2 nếu không có ADK)
    iso = os.path.join(ROOT, "src.iso")
    mk = w11b.Builder({}, lambda s, k="": print("[mk]", s), lambda p, t: None)
    mk.j = {}
    mk.make_iso(isosrc, iso, "CCCOMA_X64FRE_EN-US_DV9")
    print("ISO gốc:", os.path.getsize(iso), "byte")

    out = os.path.join(ROOT, "out", "Custom_Win11_Pro.iso")
    job = {"iso": iso, "out": out, "edition": "Windows 11 Pro", "rst": {"Gen8-9": drv}, "other": drv, "fonts": fonts,
           "folder": pkg, "shortcuts": [{"rel": "Win AIO by Duy Anh.exe", "name": "Win AIO by Duy Anh", "desktop": True, "startup": False}],
           "script": scr, "tweaks": list(w11b.TWEAKS), "ctx": list(w11b.CTX), "appx": list(w11b.APPX),
           "ua": {"tz": "SE Asia Standard Time", "edition": "Windows 11 Pro", "user": "Admin", "pass": "", "wifi_ssid": "Test & Wifi", "wifi_pass": "12345678"},
           "optimize": True, "cleanup": True}
    prog = []
    b = w11b.Builder(job, lambda s, k="": (LOG.append((k, s)), print(f"[{k or '-'}] {s}")), lambda p, t: prog.append(p))
    err = b.prepare()
    assert not err, err
    r = b.build()
    print(r)
    assert r["ok"], r
    assert prog and max(prog) >= 99, prog[-5:]
    assert not [s for k, s in LOG if k == "err"], [s for k, s in LOG if k == "err"]
    assert not os.path.isdir(os.path.join(os.path.dirname(out), "W11B_Temp")), "không dọn thư mục tạm"

    # ---- mở ISO xuất kiểm tra ----
    chk = w11b.Builder({}, lambda s, k="": None, lambda p, t: None)
    dl, label = chk.mount_iso(out)
    print("ISO xuất:", dl, label)
    mnt = os.path.join(ROOT, "chk")
    os.makedirs(mnt)
    try:
        ua = open(dl + r":\autounattend.xml", encoding="utf-8").read()
        xml.dom.minidom.parseString(ua.encode("utf-8"))
        for s in ("<Value>Windows 11 Pro</Value>", "VK7JG-NPHTM-C97JM-9MPGT-3V66T", "BypassTPMCheck", "W11B Wi-Fi", "W11B First logon script",
                  "W11B hiperf", "SE Asia Standard Time", "W11B Mo lai Windows Update"):
            assert s in ua, "autounattend thiếu " + s
        info = sh(f'dism /English /Get-WimInfo /WimFile:"{dl}:\\sources\\install.wim"')
        assert "Windows 11 Pro" in info and "Windows 11 Home" not in info, info
        bi = sh(f'dism /English /Get-WimInfo /WimFile:"{dl}:\\sources\\boot.wim"')
        assert "Microsoft Windows Setup" in bi, bi
        shutil.copyfile(dl + r":\sources\install.wim", os.path.join(ROOT, "chk.wim"))
    finally:
        chk.dismount_iso(out)
    sh(f'dism /English /Mount-Image /ImageFile:"{os.path.join(ROOT, "chk.wim")}" /Index:1 /MountDir:"{mnt}" /ReadOnly')
    try:
        for rel in (r"WinAIO\Win AIO by Duy Anh.exe", r"Users\Public\Desktop\Win AIO by Duy Anh.lnk", r"Windows\Setup\Scripts\W11B\wifi.xml",
                    r"Windows\Setup\Scripts\W11B\WinAIO_LanDau.cmd", r"Windows\Fonts\W11BTestFont.ttf"):
            assert os.path.isfile(os.path.join(mnt, rel)), "thiếu trong install.wim: " + rel
        xml.dom.minidom.parse(os.path.join(mnt, r"Windows\Setup\Scripts\W11B\wifi.xml"))
        shutil.copyfile(os.path.join(mnt, r"Windows\System32\config\SOFTWARE"), os.path.join(ROOT, "SOFT.hiv"))
        shutil.copyfile(os.path.join(mnt, r"Users\Default\NTUSER.DAT"), os.path.join(ROOT, "DEF.hiv"))
        shutil.copyfile(os.path.join(mnt, r"Windows\System32\config\SYSTEM"), os.path.join(ROOT, "SYS.hiv"))
    finally:
        sh(f'dism /English /Unmount-Image /MountDir:"{mnt}" /Discard')
    checks = [("SOFT", r"Policies\Microsoft\Edge", "HideFirstRunExperience", "0x1"),
              ("SOFT", r"Microsoft\Windows NT\CurrentVersion\Fonts", "W11BTestFont", None),
              ("SOFT", r"Classes\Directory\Background\shell\W11B_CmdAdmin", None, "(Admin)"),
              ("DEF", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "HideFileExt", "0x0"),
              ("SYS", r"ControlSet001\Control\BitLocker", "PreventDeviceEncryption", "0x1")]
    for h in ("SOFT", "DEF", "SYS"):
        sh(f'reg load HKLM\\W11BCHK_{h} "{os.path.join(ROOT, h + ".hiv")}"')
    try:
        for h, k, n, v in checks:
            q = sh(f'reg query "HKLM\\W11BCHK_{h}\\{k}"' + (f" /v {n}" if n and v else ""))
            want = n if (n and not v) else v
            assert want in q, f"registry {h}\\{k} thiếu {n}={v}:\n{q}"
    finally:
        for h in ("SOFT", "DEF", "SYS"):
            subprocess.run(f"reg unload HKLM\\W11BCHK_{h}", shell=True)
    warns = [s for k, s in LOG if k == "warn"]
    print("Cảnh báo (bình thường với image giả: không có tính năng / app Store):", *warns, sep="\n  ")
    print("W11B SELFTEST OK")


if __name__ == "__main__":
    try:
        main()
    finally:
        sys.stdout.flush()
