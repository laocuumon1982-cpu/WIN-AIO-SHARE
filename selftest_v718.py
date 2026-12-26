"""v7.18 tự kiểm tra trên máy Windows của GitHub: bộ tải nhiều luồng / tải tiếp, đọc thông tin chậm (pin, SMART, driver, key BIOS),
báo cáo bàn giao ra PDF, dấu vân tay ổ đĩa, GitHub đọc HTML thay API."""
import hashlib
import json
import sys
import tempfile
import threading
import time
from pathlib import Path

import dl
import linkcheck as L
import report
import win_aio as W

fail = []


def ok(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg, flush=True)
    if not cond:
        fail.append(msg)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


tmp = Path(tempfile.mkdtemp(prefix="v718_"))

# 1. GitHub: API và trang HTML ra cùng file
url, tag = W._resolve_github_api(W.LOCALSEND[2])
url2, tag2 = L.github_html(W.LOCALSEND[2])
print("API :", url, tag, "\nHTML:", url2, tag2)
ok(url.rsplit("/", 1)[-1] == url2.rsplit("/", 1)[-1], "github_html ra cùng file với API")
u3, _ = W.resolve_github(W.LOCALSEND[2])
t = time.time()
u4, _ = W.resolve_github(W.LOCALSEND[2])
ok(u3 == u4 and time.time() - t < 0.05, "resolve_github lần 2 dùng bộ nhớ đệm")

# 2. Tải 1 luồng (chuẩn) rồi tải nhiều luồng, so mã băm
dl.MULTI_MIN = 10 ** 18
a = tmp / "single"
t = time.time()
p1 = dl.Downloader({}, log=print).fetch(url, a)
t1 = time.time() - t
dl.MULTI_MIN = 1024 * 1024
b = tmp / "multi"
t = time.time()
p2 = dl.Downloader({}, log=print).fetch(url, b)
t2 = time.time() - t
print(f"1 luồng {t1:.1f}s · {dl.PARTS} luồng {t2:.1f}s · {p1.stat().st_size} byte")
ok(sha(p1) == sha(p2), "tải nhiều luồng ra đúng file")

# 3. Dừng giữa chừng -> giữ .part -> tải tiếp
c = tmp / "resume"
ev, prog = threading.Event(), {}
size = p1.stat().st_size


class StopAt(dl.Downloader):
    """dừng đúng lúc tải được 35% (mạng GitHub quá nhanh, không kịp bấm dừng bằng tay)"""
    def _add(self, n, total):
        super()._add(n, total)
        if self._done >= size * 0.35:
            self.stop.set()
dl.CHUNK = 64 * 1024
try:
    StopAt(prog, ev, print).fetch(url, c)
    ok(False, "dừng giữa chừng phải báo Stopped")
except dl.Stopped:
    part = c / (p1.name + ".part")
    ok(part.exists() and (c / (p1.name + ".part.json")).exists(), "dừng: giữ .part + .part.json")
    meta = json.loads((c / (p1.name + ".part.json")).read_text(encoding="utf-8"))
    got = sum(s[2] for s in meta.get("segs", []))
    print("đã có", got, "/", size)
    prog2 = {}
    p3 = dl.Downloader(prog2, log=print).fetch(url, c)
    ok(sha(p3) == sha(p1), "tải tiếp ra đúng file")
    ok(not part.exists(), "tải xong xóa .part")
# 1 luồng + tải tiếp
dl.MULTI_MIN = 10 ** 18
d = tmp / "resume1"
ev, prog = threading.Event(), {}
try:
    StopAt(prog, ev, print).fetch(url, d)
    ok(False, "1 luồng: dừng giữa chừng phải báo Stopped")
except dl.Stopped:
    ok((d / (p1.name + ".part")).exists(), "1 luồng: giữ .part khi dừng")
p4 = dl.Downloader({}, log=print).fetch(url, d)
ok(sha(p4) == sha(p1), "1 luồng: tải tiếp bằng Range ra đúng file")
# file đã tải: dùng lại
t = time.time()
p5 = dl.Downloader({}, log=print).fetch(url, a)
ok(p5 == p1 and time.time() - t < 10, "dùng lại file đã tải")

# 4. Thông tin máy: phần nhanh + phần chậm
t = time.time()
fast = W.Engine._read_sysinfo0(W.Engine)
tf = time.time() - t
t = time.time()
sl = W.Engine._read_sysinfo_slow(W.Engine)
ts = time.time() - t
print(f"nhanh {tf:.1f}s · chậm {ts:.1f}s")
print("slow:", json.dumps(sl, ensure_ascii=False)[:1500])
ok("pc" in fast and "err" not in fast, "đọc phần nhanh")
ok("err" not in sl and sl.get("license") and isinstance(sl.get("drivers"), list) and isinstance(sl.get("smart"), list), "đọc phần chậm ra JSON đủ mục")
m = W.Engine._merge_slow(fast, sl)
ok(m.get("slow") and m["os"]["license"] != "Đang kiểm tra...", "ghép phần chậm")
for desc, want in [("[4.0] Core OEM:DM", "Home"), ("[4.0] CoreSingleLanguage OEM:DM", "Home Single Language"), ("[4.0] Professional OEM:DM", "Pro"), ("", "")]:
    ok(W.Engine.oem_edition(desc) == want, f"key BIOS {desc!r} -> {want!r}")

# 5. Báo cáo bàn giao -> PDF bằng Edge
h = report.build(m, "Hoàng Phát 360", "Thử báo cáo\ndòng 2", [("09:15", "Google Chrome"), ("09:20", "UniKey")], "AAAA-BBBB-CCCC-DDDD", 3)
hf = tmp / "BanGiao.html"
hf.write_text(h, encoding="utf-8")
pf = tmp / "BanGiao.pdf"
t = time.time()
r = report.to_pdf(hf, pf)
print("edge:", report.edge_exe(), f"{time.time() - t:.1f}s", pf.stat().st_size if pf.exists() else 0)
ok(r, "báo cáo ra PDF bằng Edge")

# 6. Dấu vân tay ổ đĩa
fn = getattr(W.Api.disk_sig, "__wrapped__", W.Api.disk_sig)
s1, s2 = fn(None), fn(None)
print("disk_sig:", s1)
ok(s1 == s2 and "P0" in s1, "disk_sig ổn định, thấy ổ vật lý 0")

print("\nLỖI:", fail if fail else "không")
sys.exit(1 if fail else 0)
