/* Win AIO by Duy Anh - v7.1: Ô TÌM NHANH TOÀN TOOL (Ctrl+K)
   Gõ "rufus", "take own", "wifi", "zalo"... -> nhảy đúng trang / tab nhỏ / nút / phần mềm. Không dấu cũng tìm được. */
const pkFold = s => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
let PK = {items: [], res: [], i: 0, open: false};

/* mục nằm trong trang dựng sau (Kho bộ cài, Custom ISO...) + từ khóa tiếng Anh / gọi tắt */
const PK_EXTRA = [
  ["💿", "Ventoy - tạo USB boot nhiều ISO", "Kho bộ cài WIN › Công cụ USB boot", "iso", "Ventoy", "usb boot"],
  ["💿", "Rufus - ghi ISO ra USB", "Kho bộ cài WIN › Công cụ USB boot", "iso", "Rufus", "usb boot"],
  ["💿", "AVL Win Master", "Kho bộ cài WIN › Công cụ USB boot", "iso", "AVL Win Master", "avl"],
  ["💿", "AVL WinPE 26H2 - tải ISO cứu hộ", "Kho bộ cài WIN › Công cụ USB boot", "iso", "AVL WinPE", "winpe avl cuu ho"],
  ["💿", "Anhdv Boot", "Kho bộ cài WIN › Công cụ USB boot", "iso", "Anhdv Boot", "anhdv"],
  ["🏗️", "Win11 Builder - thêm driver RST / Wi-Fi, KB, font, tiếng Việt vào ISO", "Kho bộ cài WIN › Custom ISO", "ciso", "", "w11b builder iso"],
  ["🧩", "Kho Driver Intel RST (IRST) + Wi-Fi Intel", "Kho bộ cài WIN", "iso", "IRST", "rst vmd raid driver wifi intel"],
  ["⬇", "Tải ISO Windows 10 / 11 chính chủ Microsoft", "Kho bộ cài WIN", "iso", "", "iso windows download fido microsoft"],
  ["🛠️", "Custom ISO - tạo bộ cài Windows riêng", "Custom ISO", "ciso", "", "custom iso build ntlite bloatware tich hop"],
  ["🔓", "Chiếm quyền file / thư mục (Take Ownership)", "Nguồn & Ổ USB › Chiếm quyền", "power:own", "", "take own ownership takeown chiem quyen quyen admin"],
  ["🔒", "App nào đang giữ file? · Xóa file không xóa được", "Nguồn & Ổ USB › Chiếm quyền", "power:own", "", "file dang mo khong xoa duoc unlock locked delete xoa han"],
  ["🧠", "Máy chạy nổi model AI nào? (llmfit · Ollama)", "Thiết lập Windows › Máy chạy nổi AI", "manage:ai", "", "ai llm llmfit ollama model gpu vram offline chatgpt"],
  ["🎨", "App tạo ảnh / AI chạy nổi không (VRAM)", "Thiết lập Windows › Máy chạy nổi AI", "manage:ai", "", "vram stable diffusion nsfw image studio faceswap gpu"],
  ["⬛", "Màn đen máy khách (Maintenance Curtain)", "Nguồn & Ổ USB › Màn đen máy khách", "power:cur", "", "curtain man den maintenance remote ultraviewer teamviewer khoa man hinh"],
  ["⏻", "Tắt máy ngay · Hẹn giờ tắt máy", "Nguồn & Ổ USB", "power:pw", "", "shutdown hen gio tat may force"],
  ["🔌", "Tháo ổ USB / ổ cứng ngoài an toàn", "Nguồn & Ổ USB", "power:pw", "", "eject safely remove usb hdd o cung"],
  ["🧪", "Test máy: màn hình, bàn phím, loa, mic, webcam, pin", "Test máy WIN · MAC", "test", "", "test keyboard dead pixel webcam mic loa pin battery"],
];

function pkBuild() {
  const it = [];
  const add = (ic, label, path, kind, go, kw) => it.push({ic, label, path, kind, go, hay: (h => h + " " + h.replace(/[-\s.]/g, ""))(pkFold(label + " " + path + " " + (kw || "")))});
  document.querySelectorAll(".nav[data-p]").forEach(n => {
    const p = n.dataset.p, t = n.querySelector(".hide-mini") ? n.querySelector(".hide-mini").textContent : n.textContent;
    add((n.querySelector(".ic") || {}).textContent || "▸", t.trim(), "Trang", "Trang", () => showPage(p));
  });
  document.querySelectorAll("#mtabs [data-t]").forEach(d => add("🗂️", d.textContent.trim(), "Thiết lập Windows", "Tab", () => { showPage("manage"); setTimeout(() => d.click(), 50); }));
  document.querySelectorAll("#pwtabs [data-t]").forEach(d => add("🗂️", d.textContent.trim(), "Nguồn & Ổ USB", "Tab", () => { showPage("power"); pwTab(d.dataset.t); }));
  PK_EXTRA.forEach(([ic, label, path, pg, find, kw]) => add(ic, label, path, "Mục", () => {
    const [p, t] = pg.split(":");
    if (p === "manage") { MT = t; showPage("manage"); } else { showPage(p); if (t) pwTab(t); }
    if (find) pkFlashText(find);
  }, kw));
  (INIT.tools || []).forEach(t => add((t.label.match(/^\S+/) || ["🧰"])[0], t.label.replace(/^\S+\s+/, ""), "Tiện ích nhanh › " + t.group, "Nút",
    () => { MT = "tools"; showPage("manage"); setTimeout(() => pkFlash(document.querySelector(`#tools [data-t="${CSS.escape(t.id)}"]`)), 250); }));
  (INIT.quick || []).forEach(q => add((q.label.match(/^\S+/) || ["⚡"])[0], "Mở " + q.label.replace(/^\S+\s+/, ""), "Mở nhanh (chạy luôn)", "Mở",
    () => { api("quick", q.target); toast("⚡ Đang mở " + q.label); }, q.target));
  (G || []).forEach(g => (g.apps || []).forEach(a => add(a.icon || "📦", a.name, "Cài phần mềm WIN › " + g.name, "Phần mềm", () => pkApp(a, g), a.note)));
  return it;
}
function pkApp(a, g) {
  showPage("apps");
  try {
    const M = typeof tabModel === "function" ? tabModel() : [];
    const i = M.findIndex(t => (t.groups || []).some(x => x === g.id || (x && x.id === g.id)));
    if (i >= 0 && typeof setTab === "function") { setTab(i); renderGroups(); }
  } catch (e) { /* bỏ qua */ }
  setTimeout(() => pkFlash(document.querySelector(`.arow[data-a="${a.id}"]`)), 200);
}
function pkFlash(el) {
  if (!el) return;
  el.scrollIntoView({behavior: "smooth", block: "center"});
  el.classList.remove("pk-hit"); void el.offsetWidth; el.classList.add("pk-hit");
  setTimeout(() => el.classList.remove("pk-hit"), 2600);
}
function pkFlashText(txt) {          // trang dựng chậm: chờ có phần tử chứa chữ rồi nháy
  let n = 0;
  const t = setInterval(() => {
    const el = [...document.querySelectorAll(".page.on b, .page.on h4, .page.on .bt4t")].find(x => x.textContent.trim().startsWith(txt));
    if (el || ++n > 20) { clearInterval(t); pkFlash(el && (el.closest(".bt4t, .sec, .tcard") || el)); }
  }, 150);
}
function pkSearch(q) {
  const w = pkFold(q).trim().split(/\s+/).filter(Boolean);
  if (!w.length) return PK.items.filter(x => x.kind === "Trang" || x.kind === "Tab");
  const kRank = {Trang: 0, Tab: 1, "Mục": 2, "Nút": 3, "Mở": 4, "Phần mềm": 5};
  return PK.items.map(x => {
    if (!w.every(t => x.hay.includes(t))) return null;
    const lab = pkFold(x.label), q1 = w.join(" ");
    let s = kRank[x.kind] || 6;
    if (lab.startsWith(q1)) s -= 10; else if ((" " + lab).includes(" " + w[0])) s -= 5; else if (lab.includes(q1)) s -= 3;
    return [s, x];
  }).filter(Boolean).sort((a, b) => a[0] - b[0]).map(x => x[1]).slice(0, 14);
}
function pkOpen() {
  if (PK.open) return;
  PK.items = pkBuild(); PK.open = true; PK.i = 0;
  const o = document.createElement("div"); o.id = "pkOv";
  o.innerHTML = `<div class="pk-box"><div class="pk-in"><span>🔍</span><input id="pkQ" placeholder="Tìm nhanh: rufus, take own, wifi, zalo, ổ cứng, tắt máy..." autocomplete="off" spellcheck="false"><kbd>Esc</kbd></div>
    <div class="pk-list" id="pkL"></div><div class="pk-ft"><span><kbd>↑</kbd><kbd>↓</kbd> chọn</span><span><kbd>Enter</kbd> mở</span><span><kbd>Ctrl</kbd>+<kbd>K</kbd> mở / đóng</span><span class="sp"></span><span>${PK.items.length} mục</span></div></div>`;
  document.body.appendChild(o);
  o.onclick = e => { if (e.target === o) pkClose(); const r = e.target.closest(".pk-r"); if (r) pkGo(+r.dataset.i); };
  o.onmousemove = e => { const r = e.target.closest(".pk-r"); if (r && +r.dataset.i !== PK.i) { PK.i = +r.dataset.i; pkDraw(); } };
  const q = $("pkQ");
  q.oninput = () => { PK.res = pkSearch(q.value); PK.i = 0; pkDraw(); };
  q.onkeydown = e => {
    if (e.key === "ArrowDown") { PK.i = Math.min(PK.res.length - 1, PK.i + 1); pkDraw(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { PK.i = Math.max(0, PK.i - 1); pkDraw(); e.preventDefault(); }
    else if (e.key === "Enter") { pkGo(PK.i); e.preventDefault(); }
    else if (e.key === "Escape") { pkClose(); e.preventDefault(); }
  };
  PK.res = pkSearch(""); pkDraw(); setTimeout(() => q.focus(), 10);
}
function pkDraw() {
  const L = $("pkL"); if (!L) return;
  L.innerHTML = PK.res.length ? PK.res.map((x, i) => `<div class="pk-r${i === PK.i ? " on" : ""}" data-i="${i}"><span class="pk-ic">${esc(x.ic)}</span>
      <span class="pk-tx"><b>${esc(x.label)}</b><small>${esc(x.path)}</small></span><i class="pk-k k${esc(x.kind).length}">${esc(x.kind)}</i></div>`).join("")
    : `<div class="pk-none">Không tìm thấy. Thử gõ ngắn hơn hoặc không dấu.</div>`;
  const on = L.querySelector(".on"); if (on) on.scrollIntoView({block: "nearest"});
}
function pkGo(i) { const x = PK.res[i]; if (!x) return; pkClose(); try { x.go(); } catch (e) { toast("Không mở được mục này", "err"); } }
function pkClose() { const o = $("pkOv"); if (o) o.remove(); PK.open = false; }
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "k") {
    e.preventDefault(); e.stopPropagation(); PK.open ? pkClose() : pkOpen();
  }
}, true);
document.addEventListener("DOMContentLoaded", () => {
  const b = $("bUpd"); if (!b || $("bPk")) return;
  const s = document.createElement("button"); s.className = "btn pk-btn"; s.id = "bPk"; s.title = "Tìm nhanh mọi trang, tab, nút, phần mềm (Ctrl+K)";
  s.innerHTML = `🔍 Tìm nhanh <kbd>Ctrl K</kbd>`; s.onclick = pkOpen; b.parentElement.insertBefore(s, b);
});
