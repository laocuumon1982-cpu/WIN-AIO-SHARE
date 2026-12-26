"""Win AIO by Duy Anh - Kiểm tra link tải của mọi nút phần mềm (v7.14).

Mỗi nút được kiểm tra theo đúng loại nguồn, chỉ hỏi máy chủ chứ KHÔNG tải cả file:
  winget:ID           -> winget show (ID còn trong kho winget / Microsoft Store không)
  github:chủ/repo|mẫu -> trang Releases của GitHub (không dùng API nên không bị giới hạn 60 lần / giờ): còn kho, còn bản phát hành,
                         còn file khớp mẫu không
  codeberg: / page:   -> dùng đúng hàm tìm link của tool
  Google Drive        -> file còn, còn chia sẻ công khai, có đang hết lượt tải 24 giờ không
  MediaFire           -> file còn hay đã bị xóa
  link web khác       -> máy chủ trả lời được không (404 = hỏng)
  embed:              -> file nhúng còn trong tool không
Kết quả: ok (dùng được) / bad (chắc chắn hỏng, cần sửa) / warn (chưa chắc: hết lượt tải, trang chặn kiểm tra tự động, lỗi mạng)
/ skip (lệnh, PowerShell, Office... không có link để kiểm tra).
"""
import concurrent.futures as cf
import re
import threading
import time

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
TIMEOUT = 20


def _sess():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "vi,en;q=0.8"})
    return s


def _peek(r, n=300_000):
    """Đọc tối đa n byte đầu của trang (không tải hết file lớn)."""
    buf = b""
    for chunk in r.iter_content(65536):
        buf += chunk
        if len(buf) >= n:
            break
    r.close()
    return buf.decode(r.encoding or "utf-8", "ignore")


def _fname(r):
    cd = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", cd) or re.search(r'filename="?([^";]+)"?', cd)
    if m:
        from urllib.parse import unquote
        return unquote(m.group(1))
    return ""


def _size(r):
    try:
        n = int(r.headers.get("Content-Length") or 0)
    except ValueError:
        n = 0
    if not n:
        return ""
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB":
            return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
    return ""


# ------------------------------------------------------------------ từng loại nguồn
def check_drive(url):
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?.*?id=)([\w-]{20,})", url)
    if not m:
        if "drive.google.com/drive/folders/" in url or "/drive/u/" in url:
            return check_web(url)
        return check_web(url)
    s = _sess()
    r = s.get(f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t",
              stream=True, timeout=TIMEOUT, allow_redirects=True)
    if "accounts.google.com" in r.url or "ServiceLogin" in r.url:
        r.close()
        return "bad", "File Drive không còn chia sẻ công khai (bắt đăng nhập)"
    if r.status_code == 404:
        r.close()
        return "bad", "File không còn trên Google Drive (đã xóa hoặc đổi quyền)"
    if r.status_code in (401, 403):
        r.close()
        return "bad", f"Google Drive từ chối (mã {r.status_code}) - file không còn chia sẻ công khai"
    if r.status_code >= 400:
        r.close()
        return "warn", f"Google Drive trả mã {r.status_code}"
    if "text/html" not in r.headers.get("Content-Type", ""):
        name, size = _fname(r), _size(r)
        r.close()
        return "ok", " · ".join(x for x in (name, size) if x)
    html = _peek(r)
    low = html.lower()
    if "quota exceeded" in low or "too many users have viewed or downloaded" in low or "vượt quá hạn mức" in low:
        return "warn", "Google Drive tạm hết lượt tải (thử lại sau 24 giờ hoặc tạo bản sao file)"
    if re.search(r"<form[^>]+action=\"[^\"]*download", html):          # file lớn: trang cảnh báo quét virus -> file vẫn còn
        nm = re.search(r'<a href="/open\?id=[^"]+">([^<]+)</a>', html)
        return "ok", (nm.group(1) if nm else "file lớn - Drive không quét virus được")
    if "does not exist" in low or "không tồn tại" in low or "sorry, the file" in low:
        return "bad", "File không còn trên Google Drive"
    return "warn", "Google Drive trả về trang web thay vì file - mở link bằng trình duyệt để xem"


def check_mediafire(url):
    s = _sess()
    r = s.get(url, timeout=TIMEOUT, allow_redirects=True)
    low = r.text.lower()
    if r.status_code == 404 or "error.php" in r.url or "file removed" in low or "invalid or deleted file" in low or \
            "the key you provided for file download was invalid" in low:
        return "bad", "File MediaFire đã bị xóa hoặc link sai"
    if r.status_code >= 400:
        return "warn", f"MediaFire trả mã {r.status_code}"
    m = re.search(r'href="(https?://download\d*\.mediafire\.com/[^"]+)"', r.text) or re.search(r'data-scrambled-url="([^"]+)"', r.text)
    if m:
        nm = re.search(r'<div class="filename">([^<]+)</div>', r.text) or re.search(r"<title>([^<]+?)\s*-\s*MediaFire", r.text)
        sz = re.search(r"Download \(([\d.,]+\s*[KMG]B)\)", r.text)
        return "ok", " · ".join(x for x in ((nm.group(1).strip() if nm else ""), (sz.group(1) if sz else "")) if x)
    return "warn", "Không thấy nút Download trong trang MediaFire"


def check_web(url):
    s = _sess()
    if "codeberg.org" in url.lower():        # Codeberg chặn User-Agent trình duyệt (trang chống bot) -> xưng tên tool như lúc tải
        s.headers["User-Agent"] = "WinAIO"
    try:
        r = s.head(url, timeout=TIMEOUT, allow_redirects=True)
        code = r.status_code
    except Exception:                       # noqa: BLE001
        code = 0
    if code in (0, 400, 403, 405, 406, 429, 501) or code >= 500:
        r = s.get(url, stream=True, timeout=TIMEOUT, allow_redirects=True)
        code = r.status_code
        r.close()
    if "accounts.google.com" in (getattr(r, "url", "") or ""):
        return "bad", "Link Google bắt đăng nhập - không còn chia sẻ công khai"
    if code in (404, 410):
        return "bad", f"Trang không còn (mã {code})"
    if code in (401, 403, 429):
        return "warn", f"Trang chặn kiểm tra tự động (mã {code}) - bấm thử bằng trình duyệt"
    if code >= 500:
        return "warn", f"Máy chủ đang lỗi (mã {code})"
    if code >= 400:
        return "bad", f"Link lỗi (mã {code})"
    name, size = _fname(r), _size(r)
    return "ok", " · ".join(x for x in (name, size) if x)


def check_github(src):
    """github:chủ/repo[@tag]|mẫu - đọc trang Releases (HTML) thay cho API để không bị giới hạn lượt hỏi."""
    body = src.split(":", 1)[1].strip()
    repo, _, pat = body.partition("|")
    repo, _, tag = repo.strip().strip("/").partition("@")
    s = _sess()
    if not tag:
        r = s.get(f"https://github.com/{repo}/releases/latest", timeout=TIMEOUT, allow_redirects=False)
        if r.status_code == 404:
            return "bad", f"Không còn kho {repo} trên GitHub (đã xóa / đổi tên / để riêng tư)"
        if r.status_code == 429:
            raise RuntimeError("rate")
        loc = r.headers.get("Location", "")
        m = re.search(r"/releases/tag/([^/?#]+)$", loc)
        if not m:
            if r.status_code in (301, 302) and loc.rstrip("/").endswith("/releases"):
                return "bad", f"Kho {repo} không còn bản phát hành nào"
            if r.status_code in (301, 302) and re.search(r"github\.com/[^/]+/[^/]+/releases", loc):   # kho đổi tên -> đi theo
                repo = re.search(r"github\.com/([^/]+/[^/]+)/releases", loc).group(1)
                return check_github("github:" + repo + ("|" + pat if pat else ""))
            raise RuntimeError(f"GitHub trả mã {r.status_code}")
        tag = m.group(1)
    r = s.get(f"https://github.com/{repo}/releases/expanded_assets/{tag}", timeout=TIMEOUT)
    if r.status_code == 404:
        return "bad", f"Không thấy bản phát hành {tag} của {repo}"
    if r.status_code == 429:
        raise RuntimeError("rate")
    r.raise_for_status()
    from urllib.parse import unquote
    names = sorted({unquote(x) for x in re.findall(rf'href="/{re.escape(repo)}/releases/download/[^/"]+/([^"]+)"', r.text, re.I)})
    rx = re.compile(pat.strip() or r"\.(exe|msi|zip)$", re.I)
    hit = [n for n in names if rx.search(n)]
    if not hit:
        return "bad", f"Bản {tag} của {repo} không có file khớp mẫu '{pat}' (Admin bấm ✎ sửa mẫu tên file)" + \
            (f" · file có: {', '.join(names[:4])}" + ("..." if len(names) > 4 else "") if names else "")
    return "ok", f"{tag} · {hit[0]}"


def github_html(src):
    """v7.18: lấy link file mới nhất qua trang HTML (dùng khi API GitHub hết 60 lượt / giờ). Trả (link, tag)."""
    body = src.split(":", 1)[1].strip()
    repo, _, pat = body.partition("|")
    repo, _, tag = repo.strip().strip("/").partition("@")
    s = _sess()
    if not tag:
        r = s.get(f"https://github.com/{repo}/releases/latest", timeout=TIMEOUT, allow_redirects=False)
        m = re.search(r"/releases/tag/([^/?#]+)$", r.headers.get("Location", ""))
        if not m:
            raise RuntimeError(f"Không đọc được bản mới nhất của {repo} (GitHub trả mã {r.status_code})")
        tag = m.group(1)
    r = s.get(f"https://github.com/{repo}/releases/expanded_assets/{tag}", timeout=TIMEOUT)
    r.raise_for_status()
    from urllib.parse import unquote
    links = re.findall(rf'href="(/{re.escape(repo)}/releases/download/[^"]+)"', r.text, re.I)
    rx = re.compile(pat.strip() or r"\.(exe|msi|zip)$", re.I)
    hit = [h for h in links if rx.search(unquote(h.rsplit("/", 1)[-1]))]
    if "portable" in pat.lower():
        hit.sort(key=lambda h: "portable" not in h.lower())
    if not hit:
        raise RuntimeError(f"Bản {tag} của {repo} không có file khớp mẫu '{pat}'")
    return "https://github.com" + hit[0], unquote(tag)


# ------------------------------------------------------------------ chạy
def check_app(a, ctx):
    """a: dict nút (src, kind). ctx: winget(pkg) -> dict|None, resolve(src) -> (url, ver), embed_ok(name) -> bool."""
    src, kind = (a.get("src") or "").strip(), a.get("kind")
    if kind == "none":
        return "bad", "Nút chưa có nguồn tải"
    if kind in ("cmd", "ps", "office", "file"):
        return "skip", ""
    if kind == "embed":
        return ("ok", "file nhúng có trong tool") if ctx["embed_ok"](src.split(":", 1)[1].strip()) else ("bad", "Không còn file nhúng trong tool")
    if kind == "winget":
        pkg = src.split(":", 1)[1].strip()
        w = ctx["winget"](pkg)
        if not w:
            return "warn", "Không hỏi được kho winget (mạng / winget lỗi)"
        if not w.get("ok"):
            return "bad", f"ID winget '{pkg}' không còn trong kho (đã đổi tên hoặc bị gỡ) - Admin bấm ✎ để đổi ID"
        return "ok", " · ".join(x for x in (w.get("pname") or "", ("bản " + w["ver"]) if w.get("ver") else "") if x)
    if kind == "github":
        if src.lower().startswith("github:"):
            try:
                return check_github(src)
            except Exception:               # noqa: BLE001 - trang HTML lỗi / bị giới hạn -> thử đường API của tool
                pass
        try:
            url, ver = ctx["resolve"](src)
            return "ok", " · ".join(x for x in (ver, url.rsplit("/", 1)[-1]) if x)
        except Exception as e:              # noqa: BLE001
            msg = str(e)
            return ("warn" if "60 lần" in msg or "tạm chặn" in msg or "timed out" in msg.lower() else "bad"), msg
    url = src.split(":", 1)[1].strip() if kind == "open" else src
    url = url.split("|", 1)[0].strip()
    if not re.match(r"^https?://", url, re.I):
        return "skip", ""
    if "drive.google.com" in url or "drive.usercontent.google.com" in url:
        return check_drive(url)
    if "mediafire.com" in url:
        return check_mediafire(url)
    return check_web(url)


def run(apps, ctx, prog=None, stop=None, workers=6):
    """Kiểm tra tất cả. apps: [{id, name, src, kind, group}]. Trả {id: {"s", "why", "src", "name", "group"}} + tóm tắt."""
    res, lock, done = {}, threading.Lock(), [0]
    todo = [a for a in apps if (a.get("src") or "").strip() or a.get("kind") == "none"]
    wg = [a for a in todo if a.get("kind") == "winget"]
    net = [a for a in todo if a.get("kind") != "winget"]
    total = max(1, len(todo))

    def one(a):
        if stop is not None and stop.is_set():
            return
        try:
            s, why = check_app(a, ctx)
        except Exception as e:              # noqa: BLE001
            s, why = "warn", "Không kiểm tra được: " + (str(e)[:160] or e.__class__.__name__)
        with lock:
            res[str(a["id"])] = {"s": s, "why": why, "src": a.get("src", ""), "name": a.get("name", ""), "group": a.get("group", "")}
            done[0] += 1
            if prog:
                prog(done[0] * 100 // total, f"Đã kiểm tra {done[0]}/{len(todo)}: {a.get('name', '')}")

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, a) for a in net]
        with cf.ThreadPoolExecutor(max_workers=2) as ew:        # winget: 2 luồng là đủ, nhiều hơn dễ khóa nguồn winget
            list(ew.map(one, wg))
        for f in futs:
            f.result()
    cnt = {k: sum(1 for v in res.values() if v["s"] == k) for k in ("ok", "bad", "warn", "skip")}
    return {"ts": time.time(), "res": res, "count": cnt, "total": len(todo)}
