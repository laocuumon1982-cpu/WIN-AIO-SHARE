"""Win AIO by Duy Anh - v7.18: Báo cáo bàn giao máy cho khách (HTML + PDF qua Microsoft Edge in ẩn)."""
import datetime as dt
import html
import os
import shutil
import subprocess
from pathlib import Path

E = lambda x: html.escape(str(x if x is not None else ""))       # noqa: E731


def _gb(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return ""
    return f"{n / 1000:.1f} TB" if n >= 1000 else f"{n:.0f} GB"


def _row(k, v, cls=""):
    return f'<tr><th>{E(k)}</th><td class="{cls}">{v}</td></tr>' if v not in (None, "", []) else ""


def build(si, shop, note, installed, hwid="", visits=0):
    """si: thông tin máy (Engine.sysinfo). installed: [(giờ, tên)] phần mềm cài hôm nay. Trả chuỗi HTML."""
    si = si or {}
    pc, os_, cpu, ram, bd = (si.get(k) or {} for k in ("pc", "os", "cpu", "ram", "board"))
    now = dt.datetime.now()
    good = lambda t, ok: f'<b class="{"ok" if ok else "bad" if ok is False else ""}">{E(t)}</b>'       # noqa: E731
    lic = os_.get("license", "")
    oem = os_.get("oem") or {}
    info = "".join([
        _row("Tên máy", E(pc.get("name"))),
        _row("Model", E(" ".join(x for x in (pc.get("maker"), pc.get("model")) if x)) + (f" · {E(pc.get('type'))}" if pc.get("type") else "")),
        _row("Service Tag / Serial", E(pc.get("tag"))),
        _row("Hardware ID (HWID)", E(hwid or (pc.get("hwid") or {}).get("id", ""))),
        _row("Windows", E(f"{os_.get('name', '')} {os_.get('ver', '')} (build {os_.get('build', '')}, {os_.get('arch', '')})")),
        _row("Bản quyền Windows", good(lic, "Đã" in lic if lic else None)),
        _row("Key gắn trong BIOS", E(f"Windows {oem.get('edition')}" if oem.get("edition") else "") + (f" · {E(oem.get('key'))}" if oem.get("key") else "")),
        _row("CPU", E(f"{cpu.get('name', '')} · {cpu.get('cores', '')} nhân {cpu.get('threads', '')} luồng")),
        _row("RAM", E(f"{ram.get('total', '')} GB {ram.get('type', '')}" + (f" {ram.get('speed')} MT/s" if ram.get("speed") else "") +
                      (" · " + " + ".join(f"{x.get('size')} GB" for x in ram.get("sticks") or []) if ram.get("sticks") else "") +
                      (f" · {ram.get('slots')} khe" if ram.get("slots") else ""))),
        _row("Card đồ họa", "<br>".join(E(f"{g.get('name')}" + (f" · {g.get('vram')} GB" if g.get("vram") else "")) for g in si.get("gpu") or [])),
        _row("Mainboard / BIOS", E(" ".join(x for x in (bd.get("maker"), bd.get("product")) if x) + (f" · BIOS {bd.get('bios')} {bd.get('bios_date', '')}" if bd.get("bios") else ""))),
        _row("Bảo mật", E(f"Khởi động {bd.get('mode', '?')} · Secure Boot {bd.get('secure', '?')} · TPM {bd.get('tpm', '?')}")),
    ])
    disks = ""
    for d in si.get("disks") or []:
        sm = d.get("smart") or {}
        extra = []
        if sm.get("temp"):
            extra.append(f"{sm['temp']}°C")
        if sm.get("wear") is not None:
            extra.append(f"đã hao mòn {sm['wear']}%")
        if sm.get("hours"):
            extra.append(f"đã chạy {sm['hours']:,} giờ".replace(",", "."))
        if sm.get("rerr"):
            extra.append(f"{sm['rerr']} lỗi đọc")
        disks += f"<tr><td>{E(d.get('name'))}</td><td>{E(' '.join(x for x in (d.get('bus'), d.get('media')) if x))}</td><td>{_gb(d.get('size'))}</td>" \
                 f"<td>{good(d.get('health') or '?', d.get('health') == 'Tốt' if d.get('health') else None)}</td><td>{E(' · '.join(extra))}</td></tr>"
    bat = si.get("battery") or {}
    bat_html = ""
    if bat:
        h = bat.get("health")
        bat_html = "<h2>🔋 Pin</h2><table class=kv>" + "".join([
            _row("Độ chai còn lại", good(f"{h}% dung lượng gốc", h >= 80 if h is not None else None) if h is not None else ""),
            _row("Dung lượng", E(f"{bat.get('full', 0) / 1000:.1f} Wh / thiết kế {bat.get('design', 0) / 1000:.1f} Wh") if bat.get("design") else ""),
            _row("Số lần sạc", E(bat.get("cycles")) if bat.get("cycles") else ""),
            _row("Pin hiện tại", E(f"{bat.get('charge')}%") if bat.get("charge") is not None else ""),
        ]) + "</table>"
    drv = si.get("drivers") or []
    drv_html = "<h2>🧩 Driver</h2>" + (
        '<p class="ok">✔ Đã đủ driver - không còn thiết bị nào bị lỗi / thiếu driver.</p>' if si.get("slow") and not drv else
        ("<table><tr><th>Thiết bị</th><th>Mã phần cứng</th><th>Mã lỗi</th></tr>" +
         "".join(f"<tr><td>{E(x.get('name') or 'Thiết bị không rõ')}</td><td class=mono>{E(x.get('id'))}</td><td>{E(x.get('code'))}</td></tr>" for x in drv) + "</table>")
        if drv else "<p>Chưa đọc được danh sách driver.</p>")
    sw = "".join(f"<li><span>{E(t)}</span>{E(n)}</li>" for t, n in installed) or "<li>Không có phần mềm nào được cài trong hôm nay.</li>"
    note_html = f"<h2>📝 Ghi chú của kỹ thuật</h2><div class=note>{E(note).replace(chr(10), '<br>')}</div>" if (note or "").strip() else ""
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>Biên bản bàn giao máy - {E(pc.get('name'))}</title>
<style>
@page {{ size: A4; margin: 14mm 13mm; }}
body {{ font: 11pt "Segoe UI", Arial, sans-serif; color: #1b2233; margin: 0; }}
header {{ display: flex; align-items: center; border-bottom: 3px solid #e0262a; padding-bottom: 8px; margin-bottom: 10px; }}
header .shop {{ font-size: 20pt; font-weight: 800; color: #e0262a; }}
header .sub {{ color: #5a6478; font-size: 10pt; }}
header .r {{ margin-left: auto; text-align: right; font-size: 10pt; color: #5a6478; }}
h1 {{ font-size: 15pt; margin: 6px 0 4px; }}
h2 {{ font-size: 12pt; margin: 14px 0 5px; padding: 3px 8px; background: #f1f4fa; border-left: 4px solid #2f7fa3; }}
table {{ width: 100%; border-collapse: collapse; font-size: 10pt; }}
td, th {{ border: 1px solid #d9deea; padding: 4px 7px; text-align: left; vertical-align: top; }}
table.kv th {{ width: 30%; background: #fafbfe; font-weight: 600; }}
tr th {{ background: #fafbfe; }}
.ok {{ color: #15803d; }} .bad {{ color: #c81e1e; }} .mono {{ font-family: Consolas, monospace; font-size: 9pt; word-break: break-all; }}
ul.sw {{ columns: 2; margin: 4px 0; padding-left: 18px; }} ul.sw li span {{ color: #8a93a6; margin-right: 6px; font-size: 9pt; }}
.note {{ border: 1px dashed #b9c1d3; padding: 8px 10px; border-radius: 6px; }}
.sign {{ display: flex; justify-content: space-around; margin-top: 26px; text-align: center; }}
.sign div {{ width: 40%; }} .sign small {{ color: #8a93a6; }}
footer {{ margin-top: 18px; font-size: 8.5pt; color: #8a93a6; text-align: center; }}
</style></head><body>
<header><div><div class="shop">{E(shop)}</div><div class="sub">Biên bản bàn giao máy sau khi cài đặt / sửa chữa</div></div>
<div class="r">Ngày {now:%d/%m/%Y} · {now:%H:%M}{f"<br>Máy đã làm tại cửa hàng: {visits} lần" if visits > 1 else ""}</div></header>
<h1>💻 {E(pc.get('name'))} <small style="font-weight:400;color:#5a6478">{E(pc.get('maker'))} {E(pc.get('model'))}</small></h1>
<h2>Thông tin máy</h2><table class="kv">{info}</table>
<h2>💽 Ổ cứng</h2><table><tr><th>Ổ</th><th>Loại</th><th>Dung lượng</th><th>Sức khỏe</th><th>SMART</th></tr>{disks}</table>
{bat_html}{drv_html}
<h2>📦 Phần mềm đã cài hôm nay ({len(installed)})</h2><ul class="sw">{sw}</ul>
{note_html}
<div class="sign"><div><b>Khách hàng</b><br><small>(ký, ghi rõ họ tên)</small></div><div><b>Kỹ thuật {E(shop)}</b><br><small>(ký, ghi rõ họ tên)</small></div></div>
<footer>Báo cáo tạo bằng Win AIO by Duy Anh</footer>
</body></html>"""


def edge_exe():
    for c in (shutil.which("msedge"),
              *(Path(os.environ.get(v, "")) / "Microsoft" / "Edge" / "Application" / "msedge.exe" for v in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"))):
        if c and Path(c).exists() and str(c) not in (".", ""):
            return str(c)
    return ""


def to_pdf(html_file, pdf_file, timeout=90):
    """In HTML ra PDF bằng Microsoft Edge chạy ẩn (máy Windows 10/11 nào cũng có Edge). Trả True nếu tạo được."""
    exe = edge_exe()
    if not exe:
        return False
    prof = Path(html_file).parent / "_edge_tmp"
    try:
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer", f"--user-data-dir={prof}",
                        f"--print-to-pdf={pdf_file}", Path(html_file).resolve().as_uri()],
                       timeout=timeout, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except Exception:                       # noqa: BLE001
        return False
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    return Path(pdf_file).exists() and Path(pdf_file).stat().st_size > 1000
