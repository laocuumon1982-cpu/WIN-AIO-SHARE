# -*- coding: utf-8 -*-
"""Win AIO by Duy Anh - bộ tiện ích cài Win / phần mềm / thiết lập Windows.

Giao diện web trong cửa sổ app (pywebview / Edge WebView2), cùng phong cách PikPak Auto Save.
  - Mở tool không cần mật khẩu. Mật khẩu Admin (mặc định: admin) mở chế độ chỉnh sửa:
    sửa tên nút, đổi nguồn (link / file / winget / lệnh), thêm - xóa - xếp nút và nhóm.
  - Danh sách phần mềm + lịch sử: Data/winaio.db (SQLite). Cài đặt nhỏ: Data/config.json (sửa tay được).

Chạy:  python win_aio.py            -> cửa sổ app (pip install pywebview requests)
       python win_aio.py --serve    -> mở bằng trình duyệt (để thử)
"""
import platform
import base64
import ctypes
import datetime as dt
import hashlib
import json
import math
import os
import re
import unicodedata
import secrets
import shlex
import shutil
import sqlite3
import tempfile
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse

import mgr
import extra
import apple
import officex
import dl
import fileown
import linkcheck
import report
import sysinfo_ps
import hwid
import w11b
import curtain

APP_TITLE = "WIN AIO"
APP_VERSION = "v7.20"
REPO = "laocuumon1982-cpu/WIN-AIO-SHARE"                       # nơi phát hành bản mới (nút Cập nhật)
EXE_NAME = "Win AIO by Duy Anh.exe"
IS_WIN = os.name == "nt"
FAKE = os.environ.get("WINAIO_FAKE") == "1"          # chỉ để thử giao diện trên máy không phải Windows

if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).resolve().parent         # thư mục chứa file exe (chạy được từ USB)
else:
    BASE = Path(__file__).resolve().parent
RES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
DATA = BASE / "Data"
DB_FILE = DATA / "winaio.db"
CONFIG_FILE = DATA / "config.json"
OLD_JSON = DATA / "apps.json"                            # file JSON cũ / bản xuất -> tự nhập 1 lần
BACKUP_DIR = DATA / "Backup"
CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0

DEFAULT_CONFIG = {
    "download_dir": "Data\\Downloads",
    "keep_installer": True,
    "theme": "light",
    "skin": "default",          # giao diện: chỉ còn Mặc định · Sáng (v4.8)
    "admin_salt": "",
    "admin_hash": "",
    "window": {},
    "shop_name": "Hoàng Phát 360",   # v7.18: tên cửa hàng in trên báo cáo bàn giao
    "prefetch": True,                # v7.18: tải trước app kế tiếp trong lúc đang cài
}

GH_CIT = r"github:Cuongyd196/cit-voice-studio|win-x86_64\.exe$"
GH_SUBTR = r"github:rockbenben/subtitle-translator|x64_portable\.exe$"
GH_YTDL = r"github:duckmartians/YouTube_Downloader|windows\.zip$"
ARTCRAFT = ("ARTCRAFT OFFICE PORTABLE", [
    ("📝", "WordCraft (thay Word)", r"github:storytold/wordcraft|windows-x64-portable\.zip$", "", "ArtCraft - soạn thảo văn bản, bản portable"),
    ("📊", "GridCraft (thay Excel)", r"github:storytold/gridcraft|windows-x64-portable\.zip$", "", "ArtCraft - bảng tính, bản portable"),
    ("📽️", "DeckCraft (thay PowerPoint)", r"github:storytold/deckcraft|windows-x64-portable\.zip$", "", "ArtCraft - trình chiếu, bản portable"),
])
ONLYOFFICE = ("📝", "OnlyOffice", "winget:ONLYOFFICE.DesktopEditors", "", "Bộ văn phòng miễn phí, mở tốt file Word / Excel / PowerPoint")
WHATSAPP = ("🟢", "WhatsApp", "winget:9NKSQGP7F2NH", "", "Cài từ Microsoft Store")
# Tiện ích cài Win dạo (Hải Đỗ): file mới nhất trong bản phát hành "caiwindao" (tool đó tự đọc version.txt cùng chỗ)
CAIWINDAO = ("🧰", "Tiện ích cài Win dạo", r"github:minhhaibuitt/Caiwindao@caiwindao|^Tien\.ich\.cai\.Win\.dao\.v[\d.]+\.exe$", "autopw=haido",
             "Tool cài Win dạo của Hải Đỗ - luôn tải bản mới nhất, mở xong tự nhập mật khẩu")
# Tiện ích văn phòng (Hải Đỗ): file mới nhất trong bản phát hành "vanphong" (tool đó tự đọc version.txt cùng chỗ)
VANPHONG_OLD = r"github:minhhaibuitt/Caiwindao@vanphong|^Tien\.ich\.van\.phong\.v[\d.]+\.exe$"
# bản TEST: Tiện ích văn phòng AIO (bản phát hành "tienichvanphong", tool đó tự đọc version.txt cùng chỗ)
VANPHONG = ("🧾", "Tiện ích văn phòng", r"github:minhhaibuitt/Caiwindao@tienichvanphong|^Tien\.ich\.van\.phong\.AIO\.v[\d.]+\.exe$", "",
            "Tiện ích văn phòng AIO của Hải Đỗ (cài Office, font, add-in Word/Excel...) - luôn tải bản mới nhất")
# Nhóm gỡ phần mềm cứng đầu (v3.2). codeberg: giống github: (Forgejo có API phát hành giống GitHub)
HIBIT = ("🧹", "HiBit Uninstaller", "winget:HiBitSoftware.HiBitUninstaller", "", "")
MACRO_CLEANER_OLD = "codeberg:yansuogaming/docm-remove"
MACRO_CLEANER = ("🧾", "Office Macro Cleaner", "https://codeberg.org/yansuogaming/docm-remove/raw/branch/main/OfficeMacroCleaner_v2.1_Portable.rar", "pass=123",
                 "Dọn macro độc trong file Office (Yansuo, bản Portable mới nhất từ Codeberg) - tự giải nén rồi mở")
TOTAL_CLEANER = ("🧼", "Total Cleaner", "https://drive.usercontent.google.com/download?id=1zzY8_uw3DLb2UWc_6YOAPm9Xnw54hwFx&export=download&authuser=0", "pass=123", "Total Cleaner (Google Drive) - tự giải nén (mật khẩu 123) rồi mở")
UNINSTALLER = ("UNINSTALLER TOOL", [
    HIBIT,
    ("🅰️", "Avast Clear", "https://files.avast.com/iavs9x/avastclear.exe", "", "Công cụ gỡ Avast chính hãng (trang chủ Avast)"),
    ("🧹", "360 Security Remove", r"github:ThanhNguyenVN93/360-Security-Uninstaller-Tool|\.(exe|zip)$", "",
     "Gỡ 360 Security (ThanhNguyenVN93, bản mới nhất từ GitHub)"),
    TOTAL_CLEANER,
    MACRO_CLEANER,
])
TOOLS_3U = ("📱", "3uTools (64-bit)", r"page:https://www.3u.com/|https?://dl\.3u\.com/[^\"'\s<>]*3uTools_v[\d.]+_Setup_x64\.exe", "",
            "Quản lý iPhone / iPad, flash iOS - luôn lấy bản 64-bit mới nhất trên trang chủ 3u.com")
# Transub-Player bản Việt hóa của Duy Anh: lấy bản PORTABLE (.zip) trong bản phát hành mới nhất của repo fork (v4.4)
TRANSUB_OLD = r"github:laocuumon1982-cpu/Transub-Player|win-x64-setup\.exe$"
TRANSUB_LATEST = r"github:laocuumon1982-cpu/Transub-Player|win-x64\.zip$"
TRANSUB = ("🎬", "Transub-Player", r"github:laocuumon1982-cpu/Transub-Player@build-7|win-x64\.zip$", "",
           "Trình xem phim tự dịch phụ đề sang tiếng Việt (bản của Duy Anh) - bản portable")
# Nhóm đọc chữ thành giọng nói & phụ đề (v4.0)
LAZIBOOK = ("📚", "LaziBook", "winget:9N2X9BM8R5P9", "", "Đọc truyện, nghe sách nói giọng Việt (EPUB, PDF, Word, truyện tranh) - Microsoft Store")
VIENEU = ("🗣️", "VieNeu-TTS", r"github:pnnbao97/VieNeu-TTS|_x64-setup\.exe$", "", "Chuyển văn bản thành giọng nói tiếng Việt (bản mới nhất từ GitHub)")
TTS_SUB = ("TTS & SUB", [
    ("🎞️", "CIT Voice Studio", GH_CIT, "", ""),
    ("🎞️", "Subtitle Translator", GH_SUBTR, "", ""),
    LAZIBOOK,
    VIENEU,
])
# ---- bản TEST: phần mềm mới từ GitHub / trang chủ (ưu tiên bản portable x64)
PDFCRAFT = ("📕", "PdfCraft", r"github:storytold/pdfcraft|windows-x64-portable\.zip$", "", "ArtCraft - đọc & sửa PDF, bản portable")
PHOTOCRAFT = ("🖌️", "PhotoCraft", r"github:storytold/photocraft|windows-x64-portable\.zip$", "", "Sửa ảnh (ArtCraft), bản portable")
PATCHY = ("🎨", "Patchy", r"github:SethRobinson/Patchy|^PatchyWindowsNoInstaller\.zip$", "", "Sửa ảnh, mở được file PSD của Photoshop - bản portable x64")
MANGAFORGE = ("📖", "MangaForge", r"github:PhamTienThang2510/MangaForge|^MangaForge-Setup-[\d.]+\.exe$", "",
              "Dịch truyện tranh sang tiếng Việt (xóa chữ, dịch, chèn chữ) - bản cài, lần đầu mở tự tải model AI")
MDM = ("⬇️", "Mister Download Manager", r"github:anefzaoui/misterdownloadmanager|-portable\.zip$", "", "Trình tải file / video / torrent - bản portable x64")
CONCAT = ("✂️", "Concat", r"github:jub0t/Concat|(x86_64|x64)[^/]*setup\.exe$", "", "Dựng video miễn phí (thay CapCut) - bản cài x64")
CAPCAP = ("🎙️", "CapCap", r"github:notepower2k1/CapCap|^CapCap[^/]*\.zip$", "", "Dịch, lồng tiếng, gắn phụ đề cho video ngắn - bản portable (.zip)")
VIFASTTTS = ("🗣️", "ViFastTts", r"page:https://tts.vifast.org/|(?:https?://tts\.vifast\.org)?/?downloads/v[\d.]+/vifasttts-desktop-windows-x64\.zip", "",
             "Đọc văn bản giọng Việt, chạy offline - bản portable x64 (trang tts.vifast.org)")
PYVIDEOTRANS = ("🎞️", "pyVideoTrans", "open:https://github.com/jianchang512/pyvideotrans/releases", "",
                "Dịch video + lồng tiếng + phụ đề - gói Windows ~2,7 GB (.7z), mở trang tải")
AVL_TOOLS = ("AVL", [
    ("🥾", "AVL Boot Master", r"page:https://avlbootmaster.badinh.academy/|https?://[^\"'\s<>]+/AVLBootMaster-[\d.]+-x64\.zip", "", "Quản lý menu boot (badinh.academy) - portable x64"),
    ("⬇️", "AVL Download Master", r"page:https://avldownloadmaster.badinh.academy/|https?://[^\"'\s<>]+/AVLDownloadMaster-[\d.]+-win-x64\.zip", "", "Trình tải file (badinh.academy) - portable x64"),
    ("🧩", "AVL Driver Master", r"page:https://avldrivermaster.badinh.academy/|[^\"'\s<>]*/releases/[\d.]+/AVLDriverMaster_x64_\d+\.zip", "", "Cài / sao lưu driver (badinh.academy) - portable x64"),
    ("🔬", "AVL Hardware Master", r"page:https://avlhardwaremaster.badinh.academy/|https?://[^\"'\s<>]+/AVLHardwareMaster-[\d.]+-win-x64\.zip", "", "Xem thông tin phần cứng (badinh.academy) - portable x64"),
    ("🧹", "AVL Uninstaller Master", r"page:https://avluninstallermaster.badinh.academy/|[^\"'\s<>]*/downloads/AVLUninstallerMaster-[\d.]+-win-x64\.zip", "", "Gỡ phần mềm sạch (badinh.academy) - portable x64"),
])
GFX_GROUP = "ĐỒ HỌA - ẢNH"
TTS_GROUP = "EDIT VIDEO / SUB / TTS"          # v6.0 TEST: đổi tên từ "TTS & SUB"
SUBTR = ("🎞️", "Subtitle Translator", r"github:rockbenben/subtitle-translator|x64_portable\.exe$", "", "")
CIT = ("🎞️", "CIT Voice Studio", r"github:Cuongyd196/cit-voice-studio|win-x86_64\.exe$", "", "")
PHOTOSHOP = ("🅿️", "Adobe Photoshop", "", "pass=PITVNcommunity",
             "Admin bấm ✎ dán link Google Drive của bộ cài - tool tự tải, giải nén (mật khẩu PITVNcommunity) rồi mở")
STABILITY = ("🧠", "StabilityMatrix", r"github:LykosAI/StabilityMatrix|win-x64\.zip$", "", "Quản lý & chạy Stable Diffusion / ComfyUI / Forge - bản portable x64")
FACESWAP = ("🎭", "AI FaceSwap", "https://drive.google.com/file/d/1SyiVl3XzsMGmJXTQWozNaNa4OssJm4Yd/view", "", "Ghép mặt ảnh bằng AI (Google Drive của Duy Anh) - tự tải, giải nén rồi mở")
FACESWAP_V = ("🎬", "AI FaceSwap Video", "https://drive.google.com/file/d/1k9a0Le9eiJOYKPC5FsvJ1Vpb8cwaTfnS/view", "", "Ghép mặt video bằng AI (Google Drive của Duy Anh) - tự tải, giải nén rồi mở")
MANGA_DICH = ("📖", "Dịch Manga", MANGAFORGE[2], "", "MangaForge - dịch truyện tranh sang tiếng Việt (xóa chữ, dịch, chèn chữ), cần GPU - bản cài, lần đầu mở tự tải model AI")
DICHSUB = ("📚", "Dịch Book & Sub (Test)", r"github:laocuumon1982-cpu/DichSub@v4.0.1|^DichSub-Portable\.zip$", "", "Dịch sách & phụ đề của Duy Anh (bản thử v4.0.1) - bản portable, cần GPU")
MKVTOOLNIX = ("🎞️", "MKVToolNix", "https://drive.google.com/file/d/1PwAgCADiorTUsCvrY2hXYKGVO1VcyZW5/view", "", "Ghép / tách phụ đề, âm thanh trong file MKV (Google Drive của Duy Anh)")
HARDSUB = ("🔤", "HardSub OCR Local Translator", "https://drive.google.com/file/d/1e_NV4MqoELC_EOvnoA6uKXQEJQPrQSVV/view", "",
           "Đọc phụ đề cứng trong video (OCR) rồi dịch bằng AI chạy trên máy (Google Drive của Duy Anh) - cần GPU")
TESTPC_OLD = "https://drive.google.com/file/d/1kh5Zrgz54Nk6Rl4EeauJURbI8qLPiv_e/view"
TESTPC = ("🧪", "Tool test Laptop/PC", "https://drive.google.com/file/d/1z_rXNXwGz4ZtBF08-zrqtLd1AMesrSjZ/view", "pass=hp360",
          "Tool kiểm tra laptop / PC (Google Drive của Duy Anh)")
EASYDRV = ("🧩", "EasyDrv7", "https://drive.google.com/file/d/1-0t9wxHVqT9WMdP6T4nHrmvE6KRziy89/view", "pass=PITVNcommunity",
           "Bộ driver offline EasyDrv7 v7.22 (Win 10/11 64-bit, Google Drive) - tự tải, giải nén (mật khẩu PITVNcommunity) rồi mở")
CURTAIN = ("⬛", "Bật màn hình đen máy khách", r"github:laocuumon1982-cpu/MaintenanceCurtain|^MaintenanceCurtain\.exe$", "nowait",
           "Maintenance Curtain của Duy Anh - che màn hình máy khách khi hỗ trợ từ xa (UltraViewer / TeamViewer)")
MANGADL = ("📚", "Manga Downloader", "https://www.mediafire.com/file/o47h3doeb8sx5tb/KnightComic_v2.0.1.zip", "",
           "N7BF1-7XFK1-35609-1GMAD-EHBE8-FG9V3")
RUSTDESK = ("🦀", "RustDesk", r"github:rustdesk/rustdesk|^rustdesk-[\d.]+-x86_64\.exe$", "",
            "RustDesk mã nguồn mở - bản x86_64 chạy được luôn, không bắt buộc cài")
CITPDF_SRC = r"github:Cuongyd196/cit-pdf|Windows-x64-Portable\.exe$"
CAPCUT_SRC = "winget:ByteDance.CapCut"
QUETGIA = ("📱", "HP360 - Tool so sánh giá", r"github:laocuumon1982-cpu/Quet-Gia-iPhone|^QuetGiaIPhone_v[\d.]+\.zip$", "",
           "Quét Giá iPhone của Duy Anh - so giá iPhone với các shop khác (bản portable, luôn lấy bản mới nhất)")
LOCALSEND = ("📡", "LocalSend", r"github:localsend/localsend|^LocalSend-[\d.]+-windows-x86-64\.zip$", "",
             "Gửi file, ảnh, video giữa máy tính và điện thoại trong cùng mạng Wi-Fi / LAN, không cần Internet, không cần cáp (bản portable)")
ARTCRAFT_L = ("🚀", "Artcraft Launcher", r"github:storytold/craft-launcher|windows-x64-portable\.zip$", "",
            "Cài, cập nhật và mở mọi app ArtCraft (WordCraft, GridCraft, DeckCraft, PdfCraft, PhotoCraft...) ở một chỗ - getartcraft.com (bản portable)")
CRD = ("🖥️", "Google Chrome Remote Desktop", "winget:Google.ChromeRemoteDesktopHost", "",
       "Điều khiển máy từ xa bằng tài khoản Google, miễn phí. Cài xong vào remotedesktop.google.com/access để đặt tên máy + mã PIN")
MCHAT = ("💬", "MChat", "winget:9NZ5W8JK40H1", "", "Zalo, Messenger, WhatsApp, Telegram\ntrong một app")
PS_GROUP = "POWERSHELL"
PS_BTNS = [("🔷", f"Lệnh PowerShell {i}", "ps:", "", "Bật Admin, bấm ✎ để đổi tên và nhập lệnh PowerShell") for i in range(1, 5)]
POTPLAYER = ("▶️", "PotPlayer", "winget:Daum.PotPlayer", "", "Trình xem phim PotPlayer chính chủ (winget tự cài bản 64-bit)")
IDM_DRIVE = ("⬇️", "Internet Download Manager", "https://drive.google.com/file/d/1HHXdoAPBMA6HdCqVFxvyqbsPpk5hiWLa/view", "",
             "Trình tải file IDM (Google Drive của Duy Anh) - tự tải về rồi mở")
NSFW_ZIP = "NSFWImageStudio-v5.1-CAI-MOI.zip"
NSFW = ("🖼️", "NSFW Image Studio", "embed:" + NSFW_ZIP, "", "Tool tạo ảnh AI chạy GPU của Duy Anh - file cài nhúng sẵn trong tool, cần ~35 GB ổ trống")
PICVIEW = ("🖼️", "PicView", "winget:Ruben2776.PicView", "", "Cài vào ổ C và tự đặt làm trình xem ảnh mặc định")
FONT_PACK = "https://github.com/minhhaibuitt/Caiwindao/releases/download/Tonghop/fontchu.zip"     # bộ font đầy đủ (VNI, TCVN3, SVN...)

# Link cũ đã chết -> nguồn mới (tự sửa trong dữ liệu đã lưu và lúc cài)
DEAD_LINKS = [
    (re.compile(r"^https?://[^/]*(res-download-pc|chat\.zalo\.me|zadn\.vn|zdn\.vn)[^ ]*/ZaloSetup[^/]*\.exe$", re.I), "winget:VNGCorp.Zalo"),
]


# Nguồn mặc định của bản cũ -> winget / GitHub mới nhất (chỉ đổi nút còn đúng link cũ, nút bạn đã sửa thì giữ nguyên)
OLD_DEFAULT_SRC = {
    "https://github.com/duckmartians/YouTube_Downloader/releases/download/v4.0.0/YouTube_Downloader_v4.0.0_windows.zip": GH_YTDL,
    "https://github.com/Cuongyd196/cit-voice-studio/releases/download/1.0.6/CIT-Voice-Studio-v1.0.6-win-x86_64.exe": GH_CIT,
    "https://github.com/rockbenben/subtitle-translator/releases/download/v3.2.1/SubtitleTranslator_3.2.1_x64_portable.exe": GH_SUBTR,
    "https://www.unikey.org/assets/release/unikey46RC2-230919-win64.zip": "winget:UniKey.UniKey",
    "https://github.com/lamquangminh/EVKey/releases": "winget:lamquangminh.EVKey",
    "https://www.rarlab.com/rar/winrar-x64-701.exe": "winget:RARLab.WinRAR",
    "https://download.mozilla.org/?product=firefox-latest&os=win64&lang=vi": "winget:Mozilla.Firefox.vi",
    "https://discord.com/api/download?platform=win": "winget:Discord.Discord",
    "https://zoom.us/client/latest/ZoomInstaller.exe": "winget:Zoom.Zoom",
    "https://download.viber.com/desktop/windows/ViberSetup.exe": "winget:Rakuten.Viber",
    "https://www.ultraviewer.net/vi/UltraViewer_setup_6.6_vi.exe": "winget:DucFabulous.UltraViewer",
    "https://download.teamviewer.com/download/TeamViewer_Setup.exe": "winget:TeamViewer.TeamViewer",
    "https://dl.google.com/drive-file-stream/GoogleDriveSetup.exe": "winget:Google.GoogleDrive",
    "https://aka.ms/vs/17/release/vc_redist.x64.exe": "winget:Microsoft.VCRedist.2015+.x64",
    "https://aka.ms/vs/17/release/vc_redist.x86.exe": "winget:Microsoft.VCRedist.2015+.x86",
    "https://download.microsoft.com/download/f/3/a/f3a6af84-da23-40a5-8d1c-49cc10c8e76f/NDP48-x86-x64-AllOS-ENU.exe": "winget:Microsoft.DotNet.Framework.DeveloperPack_4",
    "https://download.microsoft.com/download/1/7/1/1718CCC4-6315-4D8E-9543-8E28A4E18C4C/dxwebsetup.exe": "winget:Microsoft.DirectX",
    "https://www.bluestacks.com/download.html": "winget:BlueStack.BlueStacks",
    "winget:AnyDeskSoftwareGmbH.AnyDesk": "winget:AnyDesk.AnyDesk"
}


def wg_source(pkg):
    """ID Microsoft Store (12 ký tự, VD 9NKSQGP7F2NH) -> kho msstore, còn lại -> kho winget."""
    return "msstore" if re.fullmatch(r"[0-9A-Z]{12}", (pkg or "").strip()) else "winget"


def norm_name(t):
    return re.sub(r"[^a-z0-9]+", "", unicodedata.normalize("NFKD", (t or "").lower()).encode("ascii", "ignore").decode())


def fix_src(src):
    new = OLD_DEFAULT_SRC.get((src or "").strip())
    if new:
        return new
    for rx, new in DEAD_LINKS:
        if rx.match((src or "").strip()):
            return new
    return src


def nice_err(e):
    """Lỗi mạng của requests -> câu dễ hiểu."""
    t = str(e)
    host = re.search(r"host='([^']+)'", t)
    host = host.group(1) if host else ""
    if "NameResolution" in t or "getaddrinfo" in t:
        return (f"Không tìm thấy máy chủ {host} - link tải có thể đã chết, hoặc mạng / DNS đang lỗi. "
                "Thử mở web xem có vào được không; Admin bấm ✎ để đổi nguồn nút này.")
    if "ConnectTimeout" in t or "ReadTimeout" in t or "timed out" in t:
        return f"Máy chủ {host} không trả lời (quá thời gian chờ) - kiểm tra mạng rồi thử lại."
    if "SSLError" in t or "CERTIFICATE" in t:
        return f"Lỗi bảo mật SSL khi kết nối {host} - kiểm tra ngày giờ máy tính, hoặc phần mềm diệt virus chặn."
    if "ConnectionError" in t or "Max retries" in t:
        return f"Không kết nối được {host} - kiểm tra mạng rồi thử lại."
    m = re.search(r"(\d{3}) Client Error|(\d{3}) Server Error", t)
    if m:
        return f"Máy chủ báo lỗi {m.group(1) or m.group(2)} - link tải có thể đã đổi; Admin bấm ✎ để đổi nguồn."
    return t


# ---------------------------------------------------------------- danh sách mặc định (sửa được trong tool)
# Kho bộ cài WIN - nút mở trang tải của massgrave.dev (link file trên đó đổi hằng tháng nên mở trang để luôn có bản mới)
ISO_MG = "https://massgrave.dev/"
ISO_MG_PAGES = [
    ("🪟", "Windows 11", "windows_11_links", "Bản mới nhất, x64"),
    ("🪟", "Windows 10", "windows_10_links", "22H2, x64 / x86"),
    ("🏢", "Windows 10 / 11 LTSC", "windows_ltsc_links", "Enterprise LTSC"),
    ("📱", "Windows ARM64", "windows_arm_links", "Máy chip ARM (Snapdragon)"),
    ("🖥️", "Windows Server", "windows-server-links", "2016 · 2019 · 2022 · 2025"),
    ("💠", "Windows 8.1", "windows_8.1_links", ""),
    ("💠", "Windows 8", "windows_8_links", ""),
    ("🪟", "Windows 7", "windows_7_links", ""),
    ("📋", "Danh sách đầy đủ", "genuine-installation-media", "Windows, Office + mã kiểm tra"),
]
# v7.20: Kho bộ cài WIN - trang ntriver.org (danh sách ISO / ESD Windows, Windows Server, Office bản gốc kèm mã SHA-256)
ISO_NT = [("🪟", "Windows · Server · Office", "https://ntriver.org/download-windows-office", "ISO / ESD bản gốc RTM + SHA-256")]
# Tab Web: nút mở trang web hay dùng (Admin sửa / thêm / xóa)
DEFAULT_WEB = [     # (nhóm, icon, tên, link) - theo file sao lưu của Duy Anh (24/11/2026 22:24)
    ("HHTQ", "🌐", "HHTQ 4K", "https://drive.google.com/drive/folders/18dpeUzn7emXhJ2pGNNgNXVHuHewF32xY"),
    ("HHTQ", "🌐", "HHTQ 4K", "https://mypikpak.com/s/VP6-HTClWBLhBU15uGQieClio2"),
    ("HHTQ", "🌐", "HHTQ 4K - KIMNGON", "https://mypikpak.com/s/VOyELoBfemkzMwlEob9EwA-Ho2/AADm8sjD8JFVYb_SKu4oEKPko2_VOx"),
    ("HHTQ", "🌐", "HHTQ 4K - KIMNGON", "https://www.fshare.vn/folder/1CENU2DFSGMG"),
    ("HAY DÙNG", "🌐", "Hoàng Phát 360", "https://hoangphat360.vn/"),
    ("HAY DÙNG", "🌐", "BEEUNLOCK", "https://beeunlock.com/"),
    ("GITHUB", "🌐", "Canon LBP2900 driver for Mac", "https://github.com/maclifevn/Canon-2900-Driver-MacLife"),
    ("GITHUB", "🌐", "macUSB", "https://github.com/Kruszoneq/macUSB"),
    ("GITHUB", "🌐", "StabilityMatrix", "https://github.com/LykosAI/StabilityMatrix"),
    ("GITHUB", "🌐", "FreeVideo", "https://github.com/FlashML-org/FreeVideo"),
    ("GITHUB", "🌐", "MangaForge", "https://github.com/PhamTienThang2510/MangaForge"),
    ("GITHUB", "🌐", "YouTube Downloader", "https://github.com/duckmartians/YouTube_Downloader"),
    ("GITHUB", "🌐", "Subtitle Translator", "https://github.com/rockbenben/subtitle-translator"),
    ("GITHUB", "🌐", "pyVideoTrans", "https://github.com/jianchang512/pyvideotrans"),
    ("GITHUB", "🌐", "Transub-Player", "https://github.com/dlsandy/Transub-Player"),
    ("GITHUB", "🌐", "CIT Voice Studio", "https://github.com/Cuongyd196/cit-voice-studio"),
    ("GITHUB", "🌐", "ViFastTts", "https://github.com/vifast-oss/ViFastTts"),
    ("GITHUB", "🌐", "VieNeu-TTS", "https://github.com/pnnbao97/VieNeu-TTS"),
]

# Hồ sơ cài đặt (preset): bấm 1 lần cài các phần mềm + chạy tiện ích Windows. Lưu tên phần mềm (không lưu id -> đổi nút vẫn khớp).
DEFAULT_PRESETS = [
    ("Máy văn phòng", "🏢", ["Google Chrome", "UniKey", "Zalo PC", "Foxit PDF Reader", "WinRAR", "UltraViewer", "MS Office"],
     ["ext", "thispc", "tz", "faststart"], {"tidy": True}),
    ("Máy kế toán", "🧮", ["Google Chrome", "UniKey", "Zalo PC", "Foxit PDF Reader", "WinRAR", "UltraViewer", "TeamViewer", "MS Office",
                         ".NET Framework 3.5", "Visual C++ 2015-2022 x86"],
     ["ext", "thispc", "tz", "faststart"], {"tidy": True, "fonts": True}),
    ("Máy game", "🎮", ["Google Chrome", "Discord", "7-Zip", "Visual C++ 2015-2022 x64", "Visual C++ 2015-2022 x86", "DirectX Runtime",
                      "OBS Studio"],
     ["faststart", "hiber", "tz"], {"tidy": True}),
]
DEFAULT_PW_SALT = "winaio57"   # mật khẩu Admin (v5.7: hỏi khi mở tool, không đổi được trong tool) - chỉ lưu mã băm, không ghi mật khẩu trong mã nguồn
DEFAULT_PW_HASH = "0a431617ee200f53e19161aec01333b0ca3f94537ec9379b9c1836548e887ce3"
FULL_PW_HASH = "b9e6f9ec3d09244d0d5c9573ba75dfd7a5aba96ebced8cd19eb6f5acce7751bb"   # v5.8: mật khẩu mở đầy đủ (thấy cả nhóm ACTIVE, KHO PHẦN MỀM)
LIMITED_HIDE = ("ACTIVE", "KHO PHẦN MỀM")   # đăng nhập bằng mật khẩu thường: ẩn các nhóm này
KHO_FSHARE = "open:https://www.fshare.vn/folder/BESIWSY4GNO7"
KHO_GDRIVE = "open:https://drive.google.com/drive/u/3/folders/173Ouz2LQQcrVr9SbirV68wgJvXP2Svz2"
DEFAULT_GROUPS = [     # (tên nhóm, cột, [nút...]) - thứ tự trong cột, vị trí & link theo file sao lưu của Duy Anh (24/11/2026 22:24)
    ("ACTIVE", 0, [
        ("🔑", "IDM", "", "", ""),
        ("🔑", "ADOBE", "", "", ""),
        ("🔑", "MAS AIO", "", "", ""),
        ("🔑", "MS Office MacOS", "", "", "Admin bấm ✎ để thêm link"),
    ]),
    ("KHO PHẦN MỀM", 0, [
        ("🗄️", "Kho Fshare", "open:https://www.fshare.vn/folder/BESIWSY4GNO7", "", "Mở thư mục phần mềm trên Fshare"),
        ("🗂️", "Kho Google Drive", "open:https://drive.google.com/drive/u/3/folders/173Ouz2LQQcrVr9SbirV68wgJvXP2Svz2", "", "Mở thư mục phần mềm trên Google Drive"),
        ("📦", "Kho PITVNcommunity", "", "", ""),
    ]),
    ("TRÌNH DUYỆT WEB", 0, [
        ("🌐", "Google Chrome", "winget:Google.Chrome", "", ""),
        ("🦊", "Firefox", "winget:Mozilla.Firefox.vi", "", ""),
        ("🍀", "Cốc Cốc", "winget:CocCoc.CocCoc", "", ""),
        ("🦁", "Brave", "winget:Brave.Brave", "", ""),
    ]),
    ("HỖ TRỢ TỪ XA", 0, [
        ("🖥️", "UltraViewer", "winget:DucFabulous.UltraViewer", "", ""),
        ("🖥️", "TeamViewer", "winget:TeamViewer.TeamViewer", "", ""),
        ("🖥️", "AnyDesk", "winget:AnyDesk.AnyDesk", "", ""),
        RUSTDESK,
        CRD,
    ]),
    ("ĐA PHƯƠNG TIỆN", 1, [
        ("🎞️", "OBS Studio", "winget:OBSProject.OBSStudio", "", ""),
        TRANSUB,
        ("🎬", "VLC Media Player", "winget:VideoLAN.VLC", "", ""),
        ("🎬", "K-Lite Codec Pack", "winget:CodecGuide.K-LiteCodecPack.Standard", "", ""),
        POTPLAYER,
    ]),
    (TTS_GROUP, 1, [CONCAT, CAPCAP, PYVIDEOTRANS, SUBTR, LAZIBOOK, VIFASTTTS, VIENEU, CIT, MANGA_DICH, DICHSUB, MKVTOOLNIX, HARDSUB]),
    (GFX_GROUP, 1, [PICVIEW, PHOTOSHOP, PHOTOCRAFT, PATCHY, STABILITY, NSFW, FACESWAP, FACESWAP_V]),
    (AVL_TOOLS[0], 1, AVL_TOOLS[1]),
    ("TIỆN ÍCH", 1, [
        ("🔎", "Everything", "winget:voidtools.Everything", "", "Tìm file siêu nhanh"),
        ("📸", "ShareX", "winget:ShareX.ShareX", "", "Chụp màn hình"),
        ("🛠️", "Snappy Driver Installer", "winget:GlennDelahoy.SnappyDriverInstallerOrigin", "", ""),
        EASYDRV,
        ("🎞️", "YouTube Downloader", r"github:duckmartians/YouTube_Downloader|windows\.zip$", "", ""),
        MDM,
        IDM_DRIVE,
        TESTPC,
    ]),
    ("MICROSOFT OFFICE", 2, [
        ("🏢", "MS Office", "office:", "", "Cài Office 2016 / 2019 / 2021 / 2024 / 365 chính chủ từ Microsoft (Online hoặc Offline)"),
        VANPHONG,
        CAIWINDAO,
    ]),
    ("ARTCRAFT OFFICE", 2, [
        ("📝", "WordCraft", r"github:storytold/wordcraft|windows-x64-portable\.zip$", "", "ArtCraft - soạn thảo văn bản, bản portable"),
        ("📊", "GridCraft", r"github:storytold/gridcraft|windows-x64-portable\.zip$", "", "ArtCraft - bảng tính, bản portable"),
        ("📽️", "DeckCraft", r"github:storytold/deckcraft|windows-x64-portable\.zip$", "", "ArtCraft - trình chiếu, bản portable"),
        PDFCRAFT,
    ]),
    ("OFFICE", 2, [
        ("📝", "LibreOffice", "winget:TheDocumentFoundation.LibreOffice", "", ""),
        ("📝", "OnlyOffice", "winget:ONLYOFFICE.DesktopEditors", "", "Bộ văn phòng miễn phí, mở tốt file Word / Excel / PowerPoint"),
    ]),
    ("VĂN PHÒNG - PDF", 2, [
        ("📄", "Foxit PDF Reader", "winget:Foxit.FoxitReader", "", ""),
        ("📄", "Sumatra PDF", "winget:SumatraPDF.SumatraPDF", "", ""),
        ("📝", "Notepad++", "winget:Notepad++.Notepad++", "", ""),
    ]),
    ("BỘ GÕ TIẾNG VIỆT", 2, [
        ("⌨️", "UniKey", "winget:UniKey.UniKey", "", ""),
        ("⌨️", "EVKey", "winget:lamquangminh.EVKey", "", ""),
    ]),
    ("NHẮN TIN - HỌP", 3, [
        MCHAT,
        ("💬", "Zalo PC", "winget:VNGCorp.Zalo", "", ""),
        ("📞", "Viber", "winget:Rakuten.Viber", "", ""),
        ("🟢", "WhatsApp", "winget:9NKSQGP7F2NH", "", "Cài từ Microsoft Store"),
        ("✈️", "Telegram", "winget:Telegram.TelegramDesktop", "", ""),
        ("🎮", "Discord", "winget:Discord.Discord", "", ""),
        ("📹", "Zoom", "winget:Zoom.Zoom", "", ""),
        ("👥", "Microsoft Teams", "winget:Microsoft.Teams", "", ""),
    ]),
    ("NÉN - GIẢI NÉN", 3, [
        ("📦", "WinRAR", "winget:RARLab.WinRAR", "", ""),
        ("📦", "7-Zip", "winget:7zip.7zip", "", ""),
    ]),
    ("UNINSTALLER TOOL", 3, [
        ("🧹", "HiBit Uninstaller", "winget:HiBitSoftware.HiBitUninstaller", "", ""),
        ("🅰️", "Avast Clear", "https://files.avast.com/iavs9x/avastclear.exe", "", "Công cụ gỡ Avast chính hãng (trang chủ Avast)"),
        ("🧹", "360 Security Remove", r"github:ThanhNguyenVN93/360-Security-Uninstaller-Tool|\.(exe|zip)$", "", "Gỡ 360 Security (ThanhNguyenVN93, bản mới nhất từ GitHub)"),
        TOTAL_CLEANER,
        MACRO_CLEANER,
    ]),
    ("GIẢ LẬP ANDROID", 4, [
        ("📱", "BlueStacks 5", "winget:BlueStack.BlueStacks", "", ""),
        ("🎮", "LDPlayer", "https://www.ldplayer.net/", "", "Mở trang tải"),
    ]),
    ("LẬP TRÌNH", 4, [
        ("🐍", "Python 3.12", "winget:Python.Python.3.12", "", ""),
        ("📝", "VS Code", "winget:Microsoft.VisualStudioCode", "", ""),
        ("🟢", "Node.js LTS", "winget:OpenJS.NodeJS.LTS", "", ""),
        ("☕", "Java JDK 21", "winget:EclipseAdoptium.Temurin.21.JDK", "", ""),
        ("🔧", "Git", "winget:Git.Git", "", ""),
    ]),
    ("THƯ VIỆN HỆ THỐNG", 4, [
        ("⚙️", "Visual C++ 2015-2022 x64", "winget:Microsoft.VCRedist.2015+.x64", "", ""),
        ("⚙️", "Visual C++ 2015-2022 x86", "winget:Microsoft.VCRedist.2015+.x86", "", ""),
        ("⚙️", ".NET Framework 3.5", "cmd:DISM /Online /Enable-Feature /FeatureName:NetFx3 /All /NoRestart", "", "Bật tính năng có sẵn của Windows (cần mạng)"),
        ("⚙️", ".NET Framework 4.8", "winget:Microsoft.DotNet.Framework.DeveloperPack_4", "", ""),
        ("🎮", "DirectX Runtime", "winget:Microsoft.DirectX", "", ""),
    ]),
]
DEFAULT_GPOS = {"KHO PHẦN MỀM": 0, "ACTIVE": 1, "MICROSOFT OFFICE": 2, "ARTCRAFT OFFICE": 3, "OFFICE": 4, "VĂN PHÒNG - PDF": 5, "BỘ GÕ TIẾNG VIỆT": 6, "NÉN - GIẢI NÉN": 7, "ĐA PHƯƠNG TIỆN": 8, "TRÌNH DUYỆT WEB": 9, "NHẮN TIN - HỌP": 10, "HỖ TRỢ TỪ XA": 11, "THƯ VIỆN HỆ THỐNG": 12, "TIỆN ÍCH": 13, "GIẢ LẬP ANDROID": 14, "LẬP TRÌNH": 15, "UNINSTALLER TOOL": 16, "EDIT VIDEO / SUB / TTS": 17, "ĐỒ HỌA - ẢNH": 18, "AVL": 19}     # vị trí ở kiểu Lưới
DEFAULT_FIT_N = 5
# v5.10: vị trí nhóm mặc định (kiểu Tự vừa màn hình, 5 cột) theo hình mẫu của Duy Anh - trái qua phải, trên xuống dưới
LAYOUT_510 = [     # bản TEST v6.0: theo hình mẫu của Duy Anh (11/12/2026)
    ["MICROSOFT OFFICE", "ARTCRAFT OFFICE", "OFFICE", "VĂN PHÒNG - PDF", "BỘ GÕ TIẾNG VIỆT", "NÉN - GIẢI NÉN"],
    ["TRÌNH DUYỆT WEB", "HỖ TRỢ TỪ XA", "NHẮN TIN - HỌP", "UNINSTALLER TOOL"],
    ["ĐA PHƯƠNG TIỆN", "EDIT VIDEO / SUB / TTS", "ĐỒ HỌA - ẢNH"],
    ["TIỆN ÍCH", "GIẢ LẬP ANDROID", "LẬP TRÌNH", "THƯ VIỆN HỆ THỐNG"],
    ["AVL", "ACTIVE", "KHO PHẦN MỀM"],
]

# ---------------------------------------------------------------- bản TEST: menu chuột phải (ghi HKLM\SOFTWARE\Classes, tool chạy quyền Admin)
_PS_ELEV = 'powershell.exe -WindowStyle Hidden -NoProfile -Command "Start-Process cmd.exe -ArgumentList \'{}\' -Verb RunAs"'
CTX_ITEMS = [   # (id, nhãn nút, [(khóa dưới Classes, {tên: giá trị}, lệnh hoặc None)])
    ("own", "🔐 Take Ownership", [
        ("*\\shell\\WinAIO.TakeOwn", {"": "Take Ownership", "HasLUAShield": "", "NoWorkingDirectory": "", "Position": "middle"},
         _PS_ELEV.format('/c takeown /f \\"%1\\" && icacls \\"%1\\" /grant *S-1-3-4:F /c /l')),
        ("Directory\\shell\\WinAIO.TakeOwn", {"": "Take Ownership", "HasLUAShield": "", "NoWorkingDirectory": "", "Position": "middle"},
         _PS_ELEV.format('/c takeown /f \\"%1\\" /r /d y && icacls \\"%1\\" /grant *S-1-3-4:F /t /c /l /q')),
    ]),
    ("cmd", "📟 Mở CMD tại đây (Admin)", [
        (k + "\\shell\\WinAIO.CmdAdmin", {"MUIVerb": "Mở CMD tại đây (Admin)", "Icon": "cmd.exe", "HasLUAShield": ""},
         _PS_ELEV.format("/s,/k,pushd,%V")) for k in ("Directory", "Directory\\Background", "Drive")]),
    ("ps", "🔷 Mở PowerShell tại đây (Admin)", [
        (k + "\\shell\\WinAIO.PsAdmin", {"MUIVerb": "Mở PowerShell tại đây (Admin)", "Icon": "powershell.exe", "HasLUAShield": ""},
         _PS_ELEV.format("/s,/c,pushd,%V && start powershell.exe -NoExit")) for k in ("Directory", "Directory\\Background", "Drive")]),
    ("copyto", "📋 Copy to Folder...", [
        ("AllFilesystemObjects\\shellex\\ContextMenuHandlers\\{C2FBB630-2971-11D1-A18C-00C04FB68351}", {"": ""}, None)]),
    ("moveto", "📦 Move to Folder...", [
        ("AllFilesystemObjects\\shellex\\ContextMenuHandlers\\{C2FBB631-2971-11D1-A18C-00C04FB68351}", {"": ""}, None)]),
    ("path", "🔗 Sao chép đường dẫn", [
        ("AllFilesystemObjects\\shell\\windows.copyaspath", {
            "CanonicalName": "{707C7BC6-685A-4A4D-A275-3966A5A3EFAA}", "CommandStateHandler": "{3B1599F9-E00A-4BBF-AD3E-B3F99FA87779}",
            "CommandStateSync": "", "Description": "@shell32.dll,-30336", "Icon": "imageres.dll,-5302", "InvokeCommandOnSelection": 1,
            "MUIVerb": "Sao chép đường dẫn", "VerbHandler": "{f3d06e7c-1e45-4a26-847e-f9fcdee59be0}", "VerbName": "copyaspath"}, None)]),
    ("rexp", "🔄 Restart Explorer (chuột phải Desktop)", [
        ("DesktopBackground\\Shell\\WinAIO.RestartExplorer", {"MUIVerb": "Khởi động lại Explorer", "Icon": "explorer.exe", "Position": "Bottom"},
         'cmd.exe /c taskkill /f /im explorer.exe & start explorer.exe')]),
    ("hung", "🧊 Đóng app bị treo (chuột phải Desktop)", [
        ("DesktopBackground\\Shell\\WinAIO.KillHung", {"MUIVerb": "Đóng tất cả ứng dụng bị treo", "Icon": "taskmgr.exe", "Position": "Bottom"},
         'cmd.exe /c taskkill.exe /f /fi "status eq NOT RESPONDING"')]),
]


def _ps_str(s):
    return "'" + str(s).replace("'", "''") + "'"


def ctx_ps(ids, add=True):
    """Lệnh PowerShell thêm / gỡ các mục menu chuột phải (dùng .NET Registry nên khóa có dấu * không bị hiểu là ký tự đại diện)."""
    out = ["$R=[Microsoft.Win32.Registry]::LocalMachine; $B='SOFTWARE\\Classes\\'; $n=0"]
    for cid, label, keys in CTX_ITEMS:
        if cid not in ids:
            continue
        for path, vals, cmd in keys:
            if not add:
                out.append(f"$R.DeleteSubKeyTree($B+{_ps_str(path)},$false); $n++")
                continue
            out.append(f"$k=$R.CreateSubKey($B+{_ps_str(path)})")
            for name, v in vals.items():
                out.append(f"$k.SetValue({_ps_str(name)},{v if isinstance(v, int) else _ps_str(v)})")
            out.append("$k.Close()")
            if cmd:
                out.append(f"$c=$R.CreateSubKey($B+{_ps_str(path + chr(92) + 'command')}); $c.SetValue('',{_ps_str(cmd)}); "
                           + ("$c.SetValue('IsolatedCommand'," + _ps_str(cmd) + "); " if "TakeOwn" in path else "") + "$c.Close()")
            out.append("$n++")
    out.append("'Đã " + ("thêm" if add else "gỡ") + " ' + $n + ' mục menu chuột phải. Windows 11: các mục nằm trong \"Show more options\" (hoặc bật Menu chuột phải kiểu cũ).'")
    return "; ".join(out)


_CTX_ALL = [c[0] for c in CTX_ITEMS]

# ---------------------------------------------------------------- tiện ích Windows cố định
# (id, nhóm, nhãn, kiểu, lệnh, cần xác nhận)  kiểu: ps = PowerShell, cmd = cmd /c, open = mở chương trình
TOOLS = [
    ("ext", "THIẾT LẬP WINDOWS", "👁 Hiện đuôi file", "ps",
     "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' HideFileExt 0", ""),
    ("hidden", "THIẾT LẬP WINDOWS", "🙈 Hiện file ẩn", "ps",
     "Set-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced' Hidden 1; "
     "(New-Object -ComObject Shell.Application).Windows() | ForEach-Object { try { $_.Refresh() } catch {} }; "
     "'Đã bật hiện file và thư mục ẩn (cửa sổ File Explorer đang mở sẽ tự làm mới)'", ""),
    ("thispc", "THIẾT LẬP WINDOWS", "🖥 This PC ra Desktop", "ps",
     "$k='HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\HideDesktopIcons\\NewStartPanel'; "
     "New-Item $k -Force | Out-Null; Set-ItemProperty $k '{20D04FE0-3AEA-1069-A2D8-08002B30309D}' 0", ""),
    ("tz", "THIẾT LẬP WINDOWS", "🕒 Múi giờ Việt Nam", "cmd", 'tzutil /s "SE Asia Standard Time" && w32tm /resync', ""),
    ("faststart", "THIẾT LẬP WINDOWS", "⚡ Tắt Fast Startup", "ps",
     "Set-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Power' HiberbootEnabled 0", ""),
    ("hiber", "THIẾT LẬP WINDOWS", "💤 Tắt ngủ đông", "cmd", "powercfg -h off", ""),
    ("numlock", "THIẾT LẬP WINDOWS", "🔢 Tự bật Num Lock khi khởi động", "ps",
     "foreach($k in 'Registry::HKEY_USERS\\.DEFAULT\\Control Panel\\Keyboard','HKCU:\\Control Panel\\Keyboard'){ "
     "Set-ItemProperty -Path $k -Name InitialKeyboardIndicators -Value '2' -Type String }; "
     "if(-not [Console]::NumberLock){ (New-Object -ComObject WScript.Shell).SendKeys('{NUMLOCK}') }; "
     "'Đã bật: Num Lock tự sáng ở màn hình đăng nhập và khi vào Windows'", ""),
    ("restart_explorer", "THIẾT LẬP WINDOWS", "🔄 Khởi động lại Explorer", "cmd", "taskkill /f /im explorer.exe & start explorer.exe", ""),
    ("arrow_off", "THIẾT LẬP WINDOWS", "🏹 Xóa mũi tên shortcut", "ps",
     "$k='HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Shell Icons'; New-Item $k -Force | Out-Null; "
     "Set-ItemProperty $k '29' ($env:windir + '\\System32\\shell32.dll,-50'); ie4uinit.exe -show; "
     + ("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3; "
        "if(-not (Get-Process explorer -ErrorAction SilentlyContinue)){ Start-Process explorer.exe }") + "; 'Đã xóa mũi tên trên biểu tượng shortcut'", ""),
    ("arrow_on", "THIẾT LẬP WINDOWS", "↩ Hiện lại mũi tên shortcut", "ps",
     "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Shell Icons' '29' -ErrorAction SilentlyContinue; "
     "ie4uinit.exe -show; " + ("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3; "
        "if(-not (Get-Process explorer -ErrorAction SilentlyContinue)){ Start-Process explorer.exe }") + "; 'Đã hiện lại mũi tên shortcut'", ""),
    ("ctx_old", "THIẾT LẬP WINDOWS", "🖱 Menu chuột phải kiểu cũ", "ps",
     "New-Item 'HKCU:\\Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\\InprocServer32' -Force | Out-Null; "
     "Set-Item 'HKCU:\\Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\\InprocServer32' -Value ''; "
     + ("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3; "
        "if(-not (Get-Process explorer -ErrorAction SilentlyContinue)){ Start-Process explorer.exe }") + "; 'Đã chuyển menu chuột phải về kiểu cũ (Windows 10)'", ""),
    ("ctx_new", "THIẾT LẬP WINDOWS", "🖱 Menu chuột phải Win 11", "ps",
     "Remove-Item 'HKCU:\\Software\\Classes\\CLSID\\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}' -Recurse -Force -ErrorAction SilentlyContinue; "
     + ("Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; Start-Sleep -Seconds 3; "
        "if(-not (Get-Process explorer -ErrorAction SilentlyContinue)){ Start-Process explorer.exe }") + "; 'Đã trả menu chuột phải về kiểu Windows 11'", ""),

    ("ctx_all", "MENU CHUỘT PHẢI", "➕ Thêm tất cả 8 mục", "ps", ctx_ps(_CTX_ALL), ""),
    *[("ctx_" + c[0], "MENU CHUỘT PHẢI", c[1], "ps", ctx_ps([c[0]]), "") for c in CTX_ITEMS],
    ("ctx_del", "MENU CHUỘT PHẢI", "➖ Gỡ các mục đã thêm", "ps", ctx_ps(_CTX_ALL, add=False),
     "Gỡ các mục Win AIO đã thêm vào menu chuột phải?"),

    ("def_off", "MICROSOFT DEFENDER", "⛔ Tắt Real-time Protection", "ps",
     "Set-MpPreference -DisableRealtimeMonitoring $true; Start-Sleep -Seconds 2; "
     "$s=Get-MpComputerStatus; if(-not $s.RealTimeProtectionEnabled){ 'Đã TẮT bảo vệ thời gian thực (Real-time Protection).' } "
     "elseif($s.IsTamperProtected){ throw 'Không tắt được vì Tamper Protection đang bật. Bấm \"Mở Windows Security\", tắt Tamper Protection rồi bấm lại nút này.' } "
     "else { throw 'Không tắt được (có thể bị chính sách công ty hoặc phần mềm diệt virus khác quản lý).' }",
     "Tắt bảo vệ thời gian thực của Microsoft Defender?\nWindows có thể tự bật lại sau một thời gian hoặc sau khi khởi động lại máy."),
    ("def_on", "MICROSOFT DEFENDER", "✅ Bật Real-time Protection", "ps",
     "Set-MpPreference -DisableRealtimeMonitoring $false; Start-Sleep -Seconds 2; "
     "if((Get-MpComputerStatus).RealTimeProtectionEnabled){ 'Đã BẬT lại bảo vệ thời gian thực.' } else { throw 'Chưa bật lại được, hãy bật trong Windows Security.' }", ""),
    ("def_status", "MICROSOFT DEFENDER", "🔍 Xem trạng thái Defender", "ps",
     "$s=Get-MpComputerStatus; $b={param($v) if($v){'BẬT'}else{'TẮT'}}; "
     "\"Real-time Protection : $(& $b $s.RealTimeProtectionEnabled)`nTamper Protection    : $(& $b $s.IsTamperProtected)`n"
     "Diệt virus (Antivirus): $(& $b $s.AntivirusEnabled)`nPhiên bản dữ liệu    : $($s.AntivirusSignatureVersion) ($($s.AntivirusSignatureLastUpdated))\"", ""),
    ("def_open", "MICROSOFT DEFENDER", "⚙ Mở Windows Security", "open", "windowsdefender://threatsettings", ""),

    ("upd_off", "WINDOWS UPDATE", "⛔ Tắt Windows Update", "ps",
     "Stop-Service wuauserv -Force -ErrorAction SilentlyContinue; Set-Service wuauserv -StartupType Disabled; "
     "$k='HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU'; New-Item $k -Force | Out-Null; "
     "Set-ItemProperty $k NoAutoUpdate 1", "Tắt Windows Update? (bật lại được bằng nút bên cạnh)"),
    ("upd_on", "WINDOWS UPDATE", "✅ Bật lại Windows Update", "ps",
     "Remove-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU' NoAutoUpdate -ErrorAction SilentlyContinue; "
     "Set-Service wuauserv -StartupType Manual; Start-Service wuauserv", ""),
    ("upd_open", "WINDOWS UPDATE", "⚙ Mở Windows Update", "open", "ms-settings:windowsupdate", ""),

    ("dns_google", "MẠNG", "🌐 DNS Google 8.8.8.8", "ps",
     "Get-NetAdapter | Where-Object Status -eq 'Up' | Set-DnsClientServerAddress -ServerAddresses 8.8.8.8,8.8.4.4; Clear-DnsClientCache; 'Đã đặt DNS Google cho mạng đang dùng'", ""),
    ("dns_cf", "MẠNG", "🌐 DNS Cloudflare 1.1.1.1", "ps",
     "Get-NetAdapter | Where-Object Status -eq 'Up' | Set-DnsClientServerAddress -ServerAddresses 1.1.1.1,1.0.0.1; Clear-DnsClientCache; 'Đã đặt DNS Cloudflare cho mạng đang dùng'", ""),
    ("dns_auto", "MẠNG", "↺ DNS tự động (nhà mạng)", "ps",
     "Get-NetAdapter | Where-Object Status -eq 'Up' | Set-DnsClientServerAddress -ResetServerAddresses; Clear-DnsClientCache; 'Đã trả DNS về tự động'", ""),
    ("dns_flush", "MẠNG", "🧹 Xóa cache DNS", "cmd", "ipconfig /flushdns", ""),
    ("wifi_pw", "MẠNG", "🔑 Xem mật khẩu Wifi đã lưu", "fn", "wifi_passwords", ""),
    ("net_reset", "MẠNG", "🔁 Reset mạng (Winsock, TCP/IP)", "cmd", "netsh winsock reset & netsh int ip reset & ipconfig /flushdns",
     "Đặt lại toàn bộ cấu hình mạng (Winsock, TCP/IP)? Cần khởi động lại máy sau khi xong."),

    ("clean_temp", "DỌN DẸP", "🗑 Xóa file tạm", "ps",
     "$n=0; foreach($p in @($env:TEMP,'C:\\Windows\\Temp')){ Get-ChildItem $p -Force -ErrorAction SilentlyContinue | "
     "ForEach-Object { try { Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop; $n++ } catch {} } }; \"Đã xóa $n mục\"", ""),
    ("recycle", "DỌN DẸP", "♻ Dọn thùng rác", "ps", "Clear-RecycleBin -Force -ErrorAction SilentlyContinue; 'Đã dọn thùng rác'", "Xóa hết thùng rác?"),
    ("cleanmgr", "DỌN DẸP", "🧽 Disk Cleanup", "open", "cleanmgr.exe", ""),

    ("spooler", "MÁY IN", "🔁 Khởi động lại Spooler", "cmd", "net stop spooler /y & net start spooler", ""),
    ("printq", "MÁY IN", "🧾 Xóa hàng đợi in", "cmd",
     'net stop spooler /y & del /q /f /s "%systemroot%\\System32\\spool\\PRINTERS\\*" & net start spooler', ""),
    ("printers", "MÁY IN", "🖨 Máy in & thiết bị", "open", "control printers", ""),

    ("bl_status", "BITLOCKER", "🔍 Xem trạng thái", "cmd", "manage-bde -status", ""),
    ("bl_off", "BITLOCKER", "🔓 Tắt BitLocker ổ C", "cmd", "manage-bde -off C:",
     "Giải mã BitLocker ổ C? Máy sẽ giải mã ngầm, mất một lúc tùy dung lượng."),

    ("wifi_bak", "SAO LƯU - KHÔI PHỤC", "📡 Sao lưu Wifi", "fn", "wifi_backup", ""),
    ("wifi_res", "SAO LƯU - KHÔI PHỤC", "📡 Khôi phục Wifi", "fn", "wifi_restore", ""),
    ("drv_bak", "SAO LƯU - KHÔI PHỤC", "🧩 Sao lưu Driver", "fn", "driver_backup", "Sao lưu toàn bộ driver (mất vài phút)?"),
    ("drv_res", "SAO LƯU - KHÔI PHỤC", "🧩 Khôi phục Driver", "fn", "driver_restore", ""),
    ("restore_pt", "SAO LƯU - KHÔI PHỤC", "📌 Tạo điểm khôi phục", "ps",
     "Enable-ComputerRestore -Drive 'C:\\' -ErrorAction SilentlyContinue; "
     "Checkpoint-Computer -Description ('Win AIO ' + (Get-Date -Format 'dd-MM-yyyy HH:mm')) -RestorePointType MODIFY_SETTINGS; 'Đã tạo điểm khôi phục'", ""),

    ("lic", "BẢN QUYỀN (KEY CỦA BẠN)", "🔑 Xem trạng thái bản quyền", "cmd", "cscript //nologo %windir%\\System32\\slmgr.vbs /dli", ""),
    ("ipk", "BẢN QUYỀN (KEY CỦA BẠN)", "🔑 Nhập key Windows", "fn", "win_key", ""),
    ("act_open", "BẢN QUYỀN (KEY CỦA BẠN)", "⚙ Mở trang Kích hoạt", "open", "ms-settings:activation", ""),
]

QUICK = [
    ("💻 Thông tin máy", "ms-settings:about"), ("🧰 Device Manager", "devmgmt.msc"), ("💽 Disk Management", "diskmgmt.msc"),
    ("🎛 Control Panel", "control"), ("📈 Task Manager", "taskmgr"), ("🧩 Services", "services.msc"),
    ("🗝 Registry", "regedit"), ("🛡 Group Policy", "gpedit.msc"), ("🌐 Kết nối mạng", "ncpa.cpl"), ("🔊 Âm thanh", "mmsys.cpl"),
    ("🧪 DxDiag", "dxdiag"), ("⚙ System Properties", "sysdm.cpl"), ("📦 Programs & Features", "appwiz.cpl"),
    ("🗓 Event Viewer", "eventvwr.msc"),
    ("📟 CMD Admin", "cmd.exe"), ("🔷 PowerShell Admin", "powershell.exe"),     # bản TEST v6.1: 2 nút lệnh Admin ở hàng cuối
]


# ================================================================= tiện ích chung
def now():
    return dt.datetime.now().strftime("%d/%m/%Y %H:%M:%S")


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:                       # noqa: BLE001
        return default


def save_json(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def hash_pw(pw, salt):
    return hashlib.sha256((salt + "|" + pw).encode("utf-8")).hexdigest()


def is_admin_windows():
    if not IS_WIN:
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:                       # noqa: BLE001
        return False


def clean_env():
    """Môi trường cho tiến trình mở lại chính tool (cập nhật, xin quyền Admin).
    Bỏ biến nội bộ của PyInstaller và bật PYINSTALLER_RESET_ENVIRONMENT để exe mới chạy như một bản độc lập.
    Thiếu bước này, exe mới tưởng mình là tiến trình con của bản cũ (đã thoát) và báo lỗi
    "Security validation failure: invalid originating onefile parent process (PID not found)"."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("_PYI_", "_MEI"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def relaunch_as_admin():
    """Chạy lại tool bằng quyền Administrator (cài phần mềm, sửa hệ thống cần quyền này)."""
    if getattr(sys, "frozen", False):
        exe, args = sys.executable, sys.argv[1:]
    else:
        exe = sys.executable.replace("python.exe", "pythonw.exe")
        args = [str(Path(__file__).resolve())] + sys.argv[1:]
    params = subprocess.list2cmdline(args)
    os.environ.update({"PYINSTALLER_RESET_ENVIRONMENT": "1"})   # exe mở lại chạy như bản độc lập
    for k in [k for k in os.environ if k.upper().startswith(("_PYI_", "_MEI"))]:
        os.environ.pop(k, None)
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, str(BASE), 1)
    return r > 32


def human(n):
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def src_kind(src):
    s = (src or "").strip()
    if not s:
        return "none"
    if s.lower().startswith("winget:"):
        return "winget"
    if s.lower().startswith("cmd:"):
        return "cmd"
    if s.lower().startswith("embed:"):
        return "embed"
    if s.lower().startswith("ps:"):
        return "ps"
    if s.lower().startswith("office:"):
        return "office"
    if s.lower().startswith("open:"):
        return "open"
    if s.lower().startswith(("github:", "codeberg:", "page:")):
        return "github"
    if re.match(r"^https?://", s, re.I):
        return "web"
    return "file"


def _shell_runas(exe, args, cwd):
    """Chạy exe quyền Admin (UAC) và trả handle tiến trình để chờ nó xong (ShellExecuteExW + SEE_MASK_NOCLOSEPROCESS)."""
    from ctypes import wintypes

    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND), ("lpVerb", wintypes.LPCWSTR),
                    ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
                    ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
                    ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY), ("dwHotKey", wintypes.DWORD),
                    ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    sei = SEI(cbSize=ctypes.sizeof(SEI), fMask=0x40, lpVerb="runas", lpFile=exe, lpParameters=args, lpDirectory=cwd, nShow=1)
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
        raise RuntimeError("Không mở được Win11 Builder (có thể đã bấm Không ở hộp UAC).")
    return sei.hProcess


def open_ps_window(cmd):
    """Bản TEST v6.2: mở cửa sổ PowerShell (quyền như tool) chạy lệnh người dùng tự nhập, giữ cửa sổ để xem kết quả."""
    cmd = (cmd or "").strip()
    if FAKE or not IS_WIN:
        return True
    enc = base64.b64encode(cmd.encode("utf-16-le")).decode()
    subprocess.Popen([_PS_EXE, "-NoExit", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                     cwd=os.environ.get("USERPROFILE", "C:\\"), creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    return True


DL_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"


def dl_ua(url):
    """User-Agent khi tải: Codeberg chặn trình duyệt giả (trang chống bot Anubis bắt chạy JavaScript) -> xưng tên tool."""
    return "WinAIO/" + APP_VERSION if "codeberg.org" in (url or "").lower() else DL_UA


_GH_MEM = {}
GH_DB = None            # v7.18: Store gắn vào -> nhớ kết quả hỏi bản mới nhất trong SQLite (bảng gh_cache)
GH_TTL = 45 * 60


def resolve_github(src, fresh=False):
    """v7.18: có bộ nhớ đệm 45 phút (bộ nhớ + SQLite) -> mở tool, cài nhiều máy liền nhau không tốn lượt hỏi GitHub (60 lượt / giờ).
    API GitHub hết lượt -> tự đọc trang Releases (HTML) thay thế."""
    if FAKE or src.lower().startswith("page:"):
        return _resolve_github_api(src)
    key, t = src.strip(), time.time()
    hit = _GH_MEM.get(key)
    if not hit and GH_DB is not None:
        try:
            with GH_DB.lock:
                row = GH_DB.db.execute("SELECT url, tag, ts FROM gh_cache WHERE src=?", (key,)).fetchone()
            if row:
                hit = (row[0], row[1], row[2])
        except Exception:                   # noqa: BLE001
            hit = None
    if hit and not fresh and t - hit[2] < GH_TTL:
        return hit[0], hit[1]
    try:
        url, tag = _resolve_github_api(src)
    except Exception as e:                  # noqa: BLE001
        cb = key.lower().startswith("codeberg")
        if not cb and ("60 lần" in str(e) or "rate" in str(e).lower() or isinstance(e, OSError)):
            try:
                url, tag = linkcheck.github_html(key)
            except Exception:               # noqa: BLE001
                if hit:                      # mất mạng / GitHub lỗi -> dùng kết quả cũ còn nhớ
                    return hit[0], hit[1]
                raise e from None
        elif hit and not isinstance(e, RuntimeError):
            return hit[0], hit[1]
        else:
            raise
    _GH_MEM[key] = (url, tag, t)
    if GH_DB is not None:
        try:
            with GH_DB.lock:
                GH_DB.db.execute("INSERT OR REPLACE INTO gh_cache(src, url, tag, ts) VALUES(?,?,?,?)", (key, url, tag, t))
                GH_DB.db.commit()
        except Exception:                   # noqa: BLE001
            pass
    return url, tag


def _resolve_github_api(src):
    """github:chủ/repo|mẫu-tên-file  ->  (link tải file mới nhất, tên bản). Link không bao giờ cũ vì luôn hỏi bản mới nhất."""
    if src.lower().startswith("page:"):
        return resolve_page(src)
    site, body = src.split(":", 1)
    cb = site.strip().lower() == "codeberg"
    repo, _, pat = body.strip().partition("|")
    repo, _, tag = repo.strip().strip("/").partition("@")      # github:chủ/repo@tên-bản|mẫu -> lấy trong bản phát hành cố định
    host = "Codeberg" if cb else "GitHub"
    if FAKE:
        return f"https://{host.lower()}.org/{repo}/releases/download/v9.9.9/demo-windows-x64.zip", "v9.9.9"
    import requests
    hdr = {"User-Agent": "WinAIO", "Accept": "application/vnd.github+json"}
    if os.environ.get("GH_TOKEN"):
        hdr["Authorization"] = "Bearer " + os.environ["GH_TOKEN"]
    api = "https://codeberg.org/api/v1" if cb else "https://api.github.com"
    if cb:
        hdr = {"User-Agent": "WinAIO", "Accept": "application/json"}
    r = requests.get(f"{api}/repos/{repo}/releases/" + (f"tags/{tag}" if tag else "latest"), headers=hdr, timeout=20)
    if r.status_code == 404 and cb:          # Codeberg chưa có "bản phát hành" -> tìm file trong kho mã nguồn
        return _forge_tree_file(api, repo, pat, hdr)
    if r.status_code == 404:
        raise RuntimeError(f"Không thấy bản phát hành nào của {repo} trên {host}.")
    if r.status_code == 403:
        raise RuntimeError("GitHub tạm chặn vì hỏi quá nhiều lần (60 lần / giờ) - đợi ít phút rồi thử lại.")
    r.raise_for_status()
    js = r.json()
    assets = js.get("assets") or []
    rx = re.compile(pat.strip() or r"\.(exe|msi|zip)$", re.I)
    hits = [a for a in assets if rx.search(a.get("name", ""))]
    if "portable" in pat.lower():        # mẫu có chữ portable -> ưu tiên file portable
        hits.sort(key=lambda a: "portable" not in a.get("name", "").lower())
    if tag and hits:                     # bản phát hành chứa nhiều phiên bản -> lấy số phiên bản lớn nhất
        a = max(hits, key=lambda a: [int(x) for x in re.findall(r"\d+", a["name"])])
        return a["browser_download_url"], ".".join(re.findall(r"\d+", a["name"]))
    for a in hits:
        return a["browser_download_url"], js.get("tag_name", "")
    raise RuntimeError(f"Bản {js.get('tag_name', '')} của {repo} không có file khớp mẫu '{pat}'. "
                       "Admin bấm ✎ để sửa mẫu tên file.")


def resolve_page(src):
    """page:https://trang-tải|mẫu-link  ->  đọc trang chủ của hãng, lấy link tải có số phiên bản lớn nhất (khi hãng đổi bản là có link mới)."""
    body = src.split(":", 1)[1].strip()
    url, _, pat = body.partition("|")
    if FAKE:
        return "https://dl.example.com/demo_v9.9.9_Setup_x64.exe", "9.9.9"
    import requests
    r = requests.get(url.strip(), timeout=20, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130"})
    r.raise_for_status()
    return _pick_page_link(url.strip(), pat, r.text)


def _pick_page_link(url, pat, html):
    """Lấy link khớp mẫu trong trang (link tương đối thì ghép với địa chỉ trang), chọn bản có số phiên bản lớn nhất."""
    from urllib.parse import urljoin
    rx = re.compile(pat.strip() or r"https?://[^\"'\s<>]+\.exe", re.I)
    links = sorted({urljoin(url, m.group(0).replace("\\/", "/")) for m in rx.finditer(html.replace("\\/", "/"))})
    if not links:
        raise RuntimeError(f"Trang {url} không còn link tải khớp mẫu - Admin bấm ✎ để sửa.")

    def ver(u):            # số phiên bản: trong tên file, không có thì lấy trong đường dẫn (vd .../releases/1.0.0.24/App_x64.zip)
        name = u.rsplit("/", 1)[-1]
        m = re.search(r"[vV]?(\d+(?:\.\d+)+)", name) or re.search(r"/[vV]?(\d+(?:\.\d+)+)/", u)
        return m.group(1) if m else ""

    best = max(links, key=lambda u: ([int(x) for x in ver(u).split(".")] if ver(u) else [0], u))
    return best, ver(best)


def _forge_tree_file(api, repo, pat, hdr):
    """Kho Codeberg không dùng mục Releases mà để thẳng file exe/zip trong mã nguồn: lấy file khớp mẫu, số phiên bản lớn nhất."""
    import requests
    info = requests.get(f"{api}/repos/{repo}", headers=hdr, timeout=20)
    if info.status_code == 404:
        raise RuntimeError(f"Không thấy kho {repo} trên Codeberg.")
    br = info.json().get("default_branch") or "main"
    t = requests.get(f"{api}/repos/{repo}/git/trees/{br}?recursive=true&per_page=1000", headers=hdr, timeout=20).json()
    rx = re.compile(pat.strip() or r"\.(exe|zip)$", re.I)
    files = [x["path"] for x in t.get("tree") or [] if x.get("type") == "blob" and rx.search(x["path"].rsplit("/", 1)[-1])]
    if not files:
        raise RuntimeError(f"Kho {repo} không có file khớp mẫu '{pat}'.")
    if "portable" in pat.lower():
        files.sort(key=lambda f: "portable" not in f.lower())
        files = [f for f in files if "portable" in f.lower()] or files
    best = max(files, key=lambda f: [int(x) for x in re.findall(r"\d+", f.rsplit("/", 1)[-1])] or [0])
    from urllib.parse import quote
    mv = re.search(r"[vV](\d+(?:\.\d+)*)", best.rsplit("/", 1)[-1])
    return f"https://codeberg.org/{repo}/raw/branch/{br}/{quote(best)}", (mv.group(1) if mv else br)


def _rar_selftest():
    """Selftest (v5.14): tải Total Cleaner từ Google Drive, giải nén thử bằng mật khẩu 123, liệt kê exe bên trong."""
    import requests
    import tempfile
    d = Path(tempfile.mkdtemp())
    r = requests.get(TOTAL_CLEANER[2] + "&confirm=t", timeout=300, headers={"User-Agent": "Mozilla/5.0"})
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r'filename="?([^";]+)', cd)
    f = d / (m.group(1) if m else "TotalCleaner.bin")
    f.write_bytes(r.content)
    ok = Engine._unarchive(f, d / "x", "123")
    return [f.name, r.headers.get("Content-Type"), f.stat().st_size, ok, [x.name for x in (d / "x").rglob("*.exe")] if ok else []]


def _autopw_selftest():
    """Selftest (v5.15): tải Tiện ích cài Win dạo, mở, tự nhập mật khẩu + bấm OK, rồi xem cửa sổ nào còn mở."""
    import requests
    import tempfile
    url, ver = resolve_github(CAIWINDAO[2])
    d = Path(tempfile.mkdtemp())
    f = d / url.rsplit("/", 1)[-1]
    f.write_bytes(requests.get(url, timeout=300).content)
    logs = []
    proc = subprocess.Popen([str(f)], cwd=str(d))
    time.sleep(10)
    shot = r"""Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); $bmp.Save('%s')"""
    ps(shot % str(BASE / "caiwindao1.png").replace("'", "''"), timeout=60)
    _, tree = ps(f"""$ErrorActionPreference='Continue'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$ids = @({proc.pid}) + @(Get-CimInstance Win32_Process -Filter "ParentProcessId={proc.pid}" | ForEach-Object {{ $_.ProcessId }})
foreach ($id in $ids) {{
  $ws = $A::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children, (New-Object System.Windows.Automation.PropertyCondition($A::ProcessIdProperty, [int]$id)))
  foreach ($w in $ws) {{ "WIN pid=$id [$($w.Current.ClassName)] $($w.Current.Name)"
    $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition) | Select-Object -First 60 | ForEach-Object {{
      "  $($_.Current.ControlType.ProgrammaticName) [$($_.Current.ClassName)] '$($_.Current.Name)' id=$($_.Current.AutomationId)" }} }} }}""", timeout=90)
    logs.append("TREE: " + tree.strip()[:3000])
    autotype_pw(proc.pid, "haido", wait=40, log=logs.append)
    time.sleep(6)
    ps(shot % str(BASE / "caiwindao2.png").replace("'", "''"), timeout=60)
    _, wins = ps(f"""$ErrorActionPreference='Continue'
$ids = @({proc.pid}) + @(Get-CimInstance Win32_Process -Filter "ParentProcessId={proc.pid}" | ForEach-Object {{ $_.ProcessId }})
Get-Process -Id $ids -ErrorAction SilentlyContinue | ForEach-Object {{ "$($_.Id) $($_.ProcessName): $($_.MainWindowTitle)" }}""", timeout=60)
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    return [ver, logs, wins.strip()[:600]]


def _try(f):
    try:
        return f()
    except Exception as e:                  # noqa: BLE001
        return "LỖI: " + str(e)[:200]


def _assets(src):
    """Selftest: tên các file trong bản phát hành mới nhất (để chỉnh mẫu tên file)."""
    import requests
    site, repo = src.split(":", 1)
    api = "https://codeberg.org/api/v1" if site == "codeberg" else "https://api.github.com"
    try:
        if site == "codeberg":
            br = requests.get(f"{api}/repos/{repo}", timeout=20).json().get("default_branch")
            t = requests.get(f"{api}/repos/{repo}/git/trees/{br}?recursive=true", timeout=20).json()
            return [repo, br, [(x["path"], x.get("size")) for x in t.get("tree") or [] if x.get("type") == "blob"][:40]]
        js = requests.get(f"{api}/repos/{repo}/releases/latest", timeout=20, headers={"User-Agent": "WinAIO"}).json()
        return [repo, js.get("tag_name"), [a.get("name") for a in js.get("assets") or []]]
    except Exception as e:                  # noqa: BLE001
        return [repo, "LỖI " + str(e)[:150]]


def requests_head(url):
    """Selftest: link còn sống không (mã HTTP, dung lượng)."""
    import requests
    r = requests.head(url, allow_redirects=True, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    return r.status_code, int(r.headers.get("Content-Length") or 0)


def run_hidden(cmd, shell=False, timeout=None):
    """Chạy lệnh không hiện cửa sổ, trả (mã thoát, chữ in ra)."""
    if FAKE:
        time.sleep(0.6)
        return 0, f"(chạy thử) {cmd if isinstance(cmd, str) else ' '.join(cmd)}"
    try:
        p = subprocess.run(cmd, shell=shell, capture_output=True, timeout=timeout, creationflags=CREATE_NO_WINDOW,
                           stdin=subprocess.DEVNULL)   # không chờ nhập: lệnh lỡ hỏi Y/N sẽ không treo
    except subprocess.TimeoutExpired as e:          # v5.11: quá thời gian -> báo lỗi, không làm hỏng luồng đang chạy
        part = ((e.stdout or b"") + (e.stderr or b"")).decode("utf-8", "replace")
        return -1, (part.strip() + f"\n(Lệnh chạy quá {timeout} giây nên đã dừng)").strip()
    except OSError as e:                            # thiếu file chạy (máy không có winget, powershell...)
        return -1, f"Không chạy được lệnh: {e}"
    raw = (p.stdout or b"") + (p.stderr or b"")
    for enc in ("utf-8", "cp1258", "cp437"):
        try:
            out = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        out = raw.decode("utf-8", "replace")
    return p.returncode, out.strip()


_PS_EXE = str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe")
if not Path(_PS_EXE).exists():
    _PS_EXE = "powershell"                  # máy lạ: dùng theo PATH


def autotype_pw(pid, pw, wait=45, log=None):
    """v5.15: chờ hộp nhập mật khẩu của tool vừa mở (kể cả cửa sổ con / tiến trình con), điền mật khẩu rồi bấm nút OK.
    Dùng UI Automation: tìm ô nhập + nút OK / Đồng ý trong cửa sổ của đúng tiến trình đó; không thấy nút thì nhấn Enter."""
    if not IS_WIN or FAKE:
        return
    pv = pw.replace("'", "''")
    sk = "".join("{" + c + "}" if c in "+^%~(){}[]" else c for c in pw).replace("'", "''")
    code, out = ps(f"""$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type -Namespace WA -Name U -MemberDefinition @'
[DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, int m, IntPtr w, string l);
[DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, int m, IntPtr w, IntPtr l);
[DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
'@
$A = [System.Windows.Automation.AutomationElement]; $TS = [System.Windows.Automation.TreeScope]
$PC = [System.Windows.Automation.PropertyCondition]; $T = [System.Windows.Automation.Condition]::TrueCondition
$ws = New-Object -ComObject WScript.Shell
$end = [DateTime]::Now.AddSeconds({int(wait)}); $root0 = {int(pid)}; $res = 'TIMEOUT'
while ([DateTime]::Now -lt $end -and $res -eq 'TIMEOUT') {{
  $ids = @($root0) + @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$root0" -ErrorAction SilentlyContinue | ForEach-Object {{ $_.ProcessId }})
  if (-not (Get-Process -Id $ids -ErrorAction SilentlyContinue)) {{ $res = 'EXITED'; break }}
  foreach ($id in $ids) {{ try {{
    $wins = $A::RootElement.FindAll($TS::Children, (New-Object $PC($A::ProcessIdProperty, [int]$id)))
    foreach ($w in $wins) {{
      $all = @($w.FindAll($TS::Descendants, $T))
      # ô nhập: lớp Edit (AutoIt / Win32) hoặc kiểu Edit (WinForms / WPF)
      $edit = $all | Where-Object {{ $_.Current.ClassName -match '^(Edit|TEdit|WindowsForms10\\.EDIT)' -or $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Edit' }} | Select-Object -First 1
      if (-not $edit) {{ continue }}
      $ok = $all | Where-Object {{ ($_.Current.ClassName -match 'Button' -or $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Button') -and
                                  $_.Current.Name -match '(OK|Ok|Đồng ý|Đăng nhập|Xác nhận|Mở|Vào|Login|Enter)' }} | Select-Object -First 1
      Start-Sleep -Milliseconds 500
      $hw = [IntPtr]$w.Current.NativeWindowHandle; if ($hw -ne [IntPtr]::Zero) {{ [WA.U]::SetForegroundWindow($hw) | Out-Null }}
      $he = [IntPtr]$edit.Current.NativeWindowHandle
      if ($he -ne [IntPtr]::Zero) {{ [WA.U]::SendMessage($he, 0x000C, [IntPtr]::Zero, '{pv}') | Out-Null }}      # WM_SETTEXT
      else {{ try {{ $edit.SetFocus() }} catch {{}}; $ws.SendKeys('^a'); $ws.SendKeys('{sk}') }}
      Start-Sleep -Milliseconds 300
      $hb = if ($ok) {{ [IntPtr]$ok.Current.NativeWindowHandle }} else {{ [IntPtr]::Zero }}
      if ($hb -ne [IntPtr]::Zero) {{ [WA.U]::PostMessage($hb, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero) | Out-Null; $res = 'OK:' + $ok.Current.Name }}   # BM_CLICK
      else {{
        $ip = $null
        if ($ok -and $ok.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$ip)) {{ $ip.Invoke(); $res = 'OK:' + $ok.Current.Name }}
        else {{ try {{ $edit.SetFocus() }} catch {{}}; $ws.SendKeys('{{ENTER}}'); $res = 'ENTER' }}
      }}
      break
    }}
    }} catch {{}}
    if ($res -ne 'TIMEOUT') {{ break }}
  }}
  Start-Sleep -Milliseconds 400
}}
$res""", timeout=wait + 30)
    res = (out or "").strip().splitlines()[-1:] or [""]
    if log:
        r = res[0]
        log("Đã tự nhập mật khẩu và bấm " + r[3:].strip() if r.startswith("OK:") else
            "Đã tự nhập mật khẩu và nhấn Enter" if r == "ENTER" else
            "Không thấy hộp nhập mật khẩu của tool - nhập tay giúp" if r in ("TIMEOUT", "EXITED") else f"Tự nhập mật khẩu: {r[:120]}")


def ps(script, timeout=600):
    full = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; "
            "$ErrorActionPreference='Stop'; " + script)
    import base64                            # gửi lệnh dạng mã hóa: không lỗi dấu ngoặc kép, ký tự tiếng Việt
    enc = base64.b64encode(full.encode("utf-16-le")).decode("ascii")
    code, out = run_hidden([_PS_EXE, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                           timeout=timeout)
    return code, _clixml(out)


def _clixml(out):
    """-EncodedCommand trả lỗi / tiến độ dạng XML (#< CLIXML): bỏ phần đó, chỉ giữ câu báo lỗi."""
    if "#< CLIXML" not in (out or ""):
        return out
    import html
    head, _, xml = out.partition("#< CLIXML")
    msg = "".join(re.findall(r'<S S="Error">(.*?)</S>', xml, re.S))
    msg = html.unescape(msg.replace("_x000D_", "").replace("_x000A_", "\n")).strip()
    return (head.strip() + ("\n" + msg if msg else "")).strip()


def open_target(t):
    if FAKE or not IS_WIN:
        return
    os.startfile(t)                          # noqa: S606


# ================================================================= dữ liệu (SQLite + config.json)
def _fast_db(db):
    """v5.11: ghi nhanh hơn trên USB / ổ chậm (vẫn an toàn khi tool tắt đột ngột: giữ journal kiểu DELETE)."""
    try:
        db.execute("PRAGMA synchronous=NORMAL")
        db.execute("PRAGMA temp_store=MEMORY")
    except sqlite3.Error:
        pass


_HELPER_EXE = re.compile(r"^(createdump|crashpad.*|unins.*|uninstall.*|update|updater|elevate|squirrel|vc_?redist.*|dxsetup|notification_helper)$", re.I)


def main_exe(dest, stem=""):
    """Bản portable giải nén ra nhiều .exe -> chọn file chạy chính (bỏ exe phụ, ưu tiên exe nông nhất / trùng tên gói)."""
    exes = [x for x in Path(dest).rglob("*.exe")]
    if len(exes) <= 1:
        return exes[0] if exes else None
    exes = [x for x in exes if not _HELPER_EXE.match(x.stem)] or exes
    top = min(len(x.relative_to(dest).parts) for x in exes)
    exes = [x for x in exes if len(x.relative_to(dest).parts) == top]
    if len(exes) == 1:
        return exes[0]
    key = re.sub(r"[^a-z0-9]", "", stem.lower())
    hit = [x for x in exes if (k := re.sub(r"[^a-z0-9]", "", x.stem.lower())) and key.startswith(k)]
    return hit[0] if len(hit) == 1 else None


LOCAL_TABLES_SQL = """
            CREATE TABLE IF NOT EXISTS gh_cache(src TEXT PRIMARY KEY, url TEXT, tag TEXT, ts REAL);
            CREATE TABLE IF NOT EXISTS dl_cache(src TEXT PRIMARY KEY, file TEXT, size INTEGER, args TEXT, ts REAL);
            CREATE TABLE IF NOT EXISTS machines(hwid TEXT PRIMARY KEY, name TEXT, model TEXT, tag TEXT, first TEXT, last TEXT, visits INTEGER, note TEXT);
            CREATE TABLE IF NOT EXISTS machine_log(id INTEGER PRIMARY KEY, hwid TEXT, ts TEXT, kind TEXT, text TEXT);"""
LOCAL_TABLES = ("gh_cache", "dl_cache", "machines", "machine_log")      # v7.18: của riêng máy / USB này - không xuất, nhập cấu hình không ghi đè


class Store:
    """Dữ liệu nằm trong bộ nhớ cho tới khi cần lưu (tải app, sửa nút, đổi cài đặt, sao lưu).
    Lúc đó mới tạo thư mục Data kế bên file exe -> chỉ chép 1 file exe đi là dùng được."""

    def __init__(self):
        self.lock = threading.RLock()
        self.on_disk = DB_FILE.exists() or CONFIG_FILE.exists() or OLD_JSON.exists()
        self.cfg = dict(DEFAULT_CONFIG)
        self.cfg.update(load_json(CONFIG_FILE, {}))
        if not self.cfg.get("admin_hash"):
            self.cfg["admin_salt"], self.cfg["admin_hash"] = DEFAULT_PW_SALT, DEFAULT_PW_HASH
        if self.on_disk:
            DATA.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(DB_FILE) if self.on_disk else ":memory:", check_same_thread=False, timeout=15)
        self.db.row_factory = sqlite3.Row
        _fast_db(self.db)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY, name TEXT, ord INTEGER, col INTEGER, gpos INTEGER);
            CREATE TABLE IF NOT EXISTS weblinks(id INTEGER PRIMARY KEY, grp TEXT, icon TEXT, name TEXT, url TEXT, ord INTEGER);
            CREATE TABLE IF NOT EXISTS presets(id INTEGER PRIMARY KEY, name TEXT, icon TEXT, apps TEXT, tools TEXT, opts TEXT, ord INTEGER);
            CREATE TABLE IF NOT EXISTS winget_info(pkg TEXT PRIMARY KEY, ok INTEGER, ver TEXT, url TEXT, pname TEXT, checked REAL);
            CREATE TABLE IF NOT EXISTS apps(id INTEGER PRIMARY KEY, group_id INTEGER, icon TEXT, name TEXT,
                src TEXT, args TEXT, note TEXT, ord INTEGER);
            CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, ts TEXT, name TEXT, src TEXT,
                status TEXT, detail TEXT);
            CREATE TABLE IF NOT EXISTS link_check(app_id INTEGER PRIMARY KEY, src TEXT, s TEXT, why TEXT, ts REAL);
        """ + LOCAL_TABLES_SQL)
        cols_ = [r[1] for r in self.db.execute("PRAGMA table_info(groups)")]
        if "col" not in cols_:
            self.db.execute("ALTER TABLE groups ADD COLUMN col INTEGER")     # dữ liệu bản cũ: thêm cột "col"
        if "gpos" not in cols_:
            self.db.execute("ALTER TABLE groups ADD COLUMN gpos INTEGER")    # vị trí trong kiểu xếp Lưới
        self.db.commit()
        if self.on_disk:
            self.save_config()
        if OLD_JSON.exists():
            self._import_old_json()
        if not self.db.execute("SELECT COUNT(*) FROM groups").fetchone()[0]:
            self.load_defaults(persist=False)
        self._migrate()
        global GH_DB
        GH_DB = self
        if self.db.execute("SELECT 1 FROM groups WHERE col IS NULL").fetchone():
            self.auto_columns()
            self.commit(persist=False)
        if self.db.execute("SELECT 1 FROM groups WHERE gpos IS NULL").fetchone():
            self.grid_from_columns()
            self.commit(persist=False)

    def layout(self):
        """fit = tự vừa màn hình (mặc định từ v2.1.1), grid = lưới thẳng hàng, columns = cột dọc."""
        if not self.cfg.get("layout_v211"):
            return "fit"
        v = self.cfg.get("layout")
        return v if v in ("fit", "grid", "columns") else "fit"

    def grid_from_columns(self):
        """Vị trí Lưới = thứ tự đọc từ trái sang phải, trên xuống dưới của kiểu cột dọc."""
        with self.lock:
            ids = [r[0] for r in self.db.execute("SELECT id FROM groups ORDER BY ord, COALESCE(col, 0), id")]
            for k, x in enumerate(ids):
                self.db.execute("UPDATE groups SET gpos=? WHERE id=?", (k, x))

    def columns(self):
        try:
            if self.layout() == "fit" and self.cfg.get("fit_n"):
                return max(1, min(10, int(self.cfg["fit_n"])))
            return max(2, min(6, int(self.cfg.get("columns", 4))))
        except (TypeError, ValueError):
            return 4

    def auto_columns(self, all_groups=False):
        """Xếp nhóm vào các cột dọc: theo thứ tự cũ, mỗi nhóm vào cột đang ngắn nhất (giống lưới hiện ra trên màn hình)."""
        n = self.columns()
        with self.lock:
            order = "g.ord, COALESCE(g.col, 0), g.id" if all_groups else "COALESCE(g.col, 99), g.ord, g.id"
            rows = self.db.execute("SELECT g.id, g.col, (SELECT COUNT(*) FROM apps a WHERE a.group_id=g.id) FROM groups g "
                                   "ORDER BY " + order).fetchall()
            height = [0.0] * n
            cnt = [0] * n
            for gid, col, napps in rows:
                if all_groups or col is None:
                    c = min(range(n), key=lambda i: (height[i], i))
                else:
                    c = min(int(col), n - 1)
                self.db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (c, cnt[c], gid))
                cnt[c] += 1
                height[c] += 2.2 + napps          # đầu nhóm + số nút

    def _migrate(self):
        """Dữ liệu từ bản cũ: thêm nút mới của phiên bản này (chỉ 1 lần, không đụng nút đã sửa)."""
        done = set(self.cfg.get("migrated") or [])
        self.fix_dead_links()
        if getattr(self, "_pw_migrated", False):
            self.save_config(persist=False)
        if "pw57" not in done:
            # v5.7: bỏ chức năng đổi mật khẩu - mọi máy dùng chung mật khẩu Admin mặc định
            self.cfg["admin_salt"], self.cfg["admin_hash"] = DEFAULT_PW_SALT, DEFAULT_PW_HASH
            done.add("pw57")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "noclaude52" not in done:
            # v5.2: bỏ tab Claude - xóa luôn phiên đăng nhập Claude mà bản 5.0 / 5.1 đã tạo trên máy này
            if IS_WIN and not FAKE:
                la = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "WinAIO"
                shutil.rmtree(la / "Claude", ignore_errors=True)
                try:
                    (la / "Claude (Win AIO).lnk").unlink(missing_ok=True)
                except OSError:
                    pass
            done.add("noclaude52")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "skin48" not in done:
            # v4.8: bỏ giao diện Robot AI - mọi máy về Mặc định · Sáng
            self.cfg["skin"], self.cfg["theme"] = "default", "light"
            done.update({"skin47", "skin48"})
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "notes217" not in done:
            self.db.execute("UPDATE apps SET note='' WHERE src LIKE 'winget:%' AND note IN "
                            "('Bản portable, giải nén rồi chạy', 'Mở trang tải EVKey', 'Mở trang tải')")
            self.commit(persist=False)
            done.add("notes217")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "web" not in done:
            if not self.db.execute("SELECT 1 FROM weblinks").fetchone():
                for i, (g, ic, n, u) in enumerate(DEFAULT_WEB):
                    self.db.execute("INSERT INTO weblinks(grp, icon, name, url, ord) VALUES(?,?,?,?,?)", (g, ic, n, u, i))
                self.commit(persist=False)
            done.add("web")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "presets" not in done:
            if not self.db.execute("SELECT 1 FROM presets").fetchone():
                for i, (n, ic, apps, tools, opts) in enumerate(DEFAULT_PRESETS):
                    self.db.execute("INSERT INTO presets(name, icon, apps, tools, opts, ord) VALUES(?,?,?,?,?,?)",
                                    (n, ic, json.dumps(apps, ensure_ascii=False), json.dumps(tools), json.dumps(opts), i))
                self.commit(persist=False)
            done.add("presets")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v32" not in done:
            has = lambda src: self.db.execute("SELECT 1 FROM apps WHERE src=?", (src,)).fetchone()     # noqa: E731
            if not any(has(a[2]) for a in UNINSTALLER[1] if a is not HIBIT):
                pos = self.db.execute("SELECT COALESCE(MAX(gpos),0)+1, COALESCE(MAX(ord),0)+1 FROM groups").fetchone()
                col = self.db.execute("SELECT col FROM groups GROUP BY col ORDER BY COUNT(*), col LIMIT 1").fetchone()
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)",
                                      (UNINSTALLER[0], pos[1], col[0] if col else 0, pos[0])).lastrowid
                for i, a in enumerate(UNINSTALLER[1]):
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (gid,) + a + (i,))
            if not has(PICVIEW[2]):
                g = self.db.execute("SELECT id FROM groups WHERE name LIKE 'ĐA PHƯƠNG TIỆN%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + PICVIEW + (-1,))
            self.commit(persist=False)
            done.add("v32")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v44" not in done:
            # Transub-Player: đổi từ bộ cài sang bản portable (.zip)
            self.db.execute("UPDATE apps SET src=?, note=? WHERE src=?", (TRANSUB[2], TRANSUB[4], TRANSUB_OLD))
            self.commit(persist=False)
            done.add("v44")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v40" not in done:
            # nhóm TTS & SUB: đặt ngay dưới nhóm TIỆN ÍCH, chuyển CIT Voice / Subtitle Translator sang, thêm LaziBook, VieNeu-TTS
            if not self.db.execute("SELECT 1 FROM groups WHERE name=?", (TTS_SUB[0],)).fetchone():
                ti = self.db.execute("SELECT col, ord FROM groups WHERE name LIKE 'TIỆN ÍCH%' ORDER BY id LIMIT 1").fetchone()
                col, o = (ti[0], ti[1] + 1) if ti else (self.db.execute("SELECT COALESCE(MAX(col),0) FROM groups").fetchone()[0], 999)
                self.db.execute("UPDATE groups SET ord=ord+1 WHERE col=? AND ord>=?", (col, o))
                gp = self.db.execute("SELECT COALESCE(MAX(gpos),0)+1 FROM groups").fetchone()[0]
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (TTS_SUB[0], o, col, gp)).lastrowid
                for i, a in enumerate(TTS_SUB[1]):
                    if self.db.execute("SELECT 1 FROM apps WHERE src=?", (a[2],)).fetchone():
                        self.db.execute("UPDATE apps SET group_id=?, ord=? WHERE src=?", (gid, i, a[2]))
                    else:
                        self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (gid,) + a + (i,))
                self.commit(persist=False)
            done.add("v40")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v39" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src=?", (TRANSUB[2],)).fetchone():
                g = self.db.execute("SELECT id FROM groups WHERE name LIKE 'ĐA PHƯƠNG TIỆN%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    o = self.db.execute("SELECT COALESCE(MAX(ord),0)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + TRANSUB + (o,))
                    self.commit(persist=False)
            done.add("v39")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v36" not in done:
            # 3uTools chuyển sang tab Kho iOS; HiBit Uninstaller về nhóm UNINSTALLER TOOL
            self.db.execute("DELETE FROM apps WHERE src=?", (TOOLS_3U[2],))
            g = self.db.execute("SELECT id FROM groups WHERE name=? ORDER BY id LIMIT 1", (UNINSTALLER[0],)).fetchone()
            if g:
                if self.db.execute("SELECT 1 FROM apps WHERE group_id=? AND src=?", (g[0], HIBIT[2])).fetchone():
                    self.db.execute("DELETE FROM apps WHERE src=? AND group_id<>?", (HIBIT[2], g[0]))
                else:
                    self.db.execute("UPDATE apps SET group_id=?, ord=-1 WHERE src=?", (g[0], HIBIT[2]))
            self.commit(persist=False)
            done.update({"v35", "v36"})
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v31" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src=?", (VANPHONG[2],)).fetchone():
                g = self.db.execute("SELECT group_id FROM apps WHERE src LIKE 'office:%' LIMIT 1").fetchone() or \
                    self.db.execute("SELECT id FROM groups WHERE name LIKE 'VĂN PHÒNG%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    o = self.db.execute("SELECT COALESCE(MAX(ord),0)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + VANPHONG + (o,))
                    self.commit(persist=False)
            done.add("v31")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v28" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src=?", (CAIWINDAO[2],)).fetchone():
                g = self.db.execute("SELECT id FROM groups WHERE name LIKE 'TIỆN ÍCH%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    o = self.db.execute("SELECT COALESCE(MAX(ord),0)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + CAIWINDAO + (o,))
                    self.commit(persist=False)
            done.add("v28")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v223" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src=?", (ONLYOFFICE[2],)).fetchone():
                g = self.db.execute("SELECT id FROM groups WHERE name LIKE 'VĂN PHÒNG%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    o = self.db.execute("SELECT COALESCE(MAX(ord),0)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (g[0],) + ONLYOFFICE + (o,))
                    self.commit(persist=False)
            done.add("v223")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v219" not in done:
            def has(src):
                return self.db.execute("SELECT 1 FROM apps WHERE src=?", (src,)).fetchone()
            if not has(WHATSAPP[2]):
                g = self.db.execute("SELECT id FROM groups WHERE name LIKE 'NHẮN TIN%' ORDER BY id LIMIT 1").fetchone()
                if g:
                    o = self.db.execute("SELECT COALESCE(MAX(ord),0)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (g[0],) + WHATSAPP + (o,))
            if not any(has(a[2]) for a in ARTCRAFT[1]):
                pos = self.db.execute("SELECT COALESCE(MAX(gpos),0)+1, COALESCE(MAX(ord),0)+1 FROM groups").fetchone()
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (ARTCRAFT[0], pos[1], 0, pos[0])).lastrowid
                for i, a in enumerate(ARTCRAFT[1]):
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (gid,) + a + (i,))
            self.commit(persist=False)
            done.add("v219")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "kho" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src LIKE 'open:%fshare.vn%' OR src LIKE 'open:%drive.google.com%'").fetchone():
                self.db.execute("UPDATE groups SET gpos=COALESCE(gpos,0)+1")
                self.db.execute("UPDATE groups SET ord=ord+1 WHERE col=0")
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", ("KHO PHẦN MỀM", 0, 0, 0)).lastrowid
                kho = next(g[2] for g in DEFAULT_GROUPS if g[0] == "KHO PHẦN MỀM")
                for i, (icon, name, src, args, note) in enumerate(kho):
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (gid, icon, name, src, args, note, i))
                self.commit(persist=False)
            done.add("kho")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "office" not in done:
            if not self.db.execute("SELECT 1 FROM apps WHERE src LIKE 'office:%'").fetchone():
                g = (self.db.execute("SELECT id FROM groups WHERE name LIKE '%VĂN PHÒNG%' ORDER BY ord LIMIT 1").fetchone()
                     or self.db.execute("SELECT id FROM groups ORDER BY ord LIMIT 1").fetchone())
                if g:
                    self.db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=?", (g[0],))
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,0)",
                                    (g[0], "🏢", "MS Office", "office:", "", "Cài Office 2016 / 2019 / 2021 / 2024 / 365 chính chủ từ Microsoft (Online hoặc Offline)"))
                    self.commit(persist=False)
            done.add("office")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "office53" not in done:
            self._office53()
            done.add("office53")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "active512" not in done:
            # v5.12: nhóm ACTIVE thêm nút MS Office MacOS (chưa có link - Admin tự thêm)
            g = self.db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))='ACTIVE' ORDER BY id LIMIT 1").fetchone()
            if g and not self.db.execute("SELECT 1 FROM apps WHERE name='MS Office MacOS'").fetchone():
                n = self.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                (g[0], "🔑", "MS Office MacOS", "", "", "Admin bấm ✎ để thêm link", n))
                self.commit(persist=False)
            done.add("active512")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v514" not in done:
            # v5.14: UNINSTALLER bỏ 360 Total Security Remover + WPS Office Utility & Cleaner, thêm Total Cleaner;
            #        Tiện ích cài Win dạo mở xong tự nhập mật khẩu
            db = self.db
            db.execute("DELETE FROM apps WHERE src LIKE 'codeberg:yansuogaming/360totalremove%' OR src LIKE 'codeberg:yansuogaming/wps-utility%'")
            g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (UNINSTALLER[0],)).fetchone()
            if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (TOTAL_CLEANER[2],)).fetchone():
                n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + TOTAL_CLEANER + (n,))
            db.execute("UPDATE apps SET args=?, note=? WHERE src=? AND COALESCE(args,'')=''", (CAIWINDAO[3], CAIWINDAO[4], CAIWINDAO[2]))
            self.commit(persist=False)
            done.add("v514")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "v515" not in done:
            # v5.15: UNINSTALLER TOOL thêm Office Macro Cleaner
            g = self.db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (UNINSTALLER[0],)).fetchone()
            if g and not self.db.execute("SELECT 1 FROM apps WHERE src=?", (MACRO_CLEANER[2],)).fetchone():
                n = self.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + MACRO_CLEANER + (n,))
                self.commit(persist=False)
            done.add("v515")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t519a" not in done:
            # bản TEST (sau v5.19): Tiện ích văn phòng AIO, Transub build-7, PdfCraft, nhóm ĐỒ HỌA - ẢNH và AVL, app GitHub mới
            with self.lock:
                self._t519a()
                self.commit(persist=False)
            done.add("t519a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60a" not in done:
            # bản TEST v6.0: đổi tên nhóm TTS & SUB, sắp lại; Tiện ích cài Win dạo -> MICROSOFT OFFICE; nhóm ĐỒ HỌA - ẢNH thêm nút
            with self.lock:
                self._t60a()
                self.commit(persist=False)
            done.add("t60a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60b" not in done:
            # bản TEST v6.0: nút AI FaceSwap (ảnh, video), MASTER lên đầu nhóm ACTIVE, xếp nhóm theo hình mẫu mới
            with self.lock:
                self._t60b()
                self.commit(persist=False)
            done.add("t60b")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60c" not in done:
            # bản TEST v6.0: nhóm TIỆN ÍCH thêm nút Internet Download Manager (ngay sau Mister Download Manager)
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))='TIỆN ÍCH' ORDER BY id LIMIT 1").fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (IDM_DRIVE[2],)).fetchone():
                    m = db.execute("SELECT ord FROM apps WHERE group_id=? AND src=?", (g[0], MDM[2])).fetchone()
                    pos = (m[0] + 1) if m else db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=? AND ord>=?", (g[0], pos))
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + IDM_DRIVE + (pos,))
                self.commit(persist=False)
            done.add("t60c")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60d" not in done:
            # bản TEST v6.0: nút Dịch Manga (MangaForge) cuối nhóm EDIT VIDEO / SUB / TTS
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (TTS_GROUP.upper(),)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (MANGA_DICH[2],)).fetchone():
                    n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + MANGA_DICH + (n,))
                self.commit(persist=False)
            done.add("t60d")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60e" not in done:
            # bản TEST v6.0: EDIT VIDEO thêm Dịch Book & Sub, MKVToolNix, HardSub OCR; TIỆN ÍCH thêm Tool test Laptop/PC; ĐA PHƯƠNG TIỆN thêm PotPlayer
            with self.lock:
                db = self.db
                for gname, apps in ((TTS_GROUP, (DICHSUB, MKVTOOLNIX, HARDSUB)), ("TIỆN ÍCH", (TESTPC,)), ("ĐA PHƯƠNG TIỆN", (POTPLAYER,))):
                    g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (gname.upper(),)).fetchone()
                    for a in apps:
                        if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (a[2],)).fetchone():
                            n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                            db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + a + (n,))
                self.commit(persist=False)
            done.add("t60e")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t60f" not in done:
            # bản TEST v6.0: TIỆN ÍCH thêm EasyDrv7 ngay sau Snappy Driver Installer
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))='TIỆN ÍCH' ORDER BY id LIMIT 1").fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (EASYDRV[2],)).fetchone():
                    m = db.execute("SELECT ord FROM apps WHERE group_id=? AND src LIKE 'winget:GlennDelahoy.SnappyDriverInstaller%'", (g[0],)).fetchone()
                    pos = (m[0] + 1) if m else db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=? AND ord>=?", (g[0], pos))
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + EASYDRV + (pos,))
                self.commit(persist=False)
            done.add("t60f")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t61a" not in done:
            # bản TEST v6.1: nút NSFW Image Studio trỏ sang file cài mới nhúng trong tool
            with self.lock:
                self.db.execute("UPDATE apps SET src=? WHERE src LIKE 'embed:NSFWImageStudio-%'", (NSFW[2],))
                self.commit(persist=False)
            done.add("t61a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t61b" not in done:
            # bản TEST v6.1: HỖ TRỢ TỪ XA thêm nút Bật màn hình đen máy khách (Maintenance Curtain)
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("HỖ TRỢ TỪ XA",)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (CURTAIN[2],)).fetchone():
                    n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + CURTAIN + (n,))
                self.commit(persist=False)
            done.add("t61b")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t62a" not in done:
            # bản TEST v6.2: NHẮN TIN - HỌP thêm MChat lên đầu; nhóm POWERSHELL (4 nút lệnh tự nhập) trong tab Active & Kho
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("NHẮN TIN - HỌP",)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (MCHAT[2],)).fetchone():
                    db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=?", (g[0],))
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + MCHAT + (0,))
                if not db.execute("SELECT 1 FROM groups WHERE UPPER(TRIM(name))=?", (PS_GROUP,)).fetchone():
                    o = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM groups WHERE col=0").fetchone()[0]
                    gp = db.execute("SELECT COALESCE(MAX(gpos),-1)+1 FROM groups").fetchone()[0]
                    gid = db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (PS_GROUP, o, 0, gp)).lastrowid
                    for i, a in enumerate(PS_BTNS):
                        db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (gid,) + a + (i,))
                self.commit(persist=False)
            done.add("t62a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t62b" not in done:
            # bản TEST v6.2: DOWNLOAD thêm Manga Downloader; HỖ TRỢ TỪ XA thêm RustDesk ngay dưới AnyDesk
            with self.lock:
                db = self.db
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("DOWNLOAD",)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (MANGADL[2],)).fetchone():
                    n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + MANGADL + (n,))
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("HỖ TRỢ TỪ XA",)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (RUSTDESK[2],)).fetchone():
                    any_ = db.execute("SELECT ord FROM apps WHERE group_id=? AND src LIKE 'winget:AnyDesk%' LIMIT 1", (g[0],)).fetchone()
                    pos = (any_[0] + 1) if any_ else db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=? AND ord>=?", (g[0], pos))
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + RUSTDESK + (pos,))
                self.commit(persist=False)
            done.add("t62b")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t63a" not in done:
            # bản TEST v6.3: điền nguồn cho 2 nút CIT-PDF (bản portable x64 trên GitHub) và CapCut (winget, bản mới nhất)
            with self.lock:
                for nm, src, note in (("CIT-PDF", CITPDF_SRC, "Đọc, sửa, gộp, tách PDF - bản portable x64 (Cuongyd196/cit-pdf)"),
                                      ("CAPCUT", CAPCUT_SRC, "CapCut PC - trình dựng video của ByteDance")):
                    self.db.execute("UPDATE apps SET src=?, note=CASE WHEN TRIM(COALESCE(note,''))='' THEN ? ELSE note END "
                                    "WHERE UPPER(TRIM(name))=? AND TRIM(COALESCE(src,''))=''", (src, note, nm))
                self.commit(persist=False)
            done.add("t63a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t717a" not in done:
            # v7.17: Office Macro Cleaner dùng link tải thẳng file v2.1 Portable trên Codeberg, pass giải nén 123
            with self.lock:
                self.db.execute("UPDATE apps SET src=?, args=? WHERE src LIKE ? OR src LIKE ?",
                                (MACRO_CLEANER[2], MACRO_CLEANER[3], MACRO_CLEANER_OLD + "%", "%codeberg.org/yansuogaming/docm-remove%"))
                self.commit(persist=False)
            done.add("t717a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t719a" not in done:
            # v7.19: NSFW Image Studio dùng file cài v5.1 nhúng trong tool (thay v4.9)
            with self.lock:
                self.db.execute("UPDATE apps SET src=? WHERE src LIKE 'embed:NSFWImageStudio-%'", (NSFW[2],))
                self.commit(persist=False)
            done.add("t719a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t716a" not in done:
            # v7.16: NSFW Image Studio dùng file cài v4.9 nhúng trong tool (thay v4.8)
            with self.lock:
                self.db.execute("UPDATE apps SET src=? WHERE src LIKE 'embed:NSFWImageStudio-%'", (NSFW[2],))
                self.commit(persist=False)
            done.add("t716a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t65a" not in done:
            # v6.5: NSFW Image Studio dùng file cài v4.8 nhúng trong tool; TIỆN ÍCH thêm Hoàng Phát 360 - Tool so sánh giá
            with self.lock:
                db = self.db
                db.execute("UPDATE apps SET src=? WHERE src LIKE 'embed:NSFWImageStudio-%'", (NSFW[2],))
                g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("TIỆN ÍCH",)).fetchone()
                if g and not db.execute("SELECT 1 FROM apps WHERE src=?", (QUETGIA[2],)).fetchone():
                    n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + QUETGIA + (n,))
                self.commit(persist=False)
            done.add("t65a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t66a" not in done:
            # v6.6: đổi tên nút "Hoàng Phát 360 - Tool so sánh giá" -> "HP360 - Tool so sánh giá"
            with self.lock:
                self.db.execute("UPDATE apps SET name=? WHERE src=? OR name=?", (QUETGIA[1], QUETGIA[2], "Hoàng Phát 360 - Tool so sánh giá"))
                self.commit(persist=False)
            done.add("t66a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t711b" not in done:
            # v7.12: Tool Test Laptop (TIỆN ÍCH) + Tool Test for Win (tab Test máy WIN) dùng link Drive mới, pass giải nén hp360
            with self.lock:
                self.db.execute("UPDATE apps SET src=?, args=? WHERE src=? OR src LIKE ?", (TESTPC[2], TESTPC[3], TESTPC_OLD, "%1kh5Zrgz54Nk6Rl4EeauJURbI8qLPiv_e%"))
                self.commit(persist=False)
            done.add("t711b")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t79a" not in done:
            # v7.9: TIỆN ÍCH thêm LocalSend ngay dưới Everything; ARTCRAFT OFFICE thêm Artcraft Launcher lên đầu
            with self.lock:
                db = self.db

                def put(app, group, after_src=None, first=False):
                    if db.execute("SELECT 1 FROM apps WHERE src=?", (app[2],)).fetchone():
                        return
                    g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (group,)).fetchone()
                    if not g:
                        return
                    if first:
                        pos = 0
                    else:
                        r = db.execute("SELECT ord FROM apps WHERE group_id=? AND (src=? OR name=?) LIMIT 1", (g[0], after_src, "Everything")).fetchone()
                        pos = r[0] + 1 if r else db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("UPDATE apps SET ord=ord+1 WHERE group_id=? AND ord>=?", (g[0], pos))
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + app + (pos,))
                put(LOCALSEND, "TIỆN ÍCH", "winget:voidtools.Everything")
                put(ARTCRAFT_L, "ARTCRAFT OFFICE", first=True)
                self.commit(persist=False)
            done.add("t79a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "t73a" not in done:
            # v7.3: HỖ TRỢ TỪ XA: bỏ nút "Bật màn hình đen máy khách" (đã có tab riêng trong Nguồn & Ổ USB), thay bằng Google Chrome Remote Desktop
            with self.lock:
                db = self.db
                if not db.execute("SELECT 1 FROM apps WHERE src=?", (CRD[2],)).fetchone():
                    old = db.execute("SELECT id, group_id, ord FROM apps WHERE src=? OR name=? LIMIT 1", (CURTAIN[2], CURTAIN[1])).fetchone()
                    if old:
                        db.execute("UPDATE apps SET icon=?, name=?, src=?, args=?, note=? WHERE id=?", CRD + (old[0],))
                    else:
                        g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("HỖ TRỢ TỪ XA",)).fetchone()
                        if g:
                            n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                            db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + CRD + (n,))
                db.execute("DELETE FROM apps WHERE src=?", (CURTAIN[2],))
                self.commit(persist=False)
            done.add("t73a")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)
        if "layout510" not in done:
            # v5.10: vị trí nhóm theo hình mẫu (5 cột)
            with self.lock:
                self._apply_layout510()
                self.commit(persist=False)
            done.add("layout510")
            self.cfg["migrated"] = sorted(done)
            self.save_config(persist=False)

    def _t519a(self):
        db = self.db
        db.execute("UPDATE apps SET src=?, note=? WHERE src=?", (VANPHONG[2], VANPHONG[4], VANPHONG_OLD))
        db.execute("UPDATE apps SET src=? WHERE src=?", (TRANSUB[2], TRANSUB_LATEST))

        def grp(name):
            g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (name.upper(),)).fetchone()
            return g[0] if g else db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (name, 999, 0, 999)).lastrowid

        def add(gname, app):
            if db.execute("SELECT 1 FROM apps WHERE src=?", (app[2],)).fetchone():
                return
            gid = grp(gname)
            n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (gid,)).fetchone()[0]
            db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (gid,) + tuple(app) + (n,))

        add(ARTCRAFT[0] if db.execute("SELECT 1 FROM groups WHERE name=?", (ARTCRAFT[0],)).fetchone() else "ARTCRAFT OFFICE", PDFCRAFT)
        add("ĐA PHƯƠNG TIỆN", CONCAT)
        for a in (VIFASTTTS, CAPCAP, PYVIDEOTRANS):
            add("TTS & SUB", a)
        add("TIỆN ÍCH", MDM)
        for a in (PHOTOCRAFT, PATCHY, MANGAFORGE):
            add(GFX_GROUP, a)
        for a in AVL_TOOLS[1]:
            add(AVL_TOOLS[0], a)
        self._apply_layout510()

    def _t60a(self):
        db = self.db

        def grp(name):
            g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (name.upper(),)).fetchone()
            return g[0] if g else db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (name, 999, 0, 999)).lastrowid

        old = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))='TTS & SUB' ORDER BY id LIMIT 1").fetchone()
        if old and not db.execute("SELECT 1 FROM groups WHERE UPPER(TRIM(name))=?", (TTS_GROUP.upper(),)).fetchone():
            db.execute("UPDATE groups SET name=? WHERE id=?", (TTS_GROUP, old[0]))
        db.execute("DELETE FROM apps WHERE src=?", (MANGAFORGE[2],))
        db.execute("UPDATE apps SET name='360 Security Remove' WHERE name='360 Security Uninstaller Tool'")

        def place(gname, apps):
            """Đưa các nút vào nhóm theo đúng thứ tự (nút đã có thì chuyển nhóm, chưa có thì thêm); nút khác của nhóm xếp sau."""
            gid = grp(gname)
            ids = []
            for a in apps:
                r = db.execute("SELECT id FROM apps WHERE src=? ORDER BY id LIMIT 1", (a[2],)).fetchone() if a[2] else \
                    db.execute("SELECT id FROM apps WHERE name=? ORDER BY id LIMIT 1", (a[1],)).fetchone()
                if r:
                    db.execute("UPDATE apps SET group_id=? WHERE id=?", (gid, r[0]))
                    ids.append(r[0])
                else:
                    ids.append(db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,0)", (gid,) + tuple(a)).lastrowid)
            rest = [r[0] for r in db.execute("SELECT id FROM apps WHERE group_id=? ORDER BY ord, id", (gid,)) if r[0] not in ids]
            for i, aid in enumerate(ids + rest):
                db.execute("UPDATE apps SET ord=? WHERE id=?", (i, aid))

        place(TTS_GROUP, [CONCAT, CAPCAP, PYVIDEOTRANS, SUBTR, LAZIBOOK, VIFASTTTS, VIENEU, CIT])
        place(GFX_GROUP, [PICVIEW, PHOTOSHOP, PHOTOCRAFT, PATCHY, STABILITY, NSFW])
        place("MICROSOFT OFFICE", [("🏢", "MS Office", "office:", "", ""), VANPHONG, CAIWINDAO])
        self._apply_layout510()

    def _t60b(self):
        db = self.db
        g = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", (GFX_GROUP.upper(),)).fetchone()
        if g:
            for a in (FACESWAP, FACESWAP_V):
                if not db.execute("SELECT 1 FROM apps WHERE src=?", (a[2],)).fetchone():
                    n = db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                    db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)", (g[0],) + a + (n,))
        act = db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))='ACTIVE' ORDER BY id LIMIT 1").fetchone()
        if act:                                  # nút MASTER (nếu có) lên đầu nhóm ACTIVE, các nút khác giữ thứ tự
            rows = [r[0] for r in db.execute("SELECT id FROM apps WHERE group_id=? ORDER BY (UPPER(TRIM(name))='MASTER') DESC, ord, id", (act[0],))]
            for i, aid in enumerate(rows):
                db.execute("UPDATE apps SET ord=? WHERE id=?", (i, aid))
        self._apply_layout510()

    def _office53(self):
        """v5.3: bỏ WPS Office; nhóm MICROSOFT OFFICE (MS Office, Tiện ích văn phòng) và OFFICE (LibreOffice, OnlyOffice);
        thứ tự trên xuống: MICROSOFT OFFICE, ARTCRAFT OFFICE, OFFICE, VĂN PHÒNG - PDF."""
        db = self.db
        db.execute("DELETE FROM apps WHERE src='winget:Kingsoft.WPSOffice'")
        db.execute("UPDATE apps SET name='OnlyOffice' WHERE src=? AND name='ONLYOFFICE'", (ONLYOFFICE[2],))
        vp = db.execute("SELECT id, col FROM groups WHERE name LIKE 'VĂN PHÒNG%' ORDER BY id LIMIT 1").fetchone()
        col = vp[1] if vp else 2

        def grp(name):
            g = db.execute("SELECT id FROM groups WHERE name=? ORDER BY id LIMIT 1", (name,)).fetchone()
            return g[0] if g else db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (name, 999, col, 999)).lastrowid

        ms, off = grp("MICROSOFT OFFICE"), grp("OFFICE")
        for gid, srcs in ((ms, ["office:", VANPHONG[2]]), (off, ["winget:TheDocumentFoundation.LibreOffice", ONLYOFFICE[2]])):
            for i, src in enumerate(srcs):
                q = "src LIKE 'office:%'" if src == "office:" else "src=?"
                db.execute(f"UPDATE apps SET group_id=?, ord=? WHERE {q}", (gid, i) if src == "office:" else (gid, i, src))
        art = db.execute("SELECT id FROM groups WHERE name=? ORDER BY id LIMIT 1", (ARTCRAFT[0],)).fetchone() or \
            db.execute("SELECT id FROM groups WHERE name LIKE 'ARTCRAFT%' ORDER BY id LIMIT 1").fetchone()
        seq = [ms] + ([art[0]] if art else []) + [off] + ([vp[0]] if vp else [])
        for key in ("col", "gpos"):             # xếp lại trong cột (kiểu Cột dọc) và thứ tự chung (kiểu Lưới / Tự vừa)
            if key == "col":
                rows = [r[0] for r in db.execute("SELECT id FROM groups WHERE col=? OR id IN (%s) ORDER BY ord, id" % ",".join("?" * len(seq)), (col, *seq))]
            else:
                rows = [r[0] for r in db.execute("SELECT id FROM groups ORDER BY gpos, id")]
            pos = min(rows.index(g) for g in seq if g in rows)
            rest = [g for g in rows if g not in seq]
            pos = len([g for g in rows[:pos] if g not in seq])
            new = rest[:pos] + seq + rest[pos:]
            for i, g in enumerate(new):
                if key == "col":
                    db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (col, i, g))
                else:
                    db.execute("UPDATE groups SET gpos=? WHERE id=?", (i, g))
        self.commit(persist=False)

    def fix_dead_links(self):
        with self.lock:
            n = 0
            for aid, src in self.db.execute("SELECT id, src FROM apps").fetchall():
                new = fix_src(src)
                if new != src:            # đổi sang winget -> bỏ tham số cài cũ (/S, /quiet...) vì winget tự cài im lặng
                    self.db.execute("UPDATE apps SET src=?, args='' WHERE id=?", (new, aid))
                    n += 1
            if n:
                self.commit(persist=self.on_disk)
            return n

    def ensure_disk(self):
        """Tạo thư mục Data + chép dữ liệu đang ở bộ nhớ xuống file (chỉ 1 lần)."""
        with self.lock:
            if self.on_disk:
                return
            DATA.mkdir(parents=True, exist_ok=True)
            disk = sqlite3.connect(str(DB_FILE), check_same_thread=False, timeout=15)
            _fast_db(disk)
            self.db.commit()
            self.db.backup(disk)
            self.db.close()
            disk.row_factory = sqlite3.Row
            self.db = disk
            self.on_disk = True
            save_json(CONFIG_FILE, self.cfg)

    def commit(self, persist=True):
        with self.lock:
            if persist:
                self.ensure_disk()
            self.db.commit()

    def save_config(self, persist=True):
        if persist:
            self.ensure_disk()
        if self.on_disk:
            save_json(CONFIG_FILE, self.cfg)

    # ---- nhập file JSON cũ (bản xuất / dữ liệu cũ), giữ bản sao
    def _import_old_json(self):
        data = load_json(OLD_JSON, None)
        if isinstance(data, dict) and isinstance(data.get("groups"), list):
            self.import_data(data)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        shutil.move(str(OLD_JSON), str(BACKUP_DIR / f"apps_da_nhap_{dt.datetime.now():%Y%m%d_%H%M%S}.json"))

    def load_defaults(self, persist=True):
        with self.lock:
            self.db.execute("DELETE FROM apps")
            self.db.execute("DELETE FROM groups")
            per_col = {}
            for gi, (gname, col, apps) in enumerate(DEFAULT_GROUPS):
                o = per_col.get(col, 0)
                per_col[col] = o + 1
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)",
                                      (gname, o, col, DEFAULT_GPOS.get(gname, gi))).lastrowid
                for ai, (icon, name, src, args, note) in enumerate(apps):
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (gid, icon, name, src, args, note, ai))
            self.cfg["fit_n"] = DEFAULT_FIT_N          # Tự vừa màn hình: 5 cột như cách đã sắp
            self._apply_layout510()
            self.commit(persist)

    def _apply_layout510(self):
        """Xếp nhóm đúng vị trí LAYOUT_510 (5 cột). Nhóm tự thêm (không có trong danh sách) xếp cuối cột đang ít nhóm nhất."""
        rows = self.db.execute("SELECT id, name FROM groups ORDER BY col, ord, id").fetchall()
        name2col = {n: (ci, k) for ci, col in enumerate(LAYOUT_510) for k, n in enumerate(col)}
        cols = [[] for _ in LAYOUT_510]
        extra = []
        for gid, name in rows:
            key = (name or "").strip().upper()
            if key in name2col:
                cols[name2col[key][0]].append((name2col[key][1], gid))
            else:
                extra.append(gid)
        cols = [[g for _, g in sorted(c)] for c in cols]
        for gid in extra:
            min(cols, key=len).append(gid)
        pos = 0
        for ci, c in enumerate(cols):
            for k, gid in enumerate(c):
                self.db.execute("UPDATE groups SET col=?, ord=?, gpos=? WHERE id=?", (ci, k, pos, gid))
                pos += 1
        self.cfg["layout"], self.cfg["fit_n"] = "fit", len(LAYOUT_510)

    def export_data(self):
        out = []
        for g in self.groups():
            out.append({"name": g["name"], "col": g.get("col"), "pos": g.get("gpos"), "apps": [{k: a[k] for k in ("icon", "name", "src", "args", "note")} for a in g["apps"]]})
        web = [{k: w[k] for k in ("grp", "icon", "name", "url")} for w in self.web_list()]
        pre = [{k: p[k] for k in ("name", "icon", "apps", "tools", "opts")} for p in self.preset_list()]
        return {"app": APP_TITLE, "version": APP_VERSION, "exported": now(), "groups": out, "web": web, "presets": pre}

    def web_list(self):
        with self.lock:
            return [dict(r) for r in self.db.execute("SELECT * FROM weblinks ORDER BY ord, id")]

    def preset_list(self):
        out = []
        with self.lock:
            for r in self.db.execute("SELECT * FROM presets ORDER BY ord, id"):
                d = dict(r)
                for k, dflt in (("apps", []), ("tools", []), ("opts", {})):
                    try:
                        d[k] = json.loads(d[k] or "null") or dflt
                    except ValueError:
                        d[k] = dflt
                out.append(d)
        return out

    def import_data(self, data):
        with self.lock:
            if isinstance(data.get("presets"), list):
                self.db.execute("DELETE FROM presets")
                for i, p in enumerate(data["presets"]):
                    self.db.execute("INSERT INTO presets(name, icon, apps, tools, opts, ord) VALUES(?,?,?,?,?,?)",
                                    (str(p.get("name", "Hồ sơ")), str(p.get("icon", "📋")), json.dumps(p.get("apps") or [], ensure_ascii=False),
                                     json.dumps(p.get("tools") or []), json.dumps(p.get("opts") or {}), i))
            if isinstance(data.get("web"), list):
                self.db.execute("DELETE FROM weblinks")
                for i, w in enumerate(data["web"]):
                    self.db.execute("INSERT INTO weblinks(grp, icon, name, url, ord) VALUES(?,?,?,?,?)",
                                    (str(w.get("grp", "")), str(w.get("icon", "")), str(w.get("name", "")), str(w.get("url", "")), i))
            self.db.execute("DELETE FROM apps")
            self.db.execute("DELETE FROM groups")
            for gi, g in enumerate(data.get("groups") or []):
                col = g.get("col")
                pos = g.get("pos")
                gid = self.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)",
                                      (str(g.get("name", "NHÓM")), gi, int(col) if isinstance(col, int) else None,
                                       int(pos) if isinstance(pos, int) else gi)).lastrowid
                for ai, a in enumerate(g.get("apps") or []):
                    self.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (gid, a.get("icon", ""), a.get("name", "Nút mới"), fix_src(a.get("src", "")), a.get("args", ""),
                                     a.get("note", ""), ai))
            self.auto_columns()
            self.commit()

    def groups(self):
        with self.lock:
            order = "gpos, id" if self.layout() == "grid" else "col, ord, id"
            gs = [dict(r) for r in self.db.execute("SELECT * FROM groups ORDER BY " + order)]
            apps = [dict(r) for r in self.db.execute("SELECT * FROM apps ORDER BY ord, id")]
            wi = {r["pkg"].lower(): dict(r) for r in self.db.execute("SELECT * FROM winget_info")}
        for g in gs:
            g["apps"] = []
            for a in apps:
                if a["group_id"] != g["id"]:
                    continue
                a = dict(a, kind=src_kind(a["src"]))
                if a["kind"] == "winget":
                    w = wi.get(a["src"].split(":", 1)[1].strip().lower())
                    if w:
                        a["wg"] = {"ok": w["ok"], "ver": w["ver"] or ""}
                g["apps"].append(a)
        return gs

    def wg_get(self, pkg):
        with self.lock:
            r = self.db.execute("SELECT * FROM winget_info WHERE pkg=? COLLATE NOCASE", (pkg,)).fetchone()
        return dict(r) if r else None

    def wg_put(self, pkg, ok, ver="", url="", pname=""):
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO winget_info(pkg, ok, ver, url, pname, checked) VALUES(?,?,?,?,?,?)",
                            (pkg, int(ok), ver, url, pname, time.time()))
            self.commit(persist=self.on_disk)

    def app(self, aid):
        with self.lock:
            r = self.db.execute("SELECT * FROM apps WHERE id=?", (aid,)).fetchone()
        return dict(r) if r else None

    def add_history(self, name, src, status, detail=""):
        with self.lock:
            self.db.execute("INSERT INTO history(ts, name, src, status, detail) VALUES(?,?,?,?,?)",
                            (now(), name, src, status, detail[:2000]))
            self.commit(persist=False)
            self.hist_ver = getattr(self, "hist_ver", 0) + 1


# ================================================================= bộ máy cài đặt
class Engine:
    def __init__(self, store):
        self.st = store
        self.logs = []                     # (seq, giờ, chữ, loại)
        self.seq = 0
        self.queue = []                    # id app đang chờ
        self.cur = None                    # {"id","name","phase","pct","done","total","speed"}
        self.hwid_cur = ""                 # v7.18: HWID máy đang chạy tool (lịch sử máy)
        self.pref = {}                     # v7.18: app tải trước {id: {prog, res, err, ev, src}}
        self.batch_n = 0
        self.batch_i = 0
        self.stop_flag = threading.Event()
        self.worker = None
        self.busy_tool = ""
        self.results = {}                  # id app -> ok / err / run
        self.sysinfo = None
        self.checks = {"admin": is_admin_windows() or FAKE, "net": None, "winget": None}
        self.lock = threading.RLock()
        self.winget = {"state": "check", "cur": "", "latest": ""}
        self.wg_ready = threading.Event()
        self.wg_ready.set()
        self.power = Power(self)
        self.office = OfficeSetup(self)
        mgr.init(ps=ps, run=run_hidden, fake=FAKE, base=BASE, data=DATA, ensure_disk=store.ensure_disk, log=self.log, live=self.live, gh=resolve_github, res=RES, odt=self.office._setup_exe, src3u=TOOLS_3U[2], main_exe=main_exe,
                 history=lambda n, src, st, d="": store.add_history(n, src, st, d or ""))
        threading.Thread(target=self._bg_checks, daemon=True).start()

    # ---- nhật ký
    def log(self, text, kind=""):
        with self.lock:
            self.seq += 1
            self.logs.append((self.seq, dt.datetime.now().strftime("%H:%M:%S"), str(text), kind))
            del self.logs[:-600]

    # ---- kiểm tra nền: mạng, winget, thông tin máy
    def _bg_checks(self):
        threading.Thread(target=self._bg_sysinfo, daemon=True).start()   # v5.11: đọc thông tin máy song song, không chờ mạng
        try:
            import requests
            requests.head("https://www.microsoft.com", timeout=6)
            self.checks["net"] = True
        except Exception:                   # noqa: BLE001
            self.checks["net"] = FAKE
        if FAKE:
            self.checks["winget"] = True
        elif IS_WIN:
            self.checks["winget"] = shutil.which("winget") is not None
        else:
            self.checks["winget"] = False
        threading.Thread(target=self.winget_auto_update, daemon=True).start()

    def _bg_sysinfo(self):
        """v7.18: phần nhanh hiện ngay, phần chậm (bản quyền, BitLocker, TPM, pin, SMART, driver) đọc song song rồi ghép vào."""
        with self.lock:
            self._si_gen = gen = getattr(self, "_si_gen", 0) + 1
        slow, ev = {}, threading.Event()

        def run_slow():
            try:
                slow.update(self._read_sysinfo_slow())
            except Exception as e:          # noqa: BLE001
                slow["err"] = str(e)[:200]
            ev.set()
            with self.lock:
                if gen == self._si_gen and isinstance(self.sysinfo, dict) and "pc" in self.sysinfo and not self.sysinfo.get("slow"):
                    self.sysinfo = self._merge_slow(self.sysinfo, slow)
        threading.Thread(target=run_slow, daemon=True).start()
        try:
            r = self._read_sysinfo()
        except Exception as e:              # noqa: BLE001
            r = {"err": str(e)[:300]}
        with self.lock:
            if gen != self._si_gen:
                return
            if ev.is_set() and isinstance(r, dict) and "pc" in r:
                r = self._merge_slow(r, slow)
            self.sysinfo = r
        try:
            self.machine_visit(r)
        except Exception:                   # noqa: BLE001
            pass

    FAKE_SYSINFO = sysinfo_ps.FAKE_SYSINFO

    def _read_sysinfo(self):
        r = self._read_sysinfo0()
        if isinstance(r, dict) and isinstance(r.get("pc"), dict):       # v7.8: mã máy (Hardware ID) - để sau này khóa bản quyền theo máy
            try:
                h = hwid.get()
                if FAKE:
                    h.update(id="BDDA-1394-5D78-6D39", parts=["UUID mainboard", "Serial máy", "Serial mainboard", "Mã CPU"], weak=False)
                r["pc"]["hwid"] = h
                fm = h.get("friendly") or ""           # v7.13: Lenovo 83CV -> Yoga Air 14 IMH9 (83CV)
                if fm and not FAKE and fm != r["pc"].get("model") and (r["pc"].get("model") or "").strip().lower() in fm.lower():
                    r["pc"]["model_code"], r["pc"]["model"] = r["pc"].get("model", ""), fm
            except Exception:               # noqa: BLE001
                pass
        return r

    def _read_sysinfo0(self):
        if not IS_WIN or FAKE:
            return json.loads(json.dumps(self.FAKE_SYSINFO))
        script = sysinfo_ps.FAST_PS
        code, out = ps(script, timeout=120)
        try:
            return json.loads(out[out.index("{"):])
        except Exception:                   # noqa: BLE001
            return {"err": out[:300] or f"mã {code}"}

    # ---- v7.18: lịch sử máy theo HWID (máy khách quay lại biết đã làm gì lần trước)
    def machine_visit(self, r):
        h = ((r or {}).get("pc") or {}).get("hwid") or {}
        hid = h.get("id") if isinstance(h, dict) else ""
        if not hid:
            return
        pc, st = r["pc"], self.st
        today, ts = dt.datetime.now().strftime("%d/%m/%Y"), now()
        first_time = self.hwid_cur != hid
        self.hwid_cur = hid
        with st.lock:
            row = st.db.execute("SELECT last, visits FROM machines WHERE hwid=?", (hid,)).fetchone()
            model = " ".join(x for x in (pc.get("maker"), pc.get("model")) if x)
            if not row:
                st.db.execute("INSERT INTO machines(hwid, name, model, tag, first, last, visits, note) VALUES(?,?,?,?,?,?,1,'')",
                              (hid, pc.get("name", ""), model, pc.get("tag", ""), ts, ts))
                st.db.execute("INSERT INTO machine_log(hwid, ts, kind, text) VALUES(?,?,?,?)", (hid, ts, "visit", "Lần đầu mở Win AIO trên máy này"))
            else:
                newday = not str(row[0] or "").startswith(today)
                st.db.execute("UPDATE machines SET name=?, model=?, tag=?, last=?, visits=visits+? WHERE hwid=?",
                              (pc.get("name", ""), model, pc.get("tag", ""), ts, 1 if newday else 0, hid))
                if newday and first_time:
                    st.db.execute("INSERT INTO machine_log(hwid, ts, kind, text) VALUES(?,?,?,?)",
                                  (hid, ts, "visit", f"Mở Win AIO · {r.get('os', {}).get('name', '')} build {r.get('os', {}).get('build', '')}"))
            st.db.commit()

    def machine_log(self, kind, text):
        if not self.hwid_cur:
            return
        with self.st.lock:
            self.st.db.execute("INSERT INTO machine_log(hwid, ts, kind, text) VALUES(?,?,?,?)", (self.hwid_cur, now(), kind, str(text)[:500]))
            self.st.db.commit()

    # ---- v7.18: phần đọc chậm (bản quyền, BitLocker, Secure Boot, TPM, key BIOS, pin, SMART, driver thiếu) chạy song song, xong thì ghép vào
    SLOW_PS = sysinfo_ps.SLOW_PS
    FAKE_SLOW = sysinfo_ps.FAKE_SLOW

    def _read_sysinfo_slow(self):
        if not IS_WIN or FAKE:
            time.sleep(2.5)
            return json.loads(json.dumps(self.FAKE_SLOW))
        code, out = ps(self.SLOW_PS, timeout=180)
        try:
            return json.loads(out[out.index("{"):])
        except Exception:                   # noqa: BLE001
            return {"err": out[:300] or f"mã {code}"}

    OEM_ED = {"core": "Home", "coresinglelanguage": "Home Single Language", "corecountryspecific": "Home China", "professional": "Pro",
              "professionaleducation": "Pro Education", "professionalworkstation": "Pro for Workstations", "education": "Education",
              "enterprise": "Enterprise", "coren": "Home N", "professionaln": "Pro N"}

    @classmethod
    def oem_edition(cls, desc):
        """'[4.0] CoreSingleLanguage OEM:DM' -> 'Home Single Language' (bản Windows key gắn trong BIOS máy)."""
        m = re.search(r"\]\s*([A-Za-z]+)", desc or "")
        return cls.OEM_ED.get(m.group(1).lower(), m.group(1)) if m else ""

    @staticmethod
    def _merge_slow(r, sl):
        r = json.loads(json.dumps(r))            # bản mới -> giao diện tự vẽ lại
        if sl.get("err"):
            for k in ("license", "bitlocker"):
                r.setdefault("os", {})[k] = "Không rõ"
            r.setdefault("board", {}).update(secure="Không rõ", tpm="Không rõ")
            return r
        os_, bd = r.setdefault("os", {}), r.setdefault("board", {})
        os_.update(license=sl.get("license", "Không rõ"), bitlocker=sl.get("bitlocker", "Không rõ"))
        bd.update(secure=sl.get("secure", "Không rõ"), tpm=sl.get("tpm", "Không có"))
        blv = {str(k).upper(): v for k, v in (sl.get("blv") or {}).items()}
        for v in r.get("vols") or []:
            v["bl"] = blv.get(str(v.get("l", "")).upper(), "")
        oem = sl.get("oem") or {}
        if oem.get("desc") or oem.get("key"):
            os_["oem"] = dict(oem, edition=Engine.oem_edition(oem.get("desc")))
        if sl.get("battery"):
            b = sl["battery"]
            if b.get("design") and b.get("full"):
                b["health"] = max(0, min(100, round(b["full"] * 100 / b["design"])))
            r["battery"] = b
        sm = {x.get("name"): x for x in sl.get("smart") or [] if isinstance(x, dict)}
        for d in r.get("disks") or []:
            if d.get("name") in sm:
                d["smart"] = sm[d["name"]]
        r["drivers"] = [x for x in sl.get("drivers") or [] if isinstance(x, dict) and x.get("code") != 22]   # 22 = thiết bị bị tắt
        r["slow"] = True
        return r

    # ---- đồng hồ CPU / RAM / thời gian chạy (đọc trực tiếp, rất nhẹ)
    _cpu_prev = None

    def live(self):
        if FAKE or not IS_WIN:
            import random
            return {"cpu": random.randint(8, 35), "ram_used": round(random.uniform(11, 14), 1), "ram_total": 31.8,
                    "ram_pct": random.randint(35, 45), "uptime": int(time.monotonic()) + 3600 * 5, "gpu": extra.gpu_usage()}
        from ctypes import wintypes

        class MEM(ctypes.Structure):
            _fields_ = [("len", wintypes.DWORD), ("load", wintypes.DWORD), ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("tpf", ctypes.c_ulonglong), ("apf", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                        ("aev", ctypes.c_ulonglong)]
        m = MEM()
        m.len = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        idle, kern, user = (wintypes.FILETIME() for _ in range(3))
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
        ft = lambda f: (f.dwHighDateTime << 32) | f.dwLowDateTime          # noqa: E731
        cur = (ft(idle), ft(kern) + ft(user))
        cpu = 0
        if self._cpu_prev:
            di, dt_ = cur[0] - self._cpu_prev[0], cur[1] - self._cpu_prev[1]
            cpu = max(0, min(100, round(100 * (dt_ - di) / dt_))) if dt_ else 0
        self._cpu_prev = cur
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_ulonglong
        return {"cpu": cpu, "ram_used": round((m.total - m.avail) / 2**30, 1), "ram_total": round(m.total / 2**30, 1),
                "ram_pct": int(m.load), "uptime": int(ctypes.windll.kernel32.GetTickCount64() // 1000), "gpu": self._gpu()}

    def _gpu(self):
        try:
            return extra.gpu_usage()
        except Exception:                   # noqa: BLE001  máy không đọc được bộ đếm GPU -> không hiện
            return None

    # ---- winget: kiểm tra bản cũ / mới, tự cài bản mới (im lặng)
    def _winget_version(self):
        if FAKE:
            return "v1.6.10121"
        exe = shutil.which("winget")
        if not exe:
            return ""
        code, out = run_hidden([exe, "--version"], timeout=60)
        m = re.search(r"v?\d+(\.\d+)+", out or "")
        return m.group(0) if code == 0 and m else ""

    @staticmethod
    def _vtuple(v):
        return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)

    def winget_auto_update(self):
        """Mở tool: so bản winget trên máy với bản mới nhất của Microsoft; cũ / thiếu thì tự cài bản mới (chạy ngầm)."""
        if not (IS_WIN or FAKE) or self.st.cfg.get("winget_auto", True) is False or "--selftest" in sys.argv:
            self.winget["state"] = "skip"
            return
        self.wg_ready.clear()
        try:
            cur = self._winget_version()
            self.winget["cur"] = cur
            if FAKE:
                latest = "v1.12.350"
            else:
                import requests
                r = requests.get("https://api.github.com/repos/microsoft/winget-cli/releases/latest", timeout=15,
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "WinAIO"})
                r.raise_for_status()
                latest = r.json().get("tag_name", "")
            self.winget["latest"] = latest
            if cur and self._vtuple(cur) >= self._vtuple(latest):
                self.winget["state"] = "ok"
                return
            self.winget["state"] = "updating"
            self.log(f"⟳ winget trên máy {'là bản cũ ' + cur if cur else 'chưa có'} → đang tự cài bản mới {latest} (chạy ngầm)...", "dim")
            ok, why = self._winget_install_latest()
            new = self._winget_version()
            if FAKE:
                new = latest
            self.winget["cur"] = new
            if ok and new:
                self.checks["winget"] = True
                self.winget["state"] = "ok"
                self.log(f"✔ Đã cập nhật winget lên {new}", "ok")
            else:
                self.winget["state"] = "err"
                self.log(f"✖ Chưa cập nhật được winget ({why}). Các nút WINGET vẫn thử chạy bằng bản cũ.", "err")
        except Exception as e:              # noqa: BLE001
            self.winget["state"] = "skip"
            self.log(f"Bỏ qua kiểm tra winget: {e}", "dim")
        finally:
            self.wg_ready.set()
            if self.checks.get("winget") and "--selftest" not in sys.argv:
                threading.Thread(target=self.winget_maintain, daemon=True).start()

    # ------------------------------------------------ winget nhanh hơn + tự kiểm tra ID
    WG_SETTINGS = Path(os.environ.get("LOCALAPPDATA", ".")) / "Packages" / "Microsoft.DesktopAppInstaller_8wekyb3d8bbwe" / "LocalState" / "settings.json"

    def winget_tune(self):
        """winget mặc định tải qua Delivery Optimization (hay chậm, nhất là máy mới cài) và tự làm mới kho mỗi 5 phút
        (lần cài nào cũng phải chờ tải lại danh mục). Đổi: tải trực tiếp (wininet), làm mới kho 6 giờ / lần -
        tool tự làm mới kho mỗi lần mở nên danh mục vẫn luôn mới."""
        if FAKE or not IS_WIN or self.st.cfg.get("winget_fast", True) is False:
            return False
        f = self.WG_SETTINGS
        try:
            data = {}
            if f.exists():
                raw = f.read_text(encoding="utf-8-sig", errors="ignore")
                try:
                    data = json.loads(re.sub(r"(?m)^\s*//.*$", "", raw) or "{}")
                except Exception:           # noqa: BLE001
                    shutil.copy2(f, f.with_suffix(".json.winaio.bak"))
                    data = {}
            net = data.setdefault("network", {})
            src = data.setdefault("source", {})
            if net.get("downloader") == "wininet" and src.get("autoUpdateIntervalInMinutes") == 360:
                return False
            net["downloader"] = "wininet"
            src["autoUpdateIntervalInMinutes"] = 360
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            self.log("⚡ Đã chỉnh winget tải trực tiếp (nhanh hơn Delivery Optimization).", "ok")
            return True
        except Exception as e:              # noqa: BLE001
            self.log(f"Không chỉnh được cấu hình winget: {e}", "dim")
            return False

    def _wg_run(self, args, timeout=60):
        cmd = ["winget"] + args + ["--accept-source-agreements", "--disable-interactivity"]
        code, out = run_hidden(cmd, timeout=timeout)
        if (code & 0xFFFFFFFF) == 0x8A150002:          # winget cũ không hiểu --disable-interactivity
            code, out = run_hidden(cmd[:-1], timeout=timeout)
        return code, out

    @staticmethod
    def _wg_parse_show(out):
        ver = re.search(r"(?m)^\s*Version:\s*(\S+)", out)
        url = re.search(r"(?m)^\s*Installer Url:\s*(\S+)", out)
        name = re.search(r"(?m)^Found (.+?) \[", out)
        return (ver.group(1) if ver else ""), (url.group(1) if url else ""), (name.group(1).strip() if name else "")

    def winget_check(self, pkg, force=False):
        """Hỏi kho winget gói này còn không, bản mới nhất, link tải. Lưu cache 12 giờ."""
        w = self.st.wg_get(pkg)
        if w and not force and time.time() - (w["checked"] or 0) < 12 * 3600:
            return w
        if FAKE:
            ok = not pkg.lower().startswith("sai.")
            self.st.wg_put(pkg, ok, "1.2.3" if ok else "", "https://example.com/setup.exe" if ok else "", pkg.split(".")[-1])
            return self.st.wg_get(pkg)
        code, out = self._wg_run(["show", "--id", pkg, "-e", "--source", wg_source(pkg)])
        ver, url, name = self._wg_parse_show(out)
        if code == 0 or ver:
            self.st.wg_put(pkg, True, ver, url, name)
        elif (code & 0xFFFFFFFF) in (0x8A150014, 0x8A15000B) or "No package found" in out:
            self.st.wg_put(pkg, False)
        else:
            return w                        # lỗi mạng... giữ kết quả cũ
        return self.st.wg_get(pkg)

    def _wg_find_new_id(self, name):
        """ID cũ không còn: tìm theo tên nút, chỉ nhận khi đúng 1 gói trùng tên."""
        if FAKE:
            return None
        code, out = self._wg_run(["search", "--name", name, "--source", "winget"])
        hits = []
        for line in out.splitlines():
            m = re.match(r"^(.+?)\s{2,}(\S+\.\S+)\s{2,}\S+", line.strip())
            if m and norm_name(m.group(1)) == norm_name(name):
                hits.append(m.group(2))
        hits = list(dict.fromkeys(hits))
        return hits[0] if len(hits) == 1 else None

    def winget_maintain(self):
        """Mở tool: chỉnh winget cho nhanh, làm mới kho, kiểm tra từng nút WINGET (ID còn không, bản mới nhất),
        ID hỏng thì thử tự tìm ID mới theo tên nút."""
        try:
            self.winget_tune()
            if not FAKE:
                self._wg_run(["source", "update", "--name", "winget"], timeout=180)
            apps = [a for g in self.st.groups() for a in g["apps"] if a["kind"] == "winget"]
            bad, fixed = [], []
            for a in apps:
                pkg = a["src"].split(":", 1)[1].strip()
                w = self.winget_check(pkg)
                if not w or w["ok"]:
                    continue
                new = self._wg_find_new_id(a["name"])
                if new and (self.winget_check(new) or {}).get("ok"):
                    with self.st.lock:
                        self.st.db.execute("UPDATE apps SET src=? WHERE id=?", ("winget:" + new, a["id"]))
                        self.st.commit(persist=self.st.on_disk)
                    fixed.append(f"{a['name']}: {pkg} → {new}")
                else:
                    bad.append(f"{a['name']} ({pkg})")
            for f in fixed:
                self.log(f"🔧 Đã tự sửa ID winget {f}", "ok")
            if bad:
                self.log("⚠ ID winget không còn trong kho: " + ", ".join(bad) + " - bật Admin, bấm ✎ để sửa.", "warn")
            else:
                self.log(f"✔ Đã kiểm tra {len(apps)} nút WINGET: tất cả còn dùng được.", "dim")
            self.wg_checked = time.time()
            try:                            # phần mềm nào có bản mới -> hiện số trên menu Thiết lập Windows
                up = mgr.wg_upgrades()
                self.upg_n = len(up)
                if up:
                    self.log(f"⬆ {len(up)} phần mềm có bản mới: " + ", ".join(x["name"] for x in up[:6])
                             + (" ..." if len(up) > 6 else "") + " - vào Thiết lập Windows › Cập nhật app.", "warn")
            except Exception:               # noqa: BLE001
                pass
        except Exception as e:              # noqa: BLE001
            self.log(f"Bỏ qua kiểm tra nút winget: {e}", "dim")

    def _winget_install_latest(self):
        if FAKE:
            time.sleep(3)
            return True, ""
        # Cách 1: mô-đun chính chủ Microsoft.WinGet.Client -> Repair-WinGetPackageManager (tự kèm thư viện phụ thuộc)
        c1, o1 = ps("Set-ExecutionPolicy Bypass -Scope Process -Force; [Net.ServicePointManager]::SecurityProtocol='Tls12';"
                    "Install-PackageProvider -Name NuGet -MinimumVersion 2.8.5.201 -Force -Scope AllUsers | Out-Null;"
                    "Set-PSRepository PSGallery -InstallationPolicy Trusted;"
                    "Install-Module Microsoft.WinGet.Client -Force -Scope AllUsers -Repository PSGallery -AllowClobber | Out-Null;"
                    "Import-Module Microsoft.WinGet.Client -Force; Repair-WinGetPackageManager -AllUsers -Latest -Force; 'OK'",
                    timeout=900)
        if c1 == 0 and self._winget_version():
            return True, ""
        self.log("Cách 1 không được, thử cài trực tiếp gói App Installer từ GitHub của Microsoft...", "dim")
        # Cách 2: tải gói .msixbundle + thư viện phụ thuộc từ bản phát hành chính thức trên GitHub
        script = r"""
$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol='Tls12'
$d=Join-Path $env:TEMP 'winaio_winget'; New-Item -ItemType Directory -Force $d | Out-Null
$rel=Invoke-RestMethod 'https://api.github.com/repos/microsoft/winget-cli/releases/latest' -Headers @{ 'User-Agent'='WinAIO' }
$bundle=$rel.assets | Where-Object name -like '*.msixbundle' | Select-Object -First 1
$deps=$rel.assets | Where-Object name -like '*Dependencies*.zip' | Select-Object -First 1
$arch= if([Environment]::Is64BitOperatingSystem){'x64'}else{'x86'}
if($deps){ Invoke-WebRequest $deps.browser_download_url -OutFile "$d\deps.zip"; Expand-Archive "$d\deps.zip" "$d\deps" -Force
  Get-ChildItem "$d\deps" -Recurse -Include *.appx | Where-Object { $_.FullName -match "\\$arch\\" } | ForEach-Object { try { Add-AppxPackage $_.FullName -ErrorAction Stop } catch {} } }
else { Invoke-WebRequest "https://aka.ms/Microsoft.VCLibs.$arch.14.00.Desktop.appx" -OutFile "$d\vclibs.appx"; try { Add-AppxPackage "$d\vclibs.appx" } catch {} }
Invoke-WebRequest $bundle.browser_download_url -OutFile "$d\winget.msixbundle"
Add-AppxPackage "$d\winget.msixbundle" -ForceApplicationShutdown
Remove-Item $d -Recurse -Force; 'OK'
"""
        c2, o2 = ps(script, timeout=900)
        if c2 == 0 and self._winget_version():
            return True, ""
        return False, (o2 or o1)[-200:]

    # ---- hàng đợi cài
    def enqueue(self, ids):
        added = 0
        with self.lock:
            for i in ids:
                i = int(i)
                if i not in self.queue and not (self.cur and self.cur["id"] == i):
                    self.queue.append(i)
                    self.results[i] = "wait"
                    added += 1
            if not self.worker or not self.worker.is_alive():
                self.batch_n, self.batch_i = len(self.queue), 0
                self.stop_flag.clear()
                self.worker = threading.Thread(target=self._work, daemon=True)
                self.worker.start()
            else:
                self.batch_n += added
        return added

    def stop(self):
        self.stop_flag.set()
        with self.lock:
            for i in self.queue:
                self.results.pop(i, None)
            self.queue.clear()
        self.log("Đã yêu cầu dừng. Mục đang chạy sẽ dừng sau khi tải xong phần hiện tại.", "warn")

    def _work(self):
        while not self.stop_flag.is_set():
            with self.lock:
                if not self.queue:
                    break
                aid = self.queue.pop(0)
                self.batch_i += 1
            a = self.st.app(aid)
            if not a:
                continue
            self.cur = {"id": aid, "name": a["name"], "phase": "Chuẩn bị", "pct": 0, "done": 0, "total": 0, "speed": "",
                        "dl": None, "inst": None, "est": False, "secs": 0}
            self.results[aid] = "run"
            self.log(f"▶ [{self.batch_i}/{self.batch_n}] {a['name']}")
            try:
                status, detail = self._install(a)
            except Exception as e:          # noqa: BLE001
                status, detail = "err", nice_err(e)
            if status in ("ok", "web") and self.cur:
                self.cur.update(inst=100, est=False, phase="Xong")
                time.sleep(0.6)                      # để thanh % kịp hiện 100%
            self.results[aid] = "ok" if status in ("ok", "web") else "err"
            if status == "ok" and "picview" in (a.get("src") or "").lower():
                try:
                    self.log("🖼️ " + extra.picview_default())
                except Exception as e:      # noqa: BLE001
                    self.log("Chưa đặt được PicView làm mặc định: " + nice_err(e), "warn")
            label = {"ok": "Xong", "web": "Đã mở trang web", "err": "Lỗi", "stop": "Đã dừng"}.get(status, status)
            self.log(f"{'✔' if status in ('ok', 'web') else '✖'} {a['name']}: {label}{(' - ' + detail) if detail else ''}",
                     "ok" if status in ("ok", "web") else "err")
            self.st.add_history(a["name"], a["src"], label, detail)
            if status in ("ok", "web") and self.hwid_cur:
                self.machine_log("install", a["name"])
        self.cur = None
        self.pref.clear()
        self.log("Hàng đợi đã xong." if not self.stop_flag.is_set() else "Đã dừng hàng đợi.")

    def _install(self, a):
        if fix_src(a["src"]) != a["src"]:
            a = dict(a, src=fix_src(a["src"]), args="")
        kind, src = src_kind(a["src"]), a["src"].strip()
        args = (a.get("args") or "").strip()
        if kind == "none":
            return "err", "Nút chưa có nguồn (bật Admin rồi bấm ✎ để thêm link)"
        if kind == "office":
            return "err", "Nút MS Office mở cửa sổ cài Office riêng (bấm trực tiếp vào nút)."
        if kind == "open":
            open_target(src.split(":", 1)[1].strip())
            return "web", "đã mở bằng trình duyệt"
        if kind == "embed":            # file cài nhúng sẵn trong tool (bản TEST v6.0)
            j = {"pct": -1, "text": ""}
            r = extra.embed_install(j, src.split(":", 1)[1].strip(), "")
            self.log(r["text"], "dim")
            return "ok", ""
        if kind == "ps":               # bản TEST v6.2: nút lệnh PowerShell tự nhập
            c = src.split(":", 1)[1].strip()
            if not c:
                return "err", "Nút chưa có lệnh PowerShell (bật Admin rồi bấm ✎ để nhập lệnh)"
            open_ps_window(c)
            return "ok", "đã mở PowerShell"
        if kind == "winget":
            pkg = src.split(":", 1)[1].strip()
            self._prefetch_next()
            off = None if self.checks.get("net") is not False else self.cache_get(src)
            if off:                                  # v7.18: không có mạng -> cài từ bộ cài winget đã tải sẵn
                self.log("📦 Không có mạng - cài bằng bộ cài đã tải sẵn: " + off[0].name)
                return self._run_file(off[0], off[1] or args)
            r = self._winget(pkg, args)
            if r[0] == "err" and self.checks.get("net") is not True:
                off = self.cache_get(src)
                if off:
                    self.log("📦 winget lỗi - cài bằng bộ cài đã tải sẵn: " + off[0].name)
                    return self._run_file(off[0], off[1] or args)
            if r[0] == "ok" and wg_source(pkg) == "msstore":     # bản TEST v6.2: app Microsoft Store không để lại file cài
                self._store_app_after(a.get("name", ""), pkg)
            return r
        if kind == "cmd":
            self._prefetch_next()
            stop = self._est_start(30.0, "Đang chạy lệnh")
            code, out = run_hidden(src.split(":", 1)[1].strip(), shell=True, timeout=3600)
            stop.set()
            self.log(out[-800:] if out else "(không có kết quả)", "dim")
            return ("ok" if code == 0 else "err"), "" if code == 0 else f"mã thoát {code}"
        if kind == "file":
            p = Path(os.path.expandvars(src))
            if not p.is_absolute():
                p = BASE / p                 # đường dẫn tương đối theo thư mục tool (dùng được trên USB)
            if not p.exists() and not FAKE:
                return "err", f"Không thấy file: {p}"
            self._prefetch_next()
            return self._run_file(p, args)
        # web / github (v7.18: dùng bản đã tải trước nếu có, không có mạng thì dùng bộ cài tải sẵn)
        took, path = self._take_prefetch((self.cur or {}).get("id"), src)
        if not took:
            path = self._fetch(src, self.cur)
        if path == "web":
            return "web", ""
        if path is None:
            return "stop", ""
        self._prefetch_next()
        return self._run_file(path, args)

    # ---- % cài đặt: trình cài của hãng không báo tiến độ -> ước tính theo thời gian (tiến dần tới 95%, xong mới 100%)
    def _est_start(self, tau, phase="Đang cài đặt"):
        cur = self.cur
        cur.update(phase=phase, inst=0, est=True, secs=0)
        stop = threading.Event()
        t0 = time.time()

        def run():
            while not stop.wait(0.4):
                el = time.time() - t0
                cur.update(inst=min(95, int(95 * (1 - math.exp(-el / tau)))), secs=int(el))
        threading.Thread(target=run, daemon=True).start()
        return stop

    @staticmethod
    def _tau_for(path):
        try:
            mb = Path(path).stat().st_size / 1048576
        except OSError:
            mb = 30
        return max(8.0, min(240.0, 6 + mb * 0.35))      # file cài càng nặng thì cài càng lâu

    def _stream(self, cmd, on_line, timeout=3600):
        """Chạy lệnh ẩn, đọc từng dòng (kể cả dòng cập nhật bằng \r của winget) để lấy %."""
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=CREATE_NO_WINDOW)
        buf, lines, t0 = b"", [], time.time()
        while True:
            ch = p.stdout.read1(512) if hasattr(p.stdout, "read1") else p.stdout.read(1)
            if not ch:
                break
            buf += ch
            parts = re.split(rb"[\r\n]", buf)
            buf = parts[-1]
            for raw in parts[:-1]:
                try:
                    t = raw.decode("utf-8")
                except UnicodeDecodeError:
                    t = raw.decode("cp1258", "replace")
                if t.strip():
                    lines.append(t)
                    on_line(t)
            if time.time() - t0 > timeout:
                p.kill()
                break
        code = p.wait()
        return code, "\n".join(lines)

    WG_RETRY = {0x8A150008, 0x8A150011, 0x8A150014, 0x80190194, 0x80072EE7, 0x80072EFD}
    WINGET_ERR = {
        0x8A150008: "Tải bộ cài thất bại (mạng chập chờn hoặc link của hãng đã đổi).",
        0x8A150011: "File tải về không khớp mã kiểm tra (hãng vừa thay bộ cài, kho winget chưa cập nhật kịp).",
        0x8A150002: "Lệnh có tham số mà bản winget trên máy này không hiểu (winget cũ). Nên cập nhật App Installer trong Microsoft Store.",
        0x8A150014: "Không tìm thấy gói này trong kho winget (sai ID hoặc ID đã đổi). Bật Admin, bấm ✎ để sửa ID / đổi sang link tải.",
    }

    def _winget(self, pkg, args):
        if not self.wg_ready.is_set():
            self.wg_ready.wait(900)
        if not self.checks.get("winget"):
            return "err", "Máy này chưa có winget (App Installer). Hãy đổi nguồn nút này sang link tải trực tiếp."
        if not self.wg_ready.is_set():
            self.cur.update(phase="Chờ cập nhật winget xong", pct=-1)
            self.wg_ready.wait(900)
        self.cur.update(phase="winget đang cài", pct=-1)
        base = ["winget", "install", "--id", pkg, "-e", "--source", wg_source(pkg), "--silent",
                "--accept-package-agreements", "--accept-source-agreements"]
        extra = shlex.split(args) if args else []
        # winget bản cũ (Windows mới cài) không có --disable-interactivity -> báo 0x8A150002; chạy lại không có tham số đó
        cur = self.cur
        est = {"stop": None}
        unit = {"KB": 1 / 1024, "MB": 1, "GB": 1024}

        def on_line(t):
            m = re.search(r"([\d.,]+)\s*(KB|MB|GB)\s*/\s*([\d.,]+)\s*(KB|MB|GB)", t)
            if m and not est["stop"]:
                d = float(m.group(1).replace(",", ".")) * unit[m.group(2)]
                tot = float(m.group(3).replace(",", ".")) * unit[m.group(4)]
                if tot > 0:
                    cur.update(phase="winget đang tải", dl=min(100, int(d * 100 / tot)), pct=min(100, int(d * 100 / tot)),
                               done=int(d * 1048576), total=int(tot * 1048576), speed="")
                return
            low = t.lower()
            if not est["stop"] and ("install" in low or "cài đặt" in low or "hash" in low or "xác minh" in low) \
                    and not re.search(r"\d+\s*%", t):
                if cur.get("dl") is not None:
                    cur["dl"] = 100
                est["stop"] = self._est_start(45.0, "winget đang cài")

        if FAKE:
            for i in range(0, 101, 5):
                on_line(f"  ███  {i * 0.8:.1f} MB / 80.0 MB")
                time.sleep(0.07)
            on_line("Starting package install...")
            time.sleep(2.5)
            code, out = 0, "Successfully installed"
        else:
            for attempt in (1, 2):
                for cmd in (base + ["--disable-interactivity"] + extra, base + extra):
                    code, out = self._stream(cmd, on_line)
                    if (code & 0xFFFFFFFF) != 0x8A150002:
                        break
                    self.log("winget trên máy này là bản cũ, chạy lại lệnh không có --disable-interactivity...", "warn")
                if attempt == 1 and (code & 0xFFFFFFFF) in self.WG_RETRY:
                    self.log("winget tải lỗi / link trong kho đã đổi → làm mới kho winget rồi thử lại...", "warn")
                    cur.update(phase="Làm mới kho winget", pct=-1)
                    self._wg_run(["source", "update", "--name", "winget"], timeout=180)
                    continue
                break
        if est["stop"]:
            est["stop"].set()
        keep = [l for l in out.splitlines() if l.strip() and not re.match(r"^[\s\-\\|/█▒]+$", l)
                and not re.search(r"(KB|MB|GB)\s*/\s*[\d.,]+\s*(KB|MB|GB)|\d+\s*%\s*$", l)]
        tail = "\n".join(dict.fromkeys(keep))[-600:]           # bỏ các dòng thanh tiến độ, bỏ dòng trùng
        if tail:
            self.log(tail, "dim")
        low = out.lower()
        if code == 0 or any(x in low for x in ("already installed", "no available upgrade", "đã được cài", "không tìm thấy bản nâng cấp")):
            return "ok", ""
        hx = code & 0xFFFFFFFF
        why = self.WINGET_ERR.get(hx, "")
        return "err", f"winget mã 0x{hx:08X}" + (f" - {why}" if why else "")

    def _store_app_after(self, name, pkg):
        """App cài từ Microsoft Store: Windows cài thẳng vào hệ thống (không có file .exe cài trong thư mục tải về).
        -> tìm app trong Start menu, tạo lối tắt ra Desktop và mở app luôn."""
        self.log(f"{name}: cài từ Microsoft Store nên không có file cài trong thư mục tải về - app đã nằm trong Start menu.", "dim")
        if FAKE or not IS_WIN:
            return
        key = re.sub(r"[^\w .+-]", "", name).strip() or pkg
        script = (f"$k='{key.replace(chr(39), chr(39) * 2)}'; "
                  "$a=$null; for ($i=0; $i -lt 10 -and -not $a; $i++) { $a = Get-StartApps | Where-Object { $_.Name -like \"*$k*\" } | Select-Object -First 1; if (-not $a) { Start-Sleep 2 } }; "
                  "if (-not $a) { 'NOTFOUND'; return }; "
                  "$d=[Environment]::GetFolderPath('Desktop'); $l=Join-Path $d ($a.Name -replace '[\\\\/:*?\"<>|]','') ; "
                  "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut(\"$l.lnk\"); "
                  "$s.TargetPath=\"$env:WINDIR\\explorer.exe\"; $s.Arguments='shell:AppsFolder\\'+$a.AppID; $s.Save(); "
                  "Start-Process \"$env:WINDIR\\explorer.exe\" ('shell:AppsFolder\\'+$a.AppID); 'OK|'+$a.Name")
        try:
            code, out = ps(script, timeout=60)
        except Exception as e:              # noqa: BLE001
            code, out = 1, str(e)
        out = (out or "").strip()
        if code == 0 and out.startswith("OK|"):
            self.log(f"Đã tạo lối tắt {out[3:]} ngoài Desktop và mở app.", "ok")
        else:
            self.log(f"Không tìm thấy {name} trong Start menu - gõ tên app vào ô tìm kiếm Start để mở.", "warn")

    @staticmethod
    def _mediafire_direct(html):
        """Bản TEST v6.2: trang MediaFire (mediafire.com/file/...) -> link tải thật trên downloadNNNN.mediafire.com."""
        m = re.search(r'href="(https?://download\d*\.mediafire\.com/[^"]+)"', html)
        if m:
            return m.group(1).replace("&amp;", "&")
        m = re.search(r'data-scrambled-url="([^"]+)"', html)
        if m:
            try:
                u = base64.b64decode(m.group(1)).decode("utf-8", "ignore")
                if u.startswith("http"):
                    return u
            except Exception:                   # noqa: BLE001
                pass
        return ""

    @staticmethod
    def _gdrive_direct(url):
        m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?.*?id=)([\w-]{20,})", url)
        if m:
            return f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t"
        return url

    def dl_path(self):
        d = Path(os.path.expandvars(self.st.cfg.get("download_dir") or "Data\\Downloads"))
        return d if d.is_absolute() else BASE / d

    def dl_dir(self):
        """Thư mục tải - lần tải đầu tiên mới tạo thư mục Data kế bên exe."""
        self.st.ensure_disk()
        d = self.dl_path()
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _download(self, url, prog=None):
        prog = self.cur if prog is None else prog
        prog.update(phase="Đang kết nối", pct=0)
        if FAKE:
            self.dl_dir()
            total = 40 * 1024 * 1024
            for i in range(41):
                if self.stop_flag.is_set():
                    return None
                time.sleep(0.08)
                prog.update(phase="Đang tải", done=i * 1024 * 1024, total=total, pct=i * 100 // 40, dl=i * 100 // 40, speed="12.5 MB/s")
            if "bluestacks" in url or url.endswith("/"):
                self.log(f"Link là trang web, đã mở bằng trình duyệt: {url}")
                return "web"
            return Path("setup.exe")
        return self._dl_real(url, prog)

    def _dl_real(self, url, prog):
        """v7.18: bộ tải dl.py - nhiều luồng, tải tiếp, tự thử lại, kiểm tra đủ dung lượng."""
        d = dl.Downloader(prog, self.stop_flag, self.log, APP_VERSION)
        try:
            r = d.fetch(url, self.dl_dir(), keep=self.st.cfg.get("keep_installer", True))
        except dl.Stopped:
            return None
        if isinstance(r, tuple):                 # link là trang web (không phải file)
            os.startfile(r[1] if IS_WIN else url)    # noqa: S606
            self.log(f"Link là trang web (không phải file), đã mở bằng trình duyệt: {url}")
            return "web"
        return r

    # ---- v7.18: bộ cài tải sẵn (dl_cache) - cài được khi không có mạng
    def cache_put(self, src, path, args=""):
        try:
            with self.st.lock:
                self.st.db.execute("INSERT OR REPLACE INTO dl_cache(src, file, size, args, ts) VALUES(?,?,?,?,?)",
                                   (src.strip(), str(path), Path(path).stat().st_size if Path(path).exists() else 0, args or "", time.time()))
                self.st.db.commit()
        except Exception:                   # noqa: BLE001
            pass

    def cache_get(self, src):
        """(Path, args) nếu nút đã có bộ cài tải sẵn còn nguyên trên ổ."""
        try:
            with self.st.lock:
                r = self.st.db.execute("SELECT file, size, args FROM dl_cache WHERE src=?", (src.strip(),)).fetchone()
        except Exception:                   # noqa: BLE001
            return None
        if not r:
            return None
        p = Path(r[0])
        if not p.is_absolute():
            p = BASE / p
        if FAKE or (p.exists() and (not r[1] or p.stat().st_size == r[1])):
            return p, r[2] or ""
        return None

    def _fetch(self, src, prog):
        """Nút web / github: hỏi bản mới nhất + tải. Lỗi mạng -> dùng bộ cài tải sẵn (nếu có)."""
        kind = src_kind(src)
        if self.checks.get("net") is False:
            c = self.cache_get(src)
            if c:
                self.log("📦 Không có mạng - cài bằng bộ cài đã tải sẵn: " + c[0].name)
                return c[0]
        try:
            url = src
            if kind == "github":
                prog.update(phase="Hỏi bản mới nhất", pct=-1)
                url, tag = resolve_github(src)
                self.log(f"Bản mới nhất {tag} → {url.rsplit('/', 1)[-1]}", "dim")
            path = self._download(url, prog)
        except dl.QuotaError:
            c = self.cache_get(src)
            if c:
                self.log("📦 Google Drive hết lượt tải - cài bằng bộ cài đã tải sẵn: " + c[0].name)
                return c[0]
            raise
        except Exception as e:              # noqa: BLE001
            c = self.cache_get(src)
            if c and (dl._net_err(e) or "GitHub" in str(e)):
                self.log(f"📦 Không tải được ({nice_err(e)}) - cài bằng bộ cài đã tải sẵn: {c[0].name}")
                return c[0]
            raise
        if isinstance(path, Path) and not FAKE:
            self.cache_put(src, path)
        return path

    def _prefetch_next(self):
        """v7.18: trong lúc cài app này thì tải trước app kế tiếp trong hàng đợi (tải trước đúng 1 app)."""
        if not self.st.cfg.get("prefetch", True) or self.stop_flag.is_set():
            return
        with self.lock:
            nxt = self.queue[0] if self.queue else None
            if nxt is None or nxt in self.pref:
                return
            a = self.st.app(nxt)
            if not a:
                return
            src = fix_src(a["src"]).strip()
            if src_kind(src) not in ("web", "github"):
                return
            p = {"prog": {"phase": "Tải trước", "pct": 0, "done": 0, "total": 0, "speed": "", "dl": 0}, "res": None, "err": None,
                 "ev": threading.Event(), "src": src}
            self.pref[nxt] = p

        def run():
            try:
                p["res"] = self._fetch(src, p["prog"])
            except Exception as e:          # noqa: BLE001
                p["err"] = e
            finally:
                p["ev"].set()
        threading.Thread(target=run, daemon=True).start()
        self.log(f"   ⏬ Tải trước {a['name']} trong lúc đang cài", "dim")

    def _take_prefetch(self, aid, src):
        p = self.pref.pop(aid, None)
        if not p or p["src"] != src:
            return False, None
        if not p["ev"].is_set():
            self.log("   Đang tải trước - tải tiếp...", "dim")
        while not p["ev"].wait(0.25):
            self.cur.update({k: v for k, v in p["prog"].items() if k in ("phase", "pct", "done", "total", "speed", "dl")})
        self.cur.update({k: v for k, v in p["prog"].items() if k in ("phase", "pct", "done", "total", "speed", "dl")})
        if p["err"]:
            raise p["err"]
        return True, p["res"]

    @staticmethod
    def _unarchive(p, dest, pw=""):
        """Giải nén .rar / .7z: 7-Zip -> WinRAR -> tar.exe của Windows 11 (đọc được rar, không đọc được rar có mật khẩu)."""
        Path(dest).mkdir(parents=True, exist_ok=True)
        pf = [os.environ.get("ProgramW6432", ""), os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", "")]
        tries = []
        for b in pf:
            if b:
                tries.append([str(Path(b) / "7-Zip" / "7z.exe"), "x", "-y"] + ([f"-p{pw}"] if pw else []) + [f"-o{dest}", str(p)])
                tries.append([str(Path(b) / "WinRAR" / "UnRAR.exe"), "x", "-y", "-o+", f"-p{pw}" if pw else "-p-", str(p), str(dest) + "\\"])
        if not pw:
            tries.append([str(Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "tar.exe"), "-xf", str(p), "-C", str(dest)])
        for cmd in tries:
            if not Path(cmd[0]).exists():
                continue
            code, _ = run_hidden(cmd, timeout=600)
            if code == 0 and any(dest.iterdir()):
                return True
        return False

    def _run_file(self, p, args):
        ext = p.suffix.lower()
        if FAKE:
            stop = self._est_start(1.5)
            time.sleep(2.5)
            stop.set()
            return "ok", ""
        a = shlex.split(args, posix=False) if args else []
        autopw = next((x.split("=", 1)[1] for x in a if x.lower().startswith("autopw=")), "")   # v5.14: tự nhập mật khẩu khi tool mở
        a = [x for x in a if not x.lower().startswith("autopw=")]
        nowait = any(x.lower() == "nowait" for x in a)        # bản TEST v6.1: tool chạy lâu (vd màn hình đen) -> mở rồi đi tiếp, không chờ đóng
        a = [x for x in a if x.lower() != "nowait"]
        if ext == ".zip" and any(x.lower().startswith("pass=") for x in a):
            ext = ".7z"                                       # zip có mật khẩu: giải nén bằng 7-Zip / WinRAR (đọc được cả AES)
        if ext == ".zip":
            dest = self.dl_dir() / p.stem
            self.cur.update(phase="Đang giải nén", inst=0, est=False)
            with zipfile.ZipFile(p) as z:
                items = z.infolist()
                for i, it in enumerate(items, 1):             # % giải nén là % thật
                    z.extract(it, dest)
                    self.cur["inst"] = int(i * 100 / max(1, len(items)))
            exe = main_exe(dest, p.stem)
            self.log(f"Đã giải nén vào {dest}")
            if exe:
                subprocess.Popen([str(exe)] + a, cwd=str(exe.parent))
            else:
                os.startfile(dest)            # noqa: S606
            return "ok", ""
        if ext in (".rar", ".7z", ".zip"):
            pw = next((x.split("=", 1)[1] for x in a if x.lower().startswith("pass=")), "")
            a = [x for x in a if not x.lower().startswith("pass=")]
            dest = self.dl_dir() / p.stem
            dest.mkdir(parents=True, exist_ok=True)
            stop = self._est_start(8.0, "Đang giải nén")
            ok = self._unarchive(p, dest, pw)
            if not ok and not FAKE:                 # máy chưa có 7-Zip -> cài 7-Zip rồi thử lại
                self.log("Máy chưa có công cụ giải nén file này - đang cài 7-Zip...")
                run_hidden(["winget", "install", "--id", "7zip.7zip", "-e", "--source", "winget", "--silent",
                            "--accept-package-agreements", "--accept-source-agreements"], timeout=600)
                ok = self._unarchive(p, dest, pw)
            stop.set()
            if not ok:
                os.startfile(str(p))          # noqa: S606
                return "err", f"Không giải nén được {p.name} (cài 7-Zip / WinRAR rồi thử lại) - đã mở file để giải nén tay"
            exe = main_exe(dest, p.stem)
            self.log(f"Đã giải nén vào {dest}")
            if exe:
                subprocess.Popen([str(exe)] + a, cwd=str(exe.parent))
            else:
                os.startfile(dest)            # noqa: S606
            return "ok", ""
        stop = None
        if ext == ".msi":
            stop = self._est_start(self._tau_for(p))
            code = subprocess.call(["msiexec", "/i", str(p)] + a)
        elif ext == ".exe" and nowait:
            subprocess.Popen([str(p)] + a, cwd=str(p.parent))
            self.log(f"Đã mở {p.name}")
            return "ok", ""
        elif ext == ".exe" and autopw:
            proc = subprocess.Popen([str(p)] + a, cwd=str(p.parent))
            threading.Thread(target=autotype_pw, args=(proc.pid, autopw), kwargs={"log": self.log}, daemon=True).start()
            self.log(f"Đã mở {p.name} - đang tự nhập mật khẩu")
            return "ok", ""
        elif ext in (".exe", ".bat", ".cmd"):
            stop = self._est_start(self._tau_for(p))
            code = subprocess.call([str(p)] + a, cwd=str(p.parent), shell=ext != ".exe")
        else:
            os.startfile(str(p))              # noqa: S606
            return "ok", ""
        if stop:
            stop.set()
        if not self.st.cfg.get("keep_installer", True) and str(p).startswith(str(self.dl_path())):
            try:
                p.unlink()
            except OSError:
                pass
        # 3010 = cần khởi động lại, 1641 = đã khởi động lại
        return ("ok" if code in (0, 3010, 1641) else "err"), ("Cần khởi động lại máy" if code == 3010 else ("" if code == 0 else f"mã thoát {code}"))

    # ---- tiện ích Windows
    def preset_run(self, j, pid):
        """Hồ sơ cài đặt: xếp các phần mềm vào hàng đợi cài, chờ cài xong, chạy tiện ích Windows, dọn Win 11, cài font."""
        p = next((x for x in self.st.preset_list() if x["id"] == int(pid)), None)
        if not p:
            raise RuntimeError("Không có hồ sơ này")
        apps = {}
        for g in self.st.groups():
            for a in g["apps"]:
                apps.setdefault(norm_name(a["name"]), a)
        want = [apps.get(norm_name(n)) for n in p["apps"]]
        miss = [n for n, a in zip(p["apps"], want) if not a]
        ids = [a["id"] for a in want if a and (a.get("src") or "").strip()]
        nosrc = [a["name"] for a in want if a and not (a.get("src") or "").strip()]
        steps = len(p["tools"]) + bool(p["opts"].get("tidy")) + bool(p["opts"].get("fonts"))
        if ids:
            self.enqueue(ids)
            j["text"] = f"Đang cài {len(ids)} phần mềm..."
            time.sleep(0.5)
            while self.worker and self.worker.is_alive():
                if j.get("stop"):
                    self.stop()
                    raise RuntimeError("Đã dừng")
                with self.lock:
                    n, i = max(1, self.batch_n), self.batch_i
                    cur = self.cur["name"] if self.cur else ""
                j["pct"] = int(80 * i / n) if steps else int(100 * i / n)
                j["text"] = f"Cài phần mềm {min(i + 1, n)}/{n}: {cur}" if cur else f"Cài phần mềm {i}/{n}"
                time.sleep(0.7)
        base = 80 if ids else 0
        k = 0
        notes = []
        for tid in p["tools"]:
            t = next((x for x in TOOLS if x[0] == tid), None)
            if not t:
                continue
            j["pct"], j["text"] = base + int((100 - base) * k / max(1, steps)), "Tiện ích: " + t[2]
            self.run_tool(tid)
            k += 1
        if p["opts"].get("tidy"):
            j["text"] = "Dọn Win 11 cho gọn..."
            extra.win11_tidy(j, True)
            k += 1
        if p["opts"].get("fonts"):
            url = self.st.cfg.get("font_pack_url") or FONT_PACK
            if url:
                j["text"] = "Cài bộ font tiếng Việt..."
                notes.append(extra.font_install(j, url)["text"])
            else:
                notes.append("Bỏ qua cài font: Admin chưa gắn link bộ font (Thiết lập Windows › Sửa lỗi & thiết lập › Bộ font tiếng Việt).")
        ok_n = sum(1 for i in ids if self.results.get(i) == "ok")
        msg = f"Hồ sơ '{p['name']}': cài xong {ok_n}/{len(ids)} phần mềm, chạy {len(p['tools'])} tiện ích" + \
              (", đã dọn Win 11" if p["opts"].get("tidy") else "") + "."
        if miss:
            msg += " Không thấy nút: " + ", ".join(miss) + "."
        if nosrc:
            msg += " Nút chưa có nguồn: " + ", ".join(nosrc) + "."
        return {"text": " ".join([msg] + notes)}

    def run_tool(self, tid, extra=None):
        t = next((x for x in TOOLS if x[0] == tid), None)
        if not t:
            return {"ok": False, "out": "Không có chức năng này"}
        _, _, label, kind, cmd, _ = t
        self.busy_tool = label
        self.log(f"▶ {label}")
        try:
            if kind == "open":
                open_target(cmd)
                code, out = 0, ""
            elif kind == "ps":
                code, out = ps(cmd)
                if code != 0:                       # bỏ phần "At line:1 char:..." của PowerShell, giữ câu báo lỗi
                    out = re.split(r"\r?\n(?:At line:|\+ |    \+ )", out)[0].strip()
            elif kind == "cmd":
                code, out = run_hidden(cmd, shell=True, timeout=1800)
            else:
                code, out = getattr(self, "_t_" + cmd)(extra)
        except Exception as e:              # noqa: BLE001
            code, out = 1, str(e)
        finally:
            self.busy_tool = ""
        ok = code == 0
        self.log(f"{'✔' if ok else '✖'} {label}" + (f": {out[-500:]}" if out else ""), "ok" if ok else "err")
        self.st.add_history(label, "Tiện ích", "Xong" if ok else "Lỗi", out)
        return {"ok": ok, "out": out}

    def _bak_dir(self, kind):
        self.st.ensure_disk()
        d = BACKUP_DIR / f"{kind}_{os.environ.get('COMPUTERNAME', 'PC')}_{dt.datetime.now():%Y%m%d_%H%M}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _t_wifi_backup(self, _):
        d = self._bak_dir("Wifi")
        code, out = run_hidden(["netsh", "wlan", "export", "profile", "key=clear", f"folder={d}"])
        if code == 0:
            open_target(str(d))
        return code, f"Đã lưu vào {d}\n{out}"

    def _t_wifi_restore(self, folder):
        if not folder:
            return 1, "Chưa chọn thư mục"
        files = list(Path(folder).glob("*.xml"))
        ok = 0
        for f in files:
            c, _ = run_hidden(["netsh", "wlan", "add", "profile", f"filename={f}", "user=all"])
            ok += c == 0
        return (0 if ok else 1), f"Đã nạp {ok}/{len(files)} mạng Wifi"

    def _t_driver_backup(self, _):
        d = self._bak_dir("Driver")
        code, out = run_hidden(["dism", "/online", "/export-driver", f"/destination:{d}"], timeout=3600)
        if code == 0:
            open_target(str(d))
        return code, f"Đã lưu vào {d}\n{out[-400:]}"

    def _t_driver_restore(self, folder):
        if not folder:
            return 1, "Chưa chọn thư mục"
        return run_hidden(["pnputil", "/add-driver", str(Path(folder) / "*.inf"), "/subdirs", "/install"], timeout=3600)

    def _t_wifi_passwords(self, _):
        if FAKE:
            return 0, "Wifi_NhaDuyAnh    →  12345678\nCafe_Sang         →  cafesang2026\nAndroidAP         →  (mạng mở / không lưu mật khẩu)"
        _, out = run_hidden(["netsh", "wlan", "show", "profiles"], timeout=30)
        names = [m.strip() for m in re.findall(r":\s*(.+)$", out or "", re.M) if m.strip() and "<" not in m]
        names = [n for n in names if not re.search(r"(?i)^(none|không)$", n)]
        rows = []
        for n in dict.fromkeys(names):
            _, o = run_hidden(["netsh", "wlan", "show", "profile", f"name={n}", "key=clear"], timeout=30)
            if not o or "SSID" not in o and "Profile" not in o:
                continue
            m = re.search(r"(?im)^\s*(Key Content|Nội dung khóa|Nội dung Khóa)\s*:\s*(.+)$", o)
            rows.append(f"{n:<30} →  {m.group(2).strip() if m else '(mạng mở / không lưu mật khẩu)'}")
        return (0, "\n".join(rows)) if rows else (1, "Máy chưa lưu mạng Wifi nào (hoặc không có card Wifi).")

    def _t_win_key(self, key):
        key = (key or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{5}(-[A-Z0-9]{5}){4}", key):
            return 1, "Key không đúng dạng XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"
        slmgr = r"%windir%\System32\slmgr.vbs"
        c1, o1 = run_hidden(f"cscript //nologo {slmgr} /ipk {key}", shell=True)
        if c1 != 0:
            return c1, o1
        c2, o2 = run_hidden(f"cscript //nologo {slmgr} /ato", shell=True, timeout=180)
        return c2, o1 + "\n" + o2


# ================================================================= MS OFFICE (viết lại từ "Cài đặt Office v4.1", bổ sung theo v4.3 ở officex.py)
# Dùng Office Deployment Tool (ODT) chính chủ của Microsoft: cài Online từ máy chủ Microsoft,
# hoặc Offline từ thư viện đã tải sẵn trong thư mục Soft\Office kế bên exe.
ODT_SETUP_URL = "https://officecdn.microsoft.com/pr/wsus/setup.exe"
ODT_PACK_URL = "https://download.microsoft.com/download/6c1eeb25-cf8b-41d9-8d0d-cc1dbc032140/officedeploymenttool_18925-20138.exe"
OFFICE_APPS = ["Word", "Excel", "PowerPoint", "Outlook", "Access", "Publisher", "OneNote"]
OFFICE_EXES = {"Word": "WINWORD.EXE", "Excel": "EXCEL.EXE", "PowerPoint": "POWERPNT.EXE", "Outlook": "OUTLOOK.EXE",
               "Access": "MSACCESS.EXE", "Publisher": "MSPUB.EXE", "OneNote": "ONENOTE.EXE", "Project": "WINPROJ.EXE",
               "Visio": "VISIO.EXE"}
OFFICE_LANGS = [("en-us", "English (US)"), ("vi-vn", "Tiếng Việt"), ("zh-cn", "Chinese"), ("fr-fr", "French"),
                ("de-de", "German"), ("ko-kr", "Korean"), ("ja-jp", "Japanese"), ("ru-ru", "Russian")]
OFFICE_EDITIONS = [("ProPlus", "Professional Plus (đầy đủ nhất)"), ("Standard", "Standard (doanh nghiệp)"),
                   ("HomeBusiness", "Home & Business"), ("HomeStudent", "Home & Student")]


OFFICE_365_EDITIONS = [("ProPlus", "Microsoft 365 Apps for enterprise (doanh nghiệp lớn)"),
                       ("Business", "Microsoft 365 Apps for business (doanh nghiệp vừa & nhỏ)"),
                       ("HomeStudent", "Microsoft 365 Personal / Family (cá nhân, gia đình)")]


def office_product_id(ver, ed):
    if ver == "365":
        return {"HomeStudent": "O365HomePremRetail", "HomeBusiness": "O365HomePremRetail", "Business": "O365BusinessRetail"}.get(ed, "O365ProPlusRetail")
    return f"{ed}Retail" if ver == "2016" else f"{ed}{ver}Retail"


def office_extra_id(kind, ver):            # kind = ProjectPro / VisioPro
    return f"{kind}Retail" if ver in ("2016", "365") else f"{kind}{ver}Retail"


def office_dir():
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
        d = Path(base) / "Microsoft Office" / "root" / "Office16"
        if d.exists():
            return d
    return None


def office_config(o, source=""):
    """Tạo file cấu hình XML cho ODT từ lựa chọn trên giao diện."""
    ver, ed, bit, lang = o.get("ver", "2024"), o.get("ed", "ProPlus"), o.get("bit", "64"), o.get("lang", "vi-vn")
    apps = set(o.get("apps") or [])
    langs = [lang] + (["en-us"] if o.get("en") and lang != "en-us" else [])
    lang_xml = "".join(f'      <Language ID="{l}" />\n' for l in langs)
    src = f' SourcePath="{source}"' if source else ""
    x = f'<?xml version="1.0" encoding="UTF-8"?>\n<Configuration>\n  <Add OfficeClientEdition="{bit}" Channel="Current"{src}>\n'
    if apps:
        x += f'    <Product ID="{office_product_id(ver, ed)}">\n{lang_xml}'
        for a in OFFICE_APPS:
            if a not in apps:
                x += f'      <ExcludeApp ID="{a}" />\n'
        for a in ("Teams", "Lync", "OneDrive", "Groove", "Bing"):
            x += f'      <ExcludeApp ID="{a}" />\n'
        x += "    </Product>\n"
    if o.get("project"):
        x += f'    <Product ID="{office_extra_id("ProjectPro", ver)}">\n{lang_xml}    </Product>\n'
    if o.get("visio"):
        x += f'    <Product ID="{office_extra_id("VisioPro", ver)}">\n{lang_xml}    </Product>\n'
    x += '  </Add>\n  <Display Level="Full" AcceptEULA="TRUE" />\n'
    if apps:
        x += "  <RemoveMSI />\n"
    x += '  <Property Name="AUTOACTIVATE" Value="0" />\n</Configuration>\n'
    return x


def odt_latest_url():
    """Link gói ODT mới nhất trên trang tải của Microsoft (id=49117); lỗi thì dùng link dự phòng."""
    import requests
    try:
        t = requests.get("https://www.microsoft.com/en-us/download/details.aspx?id=49117", timeout=20,
                         headers={"User-Agent": "Mozilla/5.0"}).text
        m = re.search(r"https://download\.microsoft\.com/download/[^\"'\s]+/officedeploymenttool_[^\"'\s]+\.exe", t)
        if m:
            return m.group(0)
    except Exception:                       # noqa: BLE001
        pass
    return ODT_PACK_URL


class OfficeSetup:
    def __init__(self, eng):
        self.e = eng
        self.busy = ""

    def offline_dir(self):
        return BASE / "Soft" / "Office"

    def has_offline(self):
        d = self.offline_dir()
        return (d / "setup.exe").exists() and (d / "Office" / "Data").exists()

    def status(self):
        d = office_dir()
        installed = [n for n, exe in OFFICE_EXES.items() if d and (d / exe).exists()]
        return {"offline": self.has_offline(), "offline_dir": str(self.offline_dir()), "installed": installed,
                "office_dir": str(d) if d else "", "busy": self.busy}

    def _setup_exe(self):
        """Lấy setup.exe của ODT: ưu tiên bản trong thư viện offline, không thì tải từ Microsoft."""
        if self.has_offline():
            return self.offline_dir() / "setup.exe"
        d = self.e.dl_dir() / "ODT"
        d.mkdir(parents=True, exist_ok=True)
        exe = d / "setup.exe"
        if exe.exists() and exe.stat().st_size > 1_000_000 and time.time() - exe.stat().st_mtime < 30 * 86400:
            return exe
        if FAKE:
            exe.write_bytes(b"0" * 1_100_000)
            return exe
        import requests
        self.e.log("⬇ Đang tải Office Deployment Tool từ Microsoft...")
        try:
            r = requests.get(ODT_SETUP_URL, timeout=60)
            r.raise_for_status()
            exe.write_bytes(r.content)
            return exe
        except Exception as e:              # noqa: BLE001
            self.e.log(f"Không tải được setup.exe trực tiếp ({e}), thử gói ODT...", "warn")
        pack = d / "odt.exe"
        r = requests.get(odt_latest_url(), timeout=120)
        r.raise_for_status()
        pack.write_bytes(r.content)
        run_hidden([str(pack), f"/extract:{d}", "/quiet"], timeout=300)
        if not exe.exists():
            raise RuntimeError("Không lấy được setup.exe của ODT")
        return exe

    def _run(self, label, fn):
        if self.busy or self.e.busy_tool:
            return "Đang chạy một việc khác, chờ xong rồi thử lại."
        self.busy = label

        def job():
            self.e.busy_tool = label
            self.e.log(f"▶ {label}")
            try:
                ok, detail = fn()
            except Exception as e:          # noqa: BLE001
                ok, detail = False, str(e)
            self.e.log(f"{'✔' if ok else '✖'} {label}" + (f": {detail}" if detail else ""), "ok" if ok else "err")
            self.e.st.add_history(label, "MS Office", "Xong" if ok else "Lỗi", detail)
            self.busy = ""
            self.e.busy_tool = ""
        threading.Thread(target=job, daemon=True).start()
        return ""

    def _configure(self, xml, workdir=None, mode="/configure"):
        exe = self._setup_exe()
        cfg = Path(os.environ.get("TEMP", str(BASE))) / f"winaio_office_{int(time.time())}.xml"
        cfg.write_text(xml, encoding="utf-8")
        self.e.log("Cấu hình ODT:\n" + xml.strip(), "dim")
        if FAKE:
            time.sleep(2)
            return True, ""
        code = subprocess.call([str(exe), mode, str(cfg)], cwd=str(workdir or exe.parent), creationflags=CREATE_NO_WINDOW)
        try:
            cfg.unlink()
        except OSError:
            pass
        return code == 0, "" if code == 0 else f"ODT trả mã {code}"

    def install(self, o):
        if not (o.get("apps") or o.get("project") or o.get("visio")):
            return "Chọn ít nhất 1 ứng dụng (hoặc Project / Visio)."
        ver = o.get("ver", "2024")
        name = f"Cài Microsoft Office {ver if ver != '365' else '365'} {o.get('ed', 'ProPlus')} {o.get('bit', '64')}-bit"

        def fn():
            src = str(self.offline_dir()) if self.has_offline() else ""
            self.e.log("📦 Cài OFFLINE từ " + src if src else "🌐 Cài ONLINE: Microsoft tải bộ cài trong lúc cài")
            ok, d = self._configure(office_config(o, src), workdir=src or None)
            if ok and o.get("shortcut", True):
                self.shortcuts()
            return ok, d
        return self._run(name, fn)

    def download_offline(self, o):
        def fn():
            dest = self.offline_dir()
            dest.mkdir(parents=True, exist_ok=True)
            exe = self._setup_exe()
            if exe.parent != dest and not FAKE:
                shutil.copy2(exe, dest / "setup.exe")
            self.e.log(f"⬇ Tải thư viện Office về {dest} (vài GB, mất khá lâu)...")
            return self._configure(office_config(o, str(dest)), workdir=dest, mode="/download")
        return self._run("Tải thư viện Office offline", fn)

    def uninstall(self):
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<Configuration>\n  <Remove All="TRUE" />\n'
               '  <Display Level="Full" AcceptEULA="TRUE" />\n  <RemoveMSI />\n</Configuration>\n')
        return self._run("Gỡ toàn bộ Microsoft Office", lambda: self._configure(xml))

    def shortcuts(self):
        d = office_dir()
        if not d:
            return "Chưa thấy Office (Office16) trên máy."
        made = []
        desk = Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop"
        for n, exe in OFFICE_EXES.items():
            if (d / exe).exists():
                made.append(n)
                if not FAKE and IS_WIN:
                    ps(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{desk / (n + '.lnk')}'); "
                       f"$s.TargetPath='{d / exe}'; $s.Save()", timeout=30)
        self.e.log("🔗 Đã ghim ra Desktop: " + ", ".join(made) if made else "Không có ứng dụng Office nào để ghim.")
        return ""

    @staticmethod
    def _ospp():
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            for sub in ("root\\Office16", "Office16"):
                p = Path(base) / "Microsoft Office" / sub / "ospp.vbs"
                if p.exists():
                    return p
        return None

    def license_status(self):
        p = self._ospp()
        if FAKE:
            return {"ok": True, "out": "LICENSE NAME: Office 24, Office24ProPlus2024R_Retail edition\nLICENSE STATUS:  ---LICENSED---\nLast 5 characters of installed product key: XXXXX"}
        if not p:
            return {"ok": False, "out": "Chưa thấy Office trên máy (không có ospp.vbs)."}
        code, out = run_hidden(f'cscript //nologo "{p}" /dstatus', shell=True, timeout=120)
        return {"ok": code == 0, "out": out}

    def enter_key(self, key):
        key = (key or "").strip().upper()
        if not re.fullmatch(r"[A-Z0-9]{5}(-[A-Z0-9]{5}){4}", key):
            return {"ok": False, "out": "Key không đúng dạng XXXXX-XXXXX-XXXXX-XXXXX-XXXXX"}
        p = self._ospp()
        if FAKE:
            return {"ok": True, "out": "(chạy thử) Product key installation successful\nProduct activation successful"}
        if not p:
            return {"ok": False, "out": "Chưa thấy Office trên máy (không có ospp.vbs)."}
        c1, o1 = run_hidden(f'cscript //nologo "{p}" /inpkey:{key}', shell=True, timeout=120)
        c2, o2 = run_hidden(f'cscript //nologo "{p}" /act', shell=True, timeout=180)
        self.e.st.add_history("Nhập key Office", "MS Office", "Xong" if c2 == 0 else "Lỗi", o1 + "\n" + o2)
        return {"ok": c2 == 0, "out": o1 + "\n" + o2}


# ================================================================= NGUỒN & Ổ USB (gộp từ Power & USB Eject)
BUS = {1: "SCSI", 2: "ATAPI", 3: "ATA", 4: "1394", 5: "SSA", 6: "Fibre", 7: "USB", 8: "RAID", 9: "iSCSI", 10: "SAS",
       11: "SATA", 12: "SD", 13: "MMC", 14: "Virtual", 15: "VHD", 16: "Spaces", 17: "NVMe", 18: "SCM", 19: "UFS"}
VETO = ["Không rõ lý do", "Thiết bị legacy", "Có tệp/cửa sổ đang mở trên ổ", "Ứng dụng Windows đang dùng ổ",
        "Dịch vụ Windows đang dùng ổ", "Có chương trình đang giữ ổ", "Thiết bị khác chặn", "Driver chặn",
        "Yêu cầu không hợp lệ", "Thiếu nguồn", "Thiết bị không thể tắt", "Driver legacy", "Không đủ quyền"]

DISK_PS = r"""
$vols=@{}; Get-Volume -ErrorAction SilentlyContinue | Where-Object DriveLetter | ForEach-Object { $vols[[string]$_.DriveLetter]=$_.FileSystemLabel }
$parts=@(Get-Partition -ErrorAction SilentlyContinue)
$dd=@{}; Get-CimInstance Win32_DiskDrive -ErrorAction SilentlyContinue | ForEach-Object { $dd[[int]$_.Index]=$_ }
$out=@()
foreach($d in Get-CimInstance -Namespace root\Microsoft\Windows\Storage MSFT_Disk){
  $w=$dd[[int]$d.Number]
  $ls=@($parts | Where-Object { $_.DiskNumber -eq $d.Number -and $_.DriveLetter } | ForEach-Object { [string]$_.DriveLetter })
  $out += [ordered]@{ n=[int]$d.Number; name=[string]$d.FriendlyName; bus=[string]$d.BusType; off=[bool]$d.IsOffline;
    ro=[bool]$d.IsReadOnly; size=[double]$d.Size; sys=[bool]($d.IsSystem -or $d.IsBoot);
    pnp=$(if($w){[string]$w.PNPDeviceID}else{''}); media=$(if($w){[string]$w.MediaType}else{''});
    letters=@($ls | ForEach-Object { [ordered]@{ l=$_; label=[string]$vols[$_] } }) }
}
ConvertTo-Json -InputObject @($out) -Depth 4 -Compress
"""

FAKE_DISKS = [
    {"n": 0, "name": "Samsung SSD 980 PRO 1TB", "bus": 17, "off": False, "ro": False, "size": 1e12, "sys": True, "pnp": "", "media": "Fixed hard disk media", "letters": [{"l": "C", "label": "Windows"}]},
    {"n": 1, "name": "WDC WD20EZBX-00AYRA0", "bus": 11, "off": False, "ro": False, "size": 2e12, "sys": False, "pnp": "", "media": "Fixed hard disk media", "letters": [{"l": "D", "label": "Data"}]},
    {"n": 2, "name": "WD Elements 25A2", "bus": 7, "off": False, "ro": False, "size": 4e12, "sys": False, "pnp": "USBSTOR\\DISK", "media": "External hard disk media", "letters": [{"l": "E", "label": "Phim"}, {"l": "F", "label": "Backup"}]},
    {"n": 3, "name": "Samsung PSSD T7", "bus": 7, "off": False, "ro": False, "size": 1e12, "sys": False, "pnp": "SCSI\\DISK", "media": "External hard disk media", "letters": [{"l": "G", "label": "T7"}]},
]


class Power:
    def __init__(self, eng):
        self.e = eng
        self.busy = False
        self.shutdown_at = 0.0
        sa = eng.st.cfg.get("shutdown_at") or 0
        if sa and sa > time.time():
            self.shutdown_at = float(sa)

    # ---- nguồn & phiên
    def force_shutdown(self):
        self.e.log("⏻ TẮT MÁY NGAY (force)", "warn")
        if FAKE or not IS_WIN:
            return True
        try:
            self._shutdown_privilege()
            EWX_SHUTDOWN, EWX_FORCE, EWX_POWEROFF = 0x1, 0x4, 0x8
            if ctypes.windll.user32.ExitWindowsEx(ctypes.c_uint(EWX_SHUTDOWN | EWX_FORCE | EWX_POWEROFF), ctypes.c_uint32(0x80000000)):
                return True
        except Exception:                   # noqa: BLE001
            pass
        subprocess.Popen(["shutdown.exe", "/s", "/f", "/t", "0"], creationflags=CREATE_NO_WINDOW)
        return True

    @staticmethod
    def _shutdown_privilege():
        from ctypes import wintypes
        adv, k32 = ctypes.windll.advapi32, ctypes.windll.kernel32

        class LUID(ctypes.Structure):
            _fields_ = [("Low", wintypes.DWORD), ("High", wintypes.LONG)]

        class TP(ctypes.Structure):
            _fields_ = [("Count", wintypes.DWORD), ("Luid", LUID), ("Attr", wintypes.DWORD)]
        tok = wintypes.HANDLE()
        adv.OpenProcessToken(k32.GetCurrentProcess(), 0x20 | 0x8, ctypes.byref(tok))
        tp = TP(1, LUID(), 0x2)
        adv.LookupPrivilegeValueW(None, "SeShutdownPrivilege", ctypes.byref(tp.Luid))
        adv.AdjustTokenPrivileges(tok, False, ctypes.byref(tp), 0, None, None)
        k32.CloseHandle(tok)

    def lock(self):
        self.e.log("🔒 Khóa máy")
        if FAKE or not IS_WIN:
            return True
        return bool(ctypes.windll.user32.LockWorkStation())

    def switch_user(self):
        self.e.log("👥 Đổi người dùng")
        if FAKE or not IS_WIN:
            return True
        try:
            if ctypes.windll.wtsapi32.WTSDisconnectSession(None, ctypes.c_uint32(0xFFFFFFFF), False):
                return True
        except Exception:                   # noqa: BLE001
            pass
        tsd = Path(os.environ.get("WINDIR", "C:\\Windows")) / "System32" / "tsdiscon.exe"
        if tsd.exists():
            subprocess.Popen([str(tsd)], creationflags=CREATE_NO_WINDOW)
            return True
        return bool(ctypes.windll.user32.LockWorkStation())

    def schedule(self, mode, minutes=0, hh=0, mm=0):
        now_ = dt.datetime.now()
        if mode == "at":
            t = now_.replace(hour=int(hh) % 24, minute=int(mm) % 60, second=0, microsecond=0)
            if t <= now_:
                t += dt.timedelta(days=1)          # giờ này đã qua -> tắt vào ngày mai
        else:
            m = int(minutes)
            if m < 1:
                return "Số phút phải từ 1 trở lên"
            t = now_ + dt.timedelta(minutes=m)
        secs = max(1, int((t - now_).total_seconds()))
        if not FAKE and IS_WIN:
            run_hidden(["shutdown.exe", "/a"])
            code, out = run_hidden(["shutdown.exe", "/s", "/f", "/t", str(secs), "/c", f"{APP_TITLE}: tắt máy theo hẹn giờ"])
            if code != 0:
                return f"Hẹn giờ thất bại (shutdown.exe trả mã {code}). {out}"
        self.shutdown_at = t.timestamp()
        self.e.st.cfg["shutdown_at"] = self.shutdown_at
        self.e.st.save_config(persist=False)
        self.e.log(f"⏱ Đã hẹn ép tắt máy lúc {t:%H:%M} ngày {t:%d/%m}", "warn")
        return ""

    def cancel(self):
        if not FAKE and IS_WIN:
            code, _ = run_hidden(["shutdown.exe", "/a"])
            msg = "Đã hủy hẹn giờ tắt máy." if code == 0 else (
                "Lệnh hẹn giờ đã không còn (có thể đã bị hủy trước đó)." if self.shutdown_at else "Không có lệnh tắt máy nào đang hẹn.")
        else:
            msg = "Đã hủy hẹn giờ tắt máy."
        self.shutdown_at = 0.0
        self.e.st.cfg["shutdown_at"] = 0
        self.e.st.save_config(persist=False)
        self.e.log(msg)
        return msg

    # ---- ổ đĩa
    _dk_cache = (None, 0.0, None)          # (mặt nạ ổ, thời điểm, kết quả)

    def disks(self, force=False):
        if FAKE or not IS_WIN:
            raw = [dict(d) for d in FAKE_DISKS]
        else:
            # v5.11: trang Nguồn & Ổ USB hỏi 6 giây / lần -> chỉ chạy lại PowerShell khi cắm / rút ổ, hoặc quá 30 giây
            mask = ctypes.windll.kernel32.GetLogicalDrives()
            m0, t0, r0 = self._dk_cache
            if not force and r0 is not None and m0 == mask and time.time() - t0 < 30:
                return r0
            code, out = ps(DISK_PS, timeout=60)
            try:
                raw = json.loads(out[out.index("["):])
            except Exception:               # noqa: BLE001
                return {"err": out[:300] or f"mã {code}", "disks": []}
        for d in raw:
            media = (d.get("media") or "").lower()
            b = str(d.get("bus", "")).strip()
            d["bus_name"] = BUS.get(int(b), "Khác") if b.isdigit() else (b or "Khác")   # Windows trả số hoặc chữ (USB, SATA...)
            d["size_text"] = human(d.get("size") or 0)
            d["external"] = (d["bus_name"].upper() in ("USB", "1394", "SD", "MMC") or "external" in media
                             or "removable" in media) and not d.get("sys")
        res = {"err": "", "disks": raw}
        if IS_WIN and not FAKE:
            self._dk_cache = (ctypes.windll.kernel32.GetLogicalDrives(), time.time(), res)
        return res

    def _disk(self, n):
        return next((d for d in self.disks(force=True)["disks"] if int(d["n"]) == int(n)), None)

    @staticmethod
    def _flush_dismount(letter, dismount=True):
        """Ghi hết dữ liệu đang đệm xuống ổ, rồi dismount (tháo ổ khỏi hệ thống tệp)."""
        from ctypes import wintypes
        k32 = ctypes.windll.kernel32
        k32.CreateFileW.restype = ctypes.c_void_p
        k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                                    wintypes.DWORD, ctypes.c_void_p]
        h = k32.CreateFileW(f"\\\\.\\{letter}:", 0xC0000000, 3, None, 3, 0, None)
        if not h or h == ctypes.c_void_p(-1).value:
            return f"{letter}: không mở được (lỗi {k32.GetLastError()})"
        try:
            k32.FlushFileBuffers(ctypes.c_void_p(h))
            if not dismount:
                return f"{letter}: đã ghi hết"
            ret = ctypes.c_ulong()
            locked = k32.DeviceIoControl(ctypes.c_void_p(h), 0x00090018, None, 0, None, 0, ctypes.byref(ret), None)
            ok = k32.DeviceIoControl(ctypes.c_void_p(h), 0x00090020, None, 0, None, 0, ctypes.byref(ret), None)
            if not ok:
                return f"{letter}: dismount lỗi {k32.GetLastError()}"
            return f"{letter}: " + ("đã ghi hết + dismount" if locked else "đã ghi hết + dismount ép (có chương trình đang mở tệp)")
        finally:
            k32.CloseHandle(ctypes.c_void_p(h))

    @staticmethod
    def _eject(pnp):
        """Yêu cầu Windows tháo thiết bị (giống Safely Remove Hardware). Trả '' nếu được, ngược lại lý do."""
        cm = ctypes.windll.cfgmgr32
        dev = ctypes.c_uint32()
        if cm.CM_Locate_DevNodeW(ctypes.byref(dev), ctypes.c_wchar_p(pnp), 0) != 0:
            return "Không tìm thấy thiết bị"
        targets = []
        parent = ctypes.c_uint32()
        if cm.CM_Get_Parent(ctypes.byref(parent), dev, 0) == 0:
            targets.append(parent.value)          # thường là thiết bị USB chứa ổ (USB\VID_...)
        targets.append(dev.value)
        reason = "Không rõ lý do"
        for t in targets:
            veto = ctypes.c_int(0)
            name = ctypes.create_unicode_buffer(260)
            r = cm.CM_Request_Device_EjectW(ctypes.c_uint32(t), ctypes.byref(veto), name, 260, 0)
            if r == 0 and veto.value == 0:
                return ""
            v = veto.value
            reason = (VETO[v] if 0 <= v < len(VETO) else f"Mã {v}") + (f" — {name.value}" if name.value else "") + f" (CR={r})"
        return reason

    def safe_remove(self, n):
        if self.busy:
            return {"ok": False, "msg": "Đang xử lý một ổ khác, thử lại sau giây lát."}
        self.busy = True
        try:
            d = self._disk(n)
            if not d:
                return {"ok": False, "msg": "Không thấy ổ này nữa (đã rút?)"}
            nm = d["name"]
            self.e.log(f"⏏ Safely Remove: {nm}")
            if FAKE or not IS_WIN:
                time.sleep(1)
                FAKE_DISKS[:] = [x for x in FAKE_DISKS if x["n"] != int(n)]
                msg = f"✓ Đã tháo an toàn “{nm}”. Có thể rút ổ ra."
                self.e.log(msg, "ok")
                return {"ok": True, "msg": msg}
            for l in d.get("letters") or []:
                self._flush_dismount(l["l"], dismount=False)
            why = self._eject(d["pnp"]) if d.get("pnp") else "Không có mã thiết bị"
            if not why:
                msg = f"✓ Đã tháo an toàn “{nm}”. Có thể rút ổ ra."
                self.e.log(msg, "ok")
                return {"ok": True, "msg": msg}
            msg = f"✗ Windows từ chối: {why}\n→ Đóng chương trình / cửa sổ đang mở tệp trên ổ rồi thử lại, hoặc dùng “Ép ngắt ổ”."
            self.e.log(msg, "err")
            return {"ok": False, "msg": msg}
        finally:
            self.busy = False

    def force_remove(self, n):
        if self.busy:
            return {"ok": False, "msg": "Đang xử lý một ổ khác, thử lại sau giây lát."}
        self.busy = True
        try:
            d = self._disk(n)
            if not d:
                return {"ok": False, "msg": "Không thấy ổ này nữa (đã rút?)"}
            nm = d["name"]
            self.e.log(f"⚡ Ép ngắt: {nm}", "warn")
            if FAKE or not IS_WIN:
                time.sleep(1.2)
                for x in FAKE_DISKS:
                    if x["n"] == int(n):
                        x["off"] = True
                msg = f"✓ Đã ngắt ổ “{nm}”. Có thể rút ra."
                self.e.log(msg, "ok")
                return {"ok": True, "msg": msg}
            for l in d.get("letters") or []:
                self.e.log("  " + self._flush_dismount(l["l"]))
            code, out = ps(f"Set-Disk -Number {int(n)} -IsOffline $true", timeout=60)
            self.e.log("  Disk → Offline (tạm thời)" if code == 0 else f"  Không đặt được Offline: {out[:200]}")
            why = self._eject(d["pnp"]) if d.get("pnp") else "Không có mã thiết bị"
            if not why:
                msg = f"✓ Đã ngắt ổ “{nm}”. Có thể rút ra."
            elif code == 0:
                msg = (f"! Windows vẫn chưa cho tháo ({why}).\n✓ Nhưng ổ đã được ghi hết dữ liệu + dismount + Offline → AN TOÀN để rút. "
                       "Cắm lại hoặc khởi động lại máy, ổ sẽ tự Online.")
            else:
                msg = f"✗ Không ngắt được ({why}). Hãy tắt máy rồi rút ổ."
            self.e.log(msg, "ok" if (not why or code == 0) else "err")
            return {"ok": not why or code == 0, "msg": msg}
        finally:
            self.busy = False


# ================================================================= TEST MÁY: PIN LAPTOP
FAKE_BATTERY = {"has": True, "ac": False, "charging": False, "pct": 78, "left_min": 214,
                "batteries": [{"name": "DELL 9JRV0", "maker": "SMP", "chem": "LiP", "serial": "1234",
                               "design": 54000, "full": 46310, "cycles": 312, "health": 86}]}


def battery_info():
    """% pin hiện tại (GetSystemPowerStatus) + độ chai pin từ báo cáo powercfg /batteryreport của Windows."""
    if FAKE or not IS_WIN:
        return json.loads(json.dumps(FAKE_BATTERY))

    class SPS(ctypes.Structure):
        _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte), ("saver", ctypes.c_ubyte),
                    ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]
    st = SPS()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st))
    has = not (st.flag & 128) and st.flag != 255
    res = {"has": has, "ac": st.ac == 1, "charging": bool(st.flag & 8), "pct": st.pct if st.pct <= 100 else None,
           "left_min": (st.life // 60) if st.life not in (0xFFFFFFFF, 4294967295) else None, "batteries": []}
    if not has:
        return res
    out = Path(os.environ.get("TEMP", str(BASE))) / "winaio_battery.xml"
    run_hidden(["powercfg", "/batteryreport", "/xml", "/output", str(out)], timeout=60)
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(out).getroot()
        ns = {"b": root.tag.split("}")[0].strip("{")} if root.tag.startswith("{") else {}
        q = (lambda e, t: e.findtext(f"b:{t}", default="", namespaces=ns)) if ns else (lambda e, t: e.findtext(t, default=""))
        for b in root.iter(f"{{{ns['b']}}}Battery" if ns else "Battery"):
            design, full = int(q(b, "DesignCapacity") or 0), int(q(b, "FullChargeCapacity") or 0)
            res["batteries"].append({"name": q(b, "Id"), "maker": q(b, "Manufacturer"), "chem": q(b, "Chemistry"),
                                     "serial": q(b, "SerialNumber"), "design": design, "full": full,
                                     "cycles": int(q(b, "CycleCount") or 0) or None,
                                     "health": round(full * 100 / design) if design else None})
    except Exception as e:                  # noqa: BLE001
        res["err"] = f"Không đọc được báo cáo pin: {e}"
    finally:
        try:
            out.unlink()
        except OSError:
            pass
    return res


def battery_report_html():
    if FAKE or not IS_WIN:
        return ""
    out = Path(os.environ.get("TEMP", str(BASE))) / f"BaoCaoPin_{os.environ.get('COMPUTERNAME', 'PC')}.html"
    code, txt = run_hidden(["powercfg", "/batteryreport", "/output", str(out)], timeout=60)
    if code != 0 or not out.exists():
        return txt or "Không tạo được báo cáo pin"
    os.startfile(str(out))                   # noqa: S606
    return ""


# ================================================================= TEST MÁY: SỨC KHỎE Ổ CỨNG (SMART)
DISK_HEALTH_PS = r"""
$ErrorActionPreference='SilentlyContinue'
$fp=@{}; Get-CimInstance -Namespace root\wmi -ClassName MSStorageDriver_FailurePredictStatus | ForEach-Object { $fp[(($_.InstanceName -replace '_\d+$','')).ToUpper()]=[bool]$_.PredictFailure }
$pnp=@{}; Get-CimInstance Win32_DiskDrive | ForEach-Object { $pnp[[string]$_.Index]=([string]$_.PNPDeviceID).ToUpper() }
$out=@(Get-PhysicalDisk | Sort-Object { [int]$_.DeviceId } | ForEach-Object {
  $r=$_ | Get-StorageReliabilityCounter
  $id=[string]$_.DeviceId; $pf=$null; if($pnp[$id] -and $fp.ContainsKey($pnp[$id])){ $pf=$fp[$pnp[$id]] }
  [ordered]@{ id=[int]$id; name=[string]$_.FriendlyName; media=[string]$_.MediaType; bus=[string]$_.BusType; size=[math]::Round($_.Size/1GB);
    health=[string]$_.HealthStatus; op=[string]($_.OperationalStatus -join ', '); serial=([string]$_.SerialNumber).Trim(); fw=[string]$_.FirmwareVersion;
    temp=$r.Temperature; tmax=$r.TemperatureMax; wear=$r.Wear; hours=$r.PowerOnHours; starts=$r.StartStopCycleCount;
    rerr=$r.ReadErrorsTotal; werr=$r.WriteErrorsTotal; runc=$r.ReadErrorsUncorrected; wunc=$r.WriteErrorsUncorrected; predict=$pf } })
ConvertTo-Json -InputObject $out -Depth 3 -Compress
"""

FAKE_DISK_HEALTH = [
    {"id": 0, "name": "Samsung SSD 980 PRO 1TB", "media": "SSD", "bus": "NVMe", "size": 932, "health": "Healthy", "op": "OK",
     "serial": "S5GXNF0R123456", "fw": "5B2QGXA7", "temp": 41, "tmax": 68, "wear": 6, "hours": 5120, "starts": 1830,
     "rerr": 0, "werr": 0, "runc": 0, "wunc": 0, "predict": False},
    {"id": 1, "name": "WDC WD20EZBX-00AYRA0", "media": "HDD", "bus": "SATA", "size": 1863, "health": "Warning", "op": "OK",
     "serial": "WD-WX12A3456789", "fw": "01.01A01", "temp": 47, "tmax": 55, "wear": None, "hours": 28750, "starts": 4210,
     "rerr": 12, "werr": 0, "runc": 3, "wunc": 0, "predict": False},
]


def disk_health():
    """Sức khỏe từng ổ: trạng thái Windows, dự báo hỏng SMART, nhiệt độ, độ hao mòn SSD, giờ chạy, lỗi đọc / ghi."""
    if FAKE or not IS_WIN:
        raw = json.loads(json.dumps(FAKE_DISK_HEALTH))
    else:
        code, out = ps(DISK_HEALTH_PS, timeout=120)
        try:
            raw = json.loads(out[out.index("["):])
        except Exception:                   # noqa: BLE001
            return {"err": out[:300] or f"mã {code}", "disks": []}
    for d in raw:
        h = (d.get("health") or "").lower()
        why = []
        if h in ("unhealthy", "2"):
            why.append("Windows báo ổ LỖI")
        if d.get("predict"):
            why.append("SMART dự báo ổ sắp hỏng")
        if (d.get("runc") or 0) + (d.get("wunc") or 0) > 0:
            why.append(f"{(d.get('runc') or 0) + (d.get('wunc') or 0)} lỗi đọc / ghi không sửa được")
        bad = bool(why)
        warn = []
        if h in ("warning", "1"):
            warn.append("Windows cảnh báo ổ")
        if (d.get("wear") or 0) >= 80:
            warn.append(f"SSD đã hao mòn {d['wear']}%")
        lim = 70 if (d.get("media") or "").upper() == "SSD" or (d.get("bus") or "").upper() == "NVME" else 55
        if (d.get("temp") or 0) >= lim:
            warn.append(f"Nhiệt độ cao {d['temp']}°C")
        if (d.get("rerr") or 0) + (d.get("werr") or 0) > 0 and not bad:
            warn.append(f"{(d.get('rerr') or 0) + (d.get('werr') or 0)} lỗi đọc / ghi đã tự sửa")
        d["verdict"] = "bad" if bad else ("warn" if warn else "ok")
        d["notes"] = why + warn
        ssd = (d.get("media") or "").upper() == "SSD" or (d.get("bus") or "").upper() == "NVME"
        d["life"] = (100 - d["wear"]) if ssd and isinstance(d.get("wear"), (int, float)) else None   # chỉ SSD mới có hao mòn
    return {"err": "", "disks": raw}


# ================================================================= HỆ THỐNG: KHỞI ĐỘNG ĐẶC BIỆT
FAKE_BOOT_ENTRIES = [{"id": "{9dea862c-5cdd-4e70-acc1-f32b344d4795}", "name": "Windows Boot Manager"},
                     {"id": "{a1b2c3d4-0000-1111-2222-333344445555}", "name": "UEFI: SanDisk Ultra USB 3.0"},
                     {"id": "{b2c3d4e5-6666-7777-8888-999900001111}", "name": "UEFI: WDC WD20EZBX"}]


def firmware_type():
    if FAKE or not IS_WIN:
        return "UEFI"
    t = ctypes.c_uint(0)
    try:
        if ctypes.windll.kernel32.GetFirmwareType(ctypes.byref(t)):
            return {1: "Legacy BIOS", 2: "UEFI"}.get(t.value, "Không rõ")
    except Exception:                       # noqa: BLE001
        pass
    return "Không rõ"


def boot_status():
    if FAKE or not IS_WIN:
        return {"fw": "UEFI", "safe_now": False, "safe_set": "", "entries": FAKE_BOOT_ENTRIES}
    _, cur = run_hidden(["bcdedit", "/enum", "{current}"], timeout=30)
    m = re.search(r"^\s*safeboot\s+(\S+)", cur or "", re.I | re.M)
    fw = firmware_type()
    return {"fw": fw, "safe_now": bool(ctypes.windll.user32.GetSystemMetrics(67)),
            "safe_set": m.group(1) if m else "", "entries": boot_entries() if fw == "UEFI" else []}


def boot_entries():
    """Danh sách mục khởi động trong UEFI (ổ cứng, USB, mạng...) từ bcdedit /enum firmware."""
    _, out = run_hidden(["bcdedit", "/enum", "firmware", "/v"], timeout=30)
    res = []
    for blk in re.split(r"\r?\n\s*\r?\n", out or ""):
        lines = [l for l in blk.splitlines() if l.strip() and not set(l.strip()) <= set("-")]
        kv = [re.split(r"\s{2,}", l.strip(), maxsplit=1) for l in lines]
        kv = [x for x in kv if len(x) == 2]
        gid = next((v for _, v in kv if re.fullmatch(r"\{[0-9a-fA-F-]{36}\}", v)), "")
        if not gid:
            continue
        name = next((v for k, v in kv if k.lower() in ("description", "mô tả", "beschreibung", "descripción")), "")
        if not name:                          # Windows ngôn ngữ khác: lấy giá trị chữ đầu tiên không phải mã / đường dẫn
            name = next((v for _, v in kv if not re.match(r"^(\{|partition=|\\\\|\d+$|Yes$|No$|Có$|Không$)", v)), "")
        if name and "fwbootmgr" not in gid.lower():
            res.append({"id": gid, "name": name})
    return res


def _restart(args, label):
    if FAKE or not IS_WIN:
        return 0, f"(chạy thử) {label}"
    return run_hidden(["shutdown.exe"] + args, timeout=30)


def boot_action(kind, arg=""):
    """kind: bios / recovery / once (arg = mã ổ) / safe (arg = minimal|network|cmd) / normal."""
    if kind == "bios":
        if firmware_type() != "UEFI":
            return "Máy đang khởi động kiểu Legacy BIOS nên Windows không đưa thẳng vào BIOS được. Khởi động lại rồi bấm phím vào BIOS của hãng (thường là F2, Del, F10, Esc)."
        code, out = _restart(["/r", "/fw", "/t", "0"], "vào BIOS / UEFI")
        return "" if code == 0 else f"Không vào được BIOS: {out}"
    if kind == "recovery":
        code, out = _restart(["/r", "/o", "/t", "0"], "menu Recovery nâng cao")
        return "" if code == 0 else f"Không mở được menu Recovery: {out}"
    if kind == "once":
        if not re.fullmatch(r"\{[0-9a-fA-F-]{36}\}", arg or ""):
            return "Mục khởi động không hợp lệ"
        if not FAKE and IS_WIN:
            code, out = run_hidden(["bcdedit", "/set", "{fwbootmgr}", "bootsequence", arg], timeout=30)
            if code != 0:
                return f"Không đặt được ổ khởi động: {out}"
        code, out = _restart(["/r", "/t", "0"], "khởi động vào ổ đã chọn")
        return "" if code == 0 else out
    if kind == "safe":
        mode = {"minimal": "minimal", "network": "network", "cmd": "minimal"}.get(arg)
        if not mode:
            return "Kiểu Safe Mode không hợp lệ"
        if not FAKE and IS_WIN:
            code, out = run_hidden(["bcdedit", "/set", "{current}", "safeboot", mode], timeout=30)
            if code != 0:
                return f"Không đặt được Safe Mode: {out}"
            if arg == "cmd":
                run_hidden(["bcdedit", "/set", "{current}", "safebootalternateshell", "yes"], timeout=30)
            else:
                run_hidden(["bcdedit", "/deletevalue", "{current}", "safebootalternateshell"], timeout=30)
        code, out = _restart(["/r", "/t", "0"], "vào Safe Mode")
        return "" if code == 0 else out
    if kind == "normal":
        if not FAKE and IS_WIN:
            run_hidden(["bcdedit", "/deletevalue", "{current}", "safebootalternateshell"], timeout=30)
            code, out = run_hidden(["bcdedit", "/deletevalue", "{current}", "safeboot"], timeout=30)
            if code != 0 and "safeboot" in boot_status().get("safe_set", "safeboot"):
                return f"Không tắt được Safe Mode: {out}"
        return ""
    return "Lệnh không hợp lệ"


# ================================================================= API cho giao diện
class Api:
    def __init__(self, eng, app=None):
        self._e = eng
        self._s = eng.st
        self._app = app
        self._admin = False
        self._logged = False                 # v5.7: phải nhập mật khẩu Admin khi mở tool
        self._upd_ok = False                 # v5.9: bắt buộc đang là bản mới nhất mới dùng được tool
        self._level = ""                     # v5.8: "full" (thấy tất cả) hoặc "limited" (ẩn ACTIVE, KHO PHẦN MỀM)
        self._upd = {}
        self._quit_fn = None
        if not getattr(Api, "CUR", None):          # 1 màn đen cho cả tool
            Api.CUR = curtain.Curtain(DATA, log=self._e.log, on_change=self._cur_change)
            try:
                Api.CUR.recover()
            except Exception:               # noqa: BLE001
                pass
            shutil.rmtree(Path(DATA) / "Tools" / "Win11Builder", ignore_errors=True)   # v7.7: Win11 Builder chạy trong tool, bỏ exe cũ
        if not getattr(Api, "_LINK_AUTO", False) and IS_WIN and not FAKE and "--selftest" not in sys.argv:
            Api._LINK_AUTO = True            # v7.14: tự kiểm tra link tải định kỳ (mặc định 7 ngày / lần, chạy ngầm)
            threading.Thread(target=self._links_auto, daemon=True).start()
        if "--autorun" in sys.argv:          # v6.7: ISO làm bằng Custom ISO - lần đăng nhập đầu tự cài phần mềm đã chọn
            threading.Thread(target=self._autorun, daemon=True).start()

    def _autorun(self):
        f = Path(DATA) / "autorun.json"
        if not f.exists():
            return
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except Exception:                   # noqa: BLE001
            return
        names, offline = d.get("apps") or [], {norm_name(n) for n in d.get("offline") or []}
        try:
            f.rename(f.with_name("autorun.done.json"))
        except OSError:
            pass
        time.sleep(3)
        apps = {}
        for g in self._s.groups():
            for a in g["apps"]:
                apps.setdefault(norm_name(a["name"]), a)
        local = [apps[norm_name(n)]["id"] for n in names if norm_name(n) in apps and norm_name(n) in offline]
        net = [apps[norm_name(n)]["id"] for n in names if norm_name(n) in apps and norm_name(n) not in offline]
        if local:                            # bộ cài đã có sẵn trong ISO: cài ngay, không cần mạng
            self._e.log(f"💿 Custom ISO: cài {len(local)} phần mềm có sẵn bộ cài trong máy (không cần mạng).", "ok")
            self._e.enqueue(local)
        if not net:
            return
        self._e.log(f"💿 Custom ISO: chờ có mạng để cài {len(net)} phần mềm còn lại...", "dim")
        import requests
        for _ in range(180):                 # chờ mạng tối đa ~15 phút
            try:
                requests.get("https://api.github.com", timeout=5)
                break
            except Exception:               # noqa: BLE001
                time.sleep(5)
        self._e.log(f"💿 Custom ISO: bắt đầu cài {len(net)} phần mềm qua mạng.", "ok")
        self._e.enqueue(net)

    def _need_admin(self):
        if not self._admin:
            raise PermissionError("Cần mở khóa Admin")

    # ---- đọc
    @staticmethod
    def _machine():
        return (os.environ.get("COMPUTERNAME") or platform.node() or "may").upper()

    # ---- v6.7: CUSTOM ISO (giao diện trong Win AIO, build bằng Win11 Builder nhúng sẵn)
    CISO_DEF = {"iso": "", "edition": "", "tz": "SE Asia Standard Time", "optimize": True, "cleanup": True,
                "tweaks": ["nobitlocker", "noads", "showext", "nofaststart", "oldmenu", "numlock", "noedgefirst"],
                "ctx": ["takeown", "cmdhere", "pshere", "copyto", "moveto", "restartexp"],
                "appx": None, "apps": [], "pcname": "", "user": "Admin", "pass": "", "tpm": True, "msa": True, "out_dir": "",
                "drivers": True, "wifi_auto": True, "lang": "English", "open_done": True, "offline": False,
                "x_other": "", "x_updates": "", "x_fonts": "", "x_lang": "", "x_lang_def": True, "x_script": ""}

    def ciso_info(self):
        st = dict(self.CISO_DEF)
        st.update(self._s.cfg.get("custom_iso") or {})
        cat = extra.ciso_catalog()
        if st.get("appx") is None:          # mặc định như Win11 Builder: gỡ app "An toàn" (trừ MSN Weather)
            st["appx"] = [a["key"] for a in cat["appx"] if a["safety"] == "safe" and a["key"] != "weather"]
        return {"cat": cat, "state": st, "out_default": str(Path(DATA) / "ISO"), "langs": mgr.ISO_LANGS,
                "presets": [{"id": p["id"], "name": p["name"], "apps": p.get("apps") or []} for p in self._s.preset_list()],
                "run": getattr(self, "_ciso_run", None)}

    # ---- v7.0: Chiếm quyền file / app đang giữ file · Máy chạy nổi model AI nào (llmfit)
    def tk_info(self, paths):
        r = fileown.info(paths or [])
        fileown.lockers_cache["last"] = r["lockers"]
        return r

    def tk_kill(self, pids):
        return fileown.kill(pids or [])

    def tk_ctx(self, on=None):
        """Mục "Take Ownership" trong menu chuột phải: on=None -> chỉ đọc trạng thái."""
        if FAKE:
            self._tkctx = getattr(self, "_tkctx", False) if on is None else bool(on)
            return self._tkctx
        if on is not None:
            code, out = ps(ctx_ps(["own"], add=bool(on)), timeout=60)
            self._e.log(out.strip() or ("Đã thêm" if on else "Đã gỡ") + " Take Ownership", "ok" if code == 0 else "err")
        import winreg
        try:
            winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Classes\*\shell\WinAIO.TakeOwn"))
            return True
        except OSError:
            return False

    def llm_open(self, mode="tui"):
        return fileown.llm_open(mode)

    # ---- v7.5: MÀN ĐEN MÁY KHÁCH chạy ngay trong Win AIO (code Maintenance Curtain chuyển sang Python - curtain.py)
    def _cur_change(self, on):
        """Bật màn đen -> thu nhỏ Win AIO (người remote vẫn mở lại được); tắt -> hiện lại."""
        try:
            w = self._app.win if self._app else None
            if w:
                w.minimize() if on else w.restore()
        except Exception:                   # noqa: BLE001
            pass

    def cur_get(self):
        c = dict(curtain.DEF)
        c.update(self._s.cfg.get("curtain") or {})
        return {"cfg": c, "templates": {k: list(v) for k, v in curtain.TEMPLATES.items()}, "status": self.CUR.status()}

    def cur_save(self, cfg):
        c = {k: v for k, v in (cfg or {}).items() if k in curtain.DEF}
        self._s.cfg["curtain"] = {**(self._s.cfg.get("curtain") or {}), **c}
        self._s.save_config()
        return True

    def cur_on(self, cfg):
        self.cur_save(cfg)
        return self.CUR.start(self.cur_get()["cfg"])

    def cur_off(self):
        return self.CUR.stop("nút Tắt / Xong")

    def cur_preview(self, cfg):
        return self.CUR.preview({**self.cur_get()["cfg"], **(cfg or {})})

    def cur_apply(self, cfg):
        self.cur_save(cfg)
        return self.CUR.apply(self.cur_get()["cfg"])

    def cur_bell(self):
        return curtain.Curtain.bell()

    def cur_status(self):
        return self.CUR.status()

    def cur_mini(self):
        self._cur_change(True)
        return True

    def img_data(self, path):
        """v7.7: ảnh logo cho khung xem trước màn đen (chỉ file ảnh, tối đa 4 MB) -> data URL."""
        p = Path(str(mgr.absp(path or "")))
        ext = p.suffix.lower().lstrip(".")
        if ext not in ("png", "jpg", "jpeg", "gif", "bmp") or not p.is_file() or p.stat().st_size > 4 << 20:
            return None
        return f"data:image/{'jpeg' if ext == 'jpg' else ext};base64," + base64.b64encode(p.read_bytes()).decode()

    def ollama_info(self):
        return fileown.ollama_info()

    def ollama_run(self, name):
        return fileown.ollama_run(name)

    def ai_gpu(self):
        """GPU mạnh nhất + RAM của máy (đã đọc sẵn ở Thông tin máy) - để chấm app tạo ảnh / AI có chạy nổi không."""
        si = self._e.sysinfo or {}
        gs = sorted(si.get("gpu") or [], key=lambda g: g.get("vram") or 0, reverse=True)
        g = gs[0] if gs else {}
        ram = (si.get("ram") or {}).get("total") or 0
        return {"name": g.get("name", ""), "vram": g.get("vram") or 0, "ram": ram, "all": [x.get("name", "") for x in gs]}

    def ciso_status(self):
        return getattr(self, "_ciso_run", None)

    def ciso_wifi(self):
        return extra.wifi_current()

    def _ciso_get_iso(self, j, lang="English"):
        """Tải ISO Windows 11 mới nhất (bản gồm Home/Pro/Edu) chính chủ Microsoft vào Data\\ISO rồi chọn luôn cho Custom ISO."""
        r = mgr.iso_download(j, "11", lang or "English", "x64", "")
        cur = dict(self._s.cfg.get("custom_iso") or {})
        cur.update({"iso": r["path"], "edition": "", "lang": lang or "English"})
        self._s.cfg["custom_iso"] = cur
        self._s.save_config()
        return r

    # ---- v6.9: tải sẵn bộ cài phần mềm vào ISO (cài Win xong không cần mạng)
    SILENT = {"msi": "/qn /norestart", "wix": "/qn /norestart", "nullsoft": "/S", "inno": "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-",
              "burn": "/quiet /norestart"}

    def _wg_offline(self, pkg, dest):
        """winget download: lấy file cài + manifest (biết tham số cài im lặng). Trả (file, tham số) hoặc (None, lỗi)."""
        tmp = dest / ("_wg_" + re.sub(r"[^A-Za-z0-9.]+", "_", pkg))
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        code, out = run_hidden(["winget", "download", "--id", pkg, "-e", "--source", "winget", "-d", str(tmp), "--scope", "machine",
                                "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity"], timeout=1800)
        if code != 0 or not any(f.suffix.lower() != ".yaml" for f in tmp.iterdir()):
            code, out = run_hidden(["winget", "download", "--id", pkg, "-e", "--source", "winget", "-d", str(tmp),
                                    "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity"], timeout=1800)
        files = [f for f in tmp.iterdir() if f.is_file() and f.suffix.lower() != ".yaml"]
        if not files:
            shutil.rmtree(tmp, ignore_errors=True)
            return None, " ".join((out or "").split())[-160:] or f"mã {code}"
        f = max(files, key=lambda x: x.stat().st_size)
        if f.suffix.lower() in (".msix", ".msixbundle", ".appx", ".appxbundle"):
            shutil.rmtree(tmp, ignore_errors=True)
            return None, "gói MSIX (cài qua mạng)"
        y = "\n".join(x.read_text(encoding="utf-8", errors="ignore") for x in tmp.glob("*.yaml"))
        sw = re.search(r"^\s*Silent:\s*(.+?)\s*$", y, re.M) or re.search(r"^\s*SilentWithProgress:\s*(.+?)\s*$", y, re.M)
        typ = (re.search(r"^\s*(?:Nested)?InstallerType:\s*(\w+)", y, re.M) or [None, ""])[1].lower()
        args = sw.group(1).strip("'\"") if sw else self.SILENT.get("msi" if f.suffix.lower() == ".msi" else typ, "")
        final = dest / f"{pkg}_{f.name}" if not f.name.lower().startswith(pkg.split(".")[-1].lower()) else dest / f.name
        if final.exists():
            final.unlink()
        shutil.move(str(f), final)
        shutil.rmtree(tmp, ignore_errors=True)
        return final, args

    def _ciso_offline(self, j, apps, pkg):
        """Tải bộ cài các phần mềm đã chọn vào C:\\WinAIO\\Data\\Downloads trong ISO, sửa nguồn nút (bản trong ISO) thành file đó.
        Nút không tải sẵn được (app Store, lệnh, Office...) giữ nguyên -> cài qua mạng như cũ."""
        e = self._e
        if e.cur or e.queue:
            raise RuntimeError("Đang cài phần mềm trong tab Cài phần mềm WIN - đợi cài xong rồi build ISO.")
        dest = pkg / "Data" / "Downloads"
        dest.mkdir(parents=True, exist_ok=True)
        import sqlite3
        db = sqlite3.connect(str(pkg / "Data" / "winaio.db"))
        ok, skip, tot = [], [], 0
        try:
            for n, a in enumerate(apps, 1):
                src, kind = fix_src(a["src"]).strip(), src_kind(fix_src(a["src"]))
                j["pct"], j["text"] = int((n - 1) * 100 / max(1, len(apps))), f"Tải sẵn bộ cài {n}/{len(apps)}: {a['name']}..."
                f, args = None, a.get("args") or ""
                try:
                    if FAKE:
                        time.sleep(0.3)
                        if kind in ("web", "github", "winget") and not (kind == "winget" and wg_source(src[7:]) == "msstore"):
                            f = dest / (re.sub(r"[^\w.-]+", "_", a["name"]) + "_setup.exe")
                            f.write_bytes(b"MZ" + b"0" * 1024)
                        else:
                            skip.append(f"{a['name']} (cài qua mạng)")
                            continue
                    elif kind == "winget" and wg_source(src[7:].strip()) == "winget":
                        f, args = self._wg_offline(src[7:].strip(), dest)
                        if f is None:
                            skip.append(f"{a['name']} ({args})")
                            continue
                    elif kind in ("web", "github"):
                        url = src
                        if kind == "github":
                            url, _tag = resolve_github(src)
                        e.cur = {"id": -1, "name": a["name"], "phase": "", "pct": 0}
                        try:
                            p = e._download(url)
                        finally:
                            e.cur = None
                        if not isinstance(p, Path) or not p.exists():
                            skip.append(f"{a['name']} (link là trang web, cài qua mạng)")
                            continue
                        f = dest / f"{a['id']}_{p.name}"          # thêm mã nút: 2 phần mềm cùng tên file setup.exe không đè nhau
                        shutil.copy2(p, f)
                    else:
                        skip.append(f"{a['name']} (cài qua mạng)" if kind in ("winget",) else f"{a['name']} (giữ nguyên)")
                        continue
                    tot += f.stat().st_size
                    db.execute("UPDATE apps SET src=?, args=? WHERE id=?", ("Data\\Downloads\\" + f.name, args, a["id"]))
                    ok.append(a["name"])
                except Exception as ex:     # noqa: BLE001
                    skip.append(f"{a['name']} ({str(ex)[:80]})")
            db.commit()
        finally:
            db.close()
        self._e.log(f"💿 Custom ISO: đã tải sẵn {len(ok)} bộ cài ({tot / 1e9:.2f} GB) vào ISO" +
                    (f"; cài qua mạng: {', '.join(skip)}" if skip else ""), "ok" if ok else "warn")
        return {"ok": ok, "skip": skip, "size": tot}

    def _ciso_thread(self, b):
        """v7.7: Win11 Builder chạy ngay trong Win AIO (w11b.py) - tiến độ + nhật ký hiện ở thanh dưới tab Custom ISO."""
        R = self._ciso_run
        try:
            r = b.build()
        except Exception as e:              # noqa: BLE001
            r = {"ok": False, "text": "Build lỗi: " + str(e)}
        R.update({"phase": "done" if r.get("ok") else "fail", "ok": bool(r.get("ok")), "text": r["text"], "pct": 100 if r.get("ok") else R.get("pct", 0)})
        self._e.log("💿 Custom ISO: " + r["text"] + (f" → {r['out']}" if r.get("ok") else ""), "ok" if r.get("ok") else "warn")
        self._ciso_b = None
        if r.get("ok") and (self.ciso_info()["state"] or {}).get("open_done", True) and IS_WIN:
            subprocess.Popen(["explorer", "/select,", r["out"]])

    def ciso_cancel(self):
        b = getattr(self, "_ciso_b", None)
        if not b:
            return False
        if FAKE:
            b.set()
            return True
        b.stop()
        self._ciso_run["text"] = "Đang hủy và dọn dẹp..."
        return True

    def ciso_save(self, st):
        cur = dict(self._s.cfg.get("custom_iso") or {})
        cur.update({k: v for k, v in (st or {}).items() if k in self.CISO_DEF})
        self._s.cfg["custom_iso"] = cur
        self._s.save_config()
        return True

    def _ciso_build(self, j, st):
        """Ghi lựa chọn vào config.json của Win11 Builder rồi mở Win11 Builder --autobuild (đọc ISO xong tự build).
        Có chọn phần mềm: đóng gói Win AIO + danh sách cài vào C:\\WinAIO, lần đăng nhập đầu Win AIO tự mở và cài."""
        self.ciso_save(st)
        st = self.ciso_info()["state"]
        iso = str(mgr.absp(st.get("iso") or ""))
        if not st.get("iso") or (not FAKE and not Path(iso).is_file()):
            raise RuntimeError("Hãy chọn file ISO Windows gốc.")
        if getattr(self, "_ciso_b", None):
            raise RuntimeError("Đang build một ISO khác - đợi xong hoặc bấm ⏹ Hủy build.")
        j["pct"], j["text"] = -1, "Chuẩn bị build..."
        out_dir = Path(mgr.absp(st.get("out_dir"))) if st.get("out_dir") else Path(DATA) / "ISO"
        ed = (st.get("edition") or "").strip()
        tagname = re.sub(r"[^A-Za-z0-9]+", "_", ed.replace("Windows ", "Win")).strip("_") or "Windows"
        out = out_dir / f"Custom_{tagname}_{time.strftime('%Y%m%d_%H%M')}.iso"
        names = []
        by_id = {a["id"]: a for g in self._s.groups() for a in g["apps"]}
        for i in st.get("apps") or []:
            a = by_id.get(int(i))
            if a and (a.get("src") or "").strip():
                names.append(a["name"])
        folder = script = shortcuts = ""
        off = {}
        if names:
            j["text"] = f"Đóng gói Win AIO + {len(names)} phần mềm vào C:\\WinAIO..."
            root = Path(DATA) / "CustomISO"
            pkg = root / "WinAIO"
            shutil.rmtree(pkg, ignore_errors=True)
            (pkg / "Data").mkdir(parents=True, exist_ok=True)
            if getattr(sys, "frozen", False):
                shutil.copy2(sys.executable, pkg / EXE_NAME)
            else:
                (pkg / EXE_NAME).write_text("bản chạy bằng Python - không có exe", encoding="utf-8")
            data = Path(DATA)
            if (data / "config.json").exists():
                shutil.copy2(data / "config.json", pkg / "Data" / "config.json")
            for m in data.glob(".seed_*"):          # để exe trong ISO không chép đè dữ liệu nhúng sẵn lên danh sách này
                shutil.copy2(m, pkg / "Data" / m.name)
            import sqlite3
            with self._s.lock:
                dst = sqlite3.connect(str(pkg / "Data" / "winaio.db"))
                self._s.db.backup(dst)
                dst.close()
            off = {}
            if st.get("offline"):
                off = self._ciso_offline(j, [by_id[int(i)] for i in st.get("apps") or [] if int(i) in by_id], pkg)
            (pkg / "Data" / "autorun.json").write_text(json.dumps(
                {"apps": names, "offline": off.get("ok", []), "from": APP_VERSION, "time": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False, indent=1), encoding="utf-8")
            script_p = root / "WinAIO_LanDau.cmd"
            script_p.write_text("@echo off\r\nrem Win AIO > Custom ISO: lan dang nhap dau mo Win AIO de tu cai phan mem da chon\r\n"
                                f'start "" "C:\\WinAIO\\{EXE_NAME}" --autorun\r\n', encoding="ascii")
            folder, script = str(pkg), str(script_p)
            shortcuts = f"{EXE_NAME}|Win AIO by Duy Anh|1|0"
        drv = {"rst": {}, "wifi": ""}
        if st.get("drivers", True):
            j["text"] = "Tải driver Intel RST + Wi-Fi bản mới nhất..."
            try:
                drv = extra.ciso_drivers(j)
                self._e.log(f"💿 Custom ISO: driver {drv['text']} sẽ được thêm vào ISO", "dim")
            except Exception as e:          # noqa: BLE001
                self._e.log(f"💿 Custom ISO: không tải được driver Intel ({e}) - vẫn build, không thêm driver", "warn")
                drv = {"rst": {}, "wifi": ""}
        wifi = {"ssid": "", "pass": "", "sec": "WPA2PSK"}
        if st.get("wifi_auto", True):
            try:
                wifi = extra.wifi_current() or wifi
            except Exception:               # noqa: BLE001
                pass
        if not FAKE:
            out_dir.mkdir(parents=True, exist_ok=True)
            need = max(20e9, 3 * Path(iso).stat().st_size)
            free = shutil.disk_usage(out_dir).free
            if free < need:
                raise RuntimeError(f"Ổ chứa {out_dir} chỉ còn {free / 1e9:.0f} GB trống, cần khoảng {need / 1e9:.0f} GB để build. "
                                   "Dọn bớt hoặc chọn ổ khác trong ⚙ Thiết lập ISO.")
        ua = {"tz": st.get("tz") or "SE Asia Standard Time", "edition": ed, "pcname": st.get("pcname") or "", "user": st.get("user") or "",
              "pass": st.get("pass") or "", "tpm": bool(st.get("tpm", True)), "msa": bool(st.get("msa", True))}
        if wifi.get("ssid"):
            ua.update({"wifi_ssid": wifi["ssid"], "wifi_pass": wifi.get("pass", ""), "wifi_sec": wifi.get("sec") or "WPA2PSK"})
        absx = lambda k: str(mgr.absp(st[k])) if (st.get(k) or "").strip() else ""      # noqa: E731
        job = {"iso": iso, "out": str(out), "edition": ed, "rst": drv.get("rst") or {}, "wifi": drv.get("wifi", ""), "folder": folder,
               "shortcuts": [{"rel": EXE_NAME, "name": "Win AIO by Duy Anh", "desktop": True, "startup": False}] if shortcuts else [],
               "script": script, "scripts": [absx("x_script")] if absx("x_script") else [], "other": absx("x_other"), "updates": absx("x_updates"),
               "fonts": absx("x_fonts"), "lang_dir": absx("x_lang"), "lang_default": bool(st.get("x_lang_def", True)),
               "tweaks": st.get("tweaks") or [], "ctx": st.get("ctx") or [], "appx": st.get("appx") or [], "ua": ua,
               "optimize": bool(st.get("optimize", True)), "cleanup": bool(st.get("cleanup", True))}
        extra_txt = (f" · tải sẵn {len(off['ok'])} bộ cài" if names and off.get("ok") else "") + (f" · driver {drv['text']}" if drv.get("wifi") else "") + (f" · Wi-Fi {wifi['ssid']}" if wifi.get("ssid") else "")
        R = self._ciso_run = {"phase": "build", "ok": None, "out": str(out), "t0": time.time(), "pct": 0, "step": "Chuẩn bị...", "log": [],
                              "text": f"Đang build {out.name}{extra_txt}"}

        def _log(t, kind=""):
            R["log"].append({"t": time.strftime("%H:%M:%S"), "s": t, "k": kind})
            del R["log"][:-400]
            if kind in ("step", "ok", "warn", "err") and not t.startswith("  "):
                self._e.log("💿 " + t.strip("■ "), {"step": "dim"}.get(kind, kind))

        def _prog(p, t):
            R["pct"], R["step"] = p, t
        if FAKE:
            self._ciso_last = job
            stop = threading.Event()
            self._ciso_b = stop

            def fake_run():
                steps = ["Dọn dẹp", "Chuẩn bị driver và font", "Chép file từ ISO", "Giữ lại các phiên bản đã chọn", "Thêm RST vào boot.wim (màn hình cài Win)",
                         "Tùy biến install.wim (driver, cập nhật, app, tinh chỉnh...)", "Tối ưu dung lượng install.wim", "Tạo file ISO"]
                for n, nm in enumerate(steps):
                    _log("■ " + nm, "step")
                    for f in range(5):
                        if stop.is_set():
                            R.update({"phase": "fail", "ok": False, "text": "Đã hủy build."})
                            self._ciso_b = None
                            return _log("Đã hủy.", "warn")
                        _prog(round((n + f / 5) / len(steps) * 100, 1), f"Bước {n + 1}/{len(steps)}: {nm} — {f * 20}%")
                        _log(f"  > dism.exe /English ... ({f * 20}%)", "dim")
                        time.sleep(0.25)
                R.update({"phase": "done", "ok": True, "pct": 100, "text": f"✔ Đã tạo xong {out.name} (5.62 GB) sau 18:04"})
                _log("HOÀN TẤT (18:04): " + str(out), "ok")
                self._ciso_b = None
            threading.Thread(target=fake_run, daemon=True).start()
            return {"text": f"Chạy thử: đang build {out.name}" + (f" kèm {len(names)} phần mềm" if names else "") + " (Win11 Builder chạy ngay trong Win AIO).",
                    "out": str(out), "apps": names}
        out_dir.mkdir(parents=True, exist_ok=True)
        b = w11b.Builder(job, _log, _prog)
        err = b.prepare()
        if err:
            self._ciso_run = None
            raise RuntimeError(err)
        self._ciso_b = b
        threading.Thread(target=self._ciso_thread, args=(b,), daemon=True, name="ciso").start()
        self._e.log(f"💿 Custom ISO: bắt đầu build ngay trong Win AIO → {out}{extra_txt}", "ok")
        return {"text": f"Đang build ngay trong Win AIO (Win11 Builder {w11b.VERSION}), ISO xuất ra {out}" +
                        (f". Cài Win xong, Win AIO tự cài {len(names)} phần mềm ở lần đăng nhập đầu" +
                         (f" ({len(off['ok'])} bộ cài có sẵn trong ISO, không cần mạng" + (f"; {len(off['skip'])} cài qua mạng)" if off.get('skip') else ")")
                          if off.get("ok") else " (cần mạng)") + "." if names else ".") + " Theo dõi tiến độ ở thanh dưới tab Custom ISO.",
                "out": str(out), "apps": names}

    def ui_scale_save(self, v):
        """Bản TEST v6.3: lưu tỷ lệ cỡ nút (tab Cài phần mềm WIN) riêng cho từng máy (theo tên máy)."""
        v = max(50, min(200, int(v)))
        sc = self._s.cfg.setdefault("ui_scale", {})
        sc[self._machine()] = v
        self._s.save_config()
        return {"ok": True, "machine": self._machine(), "value": v}

    def init(self):
        return {"title": APP_TITLE, "version": APP_VERSION,
                "ui_scale": (self._s.cfg.get("ui_scale") or {}).get(self._machine(), 100), "machine": self._machine(), "repo": REPO, "browser": getattr(self, "_browser", False), "theme": self._s.cfg.get("theme", "light"), "skin": self._s.cfg.get("skin", "default"),
                "tools": [{"id": t[0], "group": t[1], "label": t[2], "confirm": t[5], "kind": t[3], "fn": t[4]} for t in TOOLS],
                "quick": [{"label": q[0], "target": q[1]} for q in QUICK], "is_win": IS_WIN or FAKE,
                "iso_langs": mgr.ISO_LANGS,
                "iso_mg": [{"icon": i, "name": n, "url": ISO_MG + u, "note": d} for i, n, u, d in ISO_MG_PAGES],
                "iso_nt": [{"icon": i, "name": n, "url": u, "note": d} for i, n, u, d in ISO_NT],
                }

    def _full(self):
        return self._level == "full"

    def _need_full(self):
        if not self._full():
            raise PermissionError("Chức năng này cần đăng nhập đầy đủ")

    def groups(self):
        gs = self._s.groups()
        if not self._full():                 # đăng nhập thường: ẩn nhóm ACTIVE, KHO PHẦN MỀM
            gs = [g for g in gs if (g.get("name") or "").strip().upper() not in LIMITED_HIDE]
        return {"columns": self._s.columns(), "layout": self._s.layout(), "groups": gs,
                "fit_n": self._s.cfg.get("fit_n") if self._s.layout() == "fit" else None,
                "tabs": self._s.cfg.get("app_tabs")}

    # ---- bản TEST v6.1: nhãn "Đã có trên máy" / "Update" trong Cài phần mềm WIN
    _INST_SKIP = {"pc", "app", "desktop", "setup", "lts", "for", "the", "windows", "win", "tool", "test", "thay", "ms"}

    @staticmethod
    def _vtuple(v):
        return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])

    def _reg_programs(self):
        try:
            return [p for p in mgr.programs_list() if p.get("name")]
        except Exception:                   # noqa: BLE001
            return []

    def _app_installed(self, a, progs, files):
        """(đã có?, phiên bản) theo: file portable đã tải trong thư mục tải về / phần mềm đã cài trong Windows."""
        kind, src = src_kind(a["src"]), (a["src"] or "").strip()
        if kind in ("cmd", "open", "none", "embed", "ps"):
            return None
        if kind == "office":
            for p in progs:
                if re.match(r"Microsoft (Office|365)", p["name"], re.I):
                    return p.get("ver") or ""
            return None
        if kind == "github" and "|" in src:          # bản portable tool đã tải: tên file / thư mục khớp mẫu + tên repo
            head, pat = src.split("|", 1)
            repo = re.sub(r"[^a-z0-9]", "", head.split(":", 1)[1].split("@")[0].rsplit("/", 1)[-1].lower()) if not head.lower().startswith("page:") else ""
            try:
                pp = pat.strip().rsplit("/", 1)[-1] if head.lower().startswith("page:") else pat.strip()   # trang tải: chỉ lấy phần tên file
                name_rx = re.compile(pp, re.I) if pp else None
            except re.error:
                name_rx = None
            for f in files:
                stem = re.sub(r"\.(zip|7z|rar|exe|msi)$", "", f, flags=re.I)
                if repo and repo not in re.sub(r"[^a-z0-9]", "", f.lower()):
                    continue
                if name_rx and any(name_rx.search(x) for x in (f, stem + ".zip", stem + ".exe")):
                    m = re.search(r"(\d+(?:\.\d+)+)", f)
                    return m.group(1) if m else ""
        base = re.sub(r"\(.*?\)", " ", a["name"]).lower()
        toks = [t for t in re.findall(r"[a-z0-9]+", base.replace("+", " ")) if t not in self._INST_SKIP]
        if not toks:
            return None
        for p in progs:
            ptoks = set(re.findall(r"[a-z0-9]+", p["name"].lower().replace("+", " ")))
            if all(t in ptoks for t in toks):
                return p.get("ver") or ""
        return None

    def apps_installed(self):
        """{id nút: phiên bản đang có} cho các nút đã có trên máy (nhanh, không cần mạng)."""
        if FAKE:
            out = {}
            for g in self.groups()["groups"]:
                for a in g["apps"]:
                    if a["name"] in ("Google Chrome", "Zalo PC", "7-Zip", "UltraViewer", "VLC Media Player", "Foxit PDF Reader", "WordCraft",
                                     "Transub-Player", "UniKey", "Notepad++", "CapCap", "PotPlayer"):
                        out[str(a["id"])] = "1.0"
            return out
        progs = self._reg_programs()
        try:
            dd = self._e.dl_dir()
            files = [p.name for p in dd.iterdir()] if dd.exists() else []
        except Exception:                   # noqa: BLE001
            files = []
        out = {}
        for g in self.groups()["groups"]:
            for a in g["apps"]:
                v = self._app_installed(a, progs, files)
                if v is not None:
                    out[str(a["id"])] = v
        return out

    def _apps_check_update(self, j):
        """So phần mềm đã có trên máy với bản mới nhất: winget (winget upgrade) + GitHub / trang tải (bản phát hành mới nhất)."""
        j["pct"], j["text"] = -1, "Đang xem phần mềm nào đã có trên máy..."
        inst = self.apps_installed()
        apps = [a for g in self.groups()["groups"] for a in g["apps"]]
        upd = {}
        if FAKE:
            time.sleep(1.2)
            for a in apps:
                if a["name"] in ("Google Chrome", "Zalo PC", "Transub-Player", "CapCap"):
                    upd[str(a["id"])] = {"ver": "1.0", "new": "2.0"}
            return {"installed": inst, "update": upd, "text": f"Có {len(upd)} phần mềm có bản mới (chạy thử)."}
        # 1) winget
        j["text"] = "Đang hỏi winget phần mềm nào có bản mới (10 - 40 giây)..."
        try:
            wu = {r["id"].lower(): r for r in mgr.wg_upgrades(j)}
        except Exception as e:              # noqa: BLE001
            wu = {}
            self._e.log("Kiểm tra update winget lỗi: " + str(e), "err")
        for a in apps:
            if src_kind(a["src"]) == "winget":
                r = wu.get(a["src"].split(":", 1)[1].strip().lower())
                if r:
                    upd[str(a["id"])] = {"ver": r["ver"], "new": r["new"]}
                    inst.setdefault(str(a["id"]), r["ver"])
        # 2) GitHub / Codeberg / trang tải: chỉ các nút đã có trên máy
        gh = [a for a in apps if src_kind(a["src"]) == "github" and str(a["id"]) in inst]
        for i, a in enumerate(gh):
            j["pct"], j["text"] = int(i * 100 / max(1, len(gh))), f"Đang xem bản mới nhất của {a['name']}..."
            have = inst.get(str(a["id"]), "")
            if not self._vtuple(have):
                continue
            try:
                url, tag = resolve_github(a["src"])
            except Exception:               # noqa: BLE001
                continue
            m = re.search(r"(\d+(?:\.\d+)+)", url.rsplit("/", 1)[-1]) or re.search(r"(\d+(?:\.\d+)+)", tag or "")
            new = m.group(1) if m else ""
            if new and self._vtuple(new) > self._vtuple(have):
                upd[str(a["id"])] = {"ver": have, "new": new}
        return {"installed": inst, "update": upd, "text": f"Đã kiểm tra {len(inst)} phần mềm đã có trên máy - {len(upd)} phần mềm có bản mới."}

    def tabs_save(self, tabs):
        """Bản TEST v6.0: lưu cách chia tab nhỏ của Cài phần mềm WIN (tên, biểu tượng, màu, danh sách id nhóm theo thứ tự)."""
        self._need_admin()
        out = []
        for t in tabs or []:
            if not isinstance(t, dict):
                continue
            out.append({"icon": str(t.get("icon") or "📦")[:4], "name": (str(t.get("name") or "").strip() or "Tab mới")[:40],
                        "color": str(t.get("color") or "#64748b")[:9], "groups": [int(x) for x in t.get("groups") or [] if str(x).lstrip("-").isdigit()]})
        self._s.cfg["app_tabs"] = out
        self._s.save_config(persist=self._s.on_disk)
        return True

    def sort_group(self, gid):
        """Xếp các nút trong nhóm theo tên A → Z."""
        self._need_admin()
        st = self._s
        with st.lock:
            ids = [r[0] for r in st.db.execute("SELECT id FROM apps WHERE group_id=? ORDER BY name COLLATE NOCASE", (int(gid),))]
            for k, x in enumerate(ids):
                st.db.execute("UPDATE apps SET ord=? WHERE id=?", (k, x))
            st.commit()
        return True

    def set_layout(self, mode):
        self._need_admin()
        self._s.cfg["layout"] = mode if mode in ("fit", "grid", "columns") else "fit"
        self._s.cfg["layout_v211"] = True
        self._s.save_config()
        return True

    def auto_arrange(self, sort_apps=False):
        """Tự sắp xếp nhóm: chia các nhóm vào cột sao cho chiều cao đều nhau (giữ thứ tự nhóm);
        kiểu Lưới: nhóm nhiều nút lên trước để mỗi hàng cao gần bằng nhau. Tùy chọn xếp nút A-Z."""
        self._need_admin()
        st = self._s
        n = st.columns()
        with st.lock:
            rows = st.db.execute("SELECT g.id, (SELECT COUNT(*) FROM apps a WHERE a.group_id=g.id) FROM groups g "
                                 "ORDER BY " + ("gpos, id" if st.layout() == "grid" else "col, ord, id")).fetchall()
            h, ords = [0] * n, [0] * n
            for gid, cnt in rows:                    # cột dọc: nhóm kế tiếp vào cột đang thấp nhất
                c = min(range(n), key=lambda i: (h[i], i))
                st.db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (c, ords[c], gid))
                h[c] += 2 + cnt
                ords[c] += 1
            for k, (gid, _) in enumerate(sorted(rows, key=lambda r: -r[1])):
                st.db.execute("UPDATE groups SET gpos=? WHERE id=?", (k, gid))
            if sort_apps:
                for gid, _ in rows:
                    ids = [r[0] for r in st.db.execute("SELECT id FROM apps WHERE group_id=? ORDER BY name COLLATE NOCASE", (gid,))]
                    for k, x in enumerate(ids):
                        st.db.execute("UPDATE apps SET ord=? WHERE id=?", (k, x))
            st.commit()
        return True

    def set_columns(self, n):
        self._need_admin()
        self._s.cfg["columns"] = max(2, min(6, int(n)))
        self._s.save_config()
        if self._s.layout() == "columns":
            with self._s.lock:
                self._s.auto_columns(all_groups=True)    # chia lại các nhóm cho đều theo số cột mới
                self._s.commit()
        return True

    _done_cache = (None, None, 0)
    _si_obj, _si_n = None, 0

    def state(self, since=0, si=None):
        """Gọi 0,7 giây / lần: chỉ gửi phần thay đổi (thông tin máy chỉ gửi lại khi đổi, đếm 'xong hôm nay' chỉ tính lại khi có nhật ký mới)."""
        e = self._e
        with e.lock:
            logs = [l for l in e.logs if l[0] > since]
            q = list(e.queue)
        today = dt.datetime.now().strftime("%d/%m/%Y")
        hv = getattr(self._s, "hist_ver", 0)
        if self._done_cache[:2] != (today, hv):
            with self._s.lock:
                n = self._s.db.execute("SELECT COUNT(*) FROM history WHERE ts LIKE ? AND status IN ('Xong','Đã mở trang web')",
                                       (today + "%",)).fetchone()[0]
            self._done_cache = (today, hv, n)
        done_today = self._done_cache[2]
        if e.sysinfo is not self._si_obj:              # giữ tham chiếu -> so "is" chắc chắn, không nhầm khi đọc lại
            self._si_obj, self._si_n = e.sysinfo, self._si_n + 1
        siv = self._si_n
        pref = {str(k): (v["prog"].get("pct", 0) if not v["ev"].is_set() else 100) for k, v in list(e.pref.items())}
        return {"logs": logs, "cur": e.cur, "queue": q, "pref": pref, "batch": [e.batch_i, e.batch_n], "results": e.results,
                "checks": e.checks, "winget": e.winget, "admin": self._admin, "full": self._full(), "busy_tool": e.busy_tool, "si": siv,
                "sysinfo": None if (si is not None and si == siv) else e.sysinfo,
                "done_today": done_today, "running": bool(e.worker and e.worker.is_alive()),
                "shutdown_at": e.power.shutdown_at, "now": time.time(), "upd": self._upd,
                "wg_checked": getattr(e, "wg_checked", 0), "upg_n": getattr(e, "upg_n", None)}

    def history(self, limit=1000):
        with self._s.lock:
            return [dict(r) for r in self._s.db.execute("SELECT * FROM history ORDER BY id DESC LIMIT ?", (int(limit),))]

    def settings(self):
        self._need_admin()
        c = self._s.cfg
        return {"download_dir": c.get("download_dir"), "keep_installer": c.get("keep_installer", True),
                "winget_auto": c.get("winget_auto", True), "link_auto": c.get("link_auto", True), "link_last": c.get("link_last") or 0, "shop_name": c.get("shop_name") or "Hoàng Phát 360", "prefetch": c.get("prefetch", True), "winget": self._e.winget, "data_dir": str(DATA), "dl_path": str(self._e.dl_path()), "on_disk": self._s.on_disk}

    # ---- đăng nhập khi mở tool (v5.7)
    def login_info(self):
        return {"title": APP_TITLE, "version": APP_VERSION, "logged": self._logged and self._upd_ok}

    def _pw_level(self, pw):
        c = self._s.cfg
        if hash_pw(pw or "", DEFAULT_PW_SALT) == FULL_PW_HASH:
            return "full"
        if hash_pw(pw or "", c.get("admin_salt", "")) == c.get("admin_hash"):
            return "limited"
        return ""

    def login(self, pw):
        lv = self._pw_level(pw)
        if not lv:
            time.sleep(0.6)                 # chậm lại khi đoán mò
            return {"ok": False}
        self._logged, self._level = True, lv
        if "--selftest" in sys.argv:
            self._upd_ok = True
        return {"ok": True, "full": lv == "full", "auto_update": "--selftest" not in sys.argv}

    def check_pw(self, pw):
        """Hỏi lại mật khẩu khi vào tab Cài đặt: đúng thì mở khóa Admin luôn."""
        return self.unlock(pw)

    # ---- admin
    def unlock(self, pw):
        lv = self._pw_level(pw)
        if lv:
            if lv == "full":
                self._level = "full"        # nhập mật khẩu đầy đủ -> hiện luôn các nhóm bị ẩn
            self._admin = True
            self._e.log("🔓 Đã mở khóa Admin: hiện nút ✎ để sửa tên, đổi nguồn.")
            return True
        return False

    def lock_admin(self):
        self._admin = False
        self._e.log("🔒 Đã khóa Admin.")
        return True

    def save_settings(self, d):
        self._need_admin()
        for k in ("download_dir", "keep_installer", "winget_auto", "link_auto", "shop_name", "prefetch"):
            if k in d:
                self._s.cfg[k] = d[k]
        self._s.save_config()
        return True

    def set_theme(self, t):
        self._s.cfg["theme"] = "dark" if t == "dark" else "light"
        self._s.save_config()
        return True

    def set_skin(self, k):
        """Giao diện: chỉ còn Mặc định · Sáng (v4.8)."""
        self._s.cfg["skin"], self._s.cfg["theme"] = "default", "light"
        self._s.save_config()
        return True

    # ---- sửa nút / nhóm (chỉ Admin)
    def save_app(self, a):
        self._need_admin()
        st = self._s
        with st.lock:
            vals = (a.get("icon", "").strip(), a.get("name", "").strip() or "Nút mới", a.get("src", "").strip(),
                    a.get("args", "").strip(), a.get("note", "").strip(), int(a["group_id"]))
            if a.get("id"):
                old = st.app(int(a["id"]))
                if old and old["group_id"] != int(a["group_id"]):      # đổi nhóm -> xuống cuối nhóm mới
                    o = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (int(a["group_id"]),)).fetchone()[0]
                    st.db.execute("UPDATE apps SET ord=? WHERE id=?", (o, int(a["id"])))
                st.db.execute("UPDATE apps SET icon=?, name=?, src=?, args=?, note=?, group_id=? WHERE id=?", vals + (int(a["id"]),))
            else:
                o = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (int(a["group_id"]),)).fetchone()[0]
                st.db.execute("INSERT INTO apps(icon, name, src, args, note, group_id, ord) VALUES(?,?,?,?,?,?,?)", vals + (o,))
            st.commit()
        self._e.log(f"✎ Đã lưu nút: {vals[1]}")
        return True

    def delete_app(self, aid):
        self._need_admin()
        with self._s.lock:
            self._s.db.execute("DELETE FROM apps WHERE id=?", (int(aid),))
            self._s.commit()
        return True

    def move_app(self, aid, delta):
        self._need_admin()
        st = self._s
        a = st.app(int(aid))
        if not a:
            return False
        with st.lock:
            ids = [r[0] for r in st.db.execute("SELECT id FROM apps WHERE group_id=? ORDER BY ord, id", (a["group_id"],))]
            i = ids.index(a["id"])
            j = max(0, min(len(ids) - 1, i + int(delta)))
            ids.insert(j, ids.pop(i))
            for k, x in enumerate(ids):
                st.db.execute("UPDATE apps SET ord=? WHERE id=?", (k, x))
            st.commit()
        return True

    def save_group(self, gid, name):
        self._need_admin()
        st = self._s
        name = (name or "").strip().upper() or "NHÓM MỚI"
        with st.lock:
            if gid:
                st.db.execute("UPDATE groups SET name=? WHERE id=?", (name, int(gid)))
            else:                                   # nhóm mới -> cuối cột đang ngắn nhất
                n = st.columns()
                h = [0] * n
                for col, napps in st.db.execute("SELECT g.col, (SELECT COUNT(*) FROM apps a WHERE a.group_id=g.id) FROM groups g"):
                    h[min(int(col or 0), n - 1)] += 2 + napps
                c = min(range(n), key=lambda i: (h[i], i))
                o = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM groups WHERE col=?", (c,)).fetchone()[0]
                gp = st.db.execute("SELECT COALESCE(MAX(gpos),-1)+1 FROM groups").fetchone()[0]
                new_id = st.db.execute("INSERT INTO groups(name, ord, col, gpos) VALUES(?,?,?,?)", (name, o, c, gp)).lastrowid
                st.commit()
                return new_id
            st.commit()
        return True

    def delete_group(self, gid):
        self._need_admin()
        with self._s.lock:
            self._s.db.execute("DELETE FROM apps WHERE group_id=?", (int(gid),))
            self._s.db.execute("DELETE FROM groups WHERE id=?", (int(gid),))
            self._s.commit()
        return True

    def move_group(self, gid, way):
        """way: up / down (trong cột), left / right (sang cột bên cạnh, giữ vị trí hàng)."""
        self._need_admin()
        st = self._s
        n = st.columns()
        if st.layout() == "grid":
            # Lưới: đổi chỗ với ô bên cạnh (trái / phải) hoặc ô ngay trên / dưới (cách n ô)
            with st.lock:
                ids = [r[0] for r in st.db.execute("SELECT id FROM groups ORDER BY gpos, id")]
                i = ids.index(int(gid))
                if st.layout() == "fit":            # tự vừa màn hình: chỉ đổi thứ tự trước / sau
                    way = {"left": "prev", "up": "prev", "right": "next", "down": "next"}.get(way, way)
                step = {"left": -1, "right": 1, "up": -n, "down": n, "prev": -1, "next": 1}.get(way, 0)
                if way == "left" and i % n == 0 or way == "right" and (i % n == n - 1 or i == len(ids) - 1):
                    return False
                j = i + step
                if j >= len(ids):
                    j = len(ids) - 1              # hàng dưới chưa đủ ô -> xuống cuối
                if j < 0 or j == i:
                    return False
                ids[i], ids[j] = ids[j], ids[i]
                for k, x in enumerate(ids):
                    st.db.execute("UPDATE groups SET gpos=? WHERE id=?", (k, x))
                st.commit()
            return True
        with st.lock:
            rows = st.db.execute("SELECT id, col FROM groups ORDER BY col, ord, id").fetchall()
            cols = [[] for _ in range(n)]
            for gid_, col in rows:
                cols[min(int(col or 0), n - 1)].append(gid_)
            c = next(i for i, x in enumerate(cols) if int(gid) in x)
            i = cols[c].index(int(gid))
            if way in ("up", "down", -1, 1):
                j = max(0, min(len(cols[c]) - 1, i + (-1 if way in ("up", -1) else 1)))
                if j == i:
                    return False
                cols[c].insert(j, cols[c].pop(i))
            else:
                c2 = c + (-1 if way == "left" else 1)
                if not 0 <= c2 < n:
                    return False
                cols[c2].insert(min(i, len(cols[c2])), cols[c].pop(i))
            for ci, ids in enumerate(cols):
                for k, x in enumerate(ids):
                    st.db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (ci, k, x))
            st.commit()
        return True

    def drop_group(self, gid, target=None, after=False, col=None):
        """Kéo thả nhóm: đặt nhóm gid ngay trước / sau nhóm target (kiểu Lưới / Tự vừa màn hình: theo thứ tự;
        kiểu Cột dọc: vào cột của target). target rỗng + col: đưa xuống cuối cột col."""
        self._need_admin()
        st = self._s
        gid = int(gid)
        target = int(target) if target not in (None, "", 0) else None
        if target == gid:
            return False
        with st.lock:
            if st.layout() == "grid":
                ids = [r[0] for r in st.db.execute("SELECT id FROM groups ORDER BY gpos, id")]
                ids.remove(gid)
                k = ids.index(target) + (1 if after else 0) if target in ids else len(ids)
                ids.insert(k, gid)
                for i, x in enumerate(ids):
                    st.db.execute("UPDATE groups SET gpos=? WHERE id=?", (i, x))
            else:
                n = st.columns()
                cols = [[] for _ in range(n)]
                for g_, c_ in st.db.execute("SELECT id, col FROM groups ORDER BY col, ord, id").fetchall():
                    cols[min(int(c_ or 0), n - 1)].append(g_)
                for c_ in cols:
                    if gid in c_:
                        c_.remove(gid)
                if target is not None:
                    c = next((i for i, c_ in enumerate(cols) if target in c_), 0)
                    cols[c].insert(cols[c].index(target) + (1 if after else 0), gid)
                else:
                    cols[max(0, min(n - 1, int(col or 0)))].append(gid)
                for ci, c_ in enumerate(cols):
                    for k, x in enumerate(c_):
                        st.db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (ci, k, x))
            st.commit()
        return True

    def fit_save(self, cols):
        """Kiểu Tự vừa màn hình: lưu cách chia nhóm vào cột (tool tự tính lần đầu) -> lần sau giữ nguyên,
        nút ◀ ▲ ▼ ▶ / kéo thả di chuyển chính xác. cols = [[id nhóm cột 1...], [cột 2...], ...]."""
        st = self._s
        with st.lock:
            for ci, ids in enumerate(cols):
                for k, x in enumerate(ids):
                    st.db.execute("UPDATE groups SET col=?, ord=? WHERE id=?", (ci, k, int(x)))
            st.cfg["fit_n"] = len(cols)
            st.commit()
        st.save_config(persist=st.on_disk)
        return True

    def fit_reset(self):
        self._need_admin()
        self._s.cfg.pop("fit_n", None)
        self._s.save_config(persist=self._s.on_disk)
        return True

    # ---- tab Web
    def web_list(self):
        return self._s.web_list()

    def web_save(self, w):
        self._need_admin()
        st = self._s
        url = (w.get("url") or "").strip()
        if url and not re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I):
            url = "https://" + url
        name = (w.get("name") or "").strip() or re.sub(r"^https?://(www\.)?", "", url).split("/")[0] or "Trang web"
        grp = (w.get("grp") or "").strip().upper() or "HAY DÙNG"
        icon = (w.get("icon") or "").strip() or "🌐"
        with st.lock:
            if w.get("id"):
                st.db.execute("UPDATE weblinks SET grp=?, icon=?, name=?, url=? WHERE id=?", (grp, icon, name, url, int(w["id"])))
            else:
                o = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM weblinks").fetchone()[0]
                st.db.execute("INSERT INTO weblinks(grp, icon, name, url, ord) VALUES(?,?,?,?,?)", (grp, icon, name, url, o))
            st.commit()
        return True

    # ---- Hồ sơ cài đặt (preset)
    def preset_list(self):
        return self._s.preset_list()

    def preset_save(self, p):
        self._need_admin()
        st = self._s
        name = (p.get("name") or "").strip() or "Hồ sơ mới"
        row = (name, (p.get("icon") or "📋").strip(), json.dumps([str(x) for x in p.get("apps") or []], ensure_ascii=False),
               json.dumps([str(x) for x in p.get("tools") or []]), json.dumps(p.get("opts") or {}))
        with st.lock:
            if p.get("id"):
                st.db.execute("UPDATE presets SET name=?, icon=?, apps=?, tools=?, opts=? WHERE id=?", row + (int(p["id"]),))
            else:
                o = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM presets").fetchone()[0]
                st.db.execute("INSERT INTO presets(name, icon, apps, tools, opts, ord) VALUES(?,?,?,?,?,?)", row + (o,))
            st.commit()
        return True

    def preset_delete(self, pid):
        self._need_admin()
        with self._s.lock:
            self._s.db.execute("DELETE FROM presets WHERE id=?", (int(pid),))
            self._s.commit()
        return True

    def font_cfg(self, url=None):
        """Link tải bộ font tiếng Việt (.zip) do Admin gắn. Gọi không tham số -> đọc."""
        if url is None:
            return self._s.cfg.get("font_pack_url") or FONT_PACK
        self._need_admin()
        self._s.cfg["font_pack_url"] = url.strip()
        self._s.save_config(persist=True)
        return True

    def web_delete(self, wid):
        self._need_admin()
        with self._s.lock:
            self._s.db.execute("DELETE FROM weblinks WHERE id=?", (int(wid),))
            self._s.commit()
        return True

    def web_move(self, wid, delta):
        """Đổi chỗ với nút trước / sau trong cùng nhóm."""
        self._need_admin()
        st = self._s
        with st.lock:
            rows = st.db.execute("SELECT id, grp FROM weblinks ORDER BY ord, id").fetchall()
            ids = [r[0] for r in rows]
            grp = dict(rows).get(int(wid))
            same = [r[0] for r in rows if r[1] == grp]
            k = same.index(int(wid))
            j = k + int(delta)
            if not 0 <= j < len(same):
                return False
            a, b = ids.index(same[k]), ids.index(same[j])
            ids[a], ids[b] = ids[b], ids[a]
            for i, x in enumerate(ids):
                st.db.execute("UPDATE weblinks SET ord=? WHERE id=?", (i, x))
            st.commit()
        return True

    def swap_groups(self, a, b):
        """Đổi chỗ 2 nhóm (thứ tự và cột)."""
        self._need_admin()
        st = self._s
        with st.lock:
            ra = st.db.execute("SELECT gpos, col, ord FROM groups WHERE id=?", (int(a),)).fetchone()
            rb = st.db.execute("SELECT gpos, col, ord FROM groups WHERE id=?", (int(b),)).fetchone()
            if not ra or not rb:
                return False
            st.db.execute("UPDATE groups SET gpos=?, col=?, ord=? WHERE id=?", (rb[0], rb[1], rb[2], int(a)))
            st.db.execute("UPDATE groups SET gpos=?, col=?, ord=? WHERE id=?", (ra[0], ra[1], ra[2], int(b)))
            st.commit()
        return True

    def drop_app(self, aid, gid, before=None):
        """Kéo thả nút: đưa nút aid vào nhóm gid, đứng trước nút before (rỗng = cuối nhóm)."""
        self._need_admin()
        st = self._s
        aid, gid = int(aid), int(gid)
        before = int(before) if before not in (None, "", 0) else None
        if before == aid:
            return False
        with st.lock:
            st.db.execute("UPDATE apps SET group_id=? WHERE id=?", (gid, aid))
            ids = [r[0] for r in st.db.execute("SELECT id FROM apps WHERE group_id=? AND id<>? ORDER BY ord, id", (gid, aid))]
            ids.insert(ids.index(before) if before in ids else len(ids), aid)
            for k, x in enumerate(ids):
                st.db.execute("UPDATE apps SET ord=? WHERE id=?", (k, x))
            st.commit()
        return True

    def export_data(self):
        self._need_admin()
        self._need_full()
        self._s.ensure_disk()
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        p = BACKUP_DIR / f"WinAIO_nut_{dt.datetime.now():%Y%m%d_%H%M%S}.json"
        save_json(p, self._s.export_data())
        open_target(str(BACKUP_DIR))
        return str(p)

    def import_file(self, path):
        self._need_admin()
        self._need_full()
        data = load_json(path, None)
        if not isinstance(data, dict) or not isinstance(data.get("groups"), list):
            return "File không đúng định dạng bản xuất của Win AIO"
        self.export_data_silent()
        self._s.import_data(data)
        return ""

    def export_data_silent(self):
        self._s.ensure_disk()
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        save_json(BACKUP_DIR / f"WinAIO_truoc_khi_doi_{dt.datetime.now():%Y%m%d_%H%M%S}.json", self._s.export_data())

    def reset_defaults(self):
        self._need_admin()
        self._need_full()
        self.export_data_silent()
        self._s.load_defaults()
        return True

    def clear_history(self, mode="all"):
        """v5.15: mode "old" = xóa nhật ký trước hôm nay (giữ hôm nay), "all" = xóa sạch."""
        with self._s.lock:
            if mode == "old":
                n = self._s.db.execute("DELETE FROM history WHERE ts NOT LIKE ?", (now()[:10] + "%",)).rowcount
            else:
                n = self._s.db.execute("DELETE FROM history").rowcount
            self._s.commit()
            self._s.hist_ver = getattr(self._s, "hist_ver", 0) + 1
        return n

    def test_source(self, src):
        """Kiểm tra nhanh link: là file tải được hay trang web."""
        kind = src_kind(src)
        if kind == "github":
            try:
                url, tag = resolve_github(src)
                return f"Bản mới nhất {tag}: {url.rsplit('/', 1)[-1]}"
            except Exception as e:          # noqa: BLE001
                return "Lỗi: " + nice_err(e)
        if kind != "web":
            if kind == "file":
                p = Path(os.path.expandvars(src))
                p = p if p.is_absolute() else BASE / p
                return f"File trên máy: {'CÓ' if p.exists() else 'KHÔNG THẤY'} ({p})"
            return {"winget": "Cài bằng winget (Windows tự tải bản mới nhất).", "cmd": "Chạy lệnh Windows.",
                    "open": "Mở link bằng trình duyệt (không tải, không cài).", "office": "Mở cửa sổ cài MS Office.",
                    "embed": "File cài nhúng sẵn trong tool (không cần tải).",
                    "none": "Chưa nhập nguồn."}.get(kind, "")
        if FAKE:
            return "File tải được: setup.exe (40.0 MB)"
        try:
            import requests
            r = requests.get(Engine._gdrive_direct(src), stream=True, timeout=15, allow_redirects=True,
                             headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            ct = r.headers.get("Content-Type", "")
            if "text/html" in ct and "mediafire.com" in r.url:
                real = Engine._mediafire_direct(r.text)
                if real:
                    r = requests.get(real, stream=True, timeout=15, allow_redirects=True,
                                     headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Referer": src})
                    ct = r.headers.get("Content-Type", "")
            size = int(r.headers.get("Content-Length") or 0)
            r.close()
            if "text/html" in ct:
                return f"Đây là TRANG WEB (HTTP {r.status_code}). Bấm nút sẽ mở trang bằng trình duyệt."
            name = unquote(Path(urlparse(r.url).path).name)
            return f"File tải được (HTTP {r.status_code}): {name or '?'} {('(' + human(size) + ')') if size else ''}"
        except Exception as e:              # noqa: BLE001
            return f"Không kết nối được: {e}"

    # ---- cập nhật từ GitHub
    @staticmethod
    def _vt(v):
        return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:4]) or (0,)

    def check_update(self, silent=False):
        try:
            import requests
            r = requests.get(f"https://api.github.com/repos/{REPO}/releases/latest", timeout=15,
                             headers={"Accept": "application/vnd.github+json", "User-Agent": "WinAIO"})
            if r.status_code == 404:
                res = {"ok": False, "msg": "Chưa đọc được bản phát hành trên GitHub (repo WIN-AIO cần để Public và có Release)."}
            else:
                r.raise_for_status()
                j = r.json()
                asset = next((a for a in j.get("assets", []) if a["name"].lower().endswith(".exe")), None)
                tag = j.get("tag_name", "")
                newer = self._vt(tag) > self._vt(APP_VERSION)
                res = {"ok": True, "has": bool(newer and asset), "latest": tag, "current": APP_VERSION,
                       "notes": (j.get("body") or "").strip()[:3000], "page": j.get("html_url", ""),
                       "url": asset["browser_download_url"] if asset else "", "size": asset["size"] if asset else 0}
        except Exception as e:              # noqa: BLE001
            res = {"ok": False, "msg": f"Không kiểm tra được cập nhật: {e}"}
        if not res.get("ok"):
            res = self._check_update_web() or res
        if res.get("ok") and not res.get("has"):
            self._upd_ok = True                 # v5.9: đã là bản mới nhất -> cho dùng tool
        self._upd = {k: res.get(k) for k in ("has", "latest")} if res.get("ok") else {}
        if not silent:
            self._e.log("⟳ " + (f"Có bản mới {res['latest']}" if res.get("has") else
                               f"Đang dùng bản mới nhất ({APP_VERSION})" if res.get("ok") else res["msg"]))
        return res

    def _check_update_web(self):
        """Dự phòng khi API GitHub chặn (quá 60 lần / giờ / IP): đọc trang releases/latest (chuyển hướng tới tag mới nhất)."""
        try:
            import requests
            r = requests.get(f"https://github.com/{REPO}/releases/latest", timeout=15, allow_redirects=False,
                             headers={"User-Agent": "Mozilla/5.0 WinAIO"})
            tag = (r.headers.get("Location") or "").rstrip("/").rsplit("/", 1)[-1]
            if r.status_code not in (301, 302) or not tag.lower().startswith("v"):
                return None
            newer = self._vt(tag) > self._vt(APP_VERSION)
            return {"ok": True, "has": newer, "latest": tag, "current": APP_VERSION, "notes": "", "size": 0,
                    "page": f"https://github.com/{REPO}/releases/tag/{tag}",
                    "url": f"https://github.com/{REPO}/releases/download/{tag}/Win-AIO-by-Duy-Anh.exe"}
        except Exception:                   # noqa: BLE001
            return None

    def do_update(self):
        info = self.check_update(silent=True)
        if not info.get("has"):
            return info.get("msg") or "Đang dùng bản mới nhất."
        if not getattr(sys, "frozen", False):
            open_target(info["page"])
            return "Bản chạy bằng Python: đã mở trang tải bản mới."
        import requests
        exe = Path(sys.executable).resolve()
        new = exe.with_name(exe.stem + ".new.exe")
        self._e.log(f"⟳ Đang tải bản {info['latest']}...")
        with requests.get(info["url"], stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(new, "wb") as f:
                for chunk in r.iter_content(256 * 1024):
                    f.write(chunk)
        if new.stat().st_size < 1_000_000:
            new.unlink(missing_ok=True)
            return "File tải về bị lỗi (quá nhỏ), thử lại sau."
        bat = Path(os.environ.get("TEMP", str(BASE))) / "winaio_update.bat"
        pid = os.getpid()
        bat.write_text(
            "@echo off\r\nchcp 65001 >nul\r\n:w\r\n"
            f'tasklist /fi "PID eq {pid}" | find "{pid}" >nul && (ping -n 2 127.0.0.1 >nul & goto w)\r\n'
            "set n=0\r\n:m\r\n"
            f'move /y "{new}" "{exe}" >nul 2>&1 && goto ok\r\n'
            "set /a n+=1\r\nif %n% lss 40 (ping -n 2 127.0.0.1 >nul & goto m)\r\n:ok\r\n"
            f'start "" "{exe}"\r\ndel "%~f0"\r\n', encoding="utf-8")
        subprocess.Popen(["cmd", "/c", str(bat)], creationflags=CREATE_NO_WINDOW | 0x00000200, close_fds=True, env=clean_env())
        self._e.log(f"⟳ Đã tải xong {info['latest']}, tool sẽ tự mở lại.")
        threading.Timer(0.8, lambda: self._quit_fn() if self._quit_fn else os._exit(0)).start()
        return ""

    def open_url(self, u):
        if u:
            if IS_WIN and not FAKE:
                os.startfile(u)              # noqa: S606
        return True

    # ---- Ghi chú: file Excel đã đặt mật khẩu trong Office, nhúng trong exe; Excel tự hỏi mật khẩu khi mở
    def open_note(self):
        src = RES / "notes" / "GhiChu.bin"         # lưu dạng XOR để exe không chứa nguyên file Office (tránh bị quét chậm lúc mở)
        if not src.exists():
            return {"ok": False, "msg": "Không thấy file Ghi chú trong tool"}
        import tempfile
        d = Path(tempfile.gettempdir()) / "WinAIO"
        d.mkdir(parents=True, exist_ok=True)
        dst = d / "GhiChu.xlsx"
        try:
            dst.write_bytes(bytes(x ^ 0x5A for x in src.read_bytes()))
        except OSError:
            pass                              # đang mở trong Excel -> mở lại file hiện có
        if IS_WIN and not FAKE:
            os.startfile(str(dst))            # noqa: S606
        return {"ok": True, "msg": "Đang mở Ghi chú bằng Excel - nhập mật khẩu để xem"}

    # ---- MS Office
    def office_info(self):
        return {"status": self._e.office.status(), "apps": OFFICE_APPS, "langs": OFFICE_LANGS, "editions": OFFICE_EDITIONS,
                "editions365": OFFICE_365_EDITIONS}

    def office_install(self, o):
        return self._e.office.install(o)

    def office_download(self, o):
        return self._e.office.download_offline(o)

    def office_uninstall(self):
        return self._e.office.uninstall()

    def office_shortcuts(self):
        return self._e.office.shortcuts()

    def office_license(self):
        return self._e.office.license_status()

    def office_key(self, key):
        return self._e.office.enter_key(key)

    # ---- nguồn & ổ USB
    def pw_shutdown(self):
        return self._e.power.force_shutdown()

    def pw_lock(self):
        return self._e.power.lock()

    def pw_switch(self):
        return self._e.power.switch_user()

    def pw_schedule(self, mode, minutes=0, hh=0, mm=0):
        return self._e.power.schedule(mode, minutes, hh, mm)

    def pw_cancel(self):
        return self._e.power.cancel()

    def disks(self, force=False):
        return self._e.power.disks(bool(force))

    def disk_sig(self):
        """v7.18: dấu vân tay ổ đĩa (ký tự ổ + loại ổ + số ổ vật lý) - đọc trực tiếp bằng Windows API, không chạy PowerShell."""
        if FAKE or not IS_WIN:
            return "fake"
        k = ctypes.windll.kernel32
        mask = k.GetLogicalDrives()
        sig = [str(mask)]
        for i in range(26):
            if mask >> i & 1:
                root = chr(65 + i) + ":\\"
                sig.append(root[0] + str(k.GetDriveTypeW(root)))
        k.CreateFileW.restype = ctypes.c_void_p
        for n in range(24):
            h = k.CreateFileW(f"\\\\.\\PhysicalDrive{n}", 0, 3, None, 3, 0, None)
            if h not in (None, ctypes.c_void_p(-1).value):
                k.CloseHandle(ctypes.c_void_p(h))
                sig.append(f"P{n}")
        return ",".join(sig)

    def disk_safe(self, n):
        return self._e.power.safe_remove(n)

    def disk_force(self, n):
        return self._e.power.force_remove(n)

    # ---- chạy
    def test_tool_id(self):
        """v7.11: nút Tool Test for Win (tab Test máy WIN): dùng nút có sẵn cùng link Google Drive; chưa có thì thêm vào TIỆN ÍCH."""
        st = self._s
        with st.lock:
            r = st.db.execute("SELECT id, name FROM apps WHERE src=? ORDER BY id LIMIT 1", (TESTPC[2],)).fetchone()
            if not r:
                g = st.db.execute("SELECT id FROM groups WHERE UPPER(TRIM(name))=? ORDER BY id LIMIT 1", ("TIỆN ÍCH",)).fetchone() or \
                    st.db.execute("SELECT id FROM groups ORDER BY id LIMIT 1").fetchone()
                n = st.db.execute("SELECT COALESCE(MAX(ord),-1)+1 FROM apps WHERE group_id=?", (g[0],)).fetchone()[0]
                aid = st.db.execute("INSERT INTO apps(group_id, icon, name, src, args, note, ord) VALUES(?,?,?,?,?,?,?)",
                                    (g[0], "🧪", "Tool Test for Win", TESTPC[2], TESTPC[3], "Tool kiểm tra laptop / PC (Google Drive của Duy Anh)", n)).lastrowid
                st.commit(persist=st.on_disk)
                return {"id": aid, "name": "Tool Test for Win"}
        return {"id": r[0], "name": r[1]}

    def install(self, ids):
        n = self._e.enqueue(ids)
        return n

    def stop(self):
        self._e.stop()
        return True

    def run_tool(self, tid, extra=None):
        return self._e.run_tool(tid, extra)

    def quick(self, target):
        if target in ("cmd.exe", "powershell.exe") and IS_WIN and not FAKE:
            subprocess.Popen(["cmd", "/c", "start", "", target], cwd=os.environ.get("USERPROFILE", "C:\\"))
        else:
            open_target(target)
        return True

    def ps_open(self, cmd):
        return open_ps_window(cmd)

    def open_path(self, p):
        p = Path(p)
        open_target(str(p if p.is_absolute() else BASE / p))
        return True

    def live(self):
        return self._e.live()

    def battery(self):
        return battery_info()

    # ---- Quản lý / Dọn dẹp / Sao lưu (mgr.py)
    M_SYNC = {"startup_list", "startup_set", "startup_delete", "programs_list", "leftovers_rescan", "leftovers_delete", "appx_list",
              "defender_status", "defender_set", "defender_excl", "capcut_info", "xlstart_scan", "xlstart_quarantine", "excel_safe_macro",
              "backup_info", "zalo_info", "zalo_open", "zalo_profile_delete", "browsers_info", "job_status", "job_stop",
              # extra.py (v2.6)
              "drv_problems", "setup_info", "setup_rename", "setup_user", "setup_nopass", "setup_browser", "setup_unikey",
              "usb_disks", "iso_files", "apps_list_file", "cpu_temp", "soimac_drives", "soimac_save", "soimac_open", "macoffice_list",
              # apple.py (v2.7)
              "ios_devices", "ios_firmwares", "irst_info", "embed_info",
              # officex.py (v3.0)
              "off_scan", "lic_status", "lic_iid", "lic_oem", "crack_check"}
    M_JOB = {"uninstall_run", "appx_remove", "clean_scan", "clean_run", "folder_sizes", "capcut_clean", "metadata_strip", "backup_user",
             "restore_user", "zalo_backup", "zalo_restore", "browser_backup", "browser_restore", "sha256_file", "iso_download", "wg_upgrades", "wg_upgrade",
             "fix_sfc", "fix_dism", "fix_wu", "fix_store", "fix_printer", "fix_all", "win11_tidy", "font_install", "apps_export",
             "apps_import", "apps_check_update", "links_check", "apps_predownload", "drv_wu_scan", "drv_wu_install", "bench_disk", "bench_cpu", "ventoy_install", "ventoy_copy", "preset_run",
             "mac_list", "mac_download", "ios_download", "irst_get", "wifi_get", "embed_install", "rufus_run", "tools3u_run", "itunes_run", "avl_run", "winpeavl_run", "anhdv_run", "ciso_editions", "ciso_build", "ciso_get_iso", "tk_take", "tk_reset", "tk_delete", "llm_scan", "ollama_install", "ollama_pull", "macoffice_dl", "macusb_get",
             "lic_key", "lic_cid", "crack_clear", "win_clear_key", "to_volume", "off_remove", "off_tune"}

    def set_upg_n(self, n):
        self._e.upg_n = int(n)
        return True

    def m(self, name, *args):
        if name not in self.M_SYNC:
            raise ValueError("Không có chức năng " + name)
        return getattr(self._mod(name), name)(*args)

    @staticmethod
    def _mod(name):
        return next(x for x in (mgr, extra, apple, officex) if hasattr(x, name))

    def mjob(self, name, label, *args):
        if name not in self.M_JOB:
            raise ValueError("Không có chức năng " + name)
        if name == "preset_run":
            return mgr.job_start(label, self._e.preset_run, *args)
        if name == "apps_check_update":
            return mgr.job_start(label, self._apps_check_update, *args)
        if name == "links_check":
            return mgr.job_start(label, self._links_check, *args)
        if name == "apps_predownload":
            return mgr.job_start(label, self._predownload, *args)
        if name == "ciso_build":
            return mgr.job_start(label, self._ciso_build, *args)
        if name in ("tk_take", "tk_reset", "tk_delete", "llm_scan", "ollama_install", "ollama_pull"):
            fn = {"tk_take": fileown.take, "tk_reset": fileown.reset, "tk_delete": fileown.delete, "llm_scan": fileown.llm_scan,
                  "ollama_install": fileown.ollama_install, "ollama_pull": fileown.ollama_pull}[name]
            return mgr.job_start(label, fn, *args)
        if name == "ciso_get_iso":
            return mgr.job_start(label, self._ciso_get_iso, *args)
        return mgr.job_start(label, getattr(self._mod(name), name), *args)

    def open_folder(self, p):
        if p and (FAKE or Path(p).exists()):
            open_target(str(Path(p) if Path(p).is_dir() else Path(p).parent))
        return True

    def select_in_explorer(self, p):
        if not FAKE and IS_WIN and p:
            q = mgr.exe_of(p)
            if Path(q).exists():
                subprocess.Popen(["explorer", "/select,", q])
            elif Path(q).parent.exists():
                os.startfile(str(Path(q).parent))     # noqa: S606
        return True

    def disk_health(self):
        return disk_health()

    def boot_status(self):
        return boot_status()

    def boot_action(self, kind, arg=""):
        self._e.log(f"⏻ Khởi động đặc biệt: {kind} {arg}".strip(), "warn")
        msg = boot_action(kind, arg)
        self._e.st.add_history("Khởi động: " + kind, "Hệ thống", "Lỗi" if msg else "Xong", msg)
        if msg:
            self._e.log("✖ " + msg, "err")
        return msg

    def battery_report(self):
        return battery_report_html()

    # ---------------------------------------------------------------- v7.14: kiểm tra link tải của mọi nút
    def _links_apps(self):
        return [dict(a, group=g["name"]) for g in self._s.groups() for a in g["apps"]]

    def _links_check(self, j, quiet=False):
        apps = self._links_apps()
        j["pct"], j["text"] = 0, f"Đang kiểm tra link của {len(apps)} nút..."
        if FAKE:
            res = {}
            for i, a in enumerate(apps):
                k = a["kind"]
                s_, why = ("skip", "") if k in ("cmd", "ps", "office", "file") else ("ok", "")
                if a["name"] in ("Viber", "Manga Downloader"):
                    s_, why = "bad", ("ID winget 'Viber.Viber' không còn trong kho (đã đổi tên hoặc bị gỡ) - Admin bấm ✎ để đổi ID"
                                      if a["name"] == "Viber" else "File MediaFire đã bị xóa hoặc link sai")
                elif a["name"] in ("Zoom", "AI FaceSwap"):
                    s_, why = "warn", "Google Drive tạm hết lượt tải (thử lại sau 24 giờ hoặc tạo bản sao file)"
                res[str(a["id"])] = {"s": s_, "why": why, "src": a["src"], "name": a["name"], "group": a["group"]}
                if i % 10 == 0:
                    j["pct"], j["text"] = i * 100 // max(1, len(apps)), f"Đã kiểm tra {i}/{len(apps)}: {a['name']}"
                    time.sleep(0.05)
            r = {"ts": time.time(), "res": res, "total": len(apps),
                 "count": {k: sum(1 for v in res.values() if v["s"] == k) for k in ("ok", "bad", "warn", "skip")}}
        else:
            ctx = {"winget": lambda pkg: self._e.winget_check(pkg, force=True), "resolve": resolve_github,
                   "embed_ok": lambda n: extra._embed_file(n).exists()}

            def prog(p, t):
                j["pct"], j["text"] = p, t
            r = linkcheck.run(apps, ctx, prog)
        with self._s.lock:
            self._s.db.execute("DELETE FROM link_check")
            self._s.db.executemany("INSERT INTO link_check(app_id, src, s, why, ts) VALUES(?,?,?,?,?)",
                                   [(int(k), v["src"], v["s"], v["why"], r["ts"]) for k, v in r["res"].items() if v["s"] != "skip"])
            self._s.commit(persist=self._s.on_disk)
        self._s.cfg["link_last"] = r["ts"]
        self._s.save_config(persist=self._s.on_disk)
        c = r["count"]
        text = (f"Đã kiểm tra {r['total']} nút: {c['ok']} dùng được" + (f", {c['bad']} hỏng" if c["bad"] else "") +
                (f", {c['warn']} cần xem lại" if c["warn"] else "") + (f", {c['skip']} không có link (lệnh, Office...)" if c["skip"] else "") + ".")
        self._e.log("🔗 " + text, "warn" if c["bad"] else "ok")
        if c["bad"] and not quiet:
            for v in sorted((v for v in r["res"].values() if v["s"] == "bad"), key=lambda v: (v["group"], v["name"])):
                self._e.log(f"   ✖ {v['group']} › {v['name']}: {v['why']}", "err")
        self._s.hist_ver = getattr(self._s, "hist_ver", 0)
        return {"text": text, "count": c, "status": self.link_status()["res"]}

    def link_status(self):
        """Kết quả lần kiểm tra link gần nhất (bỏ nút đã đổi nguồn sau lần kiểm tra)."""
        with self._s.lock:
            rows = self._s.db.execute("SELECT l.app_id, l.s, l.why, l.ts FROM link_check l JOIN apps a ON a.id=l.app_id AND a.src=l.src").fetchall()
        return {"ts": self._s.cfg.get("link_last") or 0, "auto": self._s.cfg.get("link_auto", True),
                "res": {str(r[0]): {"s": r[1], "why": r[2]} for r in rows if r[1] in ("bad", "warn")}}

    # ---- v7.18: lịch sử máy (HWID) + báo cáo bàn giao
    def machine_info(self):
        e = self._e
        hid = e.hwid_cur
        if not hid:
            return {"hwid": ""}
        with self._s.lock:
            m = self._s.db.execute("SELECT * FROM machines WHERE hwid=?", (hid,)).fetchone()
            log = self._s.db.execute("SELECT ts, kind, text FROM machine_log WHERE hwid=? ORDER BY id DESC LIMIT 400", (hid,)).fetchall()
        return {"hwid": hid, **(dict(m) if m else {}), "log": [list(x) for x in log]}

    def machine_note(self, text):
        hid = self._e.hwid_cur
        if not hid:
            return False
        with self._s.lock:
            self._s.db.execute("UPDATE machines SET note=? WHERE hwid=?", (str(text or "")[:4000], hid))
            self._s.commit()
        return True

    def report_make(self, note="", pdf=True):
        si = self._e.sysinfo
        if not isinstance(si, dict) or "pc" not in si:
            raise RuntimeError("Chưa đọc xong thông tin máy - đợi vài giây rồi bấm lại")
        today = dt.datetime.now().strftime("%d/%m/%Y")
        with self._s.lock:
            rows = self._s.db.execute("SELECT ts, name FROM history WHERE ts LIKE ? AND status IN ('Xong','Đã mở trang web') ORDER BY id",
                                      (today + "%",)).fetchall()
            mv = self._s.db.execute("SELECT visits FROM machines WHERE hwid=?", (self._e.hwid_cur,)).fetchone() if self._e.hwid_cur else None
        seen, inst = set(), []
        for ts, name in rows:
            if name not in seen and "Thiết lập Windows" not in name:
                seen.add(name)
                inst.append((str(ts)[11:16], name))
        html_ = report.build(si, self._s.cfg.get("shop_name") or "Hoàng Phát 360", note, inst, self._e.hwid_cur, mv[0] if mv else 0)
        self._s.ensure_disk()
        d = DATA / "BaoCao"
        d.mkdir(parents=True, exist_ok=True)
        nm = re.sub(r"[^\w.-]+", "_", (si.get("pc") or {}).get("name") or "May") + f"_{dt.datetime.now():%Y%m%d_%H%M}"
        hf = d / f"BanGiao_{nm}.html"
        hf.write_text(html_, encoding="utf-8")
        out = hf
        if pdf and IS_WIN and not FAKE:
            pf = hf.with_suffix(".pdf")
            if report.to_pdf(hf, pf):
                out = pf
        self._e.machine_log("report", "Tạo báo cáo bàn giao" + (f": {note[:80]}" if note else ""))
        if not FAKE:
            open_target(str(out))
        self._e.log(f"🧾 Đã tạo báo cáo bàn giao: {out}")
        return {"path": str(out), "pdf": out.suffix == ".pdf", "n": len(inst), "html": html_ if FAKE else ""}

    def ciso_oem(self):
        """Bản Windows của key gắn trong BIOS máy này (để Custom ISO chọn đúng bản)."""
        si = self._e.sysinfo or {}
        oem = (si.get("os") or {}).get("oem")
        if oem is None and not si.get("slow"):
            sl = self._e._read_sysinfo_slow()
            o = sl.get("oem") or {}
            oem = dict(o, edition=Engine.oem_edition(o.get("desc"))) if o.get("desc") else {}
        return oem or {}

    # ---- v7.18: tải sẵn bộ cài (cài được khi không có mạng)
    def dl_cached(self):
        """id các nút đã có bộ cài tải sẵn còn trên ổ -> hiện nhãn 📦."""
        with self._s.lock:
            rows = self._s.db.execute("SELECT a.id, a.src FROM apps a JOIN dl_cache c ON c.src=a.src").fetchall()
        return [r[0] for r in rows if self._e.cache_get(r[1])]

    def _predownload(self, j, ids):
        e = self._e
        apps = [a for a in (self._s.app(int(i)) for i in ids or []) if a]
        if not apps:
            raise RuntimeError("Chưa chọn phần mềm nào (tích ô vuông trước tên nút)")
        stop = threading.Event()
        def watch():
            while not (j["stop"] or j["done"]):
                time.sleep(0.3)
            stop.set()
        threading.Thread(target=watch, daemon=True).start()
        off = e.dl_dir() / "Offline"
        off.mkdir(parents=True, exist_ok=True)
        ok, skip, have, tot = [], [], [], 0
        for n, a in enumerate(apps, 1):
            if j["stop"]:
                break
            src, kind = fix_src(a["src"]).strip(), src_kind(fix_src(a["src"]))
            base = int((n - 1) * 100 / len(apps))
            j["pct"], j["text"] = base, f"{n}/{len(apps)} · {a['name']}..."
            c = e.cache_get(src)
            if c:
                have.append(a["name"])
                continue
            try:
                if FAKE:
                    time.sleep(0.4)
                    if kind in ("web", "github") or (kind == "winget" and wg_source(src[7:]) == "winget"):
                        e.cache_put(src, Path("setup.exe"))
                        with self._s.lock:
                            self._s.db.execute("UPDATE dl_cache SET size=0 WHERE src=?", (src,))
                        ok.append(a["name"])
                    else:
                        skip.append(f"{a['name']} (cài qua mạng)")
                    continue
                if kind == "winget" and wg_source(src[7:].strip()) == "winget":
                    f, args = self._wg_offline(src[7:].strip(), off)
                    if f is None:
                        skip.append(f"{a['name']} ({args})")
                        continue
                    e.cache_put(src, f, args)
                elif kind in ("web", "github"):
                    url = src
                    if kind == "github":
                        url, _tag = resolve_github(src)
                    prog = {}

                    def mirror(prog=prog, base=base, name=a["name"], nn=n):
                        while not prog.get("_end"):
                            if prog.get("pct", -1) >= 0:
                                j["pct"] = base + int(prog["pct"] / len(apps))
                                j["text"] = f"{nn}/{len(apps)} · {name}: {prog.get('pct')}% · {prog.get('speed', '')}"
                            time.sleep(0.4)
                    threading.Thread(target=mirror, daemon=True).start()
                    try:
                        f = dl.Downloader(prog, stop, e.log, APP_VERSION).fetch(url, e.dl_dir())
                    finally:
                        prog["_end"] = True
                    if isinstance(f, tuple):
                        skip.append(f"{a['name']} (link là trang web)")
                        continue
                    e.cache_put(src, f)
                else:
                    skip.append(f"{a['name']} (" + ("app Microsoft Store - cài qua mạng" if kind == "winget" else "không cần tải") + ")")
                    continue
                tot += Path(f).stat().st_size
                ok.append(a["name"])
            except dl.Stopped:
                break
            except Exception as ex:         # noqa: BLE001
                skip.append(f"{a['name']} ({nice_err(ex)[:90]})")
        txt = f"Đã tải sẵn {len(ok)} bộ cài ({human(tot)})" + (f" · {len(have)} nút đã có sẵn từ trước" if have else "") + \
            (f" · {len(skip)} nút không tải sẵn được" if skip else "") + ". Không có mạng tool tự cài bằng các bộ cài này (nhãn 📦)."
        return {"text": txt, "errs": skip, "ids": self.dl_cached()}

    def _links_auto(self):
        time.sleep(120)                      # để tool mở xong, winget tự cập nhật xong rồi mới chạy
        c = self._s.cfg
        if c.get("link_auto", True) is False or time.time() - (c.get("link_last") or 0) < 7 * 86400:
            return
        try:
            self._links_check({"pct": 0, "text": ""}, quiet=True)
        except Exception as e:              # noqa: BLE001
            self._e.log("🔗 Tự kiểm tra link lỗi: " + str(e), "dim")

    # ---------------------------------------------------------------- v7.14: xuất / nhập toàn bộ cấu hình bằng 1 file .winaio
    CFG_LOCAL = ("window", "admin_salt", "admin_hash")          # của riêng từng máy: nhập file không ghi đè

    def cfg_export(self):
        self._need_admin()
        self._need_full()
        self._s.ensure_disk()
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        pc = re.sub(r"[^\w-]", "", os.environ.get("COMPUTERNAME", "PC"))[:20] or "PC"
        out = BACKUP_DIR / f"WinAIO_CauHinh_{pc}_{dt.datetime.now():%Y%m%d_%H%M%S}.winaio"
        tmp = Path(tempfile.mkdtemp(prefix="winaio_exp_"))
        try:
            dbf = tmp / "winaio.db"
            disk = sqlite3.connect(str(dbf))
            with self._s.lock:
                self._s.db.commit()
                self._s.db.backup(disk)
                cfg = {k: v for k, v in self._s.cfg.items() if k != "window"}
            for t in ("history", "link_check") + LOCAL_TABLES:          # nhật ký cài đặt + kết quả kiểm tra link là của riêng máy này
                disk.execute(f"DELETE FROM {t}") if disk.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone() else None
            disk.commit()
            disk.execute("VACUUM")
            n = {"groups": disk.execute("SELECT COUNT(*) FROM groups").fetchone()[0], "apps": disk.execute("SELECT COUNT(*) FROM apps").fetchone()[0],
                 "tabs": len(cfg.get("app_tabs") or [])}
            disk.close()
            man = {"app": APP_TITLE, "kind": "winaio-config", "format": 1, "version": APP_VERSION, "exported": now(),
                   "pc": os.environ.get("COMPUTERNAME", ""), "count": n}
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("manifest.json", json.dumps(man, ensure_ascii=False, indent=2))
                z.writestr("config.json", json.dumps(cfg, ensure_ascii=False, indent=2))
                z.write(dbf, "winaio.db")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if IS_WIN and not FAKE:
            subprocess.Popen(["explorer", "/select,", str(out)])
        self._e.log(f"⇩ Đã xuất cấu hình: {out.name} ({n['groups']} nhóm, {n['apps']} nút, {n['tabs']} tab)", "ok")
        return {"path": str(out), "count": n}

    def cfg_import(self, path):
        """Nhập file .winaio (thay toàn bộ nút, nhóm, tab, cài đặt; giữ mật khẩu Admin + nhật ký của máy này).
        Bản cũ tự sao lưu vào Data\\Backup\\TruocKhiNhap_.... File .json kiểu cũ thì nhập danh sách nút như trước."""
        self._need_admin()
        self._need_full()
        p = Path(str(path or "").strip().strip('"'))
        if p.suffix.lower() == ".json":
            m = self.import_file(str(p))
            return {"ok": not m, "text": m or "Đã nhập danh sách nút từ file JSON", "reload": not m}
        if not p.is_file():
            return {"ok": False, "text": "Không thấy file: " + str(p)}
        tmp = Path(tempfile.mkdtemp(prefix="winaio_imp_"))
        try:
            try:
                with zipfile.ZipFile(p) as z:
                    names = set(z.namelist())
                    if not {"manifest.json", "config.json", "winaio.db"} <= names:
                        return {"ok": False, "text": "File không phải bản xuất cấu hình của Win AIO (.winaio)"}
                    man = json.loads(z.read("manifest.json").decode("utf-8"))
                    cfg = json.loads(z.read("config.json").decode("utf-8"))
                    (tmp / "winaio.db").write_bytes(z.read("winaio.db"))
            except (zipfile.BadZipFile, ValueError, KeyError) as e:
                return {"ok": False, "text": "File hỏng hoặc không đúng định dạng: " + str(e)}
            if man.get("kind") != "winaio-config" or not isinstance(cfg, dict):
                return {"ok": False, "text": "File không phải bản xuất cấu hình của Win AIO (.winaio)"}
            src = sqlite3.connect(str(tmp / "winaio.db"))
            try:
                if src.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    return {"ok": False, "text": "Dữ liệu trong file bị hỏng (integrity_check)"}
                tabs = {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"groups", "apps"} <= tabs:
                    return {"ok": False, "text": "File không có danh sách nhóm / nút"}
                n = {"groups": src.execute("SELECT COUNT(*) FROM groups").fetchone()[0], "apps": src.execute("SELECT COUNT(*) FROM apps").fetchone()[0]}
                st = self._s
                st.ensure_disk()
                bk = BACKUP_DIR / f"TruocKhiNhap_{dt.datetime.now():%Y%m%d_%H%M%S}"     # sao lưu bản đang dùng
                bk.mkdir(parents=True, exist_ok=True)
                with st.lock:
                    st.db.commit()
                    b = sqlite3.connect(str(bk / "winaio.db"))
                    st.db.backup(b)
                    b.close()
                    save_json(bk / "config.json", st.cfg)
                    hist = st.db.execute("SELECT ts, name, src, status, detail FROM history ORDER BY id").fetchall()
                    loc = {t: [tuple(r) for r in st.db.execute(f"SELECT * FROM {t}").fetchall()] for t in LOCAL_TABLES}
                    keep = {k: st.cfg[k] for k in self.CFG_LOCAL if k in st.cfg}
                    scale = dict(st.cfg.get("ui_scale") or {})
                    src.backup(st.db)                       # thay toàn bộ dữ liệu
                    st.db.row_factory = sqlite3.Row
                    st.db.executescript("""CREATE TABLE IF NOT EXISTS link_check(app_id INTEGER PRIMARY KEY, src TEXT, s TEXT, why TEXT, ts REAL);
                        CREATE TABLE IF NOT EXISTS winget_info(pkg TEXT PRIMARY KEY, ok INTEGER, ver TEXT, url TEXT, pname TEXT, checked REAL);
                        CREATE TABLE IF NOT EXISTS weblinks(id INTEGER PRIMARY KEY, grp TEXT, icon TEXT, name TEXT, url TEXT, ord INTEGER);
                        CREATE TABLE IF NOT EXISTS presets(id INTEGER PRIMARY KEY, name TEXT, icon TEXT, apps TEXT, tools TEXT, opts TEXT, ord INTEGER);
                        CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, ts TEXT, name TEXT, src TEXT, status TEXT, detail TEXT);""")
                    st.db.execute("DELETE FROM history")
                    st.db.executemany("INSERT INTO history(ts, name, src, status, detail) VALUES(?,?,?,?,?)", [tuple(h) for h in hist])
                    st.db.execute("DELETE FROM link_check")
                    st.db.executescript(LOCAL_TABLES_SQL)
                    for t, rows in loc.items():
                        st.db.execute(f"DELETE FROM {t}")
                        if rows:
                            st.db.executemany(f"INSERT INTO {t} VALUES({','.join('?' * len(rows[0]))})", rows)
                    new = dict(DEFAULT_CONFIG)
                    new.update({k: v for k, v in cfg.items() if k not in self.CFG_LOCAL})
                    new.update(keep)
                    new["ui_scale"] = {**(cfg.get("ui_scale") or {}), **scale}
                    st.cfg = new
                    st._migrate()                           # file xuất từ bản cũ -> cập nhật nút như lúc mở tool
                    st.db.commit()
                    st.save_config()
                    st.hist_ver = getattr(st, "hist_ver", 0) + 1
            finally:
                src.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        txt = (f"Đã nhập cấu hình từ {p.name}: {n['groups']} nhóm, {n['apps']} nút" + (f" (xuất từ máy {man.get('pc')}, Win AIO {man.get('version')})" if man.get("pc") else "") +
               f". Bản cũ đã sao lưu vào Data\\Backup\\{bk.name}")
        self._e.log("⇧ " + txt, "ok")
        return {"ok": True, "text": txt, "reload": True}

    def hwid_info(self):
        """Mã máy (Hardware ID) của máy đang chạy Win AIO: {id, name, parts, weak, maker, model}."""
        return hwid.get()

    def refresh_sysinfo(self):
        self._e.sysinfo = None
        threading.Thread(target=self._e._bg_sysinfo, daemon=True).start()
        return True

    def pick_file(self):
        return self._dialog("file")

    def win_full(self, on):
        """Bật / tắt toàn màn hình thật cho cửa sổ (che cả thanh tiêu đề và taskbar) - dùng cho test màn hình, cảm ứng."""
        on = bool(on)
        w = self._app.win if self._app else None
        if not w or getattr(self, "_full", False) == on:
            return False
        try:
            w.toggle_fullscreen()
            self._full = on
            return True
        except Exception:                   # noqa: BLE001
            return False

    def pick_folder(self):
        return self._dialog("folder")

    def pick_file_abs(self):
        r = self._dialog("file")
        return str(mgr.absp(r)) if r else r

    def tk_pick(self, kind="file"):
        """Chọn nhiều file (hoặc 1 thư mục) cho mục Chiếm quyền - trả đường dẫn đầy đủ."""
        if not self._app or not self._app.win:
            return []
        import webview
        if kind == "folder":
            r = self._app.win.create_file_dialog(webview.FOLDER_DIALOG)
        else:
            r = self._app.win.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True)
        return [str(Path(x)) for x in (r or [])]

    def pick_folder_abs(self):
        r = self._dialog("folder")
        return str(mgr.absp(r)) if r else r

    def _dialog(self, kind):
        if not self._app or not self._app.win:
            return None
        import webview
        t = webview.FOLDER_DIALOG if kind == "folder" else webview.OPEN_DIALOG
        r = self._app.win.create_file_dialog(t, directory=str(BASE))
        if not r:
            return None
        p = Path(r[0])
        try:                                 # file nằm trong thư mục tool -> lưu đường dẫn tương đối (chạy được từ USB)
            return str(p.resolve().relative_to(BASE))
        except ValueError:
            return str(p)


# ================================================================= cửa sổ
_PAGE = {}


def _login_gate(cls, open_names=("login", "login_info", "check_update", "do_update")):
    """v5.7: mọi chức năng của giao diện chỉ chạy sau khi nhập đúng mật khẩu Admin lúc mở tool."""
    import functools
    for name, fn in list(vars(cls).items()):
        if name.startswith("_") or name in open_names or not callable(fn):
            continue

        def wrap(f):
            @functools.wraps(f)
            def g(self, *a, **k):
                if not self._logged:
                    raise PermissionError("Chưa đăng nhập - nhập mật khẩu Admin để dùng tool")
                if not self._upd_ok:
                    raise PermissionError("Cần cập nhật lên bản mới nhất trước khi dùng tool")
                return f(self, *a, **k)
            return g
        setattr(cls, name, wrap(fn))


_login_gate(Api)


def page_html(token=""):
    """Ghép index.html + css + js thành 1 trang. Bản exe: đọc file 1 lần rồi giữ trong RAM (mở lại trang không đọc đĩa)."""
    key = token if getattr(sys, "frozen", False) else None
    if key is not None and key in _PAGE:
        return _PAGE[key]
    web = RES / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    css = (web / "style.css").read_text(encoding="utf-8")
    js = (web / "app.js").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="style.css">', f"<style>{css}</style>")
    for name in ("test.js", "mgr.js", "extra.js", "apple.js", "office.js", "ciso.js", "fileown.js", "palette.js", "v718.js"):
        html = html.replace(f'<script src="{name}"></script>', f"<script>{(web / name).read_text(encoding='utf-8')}</script>")
    html = html.replace('<script src="app.js"></script>', f"<script>window.__TOKEN={json.dumps(token)};</script><script>{js}</script>")
    if key is not None:
        _PAGE[key] = html
    return html


def start_http(api, port=0):
    """Server nội bộ 127.0.0.1 phục vụ giao diện + API.
    - Trang chạy trên http://127.0.0.1 (ngữ cảnh an toàn) nên dùng được mic, webcam cho tab Test máy.
    - API bắt buộc header X-Token ngẫu nhiên: trang web lạ trên máy không gọi được (bị CORS chặn, không đọc được mã)."""
    from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
    token = secrets.token_urlsafe(24)
    last = {"t": time.time()}

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype):
            b = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            last["t"] = time.time()
            if self.path.split("?")[0] == "/favicon.ico":
                ico = RES / "icon.ico"
                return self._send(200, ico.read_bytes() if ico.exists() else b"", "image/x-icon")
            if self.path.split("?")[0] not in ("/", "/index.html"):
                return self._send(404, "not found", "text/plain")
            self._send(200, page_html(token), "text/html; charset=utf-8")

        def do_POST(self):
            if self.client_address[0] not in ("127.0.0.1", "::1") or self.headers.get("X-Token") != token:
                return self._send(403, "forbidden", "text/plain")
            last["t"] = time.time()
            name = self.path.rsplit("/", 1)[-1]
            args = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"[]")
            fn = getattr(api, name, None)
            if name.startswith("_") or not callable(fn):
                return self._send(404, "{}", "application/json")
            try:
                res = fn(*args)
            except PermissionError as e:
                return self._send(200, json.dumps({"__err": str(e)}, ensure_ascii=False), "application/json; charset=utf-8")
            except Exception as e:          # noqa: BLE001
                return self._send(500, json.dumps({"__err": str(e)}, ensure_ascii=False), "application/json; charset=utf-8")
            self._send(200, json.dumps(res, ensure_ascii=False), "application/json; charset=utf-8")

    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/", last


def has_webview2():
    """Edge WebView2 Runtime (Win 11 và Win 10 cập nhật đều có). Thiếu -> dùng trình duyệt."""
    if not IS_WIN:
        return True
    import winreg
    key = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    for root, path in ((winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\" + key), (winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\" + key),
                       (winreg.HKEY_CURRENT_USER, "Software\\" + key)):
        try:
            with winreg.OpenKey(root, path) as k:
                v = winreg.QueryValueEx(k, "pv")[0]
                if v and v != "0.0.0.0":
                    return True
        except OSError:
            continue
    return False


class App:
    def __init__(self):
        self.st = Store()
        self.eng = Engine(self.st)
        self.win = None
        self.api = Api(self.eng, self)
        self.api._quit_fn = self.quit

    def quit(self):
        try:
            self.win.destroy()
        except Exception:                   # noqa: BLE001
            os._exit(0)

    def _on_close(self):
        try:
            if getattr(Api, "CUR", None) and Api.CUR.active:
                Api.CUR.stop("thoát Win AIO")
        except Exception:                   # noqa: BLE001
            pass
        self.eng.stop_flag.set()
        self.st.save_config(persist=False)        # chỉ lưu nếu đã có thư mục Data

    def run(self, selftest=False):
        import webview
        g = self.st.cfg.get("window") or {}
        sw, sh = 1920, 1080
        try:
            sc = webview.screens[0]
            sw, sh = int(sc.width), int(sc.height)
        except Exception:                   # noqa: BLE001
            pass
        kw = dict(width=max(1000, min(int(g.get("width", min(1440, sw - 60))), sw)),
                  height=max(640, min(int(g.get("height", min(900, sh - 80))), sh - 30)),
                  min_size=(min(1000, sw - 40), min(640, sh - 80)), background_color="#eef1f5")
        _, url, _ = start_http(self.api)            # nạp từ 127.0.0.1 -> dùng được mic / webcam
        self.win = webview.create_window(f"{APP_TITLE} {APP_VERSION}", url=url, js_api=self.api,
                                         maximized=self.st.cfg.get("start_maximized", True) or sw < 1280, **kw)
        self.win.events.resized += lambda w, h: self.st.cfg.setdefault("window", {}).update(width=w, height=h)
        self.win.events.closing += self._on_close
        self.win.events.loaded += self._bind_drop
        if selftest:
            threading.Thread(target=self._selftest, daemon=True).start()
        icon = RES / "icon.ico"
        try:
            webview.start(icon=str(icon) if icon.exists() else None)
        except TypeError:
            webview.start()

    def _bind_drop(self, *_):
        """v7.0: kéo file / thư mục từ Explorer thả vào tool -> lấy đường dẫn đầy đủ (pywebviewFullPath), chuyển cho giao diện."""
        if getattr(self, "_drop_ok", False):
            return
        try:
            from webview.dom import DOMEventHandler

            def on_drop(e):
                files = ((e or {}).get("dataTransfer") or {}).get("files") or []
                paths = [f.get("pywebviewFullPath") for f in files if isinstance(f, dict) and f.get("pywebviewFullPath")]
                if paths:
                    self.win.evaluate_js(f"window.__dropPaths && window.__dropPaths({json.dumps(paths)})")

            try:                            # v7.10: dragover bắn liên tục - gom lại (debounce) cho nhẹ, không làm khựng khi kéo thả
                self.win.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True, debounce=500)
            except TypeError:               # pywebview cũ chưa có debounce
                self.win.dom.document.events.dragover += DOMEventHandler(lambda e: None, True, True)
            self.win.dom.document.events.drop += DOMEventHandler(on_drop, True, True)
            self._drop_ok = True
        except Exception as e:              # noqa: BLE001 - pywebview cũ: không kéo thả được, vẫn dùng nút Thêm file
            self.eng.log(f"Kéo thả file: không bật được ({e})", "dim")

    def _selftest(self):
        """Dùng khi build trên GitHub: mở cửa sổ, đọc giao diện, ghi kết quả ra selftest.txt rồi thoát."""
        lines = []
        try:
            time.sleep(6)
            try:
                self.win.events.loaded.wait(90)        # máy chậm: chờ trang nạp xong rồi mới đọc giao diện
            except Exception:               # noqa: BLE001
                pass
            self.api._logged, self.api._level, self.api._upd_ok = True, "full", True    # selftest trên GitHub: bỏ qua màn hình đăng nhập
            lines.append("login: " + str(self.win.evaluate_js("window.__selftestStart ? (window.__selftestStart(), 'ok') : 'no form'")))
            time.sleep(6)
            for _ in range(60):                     # chờ đọc xong thông tin máy (PowerShell lần đầu hơi chậm)
                if self.eng.sysinfo:
                    break
                time.sleep(1)
            t0 = time.time()
            for _ in range(120):                    # v7.18: chờ phần đọc chậm (bản quyền, pin, SMART, driver) ghép vào
                if (self.eng.sysinfo or {}).get("slow"):
                    break
                time.sleep(1)
            lines.append(f"sysinfo_slow: {bool((self.eng.sysinfo or {}).get('slow'))} sau {time.time() - t0:.0f}s thêm")
            js = ("JSON.stringify({errs: window.__errs, started: !!window.__started, rows: document.querySelectorAll('.arow').length,"
                  " groups: document.querySelectorAll('.gcard').length, title: document.getElementById('ptitle').textContent,"
                  " ver: document.getElementById('ver').textContent, navs: document.querySelectorAll('.nav').length,"
                  " tests: document.querySelectorAll('.tst').length, md: !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia),"
                  " secure: window.isSecureContext, origin: location.origin, v718: typeof reportBox + typeof drvChip + typeof ciOemPick,"
                  " predl: !!document.getElementById('bPreDl'), rep: !!document.getElementById('bReport')})")
            lines.append("UI: " + str(self.win.evaluate_js(js)))
            lines.append("sysinfo: " + json.dumps(self.eng.sysinfo, ensure_ascii=False))
            lines.append("checks: " + json.dumps(self.eng.checks))
            lines.append("machine: " + json.dumps(self.api.machine_info(), ensure_ascii=False)[:400])
            lines.append("disk_sig: " + str(self.api.disk_sig()))
            d = self.eng.power.disks()
            lines.append("disks: " + json.dumps(d, ensure_ascii=False)[:1500])
            lines.append("diskhealth: " + json.dumps(disk_health(), ensure_ascii=False)[:1200])
            lines.append("boot: " + json.dumps(boot_status(), ensure_ascii=False)[:800])
            lines.append("battery: " + json.dumps(battery_info(), ensure_ascii=False))
            lines.append("defender: " + json.dumps(self.eng.run_tool("def_status"), ensure_ascii=False))
            E = self.eng
            for nm, f in [("wg_tune", lambda: [E.winget_tune(), E.WG_SETTINGS.read_text(encoding="utf-8-sig")[:300] if E.WG_SETTINGS.exists() else "no file"]),
                          ("wg_show_ok", lambda: E.winget_check("VideoLAN.VLC", force=True)),
                          ("wg_show_bad", lambda: E.winget_check("Sai.KhongCoGoiNay", force=True)),
                          ("wg_find_7zip", lambda: E._wg_find_new_id("7-Zip")),
                          ("wg_find_vlc", lambda: E._wg_find_new_id("VLC media player")),
                          ("wg_whatsapp_msstore", lambda: E.winget_check("9NKSQGP7F2NH", force=True)),
                          ("wg_idm", lambda: E.winget_check("Tonec.InternetDownloadManager", force=True)),
                          ("wg_acrobat", lambda: E.winget_check("Adobe.Acrobat.Reader.64-bit", force=True)),
                          ("gh_wordcraft", lambda: resolve_github(ARTCRAFT[1][0][2])),
                          ("gh_localsend", lambda: resolve_github(LOCALSEND[2])), ("gh_artcraft_launcher", lambda: resolve_github(ARTCRAFT_L[2])),
                          ("gh_ytdl", lambda: resolve_github(GH_YTDL)),
                          ("gh_ventoy", lambda: resolve_github(r"github:ventoy/Ventoy|windows\.zip$")),
                          ("gh_caiwindao", lambda: resolve_github(CAIWINDAO[2])), ("gh_vanphong", lambda: resolve_github(VANPHONG[2])), ("gh_rufus", lambda: resolve_github(extra.RUFUS)), ("gh_avl", lambda: _try(lambda: resolve_github(extra.avl_src("x64")))), ("anhdv", lambda: _try(lambda: extra.anhdv_latest())), ("gh_macusb", lambda: _try(lambda: resolve_github(extra.MACUSB))), ("gh_transub", lambda: _try(lambda: resolve_github(TRANSUB[2]))),
                          ("gh_vieneu", lambda: [_try(lambda: resolve_github(VIENEU[2])), _assets("github:pnnbao97/VieNeu-TTS")]),
                          ("wg_lazibook", lambda: run_hidden(["winget", "show", "--id", "9N2X9BM8R5P9", "--source", "msstore",
                                                              "--accept-source-agreements"], timeout=180)[1][-500:]),
                          ("uninst_links", lambda: [(a[1], _try(lambda a=a: resolve_github(a[2]) if src_kind(a[2]) == "github" else requests_head(a[2])))
                                                    for a in UNINSTALLER[1]]),
                          ("wg_picview", lambda: run_hidden(["winget", "show", "--id", "Ruben2776.PicView", "-e", "--source", "winget",
                                                             "--accept-source-agreements"], timeout=180)[1][-300:]),
                          ("page_3u", lambda: resolve_page(TOOLS_3U[2])),
                          ("total_cleaner", lambda: _try(_rar_selftest)),
                          ("caiwindao_autopw", lambda: _try(_autopw_selftest)),
                          ("itunes64", lambda: _try(lambda: (lambda h: [h.status_code, h.url, h.headers.get("Content-Length")])(
                              __import__("requests").head(extra.ITUNES64, allow_redirects=True, timeout=30)))),

                          ("off_scan", officex.off_scan), ("crack_check", officex.crack_check), ("lic_oem", officex.lic_oem),
                          ("lic_win", lambda: officex.lic_status("windows")["out"][:400]), ("odt_latest", odt_latest_url), ("irst_info", extra.irst_info),
                          ("irst_links", lambda: [(v["file"], requests_head(v["url"])) for v in extra.irst_info()["list"]] + [("font", requests_head(FONT_PACK))]),
                          ("wg_upgrades", lambda: [(x["name"], x["id"], x["ver"], x["new"], x["cut"]) for x in mgr.wg_upgrades()])]:
                try:
                    lines.append(f"{nm}: " + json.dumps(f(), ensure_ascii=False, default=str)[:600])
                except Exception as ex:     # noqa: BLE001
                    lines.append(f"{nm}: ERROR {ex!r}")
            try:                                # v5.12: kiểm tra link bộ cài Office for Mac còn sống (ghi vào log build)
                import requests
                for r in extra.MACOFFICE:
                    for k in ("suite", "teams"):
                        try:
                            h = requests.head(r[k], allow_redirects=True, timeout=30)
                            lines.append(f"macoffice {r['ver']} {k}: {h.status_code} {h.headers.get('Content-Length')} {h.url.rsplit('/', 1)[-1][:90]}")
                        except Exception as ex:     # noqa: BLE001
                            lines.append(f"macoffice {r['ver']} {k}: FAIL {ex!r}"[:200])
            except Exception as ex:             # noqa: BLE001
                lines.append(f"macoffice: FAIL {ex!r}"[:200])
            for nm, f in [("startup", lambda: [(x["name"], x["on"], x["pub"]) for x in mgr.startup_list()]),
                          ("programs", lambda: [len(mgr.programs_list())] + [x["name"] for x in mgr.programs_list()[:8]]),
                          ("appx", lambda: len(mgr.appx_list())), ("mgr_defender", mgr.defender_status),
                          ("backup", lambda: [(d["key"], d["path"], d["exists"]) for d in mgr.backup_info()["dirs"]]),
                          ("zalo", mgr.zalo_info), ("browsers", mgr.browsers_info), ("capcut", mgr.capcut_info), ("xlstart", mgr.xlstart_scan),
                          ("drv_problems", extra.drv_problems), ("gpu", lambda: [extra.gpu_usage(), time.sleep(2), extra.gpu_usage(), extra._vram_total()]), ("cpu_temp", lambda: [extra.cpu_temp(), time.sleep(3), extra.cpu_temp(), extra.cpu_clock()]),
                          ("usb_disks", extra.usb_disks), ("setup_info", extra.setup_info),
                          ("mac_list", lambda: [len(apple.mac_list())] + [(x["name"], x["version"], x["build"], x["kind"], x["size"], len(x["files"]),
                                                                            x["files"][0]["url"]) for x in apple.mac_list()[:40]]),
                          ("mac_old", lambda: [(x["name"], x["version"], x["build"], x["kind"], x["size"], [f["name"] for f in x["files"]])
                                               for x in apple.mac_list() if x["kind"] == "dmg" or x["version"].startswith("10.13")]),
                          ("ios_devices", lambda: [len(apple.ios_devices())] + apple.ios_devices()[:4]),
                          ("ios_fw", lambda: [(f["version"], f["build"], f["signed"], f["size"], f["url"]) for f in apple.ios_firmwares("iPhone15,2")["fw"][:3]])]:
                try:
                    lines.append(f"{nm}: " + json.dumps(f(), ensure_ascii=False, default=str)[:4000 if nm in ("mac_list", "probe_3u") else 1200])
                except Exception as e:      # noqa: BLE001
                    lines.append(f"{nm}: ERROR {e!r}")
            lines.append("Data folder exists: " + str(DATA.exists()))
            _nt = RES / "notes" / "GhiChu.bin"
            lines.append("note_file: " + (f"ok {_nt.stat().st_size} bytes, encrypted={bytes(x ^ 0x5A for x in _nt.read_bytes()[:8]).hex() == 'd0cf11e0a1b11ae1'}" if _nt.exists() else "ERROR missing"))
            lines.append("webview2: " + str(has_webview2()))
        except Exception as e:              # noqa: BLE001
            lines.append("ERROR: " + repr(e))
        (BASE / "selftest.txt").write_text("\n".join(lines), encoding="utf-8")
        if getattr(sys, "frozen", False):
            # Tái hiện đúng cách nút Cập nhật mở lại tool: chờ bản này thoát rồi mới mở exe (chế độ --ping ghi ping.txt)
            pid, exe = os.getpid(), Path(sys.executable).resolve()
            bat = BASE / "ping_test.bat"
            bat.write_text("@echo off\r\n:w\r\n"
                           f'tasklist /fi "PID eq {pid}" | find "{pid}" >nul && (ping -n 2 127.0.0.1 >nul & goto w)\r\n'
                           f'start "" "{exe}" --ping\r\n', encoding="utf-8")
            subprocess.Popen(["cmd", "/c", str(bat)], creationflags=CREATE_NO_WINDOW | 0x00000200, close_fds=True, env=clean_env())
        self.quit()


def serve(port=8765, open_browser=False):
    """Giao diện bằng trình duyệt: để thử, và dự phòng khi máy chưa có WebView2."""
    st = Store()
    api = Api(Engine(st))
    api._browser = open_browser
    srv, url, last = start_http(api, port)
    print(f"Giao diện: {url}", flush=True)
    api._quit_fn = lambda: os._exit(0)
    if open_browser:
        api._e.log("Máy chưa có Edge WebView2 → đang mở giao diện bằng trình duyệt. Đóng tab trình duyệt là tool tự thoát.", "warn")
        edge = next((p for p in (Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft/Edge/Application/msedge.exe",
                                 Path(os.environ.get("ProgramFiles", "")) / "Microsoft/Edge/Application/msedge.exe") if p.exists()), None)
        if edge:
            subprocess.Popen([str(edge), f"--app={url}", "--window-size=1440,900"])
        else:
            import webbrowser
            webbrowser.open(url)
    while True:                              # đóng tab trình duyệt -> không còn gọi API -> tự thoát
        time.sleep(5)
        if open_browser and time.time() - last["t"] > 25 and not (api._e.worker and api._e.worker.is_alive()):
            os._exit(0)


def main():
    if "--ping" in sys.argv:                 # dùng khi tự kiểm tra trên GitHub: exe mở lại được, không báo lỗi
        (BASE / "ping.txt").write_text(f"ok {APP_VERSION} pid={os.getpid()}", encoding="utf-8")
        return
    if "--serve" in sys.argv:
        serve(int(os.environ.get("WINAIO_PORT", "8765")))
        return
    if IS_WIN and not is_admin_windows() and "--no-admin" not in sys.argv:
        if relaunch_as_admin():
            return
    if "--browser" in sys.argv or not has_webview2():
        serve(0, open_browser=True)
        return
    try:
        App().run(selftest="--selftest" in sys.argv)
    except Exception as e:                  # noqa: BLE001  pywebview lỗi -> dùng trình duyệt
        if "--selftest" in sys.argv:
            (BASE / "selftest.txt").write_text("ERROR pywebview: " + repr(e), encoding="utf-8")
            return
        serve(0, open_browser=True)


if __name__ == "__main__":
    main()
