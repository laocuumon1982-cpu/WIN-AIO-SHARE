"""Win AIO by Duy Anh - v7.0 (tab Nguồn & Ổ USB)
1) CHIẾM QUYỀN FILE / THƯ MỤC (Take Ownership) + biết ngay app nào đang giữ file (Windows Restart Manager)
   + xóa file "đang được mở, không xóa được" (đóng app đang giữ, còn sót thì hẹn xóa khi khởi động lại).
2) MÁY CHẠY NỔI MODEL AI NÀO? - dùng llmfit (github.com/AlexsJones/llmfit): dò CPU/RAM/GPU/VRAM, chấm điểm model.
"""
import ctypes
import json
import os
import re
import shutil
import stat
import subprocess
import time
import zipfile
from pathlib import Path

from mgr import H, fake      # H: run, ps, gh, data... (win_aio gắn vào khi khởi động)


def _dl(j, url, dest, name, label):
    import apple
    return apple.dl_files(j, [{"name": name, "url": url, "size": 0}], dest, label)["path"]


# ================================================================ BẢO VỆ ĐƯỜNG DẪN HỆ THỐNG
def _norm(p):
    return os.path.normcase(os.path.normpath(str(p))).rstrip("\\/")


def protected(p):
    """Windows, gốc ổ đĩa, Program Files, ProgramData, Users không cho chiếm quyền / xóa (lỡ tay là hỏng Windows)."""
    n = _norm(p)
    if re.fullmatch(r"[a-z]:", n) or len(n) <= 3:
        return "gốc ổ đĩa"
    win = _norm(os.environ.get("SystemRoot", r"C:\Windows"))
    if n == win or n.startswith(win + "\\"):
        return "thư mục Windows"
    for k in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData", "PUBLIC"):
        v = os.environ.get(k)
        if v and n == _norm(v):
            return k
    up = _norm(Path(os.environ.get("USERPROFILE", r"C:\Users\x")).parent)
    if n == up or n == _norm(os.environ.get("USERPROFILE", "")):
        return "thư mục Users"
    sysd = os.environ.get("SystemDrive", "C:")
    for x in ("System Volume Information", "$Recycle.Bin", "Recovery", "Boot", "EFI"):
        if n == _norm(sysd + "\\" + x):
            return x
    return ""


def _size(p, limit=200000):
    p = Path(p)
    if p.is_file():
        return p.stat().st_size, 1
    tot = n = 0
    for root, _d, fs in os.walk(p):
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
            n += 1
            if n >= limit:
                return tot, n
    return tot, n


# ================================================================ AI ĐANG GIỮ FILE? (Restart Manager)
def _files_of(paths, limit=6000):
    out = []
    for p in paths:
        p = Path(p)
        if p.is_file():
            out.append(str(p))
        elif p.is_dir():
            for root, _d, fs in os.walk(p):
                for f in fs:
                    out.append(os.path.join(root, f))
                    if len(out) >= limit:
                        return out
    return out


def _proc_path(pid):
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = ctypes.c_ulong(1024)
        return buf.value if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        k.CloseHandle(h)


APP_TYPE = {0: "Ứng dụng", 1: "Cửa sổ", 2: "Cửa sổ", 3: "Dịch vụ", 4: "Explorer", 5: "Console", 1000: "Hệ thống (quan trọng)"}


def lockers(paths):
    """Danh sách tiến trình đang mở / khóa các file (thư mục: quét các file bên trong). Dùng Restart Manager như Windows Update."""
    if fake():
        return [{"pid": 4321, "name": "WINWORD.EXE", "app": "Microsoft Word", "type": "Cửa sổ", "tcode": 1, "service": "",
                 "path": r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE", "files": 1},
                {"pid": 8812, "name": "QuetGiaIPhone.exe", "app": "Quét Giá iPhone", "type": "Cửa sổ", "tcode": 1, "service": "",
                 "path": r"C:\Users\Admin\Downloads\Compressed\QuetGiaIPhone_v2.9.21\QuetGiaIPhone.exe", "files": 3}]
    files = _files_of(paths)
    if not files:
        return []
    from ctypes import wintypes

    class RM_UNIQUE_PROCESS(ctypes.Structure):
        _fields_ = [("dwProcessId", wintypes.DWORD), ("ProcessStartTime", wintypes.FILETIME)]

    class RM_PROCESS_INFO(ctypes.Structure):
        _fields_ = [("Process", RM_UNIQUE_PROCESS), ("strAppName", wintypes.WCHAR * 256), ("strServiceShortName", wintypes.WCHAR * 64),
                    ("ApplicationType", ctypes.c_int), ("AppStatus", wintypes.ULONG), ("TSSessionId", wintypes.DWORD),
                    ("bRestartable", wintypes.BOOL)]

    rm = ctypes.windll.rstrtmgr
    found = {}
    for i in range(0, len(files), 1000):            # đăng ký từng lô 1000 file
        part = files[i:i + 1000]
        sess, key = wintypes.DWORD(), ctypes.create_unicode_buffer(64)
        if rm.RmStartSession(ctypes.byref(sess), 0, key):
            continue
        try:
            arr = (wintypes.LPCWSTR * len(part))(*part)
            if rm.RmRegisterResources(sess, len(part), arr, 0, None, 0, None):
                continue
            need, cnt, why = wintypes.UINT(0), wintypes.UINT(0), wintypes.DWORD(0)
            r = rm.RmGetList(sess, ctypes.byref(need), ctypes.byref(cnt), None, ctypes.byref(why))
            if r == 234 and need.value:              # ERROR_MORE_DATA
                info = (RM_PROCESS_INFO * need.value)()
                cnt = wintypes.UINT(need.value)
                if rm.RmGetList(sess, ctypes.byref(need), ctypes.byref(cnt), info, ctypes.byref(why)) == 0:
                    for x in info[:cnt.value]:
                        pid = x.Process.dwProcessId
                        d = found.setdefault(pid, {"pid": pid, "app": x.strAppName, "service": x.strServiceShortName,
                                                   "tcode": x.ApplicationType, "type": APP_TYPE.get(x.ApplicationType, "Ứng dụng"), "files": 0})
                        d["files"] += 1
        finally:
            rm.RmEndSession(sess)
    out = []
    for d in found.values():
        d["path"] = _proc_path(d["pid"])
        d["name"] = Path(d["path"]).name if d["path"] else (d["app"] or f"PID {d['pid']}")
        out.append(d)
    return sorted(out, key=lambda d: d["name"].lower())


def info(paths):
    """Thông tin các mục kéo vào: loại, dung lượng, có bị bảo vệ không, app nào đang giữ."""
    items = []
    for p in paths:
        p = str(p).strip().strip('"')
        if not p:
            continue
        P = Path(p)
        ex = fake() or P.exists()
        d = {"path": p, "name": P.name or p, "dir": (P.is_dir() if not fake() else not P.suffix), "exists": ex, "protected": protected(p)}
        if ex and not fake():
            try:
                d["size"], d["count"] = _size(P)
            except OSError:
                d["size"], d["count"] = 0, 0
        elif fake():
            d["size"], d["count"] = 52_400_000, 37
        items.append(d)
    return {"items": items, "lockers": lockers([i["path"] for i in items if i["exists"] and not i["protected"]])}


def kill(pids, j=None):
    """Đóng app đang giữ file: thử đóng nhẹ nhàng trước (để app kịp lưu), 3 giây chưa tắt thì buộc tắt. Explorer -> khởi động lại."""
    msgs = []
    if fake():
        return [f"Đã đóng PID {p}" for p in pids]
    lk = {d["pid"]: d for d in lockers_cache.get("last", [])}
    for pid in pids:
        pid = int(pid)
        d = lk.get(pid, {})
        name = d.get("name") or f"PID {pid}"
        if d.get("tcode") == 1000 or pid in (0, 4):
            msgs.append(f"✖ Bỏ qua {name}: tiến trình hệ thống quan trọng.")
            continue
        if d.get("tcode") == 3 and d.get("service"):
            code, out = H["run"](["sc", "stop", d["service"]], timeout=40)
            msgs.append(f"{'✔' if code == 0 else '✖'} Dừng dịch vụ {d['service']} ({name})")
            continue
        if d.get("tcode") == 4 or name.lower() == "explorer.exe":
            H["run"](["taskkill", "/F", "/IM", "explorer.exe"], timeout=30)
            time.sleep(1.5)
            subprocess.Popen(["explorer.exe"])
            msgs.append("✔ Đã khởi động lại Explorer")
            continue
        H["run"](["taskkill", "/PID", str(pid), "/T"], timeout=20)
        for _ in range(6):
            time.sleep(0.5)
            if not _alive(pid):
                break
        if _alive(pid):
            code, out = H["run"](["taskkill", "/PID", str(pid), "/T", "/F"], timeout=20)
        msgs.append(("✔ Đã đóng " if not _alive(pid) else "✖ Không đóng được ") + f"{name} (PID {pid})")
    return msgs


lockers_cache = {}


def _alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    try:
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        return code.value == 259                    # STILL_ACTIVE
    finally:
        ctypes.windll.kernel32.CloseHandle(h)


def _user_sid():
    code, out = H["run"](["whoami", "/user", "/fo", "csv", "/nh"], timeout=15)
    m = re.search(r"(S-1-5-[\d-]+)", out or "")
    return m.group(1) if m else ""


def _check(paths):
    ok, logs = [], []
    for p in paths:
        why = protected(p)
        if why:
            logs.append(f"✖ Bỏ qua {p}: {why} được bảo vệ.")
        elif not fake() and not os.path.lexists(p):
            logs.append(f"✖ Không thấy: {p}")
        else:
            ok.append(p)
    return ok, logs


def take(j, paths, who="admins", recursive=True):
    """Đổi chủ sở hữu (Administrators hoặc tài khoản này) + cấp Full Control (takeown + icacls, dùng SID nên Windows tiếng nào cũng chạy)."""
    paths, logs = _check(paths)
    sid = "S-1-5-32-544" if who == "admins" else (_user_sid() if not fake() else "S-1-5-21-1-1-1-1001")
    for n, p in enumerate(paths, 1):
        j["pct"], j["text"] = int((n - 1) * 100 / max(1, len(paths))), f"Chiếm quyền {n}/{len(paths)}: {p}"
        if fake():
            time.sleep(0.4)
            logs.append(f"✔ Đã chiếm quyền: {p}")
            continue
        isdir = os.path.isdir(p)
        a = ["takeown", "/F", p] + (["/A"] if who == "admins" else []) + (["/R", "/D", "Y"] if isdir and recursive else [])
        c1, o1 = H["run"](a, timeout=3600)
        g = ["icacls", p, "/grant", f"*{sid}:(OI)(CI)F" if isdir else f"*{sid}:F", "/C", "/Q"] + (["/T"] if isdir and recursive else [])
        c2, o2 = H["run"](g, timeout=3600)
        if c2 == 0:
            logs.append(f"✔ Đã chiếm quyền: {p}")
        else:
            logs.append(f"✖ {p}: " + " ".join(((o2 or o1) or "").split())[-200:])
    return {"text": f"Chiếm quyền xong {sum(1 for x in logs if x.startswith('✔'))}/{len(paths)} mục.", "log": logs}


def reset(j, paths, recursive=True):
    """Khôi phục quyền: bỏ quyền gán tay, thừa kế lại quyền mặc định từ thư mục cha (icacls /reset)."""
    paths, logs = _check(paths)
    for n, p in enumerate(paths, 1):
        j["pct"], j["text"] = int((n - 1) * 100 / max(1, len(paths))), f"Khôi phục quyền {n}/{len(paths)}: {p}"
        if fake():
            time.sleep(0.3)
            logs.append(f"✔ Đã khôi phục quyền mặc định: {p}")
            continue
        c, o = H["run"](["icacls", p, "/reset", "/C", "/Q"] + (["/T"] if os.path.isdir(p) and recursive else []), timeout=3600)
        logs.append(f"✔ Đã khôi phục quyền mặc định: {p}" if c == 0 else f"✖ {p}: " + " ".join((o or "").split())[-200:])
    return {"text": f"Khôi phục quyền xong {sum(1 for x in logs if x.startswith('✔'))}/{len(paths)} mục.", "log": logs}


def _long(p):
    p = os.path.abspath(p)
    return p if p.startswith("\\\\?\\") else ("\\\\?\\UNC\\" + p[2:] if p.startswith("\\\\") else "\\\\?\\" + p)


def _rm_onerror(func, path, _exc):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        pass


def _delay_delete(p):
    """Hẹn Windows xóa khi khởi động lại (MoveFileEx + MOVEFILE_DELAY_UNTIL_REBOOT). Thư mục: hẹn các file con trước, thư mục sau."""
    mv = ctypes.windll.kernel32.MoveFileExW
    n = 0
    if os.path.isdir(p):
        for root, dirs, fs in os.walk(p, topdown=False):
            for f in fs:
                n += bool(mv(_long(os.path.join(root, f)), None, 4))
            for d in dirs:
                n += bool(mv(_long(os.path.join(root, d)), None, 4))
    n += bool(mv(_long(p), None, 4))
    return n


def delete(j, paths, who="admins"):
    """Xóa hẳn file / thư mục cứng đầu: đóng app đang giữ -> chiếm quyền -> bỏ thuộc tính chỉ đọc -> xóa.
    Còn sót (driver, dịch vụ, Defender đang quét...) -> hẹn xóa khi khởi động lại máy."""
    paths, logs = _check(paths)
    if not paths:
        return {"text": "Không có mục nào xóa được.", "log": logs}
    j["pct"], j["text"] = -1, "Tìm app đang giữ file..."
    lk = lockers(paths)
    lockers_cache["last"] = lk
    if lk:
        logs.append("Đang giữ file: " + ", ".join(f"{d['name']} (PID {d['pid']})" for d in lk))
        j["text"] = "Đóng app đang giữ file..."
        logs += kill([d["pid"] for d in lk])
        time.sleep(1)
    else:
        logs.append("Không thấy chương trình nào đang mở file.")
    done = later = 0
    for n, p in enumerate(paths, 1):
        j["pct"], j["text"] = int((n - 1) * 100 / len(paths)), f"Xóa {n}/{len(paths)}: {p}"
        if fake():
            time.sleep(0.4)
            done += 1
            logs.append(f"✔ Đã xóa: {p}")
            continue
        if not os.path.lexists(p):
            done += 1
            continue
        try:
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(_long(p), onerror=_rm_onerror)
            else:
                _rm_onerror(os.remove, _long(p), None)
        except OSError:
            pass
        if os.path.lexists(p):                      # còn kẹt quyền -> chiếm quyền rồi thử lại
            take({"pct": 0, "text": ""}, [p], who, True)
            H["run"](["attrib", "-R", "-S", "-H", p] + (["/S", "/D"] if os.path.isdir(p) else []), timeout=600)
            try:
                if os.path.isdir(p):
                    shutil.rmtree(_long(p), onerror=_rm_onerror)
                else:
                    os.remove(_long(p))
            except OSError:
                pass
        if os.path.lexists(p):
            k = _delay_delete(p)
            later += 1
            logs.append(f"! Chưa xóa được ngay {p}. Đã hẹn Windows xóa {k} mục còn lại khi KHỞI ĐỘNG LẠI MÁY.")
        else:
            done += 1
            logs.append(f"✔ Đã xóa: {p}")
    return {"text": f"Hoàn tất: đã xóa {done}/{len(paths)} mục" + (f", {later} mục sẽ xóa khi khởi động lại máy." if later else "."),
            "log": logs, "later": later, "deleted": done}


# ================================================================ MÁY CHẠY NỔI MODEL AI NÀO? (llmfit)
LLMFIT = r"github:AlexsJones/llmfit|^llmfit-v?[\d.]+-x86_64-pc-windows-msvc\.zip$"
LLM_CASES = {"": "Tất cả", "general": "Đa dụng", "coding": "Lập trình", "reasoning": "Suy luận", "chat": "Trò chuyện",
             "multimodal": "Đọc ảnh", "embedding": "Embedding"}


def llmfit_exe(j):
    """Tải llmfit bản Windows mới nhất (portable) vào Data\\Tools\\llmfit; có rồi thì 7 ngày kiểm tra bản mới 1 lần."""
    d = Path(H["data"]) / "Tools" / "llmfit"
    exe = next(iter(sorted(d.rglob("llmfit.exe"))), None) if d.exists() else None
    if exe and time.time() - exe.stat().st_mtime < 7 * 86400:
        return exe
    try:
        url, tag = H["gh"](LLMFIT)
    except Exception:                               # noqa: BLE001
        if exe:
            return exe
        raise
    ver = (d / "version.txt").read_text(encoding="utf-8").strip() if (d / "version.txt").exists() else ""
    if exe and ver == tag:
        os.utime(exe)
        return exe
    j["text"] = f"Tải llmfit {tag}..."
    zp = Path(_dl(j, url, d.parent, f"llmfit-{tag}.zip", f"llmfit {tag}"))
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zp) as z:
        z.extractall(d)
    zp.unlink(missing_ok=True)
    (d / "version.txt").write_text(tag, encoding="utf-8")
    exe = next(iter(sorted(d.rglob("llmfit.exe"))), None)
    if not exe:
        raise RuntimeError("Gói llmfit không có llmfit.exe")
    return exe


def _llm_fake():
    import random
    random.seed(7)
    names = [("Qwen/Qwen3-8B", "8B", "General", "GPU", 58.2), ("Qwen/Qwen2.5-Coder-7B-Instruct", "7B", "Coding", "GPU", 62.0),
             ("meta-llama/Llama-3.1-8B-Instruct", "8B", "General", "GPU", 55.1), ("google/gemma-3-12b-it", "12B", "Multimodal", "GPU", 38.4),
             ("deepseek-ai/DeepSeek-R1-Distill-Qwen-14B", "14B", "Reasoning", "GPU", 31.7), ("Qwen/Qwen3-30B-A3B", "30B", "General", "MoE", 44.9),
             ("mistralai/Mistral-Small-3.2-24B-Instruct", "24B", "Chat", "CPU+GPU", 9.8), ("openai/gpt-oss-20b", "20B", "Reasoning", "MoE", 36.0),
             ("microsoft/Phi-4-mini-instruct", "3.8B", "General", "GPU", 96.5), ("google/gemma-3-4b-it", "4B", "Multimodal", "GPU", 88.0)]
    ms = []
    for i, (n, pc, cat, mode, tps) in enumerate(names):
        req = {"3.8B": 3.1, "4B": 3.4, "7B": 5.4, "8B": 6.0, "12B": 8.9, "14B": 10.2, "20B": 11.8, "24B": 15.6, "30B": 3.9}.get(pc, 6)
        ms.append({"name": n, "provider": n.split("/")[0], "parameter_count": pc, "category": cat, "fit_level": "Perfect" if req < 9 else ("Good" if req < 12 else "Marginal"),
                   "run_mode": mode, "score": round(92 - i * 4.3, 1), "score_components": {"quality": 70 + i, "speed": 90 - i * 5, "fit": 95 - i * 3, "context": 80},
                   "estimated_tps": tps, "best_quant": "Q4_K_M", "memory_required_gb": req, "memory_available_gb": 11.6, "utilization_pct": round(req / 11.6 * 100, 1),
                   "context_length": 32768, "usable_context": 32768, "is_moe": mode == "MoE", "disk_size_gb": round(req * 0.8, 2),
                   "ollama_name": n.split("/")[1].lower().split("-instruct")[0], "installed": i == 1, "runnable": True,
                   "estimate_confidence_label": "estimated", "capabilities": ["Vision"] if cat == "Multimodal" else []})
    return {"system": {"total_ram_gb": 31.86, "available_ram_gb": 24.1, "cpu_cores": 12, "cpu_name": "Intel(R) Core(TM) i5-12400F",
                       "has_gpu": True, "gpu_vram_gb": 12.0, "gpu_name": "NVIDIA GeForce RTX 3060", "gpu_count": 1, "unified_memory": False,
                       "backend": "CUDA", "gpus": [{"name": "NVIDIA GeForce RTX 3060", "vram_gb": 12.0, "count": 1, "backend": "CUDA"}]},
            "models": ms, "version": "llmfit 1.1.26 (chạy thử)"}


def llm_scan(j, use_case="", limit=40):
    """llmfit recommend --json: thông số máy + các model chạy được, xếp theo điểm (vừa bộ nhớ, tốc độ, chất lượng, ngữ cảnh)."""
    j["pct"], j["text"] = -1, "Chuẩn bị llmfit..."
    if fake():
        time.sleep(1)
        r = _llm_fake()
        if use_case:
            r["models"] = [m for m in r["models"] if m["category"].lower() == use_case]
        return r
    exe = llmfit_exe(j)
    j["text"] = "Đang dò CPU, RAM, GPU, VRAM và chấm điểm model..."
    a = [str(exe), "recommend", "--json", "--limit", str(int(limit))] + (["--use-case", use_case] if use_case else [])
    code, out = H["run"](a, timeout=300)
    m = re.search(r"\{.*\}", out or "", re.S)
    if code != 0 or not m:
        raise RuntimeError("llmfit báo lỗi: " + " ".join((out or "").split())[-300:])
    r = json.loads(m.group(0))
    _c, v = H["run"]([str(exe), "--version"], timeout=30)
    r["version"] = (v or "").strip().splitlines()[0] if v else ""
    return r


def llm_open(mode="tui"):
    """Mở llmfit: giao diện terminal đầy đủ (tui), web dashboard (web, cổng 8787) hoặc đo tốc độ thật (bench, cần Ollama đang chạy)."""
    if fake():
        return {"text": f"Đã mở llmfit {mode} (chạy thử)."}
    exe = llmfit_exe({"pct": -1, "text": ""})
    if mode == "web":
        subprocess.Popen([str(exe), "serve", "--host", "127.0.0.1", "--port", "8787"], cwd=str(exe.parent), creationflags=0x08000000)
        time.sleep(2.5)
        os.startfile("http://127.0.0.1:8787")       # noqa: S606
        return {"text": "Đã mở web dashboard llmfit: http://127.0.0.1:8787 (tắt tool là tắt dashboard)."}
    args = {"tui": "", "bench": " bench", "doctor": " doctor"}.get(mode, "")
    subprocess.Popen(["cmd.exe", "/k", f'title llmfit{args} & "{exe}"{args}'], cwd=str(exe.parent), creationflags=0x00000010)
    return {"text": "Đã mở llmfit" + (" (đo tốc độ thật: cần Ollama / llama.cpp / LM Studio đang chạy)" if mode == "bench" else "") + "."}


# ================================================================ OLLAMA: cài + tải đúng model đã chọn (v7.1)
def ollama_exe():
    for p in (shutil.which("ollama"), os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe"),
              os.path.expandvars(r"%ProgramFiles%\Ollama\ollama.exe")):
        if p and os.path.isfile(p):
            return p
    return ""


def _ollama_up(exe, wait=25):
    """Ollama phải có máy chủ chạy nền (cổng 11434) mới tải / liệt kê model được: chưa chạy thì bật 'ollama serve' ẩn."""
    import requests
    for i in range(wait * 2):
        try:
            requests.get("http://127.0.0.1:11434/api/version", timeout=1.5)
            return True
        except Exception:                           # noqa: BLE001
            if i == 0:
                subprocess.Popen([exe, "serve"], creationflags=0x08000000 | 0x00000008, close_fds=True)
            time.sleep(0.5)
    return False


def ollama_info():
    """Ollama có trên máy chưa, bản nào, đã tải những model nào, thư mục chứa model còn trống bao nhiêu."""
    if fake():
        return {"installed": True, "version": "0.13.4", "models": ["qwen2.5-coder:7b"], "free_gb": 312.4}
    exe = ollama_exe()
    d = Path(os.environ.get("OLLAMA_MODELS") or Path.home() / ".ollama" / "models")
    try:
        free = shutil.disk_usage(d if d.exists() else Path.home()).free / 1e9
    except OSError:
        free = 0
    if not exe:
        return {"installed": False, "models": [], "free_gb": round(free, 1)}
    _c, v = H["run"]([exe, "--version"], timeout=20)
    models = []
    try:
        import requests
        r = requests.get("http://127.0.0.1:11434/api/tags", timeout=2).json()
        models = [m["name"] for m in r.get("models") or []]
    except Exception:                               # noqa: BLE001
        pass
    m = re.search(r"(\d+\.\d+\.\d+)", v or "")
    return {"installed": True, "version": m.group(1) if m else "", "models": models, "free_gb": round(free, 1), "path": exe}


def ollama_install(j):
    """Cài Ollama bản mới nhất bằng winget (im lặng)."""
    j["pct"], j["text"] = -1, "Đang cài Ollama (winget)..."
    if fake():
        time.sleep(1.5)
        return {"text": "Đã cài Ollama 0.13.4 (chạy thử)."}
    if ollama_exe():
        return {"text": "Máy đã có Ollama."}
    code, out = H["run"](["winget", "install", "--id", "Ollama.Ollama", "-e", "--silent", "--source", "winget",
                          "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity"], timeout=1800)
    exe = ollama_exe()
    if not exe:
        raise RuntimeError("Cài Ollama chưa được: " + " ".join((out or "").split())[-250:])
    return {"text": "Đã cài Ollama.", "path": exe}


def ollama_pull(j, name, size_gb=0):
    """Tải model về Ollama (chưa có Ollama thì cài trước). Có %, dừng được, tải dở lần sau tải tiếp."""
    name = (name or "").strip()
    if not re.fullmatch(r"[\w.\-/:]+", name):
        raise RuntimeError("Tên model không hợp lệ: " + name)
    if fake():
        for i in range(0, 101, 5):
            j["pct"], j["text"] = i, f"Tải {name}: {i}% · 48 MB/s"
            time.sleep(0.08)
        return {"text": f"Đã tải xong {name}. Bấm ▶ Chạy để chat thử.", "name": name}
    if not ollama_exe():
        ollama_install(j)
    exe = ollama_exe()
    info = ollama_info()
    if size_gb and info["free_gb"] and info["free_gb"] < float(size_gb) * 1.1 + 2:
        raise RuntimeError(f"Ổ chứa model chỉ còn {info['free_gb']} GB trống, model cần khoảng {size_gb} GB.")
    j["pct"], j["text"] = -1, "Bật Ollama chạy nền..."
    if not _ollama_up(exe):
        raise RuntimeError("Không bật được Ollama (cổng 11434). Mở Ollama một lần rồi thử lại.")
    p = subprocess.Popen([exe, "pull", name], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
    buf, last = b"", ""
    while True:
        ch = p.stdout.read(256)
        if not ch:
            break
        if j.get("stop"):
            p.kill()
            raise RuntimeError("Đã dừng (lần sau tải tiếp từ chỗ dừng)")
        buf = (buf + ch)[-2000:]
        txt = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", buf.decode("utf-8", "ignore"))
        seg = re.split(r"[\r\n]", txt)
        for s in reversed(seg):
            s = s.strip()
            if s:
                last = s
                break
        m = re.search(r"(\d+)%", last)
        if m:
            j["pct"] = int(m.group(1))
        j["text"] = f"Tải {name}: " + re.sub(r"[▕▏█▉▊▋▌▍▎ ]{3,}", " ", last)[:120]
    p.wait()
    if p.returncode != 0:
        raise RuntimeError(f"Tải {name} lỗi: {last[-200:]}")
    return {"text": f"Đã tải xong {name}. Bấm ▶ Chạy để chat thử.", "name": name}


def ollama_run(name):
    """Mở cửa sổ chat với model (ollama run)."""
    if fake():
        return {"text": f"Đã mở ollama run {name} (chạy thử)."}
    exe = ollama_exe()
    if not exe:
        raise RuntimeError("Máy chưa có Ollama.")
    _ollama_up(exe)
    subprocess.Popen(["cmd.exe", "/k", f'title Ollama - {name} & "{exe}" run {name}'], creationflags=0x00000010)
    return {"text": f"Đã mở cửa sổ chat với {name} (gõ /bye để thoát)."}


# ================================================================ MÀN ĐEN MÁY KHÁCH (Maintenance Curtain) - v7.2
CURTAIN_SRC = r"github:laocuumon1982-cpu/MaintenanceCurtain|^MaintenanceCurtain\.exe$"
CURTAIN_DEF = {"Title": "ĐANG BẢO TRÌ HỆ THỐNG - VUI LÒNG KHÔNG TẮT MÁY",
               "Subtitle": "Kỹ thuật viên đang xử lý từ xa, vui lòng không chạm vào máy.", "LogoPath": "", "Progress": "0",
               "UnlockHotkey": "+a", "PressCount": "5", "BlockKeyboard": "1", "BlockMouse": "1", "MuteSpeakers": "1", "HideCursor": "1",
               "PreventSleep": "1", "ExcludeFromCapture": "1", "HideTaskbar": "1", "DdcBrightness": "0", "PureBlack": "0", "AutoProgress": "0",
               "AutoRestoreMinutes": "120", "TechIdleSeconds": "180"}


def _curtain_dir():
    return Path(H["data"]) / "Tools" / "MaintenanceCurtain"


def curtain_cfg():
    """Đọc config.ini của Maintenance Curtain (chưa có thì lấy mặc định)."""
    c = dict(CURTAIN_DEF)
    f = _curtain_dir() / "config.ini"
    if f.exists():
        raw = f.read_bytes()
        txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", "ignore")
        for ln in txt.splitlines():
            k, sep, v = ln.partition("=")
            if sep and k.strip() in c:
                c[k.strip()] = v.strip()
    exe = _curtain_dir() / "MaintenanceCurtain.exe"
    return {"cfg": c, "has": exe.exists(), "path": str(exe), "date": time.strftime("%d/%m/%Y", time.localtime(exe.stat().st_mtime)) if exe.exists() else ""}


def curtain_save(cfg):
    """Ghi config.ini (UTF-16 có BOM để AutoHotkey đọc đúng tiếng Việt)."""
    c = dict(CURTAIN_DEF)
    c.update({k: str(v).replace("\r", " ").replace("\n", " ").strip() for k, v in (cfg or {}).items() if k in CURTAIN_DEF})
    d = _curtain_dir()
    d.mkdir(parents=True, exist_ok=True)
    (d / "config.ini").write_text("[General]\r\n" + "".join(f"{k}={v}\r\n" for k, v in c.items()), encoding="utf-16")
    return True


def curtain_run(j, cfg=None, open_folder=False):
    """Tải Maintenance Curtain bản mới nhất (release "latest", kiểm tra lại sau 3 ngày), ghi cấu hình, mở bằng quyền Admin."""
    if cfg is not None:
        curtain_save(cfg)
    d = _curtain_dir()
    exe = d / "MaintenanceCurtain.exe"
    if fake():
        time.sleep(0.6)
        return {"text": "Đã mở Maintenance Curtain (chạy thử)."}
    emb = Path(H["res"]) / "embed" / "MaintenanceCurtain.exe"     # v7.4: nhúng sẵn trong tool, không cần tải
    if emb.exists():
        d.mkdir(parents=True, exist_ok=True)
        if not exe.exists() or exe.stat().st_size != emb.stat().st_size:
            try:
                shutil.copy2(emb, exe)
            except OSError:                         # bản cũ đang chạy -> dùng tạm bản đó
                if not exe.exists():
                    raise
    elif not exe.exists() or time.time() - exe.stat().st_mtime > 3 * 86400:
        j["pct"], j["text"] = -1, "Tải Maintenance Curtain bản mới nhất..."
        try:
            url, _tag = H["gh"](CURTAIN_SRC)
            tmp = Path(_dl(j, url, d, "MaintenanceCurtain.new", "Maintenance Curtain"))
            if exe.exists():
                try:
                    exe.unlink()
                except OSError:                     # đang chạy -> giữ bản cũ
                    tmp.unlink(missing_ok=True)
                    tmp = None
            if tmp:
                tmp.replace(exe)
        except Exception:                           # noqa: BLE001
            if not exe.exists():
                raise
    if not (d / "config.ini").exists():
        curtain_save({})
    if open_folder:
        subprocess.Popen(["explorer", "/select,", str(exe)])
        return {"text": "Đã mở thư mục Maintenance Curtain: copy cả file exe + config.ini sang máy khách."}
    ctypes.windll.shell32.ShellExecuteW(None, "runas", str(exe), None, str(d), 1)
    return {"text": "Đã mở Maintenance Curtain (quyền Admin) - bấm BẬT MÀN ĐEN trong cửa sổ tool."}
