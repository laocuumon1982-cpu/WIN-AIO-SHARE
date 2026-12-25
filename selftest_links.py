"""Tự kiểm tra linkcheck.py trên máy Windows của GitHub (mạng thật): vài link biết trước đúng / sai,
rồi chạy kiểm tra toàn bộ nút trong dữ liệu nhúng (seed/winaio.db) và in danh sách nút hỏng."""
import shutil
import sqlite3
import subprocess
import sys

import linkcheck as L
import win_aio as W

has_wg = bool(shutil.which("winget"))


def wg(pkg):
    if not has_wg:
        return None
    r = subprocess.run(["winget", "show", "--id", pkg, "-e", "--accept-source-agreements", "--disable-interactivity"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if r.returncode == 0:
        return {"ok": True, "ver": "", "pname": pkg}
    if "No package found" in r.stdout or (r.returncode & 0xFFFFFFFF) in (0x8A150014, 0x8A15000B):
        return {"ok": False}
    return None


ctx = {"winget": wg, "resolve": W.resolve_github, "embed_ok": lambda n: True}
T = [("github:localsend/localsend|^LocalSend-[\\d.]+-windows-x86-64\\.zip$", "ok"),
     ("github:laocuumon1982-cpu/khong-co-repo-nay-123|\\.exe$", "bad"),
     ("github:localsend/localsend|khong_co_file_nay\\.exe$", "bad"),
     ("https://drive.google.com/file/d/1AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA/view", "bad"),
     ("https://www.mediafire.com/file/zzzzzzzzzzzzzzz/khong_co.zip", "bad"),
     ("https://github.com/khong-co-trang-nay-123/abc/releases/download/v1/x.exe", "bad")]
fail = []
for src, want in T:
    a = {"id": 0, "name": src, "src": src, "kind": W.src_kind(src)}
    s, why = L.check_app(a, ctx)
    print(f"[{s:4}] mong {want:4} | {src} | {why}")
    if s != want:
        fail.append(src)
db = sqlite3.connect("seed/winaio.db")
apps = [{"id": i, "name": n, "src": s, "kind": W.src_kind(s), "group": g}
        for i, n, s, g in db.execute("SELECT a.id, a.name, a.src, g.name FROM apps a JOIN groups g ON g.id=a.group_id")]
r = L.run(apps, ctx, None)
print("\nTOÀN BỘ NÚT TRONG DỮ LIỆU NHÚNG:", r["count"], "/", r["total"], "(winget:", "có" if has_wg else "không có trên máy này", ")")
for v in sorted(r["res"].values(), key=lambda v: (v["s"], v["group"], v["name"])):
    if v["s"] in ("bad", "warn"):
        print(f"  [{v['s'].upper():4}] {v['group']} › {v['name']} | {v['src']} | {v['why']}")
# Office Macro Cleaner (Codeberg, file .rar có mật khẩu 123): tìm link, tải thật, giải nén bằng mật khẩu như lúc bấm nút
import os
import pathlib
import requests
import tempfile
url, ver = W.resolve_github(W.MACRO_CLEANER[2])
print("\nOffice Macro Cleaner ->", url, ver)
d = pathlib.Path(tempfile.mkdtemp())
f = d / url.rsplit("/", 1)[-1]
f.write_bytes(requests.get(url, timeout=120, headers={"User-Agent": "WinAIO"}).content)
print("   tải:", f.name, f.stat().st_size, "byte")
seven = [str(pathlib.Path(os.environ.get(k, "")) / "7-Zip" / "7z.exe") for k in ("ProgramW6432", "ProgramFiles")]
print("   7-Zip:", [x for x in seven if os.path.exists(x)])
ok = W.Engine._unarchive(f, d / "x", W.MACRO_CLEANER[3].split("=", 1)[1])
exes = [str(x.relative_to(d / "x")) for x in (d / "x").rglob("*.exe")] if ok else []
print("   giải nén mật khẩu 123:", ok, exes)
if not ok or not exes or "OfficeMacroCleaner_v2.1_Portable.rar" not in url:
    fail.append("macro_cleaner")
if fail:
    print("SAI:", fail)
    sys.exit(1)
print("LINKCHECK OK")
