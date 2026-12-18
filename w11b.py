"""Win AIO by Duy Anh - Win11 Builder chạy ngay trong Win AIO (v7.7).

Chuyển từ mã C# của dự án Win11 Builder v1.17 (laocuumon1982-cpu/Win11-Builder, Program.cs) sang Python:
không còn file Win11Builder.exe, không mở tool riêng. Quy trình build giữ y như bản C#:
  dọn dẹp -> chuẩn bị driver / font -> chép ISO -> giữ phiên bản đã chọn (esd -> wim)
  -> RST vào boot.wim -> tùy biến install.wim (ngôn ngữ, .NET 3.5, tính năng, gpedit, KB, driver,
  gỡ app, thư mục kèm + shortcut, script, Wi-Fi, registry, font) -> tối ưu -> autounattend.xml -> tạo ISO
  (oscdimg nếu có Windows ADK, không thì IMAPI2 có sẵn của Windows).
Win AIO đã chạy quyền Admin nên DISM / reg load chạy thẳng trong tool.
"""
import base64
import os
import re
import shutil
import stat
import struct
import subprocess
import threading
import time
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as _esc

VERSION = "1.18"                  # Win11 Builder 1.17 + chạy trong Win AIO
SYS32 = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
DISM = os.path.join(SYS32, "dism.exe")
REG = os.path.join(SYS32, "reg.exe")
POWERSHELL = os.path.join(SYS32, r"WindowsPowerShell\v1.0\powershell.exe")
NOWIN = 0x08000000                # CREATE_NO_WINDOW

RST_KEYS = ["CoreUltra3", "Gen12-15", "Gen10-11", "Gen8-9"]
RST_NAMES = {"CoreUltra3": "Core Ultra Series 3", "Gen12-15": "Gen 12 đến 15", "Gen10-11": "Gen 10 và 11", "Gen8-9": "Gen 8 và 9"}


def X(s):
    return _esc(s or "", {'"': "&quot;", "'": "&apos;"})


# ============================== TINH CHỈNH (danh mục, y như TweakCatalog) ==============================
ADV = r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
CDM = r"Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
PS = "powershell -NoProfile -ExecutionPolicy Bypass -Command "
HIPERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"


def _d(h, k, n, v):
    return (h, k, n, "dword", str(v))


def _s(h, k, n, v):
    return (h, k, n, "sz", v)


_NOADS = [_d("SOFT", r"Policies\Microsoft\Windows\CloudContent", "DisableWindowsConsumerFeatures", 1),
          _d("SOFT", r"Policies\Microsoft\Windows\CloudContent", "DisableConsumerAccountStateContent", 1),
          _d("SOFT", r"Policies\Microsoft\Windows\CloudContent", "DisableCloudOptimizedContent", 1),
          _d("DEF", ADV, "Start_IrisRecommendations", 0)] + [
    _d("DEF", CDM, v, 0) for v in ("OemPreInstalledAppsEnabled", "PreInstalledAppsEnabled", "PreInstalledAppsEverEnabled", "SilentInstalledAppsEnabled",
                                   "SystemPaneSuggestionsEnabled", "SoftLandingEnabled", "SubscribedContent-310093Enabled", "SubscribedContent-338388Enabled",
                                   "SubscribedContent-338389Enabled", "SubscribedContent-338393Enabled", "SubscribedContent-353694Enabled",
                                   "SubscribedContent-353696Enabled")]
_FW_LAN = PS + "\"Enable-NetFirewallRule -Group '@FirewallAPI.dll,-28502','@FirewallAPI.dll,-32752'\""
_FW_PRN = PS + "\"Enable-NetFirewallRule -Group '@FirewallAPI.dll,-28502'\""
_NSP = r"Software\Microsoft\Windows\CurrentVersion\Explorer\HideDesktopIcons\NewStartPanel"

# key: (reg ops, tính năng DISM, lệnh lần đăng nhập đầu, đặc biệt)
TWEAKS = {
    "netfx35": ([], None, None, True),
    "netfx48": ([], "NetFx4Extended-ASPNET45", None, False),
    "tzauto": ([_d("SYS", r"ControlSet001\Services\tzautoupdate", "Start", 3), _d("SYS", r"ControlSet001\Services\W32Time", "Start", 2)], None, None, False),
    "nowu": ([_d("SOFT", r"Policies\Microsoft\Windows\WindowsUpdate\AU", "NoAutoUpdate", 1)], None, None, False),
    "hyperv": ([], "Microsoft-Hyper-V-All", None, False),
    "nocortana": ([_d("SOFT", r"Policies\Microsoft\Windows\Windows Search", "AllowCortana", 0)], None, None, False),
    "nobing": ([_d("DEF", r"Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", 1),
                _d("DEF", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0)], None, None, False),
    "clocksec": ([_d("DEF", ADV, "ShowSecondsInSystemClock", 1)], None, None, False),
    "gpedit": ([], None, None, True),
    "nohvci": ([_d("SYS", r"ControlSet001\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", 0)], None, None, False),
    "tbtrans": ([_d("DEF", ADV, "TaskbarAcrylicOpacity", 0), _d("DEF", r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", 1)],
                None, None, False),
    "sharelan": ([_d("SYS", r"ControlSet001\Services\LanmanWorkstation\Parameters", "AllowInsecureGuestAuth", 1),
                  _d("SYS", r"ControlSet001\Services\LanmanWorkstation\Parameters", "RequireSecuritySignature", 0),
                  _d("SOFT", r"Policies\Microsoft\Windows\LanmanWorkstation", "AllowInsecureGuestAuth", 1)], None, _FW_LAN, False),
    "shareprint": ([_d("SYS", r"ControlSet001\Control\Print", "RpcAuthnLevelPrivacyEnabled", 0),
                    _d("SOFT", r"Policies\Microsoft\Windows NT\Printers\RPC", "RpcUseNamedPipeProtocol", 1),
                    _d("SOFT", r"Policies\Microsoft\Windows NT\Printers\RPC", "RpcProtocols", 7)], None, _FW_PRN, False),
    "oldmenu": ([_s("DEF", r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32", None, "")], None, None, False),
    "showhidden": ([_d("DEF", ADV, "Hidden", 1)], None, None, False),
    "desktopicons": ([_d("DEF", _NSP, "{20D04FE0-3AEA-1069-A2D8-08002B30309D}", 0), _d("DEF", _NSP, "{5399E694-6CE5-4D6C-8FCE-1D8870FDCBA0}", 0)],
                     None, None, False),
    "nowidgets": ([_d("DEF", ADV, "TaskbarDa", 0), _d("SOFT", r"Policies\Microsoft\Dsh", "AllowNewsAndInterests", 0)], None, None, False),
    "ctxtools": ([], None, None, True),
    "nouac": ([_d("SOFT", r"Microsoft\Windows\CurrentVersion\Policies\System", "ConsentPromptBehaviorAdmin", 0),
               _d("SOFT", r"Microsoft\Windows\CurrentVersion\Policies\System", "PromptOnSecureDesktop", 0)], None, None, False),
    "notelemetry": ([_d("SOFT", r"Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", 0),
                     _d("SOFT", r"Policies\Microsoft\Windows\AppPrivacy", "LetAppsRunInBackground", 2),
                     _d("DEF", r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications", "GlobalUserDisabled", 1)], None, None, False),
    "showext": ([_d("DEF", ADV, "HideFileExt", 0)], None, None, False),
    "nofaststart": ([_d("SYS", r"ControlSet001\Control\Session Manager\Power", "HiberbootEnabled", 0)], None, None, False),
    "longpath": ([_d("SYS", r"ControlSet001\Control\FileSystem", "LongPathsEnabled", 1)], None, None, False),
    "numlock": ([_s("DEF", r"Control Panel\Keyboard", "InitialKeyboardIndicators", "2"),
                 _s("UDEF", r"Control Panel\Keyboard", "InitialKeyboardIndicators", "2147483650")], None, None, False),
    "noedgefirst": ([_d("SOFT", r"Policies\Microsoft\Edge", "HideFirstRunExperience", 1)], None, None, False),
    "visualfx": ([_d("DEF", r"Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", 1)], None, None, False),
    "nobitlocker": ([_d("SYS", r"ControlSet001\Control\BitLocker", "PreventDeviceEncryption", 1)], None, None, False),
    "noads": (_NOADS, None, None, False),
    "hiperf": ([], None, f"cmd /c powercfg /setactive {HIPERF} || (powercfg -duplicatescheme {HIPERF} {HIPERF} & powercfg /setactive {HIPERF})", False),
}


def _ctx_subs():
    to_file = 'cmd.exe /c takeown /f "%1" && icacls "%1" /grant *S-1-5-32-544:F'
    to_dir = 'cmd.exe /c takeown /f "%1" /r /d y && icacls "%1" /grant *S-1-5-32-544:F /t /c /q'
    cmd_here = "powershell.exe -WindowStyle Hidden -NoProfile -Command \"Start-Process cmd.exe -ArgumentList '/s','/k','pushd \\\"%V\\\"' -Verb RunAs\""
    ps_here = ("powershell.exe -WindowStyle Hidden -NoProfile -Command \"Start-Process powershell.exe -ArgumentList "
               "'-NoExit','-Command','Set-Location -LiteralPath \\\"%V\\\"' -Verb RunAs\"")
    S = lambda k, n, v: ("SOFT", k, n, "sz", v)        # noqa: E731
    subs = {"takeown": [], "cmdhere": [], "pshere": []}
    for root in (r"Classes\*\shell\runas", r"Classes\Directory\shell\runas"):
        c = to_dir if "Directory" in root else to_file
        subs["takeown"] += [S(root, None, "Take Ownership"), S(root, "HasLUAShield", ""), S(root, "NoWorkingDirectory", ""),
                            S(root + r"\command", None, c), S(root + r"\command", "IsolatedCommand", c)]
    for root in (r"Classes\Directory\Background\shell\W11B_CmdAdmin", r"Classes\Directory\shell\W11B_CmdAdmin"):
        subs["cmdhere"] += [S(root, None, "Mở CMD tại đây (Admin)"), S(root, "HasLUAShield", ""), S(root, "Icon", "cmd.exe"), S(root + r"\command", None, cmd_here)]
    for root in (r"Classes\Directory\Background\shell\W11B_PsAdmin", r"Classes\Directory\shell\W11B_PsAdmin"):
        subs["pshere"] += [S(root, None, "Mở PowerShell tại đây (Admin)"), S(root, "HasLUAShield", ""), S(root, "Icon", "powershell.exe"),
                           S(root + r"\command", None, ps_here)]
    subs["copyto"] = [S(r"Classes\AllFilesystemObjects\shellex\ContextMenuHandlers\{C2FBB630-2971-11D1-A18C-00C04FB68F35}", None, "")]
    subs["moveto"] = [S(r"Classes\AllFilesystemObjects\shellex\ContextMenuHandlers\{C2FBB631-2971-11D1-A18C-00C04FB68F35}", None, "")]
    rx = r"Classes\DesktopBackground\Shell\W11B_RestartExplorer"
    subs["restartexp"] = [S(rx, None, "Khởi động lại Explorer"), S(rx, "Icon", "explorer.exe"), S(rx, "Position", "Bottom"),
                          S(rx + r"\command", None, "cmd.exe /c taskkill /f /im explorer.exe & start explorer.exe")]
    return subs


CTX = _ctx_subs()

APPX = {
    "officehub": ["Microsoft.MicrosoftOfficeHub"], "outlook": ["Microsoft.OutlookForWindows"], "todo": ["Microsoft.Todos"],
    "teams": ["MSTeams", "MicrosoftTeams"], "stickynotes": ["Microsoft.MicrosoftStickyNotes"], "clipchamp": ["Clipchamp.Clipchamp"],
    "photos": ["Microsoft.Windows.Photos"], "mediaplayer": ["Microsoft.ZuneMusic"], "moviestv": ["Microsoft.ZuneVideo"],
    "camera": ["Microsoft.WindowsCamera"], "xbox": ["Microsoft.GamingApp", "Microsoft.XboxApp"],
    "gamebar": ["Microsoft.XboxGamingOverlay", "Microsoft.XboxGameOverlay"],
    "xboxid": ["Microsoft.XboxIdentityProvider", "Microsoft.Xbox.TCUI", "Microsoft.XboxSpeechToTextOverlay"],
    "solitaire": ["Microsoft.MicrosoftSolitaireCollection"], "bingsearch": ["Microsoft.BingSearch"], "news": ["Microsoft.BingNews"],
    "weather": ["Microsoft.BingWeather"], "gethelp": ["Microsoft.GetHelp"], "tips": ["Microsoft.Getstarted"], "feedback": ["Microsoft.WindowsFeedbackHub"],
    "copilot": ["Microsoft.Copilot"], "powerautomate": ["Microsoft.PowerAutomateDesktop"], "quickassist": ["MicrosoftCorporationII.QuickAssist"],
    "phonelink": ["Microsoft.YourPhone"], "family": ["MicrosoftCorporationII.MicrosoftFamily"], "devhome": ["Microsoft.Windows.DevHome"],
    "maps": ["Microsoft.WindowsMaps"], "people": ["Microsoft.People"], "soundrec": ["Microsoft.WindowsSoundRecorder"], "alarms": ["Microsoft.WindowsAlarms"],
    "snipping": ["Microsoft.ScreenSketch"], "paint": ["Microsoft.Paint"], "mpeg2": ["Microsoft.MPEG2VideoExtension"],
    "rawimage": ["Microsoft.RawImageExtension"], "heif": ["Microsoft.HEIFImageExtension"], "vp9": ["Microsoft.VP9VideoExtensions"],
    "webp": ["Microsoft.WebpImageExtension"],
}

# ============================== AUTOUNATTEND (y như UaSettings / Unattend) ==============================
GENERIC_KEYS = {"home": "YTMG3-N6DKC-DKB77-7M9GH-8HVX7", "home n": "4CPRK-NM3K3-X6XXQ-RXX86-WXCHW",
                "home single language": "BT79Q-G7N6G-PGBYW-4YWX6-6F4BT", "pro": "VK7JG-NPHTM-C97JM-9MPGT-3V66T",
                "pro n": "2B87N-8KFHP-DKV6R-Y2C8J-PKCKT", "pro for workstations": "DXG7C-N36C4-C4HTG-X4T3X-2YV77",
                "pro education": "8PTT6-RNW4C-6V7J2-C2D3X-MHBPB", "education": "YNMGQ-8RYV3-4PGQ3-C8XTP-7CFBY",
                "enterprise": "NPPR9-FWDCX-D2C8J-H872K-2YT43"}   # key cài đặt chung của Microsoft: chỉ để chọn phiên bản, KHÔNG kích hoạt
UA_DEF = {"uilang": "", "region": "vi-VN", "keyboard": "0409:00000409", "tz": "SE Asia Standard Time", "pcname": "", "user": "Admin", "pass": "",
          "tpm": True, "msa": True, "hide_oobe": True, "no_oobe_update": True, "edition": "", "wifi_ssid": "", "wifi_pass": "", "wifi_sec": "WPA2PSK",
          "iso_lang": "", "image_lang": ""}
WU_KEY = r"HKLM\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate"
WU_BLOCK = [f'reg.exe add "{WU_KEY}" /v WUServer /t REG_SZ /d http://127.0.0.1 /f',
            f'reg.exe add "{WU_KEY}" /v WUStatusServer /t REG_SZ /d http://127.0.0.1 /f',
            f'reg.exe add "{WU_KEY}" /v DoNotConnectToWindowsUpdateInternetLocations /t REG_DWORD /d 1 /f',
            f'reg.exe add "{WU_KEY}" /v DisableWindowsUpdateAccess /t REG_DWORD /d 1 /f',
            f'reg.exe add "{WU_KEY}\\AU" /v UseWUServer /t REG_DWORD /d 1 /f']
WU_UNBLOCK = (f'cmd /c reg delete "{WU_KEY}" /v WUServer /f & reg delete "{WU_KEY}" /v WUStatusServer /f & reg delete "{WU_KEY}" '
              f'/v DoNotConnectToWindowsUpdateInternetLocations /f & reg delete "{WU_KEY}" /v DisableWindowsUpdateAccess /f & reg delete "{WU_KEY}\\AU" /v UseWUServer /f')
WIFI_FILE = r"C:\Windows\Setup\Scripts\W11B\wifi.xml"
COMP = 'processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS"'


def ua_validate(u):
    pc, user = u.get("pcname") or "", u.get("user") or ""
    if pc:
        if not re.fullmatch(r"[A-Za-z0-9-]{1,15}", pc):
            return "Tên máy chỉ gồm chữ không dấu, số, dấu '-' và tối đa 15 ký tự."
        if pc.isdigit():
            return "Tên máy không được chỉ toàn số."
    if user:
        if len(user) > 20:
            return "Tên tài khoản tối đa 20 ký tự."
        if re.search(r'[\\/\[\]:;|=,+*?<>"@]', user):
            return "Tên tài khoản có ký tự không hợp lệ."
        if user.lower() in ("administrator", "guest", "defaultaccount"):
            return "Không dùng được tên tài khoản hệ thống: " + user
    ss = u.get("wifi_ssid") or ""
    if ss:
        if len(ss.encode("utf-8")) > 32:
            return "Tên Wi-Fi (SSID) tối đa 32 ký tự."
        if '"' in ss:
            return 'Tên Wi-Fi không được chứa dấu ".'
        if u.get("wifi_sec") != "open" and not 8 <= len(u.get("wifi_pass") or "") <= 63:
            return "Mật khẩu Wi-Fi phải dài 8–63 ký tự."
    return None


def ua_summary(u):
    p = [u["region"], "máy: " + (u["pcname"] or "ngẫu nhiên"), "user: " + (u["user"] or "nhập khi cài")]
    if u["edition"]:
        p.append(u["edition"])
    if u["wifi_ssid"]:
        p.append("Wi-Fi " + u["wifi_ssid"])
    if u["tpm"]:
        p.append("bỏ TPM")
    if u["msa"]:
        p.append("bỏ TK Microsoft")
    if u["no_oobe_update"]:
        p.append("không cập nhật lúc cài")
    return " · ".join(p)


def pick_edition(names, cur):
    if not names:
        return cur or ""
    if cur and cur in names:
        return cur
    return next((n for n in names if re.search(r"\sPro$", n, re.I)), names[0])


def edition_key(ed):
    if not ed:
        return None
    return GENERIC_KEYS.get(re.sub(r"^Windows\s+1[01]\s+", "", ed, flags=re.I).strip().lower())


def wifi_xml(u):
    if not u.get("wifi_ssid"):
        return None
    x, op = X(u["wifi_ssid"]), u.get("wifi_sec") == "open"
    L = ['<?xml version="1.0"?>', '<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">', f"  <name>{x}</name>",
         f"  <SSIDConfig><SSID><name>{x}</name></SSID></SSIDConfig>", "  <connectionType>ESS</connectionType>", "  <connectionMode>auto</connectionMode>",
         "  <MSM><security>",
         f"    <authEncryption><authentication>{'open' if op else X(u['wifi_sec'])}</authentication><encryption>{'none' if op else 'AES'}"
         "</encryption><useOneX>false</useOneX></authEncryption>"]
    if not op:
        L.append(f"    <sharedKey><keyType>passPhrase</keyType><protected>false</protected><keyMaterial>{X(u.get('wifi_pass'))}</keyMaterial></sharedKey>")
    L += ["  </security></MSM>", "</WLANProfile>"]
    return "\r\n".join(L) + "\r\n"


def wifi_cmd(u):
    if not u.get("wifi_ssid"):
        return None
    return f'cmd /c netsh wlan add profile filename="{WIFI_FILE}" user=all & netsh wlan connect name="{u["wifi_ssid"]}"'


def unattend(u, cmds, sp_extra=None):
    """autounattend.xml - không chia ổ đĩa (chọn ổ cài bằng tay). u=None: chỉ có lệnh lần đăng nhập đầu."""
    b = ['<?xml version="1.0" encoding="utf-8"?>',
         f"<!-- Created by Win11 Builder v{VERSION} (Win AIO) - by Duy Anh. No disk partitioning: choose the install disk manually. -->",
         '<unattend xmlns="urn:schemas-microsoft-com:unattend" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">']
    cmd = lambda o, p: b.append(f'        <RunSynchronousCommand wcm:action="add"><Order>{o}</Order><Path>{X(p)}</Path></RunSynchronousCommand>')  # noqa: E731

    def first_logon(cs):
        if not cs:
            return
        b.append("      <FirstLogonCommands>")
        for i, (c, d) in enumerate(cs):
            b.append(f'        <SynchronousCommand wcm:action="add"><Order>{i + 1}</Order><CommandLine>{X(c)}</CommandLine><Description>{X(d)}</Description></SynchronousCommand>')
        b.append("      </FirstLogonCommands>")

    if u is None:
        b += ['  <settings pass="oobeSystem">', f'    <component name="Microsoft-Windows-Shell-Setup" {COMP}>']
        first_logon(cmds)
        b += ["    </component>", "  </settings>", "</unattend>"]
        return "\r\n".join(b) + "\r\n"

    def intl(pe):
        # windowsPE: ngôn ngữ phải có trong boot.wim -> dùng ngôn ngữ chọn, không thì ngôn ngữ của ISO
        ui = u["uilang"] or (u["image_lang"] if not pe and u["image_lang"] else u["iso_lang"])
        b.append(f'    <component name="Microsoft-Windows-International-Core{"-WinPE" if pe else ""}" {COMP}>')
        b.append(f"      <InputLocale>{X(u['keyboard'])}</InputLocale>")
        if pe and ui:
            b.append(f"      <SetupUILanguage><UILanguage>{X(ui)}</UILanguage></SetupUILanguage>")
        b.append(f"      <SystemLocale>{X(u['region'])}</SystemLocale>")
        if ui:
            b.append(f"      <UILanguage>{X(ui)}</UILanguage>")
        b.append(f"      <UserLocale>{X(u['region'])}</UserLocale>")
        b.append("    </component>")

    # ----- windowsPE -----
    b.append('  <settings pass="windowsPE">')
    intl(True)
    b.append(f'    <component name="Microsoft-Windows-Setup" {COMP}>')
    if u["edition"]:
        b += ["      <ImageInstall>", "        <OSImage>",
              f'          <InstallFrom><MetaData wcm:action="add"><Key>/IMAGE/NAME</Key><Value>{X(u["edition"])}</Value></MetaData></InstallFrom>',
              "          <WillShowUI>OnError</WillShowUI>", "        </OSImage>", "      </ImageInstall>"]
    if u["tpm"]:
        b.append("      <RunSynchronous>")
        for i, v in enumerate(("BypassTPMCheck", "BypassSecureBootCheck", "BypassRAMCheck", "BypassCPUCheck", "BypassStorageCheck")):
            cmd(i + 1, f'reg.exe add "HKLM\\SYSTEM\\Setup\\LabConfig" /v {v} /t REG_DWORD /d 1 /f')
        b.append("      </RunSynchronous>")
    b += ["      <UserData>", "        <AcceptEula>true</AcceptEula>"]
    k = edition_key(u["edition"])
    if k:
        b.append(f"        <ProductKey><Key>{k}</Key><WillShowUI>OnError</WillShowUI></ProductKey>")
    b += ["      </UserData>", "    </component>", "  </settings>"]

    # ----- specialize -----
    b.append('  <settings pass="specialize">')
    sp = []
    if u["msa"]:
        sp.append('reg.exe add "HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\OOBE" /v BypassNRO /t REG_DWORD /d 1 /f')
    if u["no_oobe_update"]:                 # Wi-Fi chỉ nạp ở FirstLogon -> OOBE không có mạng, không tự tải cập nhật
        sp += WU_BLOCK
    sp += sp_extra or []
    if sp:
        b += [f'    <component name="Microsoft-Windows-Deployment" {COMP}>', "      <RunSynchronous>"]
        for i, c in enumerate(sp):
            cmd(i + 1, c)
        b += ["      </RunSynchronous>", "    </component>"]
    b += [f'    <component name="Microsoft-Windows-Shell-Setup" {COMP}>', f"      <ComputerName>{X(u['pcname']) or '*'}</ComputerName>",
          f"      <TimeZone>{X(u['tz'])}</TimeZone>", "    </component>", "  </settings>"]

    # ----- oobeSystem -----
    cmds = list(cmds or [])
    if u["no_oobe_update"]:
        cmds.insert(0, (WU_UNBLOCK, "W11B Mo lai Windows Update"))
    b.append('  <settings pass="oobeSystem">')
    intl(False)
    b.append(f'    <component name="Microsoft-Windows-Shell-Setup" {COMP}>')
    if u["user"]:
        b.append(f"      <AutoLogon><Username>{X(u['user'])}</Username><Enabled>true</Enabled><LogonCount>1</LogonCount>"
                 f"<Password><Value>{X(u['pass'])}</Value><PlainText>true</PlainText></Password></AutoLogon>")
    first_logon(cmds)
    b += ["      <OOBE>", "        <HideEULAPage>true</HideEULAPage>"]
    if u["user"]:
        b.append("        <HideLocalAccountScreen>true</HideLocalAccountScreen>")
    b.append("        <HideOEMRegistrationScreen>true</HideOEMRegistrationScreen>")
    if u["msa"]:
        b.append("        <HideOnlineAccountScreens>true</HideOnlineAccountScreens>")
    if u["hide_oobe"] or u["wifi_ssid"] or u["user"]:
        b += ["        <HideWirelessSetupInOOBE>true</HideWirelessSetupInOOBE>", "        <ProtectYourPC>3</ProtectYourPC>"]
    b += ["      </OOBE>", f"      <TimeZone>{X(u['tz'])}</TimeZone>"]
    if u["user"]:
        b += ['      <UserAccounts><LocalAccounts><LocalAccount wcm:action="add">',
              f"        <Name>{X(u['user'])}</Name><DisplayName>{X(u['user'])}</DisplayName><Group>Administrators</Group>",
              f"        <Password><Value>{X(u['pass'])}</Value><PlainText>true</PlainText></Password>",
              "      </LocalAccount></LocalAccounts></UserAccounts>"]
    b += ["    </component>", "  </settings>", "</unattend>"]
    return "\r\n".join(b) + "\r\n"


# ============================== FONT / NGÔN NGỮ ==============================
FONT_EXT = (".ttf", ".otf", ".ttc")


def _sfnt_name(d, off):
    be16 = lambda o: struct.unpack_from(">H", d, o)[0]           # noqa: E731
    be32 = lambda o: struct.unpack_from(">I", d, o)[0]           # noqa: E731
    for i in range(be16(off + 4)):
        rec = off + 12 + 16 * i
        if d[rec:rec + 4] != b"name":
            continue
        t = be32(rec + 8)
        count, so0 = be16(t + 2), t + be16(t + 4)
        win = win_any = mac = None
        for k in range(count):
            r = t + 6 + 12 * k
            pid, eid, lid, nid, ln, so = (be16(r + 2 * x) for x in range(6))
            if nid != 4:
                continue
            p = so0 + so
            if p + ln > len(d):
                continue
            if pid == 3 and eid in (0, 1, 10):
                s = d[p:p + ln].decode("utf-16-be", "ignore")
                if lid == 0x409:
                    win = s
                elif win_any is None:
                    win_any = s
            elif pid == 1 and eid == 0 and mac is None:
                mac = d[p:p + ln].decode("latin-1", "ignore")
        n = win or win_any or mac
        return n.replace("\0", "").strip() if n and n.strip() else None
    return None


def font_full_name(f):
    """Tên đầy đủ của font (nameID 4); .ttc ghép các tên bằng " & " như Windows."""
    try:
        d = Path(f).read_bytes()
        names = []
        if d[:4] == b"ttcf":
            num = struct.unpack_from(">I", d, 8)[0]
            for i in range(min(num, 64)):
                n = _sfnt_name(d, struct.unpack_from(">I", d, 12 + 4 * i)[0])
                if n and n not in names:
                    names.append(n)
        else:
            n = _sfnt_name(d, 0)
            if n:
                names.append(n)
        return " & ".join(names) or None
    except Exception:                       # noqa: BLE001
        return None


def find_lang_packages(d):
    """Gói tiếng Việt: Language Pack (cab/esd, x64) + các gói LanguageFeatures (cab)."""
    files = []
    if d and os.path.isdir(d):
        for root, _, fs in os.walk(d):
            for n in fs:
                if n.lower().endswith((".cab", ".esd")) and "vi-vn" in n.lower():
                    files.append(os.path.join(root, n))
            if len(files) > 5000:
                break
    x64 = lambda f: any(a in os.path.basename(f).lower() for a in ("amd64", "x64"))   # noqa: E731
    lps = sorted((f for f in files if re.search("Language-?Pack", os.path.basename(f), re.I) and x64(f)),
                 key=lambda f: 0 if f.lower().endswith(".cab") else 1)
    fods = sorted((f for f in files if "languagefeatures-" in os.path.basename(f).lower() and x64(f) and f.lower().endswith(".cab")),
                  key=lambda f: (0 if "-basic-" in os.path.basename(f).lower() else 1, f))
    return (lps[0] if lps else None), fods


def find_oscdimg(extra=()):
    c = [p for p in extra if p]
    for pf in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", "")):
        for arch in ("amd64", "x86", "arm64"):
            c.append(os.path.join(pf, r"Windows Kits\10\Assessment and Deployment Kit\Deployment Tools", arch, r"Oscdimg\oscdimg.exe"))
    return next((p for p in c if p and os.path.isfile(p)), None)


def clean_label(label):
    lb = re.sub(r"[^A-Z0-9_]", "_", (label or "").upper())
    if not lb.strip("_"):
        lb = "W11_RST_WIFI"
    return lb[:32]


def Q(s):
    return '"' + str(s).rstrip("\\") + '"'


# IMAPI2 (có sẵn trong Windows) tạo ISO khi máy không có oscdimg: boot BIOS + UEFI, UDF (file > 4 GB).
IMAPI_PS = r"""
$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'
Add-Type -TypeDefinition @'
using System; using System.IO; using System.Collections.Generic; using System.Reflection;
using System.Runtime.InteropServices; using System.Runtime.InteropServices.ComTypes;
public static class W11BIso {
  [DllImport("shlwapi.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void SHCreateStreamOnFileEx(string f, uint mode, uint attr, [MarshalAs(UnmanagedType.Bool)] bool create, IStream tpl, out IStream s);
  static object P(object o, string n) { return o.GetType().InvokeMember(n, BindingFlags.GetProperty, null, o, null); }
  static void S(object o, string n, object v) { o.GetType().InvokeMember(n, BindingFlags.SetProperty, null, o, new object[] { v }); }
  static object M(object o, string n, params object[] a) { return o.GetType().InvokeMember(n, BindingFlags.InvokeMethod, null, o, a); }
  static object Boot(string f, int plat) {
    object b = Activator.CreateInstance(Type.GetTypeFromProgID("IMAPI2FS.BootOptions"));
    IStream s; SHCreateStreamOnFileEx(f, 0x20, 0, false, null, out s);
    M(b, "AssignBootImage", s); S(b, "Manufacturer", "Microsoft"); S(b, "PlatformId", plat); S(b, "Emulation", 0); return b;
  }
  public static void Make(string dir, string path, string label, string etfs, string efi) {
    object fsi = Activator.CreateInstance(Type.GetTypeFromProgID("IMAPI2FS.MsftFileSystemImage"));
    M(fsi, "ChooseImageDefaultsForMediaType", 18); S(fsi, "FileSystemsToCreate", 4); S(fsi, "UDFRevision", 0x102); S(fsi, "VolumeName", label);
    var boots = new List<object>();
    if (File.Exists(etfs)) boots.Add(Boot(etfs, 0));
    if (File.Exists(efi)) boots.Add(Boot(efi, 0xEF));
    if (boots.Count == 1) S(fsi, "BootImageOptions", boots[0]);
    else try { S(fsi, "BootImageOptionsArray", boots.ToArray()); }
    catch (Exception e) { Console.WriteLine("Canh bao: khong ghep duoc boot BIOS + UEFI (" + e.GetBaseException().Message + ") -> ISO chi boot UEFI"); S(fsi, "BootImageOptions", boots[boots.Count - 1]); }
    Console.WriteLine("IMAPI2: dang quet file...");
    M(P(fsi, "Root"), "AddTree", dir, false);
    Console.WriteLine("IMAPI2: dang ghi ISO...");
    object res = M(fsi, "CreateResultImage");
    IStream img = (IStream)P(res, "ImageStream");
    long total = (long)(int)P(res, "TotalBlocks") * (int)P(res, "BlockSize"), done = 0, last = -1;
    byte[] buf = new byte[4 << 20]; IntPtr pr = Marshal.AllocHGlobal(4);
    try { using (var fs = new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20)) {
      while (true) { img.Read(buf, buf.Length, pr); int n = Marshal.ReadInt32(pr); if (n <= 0) break; fs.Write(buf, 0, n); done += n;
        if (total > 0) { long pc = done * 1000 / total; if (pc != last) { last = pc; Console.WriteLine("[" + (pc / 10.0).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + "%]"); } } } } }
    finally { Marshal.FreeHGlobal(pr); }
    Console.WriteLine("IMAPI2 OK");
  }
}
'@
[W11BIso]::Make($env:W11B_DIR, $env:W11B_OUT, $env:W11B_LABEL, $env:W11B_ETFS, $env:W11B_EFI)
"""


class Cancelled(Exception):
    pass


# ============================== BUILD ==============================
class Builder:
    """Một lần build. job: iso, out, edition (chỉ giữ phiên bản này; trống = giữ tất cả), rst {key: exe/zip/thư mục}, wifi, other,
    folder, shortcuts [{rel, name, desktop, startup}], script, updates, fonts, lang_dir, lang_default, tweaks, ctx, appx,
    ua (dict theo UA_DEF hoặc None), optimize, cleanup. log(text, kind) - kind: dim/ok/warn/err/step; prog(pct 0-100, text)."""

    def __init__(self, job, log=None, prog=None):
        self.j = dict(job)
        self._log = log or (lambda s, k="": print(s))
        self._prog = prog or (lambda p, t: None)
        self.cancel = threading.Event()
        self.proc = None
        self.hives = []
        self.step_no, self.step_total, self.step_name, self._last = -1, 1, "", -1.0

    # ---------- log / tiến độ ----------
    def log(self, s, kind=""):
        try:
            self._log(s, kind)
        except Exception:                   # noqa: BLE001
            pass

    def step(self, name):
        self.step_no += 1
        self.step_name = name
        self.log("■ " + name, "step")
        self.sub(0)

    def sub(self, f):
        f = max(0.0, min(1.0, f))
        if abs(f - self._last) < 0.002 and f not in (0, 1):
            return
        self._last = f
        sn = max(0, self.step_no)
        st = max(self.step_total, sn + 1)
        self._prog(round((sn + f) / st * 100, 1), f"Bước {sn + 1}/{st}: {self.step_name} — {f * 100:.0f}%")

    def check_cancel(self):
        if self.cancel.is_set():
            raise Cancelled()

    def stop(self):
        self.cancel.set()
        p = self.proc
        try:
            if p and p.poll() is None:
                p.kill()
        except Exception:                   # noqa: BLE001
            pass

    # ---------- chạy tiến trình (đọc từng dòng, bắt % của DISM / oscdimg) ----------
    def run(self, exe, args, on_pct=None, cap=None, timeout=None, quiet=False, ignore_cancel=False, env=None):
        if not ignore_cancel:
            self.check_cancel()
        if not quiet:
            self.log(f"> {os.path.basename(exe)} {args}", "dim")
        try:
            p = subprocess.Popen(f'"{exe}" {args}', stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 cwd=os.path.dirname(exe) or None, creationflags=NOWIN, env=env)
        except OSError as e:
            raise RuntimeError(f"Không chạy được {exe}: {e}") from e
        self.proc = p
        timer = None
        if timeout:
            def _kill():
                try:
                    p.kill()
                    self.log(f"   Hết thời gian chờ: {os.path.basename(exe)}", "warn")
                except Exception:           # noqa: BLE001
                    pass
            timer = threading.Timer(timeout, _kill)
            timer.start()
        buf = b""
        try:
            while True:
                chunk = p.stdout.read1(65536) if hasattr(p.stdout, "read1") else p.stdout.read(4096)
                if not chunk:
                    break
                buf += chunk
                parts = re.split(rb"[\r\n]", buf)
                buf = parts.pop()
                for ln in parts:
                    self._line(ln, on_pct, cap, quiet)
            if buf:
                self._line(buf, on_pct, cap, quiet)
            p.wait()
        finally:
            if timer:
                timer.cancel()
            self.proc = None
        if not ignore_cancel:
            self.check_cancel()
        return p.returncode

    def _line(self, raw, on_pct, cap, quiet):
        try:
            line = raw.decode("oem")
        except (LookupError, UnicodeDecodeError):
            line = raw.decode("utf-8", "replace")
        if cap is not None:
            cap.append(line)
        t = line.strip()
        if not t:
            return
        m = re.search(r"(\d+(?:\.\d+)?)\s*%", t)
        if m and (t.startswith("[") or "complete" in t.lower()):
            if on_pct:
                try:
                    on_pct(float(m.group(1)))
                except ValueError:
                    pass
            return
        if not quiet and not t.startswith(("Deployment Image Servicing", "Version:")):
            self.log("  " + t, "dim")

    def ps(self, script, cap=None, timeout=120, quiet=True, ignore_cancel=False, env=None):
        enc = base64.b64encode(("$ProgressPreference='SilentlyContinue'; " + script).encode("utf-16-le")).decode()
        return self.run(POWERSHELL, f"-NoProfile -ExecutionPolicy Bypass -EncodedCommand {enc}", cap=cap, timeout=timeout,
                        quiet=quiet, ignore_cancel=ignore_cancel, env=env)

    def dism(self, args, on_pct=None, **kw):
        return self.run(DISM, "/English " + args, on_pct, **kw)

    @staticmethod
    def chk(code, what):
        if code != 0:
            raise RuntimeError(f"DISM {what} thất bại (mã {code}). Xem chi tiết trong log hoặc C:\\Windows\\Logs\\DISM\\dism.log")

    # ---------- file ----------
    def copy_tree(self, src, dst, progress):
        src = str(src).rstrip("\\/") + os.sep
        files = []
        for root, _, fs in os.walk(src):
            for n in fs:
                files.append(os.path.join(root, n))
        total = sum(os.path.getsize(f) for f in files) or 1
        done = 0
        for f in files:
            self.check_cancel()
            to = os.path.join(dst, f[len(src):])
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(f, "rb") as a, open(to, "wb") as b:
                while True:
                    blk = a.read(4 << 20)
                    if not blk:
                        break
                    b.write(blk)
                    done += len(blk)
                    if progress:
                        self.sub(done / total)
                    if self.cancel.is_set():
                        break
            try:
                os.chmod(to, stat.S_IWRITE | stat.S_IREAD)
            except OSError:
                pass
        self.check_cancel()

    def force_delete(self, d):
        def onerr(fn, p, _):
            try:
                os.chmod(p, stat.S_IWRITE)
                fn(p)
            except OSError:
                pass
        for t in range(3):
            if not os.path.isdir(d):
                return
            try:
                shutil.rmtree(d, onerror=onerr)
                if not os.path.isdir(d):
                    return
            except OSError as e:
                if t == 2:
                    self.log(f"Không xóa được {d}: {e}", "warn")
            time.sleep(1.5)

    @staticmethod
    def count_inf(d):
        n = 0
        for _, _, fs in os.walk(d):
            n += sum(1 for f in fs if f.lower().endswith(".inf"))
        return n

    def prepare_driver(self, src, dest, is_rst):
        os.makedirs(dest, exist_ok=True)
        if os.path.isdir(src):
            self.copy_tree(src, dest, False)
        else:
            ext = os.path.splitext(src)[1].lower()
            if ext == ".zip":
                zipfile.ZipFile(src).extractall(dest)
            elif ext == ".exe":
                if not is_rst:
                    raise RuntimeError("Driver phải là file .zip hoặc thư mục: " + src)
                self.extract_rst(src, dest)
            else:
                raise RuntimeError("Không hỗ trợ loại file: " + src)
        if self.count_inf(dest) == 0:           # zip lồng zip, hoặc zip chứa SetupRST.exe
            for root, _, fs in os.walk(dest):
                for n in fs:
                    if n.lower().endswith(".zip"):
                        try:
                            zipfile.ZipFile(os.path.join(root, n)).extractall(os.path.join(root, os.path.splitext(n)[0]))
                        except Exception:   # noqa: BLE001
                            pass
            if is_rst and self.count_inf(dest) == 0:
                for root, _, fs in list(os.walk(dest)):
                    for n in fs:
                        if n.lower().startswith("setup") and n.lower().endswith(".exe"):
                            self.extract_rst(os.path.join(root, n), os.path.join(dest, "x_" + os.path.splitext(n)[0]))
        n = self.count_inf(dest)
        if n == 0:
            raise RuntimeError(f"Không tìm thấy file .inf trong: {src}\nHãy giải nén driver thủ công rồi chọn thư mục.")
        return n

    def extract_rst(self, exe, dest):
        os.makedirs(dest, exist_ok=True)
        self.log(f"   Giải nén {os.path.basename(exe)} -extractdrivers ...")
        self.run(exe, "-extractdrivers " + Q(dest), timeout=180)

    def prepare_fonts(self, src, dest):
        os.makedirs(dest, exist_ok=True)
        ext = os.path.splitext(src)[1].lower()
        if os.path.isdir(src):
            self.copy_tree(src, dest, False)
        elif ext == ".zip":
            zipfile.ZipFile(src).extractall(dest)
        elif ext in FONT_EXT:
            shutil.copy2(src, os.path.join(dest, os.path.basename(src)))
        else:
            raise RuntimeError("Font phải là file .zip, .ttf, .otf, .ttc hoặc thư mục: " + src)
        for _ in range(3):
            zips = [os.path.join(r, n) for r, _, fs in os.walk(dest) for n in fs if n.lower().endswith(".zip")]
            if not zips:
                break
            for z in zips:
                try:
                    zipfile.ZipFile(z).extractall(os.path.splitext(z)[0] + "_zip")
                except Exception:           # noqa: BLE001
                    pass
                try:
                    os.remove(z)
                except OSError:
                    pass
        seen, out = set(), []
        for r, _, fs in os.walk(dest):
            for n in fs:
                if n.lower().endswith(FONT_EXT) and not n.startswith("._") and "__macosx" not in r.lower() and n.lower() not in seen:
                    seen.add(n.lower())
                    out.append(os.path.join(r, n))
        if not out:
            raise RuntimeError("Không tìm thấy font (.ttf/.otf/.ttc) trong: " + src)
        return out

    # ---------- ISO / WIM ----------
    def mount_iso(self, iso):
        p = os.path.abspath(iso).replace("'", "''")
        cap = []
        self.log("Mount ISO: " + os.path.basename(iso))
        self.ps("$ErrorActionPreference='Stop'; $p='" + p + "';"
                "$i=Get-DiskImage -ImagePath $p; if(-not $i.Attached){ $null=Mount-DiskImage -ImagePath $p }"
                "$v=$null; for($k=0; $k -lt 40; $k++){ $v=Get-DiskImage -ImagePath $p | Get-Volume | Select-Object -First 1; "
                "if($v -and $v.DriveLetter){break}; Start-Sleep -Milliseconds 500 }"
                "Write-Output ('DL=' + $v.DriveLetter); Write-Output ('LB=' + $v.FileSystemLabel)", cap=cap, timeout=120)
        out = "\n".join(cap)
        m = re.search(r"DL=([A-Za-z])", out)
        if not m:
            raise RuntimeError("Không mount được ISO. " + out.strip()[-300:])
        mb = re.search(r"LB=(.*)", out)
        return m.group(1).upper(), (mb.group(1).strip() if mb else "")

    def dismount_iso(self, iso):
        p = os.path.abspath(iso).replace("'", "''")
        self.ps(f"Dismount-DiskImage -ImagePath '{p}' | Out-Null", timeout=60, ignore_cancel=True)

    @staticmethod
    def find_install_image(sources):
        for n, esd in (("install.wim", False), ("install.esd", True)):
            f = os.path.join(sources, n)
            if os.path.isfile(f):
                return f, esd
        if os.path.isfile(os.path.join(sources, "install.swm")):
            raise RuntimeError("ISO dùng install.swm (đã chia nhỏ) — chưa hỗ trợ. Hãy dùng ISO gốc của Microsoft.")
        raise RuntimeError("Không tìm thấy sources\\install.wim / install.esd — đây có phải ISO cài Windows?")

    def wim_info(self, wim):
        cap = []
        code = self.dism("/Get-WimInfo /WimFile:" + Q(wim), cap=cap, quiet=True)
        lst, cur = [], None
        for line in cap:
            m = re.match(r"^\s*Index\s*:\s*(\d+)", line)
            if m:
                cur = {"index": int(m.group(1)), "name": ""}
                lst.append(cur)
                continue
            m = re.match(r"^\s*Name\s*:\s*(.+?)\s*$", line)
            if m and cur is not None:
                cur["name"] = m.group(1)
        if not lst:
            raise RuntimeError(f"Không đọc được {os.path.basename(wim)} (DISM mã {code}).")
        return lst

    def wim_lang(self, wim, index):
        cap = []
        self.dism(f"/Get-WimInfo /WimFile:{Q(wim)} /Index:{index}", cap=cap, quiet=True)
        m = re.search(r"([a-z]{2,3}-[A-Za-z]{2,4})\s*\(Default\)", "\n".join(cap))
        return m.group(1) if m else ""

    # ---------- tùy biến install.wim ----------
    def add_drivers(self, mnt, folder):
        if not os.path.isdir(folder):
            return
        c = self.dism(f"/Image:{Q(mnt)} /Add-Driver /Driver:{Q(folder)} /Recurse")
        if c != 0:
            self.log(f"   Cảnh báo: một số driver không thêm được (mã {c}) — thường do driver không hợp kiến trúc. Tiếp tục.", "warn")

    def remove_appx(self, mnt, prefixes):
        cap = []
        self.dism(f"/Image:{Q(mnt)} /Get-ProvisionedAppxPackages", cap=cap, quiet=True)
        n = 0
        for nm in re.findall(r"PackageName\s*:\s*(\S+)", "\n".join(cap)):
            if not any(nm.lower().startswith(p.lower() + "_") for p in prefixes):
                continue
            c = self.dism(f"/Image:{Q(mnt)} /Remove-ProvisionedAppxPackage /PackageName:{nm}", quiet=True)
            if c == 0:
                n += 1
            else:
                self.log(f"   Cảnh báo: không gỡ được {nm} (mã {c})", "warn")
        self.log(f"   Đã gỡ {n} app có sẵn.")

    def reg_load(self, key, f):
        if not os.path.isfile(f):
            raise RuntimeError("Không thấy " + f)
        c = self.run(REG, f"load {key} {Q(f)}", timeout=60, quiet=True)
        if c != 0:
            raise RuntimeError(f"Không nạp được registry {os.path.basename(f)} (mã {c})")
        self.hives.append(key)

    def reg_unload_all(self):
        for key in reversed(self.hives):
            for _ in range(5):
                if self.run(REG, f"unload {key}", timeout=30, quiet=True, ignore_cancel=True) == 0:
                    break
                time.sleep(1)
        self.hives = []

    @staticmethod
    def reg_esc(s):
        return s.replace("\\", "\\\\").replace('"', '\\"')

    def apply_tweaks(self, mnt, ops):
        hives = [("SOFT", "W11B_SOFT", r"Windows\System32\config\SOFTWARE"), ("SYS", "W11B_SYS", r"Windows\System32\config\SYSTEM"),
                 ("DEF", "W11B_DEF", r"Users\Default\NTUSER.DAT"), ("UDEF", "W11B_UDEF", r"Windows\System32\config\DEFAULT")]
        work = os.path.dirname(mnt)
        try:
            for hv, name, rel in hives:
                mine = [o for o in ops if o[0] == hv]
                if not mine:
                    continue
                sb = ["Windows Registry Editor Version 5.00", ""]
                groups = {}
                for o in mine:
                    groups.setdefault(o[1], []).append(o)
                for k, g in groups.items():
                    sb.append(f"[HKEY_LOCAL_MACHINE\\{name}\\{k}]")
                    for _, _, n, t, v in g:
                        nn = "@" if n is None else '"' + self.reg_esc(n) + '"'
                        vv = f"dword:{int(v) & 0xFFFFFFFF:08x}" if t == "dword" else '"' + self.reg_esc(v) + '"'
                        sb.append(f"{nn}={vv}")
                    sb.append("")
                f = os.path.join(work, f"tweaks_{hv}.reg")
                with open(f, "w", encoding="utf-16") as fh:
                    fh.write("\r\n".join(sb) + "\r\n")
                self.reg_load("HKLM\\" + name, os.path.join(mnt, rel))
                c = self.run(REG, "import " + Q(f), timeout=120, quiet=True)
                if c != 0:
                    self.log(f"   Cảnh báo: ghi registry {hv} lỗi (mã {c})", "warn")
        finally:
            self.reg_unload_all()
        self.log(f"   Tinh chỉnh registry: {len(ops)} giá trị")

    def add_gpedit(self, mnt):
        pk = os.path.join(mnt, r"Windows\servicing\Packages")
        try:
            mums = sorted(os.path.join(pk, n) for n in os.listdir(pk)
                          if n.lower().startswith("microsoft-windows-grouppolicy-client") and "-package~" in n.lower() and n.lower().endswith(".mum"))
        except OSError:
            mums = []
        if not mums:
            self.log("   Bỏ qua gpedit: bản này không có gói Group Policy.", "warn")
            return
        ok = sum(1 for m in mums if self.dism(f"/Image:{Q(mnt)} /Add-Package /PackagePath:{Q(m)}", quiet=True) == 0)
        self.log(f"   Group Policy (gpedit.msc): thêm {ok}/{len(mums)} gói" + (" (bản Pro trở lên đã có sẵn)" if ok == 0 else ""))

    def add_language(self, mnt):
        lp, fods = find_lang_packages(self.j.get("lang_dir"))
        if not lp:
            self.log("   Bỏ qua tiếng Việt: không thấy gói ngôn ngữ.", "warn")
            return
        self.log("   Thêm gói tiếng Việt: " + os.path.basename(lp))
        c = self.dism(f"/Image:{Q(mnt)} /Add-Package /PackagePath:{Q(lp)}")
        if c not in (0, 3010):
            self.log(f"   Cảnh báo: thêm gói tiếng Việt lỗi (mã {c}) — gói có thể không đúng bản Windows của ISO.", "warn")
            return
        for f in fods:
            c = self.dism(f"/Image:{Q(mnt)} /Add-Package /PackagePath:{Q(f)}", quiet=True)
            if c not in (0, 3010):
                self.log(f"   Cảnh báo: không thêm được {os.path.basename(f)} (mã {c})", "warn")
        self.log(f"   Gói tính năng tiếng Việt: {len(fods)}")
        if self.j.get("lang_default"):
            c = self.dism(f"/Image:{Q(mnt)} /Set-UILang:vi-VN /Set-UILangFallback:en-US /Set-SysLocale:vi-VN /Set-UserLocale:vi-VN")
            self.log("   Đặt tiếng Việt làm ngôn ngữ mặc định" if c == 0 else f"   Cảnh báo: đặt tiếng Việt mặc định lỗi (mã {c})", "" if c == 0 else "warn")

    def install_fonts(self, mnt, files):
        dst_dir = os.path.join(mnt, r"Windows\Fonts")
        sb = ["Windows Registry Editor Version 5.00", "", r"[HKEY_LOCAL_MACHINE\W11B_FONT\Microsoft\Windows NT\CurrentVersion\Fonts]"]
        used, added, skipped = set(), 0, 0
        for f in files:
            self.check_cancel()
            fn = os.path.basename(f)
            dst = os.path.join(dst_dir, fn)
            if os.path.exists(dst):
                skipped += 1
                continue
            shutil.copyfile(f, dst)
            suffix = " (OpenType)" if fn.lower().endswith(".otf") else " (TrueType)"
            name = font_full_name(f) or os.path.splitext(fn)[0]
            key = name + suffix
            if key.lower() in used:
                key = f"{name} {os.path.splitext(fn)[0]}{suffix}"
            used.add(key.lower())
            sb.append(f'"{self.reg_esc(key)}"="{self.reg_esc(fn)}"')
            added += 1
        if added:
            rf = os.path.join(os.path.dirname(mnt), "fonts.reg")
            with open(rf, "w", encoding="utf-16") as fh:
                fh.write("\r\n".join(sb) + "\r\n")
            try:
                self.reg_load(r"HKLM\W11B_FONT", os.path.join(mnt, r"Windows\System32\config\SOFTWARE"))
                c = self.run(REG, "import " + Q(rf), timeout=120, quiet=True)
                if c != 0:
                    self.log(f"   Cảnh báo: đăng ký font vào registry lỗi (mã {c})", "warn")
            finally:
                self.reg_unload_all()
        self.log(f"   Font chữ: thêm {added}" + (f", bỏ qua {skipped} font trùng tên file với font có sẵn của Windows" if skipped else ""))

    def make_shortcuts(self, mnt, folder_name, lst):
        lines = ["$ErrorActionPreference='Stop'; $sh=New-Object -ComObject WScript.Shell"]
        q = lambda s: "'" + str(s).replace("'", "''") + "'"      # noqa: E731
        desk = os.path.join(mnt, r"Users\Public\Desktop")
        menu = os.path.join(mnt, r"ProgramData\Microsoft\Windows\Start Menu\Programs", folder_name)
        start = os.path.join(mnt, r"ProgramData\Microsoft\Windows\Start Menu\Programs\StartUp")
        for x in lst:
            target = f"C:\\{folder_name}\\{x['rel']}"
            dirs = ([desk, menu] if x.get("desktop", True) else []) + ([start] if x.get("startup") else [])
            for d in dirs:
                lines.append(f"New-Item -ItemType Directory -Force -Path {q(d)} | Out-Null; $l=$sh.CreateShortcut({q(os.path.join(d, x['name'] + '.lnk'))}); "
                             f"$l.TargetPath={q(target)}; $l.WorkingDirectory={q(os.path.dirname(target))}; $l.IconLocation={q(target + ',0')}; $l.Save()")
        cap = []
        c = self.ps("\n".join(lines), cap=cap, timeout=120)
        if c != 0:
            self.log("   Không tạo được shortcut: " + " ".join(cap)[-200:], "warn")
            return
        self.log("   Shortcut: " + ", ".join(x["name"] for x in lst if x.get("desktop", True)) +
                 ("  ·  chạy cùng Win: " + ", ".join(x["name"] for x in lst if x.get("startup")) if any(x.get("startup") for x in lst) else ""))

    # ---------- tạo ISO ----------
    def make_iso(self, d, out, label):
        label = clean_label(label)
        etfs, efi = os.path.join(d, r"boot\etfsboot.com"), os.path.join(d, r"efi\microsoft\boot\efisys.bin")
        if not os.path.isfile(efi) and not os.path.isfile(etfs):
            raise RuntimeError("Không thấy file boot (etfsboot.com / efisys.bin) trong ISO.")
        osc = find_oscdimg([self.j.get("oscdimg")])
        if osc:
            self.log("Dùng oscdimg: " + osc)
            if os.path.isfile(etfs) and os.path.isfile(efi):
                bd = f"2#p0,e,b{Q(etfs)}#pEF,e,b{Q(efi)}"
            elif os.path.isfile(efi):
                bd = f"1#pEF,e,b{Q(efi)}"
            else:
                bd = f"1#p0,e,b{Q(etfs)}"
            c = self.run(osc, f"-m -o -u2 -udfver102 -l{label} -bootdata:{bd} {Q(d)} {Q(out)}", lambda p: self.sub(p / 100))
            if c != 0 or not os.path.isfile(out):
                raise RuntimeError(f"oscdimg lỗi (mã {c}).")
            return
        self.log("Không có oscdimg (Windows ADK) → dùng IMAPI2 có sẵn của Windows.")
        env = dict(os.environ, W11B_LABEL=label, W11B_ETFS=etfs, W11B_EFI=efi, W11B_DIR=d, W11B_OUT=out)
        cap = []
        enc = base64.b64encode(IMAPI_PS.encode("utf-16-le")).decode()
        c = self.run(POWERSHELL, f"-NoProfile -ExecutionPolicy Bypass -EncodedCommand {enc}", lambda p: self.sub(p / 100), cap=cap, quiet=False, env=env)
        if c != 0 or not os.path.isfile(out) or os.path.getsize(out) < 1 << 20:
            try:
                os.remove(out)
            except OSError:
                pass
            raise RuntimeError("Tạo ISO bằng IMAPI2 thất bại: " + " ".join(x.strip() for x in cap if x.strip())[-400:] +
                               "\nCách xử lý: cài Windows ADK (chỉ cần Deployment Tools) rồi build lại, hoặc dùng Rufus ghi thẳng thư mục ISO tạm ra USB.")

    # ---------- chính ----------
    def prepare(self):
        """Kiểm tra + gom lệnh lần đăng nhập đầu như StartBuild. Trả lỗi (chuỗi) hoặc None."""
        j = self.j
        j.setdefault("rst", {})
        for k in ("wifi", "other", "folder", "script", "updates", "fonts", "lang_dir", "edition"):
            j[k] = (j.get(k) or "").strip()
        j["scripts"] = [x.strip() for x in ([j["script"]] + list(j.get("scripts") or [])) if x and x.strip()]
        j["shortcuts"] = j.get("shortcuts") or []
        tw = [k for k in (j.get("tweaks") or []) if k in TWEAKS]
        j["netfx3"], j["gpedit"] = "netfx35" in tw, "gpedit" in tw
        j["features"] = [TWEAKS[k][1] for k in tw if TWEAKS[k][1]]
        j["regops"] = [o for k in tw for o in TWEAKS[k][0]]
        if "ctxtools" in tw:
            j["regops"] += [o for k in (j.get("ctx") or []) for o in CTX.get(k, [])]
        j["appx_pre"] = [p for k in (j.get("appx") or []) for p in APPX.get(k, [])]
        if not os.path.isfile(j.get("iso") or ""):
            return "Hãy chọn file ISO Windows gốc."
        cmds = [(TWEAKS[k][2], "W11B " + k) for k in tw if TWEAKS[k][2]]
        if j["lang_dir"] and not find_lang_packages(j["lang_dir"])[0]:
            return "Thư mục gói tiếng Việt không có gói ngôn ngữ vi-vn."
        for scr in j["scripts"]:
            tgt = "C:\\Windows\\Setup\\Scripts\\W11B\\" + os.path.basename(scr)
            ext = os.path.splitext(scr)[1].lower()
            cmds.append((f'powershell -NoProfile -ExecutionPolicy Bypass -File "{tgt}"' if ext == ".ps1" else
                         f'"{tgt}"' if ext == ".exe" else f'cmd /c ""{tgt}""', "W11B First logon script"))
        ua = j.get("ua")
        j["wifixml"] = None
        if ua is not None:
            ua = {**UA_DEF, **ua}
            j["ua"] = ua
            if ua["wifi_ssid"]:
                cmds.insert(0, (wifi_cmd(ua), "W11B Wi-Fi"))
                j["wifixml"] = wifi_xml(ua)
            e = ua_validate(ua)
            if e:
                return "autounattend.xml: " + e
            ua["image_lang"] = "vi-VN" if j["lang_dir"] and j.get("lang_default") else ""
        j["cmds"] = cmds
        for k in ("other", "updates", "fonts", "wifi", "folder"):
            if j[k] and not os.path.exists(j[k]):
                return f"Không tìm thấy: {j[k]}"
        for scr in j["scripts"]:
            if not os.path.isfile(scr):
                return "Không tìm thấy script: " + scr
        for k, v in list(j["rst"].items()):
            if not v:
                j["rst"].pop(k)
            elif not os.path.exists(v):
                return "Không tìm thấy: " + v
        out = (j.get("out") or "").strip()
        if not out:
            return "Hãy chọn nơi lưu ISO xuất."
        if not out.lower().endswith(".iso"):
            out += ".iso"
        j["out"], j["iso"] = os.path.abspath(out), os.path.abspath(j["iso"])
        if j["out"].lower() == j["iso"].lower():
            return "File xuất phải khác file ISO gốc."
        od = os.path.dirname(j["out"])
        os.makedirs(od, exist_ok=True)
        j["work"] = os.path.join(od, "W11B_Temp")
        return None

    @property
    def touch_install(self):
        j = self.j
        return bool(j["rst"] or j["wifi"] or j["other"] or j["folder"] or j["scripts"] or j["updates"] or j["fonts"] or j["wifixml"] or
                    j["netfx3"] or j["gpedit"] or j["lang_dir"] or j["regops"] or j["features"] or j["appx_pre"])

    def build(self):
        """Chạy toàn bộ (gọi prepare() trước). Trả {"ok", "out", "secs", "text"}."""
        j = self.j
        t0 = time.time()
        work = j["work"]
        iso_dir, drv, mnt = os.path.join(work, "ISO"), os.path.join(work, "Drivers"), os.path.join(work, "Mount")
        rst_root, wifi_root, other_root = os.path.join(drv, "RST"), os.path.join(drv, "WiFi"), os.path.join(drv, "Other")
        iso_m = wim_m = ok = keep = False
        label = ""
        folder_name = (os.path.basename(j["folder"].rstrip("\\/")) or "Tools") if j["folder"] else ""
        font_files = []
        self.step_no = -1
        self.step_total = 5 + (1 if j["rst"] else 0) + (1 if j.get("optimize") else 0)
        try:
            self.log("ISO gốc : " + j["iso"])
            self.log("ISO xuất: " + j["out"])
            if j["folder"]:
                self.log(f"Thư mục chép vào C:\\{folder_name}  ←  {j['folder']}")
            self.log("Thư mục tạm: " + work)

            self.step("Dọn dẹp")
            self.dism("/Cleanup-Mountpoints", quiet=True)
            if os.path.isdir(work):
                if os.path.isdir(mnt) and os.listdir(mnt):
                    self.dism(f"/Unmount-Image /MountDir:{Q(mnt)} /Discard", quiet=True)
                self.force_delete(work)
            os.makedirs(iso_dir, exist_ok=True)
            os.makedirs(mnt, exist_ok=True)

            self.step("Chuẩn bị driver và font")
            for i, k in enumerate(RST_KEYS):
                if j["rst"].get(k):
                    self.log(f"RST {RST_NAMES[k]}: {j['rst'][k]}")
                    self.log(f"   → {self.prepare_driver(j['rst'][k], os.path.join(rst_root, k), True)} file .inf", "ok")
                    self.sub((i + 1) / 5)
            if j["wifi"]:
                self.log("Wi-Fi: " + j["wifi"])
                self.log(f"   → {self.prepare_driver(j['wifi'], wifi_root, False)} file .inf", "ok")
            if j["other"]:
                self.log("Driver khác: " + j["other"])
                self.log(f"   → {self.prepare_driver(j['other'], other_root, False)} file .inf", "ok")
            if j["fonts"]:
                self.log("Font chữ: " + j["fonts"])
                font_files = self.prepare_fonts(j["fonts"], os.path.join(work, "Fonts"))
                self.log(f"   → {len(font_files)} file font", "ok")

            self.step("Chép file từ ISO")
            dl, label = self.mount_iso(j["iso"])
            iso_m = True
            self.copy_tree(dl + ":\\", iso_dir, True)
            self.dismount_iso(j["iso"])
            iso_m = False

            sources = os.path.join(iso_dir, "sources")
            src, esd = self.find_install_image(sources)
            allw = self.wim_info(src)
            keep_ed = j["edition"]
            sel = [w for w in allw if keep_ed and w["name"].lower() == keep_ed.lower()] or allw
            if keep_ed and len(sel) == len(allw) and len(allw) > 1:
                self.log(f"Không thấy phiên bản \"{keep_ed}\" trong ISO → giữ tất cả {len(allw)} phiên bản.", "warn")
            need_export = esd or len(sel) < len(allw)
            self.step_total = 5 + (1 if j["rst"] else 0) + (1 if j.get("optimize") and self.touch_install else 0) + (1 if need_export else 0)
            iso_lang = self.wim_lang(src, sel[0]["index"])
            self.log(f"ISO có {len(allw)} phiên bản ({os.path.basename(src)}), giữ: " + ", ".join(w["name"] for w in sel) +
                     (f", ngôn ngữ {iso_lang}" if iso_lang else ""), "ok")
            wim = os.path.join(sources, "install.wim")

            if need_export:
                self.step("Chuyển install.esd → install.wim" if esd else "Giữ lại các phiên bản đã chọn")
                nw = os.path.join(work, "install_new.wim")
                for k, w in enumerate(sel):
                    self.log(f"Xuất: {w['index']} - {w['name']}")
                    self.chk(self.dism(f"/Export-Image /SourceImageFile:{Q(src)} /SourceIndex:{w['index']} /DestinationImageFile:{Q(nw)} "
                                       "/Compress:max /CheckIntegrity", lambda p, k=k: self.sub((k + p / 100) / len(sel))), "Export-Image")
                os.remove(src)
                shutil.move(nw, wim)

            # autounattend (sau khi biết ngôn ngữ + tên phiên bản thật trong ISO)
            ua = j.get("ua")
            names = [w["name"] for w in sel]
            if ua is not None:
                ua["iso_lang"] = iso_lang
                ed = pick_edition(names, ua.get("edition") if ua.get("edition") in names else (keep_ed if keep_ed in names else ""))
                if ed != ua.get("edition"):
                    self.log("autounattend: phiên bản cài = " + ed, "dim")
                ua["edition"] = ed
                if not edition_key(ed):
                    self.log(f'Cảnh báo: không có key cài đặt chung cho "{ed}" — Windows có thể vẫn hỏi key.', "warn")
                xml = unattend(ua, j["cmds"])
                desc = ua_summary(ua) + (f" · {len(j['cmds'])} lệnh lần đầu đăng nhập" if j["cmds"] else "")
            elif j["cmds"]:
                xml, desc = unattend(None, j["cmds"]), f"chỉ gồm {len(j['cmds'])} lệnh chạy lần đầu đăng nhập"
            else:
                xml = desc = None

            if j["rst"]:
                self.step("Thêm RST vào boot.wim (màn hình cài Win)")
                boot = os.path.join(sources, "boot.wim")
                bi = self.wim_info(boot)
                for k, w in enumerate(bi):
                    cnt = len(bi)
                    self.log(f"boot.wim: {w['index']} - {w['name']}")
                    wim_m = True
                    self.chk(self.dism(f"/Mount-Image /ImageFile:{Q(boot)} /Index:{w['index']} /MountDir:{Q(mnt)}",
                                       lambda p, k=k: self.sub((k + p / 100 * 0.4) / cnt)), "Mount-Image")
                    self.add_drivers(mnt, rst_root)
                    self.chk(self.dism(f"/Unmount-Image /MountDir:{Q(mnt)} /Commit", lambda p, k=k: self.sub((k + 0.5 + p / 100 * 0.5) / cnt)), "Unmount-Image")
                    wim_m = False
            else:
                self.log("Không có driver RST → bỏ qua boot.wim.")

            touch = self.touch_install
            sxs = os.path.join(sources, "sxs")
            self.step("Tùy biến install.wim (driver, cập nhật, app, tinh chỉnh...)" if touch else "install.wim: không có gì để thêm")
            ii = self.wim_info(wim)
            for k, w in enumerate(ii if touch else []):
                cnt = len(ii)
                self.log(f"install.wim: {w['index']} - {w['name']}")
                wim_m = True
                self.chk(self.dism(f"/Mount-Image /ImageFile:{Q(wim)} /Index:{w['index']} /MountDir:{Q(mnt)}",
                                   lambda p, k=k: self.sub((k + p / 100 * 0.2) / cnt)), "Mount-Image")
                if j["lang_dir"]:
                    self.add_language(mnt)
                if j["netfx3"]:
                    if os.path.isdir(sxs):
                        self.log("   Bật .NET Framework 3.5 (offline từ sources\\sxs)")
                        c = self.dism(f"/Image:{Q(mnt)} /Enable-Feature /FeatureName:NetFx3 /All /LimitAccess /Source:{Q(sxs)}")
                        if c not in (0, 3010):
                            self.log(f"   Cảnh báo: bật .NET 3.5 lỗi (mã {c}).", "warn")
                    else:
                        self.log("   Bỏ qua .NET 3.5: ISO không có sources\\sxs.", "warn")
                for feat in j["features"]:
                    self.log("   Bật tính năng " + feat)
                    c = self.dism(f"/Image:{Q(mnt)} /Enable-Feature /FeatureName:{feat} /All")
                    if c not in (0, 3010):
                        self.log(f"   Cảnh báo: không bật được {feat} (mã {c}) — bản Windows này có thể không hỗ trợ.", "warn")
                if j["gpedit"]:
                    self.add_gpedit(mnt)
                if j["updates"]:
                    self.log("   Tích hợp bản cập nhật (có thể mất 10–30 phút mỗi phiên bản)...")
                    c = self.dism(f"/Image:{Q(mnt)} /Add-Package /PackagePath:{Q(j['updates'])}", lambda p, k=k: self.sub((k + 0.2 + p / 100 * 0.25) / cnt))
                    if c not in (0, 3010):
                        self.log(f"   Cảnh báo: thêm bản cập nhật lỗi (mã {c}) — kiểm tra bản cập nhật có đúng phiên bản/kiến trúc Windows.", "warn")
                if j["rst"]:
                    self.add_drivers(mnt, rst_root)
                if j["wifi"]:
                    self.add_drivers(mnt, wifi_root)
                if j["other"]:
                    self.add_drivers(mnt, other_root)
                if j["appx_pre"]:
                    self.remove_appx(mnt, j["appx_pre"])
                if j["folder"]:
                    self.log(f"   Chép thư mục kèm → C:\\{folder_name}")
                    self.copy_tree(j["folder"], os.path.join(mnt, folder_name), False)
                    sc = [x for x in j["shortcuts"] if os.path.isfile(os.path.join(j["folder"], x["rel"]))]
                    if sc:
                        self.make_shortcuts(mnt, folder_name, sc)
                sd = os.path.join(mnt, r"Windows\Setup\Scripts\W11B")
                for scr in j["scripts"]:
                    os.makedirs(sd, exist_ok=True)
                    shutil.copyfile(scr, os.path.join(sd, os.path.basename(scr)))
                    self.log("   Chép script lần đầu đăng nhập: " + os.path.basename(scr))
                if j["wifixml"]:
                    os.makedirs(sd, exist_ok=True)
                    with open(os.path.join(sd, "wifi.xml"), "w", encoding="utf-8", newline="") as fh:
                        fh.write(j["wifixml"])
                    self.log("   Thêm cấu hình Wi-Fi tự kết nối")
                if j["regops"]:
                    self.apply_tweaks(mnt, j["regops"])
                if font_files:
                    self.install_fonts(mnt, font_files)
                self.sub((k + 0.5) / cnt)
                self.chk(self.dism(f"/Unmount-Image /MountDir:{Q(mnt)} /Commit", lambda p, k=k: self.sub((k + 0.5 + p / 100 * 0.5) / cnt)), "Unmount-Image")
                wim_m = False

            if j.get("optimize") and touch:
                self.step("Tối ưu dung lượng install.wim")
                ow = os.path.join(work, "install_opt.wim")
                for k, w in enumerate(ii):
                    self.chk(self.dism(f"/Export-Image /SourceImageFile:{Q(wim)} /SourceIndex:{w['index']} /DestinationImageFile:{Q(ow)} /Compress:max",
                                       lambda p, k=k: self.sub((k + p / 100) / len(ii))), "Export-Image")
                before = os.path.getsize(wim)
                os.remove(wim)
                shutil.move(ow, wim)
                self.log(f"install.wim: {before / 2**30:.2f} GB → {os.path.getsize(wim) / 2**30:.2f} GB")

            if xml:
                with open(os.path.join(iso_dir, "autounattend.xml"), "w", encoding="utf-8", newline="") as fh:
                    fh.write(xml)
                self.log(f"Đã thêm autounattend.xml vào gốc ISO ({desc})", "ok")

            self.step("Tạo file ISO")
            keep = True                     # tạo ISO lỗi thì giữ thư mục tạm để ghi USB bằng Rufus
            if os.path.exists(j["out"]):
                os.remove(j["out"])
            self.make_iso(iso_dir, j["out"], label)
            keep = False
            ok = True
            self.sub(1)
        except Cancelled:
            self.log("Đã hủy.", "warn")
        except Exception as e:              # noqa: BLE001
            self.log("LỖI: " + str(e), "err")
            keep = True
        finally:
            if self.hives:
                self.reg_unload_all()
            if wim_m:
                self.log("Gỡ mount (bỏ thay đổi)...")
                self.dism(f"/Unmount-Image /MountDir:{Q(mnt)} /Discard", quiet=True, ignore_cancel=True)
                self.dism("/Cleanup-Mountpoints", quiet=True, ignore_cancel=True)
            if iso_m:
                self.dismount_iso(j["iso"])
            if j.get("cleanup", True) and (ok or not keep):
                self.log("Xóa thư mục tạm...")
                self.force_delete(work)
            elif not ok and keep:
                self.log("Giữ lại thư mục tạm: " + work + ("  (thư mục ISO\\ đã có driver — có thể ghi USB bằng Rufus)" if os.path.isdir(iso_dir) else ""), "warn")
        secs = int(time.time() - t0)
        took = f"{secs // 60}:{secs % 60:02d}"
        if ok:
            size = os.path.getsize(j["out"]) / 1e9
            self.log(f"HOÀN TẤT ({took}): {j['out']}", "ok")
            return {"ok": True, "out": j["out"], "secs": secs, "size": size, "text": f"✔ Đã tạo xong {os.path.basename(j['out'])} ({size:.2f} GB) sau {took}"}
        return {"ok": False, "out": j["out"], "secs": secs, "cancel": self.cancel.is_set(),
                "text": "Đã hủy build." if self.cancel.is_set() else "Build lỗi — xem nhật ký bên dưới."}
