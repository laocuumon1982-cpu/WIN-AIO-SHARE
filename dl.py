"""Win AIO by Duy Anh - bộ tải file (v7.18).

- Tải nhiều luồng (như IDM) cho file từ 32 MB khi máy chủ cho tải từng đoạn (Accept-Ranges): 6 luồng song song.
- Tải tiếp khi rớt mạng / bấm dừng: giữ file .part + .part.json (link, dung lượng, các đoạn đã xong), lần sau tải tiếp phần còn lại.
- Lỗi mạng tự thử lại 4 lần (nghỉ 2, 4, 8 giây), mỗi lần tải tiếp từ chỗ đang dở.
- Tải xong so dung lượng thật với dung lượng máy chủ báo: thiếu là báo lỗi, không đem file thiếu đi cài.
- Google Drive: trang cảnh báo file lớn -> tự lấy link tải thật; trang "hết lượt tải 24 giờ" -> báo rõ lý do (không mở trình duyệt).
- MediaFire: lấy link nút Download trong trang.
"""
import base64
import json
import os
import re
import threading
import time
from pathlib import Path
from urllib.parse import unquote, urlparse

MULTI_MIN = 32 * 1024 * 1024        # file từ 32 MB trở lên mới chia luồng
PARTS = 6
CHUNK = 512 * 1024
RETRY = 4
DL_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class Stopped(Exception):
    pass


class QuotaError(RuntimeError):
    pass


def ua_for(url, app_ver=""):
    """Codeberg chặn trình duyệt giả (trang chống bot Anubis bắt chạy JavaScript) -> xưng tên tool."""
    return ("WinAIO/" + app_ver).rstrip("/") if "codeberg.org" in (url or "").lower() else DL_UA


def gdrive_direct(url):
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?.*?id=)([\w-]{20,})", url or "")
    if m:
        return f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t"
    return url


def mediafire_direct(html):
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
    return None


def human(n):
    n = float(n or 0)
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return ""


def file_name(r):
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    name = unquote(m.group(1)) if m else unquote(Path(urlparse(r.url).path).name)
    name = re.sub(r'[\\/:*?"<>|]', "_", (name or "").strip()) or "setup.exe"
    if "." not in name:
        name += ".exe"
    return name


def _net_err(e):
    import requests
    return isinstance(e, (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError, ConnectionError, TimeoutError, OSError)) \
        and not isinstance(e, (Stopped, QuotaError, FileNotFoundError, PermissionError))


class Downloader:
    """Một lần tải. prog: dict để báo tiến độ (phase, done, total, pct, dl, speed) - dùng chung với thanh % của tool."""

    def __init__(self, prog=None, stop=None, log=None, app_ver=""):
        self.prog = prog if prog is not None else {}
        self.stop = stop or threading.Event()
        self.log = log or (lambda *a, **k: None)
        self.app_ver = app_ver
        self._lock = threading.Lock()
        self._done = 0
        self._base = 0                      # phần đã có từ lần trước (tải tiếp) - không tính vào tốc độ
        self._t0 = time.time()
        self._last = 0.0

    # ---------- tiến độ
    def _add(self, n, total):
        with self._lock:
            self._done += n
            now = time.time()
            if now - self._last < 0.25 and self._done < total:
                return
            self._last = now
            sp = (self._done - self._base) / max(0.1, now - self._t0)
            pc = int(self._done * 100 / total) if total else -1
            self.prog.update(done=self._done, pct=pc, dl=pc, speed=human(sp) + "/s")

    def _check(self):
        if self.stop.is_set():
            raise Stopped()

    def _sess(self, url):
        import requests
        s = requests.Session()
        s.headers["User-Agent"] = ua_for(url, self.app_ver)
        a = requests.adapters.HTTPAdapter(pool_connections=PARTS + 2, pool_maxsize=PARTS + 2)
        s.mount("https://", a)
        s.mount("http://", a)
        return s

    # ---------- mở link: xử lý trang Google Drive / MediaFire, trả response đang mở (stream)
    def open(self, url):
        url = gdrive_direct(url)
        s = self._sess(url)
        r = s.get(url, stream=True, timeout=30, allow_redirects=True)
        ctype = r.headers.get("Content-Type", "")
        if "text/html" in ctype:
            html = r.text
            low = html.lower()
            if "quota exceeded" in low or "too many users have viewed or downloaded" in low or "vượt quá hạn mức" in low:
                raise QuotaError("Google Drive tạm hết lượt tải file này (thử lại sau vài giờ, hoặc Admin tạo bản sao file trên Drive rồi đổi link)")
            form = re.search(r'<form[^>]+action="([^"]+)"', html)
            if form and "drive" in r.url:            # file lớn: trang cảnh báo không quét virus -> form tải thật
                params = dict(re.findall(r'name="([^"]+)"\s+value="([^"]*)"', html))
                r = s.get(form.group(1).replace("&amp;", "&"), params=params, stream=True, timeout=30)
            elif "mediafire.com" in r.url:
                real = mediafire_direct(html)
                if real:
                    r = s.get(real, stream=True, timeout=30, allow_redirects=True, headers={"Referer": url})
            if "accounts.google.com" in r.url:
                raise RuntimeError("File Google Drive không còn chia sẻ công khai (bắt đăng nhập)")
        if r.status_code == 404:
            raise RuntimeError("Link tải không còn (404)")
        r.raise_for_status()
        return s, r

    # ---------- tải
    def fetch(self, url, folder, keep=True):
        """Tải url vào folder. Trả Path file, hoặc ("web", url_trang) nếu link là trang web. Stopped khi bị dừng (giữ .part để tải tiếp)."""
        self.prog.update(phase="Đang kết nối", pct=0)
        s, r = self.open(url)
        if "text/html" in r.headers.get("Content-Type", ""):
            r.close()
            return ("web", r.url)
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        name = file_name(r)
        out = folder / name
        total = int(r.headers.get("Content-Length") or 0) if "gzip" not in r.headers.get("Content-Encoding", "") else 0
        real = r.url
        ranges = r.headers.get("Accept-Ranges", "").lower() == "bytes" and total > 0
        if out.exists() and total and out.stat().st_size == total and keep:
            r.close()
            self.prog.update(dl=100, pct=100, done=total, total=total)
            self.log(f"Dùng lại file đã tải: {out.name}")
            return out
        part, meta_f = out.with_name(out.name + ".part"), out.with_name(out.name + ".part.json")
        meta = {}
        if part.exists() and meta_f.exists():
            try:
                meta = json.loads(meta_f.read_text(encoding="utf-8"))
            except ValueError:
                meta = {}
            if meta.get("total") != total or not ranges:
                meta = {}
        if not meta:
            part.unlink(missing_ok=True)
        self.prog.update(phase="Đang tải", total=total, dl=0 if total else -1, done=0)
        self._t0 = time.time()
        try:
            if ranges and total >= MULTI_MIN:
                r.close()
                self._multi(s, real, part, meta_f, total, meta)
            else:
                self._single(s, real, part, meta_f, total, r, resume=bool(meta) and ranges)
        except Stopped:
            self.log(f"Đã dừng tải {name} - giữ phần đã tải ({human(self._done)}) để lần sau tải tiếp", "dim")
            raise
        size = part.stat().st_size
        if total and size != total:
            raise RuntimeError(f"File tải về bị thiếu ({human(size)} / {human(total)}) - bấm cài lại để tải tiếp phần còn lại")
        os.replace(part, out)
        meta_f.unlink(missing_ok=True)
        self.prog.update(done=size, pct=100, dl=100)
        took = max(0.1, time.time() - self._t0)
        self.log(f"Đã tải {out.name} ({human(size)}, {human((size - self._base) / took)}/s" + (f", tải tiếp từ {human(self._base)}" if self._base else "") + ")")
        return out

    def _single(self, s, url, part, meta_f, total, first, resume):
        """1 luồng, tự thử lại + tải tiếp bằng Range (nếu máy chủ cho)."""
        r = first
        have = part.stat().st_size if (resume and part.exists()) else 0
        if have:
            r.close()
            r = None
        if total:
            meta_f.write_text(json.dumps({"total": total, "url": url}), encoding="utf-8")
        self._done = self._base = have
        attempt, mark = 0, have
        while True:
            try:
                if r is None:
                    h = {"Range": f"bytes={have}-"} if have else {}
                    r = s.get(url, stream=True, timeout=30, headers=h)
                    if have and r.status_code != 206:       # máy chủ không cho tải tiếp -> tải lại từ đầu
                        have, self._done = 0, 0
                    r.raise_for_status()
                with open(part, "ab" if have else "wb") as f:
                    for chunk in r.iter_content(CHUNK):
                        self._check()
                        if chunk:
                            f.write(chunk)
                            have += len(chunk)
                            self._add(len(chunk), total)
                r.close()
                if not total or have >= total:
                    return
                raise ConnectionError("máy chủ ngắt giữa chừng")
            except Stopped:
                raise
            except Exception as e:          # noqa: BLE001
                try:
                    r and r.close()
                except Exception:           # noqa: BLE001
                    pass
                r = None
                if have > mark:                  # lần này có tải thêm được -> không tính là 1 lần thử hỏng
                    attempt, mark = 0, have
                if attempt >= RETRY or not _net_err(e):
                    raise
                w = min(8, 2 ** (attempt + 1))
                attempt += 1
                self.log(f"   Mạng chập chờn ({e.__class__.__name__}) - thử lại sau {w} giây, tải tiếp từ {human(have)}...", "dim")
                self.prog.update(phase=f"Mất kết nối - thử lại {attempt}/{RETRY}")
                for _ in range(w * 4):
                    self._check()
                    time.sleep(0.25)
                self.prog.update(phase="Đang tải")

    def _multi(self, s, url, part, meta_f, total, meta):
        """Chia PARTS đoạn, mỗi đoạn 1 luồng ghi thẳng vào đúng vị trí trong file .part."""
        size = total // PARTS
        segs = meta.get("segs") or [[i * size, (total - 1) if i == PARTS - 1 else (i + 1) * size - 1, 0] for i in range(PARTS)]
        if not part.exists() or part.stat().st_size != total:
            with open(part, "wb") as f:
                f.truncate(total)
            for sg in segs:
                sg[2] = 0
        self._done = self._base = sum(sg[2] for sg in segs)
        errs = []
        mlock = threading.Lock()

        def save_meta():
            with mlock:
                meta_f.write_text(json.dumps({"total": total, "url": url, "segs": segs}), encoding="utf-8")
        save_meta()

        def worker(sg):
            attempt, mark = 0, sg[2]
            while True:
                a, b, got = sg
                if a + got > b:
                    return
                try:
                    with s.get(url, stream=True, timeout=30, headers={"Range": f"bytes={a + got}-{b}"}) as r:
                        if r.status_code != 206:
                            raise RuntimeError(f"máy chủ không cho tải từng đoạn (mã {r.status_code})")
                        with open(part, "r+b") as f:
                            f.seek(a + got)
                            n = 0
                            for chunk in r.iter_content(CHUNK):
                                if self.stop.is_set() or errs:
                                    return
                                if not chunk:
                                    continue
                                chunk = chunk[:b - (a + sg[2]) + 1]
                                f.write(chunk)
                                sg[2] += len(chunk)
                                self._add(len(chunk), total)
                                n += len(chunk)
                                if n >= 8 * CHUNK:
                                    n = 0
                                    save_meta()
                    if a + sg[2] > b:
                        return
                    raise ConnectionError("máy chủ ngắt giữa chừng")
                except Exception as e:      # noqa: BLE001
                    if self.stop.is_set():
                        return
                    if sg[2] > mark:
                        attempt, mark = 0, sg[2]
                    if attempt >= RETRY or not _net_err(e):
                        errs.append(e)
                        return
                    save_meta()
                    for _ in range(4 * min(8, 2 ** (attempt + 1))):
                        if self.stop.is_set() or errs:
                            return
                        time.sleep(0.25)
                    attempt += 1

        th = [threading.Thread(target=worker, args=(sg,), daemon=True) for sg in segs]
        for t in th:
            t.start()
        for t in th:
            while t.is_alive():
                t.join(0.3)
        save_meta()
        self._check()
        if errs:
            e = errs[0]
            if isinstance(e, RuntimeError) and "từng đoạn" in str(e):       # máy chủ đổi ý -> tải 1 luồng từ đầu
                part.unlink(missing_ok=True)
                meta_f.unlink(missing_ok=True)
                self._done = 0
                return self._single(s, url, part, meta_f, total, s.get(url, stream=True, timeout=30), resume=False)
            raise e
