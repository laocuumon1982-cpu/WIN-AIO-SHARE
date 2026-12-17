"""Win AIO by Duy Anh - chức năng v2.6:
sửa lỗi Windows 1 chạm, dọn Win 11, font tiếng Việt, chuyển phần mềm sang Win mới, driver lỗi,
thiết lập máy mới, nhiệt độ CPU, test hiệu năng (ổ cứng + CPU), USB boot Ventoy.
Dùng chung H / job / data_dir của mgr.py."""
import ctypes
import hashlib
import json
import os
import re
import tempfile
import shutil
import subprocess
import threading
import time
import zipfile
from pathlib import Path

import mgr
from mgr import H, absp, data_dir, fake, human

NOWIN = 0x08000000


def _ps(script, timeout=900):
    return H["ps"](script, timeout=timeout)


def _decode(b):
    if b.count(b"\x00") > len(b) // 4:                 # sfc / một số lệnh in UTF-16
        try:
            return b.decode("utf-16-le", "ignore")
        except Exception:                               # noqa: BLE001
            pass
    for enc in ("utf-8", "cp1258", "cp437"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            continue
    return b.decode("utf-8", "replace")


def run_stream(cmd, j, label, base=0, span=100, pct_re=r"(\d{1,3}(?:[.,]\d)?)\s*%", timeout=7200):
    """Chạy lệnh, đọc % in ra để cập nhật thanh tiến độ. Trả (mã thoát, toàn bộ chữ)."""
    if fake():
        for i in range(0, 101, 10):
            if j.get("stop"):
                raise RuntimeError("Đã dừng")
            j["pct"], j["text"] = int(base + span * i / 100), f"{label}: {i}%"
            time.sleep(0.12)
        return 0, f"(chạy thử) {' '.join(cmd) if isinstance(cmd, list) else cmd}\nWindows Resource Protection did not find any integrity violations."
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=NOWIN)
    raw, t0 = b"", time.time()
    while True:
        ch = p.stdout.read(512)
        if not ch:
            break
        raw += ch
        if j.get("stop"):
            p.kill()
            raise RuntimeError("Đã dừng")
        tail = _decode(raw[-2048:] if len(raw) > 2048 else raw)
        m = re.findall(pct_re, tail)
        if m:
            v = float(m[-1].replace(",", "."))
            j["pct"] = int(base + span * min(100, v) / 100)
            j["text"] = f"{label}: {v:.0f}%"
        if time.time() - t0 > timeout:
            p.kill()
            raise RuntimeError("Quá thời gian chờ")
    return p.wait(), _decode(raw)


# ================================================================ SỬA LỖI WINDOWS 1 CHẠM
def fix_sfc(j, base=0, span=100):
    code, out = run_stream(["sfc", "/scannow"], j, "SFC kiểm tra file hệ thống", base, span)
    low = out.lower()
    if "did not find any integrity" in low or "không tìm thấy" in low:
        msg = "SFC: không có file hệ thống nào bị lỗi."
    elif "successfully repaired" in low or "đã sửa" in low:
        msg = "SFC: đã tìm thấy và SỬA XONG file hệ thống bị lỗi. Nên khởi động lại máy."
    elif "unable to fix" in low or "không thể sửa" in low:
        msg = "SFC: có file lỗi KHÔNG sửa được - chạy DISM RestoreHealth rồi chạy lại SFC."
    else:
        msg = "SFC xong (mã %d)." % code
    return {"text": msg, "out": out[-3000:]}


def fix_dism(j, base=0, span=100):
    code, out = run_stream(["DISM", "/Online", "/Cleanup-Image", "/RestoreHealth"], j, "DISM sửa kho Windows", base, span)
    ok = code == 0
    msg = "DISM: đã sửa xong kho thành phần Windows." if ok else f"DISM báo lỗi (mã {code}) - kiểm tra mạng (DISM cần tải file từ Windows Update)."
    return {"text": msg, "out": out[-3000:]}


def fix_wu(j):
    j["text"] = "Đang dừng dịch vụ Windows Update, xóa bộ nhớ đệm..."
    if fake():
        time.sleep(1)
        return {"text": "Đã đặt lại Windows Update (chạy thử)."}
    code, out = _ps(r"""
$sv='wuauserv','bits','cryptsvc','msiserver','usosvc'
foreach($s in $sv){ Stop-Service $s -Force -ErrorAction SilentlyContinue }
Start-Sleep 2
foreach($d in "$env:SystemRoot\SoftwareDistribution","$env:SystemRoot\System32\catroot2"){
  if(Test-Path "$d.bak"){ Remove-Item "$d.bak" -Recurse -Force -ErrorAction SilentlyContinue }
  if(Test-Path $d){ try { Rename-Item $d "$d.bak" -ErrorAction Stop } catch { Remove-Item "$d\*" -Recurse -Force -ErrorAction SilentlyContinue } }
}
& netsh winsock reset | Out-Null
foreach($s in $sv){ Start-Service $s -ErrorAction SilentlyContinue }
'OK'""", timeout=300)
    msg = "Đã đặt lại Windows Update (xóa bộ nhớ đệm tải về, khởi động lại dịch vụ). Vào Windows Update bấm Kiểm tra lại." if "OK" in out \
        else "Đặt lại Windows Update chưa xong: " + out[-300:]
    return {"text": msg}


def fix_store(j):
    j["text"] = "Đang đặt lại Microsoft Store..."
    if fake():
        time.sleep(1)
        return {"text": "Đã đặt lại Microsoft Store (chạy thử)."}
    code, out = _ps(r"""
$p = Get-AppxPackage -AllUsers Microsoft.WindowsStore -ErrorAction SilentlyContinue | Select-Object -First 1
if(-not $p){ 'NOSTORE'; return }
try { Get-AppxPackage Microsoft.WindowsStore | Reset-AppxPackage -ErrorAction Stop } catch {}
try { Add-AppxPackage -DisableDevelopmentMode -Register "$($p.InstallLocation)\AppXManifest.xml" -ErrorAction Stop } catch {}
Start-Process wsreset.exe -ArgumentList '-i' -WindowStyle Hidden -ErrorAction SilentlyContinue
'OK'""", timeout=300)
    if "NOSTORE" in out:
        msg = "Máy này không có Microsoft Store (bản LTSC / đã gỡ)."
    else:
        msg = "Đã đặt lại Microsoft Store. Mở lại Store để kiểm tra."
    return {"text": msg}


def fix_printer(j):
    """Lỗi chia sẻ máy in 0x0000011b / 0x00000709 (sau các bản vá PrintNightmare)."""
    j["text"] = "Đang sửa lỗi chia sẻ máy in..."
    if fake():
        time.sleep(1)
        return {"text": "Đã sửa lỗi chia sẻ máy in 0x0000011b / 0x00000709 (chạy thử)."}
    code, out = _ps(r"""
New-Item 'HKLM:\SYSTEM\CurrentControlSet\Control\Print' -Force | Out-Null
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Print' RpcAuthnLevelPrivacyEnabled 0 -Type DWord
$k='HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC'
New-Item $k -Force | Out-Null
Set-ItemProperty $k RpcUseNamedPipeProtocol 1 -Type DWord
Set-ItemProperty $k RpcProtocols 7 -Type DWord
Set-ItemProperty $k ForceKerberosForRpc 0 -Type DWord
$k2='HKLM:\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint'
New-Item $k2 -Force | Out-Null
Set-ItemProperty $k2 RestrictDriverInstallationToAdministrators 0 -Type DWord
Restart-Service Spooler -Force
'OK'""", timeout=120)
    msg = ("Đã sửa lỗi chia sẻ máy in 0x0000011b / 0x00000709 và khởi động lại Spooler. "
           "Làm trên CẢ máy chủ (máy cắm máy in) và máy con, rồi thêm lại máy in.") if "OK" in out else "Chưa sửa được: " + out[-300:]
    return {"text": msg}


def fix_all(j):
    """DISM trước (sửa kho) rồi SFC (sửa file hệ thống) - đúng thứ tự Microsoft khuyên."""
    a = fix_dism(j, 0, 50)
    b = fix_sfc(j, 50, 50)
    return {"text": a["text"] + "\n" + b["text"], "out": (a.get("out", "") + "\n\n" + b.get("out", ""))[-4000:]}


# ================================================================ DỌN WIN 11 CHO GỌN
TIDY_ON = r"""
function S($k,$n,$v){ if(-not (Test-Path $k)){ New-Item $k -Force | Out-Null }; Set-ItemProperty $k $n $v -Type DWord -Force }
S 'HKCU:\Software\Policies\Microsoft\Windows\WindowsCopilot' TurnOffWindowsCopilot 1
S 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot' TurnOffWindowsCopilot 1
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' ShowCopilotButton 0
S 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI' DisableAIDataAnalysis 1
S 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI' AllowRecallEnablement 0
$c='HKCU:\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
foreach($n in 'SubscribedContent-338388Enabled','SubscribedContent-338389Enabled','SubscribedContent-353694Enabled','SubscribedContent-353696Enabled','SubscribedContent-310093Enabled','SystemPaneSuggestionsEnabled','SilentInstalledAppsEnabled','SoftLandingEnabled','PreInstalledAppsEnabled','OemPreInstalledAppsEnabled'){ S $c $n 0 }
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' Start_IrisRecommendations 0
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' ShowSyncProviderNotifications 0
S 'HKLM:\SOFTWARE\Policies\Microsoft\Dsh' AllowNewsAndInterests 0
S 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\DataCollection' AllowTelemetry 0
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo' Enabled 0
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Privacy' TailoredExperiencesWithDiagnosticDataEnabled 0
S 'HKCU:\Software\Policies\Microsoft\Windows\Explorer' DisableSearchBoxSuggestions 1
Set-Service DiagTrack -StartupType Disabled -ErrorAction SilentlyContinue; Stop-Service DiagTrack -Force -ErrorAction SilentlyContinue
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
'OK'"""
TIDY_OFF = r"""
function R($k,$n){ Remove-ItemProperty $k $n -Force -ErrorAction SilentlyContinue }
function S($k,$n,$v){ if(-not (Test-Path $k)){ New-Item $k -Force | Out-Null }; Set-ItemProperty $k $n $v -Type DWord -Force }
R 'HKCU:\Software\Policies\Microsoft\Windows\WindowsCopilot' TurnOffWindowsCopilot
R 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsCopilot' TurnOffWindowsCopilot
R 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' ShowCopilotButton
R 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI' DisableAIDataAnalysis
R 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsAI' AllowRecallEnablement
$c='HKCU:\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager'
foreach($n in 'SubscribedContent-338388Enabled','SubscribedContent-338389Enabled','SubscribedContent-353694Enabled','SubscribedContent-353696Enabled','SubscribedContent-310093Enabled','SystemPaneSuggestionsEnabled','SilentInstalledAppsEnabled','SoftLandingEnabled','PreInstalledAppsEnabled','OemPreInstalledAppsEnabled'){ S $c $n 1 }
R 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' Start_IrisRecommendations
R 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced' ShowSyncProviderNotifications
R 'HKLM:\SOFTWARE\Policies\Microsoft\Dsh' AllowNewsAndInterests
R 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\DataCollection' AllowTelemetry
S 'HKCU:\Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo' Enabled 1
R 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Privacy' TailoredExperiencesWithDiagnosticDataEnabled
R 'HKCU:\Software\Policies\Microsoft\Windows\Explorer' DisableSearchBoxSuggestions
Set-Service DiagTrack -StartupType Automatic -ErrorAction SilentlyContinue; Start-Service DiagTrack -ErrorAction SilentlyContinue
Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue
'OK'"""


def win11_tidy(j, on=True):
    j["text"] = "Đang dọn Win 11..." if on else "Đang bật lại như cũ..."
    if fake():
        time.sleep(1)
    else:
        code, out = _ps(TIDY_ON if on else TIDY_OFF, timeout=120)
        if "OK" not in out:
            raise RuntimeError(out[-300:] or f"mã {code}")
        for _ in range(6):                        # Windows thường tự mở lại thanh tác vụ; chờ tới 6 giây rồi mới tự mở
            time.sleep(1)
            if mgr.proc_running(["explorer.exe"]):
                break
        else:
            subprocess.Popen(["explorer.exe"])
    msg = ("Đã tắt Copilot, Recall, quảng cáo / gợi ý trong Start, Widgets, gửi dữ liệu chẩn đoán, quảng cáo cá nhân hóa, "
           "gợi ý Bing khi tìm kiếm. Một số mục cần đăng xuất / khởi động lại mới thấy.") if on else \
        "Đã bật lại các mục như mặc định của Windows (khởi động lại máy để áp dụng đủ)."
    return {"text": msg}


# ================================================================ FONT TIẾNG VIỆT
FONT_EXT = (".ttf", ".otf", ".ttc", ".fon")


def _install_font_file(f, fonts_dir, reg):
    import winreg
    dst = fonts_dir / f.name
    if dst.exists():
        return False
    shutil.copy2(f, dst)
    kind = "OpenType" if f.suffix.lower() == ".otf" else "TrueType"
    winreg.SetValueEx(reg, f"{f.stem} ({kind})", 0, winreg.REG_SZ, f.name)
    try:
        ctypes.windll.gdi32.AddFontResourceW(str(dst))
    except Exception:                                   # noqa: BLE001
        pass
    return True


def font_install(j, src):
    """Cài font từ link tải (.zip) / file .zip / thư mục / file font. Bỏ qua font máy đã có."""
    src = (src or "").strip().strip('"')
    if not src:
        raise RuntimeError("Chưa có nguồn font: chọn file .zip / thư mục font, hoặc Admin gắn link bộ font.")
    if fake():
        for i in range(0, 101, 10):
            j["pct"], j["text"] = i, f"Đang cài font {i}%"
            time.sleep(0.1)
        return {"text": "Đã cài 86 font mới, bỏ qua 12 font máy đã có (chạy thử)."}
    work = data_dir("Tools", "Font")
    if re.match(r"^https?://", src, re.I):
        import requests
        j["text"] = "Đang tải bộ font..."
        zp = work / "font_pack.zip"
        with requests.get(src, stream=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as r:
            r.raise_for_status()
            if "text/html" in r.headers.get("Content-Type", ""):
                raise RuntimeError("Link không phải file tải trực tiếp (là trang web). Dùng link tải thẳng file .zip.")
            tot, done = int(r.headers.get("Content-Length") or 0), 0
            with open(zp, "wb") as fh:
                for ch in r.iter_content(1 << 20):
                    fh.write(ch)
                    done += len(ch)
                    if tot:
                        j["pct"] = int(done * 40 / tot)
        src = str(zp)
    p = absp(src)
    files = []
    if p.is_dir():
        files = [x for x in p.rglob("*") if x.suffix.lower() in FONT_EXT]
    elif p.suffix.lower() == ".zip":
        out = work / "giai_nen"
        shutil.rmtree(out, ignore_errors=True)
        with zipfile.ZipFile(p) as z:
            z.extractall(out)
        files = [x for x in out.rglob("*") if x.suffix.lower() in FONT_EXT]
    elif p.suffix.lower() in FONT_EXT:
        files = [p]
    if not files:
        raise RuntimeError("Không thấy file font (.ttf / .otf) nào trong nguồn đã chọn.")
    import winreg
    fonts_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    new = old = 0
    errs = []
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts", 0, winreg.KEY_SET_VALUE) as reg:
        for i, f in enumerate(files):
            j["pct"] = 40 + int(i * 60 / len(files))
            j["text"] = f"Đang cài font {i + 1}/{len(files)}: {f.name}"
            try:
                if _install_font_file(f, fonts_dir, reg):
                    new += 1
                else:
                    old += 1
            except Exception as e:                      # noqa: BLE001
                errs.append(f"{f.name}: {e}")
    try:
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001D, 0, 0, 0x0002, 1000, None)   # WM_FONTCHANGE
    except Exception:                                   # noqa: BLE001
        pass
    msg = f"Đã cài {new} font mới, bỏ qua {old} font máy đã có" + (f", {len(errs)} font lỗi" if errs else "") + "."
    return {"text": msg, "errs": errs[:20]}


# ================================================================ CHUYỂN PHẦN MỀM SANG WIN MỚI
def apps_export(j, dest):
    name = f"PhanMem_{os.environ.get('COMPUTERNAME', 'May')}_{time.strftime('%Y%m%d_%H%M')}.json"
    j["pct"], j["text"] = -1, "Đang lấy danh sách phần mềm đã cài (winget export)..."
    if fake():
        time.sleep(1)
        pk = ["Google.Chrome", "7zip.7zip", "VNGCorp.Zalo", "VideoLAN.VLC"]
        return {"path": str(Path(dest) / name), "dest": str(dest), "count": len(pk), "ids": pk,
                "text": f"Đã lưu danh sách {len(pk)} phần mềm vào {name} (chạy thử)."}
    out = absp(dest)
    out.mkdir(parents=True, exist_ok=True)
    f = out / name
    code, o = H["run"](["winget", "export", "-o", str(f), "--source", "winget", "--accept-source-agreements"], timeout=300)
    if not f.exists():
        raise RuntimeError("winget export lỗi: " + " ".join(o.split())[-200:])
    pk = [p["PackageIdentifier"] for s in json.loads(f.read_text(encoding="utf-8-sig")).get("Sources", []) for p in s.get("Packages", [])]
    return {"path": str(f), "dest": str(out), "count": len(pk), "ids": pk,
            "text": f"Đã lưu danh sách {len(pk)} phần mềm vào {name}. Cài Win xong mở tool, bấm 'Cài lại từ danh sách'."}


def apps_list_file(path):
    if fake():
        return ["Google.Chrome", "7zip.7zip", "VNGCorp.Zalo", "VideoLAN.VLC"]
    data = json.loads(absp(path).read_text(encoding="utf-8-sig"))
    return [p["PackageIdentifier"] for s in data.get("Sources", []) for p in s.get("Packages", [])]


def apps_import(j, path, ids=None):
    """Cài lại lần lượt từng phần mềm trong danh sách (winget install, im lặng) - có % theo số phần mềm."""
    allids = apps_list_file(path)
    ids = [x for x in (ids or allids)]
    done, skip, errs, n = [], [], [], len(ids)
    for i, pid in enumerate(ids):
        label = f"[{i + 1}/{n}] {pid}"
        if fake():
            j["pct"], j["text"] = int((i + 1) * 100 / n), label
            time.sleep(0.25)
            done.append(pid)
            continue
        cmd = ["winget", "install", "--id", pid, "-e", "--source", "winget", "--silent",
               "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"]
        code, out = run_stream(cmd, j, label, i * 100 / n, 100 / n)
        code &= 0xFFFFFFFF
        if code in mgr.WG_OK or code == 0x8A150061:
            (skip if code in (0x8A15002B, 0x8A150061) else done).append(pid)
        else:
            errs.append(f"{pid}: mã 0x{code:08X}")
    return {"done": done, "skip": skip, "errs": errs,
            "text": f"Đã cài {len(done)} phần mềm, {len(skip)} phần mềm máy đã có sẵn" + (f", {len(errs)} lỗi" if errs else "") + "."}


# ================================================================ DRIVER
CM_ERR = {1: "Cấu hình sai", 3: "Driver hỏng hoặc thiếu bộ nhớ", 10: "Thiết bị không khởi động được", 12: "Xung đột tài nguyên",
          14: "Cần khởi động lại máy", 18: "Cần cài lại driver", 19: "Lỗi registry", 21: "Đang gỡ thiết bị", 22: "Thiết bị đang bị tắt",
          24: "Không có thiết bị / thiếu driver", 28: "CHƯA CÓ DRIVER", 31: "Driver không chạy được", 32: "Dịch vụ driver bị tắt",
          37: "Driver lỗi khởi tạo", 39: "Driver hỏng hoặc thiếu", 40: "Lỗi registry dịch vụ", 41: "Driver tải được nhưng không thấy thiết bị",
          43: "Thiết bị báo lỗi (code 43)", 45: "Thiết bị không cắm", 47: "Đã tháo an toàn", 48: "Driver bị chặn", 52: "Driver chưa được ký số"}
FAKE_DRV = [
    {"name": "PCI Simple Communications Controller", "cls": "Other devices", "code": 28, "id": "PCI\\VEN_8086&DEV_A3BA"},
    {"name": "Unknown device", "cls": "Other devices", "code": 28, "id": "ACPI\\INT33A1\\0"},
    {"name": "Realtek Audio", "cls": "Sound", "code": 10, "id": "HDAUDIO\\FUNC_01&VEN_10EC"},
]


def drv_problems():
    """Thiết bị đang lỗi / thiếu driver (dấu chấm than vàng trong Device Manager)."""
    if fake():
        rows = FAKE_DRV
    else:
        code, out = _ps("Get-CimInstance Win32_PnPEntity | Where-Object { $_.ConfigManagerErrorCode -ne 0 -and $_.ConfigManagerErrorCode -ne 45 } | "
                        "Select-Object @{n='name';e={if($_.Name){$_.Name}else{$_.Description}}}, @{n='cls';e={$_.PNPClass}}, "
                        "@{n='code';e={[int]$_.ConfigManagerErrorCode}}, @{n='id';e={$_.PNPDeviceID}} | ConvertTo-Json -Compress", timeout=90)
        try:
            rows = json.loads(out) if out.strip() else []
        except ValueError:
            rows = []
        rows = rows if isinstance(rows, list) else [rows]
    for r in rows:
        r["err"] = CM_ERR.get(int(r.get("code") or 0), f"Mã lỗi {r.get('code')}")
        r["name"] = r.get("name") or "Thiết bị không tên"
    return rows


DRV_WU = r"""
$s = New-Object -ComObject Microsoft.Update.Session
$s.ClientApplicationID = 'Win AIO'
$se = $s.CreateUpdateSearcher()
$se.ServiceID = '7971f918-a847-4430-9279-4a52d1efe18d'; $se.SearchScope = 1; $se.ServerSelection = 3
$r = $se.Search("IsInstalled=0 and Type='Driver' and IsHidden=0")
$list = @(); foreach($u in $r.Updates){ $list += [pscustomobject]@{ id=$u.Identity.UpdateID; title=$u.Title; size=[int64]$u.MaxDownloadSize; date=$u.LastDeploymentChangeTime.ToString('dd/MM/yyyy'); model=$u.DriverModel; cls=$u.DriverClass } }
"""


def drv_wu_scan(j):
    j["pct"], j["text"] = -1, "Đang hỏi Windows Update driver còn thiếu / bản mới (1 - 3 phút)..."
    if fake():
        time.sleep(1.5)
        return [{"id": "a1", "title": "Intel - System - 10.1.19444.8378", "size": 1200000, "date": "12/03/2024", "cls": "System"},
                {"id": "a2", "title": "Realtek Semiconductor Corp. - MEDIA - 6.0.9600.1", "size": 48000000, "date": "05/08/2025", "cls": "MEDIA"}]
    code, out = _ps(DRV_WU + "$list | ConvertTo-Json -Compress", timeout=900)
    try:
        rows = json.loads(out) if out.strip() else []
    except ValueError:
        raise RuntimeError("Windows Update không trả lời: " + out[-300:])
    return rows if isinstance(rows, list) else [rows]


def drv_wu_install(j, ids):
    j["pct"], j["text"] = -1, f"Đang tải và cài {len(ids)} driver từ Windows Update (có thể mất vài phút)..."
    if fake():
        time.sleep(2)
        return {"text": f"Đã cài {len(ids)} driver. Nên khởi động lại máy.", "reboot": True}
    want = ",".join("'%s'" % i.replace("'", "") for i in ids)
    code, out = _ps(DRV_WU + r"""
$want = @(""" + want + r""")
$c = New-Object -ComObject Microsoft.Update.UpdateColl
foreach($u in $r.Updates){ if($want -contains $u.Identity.UpdateID){ if(-not $u.EulaAccepted){ $u.AcceptEula() }; [void]$c.Add($u) } }
if($c.Count -eq 0){ 'NONE'; return }
$d = $s.CreateUpdateDownloader(); $d.Updates = $c; [void]$d.Download()
$i = $s.CreateUpdateInstaller(); $i.Updates = $c; $res = $i.Install()
"RESULT=$($res.ResultCode);REBOOT=$($res.RebootRequired)"
""", timeout=3600)
    m = re.search(r"RESULT=(\d+);REBOOT=(\w+)", out)
    if not m:
        raise RuntimeError("Cài driver lỗi: " + out[-300:])
    ok = m.group(1) in ("2", "3")          # 2 = thành công, 3 = thành công một phần
    reboot = m.group(2).lower() == "true"
    msg = ("Đã cài driver." if m.group(1) == "2" else "Đã cài một phần driver.") if ok else f"Cài driver không thành công (mã {m.group(1)})."
    if reboot:
        msg += " Cần khởi động lại máy."
    return {"text": msg, "reboot": reboot}


# ================================================================ THIẾT LẬP MÁY MỚI
def setup_info():
    if fake():
        return {"pc": "DESKTOP-ABC123", "users": [{"name": "Admin", "enabled": True, "pw": True, "admin": True},
                                                {"name": "KeToan", "enabled": True, "pw": False, "admin": False}],
                "unikey": r"C:\Program Files\UniKey\UniKeyNT.exe", "unikey_auto": False, "chrome": True}
    code, out = _ps(r"""
$adm = @(); try { $adm = (Get-LocalGroupMember -SID 'S-1-5-32-544' -ErrorAction Stop | ForEach-Object { ($_.Name -split '\\')[-1] }) } catch {}
$u = Get-LocalUser | Where-Object { $_.Name -notin 'DefaultAccount','WDAGUtilityAccount','Guest' } | ForEach-Object {
  [pscustomobject]@{ name=$_.Name; enabled=[bool]$_.Enabled; pw=[bool]$_.PasswordRequired; admin=($adm -contains $_.Name) } }
[pscustomobject]@{ pc=$env:COMPUTERNAME; users=@($u) } | ConvertTo-Json -Compress -Depth 4""", timeout=60)
    try:
        d = json.loads(out)
    except ValueError:
        d = {"pc": os.environ.get("COMPUTERNAME", ""), "users": []}
    d["users"] = d.get("users") or []
    d["unikey"] = str(_unikey_path() or "")
    d["unikey_auto"] = _run_get("UniKey") is not None
    d["chrome"] = bool(_chrome_path())
    return d


def _unikey_path():
    cands = []
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""), os.environ.get("LOCALAPPDATA", ""),
                 os.environ.get("SystemDrive", "C:") + "\\"):
        if base:
            cands += [Path(base) / "UniKey" / "UniKeyNT.exe", Path(base) / "unikey" / "UniKeyNT.exe"]
    wg = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if wg.exists():
        cands += list(wg.glob("UniKey.UniKey*/**/UniKeyNT.exe"))
    for c in cands:
        if c.exists():
            return c
    return None


def _chrome_path():
    for base in (os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""), os.environ.get("LOCALAPPDATA", "")):
        p = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
        if base and p.exists():
            return p
    return None


def _run_get(name):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def _valid_name(n, maxlen):
    n = (n or "").strip()
    if not n or len(n) > maxlen or re.search(r'[\\/:*?"<>|\[\];=+,@ ]', n):
        return None
    return n


def setup_rename(name):
    n = _valid_name(name, 15)
    if not n or n.isdigit():
        return "Tên máy 1-15 ký tự, không dấu cách, không ký tự đặc biệt, không toàn số. VD: KETOAN-01"
    if fake():
        return ""
    code, out = _ps(f"Rename-Computer -NewName '{n}' -Force -ErrorAction Stop; 'OK'", timeout=60)
    if "OK" not in out:
        return "Không đổi được tên máy: " + out[-200:]
    H["history"]("Đổi tên máy", n, "Xong", "Khởi động lại để áp dụng")
    return ""


def setup_user(name, pw, admin):
    n = _valid_name(name, 20)
    if not n:
        return "Tên tài khoản 1-20 ký tự, không dấu cách, không ký tự đặc biệt."
    if fake():
        return ""
    pw = pw or ""
    esc = pw.replace("'", "''")
    script = (f"$p = if('{esc}'){{ ConvertTo-SecureString '{esc}' -AsPlainText -Force }} else {{ $null }}; "
              f"if($p){{ New-LocalUser -Name '{n}' -Password $p -PasswordNeverExpires -ErrorAction Stop | Out-Null }} "
              f"else {{ New-LocalUser -Name '{n}' -NoPassword -ErrorAction Stop | Out-Null; Set-LocalUser -Name '{n}' -PasswordNeverExpires $true }}; "
              f"Add-LocalGroupMember -SID 'S-1-5-32-545' -Member '{n}' -ErrorAction SilentlyContinue; "
              + (f"Add-LocalGroupMember -SID 'S-1-5-32-544' -Member '{n}' -ErrorAction Stop; " if admin else "") + "'OK'")
    code, out = _ps(script, timeout=60)
    if "OK" not in out:
        return "Không tạo được tài khoản: " + out[-200:]
    H["history"]("Tạo tài khoản", n, "Xong", "Admin" if admin else "Thường")
    return ""


def setup_nopass(name):
    """Bỏ mật khẩu tài khoản cục bộ (máy chỉ 1 tài khoản sẽ tự vào thẳng Windows)."""
    n = _valid_name(name, 20)
    if not n:
        return "Tên tài khoản không hợp lệ."
    if fake():
        return ""
    code, out = _ps(f"$u = Get-LocalUser -Name '{n}' -ErrorAction Stop; "
                    "if($u.PrincipalSource -ne 'Local'){ 'MSA'; return }; "
                    f"Set-LocalUser -Name '{n}' -Password (New-Object System.Security.SecureString) -ErrorAction Stop; "
                    f"Set-LocalUser -Name '{n}' -PasswordNeverExpires $true; "
                    "New-Item 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\PasswordLess\\Device' -Force | Out-Null; "
                    "Set-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\PasswordLess\\Device' DevicePasswordLessBuildVersion 0 -Type DWord; 'OK'",
                    timeout=60)
    if "MSA" in out:
        return "Tài khoản này đăng nhập bằng tài khoản Microsoft - không bỏ mật khẩu được ở đây (dùng tài khoản cục bộ)."
    if "OK" not in out:
        return "Không bỏ được mật khẩu: " + out[-200:]
    H["history"]("Bỏ mật khẩu đăng nhập", n, "Xong", "")
    return ""


def setup_browser():
    """Windows 10/11 không cho phần mềm tự đặt trình duyệt mặc định - mở đúng trang để bấm 1 lần."""
    if fake():
        return "Đã mở trang chọn trình duyệt mặc định (chạy thử)."
    c = _chrome_path()
    if c:
        subprocess.Popen([str(c), "--make-default-browser"], creationflags=NOWIN)
        return "Chrome đã yêu cầu làm trình duyệt mặc định - trong cửa sổ Cài đặt vừa mở, bấm 'Đặt mặc định' cho Google Chrome."
    os.startfile("ms-settings:defaultapps")
    return "Máy chưa có Chrome (cài ở tab Cài phần mềm). Đã mở trang Ứng dụng mặc định."


def setup_unikey(on):
    import winreg
    p = _unikey_path()
    if on and not p:
        return "Không tìm thấy UniKey trên máy - cài UniKey ở tab Cài phần mềm trước."
    if fake():
        return ""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, "UniKey", 0, winreg.REG_SZ, f'"{p}"')
        else:
            try:
                winreg.DeleteValue(k, "UniKey")
            except OSError:
                pass
    if on and not mgr.proc_running(["UniKeyNT.exe"]):
        subprocess.Popen([str(p)], creationflags=NOWIN)
    return ""


# ================================================================ NHIỆT ĐỘ CPU (PDH, không cần driver)
class _Pdh:
    """Đọc bộ đếm hiệu năng Windows bằng pdh.dll (nhanh, không mở PowerShell mỗi lần)."""

    def __init__(self, paths):
        self.ok = False
        try:
            self.pdh = ctypes.windll.pdh
            self.q = ctypes.c_void_p()
            if self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.q)):
                return
            self.c = {}
            for k, p in paths.items():
                h = ctypes.c_void_p()
                if not self.pdh.PdhAddEnglishCounterW(self.q, p, 0, ctypes.byref(h)):
                    self.c[k] = h
            self.pdh.PdhCollectQueryData(self.q)
            self.ok = bool(self.c)
        except Exception:                               # noqa: BLE001
            self.ok = False

    def read(self):
        """Trả {tên: [giá trị của từng phiên bản]}."""
        out = {}
        if not self.ok:
            return out

        class FMT(ctypes.Structure):
            _fields_ = [("status", ctypes.c_ulong), ("pad", ctypes.c_ulong), ("val", ctypes.c_double)]

        class ITEM(ctypes.Structure):
            _fields_ = [("name", ctypes.c_wchar_p), ("fmt", FMT)]
        self.pdh.PdhCollectQueryData(self.q)
        for k, h in self.c.items():
            size, cnt = ctypes.c_ulong(0), ctypes.c_ulong(0)
            self.pdh.PdhGetFormattedCounterArrayW(h, 0x200, ctypes.byref(size), ctypes.byref(cnt), None)
            if not size.value:
                continue
            buf = (ctypes.c_byte * size.value)()
            if self.pdh.PdhGetFormattedCounterArrayW(h, 0x200, ctypes.byref(size), ctypes.byref(cnt), buf):
                continue
            arr = ctypes.cast(buf, ctypes.POINTER(ITEM))
            out[k] = [arr[i].fmt.val for i in range(cnt.value) if arr[i].fmt.status in (0, 1)]
        return out


_PDH = {"q": None, "t": 0, "v": None, "lock": threading.Lock(), "acpi": None}


def cpu_temp():
    """Nhiệt độ cao nhất các vùng nhiệt (°C) - đọc từ cảm biến ACPI của Windows. Máy không có cảm biến -> None."""
    if fake():
        import random
        return round(random.uniform(48, 63), 1)
    with _PDH["lock"]:
        if time.time() - _PDH["t"] < 2.5:
            return _PDH["v"]
        _PDH["t"] = time.time()
        if _PDH["q"] is None:
            _PDH["q"] = _Pdh({"t": r"\Thermal Zone Information(*)\High Precision Temperature",
                              "t2": r"\Thermal Zone Information(*)\Temperature",
                              "perf": r"\Processor Information(_Total)\% Processor Performance",
                              "freq": r"\Processor Information(_Total)\Processor Frequency"})
        d = _PDH["q"].read()
        vals = [v / 10 - 273.15 for v in d.get("t", []) if v > 2000] or [v - 273.15 for v in d.get("t2", []) if v > 200]
        if not vals and _PDH["acpi"] is not False:          # máy không có bộ đếm -> thử ACPI (WMI) 1 lần mỗi 15 giây
            if time.time() - (_PDH.get("acpi_t") or 0) > 15:
                _PDH["acpi_t"] = time.time()
                code, out = _ps("(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop).CurrentTemperature", timeout=20)
                nums = [int(x) for x in re.findall(r"\d+", out or "")]
                if nums:
                    _PDH["acpi"] = True
                    _PDH["acpi_v"] = [n / 10 - 273.15 for n in nums if n > 2000]
                else:
                    _PDH["acpi"] = False
            vals = _PDH.get("acpi_v") or []
        vals = [v for v in vals if 5 < v < 125]
        _PDH["v"] = round(max(vals), 1) if vals else None
        _PDH["perf"] = (d.get("perf") or [None])[0]
        _PDH["freq"] = (d.get("freq") or [None])[0]
        return _PDH["v"]


def cpu_clock():
    """(MHz hiện tại, % so với xung gốc) - để biết CPU có bị hạ xung vì nóng không."""
    if fake():
        import random
        p = random.uniform(70, 115)
        return int(2600 * p / 100), round(p)
    cpu_temp()
    perf, freq = _PDH.get("perf"), _PDH.get("freq")
    if perf and freq:
        return int(freq * perf / 100), round(perf)
    return None, None


# ================================================================ TEST HIỆU NĂNG
def bench_disk(j, drive="C"):
    """Đo tốc độ ổ cứng bằng WinSAT có sẵn trong Windows: đọc / ghi tuần tự, đọc ngẫu nhiên 4K."""
    drive = (drive or "C").strip(":\\ ").upper()[:1] or "C"
    tests = [("seq_read", "Đọc tuần tự", ["-seq", "-read"]), ("seq_write", "Ghi tuần tự", ["-seq", "-write"]),
             ("rnd_read", "Đọc ngẫu nhiên 4K", ["-ran", "-read", "-ransize", "4096"])]
    res = {}
    for i, (k, name, args) in enumerate(tests):
        if j.get("stop"):
            raise RuntimeError("Đã dừng")
        j["pct"], j["text"] = int(i * 100 / len(tests)), f"Ổ {drive}: đang đo {name}..."
        if fake():
            time.sleep(0.8)
            res[k] = {"name": name, "mbs": {"seq_read": 3120.5, "seq_write": 2480.2, "rnd_read": 412.7}[k]}
            continue
        code, out = H["run"](["winsat", "disk", "-drive", drive] + args, timeout=300)
        m = re.search(r"Disk\s+.*?([\d.,]+)\s*MB/s", out or "")
        res[k] = {"name": name, "mbs": float(m.group(1).replace(",", "")) if m else None,
                  "err": None if m else " ".join((out or "").split())[-160:]}
    j["pct"] = 100
    sr = (res.get("seq_read") or {}).get("mbs") or 0
    kind = "SSD NVMe" if sr > 1500 else "SSD SATA" if sr > 350 else "HDD / ổ chậm" if sr else "?"
    return {"drive": drive, "res": res, "kind": kind}


def _burn(stop):
    """Vòng tính SHA-256 trên khối 4 MB: hashlib nhả GIL nên mỗi luồng chiếm trọn 1 nhân CPU, không cần mở tiến trình mới."""
    import hashlib
    buf = os.urandom(4 << 20)
    while not stop.is_set():
        hashlib.sha256(buf).digest()


def bench_cpu(j, secs=60):
    """Chạy tải 100% toàn bộ nhân CPU trong secs giây, ghi lại % CPU, nhiệt độ, xung nhịp mỗi giây."""
    secs = max(15, min(600, int(secs or 60)))
    n = os.cpu_count() or 4
    series, stop = [], threading.Event()
    try:
        if not fake():
            for _ in range(n):
                threading.Thread(target=_burn, args=(stop,), daemon=True).start()
        t0 = time.time()
        while time.time() - t0 < secs:
            if j.get("stop"):
                break
            time.sleep(1)
            t = cpu_temp()
            mhz, pct = cpu_clock()
            load = H["live"]()["cpu"] if H.get("live") else None
            series.append({"s": round(time.time() - t0), "cpu": load, "temp": t, "mhz": mhz, "perf": pct})
            el = time.time() - t0
            j["pct"] = int(el * 100 / secs)
            j["text"] = (f"Đang chạy tải {n} luồng: {int(el)}/{secs} giây · CPU {load if load is not None else '?'}%"
                         + (f" · {t}°C" if t else "") + (f" · {mhz} MHz" if mhz else ""))
    finally:
        stop.set()
    temps = [x["temp"] for x in series if x["temp"]]
    perfs = [x["perf"] for x in series if x["perf"]]
    out = {"threads": n, "secs": secs, "series": series,
           "tmax": max(temps) if temps else None, "tavg": round(sum(temps) / len(temps), 1) if temps else None,
           "perf_min": min(perfs) if perfs else None, "perf_avg": round(sum(perfs) / len(perfs)) if perfs else None}
    tail = perfs[len(perfs) // 2:] if perfs else []
    out["throttle"] = bool(tail and min(tail) < 60)
    return out


# ================================================================ USB BOOT (VENTOY)
FAKE_USB = [{"num": 2, "model": "SanDisk Ultra USB 3.0", "size": 32_000_000_000, "letters": "E", "labels": "USB", "ventoy": False},
            {"num": 3, "model": "Kingston DataTraveler", "size": 64_000_000_000, "letters": "F,G", "labels": "Ventoy,VTOYEFI", "ventoy": True}]


def usb_disks():
    """Ổ USB đang cắm (chỉ ổ BusType USB, không bao giờ lấy ổ Windows)."""
    if fake():
        return FAKE_USB
    code, out = _ps(r"""
$sys = (Get-Partition -DriveLetter ($env:SystemDrive.TrimEnd(':')) -ErrorAction SilentlyContinue).DiskNumber
Get-Disk | Where-Object { $_.BusType -eq 'USB' -and $_.Number -ne $sys } | ForEach-Object {
  $parts = Get-Partition -DiskNumber $_.Number -ErrorAction SilentlyContinue
  $vols = $parts | ForEach-Object { Get-Volume -Partition $_ -ErrorAction SilentlyContinue }
  [pscustomobject]@{ num=$_.Number; model=$_.FriendlyName; size=[int64]$_.Size
    letters=(($parts | Where-Object DriveLetter | ForEach-Object { $_.DriveLetter }) -join ',')
    labels=(($vols | Where-Object FileSystemLabel | ForEach-Object { $_.FileSystemLabel }) -join ',') } } | ConvertTo-Json -Compress""", timeout=60)
    try:
        rows = json.loads(out) if out.strip() else []
    except ValueError:
        rows = []
    rows = rows if isinstance(rows, list) else [rows]
    for r in rows:
        r["ventoy"] = "Ventoy" in (r.get("labels") or "")
    return rows


def _ventoy_dir(j):
    d = data_dir("Tools", "Ventoy")
    exe = next(d.rglob("Ventoy2Disk.exe"), None)
    try:                                            # bản TEST v6.1: luôn so với bản mới nhất trên GitHub (vd 1.1.19)
        url, tag = H["gh"](r"github:ventoy/Ventoy|windows\.zip$")
    except Exception:                               # noqa: BLE001 - không có mạng: dùng bản đã tải
        if exe:
            return exe
        raise
    ver = tag.lstrip("vV")
    if exe and ("ventoy-" + ver) in str(exe).replace("\\", "/").lower():
        return exe                                  # đã có đúng bản mới nhất
    import requests
    j["text"] = f"Đang tải Ventoy {ver} (bản mới nhất)..."
    zp = d / "ventoy.zip"
    with requests.get(url, stream=True, timeout=30) as r:
        r.raise_for_status()
        with open(zp, "wb") as fh:
            for ch in r.iter_content(1 << 20):
                fh.write(ch)
    shutil.rmtree(d / "bin", ignore_errors=True)
    with zipfile.ZipFile(zp) as z:
        z.extractall(d / "bin")
    exe = next((d / "bin").rglob("Ventoy2Disk.exe"), None)
    if not exe:
        raise RuntimeError("Gói Ventoy tải về không có Ventoy2Disk.exe")
    return exe


def ventoy_install(j, num, gpt=False):
    """Cài Ventoy vào USB số num (XÓA SẠCH USB). Kiểm tra lại đúng là ổ USB ngay trước khi chạy."""
    num = int(num)
    disk = next((d for d in usb_disks() if int(d["num"]) == num), None)
    if not disk:
        raise RuntimeError("Không thấy USB số %d (đã rút ra?). Bấm Làm mới." % num)
    if fake():
        for i in range(0, 101, 10):
            j["pct"], j["text"] = i, f"Đang cài Ventoy vào {disk['model']}: {i}%"
            time.sleep(0.15)
        return {"text": f"Đã cài Ventoy vào {disk['model']}. Chép file ISO vào ổ 'Ventoy' là boot được.", "letter": "E"}
    exe = _ventoy_dir(j)
    wd = exe.parent
    for f in ("cli_percent.txt", "cli_done.txt", "cli_log.txt"):
        (wd / f).unlink(missing_ok=True)
    cmd = [str(exe), "VTOYCLI", "/I", f"/PhyDrive:{num}", "/NOUSBCheck"] + (["/GPT"] if gpt else [])
    p = subprocess.Popen(cmd, cwd=str(wd), creationflags=NOWIN)
    while p.poll() is None:
        time.sleep(0.5)
        try:
            v = int((wd / "cli_percent.txt").read_text().strip() or 0)
            j["pct"], j["text"] = v, f"Đang cài Ventoy vào {disk['model']}: {v}%"
        except (OSError, ValueError):
            j["text"] = f"Đang cài Ventoy vào {disk['model']}..."
    try:
        done = (wd / "cli_done.txt").read_text().strip()
    except OSError:
        done = str(p.returncode)
    if done != "0":
        log = ""
        try:
            log = (wd / "cli_log.txt").read_text(errors="ignore")[-400:]
        except OSError:
            pass
        raise RuntimeError("Cài Ventoy không thành công. " + log)
    time.sleep(3)
    d2 = next((d for d in usb_disks() if int(d["num"]) == num), {})
    letter = (d2.get("letters") or "").split(",")[0]
    return {"text": f"Đã cài Ventoy vào {disk['model']}" + (f" (ổ {letter}:)" if letter else "") + ". Chép file ISO vào là boot được.",
            "letter": letter}


def ventoy_copy(j, iso, letter):
    """Chép file ISO vào ổ USB Ventoy (có %)."""
    src = absp(iso)
    letter = (letter or "").strip(":\\ ").upper()[:1]
    if not letter:
        raise RuntimeError("Chưa chọn ổ USB Ventoy.")
    dst = Path(f"{letter}:\\") / src.name
    if fake():
        for i in range(0, 101, 5):
            j["pct"], j["text"] = i, f"Đang chép {src.name} vào {letter}: {i}%"
            time.sleep(0.05)
        return {"text": f"Đã chép {src.name} vào USB {letter}:. Cắm USB vào máy cần cài, chọn boot từ USB."}
    if not src.is_file():
        raise RuntimeError(f"Không thấy file: {src}")
    size = src.stat().st_size
    free = shutil.disk_usage(f"{letter}:\\").free
    if size > free:
        raise RuntimeError(f"USB không đủ chỗ: cần {human(size)}, còn {human(free)}.")
    done, part = 0, dst.with_name(dst.name + ".tmp")
    with open(src, "rb") as fi, open(part, "wb") as fo:
        while True:
            if j.get("stop"):
                fo.close()
                part.unlink(missing_ok=True)
                raise RuntimeError("Đã dừng")
            b = fi.read(8 << 20)
            if not b:
                break
            fo.write(b)
            done += len(b)
            j["pct"], j["text"] = int(done * 100 / max(1, size)), f"Đang chép {src.name}: {human(done)} / {human(size)}"
        fo.flush()
        os.fsync(fo.fileno())
    if dst.exists():
        dst.unlink()
    part.rename(dst)
    return {"text": f"Đã chép {src.name} vào USB {letter}:. Cắm USB vào máy cần cài, chọn boot từ USB."}


def iso_files():
    """File .iso trong Data\\ISO (đã tải bằng Kho ISO)."""
    d = Path(H["data"]) / "ISO" if H.get("data") else None
    if fake():
        return [{"path": r"D:\WinAIO\Data\ISO\Win11_25H2_English_x64.iso", "name": "Win11_25H2_English_x64.iso", "size": 5_800_000_000}]
    if not d or not d.exists():
        return []
    return [{"path": str(f), "name": f.name, "size": f.stat().st_size} for f in sorted(d.glob("*.iso"))]


# ================================================================ KHO DRIVER IRST (Intel RST / VMD)
# Máy Intel đời 11 trở lên bật VMD: lúc cài Win không thấy ổ cứng -> chép driver này vào USB, bấm "Load driver".
# Bản TEST: 4 bản Intel RST giống Win11 Builder (đọc trang Intel lấy link SetupRST.exe mới nhất, không được thì dùng link dự phòng),
# tải SetupRST.exe rồi chạy "-extractdrivers" để lấy thư mục driver nạp lúc cài Win. Thêm nút driver Wi-Fi Intel cho IT admin.
_INTEL_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
             "Accept": "text/html,application/xhtml+xml,*/*", "Accept-Language": "en-US,en;q=0.9"}
IRST = [
    {"key": "CoreUltra3", "ver": "21.1.0.1006.2", "gen": "Intel Core Ultra Series 3",
     "page": "https://www.intel.com/content/www/us/en/download/920456/", "fb": "https://downloadmirror.intel.com/920457/SetupRST.exe"},
    {"key": "Gen12-15", "ver": "20.4.0.1006.1", "gen": "Intel Core đời 12 - 15 (cả Core Ultra Series 1, 2)",
     "page": "https://www.intel.com/content/www/us/en/download/930427/intel-rapid-storage-technology-intel-rst-installation-for-12th-to-15th-gen-platforms.html",
     "fb": "https://downloadmirror.intel.com/930430/SetupRST.exe"},
    {"key": "Gen10-11", "ver": "18.7.6.1010.3", "gen": "Intel Core đời 10 - 11",
     "page": "https://www.intel.com/content/www/us/en/download/19512/intel-rapid-storage-technology-driver-installation-software-with-intel-optane-memory-10th-and-11th-gen-platforms.html",
     "fb": "https://downloadmirror.intel.com/773229/SetupRST.exe"},
    {"key": "Gen8-9", "ver": "17.11.3.1010.2", "gen": "Intel Core đời 8 - 9",
     "page": "https://www.intel.com/content/www/us/en/download/19755/intel-rapid-storage-technology-driver-installation-software-with-intel-optane-memory-8th-and-9th-gen-platforms.html",
     "fb": "https://downloadmirror.intel.com/773230/SetupRST.exe"},
]
WIFI = {"ver": "24.80.0",
        "page": "https://www.intel.com/content/www/us/en/download/18231/intel-proset-wireless-software-and-wi-fi-drivers-for-it-administrators.html",
        "fb": "https://downloadmirror.intel.com/930341/WiFi-24.80.0-Driver64-Win10-Win11.zip"}


def _cpu_gen(name):
    """(đời CPU Intel, cần IRST?) theo tên CPU. Core Ultra: "Ultra1/2/3" theo số đầu của mã (vd Ultra 7 155H -> Ultra1)."""
    if "intel" not in name.lower():
        return None, False
    m = re.search(r"Ultra\s*X?\d+\s+(\d)\d\d", name, re.I)
    if m:
        return "Ultra" + m.group(1), True
    if re.search(r"Core\(TM\)\s*Ultra|Core Ultra", name, re.I):
        return "Ultra1", True
    m = re.search(r"(\d+)(?:st|nd|rd|th)\s+Gen", name, re.I)
    if m:
        g = int(m.group(1))
    else:
        m = re.search(r"i\d-?(\d{4,5})", name, re.I)
        if not m:
            return None, False
        n = m.group(1)
        g = int(n[:2]) if len(n) >= 5 else int(n[:1])
    return g, g >= 11


def _irst_fit(gen):
    if gen is None:
        return None
    if isinstance(gen, str):
        return "CoreUltra3" if gen in ("Ultra3", "Ultra4") else "Gen12-15"
    return "Gen12-15" if gen >= 12 else "Gen10-11" if gen >= 10 else "Gen8-9" if gen >= 8 else None


def irst_info():
    if fake():
        cpu = "13th Gen Intel(R) Core(TM) i5-13400"
    else:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except OSError:
            cpu = ""
    gen, need = _cpu_gen(cpu)
    fit = _irst_fit(gen)
    rows = [dict(key=it["key"], ver=it["ver"], gen=it["gen"], page=it["page"], fit=it["key"] == fit) for it in IRST]
    g = gen if not isinstance(gen, str) else ("Core Ultra Series " + gen[5:])
    return {"cpu": cpu, "gen": g, "need": need, "list": rows,
            "wifi": {"ver": WIFI["ver"], "page": WIFI["page"]}}


def _intel_link(page, kind, fb):
    """Đọc trang tải của Intel lấy link mới nhất (giống Win11 Builder). Trả về (link, phiên bản, ghi chú)."""
    import requests
    try:
        html = requests.get(page, headers=_INTEL_UA, timeout=25).text.replace("\\/", "/")
    except Exception as e:                  # noqa: BLE001
        return fb, "", f"không đọc được trang Intel ({e.__class__.__name__}) - dùng link dự phòng"
    links = list(dict.fromkeys(m.group(0) for m in re.finditer(r"https?://downloadmirror\.intel\.com/(\d+)/[^\"'\s<>\\]+", html)))
    if kind == "wifi":
        z = next((u for u in links if re.search(r"WiFi-[\d.]+-Driver64-Win10-Win11\.zip$", u, re.I)), None)
        if z:
            return z, re.search(r"WiFi-([\d.]+)-", z).group(1), ""
    else:
        mv = re.search(r"Driver\s*\(?\s*(\d+\.\d+\.\d+\.\d+(?:\.\d+)?)", html)
        ver = mv.group(1) if mv else ""
        ex = next((u for u in links if u.lower().endswith("/setuprst.exe")), None)
        if ex:
            return ex, ver, ""
        mid = next((re.search(r"intel\.com/(\d+)/", u).group(1) for u in links), None)
        if mid:
            return f"https://downloadmirror.intel.com/{mid}/SetupRST.exe", ver, ""
    return fb, "", "trang Intel không có link tải trực tiếp - dùng link dự phòng"


def _dest_dir(dest):
    d = absp(dest) if dest else (absp("Data/Driver") if fake() else data_dir("Driver"))
    d.mkdir(parents=True, exist_ok=True)
    return d


def _rst_extract(j, exe, out):
    j["pct"], j["text"] = -1, "Đang giải nén driver (SetupRST.exe -extractdrivers)..."
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(exe), "-extractdrivers", str(out)], timeout=300, creationflags=0x08000000)
    if not any(out.rglob("*.inf")):
        raise RuntimeError("Giải nén SetupRST.exe không ra file driver (.inf) - thử chạy lại tool bằng quyền Admin.")
    return out


_LOAD_HELP = ("Lúc cài Win không thấy ổ cứng: bấm 'Load driver' → Browse → chọn thư mục này (hoặc thư mục VMD bên trong), "
              "bỏ tick 'Hide drivers...' nếu không thấy, chọn 'Intel RST VMD Controller' → Next.")


def irst_get(j, key, dest="", local=""):
    """Tải SetupRST.exe (hoặc dùng file .exe / .zip có sẵn) rồi lấy driver ra thư mục dest (thường là gốc USB cài Win)."""
    it = next((x for x in IRST if x["key"] == key), None)
    if not it and not local:
        raise RuntimeError("Không có bản driver này")
    dest = _dest_dir(dest)
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã lấy driver vào {dest}\\IRST_{key or Path(local).stem}.", "dest": str(dest)}
    if local:
        src = absp(local)
        if src.suffix.lower() == ".zip":
            out = _extract_zip(src, dest)
        else:
            out = _rst_extract(j, src, dest / ("IRST_" + src.stem))
        return {"text": f"Đã lấy driver vào {out}. " + _LOAD_HELP, "dest": str(out)}
    j["pct"], j["text"] = -1, "Đang hỏi trang Intel bản RST mới nhất..."
    url, ver, note = _intel_link(it["page"], "rst", it["fb"])
    ver = ver or it["ver"]
    import apple
    exe = Path(apple.dl_files(j, [{"name": "SetupRST.exe", "url": url, "size": 0}], data_dir("Driver", "RST_" + key), "Intel RST " + ver)["path"])
    out = _rst_extract(j, exe, dest / f"IRST_{key}_{ver}")
    return {"text": f"Đã lấy driver Intel RST {ver} vào {out}." + (f" ({note})" if note else "") + " " + _LOAD_HELP, "dest": str(out)}


def wifi_get(j, dest=""):
    """Tải gói driver Wi-Fi Intel cho IT admin (Driver64 .zip, mới nhất trên trang Intel) rồi giải nén vào dest."""
    dest = _dest_dir(dest)
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã giải nén driver Wi-Fi Intel vào {dest}\\IntelWiFi_{WIFI['ver']}.", "dest": str(dest)}
    j["pct"], j["text"] = -1, "Đang hỏi trang Intel bản Wi-Fi mới nhất..."
    url, ver, note = _intel_link(WIFI["page"], "wifi", WIFI["fb"])
    ver = ver or WIFI["ver"]
    import apple
    zp = Path(apple.dl_files(j, [{"name": url.rsplit("/", 1)[-1], "url": url, "size": 0}], data_dir("Driver", "WiFi"), "Intel Wi-Fi " + ver)["path"])
    j["pct"], j["text"] = 99, "Đang giải nén driver Wi-Fi..."
    out = dest / f"IntelWiFi_{ver}"
    with zipfile.ZipFile(zp) as z:
        z.extractall(out)
    return {"text": f"Đã giải nén driver Wi-Fi Intel {ver} vào {out}." + (f" ({note})" if note else "")
                    + " Lúc cài Win chưa có mạng: bấm 'Load driver' / hoặc vào Device Manager → Update driver → chọn thư mục này.", "dest": str(out)}


def _extract_zip(zp, dest):
    zp, dest = Path(zp), Path(dest)
    out = dest / zp.stem
    with zipfile.ZipFile(zp) as z:
        names = z.namelist()
        top = {n.split("/")[0] for n in names if n.strip("/")}
        z.extractall(dest if top == {zp.stem} else out)       # zip đã có sẵn thư mục cùng tên -> không lồng 2 lớp
    return out


# ================================================================ GPU: bộ nhớ đồ họa (VRAM) đang dùng + tải 3D (PDH, không cần driver riêng)
_GPU = {"q": None, "t": 0, "v": None, "total": None, "lock": threading.Lock()}


def _vram_total():
    """Dung lượng VRAM lớn nhất trong các card (registry của driver), bỏ qua card ảo Microsoft Basic."""
    import winreg
    best = 0
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(k, i)
                except OSError:
                    break
                i += 1
                try:
                    with winreg.OpenKey(k, sub) as s:
                        try:
                            desc = winreg.QueryValueEx(s, "DriverDesc")[0]
                        except OSError:
                            desc = ""
                        if "basic" in desc.lower():
                            continue
                        val = None
                        for n in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
                            try:
                                val = winreg.QueryValueEx(s, n)[0]
                                break
                            except OSError:
                                pass
                        if isinstance(val, bytes):
                            val = int.from_bytes(val[:8], "little")
                        if isinstance(val, int) and val > best:
                            best = val
                except OSError:
                    pass
    except OSError:
        pass
    return best or None


def gpu_usage():
    """{used, total (byte), pct (% VRAM), load (% tải 3D)} - máy không đọc được -> None."""
    if fake():
        import random
        tot = 12 * 1024 ** 3
        used = int(tot * random.uniform(0.25, 0.45))
        return {"used": used, "total": tot, "pct": round(used * 100 / tot), "load": random.randint(3, 30)}
    with _GPU["lock"]:
        if time.time() - _GPU["t"] < 1.2:
            return _GPU["v"]
        _GPU["t"] = time.time()
        if _GPU["q"] is None:
            _GPU["q"] = _Pdh({"ded": r"\GPU Adapter Memory(*)\Dedicated Usage",
                              "eng": r"\GPU Engine(*engtype_3D)\Utilization Percentage"})
            _GPU["total"] = _vram_total()
        d = _GPU["q"].read()
        ded = d.get("ded") or []
        if not ded:
            _GPU["v"] = None
            return None
        used, tot = int(max(ded)), _GPU["total"]
        if not tot or tot < used:
            tot = None
        load = min(100, round(sum(d.get("eng") or [])))
        _GPU["v"] = {"used": used, "total": tot, "pct": round(used * 100 / tot) if tot else None, "load": load}
        return _GPU["v"]


# ================================================================ RUFUS (tạo USB boot Windows / Linux)
RUFUS = r"github:pbatard/rufus|^rufus-[\d.]+p\.exe$"          # bản portable chính chủ (rufus.ie lấy file từ GitHub này)


def rufus_run(j):
    """Tải Rufus portable bản mới nhất (đã có thì dùng lại) rồi mở lên."""
    j["pct"], j["text"] = -1, "Đang hỏi bản Rufus mới nhất..."
    url, tag = H["gh"](RUFUS)
    name = url.rsplit("/", 1)[-1]
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã mở {name} (chạy thử)."}
    d = data_dir("Tools", "Rufus")
    exe = d / name
    if not exe.exists():
        import apple
        apple.dl_files(j, [{"name": name, "url": url, "size": 0}], d, "Rufus " + tag)
        for old in d.glob("rufus-*.exe"):
            if old.name != name:
                old.unlink(missing_ok=True)
    subprocess.Popen([str(exe)], cwd=str(d))
    return {"text": f"Đã mở Rufus {tag.lstrip('v')} (bản portable, lưu trong Data\\Tools\\Rufus)."}


# ================================================================ WIN11 BUILDER (Kho bộ cài WIN) - bản TEST v6.0
W11B = r"github:laocuumon1982-cpu/Win11-Builder|^Win11Builder\.exe$"


W11B_ZIP = "Win11Builder_v1.17.zip"      # bản TEST: Win11 Builder nhúng sẵn trong tool (không lấy trên GitHub)


def w11b_run(j):
    """Mở Win11 Builder bằng quyền Admin: lấy bản nhúng sẵn trong tool (không có thì tải bản mới nhất từ GitHub)."""
    exe, d, tag = w11b_prepare(j)
    if fake():
        return {"text": f"Đã mở Win11 Builder {tag} (chạy thử)."}
    ctypes.windll.shell32.ShellExecuteW(None, "runas", str(exe), None, str(d), 1)
    return {"text": f"Đã mở Win11 Builder {tag} (quyền Admin) - lưu trong Data\\Tools\\Win11Builder."}


def w11b_prepare(j):
    """Giải nén / tải Win11 Builder vào Data\\Tools\\Win11Builder\\<bản>, trả (exe, thư mục, bản). Giữ config.json của bản cũ."""
    emb = _embed_file(W11B_ZIP)
    if emb.exists() or fake():
        url, tag = "", "v" + re.search(r"v([\d.]+)\.zip$", W11B_ZIP).group(1)
    else:
        j["pct"], j["text"] = -1, "Đang hỏi bản Win11 Builder mới nhất..."
        url, tag = H["gh"](W11B)
    if fake():
        time.sleep(0.5)
        d = Path(H["data"]) / "Tools" / "Win11Builder" / tag
        return d / "Win11Builder.exe", d, tag
    root = data_dir("Tools", "Win11Builder")
    d = root / (re.sub(r"[^\w.-]", "_", tag) or "latest")
    exe = d / "Win11Builder.exe"
    if not exe.exists():
        d.mkdir(parents=True, exist_ok=True)
        if url:
            import apple
            apple.dl_files(j, [{"name": "Win11Builder.exe", "url": url, "size": 0}], d, "Win11 Builder " + tag)
        else:
            j["pct"], j["text"] = -1, "Đang giải nén Win11 Builder nhúng sẵn..."
            with zipfile.ZipFile(emb) as z:
                n = next(x for x in z.namelist() if x.lower().endswith("win11builder.exe"))
                exe.write_bytes(z.read(n))
        for old in root.iterdir():                  # bỏ bản cũ (giữ config.json của bản cũ: chép sang bản mới)
            if old.is_dir() and old != d:
                if (old / "config.json").exists() and not (d / "config.json").exists():
                    shutil.copy2(old / "config.json", d / "config.json")
                shutil.rmtree(old, ignore_errors=True)
    return exe, d, tag


# ================================================================ CUSTOM ISO (v6.7)
# Giao diện 3 cột trong Win AIO (Tuỳ chỉnh Windows · Gỡ bloatware · Tích hợp phần mềm); phần build dùng Win11 Builder
# (nhúng sẵn) chạy với --autobuild. Danh mục tuỳ chỉnh / bloatware / múi giờ lấy đúng theo Win11 Builder v1.17.
CISO_CAT = {'tweaks': [{'key': 'netfx35', 'text': 'Bật .NET Framework 3.5 (SXS ISO)', 'info': 'Bật offline, lấy từ sources\\sxs của ISO. Phần mềm kế toán, phần mềm cũ hay cần.', 'def': False, 'w11': False}, {'key': 'netfx48', 'text': 'Bật .NET Framework 4.8 mở rộng (ASP.NET 4.8)', 'info': 'Bật thêm thành phần mở rộng của .NET 4.8 có sẵn trong ISO.', 'def': False, 'w11': False}, {'key': 'tzauto', 'text': 'Đồng bộ giờ (TimeZone Auto)', 'info': 'Tự đặt múi giờ và đồng bộ giờ Internet khi máy có mạng.', 'def': False, 'w11': False}, {'key': 'nowu', 'text': 'Tắt Windows Update tự động', 'info': 'Không tự tải/cài bản cập nhật. Vẫn cập nhật tay được trong Cài đặt.', 'def': False, 'w11': False}, {'key': 'hyperv', 'text': 'Bật Hyper-V', 'info': 'Máy ảo Hyper-V. Bản Home không có tính năng này.', 'def': False, 'w11': False}, {'key': 'nocortana', 'text': 'Tắt Cortana', 'info': '', 'def': False, 'w11': False}, {'key': 'nobing', 'text': 'Tắt Bing Search', 'info': 'Ô tìm kiếm Start chỉ tìm trong máy, không gợi ý web Bing.', 'def': False, 'w11': False}, {'key': 'clocksec', 'text': 'Hiện giây đồng hồ Taskbar', 'info': '', 'def': False, 'w11': False}, {'key': 'gpedit', 'text': 'Add Group Policy (gpedit.msc)', 'info': 'Thêm gpedit.msc cho bản Home (bản Pro trở lên đã có sẵn).', 'def': False, 'w11': False}, {'key': 'nohvci', 'text': 'Tắt Core Isolation (HVCI)', 'info': 'Tắt Memory Integrity: tăng hiệu năng game, chạy được driver cũ. Đổi lại giảm bảo mật.', 'def': False, 'w11': False}, {'key': 'tbtrans', 'text': 'Taskbar trong suốt', 'info': 'Bật hiệu ứng trong suốt và làm Taskbar trong hơn.', 'def': False, 'w11': True}, {'key': 'sharelan', 'text': 'Share Data LAN', 'info': 'Mở tường lửa Chia sẻ file và Khám phá mạng; cho vào thư mục chia sẻ không cần mật khẩu (máy cũ, NAS).', 'def': False, 'w11': False}, {'key': 'shareprint', 'text': 'Auto Share Printer', 'info': 'Mở tường lửa chia sẻ máy in, sửa lỗi kết nối máy in chia sẻ 0x0000011b / 0x00000709.', 'def': False, 'w11': False}, {'key': 'oldmenu', 'text': 'Chuột phải Win 10 (Win 11)', 'info': "Menu chuột phải kiểu cũ, đủ lệnh, không phải bấm 'Show more options'.", 'def': False, 'w11': True}, {'key': 'showhidden', 'text': 'Hiển thị file ẩn', 'info': '', 'def': False, 'w11': False}, {'key': 'desktopicons', 'text': 'This PC & Control Panel Desktop', 'info': '', 'def': False, 'w11': False}, {'key': 'nowidgets', 'text': 'Tắt Widgets Taskbar', 'info': '', 'def': False, 'w11': True}, {'key': 'ctxtools', 'text': 'Tiện ích chuột phải', 'info': 'Thêm lệnh vào menu chuột phải. Bấm "Chọn" để chọn lệnh.', 'def': False, 'w11': False}, {'key': 'nouac', 'text': 'Tắt UAC (Giảm YES/NO)', 'info': 'Mức Never notify: không hỏi Yes/No nữa, vẫn giữ UAC để app Store chạy được.', 'def': False, 'w11': False}, {'key': 'notelemetry', 'text': 'Tắt Telemetry & Apps nền', 'info': 'Giảm gửi dữ liệu chẩn đoán, chặn app Store chạy nền.', 'def': False, 'w11': False}, {'key': 'showext', 'text': 'Hiện đuôi tệp mở rộng', 'info': '', 'def': False, 'w11': False}, {'key': 'nofaststart', 'text': 'Tắt Fast Startup (Hiberboot)', 'info': 'Tránh lỗi driver và lỗi ổ NTFS khi cắm ổ sang máy khác.', 'def': False, 'w11': False}, {'key': 'longpath', 'text': 'Hỗ trợ đường dẫn dài (>260 ký tự)', 'info': '', 'def': False, 'w11': False}, {'key': 'numlock', 'text': 'Tự bật Num Lock khi khởi động', 'info': '', 'def': False, 'w11': False}, {'key': 'noedgefirst', 'text': 'Bỏ màn hình chào Microsoft Edge', 'info': '', 'def': False, 'w11': False}, {'key': 'visualfx', 'text': 'Hiệu ứng giao diện mượt nhất', 'info': "Chọn 'Hiển thị đẹp nhất' trong Performance Options.", 'def': False, 'w11': False}, {'key': 'nobitlocker', 'text': 'Tắt BitLocker tự mã hóa ổ đĩa', 'info': 'Win 11 24H2 tự bật mã hóa ổ — dễ mất dữ liệu nếu khách không có khóa khôi phục.', 'def': True, 'w11': False}, {'key': 'noads', 'text': 'Tắt quảng cáo và app gợi ý', 'info': 'Menu Start, Cài đặt, tự cài app quảng cáo, gợi ý trong Start.', 'def': True, 'w11': False}, {'key': 'hiperf', 'text': 'Chế độ nguồn High Performance', 'info': 'Áp dụng ở lần đăng nhập đầu.', 'def': False, 'w11': False}], 'ctx': [{'key': 'takeown', 'text': 'Take Ownership (lấy quyền file / thư mục)'}, {'key': 'cmdhere', 'text': 'Mở CMD tại đây (Admin)'}, {'key': 'pshere', 'text': 'Mở PowerShell tại đây (Admin)'}, {'key': 'copyto', 'text': 'Copy To Folder...'}, {'key': 'moveto', 'text': 'Move To Folder...'}, {'key': 'restartexp', 'text': 'Khởi động lại Explorer (chuột phải Desktop)'}], 'appx': [{'key': 'officehub', 'name': 'Microsoft 365 (Office Hub)', 'cat': 'office', 'safety': 'safe', 'pkg': 'Microsoft.MicrosoftOfficeHub'}, {'key': 'outlook', 'name': 'Outlook for Windows', 'cat': 'office', 'safety': 'opt', 'pkg': 'Microsoft.OutlookForWindows'}, {'key': 'todo', 'name': 'Microsoft To Do', 'cat': 'office', 'safety': 'opt', 'pkg': 'Microsoft.Todos'}, {'key': 'teams', 'name': 'Microsoft Teams', 'cat': 'office', 'safety': 'opt', 'pkg': 'MSTeams'}, {'key': 'stickynotes', 'name': 'Sticky Notes', 'cat': 'office', 'safety': 'keep', 'pkg': 'Microsoft.MicrosoftStickyNotes'}, {'key': 'clipchamp', 'name': 'Clipchamp', 'cat': 'media', 'safety': 'safe', 'pkg': 'Clipchamp.Clipchamp'}, {'key': 'photos', 'name': 'Microsoft Photos', 'cat': 'media', 'safety': 'keep', 'pkg': 'Microsoft.Windows.Photos'}, {'key': 'mediaplayer', 'name': 'Media Player', 'cat': 'media', 'safety': 'keep', 'pkg': 'Microsoft.ZuneMusic'}, {'key': 'moviestv', 'name': 'Phim & TV (Movies & TV)', 'cat': 'media', 'safety': 'safe', 'pkg': 'Microsoft.ZuneVideo'}, {'key': 'camera', 'name': 'Camera', 'cat': 'media', 'safety': 'keep', 'pkg': 'Microsoft.WindowsCamera'}, {'key': 'xbox', 'name': 'Xbox App', 'cat': 'game', 'safety': 'safe', 'pkg': 'Microsoft.GamingApp'}, {'key': 'gamebar', 'name': 'Xbox Game Bar', 'cat': 'game', 'safety': 'opt', 'pkg': 'Microsoft.XboxGamingOverlay'}, {'key': 'xboxid', 'name': 'Xbox Identity & TCUI', 'cat': 'game', 'safety': 'opt', 'pkg': 'Microsoft.XboxIdentityProvider'}, {'key': 'solitaire', 'name': 'Solitaire & Casual Games', 'cat': 'game', 'safety': 'safe', 'pkg': 'Microsoft.MicrosoftSolitaireCollection'}, {'key': 'bingsearch', 'name': 'Microsoft Bing', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.BingSearch'}, {'key': 'news', 'name': 'Microsoft News', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.BingNews'}, {'key': 'weather', 'name': 'MSN Weather', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.BingWeather'}, {'key': 'gethelp', 'name': 'Get Help', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.GetHelp'}, {'key': 'tips', 'name': 'Tips (Mẹo)', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.Getstarted'}, {'key': 'feedback', 'name': 'Feedback Hub', 'cat': 'suggest', 'safety': 'safe', 'pkg': 'Microsoft.WindowsFeedbackHub'}, {'key': 'copilot', 'name': 'Copilot', 'cat': 'suggest', 'safety': 'opt', 'pkg': 'Microsoft.Copilot'}, {'key': 'powerautomate', 'name': 'Power Automate', 'cat': 'util', 'safety': 'safe', 'pkg': 'Microsoft.PowerAutomateDesktop'}, {'key': 'quickassist', 'name': 'Quick Assist', 'cat': 'util', 'safety': 'opt', 'pkg': 'MicrosoftCorporationII.QuickAssist'}, {'key': 'phonelink', 'name': 'Phone Link', 'cat': 'util', 'safety': 'opt', 'pkg': 'Microsoft.YourPhone'}, {'key': 'family', 'name': 'Microsoft Family', 'cat': 'util', 'safety': 'safe', 'pkg': 'MicrosoftCorporationII.MicrosoftFamily'}, {'key': 'devhome', 'name': 'Dev Home', 'cat': 'util', 'safety': 'safe', 'pkg': 'Microsoft.Windows.DevHome'}, {'key': 'maps', 'name': 'Bản đồ (Maps)', 'cat': 'util', 'safety': 'safe', 'pkg': 'Microsoft.WindowsMaps'}, {'key': 'people', 'name': 'People', 'cat': 'util', 'safety': 'safe', 'pkg': 'Microsoft.People'}, {'key': 'soundrec', 'name': 'Sound Recorder', 'cat': 'util', 'safety': 'keep', 'pkg': 'Microsoft.WindowsSoundRecorder'}, {'key': 'alarms', 'name': 'Đồng hồ (Alarms & Clock)', 'cat': 'util', 'safety': 'keep', 'pkg': 'Microsoft.WindowsAlarms'}, {'key': 'snipping', 'name': 'Snipping Tool', 'cat': 'util', 'safety': 'keep', 'pkg': 'Microsoft.ScreenSketch'}, {'key': 'paint', 'name': 'Paint', 'cat': 'util', 'safety': 'keep', 'pkg': 'Microsoft.Paint'}, {'key': 'mpeg2', 'name': 'MPEG-2 Video Extension', 'cat': 'system', 'safety': 'opt', 'pkg': 'Microsoft.MPEG2VideoExtension'}, {'key': 'rawimage', 'name': 'Raw Image Extension', 'cat': 'system', 'safety': 'keep', 'pkg': 'Microsoft.RawImageExtension'}, {'key': 'heif', 'name': 'HEIF Image Extensions', 'cat': 'system', 'safety': 'keep', 'pkg': 'Microsoft.HEIFImageExtension'}, {'key': 'vp9', 'name': 'VP9 Video Extensions', 'cat': 'system', 'safety': 'keep', 'pkg': 'Microsoft.VP9VideoExtensions'}, {'key': 'webp', 'name': 'WebP Image Extension', 'cat': 'system', 'safety': 'keep', 'pkg': 'Microsoft.WebpImageExtension'}], 'tz': [{'id': 'SE Asia Standard Time', 'name': '(UTC+07:00) Bangkok, Hà Nội, Jakarta'}, {'id': 'China Standard Time', 'name': '(UTC+08:00) Bắc Kinh, Hồng Kông'}, {'id': 'Singapore Standard Time', 'name': '(UTC+08:00) Singapore, Kuala Lumpur'}, {'id': 'Tokyo Standard Time', 'name': '(UTC+09:00) Tokyo, Osaka'}, {'id': 'UTC', 'name': '(UTC) Coordinated Universal Time'}, {'id': 'GMT Standard Time', 'name': '(UTC+00:00) London, Dublin'}, {'id': 'Eastern Standard Time', 'name': '(UTC-05:00) Eastern Time (US)'}, {'id': 'Pacific Standard Time', 'name': '(UTC-08:00) Pacific Time (US)'}]}


def _fresh(p, days=14):
    return p.exists() and p.stat().st_size > 1_000_000 and time.time() - p.stat().st_mtime < days * 86400


def ciso_drivers(j):
    """Custom ISO: tải sẵn driver Intel RST (4 đời) + Wi-Fi Intel bản mới nhất (dùng lại bản đã tải trong 14 ngày).
    Trả {"rst": {key: SetupRST.exe}, "wifi": zip, "text": ...} để Win11 Builder tự giải nén và thêm vào ISO."""
    if fake():
        time.sleep(0.6)
        d = Path(H["data"]) / "Driver"
        return {"rst": {x["key"]: str(d / ("RST_" + x["key"]) / "SetupRST.exe") for x in IRST},
                "wifi": str(d / "WiFi" / WIFI["fb"].rsplit("/", 1)[-1]), "text": "RST " + ", ".join(x["ver"] for x in IRST) + " · Wi-Fi " + WIFI["ver"]}
    import apple
    rst, vers = {}, []
    for n, it in enumerate(IRST):
        d = data_dir("Driver", "RST_" + it["key"])
        f = d / "SetupRST.exe"
        if not _fresh(f):
            j["pct"], j["text"] = -1, f"Driver Intel RST {it['gen']}: hỏi trang Intel bản mới nhất..."
            url, ver, _ = _intel_link(it["page"], "rst", it["fb"])
            f.unlink(missing_ok=True)
            apple.dl_files(j, [{"name": "SetupRST.exe", "url": url, "size": 0}], d, f"Intel RST {ver or it['ver']} ({n + 1}/{len(IRST)})")
            (d / "version.txt").write_text(ver or it["ver"], encoding="utf-8")
        rst[it["key"]] = str(f)
        vf = d / "version.txt"
        vers.append(vf.read_text(encoding="utf-8").strip() if vf.exists() else it["ver"])
    d = data_dir("Driver", "WiFi")
    zs = sorted(d.glob("*.zip"), key=lambda x: x.stat().st_mtime, reverse=True)
    if zs and _fresh(zs[0]):
        wz = zs[0]
    else:
        j["pct"], j["text"] = -1, "Driver Wi-Fi Intel: hỏi trang Intel bản mới nhất..."
        url, ver, _ = _intel_link(WIFI["page"], "wifi", WIFI["fb"])
        wz = Path(apple.dl_files(j, [{"name": url.rsplit("/", 1)[-1], "url": url, "size": 0}], d, "Intel Wi-Fi " + (ver or WIFI["ver"]))["path"])
        for old in zs:
            if old != wz:
                old.unlink(missing_ok=True)
    wv = re.search(r"(\d+\.\d+\.\d+)", wz.name)
    return {"rst": rst, "wifi": str(wz), "text": "RST " + ", ".join(vers) + " · Wi-Fi " + (wv.group(1) if wv else WIFI["ver"])}


def wifi_current():
    """Wi-Fi máy này đang kết nối: (ssid, mật khẩu, kiểu bảo mật cho autounattend) - xuất profile ra XML (không phụ thuộc ngôn ngữ Windows)."""
    if fake():
        return {"ssid": "HoangPhat360_5G", "pass": "matkhau123", "sec": "WPA2PSK"}
    code, out = H["run"](["netsh", "wlan", "show", "interfaces"], timeout=20)
    m = re.search(r"^\s*SSID\s*:\s*(.+?)\s*$", out or "", re.M)
    if not m:
        return {"ssid": "", "pass": "", "sec": "", "err": "Máy này không kết nối Wi-Fi."}
    ssid = m.group(1)
    tmp = Path(tempfile.mkdtemp(prefix="wifi_"))
    try:
        H["run"](["netsh", "wlan", "export", "profile", f"name={ssid}", "key=clear", f"folder={tmp}"], timeout=20)
        xs = list(tmp.glob("*.xml"))
        x = xs[0].read_text(encoding="utf-8", errors="ignore") if xs else ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    auth = (re.search(r"<authentication>([^<]+)</authentication>", x) or [None, ""])[1]
    key = (re.search(r"<keyMaterial>([^<]+)</keyMaterial>", x) or [None, ""])[1]
    sec = "open" if auth.lower() == "open" else ("WPA3SAE" if "WPA3" in auth.upper() else "WPA2PSK")
    return {"ssid": ssid, "pass": key, "sec": sec}


def ciso_catalog():
    return CISO_CAT


def ciso_editions(j, iso):
    """Đọc danh sách phiên bản Windows trong ISO (gắn ISO, đọc install.wim / install.esd, tháo ISO)."""
    j["pct"], j["text"] = -1, "Đang đọc các phiên bản trong ISO..."
    if fake():
        time.sleep(0.6)
        names = ["Windows 11 Home", "Windows 11 Home Single Language", "Windows 11 Education", "Windows 11 Pro",
                 "Windows 11 Pro Education", "Windows 11 Pro for Workstations"]
        return {"editions": [{"index": i + 1, "name": n} for i, n in enumerate(names)], "file": "install.wim"}
    p = str(absp(iso))
    if not Path(p).is_file():
        raise RuntimeError("Không thấy file ISO: " + p)
    q = p.replace("'", "''")
    code, out = _ps(
        f"$p='{q}'; $i=Get-DiskImage -ImagePath $p; $m=$false; "
        "if(-not $i.Attached){ Mount-DiskImage -ImagePath $p | Out-Null; $m=$true; Start-Sleep 1 }; "
        "try { $d=(Get-DiskImage -ImagePath $p | Get-Volume).DriveLetter; $f=\"$($d):\\sources\\install.wim\"; "
        "if(-not (Test-Path $f)){ $f=\"$($d):\\sources\\install.esd\" }; "
        "'FILE|' + (Split-Path $f -Leaf); Get-WindowsImage -ImagePath $f | ForEach-Object { \"$($_.ImageIndex)|$($_.ImageName)\" } } "
        "finally { if($m){ Dismount-DiskImage -ImagePath $p | Out-Null } }", timeout=300)
    eds, f = [], ""
    for ln in (out or "").splitlines():
        a, _, b = ln.strip().partition("|")
        if a == "FILE":
            f = b
        elif a.isdigit() and b:
            eds.append({"index": int(a), "name": b.strip()})
    if not eds:
        raise RuntimeError("Không đọc được phiên bản trong ISO (ISO phải có sources\\install.wim hoặc install.esd). " + (out or "")[-300:])
    return {"editions": eds, "file": f}


# ================================================================ FILE CÀI NHÚNG SẴN TRONG TOOL (bản TEST v6.0)
def _embed_file(name):
    """File nhúng trong tool. Tên cũ (vd bản v4.3) không còn thì lấy file cùng tên gốc có trong tool (vd bản v4.5.1)."""
    d = Path(H["res"]) / "embed"
    f = d / Path(name).name
    if f.exists() or not d.is_dir():
        return f
    stem = re.sub(r"-v[\d.]+.*$", "", Path(name).stem)
    same = sorted(d.glob(stem + "-v*" + Path(name).suffix))
    return same[-1] if same else f


def _fixed_drives():
    """[(ổ, dung lượng trống)] các ổ cứng cố định, ổ trống nhiều nhất trước."""
    out = []
    if fake():
        return [("D", 800 * 2**30), ("C", 120 * 2**30)]
    for c in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        root = c + ":\\"
        if ctypes.windll.kernel32.GetDriveTypeW(root) != 3:
            continue
        try:
            out.append((c, shutil.disk_usage(root).free))
        except OSError:
            pass
    return sorted(out, key=lambda x: -x[1])


def embed_info(name):
    """Thư mục cài đề xuất: ổ cứng còn trống nhiều nhất (NSFW Image Studio cần ~35 GB)."""
    f = _embed_file(name)
    drv = _fixed_drives()
    best = drv[0][0] if drv else "C"
    stem = re.sub(r"-v[\d.]+.*$", "", Path(name).stem) or Path(name).stem
    return {"ok": f.exists() or fake(), "size": f.stat().st_size if f.exists() else 0, "dest": f"{best}:\\{stem}",
            "drives": [{"l": c, "free": fr} for c, fr in drv]}


def embed_install(j, name, dest=""):
    """Giải nén file .zip nhúng trong tool vào thư mục cài rồi chạy CaiDat.bat (cửa sổ cài đặt hiện lên để xem tiến độ)."""
    f = _embed_file(name)
    dest = Path(dest or embed_info(name)["dest"])
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã giải nén vào {dest} và mở CaiDat.bat (chạy thử).", "dest": str(dest)}
    if not f.exists():
        raise RuntimeError("Không thấy file cài nhúng trong tool: " + f.name)
    j["pct"], j["text"] = -1, f"Đang giải nén vào {dest}..."
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(f) as z:
        z.extractall(dest)
    setup = next((p for p in (dest / "CaiDat.bat", dest / "setup.bat") if p.exists()), None)
    if setup:
        subprocess.Popen(["cmd.exe", "/c", "start", "", str(setup)], cwd=str(dest))
        return {"text": f"Đã giải nén vào {dest} và mở {setup.name} - làm theo cửa sổ cài đặt (cần mạng, ~35 GB ổ trống). "
                        "Cài xong mở bằng ChayApp.bat / NSFWImageStudio.exe trong thư mục đó.", "dest": str(dest)}
    os.startfile(str(dest))                         # noqa: S606
    return {"text": f"Đã giải nén vào {dest}.", "dest": str(dest)}


# ================================================================ AVL WIN MASTER (Kho bộ cài WIN) - v4.5
AVL_PAGE = "https://avlwinmaster.badinh.academy/"


def _avl_arch():
    a = (os.environ.get("PROCESSOR_ARCHITEW6432") or os.environ.get("PROCESSOR_ARCHITECTURE") or "AMD64").upper()
    return "arm64" if "ARM" in a else "x86" if a == "X86" else "x64"


def avl_src(arch=None):
    arch = arch or _avl_arch()
    return rf"page:{AVL_PAGE}|https?://dl\.badinh\.academy/AVLWinMaster-[\d.]+-{arch}\.zip"


def avl_run(j):
    """Tải AVL Win Master bản mới nhất (đúng kiến trúc máy) từ trang chủ, giải nén vào Data\\Tools rồi mở bằng quyền Admin."""
    j["pct"], j["text"] = -1, "Đang hỏi bản AVL Win Master mới nhất..."
    url, ver = H["gh"](avl_src())
    name = url.rsplit("/", 1)[-1]
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã mở AVL Win Master {ver} (chạy thử).", "ver": ver}
    root = data_dir("Tools", "AVLWinMaster")
    dest = root / Path(name).stem
    exe = H["main_exe"](dest, Path(name).stem) if dest.exists() else None
    if not exe:
        import apple
        apple.dl_files(j, [{"name": name, "url": url, "size": 0}], root, "AVL Win Master " + ver)
        j["pct"], j["text"] = -1, "Đang giải nén..."
        with zipfile.ZipFile(root / name) as z:
            z.extractall(dest)
        (root / name).unlink(missing_ok=True)
        for old in root.iterdir():                  # bỏ bản cũ
            if old.is_dir() and old.name != dest.name and old.name.startswith("AVLWinMaster-"):
                shutil.rmtree(old, ignore_errors=True)
        exe = H["main_exe"](dest, Path(name).stem)
    if not exe:
        os.startfile(str(dest))                     # noqa: S606
        return {"text": f"Đã tải AVL Win Master {ver} - mở thư mục, chạy file .exe bằng quyền Admin."}
    ctypes.windll.shell32.ShellExecuteW(None, "runas", str(exe), None, str(exe.parent), 1)
    return {"text": f"Đã mở AVL Win Master {ver} ({_avl_arch()}, quyền Admin) - lưu trong Data\\Tools\\AVLWinMaster.", "ver": ver}


# ================================================================ WINPE AVL 26H2 (Kho bộ cài WIN) - bản TEST v6.3
# Trang web.avlwinpe.workers.dev: danh sách bản lấy từ /api/stats (tên file, sha256, dung lượng),
# /api/download/<slug> trả file ISO. Tải bản 26H2 (x64) mới nhất vào Data\ISO, kiểm tra sha256.
WINPEAVL_WEB = "https://web.avlwinpe.workers.dev"


def winpeavl_latest(slug="26h2"):
    import requests
    r = requests.get(WINPEAVL_WEB + "/api/stats", timeout=20, headers={"Accept": "application/json", "User-Agent": _INTEL_UA["User-Agent"]})
    r.raise_for_status()
    rel = [x for x in (r.json().get("releases") or []) if (x.get("slug") or "").lower() == slug]
    if not rel:
        raise RuntimeError("Trang AVL WinPE chưa có bản " + slug.upper())
    x = rel[0]
    return x.get("version", ""), x["filename"], WINPEAVL_WEB + x.get("download_path", "/api/download/" + slug), \
        (x.get("sha256") or "").lower(), int(x.get("size_bytes") or 0)


def winpeavl_run(j):
    """Tải AVL WinPE 26H2 (x64) bản mới nhất vào Data\\ISO (kiểm tra sha256), xong mở thư mục chứa ISO."""
    j["pct"], j["text"] = -1, "Đang hỏi bản AVL WinPE 26H2 mới nhất..."
    if fake():
        time.sleep(0.8)
        return {"text": "Đã tải AVL WinPE 26H2 v1.0.0.2 vào Data\\ISO (chạy thử).", "ver": "1.0.0.2"}
    ver, name, url, sha, size = winpeavl_latest("26h2")
    d = Path(H["data"]) / "ISO"
    d.mkdir(parents=True, exist_ok=True)
    iso = d / name

    def ok(p):
        if not p.exists() or (size and p.stat().st_size != size):
            return False
        if not sha:
            return True
        j["pct"], j["text"] = -1, "Đang kiểm tra sha256 của file ISO..."
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(4 << 20), b""):
                h.update(b)
        return h.hexdigest() == sha

    if not ok(iso):
        import apple
        apple.dl_files(j, [{"name": name, "url": url, "size": size}], d, f"AVL WinPE 26H2 v{ver}")
        if not ok(iso):
            iso.unlink(missing_ok=True)
            raise RuntimeError("File ISO tải về bị lỗi (sai mã sha256) - bấm tải lại.")
        for old in d.glob("AVL_v*_26H2.iso"):      # bỏ bản 26H2 cũ
            if old.name != name:
                old.unlink(missing_ok=True)
    subprocess.Popen(["explorer", "/select,", str(iso)])
    return {"text": f"Đã có AVL WinPE 26H2 v{ver} ({name}) trong Data\\ISO (key: AVLWinPE20261210) - bấm 🔌 Tạo USB Ventoy để chép vào USB.", "ver": ver}


# ================================================================ ANHDV BOOT TOOL (Kho bộ cài WIN) - v4.6
# Hỏi máy chủ cập nhật của chính Anhdv: /api/update/check trả về số bản mới nhất + sha256 + dung lượng,
# /api/update/download/<bản> chuyển hướng tới file AnhdvBootTool.exe của bản đó. Không đụng tới bản quyền / Premium.
ANHDV_API = "https://api.anhdv.top/api"
ANHDV_PAGE = "https://anhdvboot.com"


def anhdv_latest():
    import requests
    r = requests.get(f"{ANHDV_API}/update/check?v=0.0.0", timeout=20,
                     headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept": "application/json"})
    r.raise_for_status()
    js = r.json()
    ver = str(js.get("version") or "").strip()
    if not ver:
        raise RuntimeError("Máy chủ Anhdv không trả về số bản mới nhất - thử lại sau.")
    return ver, f"{ANHDV_API}/update/download/{ver}", (js.get("sha256") or "").lower(), int(js.get("sizeBytes") or 0)


def anhdv_run(j):
    """Tải Anhdv Boot Tool bản mới nhất vào Data\\Tools\\AnhdvBootTool\\<bản>, kiểm tra sha256 rồi mở bằng quyền Admin."""
    j["pct"], j["text"] = -1, "Đang hỏi máy chủ Anhdv bản mới nhất..."
    if fake():
        time.sleep(0.8)
        return {"text": "Đã mở Anhdv Boot Tool 26.5.3 (chạy thử).", "ver": "26.5.3"}
    ver, url, sha, size = anhdv_latest()
    root = data_dir("Tools", "AnhdvBootTool")
    d = root / ver
    exe = d / "AnhdvBootTool.exe"

    def ok(p):
        if not p.exists() or (size and p.stat().st_size != size):
            return False
        if not sha:
            return True
        import hashlib
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 20), b""):
                h.update(b)
        return h.hexdigest() == sha

    if not ok(exe):
        exe.unlink(missing_ok=True)
        import apple
        apple.dl_files(j, [{"name": exe.name, "url": url, "size": size}], d, "Anhdv Boot Tool " + ver)
        if not ok(exe):
            exe.unlink(missing_ok=True)
            raise RuntimeError("File tải về bị lỗi (sai mã sha256) - bấm tải lại.")
        for old in root.iterdir():                  # bỏ bản cũ
            if old.is_dir() and old.name != ver:
                shutil.rmtree(old, ignore_errors=True)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", str(exe), None, str(d), 1)
    return {"text": f"Đã mở Anhdv Boot Tool {ver} (bản mới nhất, quyền Admin) - lưu trong Data\\Tools\\AnhdvBootTool.", "ver": ver}


# ================================================================ macUSB (Kho bộ cài MAC) - v4.5: app chạy trên Mac, tải .dmg để chép sang
MACUSB = r"github:Kruszoneq/macUSB|^macUSB.*\.dmg$"


def macusb_get(j, dest=""):
    j["pct"], j["text"] = -1, "Đang hỏi bản macUSB mới nhất..."
    url, tag = H["gh"](MACUSB)
    name = url.rsplit("/", 1)[-1]
    d = Path(dest) if dest else data_dir("macOS", "macUSB")
    if fake():
        time.sleep(0.6)
        return {"text": f"Đã tải {name} (chạy thử).", "dest": str(d)}
    if not (d / name).exists():
        import apple
        apple.dl_files(j, [{"name": name, "url": url, "size": 0}], d, "macUSB " + tag)
    return {"text": f"Đã tải macUSB {tag.lstrip('v')} ({name}) - chép file .dmg sang máy Mac, mở ra kéo macUSB vào Applications.", "dest": str(d)}


# ================================================================ PICVIEW: đặt làm trình xem ảnh mặc định
PIC_EXT = [".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".bmp", ".gif", ".webp", ".tif", ".tiff", ".ico", ".heic", ".heif", ".avif"]
PIC_PROGID = "WinAIO.PicView"


def _picview_exe():
    cands = []
    for base in (os.environ.get("ProgramW6432", ""), os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            cands.append(Path(base) / "PicView" / "PicView.exe")
    wg = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if wg.exists():
        cands += list(wg.glob("Ruben2776.PicView*/**/PicView.exe"))
    return next((c for c in cands if c.exists()), None)


def picview_default():
    """Đặt PicView mở các file ảnh: đăng ký ProgId, xóa lựa chọn cũ (Photos), và ghi chính sách liên kết mặc định
    để Windows áp dụng cho mọi lần đăng nhập (Windows 10/11 không cho phần mềm tự đổi trực tiếp)."""
    if fake():
        return "Đã đặt PicView làm trình xem ảnh mặc định (chạy thử)."
    import winreg
    exe = _picview_exe()
    if not exe:
        raise RuntimeError("Không thấy PicView.exe sau khi cài")
    cls = r"Software\Classes"
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, rf"{cls}\{PIC_PROGID}") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "Ảnh (PicView)")
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, rf"{cls}\{PIC_PROGID}\DefaultIcon") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}",0')
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, rf"{cls}\{PIC_PROGID}\shell\open\command") as k:
        winreg.SetValueEx(k, "", 0, winreg.REG_SZ, f'"{exe}" "%1"')
    # khai báo PicView là ứng dụng có thể mở ảnh (hiện trong Cài đặt > Ứng dụng mặc định)
    cap = r"Software\WinAIO\PicView\Capabilities"
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, cap) as k:
        winreg.SetValueEx(k, "ApplicationName", 0, winreg.REG_SZ, "PicView")
        winreg.SetValueEx(k, "ApplicationDescription", 0, winreg.REG_SZ, "PicView - xem ảnh nhanh")
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, cap + r"\FileAssociations") as k:
        for e in PIC_EXT:
            winreg.SetValueEx(k, e, 0, winreg.REG_SZ, PIC_PROGID)
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, r"Software\RegisteredApplications") as k:
        winreg.SetValueEx(k, "PicView", 0, winreg.REG_SZ, cap)
    for e in PIC_EXT:
        with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, rf"{cls}\{e}\OpenWithProgids") as k:
            winreg.SetValueEx(k, PIC_PROGID, 0, winreg.REG_NONE, b"")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{cls}\{e}") as k:
            winreg.SetValueEx(k, "", 0, winreg.REG_SZ, PIC_PROGID)
        for sub in ("UserChoice", "UserChoiceLatest"):     # bỏ lựa chọn cũ (thường là Photos) -> Windows dùng PicView
            H["run"](f'reg delete "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts\\{e}\\{sub}" /f', shell=True, timeout=15)
    # chính sách liên kết mặc định: Windows tự áp dụng lại mỗi lần đăng nhập
    xml = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "WinAIO" / "DefaultAssociations.xml"
    xml.parent.mkdir(parents=True, exist_ok=True)
    xml.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<DefaultAssociations>\n'
                   + "".join(f'  <Association Identifier="{e}" ProgId="{PIC_PROGID}" ApplicationName="PicView" />\n' for e in PIC_EXT)
                   + "</DefaultAssociations>\n", encoding="utf-8")
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Policies\Microsoft\Windows\System") as k:
        winreg.SetValueEx(k, "DefaultAssociationsConfiguration", 0, winreg.REG_SZ, str(xml))
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)
    except Exception:                                   # noqa: BLE001
        pass
    return "Đã đặt PicView làm trình xem ảnh mặc định (jpg, png, gif, webp, heic...). Nếu ảnh vẫn mở bằng Photos: đăng xuất rồi đăng nhập lại."


# ================================================================ 3uTools (tab Kho iOS)
def tools3u_run(j):
    """Đọc trang chủ 3u.com lấy bộ cài 64-bit mới nhất, tải (đã có thì dùng lại) rồi mở bộ cài."""
    j["pct"], j["text"] = -1, "Đang hỏi bản 3uTools mới nhất trên 3u.com..."
    url, ver = H["gh"](H["src3u"])
    name = url.rsplit("/", 1)[-1]
    if fake():
        time.sleep(0.8)
        return {"text": f"Đã mở bộ cài 3uTools {ver} (chạy thử).", "ver": ver}
    d = data_dir("Soft", "3uTools")
    exe = d / name
    if not exe.exists():
        import apple
        apple.dl_files(j, [{"name": name, "url": url, "size": 0}], d, "3uTools " + ver)
        for old in d.glob("3uTools_*.exe"):
            if old.name != name:
                old.unlink(missing_ok=True)
    subprocess.Popen([str(exe)], cwd=str(d))
    return {"text": f"Đã mở bộ cài 3uTools {ver} (64-bit) - bấm cài đặt trong cửa sổ vừa hiện.", "ver": ver}



# ================================================================ TEST MÁY MAC - SoiMac (v5.4)
# SoiMac.html: trang kiểm tra Mac cũ (chạy bằng Safari ngay trên máy Mac). Tool chỉ chép file ra USB / thư mục.
def _soimac_src():
    import sys
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "web" / "soimac" / "SoiMac.html"


def soimac_drives():
    """Các ổ có thể chép SoiMac vào (bỏ ổ C): USB / ổ rời trước, ổ cứng gắn ngoài sau."""
    if fake():
        return [{"l": "E", "label": "SANDISK", "free": 27.4, "rm": True}, {"l": "F", "label": "Ventoy", "free": 51.2, "rm": True},
                {"l": "D", "label": "Data", "free": 800.1, "rm": False}]
    out = []
    k32 = ctypes.windll.kernel32
    mask = k32.GetLogicalDrives()
    for i in range(26):
        if not mask >> i & 1:
            continue
        l = chr(65 + i)
        root = f"{l}:\\"
        t = k32.GetDriveTypeW(root)
        if l == "C" or t not in (2, 3):
            continue
        name = ctypes.create_unicode_buffer(261)
        if not k32.GetVolumeInformationW(root, name, 261, None, None, None, None, 0):
            continue                                # ổ trống / bị khóa BitLocker
        try:
            free = shutil.disk_usage(root).free / 1024 ** 3
        except OSError:
            continue
        out.append({"l": l, "label": name.value, "free": round(free, 1), "rm": t == 2})
    out.sort(key=lambda d: (not d["rm"], d["l"]))
    return out


def soimac_save(dest):
    """Chép SoiMac.html vào ổ / thư mục được chọn."""
    d = Path(dest)
    if len(str(dest)) <= 3 and str(dest)[:1].isalpha():
        d = Path(str(dest)[0] + ":\\")
    if fake():
        return {"ok": True, "path": str(d / "SoiMac.html"), "text": f"Đã chép SoiMac.html vào {d} (chạy thử)."}
    src = _soimac_src()
    if not src.exists():
        return {"ok": False, "text": "Không thấy file SoiMac trong tool - tải lại bản Win AIO mới nhất."}
    try:
        d.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, d / "SoiMac.html")
    except OSError as e:
        return {"ok": False, "text": f"Không chép được vào {d}: {e}"}
    return {"ok": True, "path": str(d / "SoiMac.html"), "text": f"Đã chép SoiMac.html vào {d}"}


def soimac_open():
    """Xem trước SoiMac trên máy Windows này (mở bằng trình duyệt mặc định)."""
    if fake():
        return {"ok": True, "text": "Đã mở SoiMac (chạy thử)."}
    import tempfile
    src = _soimac_src()
    if not src.exists():
        return {"ok": False, "text": "Không thấy file SoiMac trong tool."}
    tmp = Path(tempfile.gettempdir()) / "SoiMac.html"
    shutil.copyfile(src, tmp)
    os.startfile(str(tmp))                          # noqa: S606
    return {"ok": True, "text": "Đã mở SoiMac bằng trình duyệt (bản xem trước - test thật phải mở trên máy Mac)."}


# ================================================================ KHO PHẦN MỀM MAC - MS Office for macOS (v5.12)
# Chỉ dùng link chính chủ Microsoft (officecdn.microsoft.com / go.microsoft.com). Cần tài khoản Microsoft 365 hoặc key Office bản quyền để kích hoạt.
_OCDN = "https://officecdn.microsoft.com/pr/C1297A47-86C4-4C1F-97FA-950631F94777/MacAutoupdate/"
MACOFFICE = [
    {"ver": "Mới nhất", "mac": "macOS 14 Sonoma trở lên", "date": "luôn bản mới nhất", "latest": True,
     "note": "Microsoft 365 / Office 2024 / 2021 - Microsoft hỗ trợ 3 bản macOS mới nhất",
     "suite": "https://go.microsoft.com/fwlink/?linkid=525133", "teams": "https://go.microsoft.com/fwlink/?linkid=2009112",
     "apps": [["Word", "https://go.microsoft.com/fwlink/?linkid=525134"], ["Excel", "https://go.microsoft.com/fwlink/?linkid=525135"],
              ["PowerPoint", "https://go.microsoft.com/fwlink/?linkid=525136"], ["Outlook", "https://go.microsoft.com/fwlink/?linkid=525137"],
              ["OneNote", "https://go.microsoft.com/fwlink/?linkid=820886"]]},
    {"ver": "16.101", "mac": "macOS 13 Ventura", "date": "16/09/2025", "note": "Bản cuối hỗ trợ Ventura",
     "suite": _OCDN + "Microsoft_365_and_Office_16.101.25091314_Installer.pkg",
     "teams": _OCDN + "Microsoft_365_and_Office_16.101.25091314_BusinessPro_Installer.pkg"},
    {"ver": "16.88", "mac": "macOS 12 Monterey", "date": "13/08/2024", "note": "Bản cuối hỗ trợ Monterey",
     "suite": _OCDN + "Microsoft_365_and_Office_16.88.24081116_Installer.pkg",
     "teams": _OCDN + "Microsoft_365_and_Office_16.88.24081116_BusinessPro_Installer.pkg"},
    {"ver": "16.77", "mac": "macOS 11 Big Sur", "date": "12/09/2023", "note": "Bản cuối hỗ trợ Big Sur",
     "suite": _OCDN + "Microsoft_365_and_Office_16.77.23091003_Installer.pkg",
     "teams": _OCDN + "Microsoft_365_and_Office_16.77.23091003_BusinessPro_Installer.pkg"},
    {"ver": "16.66", "mac": "macOS 10.15 Catalina", "date": "11/10/2022", "note": "Bản cuối hỗ trợ Catalina",
     "suite": _OCDN + "Microsoft_Office_16.66.22100900_Installer.pkg",
     "teams": _OCDN + "Microsoft_Office_16.66.22100900_BusinessPro_Installer.pkg"},
    {"ver": "16.54", "mac": "macOS 10.14 Mojave", "date": "12/10/2021", "note": "Bản cuối hỗ trợ Mojave",
     "suite": _OCDN + "Microsoft_Office_16.54.21101001_Installer.pkg",
     "teams": _OCDN + "Microsoft_Office_16.54.21101001_BusinessPro_Installer.pkg"},
    {"ver": "16.43", "mac": "macOS 10.13 High Sierra", "date": "10/11/2020", "note": "Bản cuối hỗ trợ High Sierra",
     "suite": _OCDN + "Microsoft_Office_16.43.20110804_Installer.pkg",
     "teams": _OCDN + "Microsoft_Office_16.43.20110804_BusinessPro_Installer.pkg"},
]


def _macoffice_dir():
    return data_dir("Kho Mac", "MS Office")


def macoffice_list():
    d = Path(H["data"]) / "Kho Mac" / "MS Office"          # chỉ xem, không tạo thư mục Data
    have = {p.name: p.stat().st_size for p in d.glob("*.pkg")} if d.exists() else {}
    return {"rows": MACOFFICE, "dir": str(d), "have": have}


def macoffice_dl(j, url, label="MS Office for macOS"):
    """Tải bộ cài Office cho Mac (.pkg, chính chủ Microsoft) về Data\\Kho Mac\\MS Office để chép sang máy Mac."""
    j["pct"], j["text"] = -1, f"Đang hỏi máy chủ Microsoft: {label}..."
    d = _macoffice_dir()
    if fake():
        import apple
        apple.dl_files(j, [{"name": "Microsoft_365_and_Office_Installer.pkg", "url": url, "size": 1_900_000_000}], d, label)
        return {"text": f"Đã tải {label} (chạy thử).", "dir": str(d)}
    import requests
    import apple
    h = requests.head(url, allow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    real = h.url
    name = real.split("?", 1)[0].rsplit("/", 1)[-1]
    if not name.lower().endswith(".pkg"):
        raise RuntimeError("Máy chủ Microsoft không trả về file bộ cài .pkg - thử lại sau.")
    size = int(h.headers.get("Content-Length") or 0)
    apple.dl_files(j, [{"name": name, "url": real, "size": size}], d, label)
    return {"text": f"Đã tải {name} vào {d}", "dir": str(d), "path": str(d / name)}


# ================================================================ iTunes 64-bit (Kho Firmware iOS) - v5.14
ITUNES64 = "https://www.apple.com/itunes/download/win64"     # link chính chủ Apple, luôn trỏ tới bản mới nhất


def itunes_run(j):
    """Tải iTunes 64-bit mới nhất từ Apple (đã có đúng bản thì dùng lại) rồi mở bộ cài."""
    j["pct"], j["text"] = -1, "Đang hỏi Apple bản iTunes 64-bit mới nhất..."
    if fake():
        time.sleep(0.8)
        return {"text": "Đã mở bộ cài iTunes 64-bit (chạy thử)."}
    import requests
    import apple
    h = requests.head(ITUNES64, allow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    url = h.url
    name = url.split("?", 1)[0].rsplit("/", 1)[-1] or "iTunes64Setup.exe"
    if not name.lower().endswith(".exe"):
        raise RuntimeError("Máy chủ Apple không trả về bộ cài iTunes - thử lại sau.")
    size = int(h.headers.get("Content-Length") or 0)
    d = data_dir("Soft", "iTunes")
    exe = d / name
    if exe.exists() and size and exe.stat().st_size != size:     # Apple ra bản mới cùng tên file -> tải lại
        exe.unlink(missing_ok=True)
    if not exe.exists():
        apple.dl_files(j, [{"name": name, "url": url, "size": size}], d, "iTunes 64-bit")
    subprocess.Popen([str(exe)], cwd=str(d))
    return {"text": "Đã mở bộ cài iTunes 64-bit mới nhất - bấm Next để cài.", "path": str(exe)}
