/* Win AIO by Duy Anh - v6.7: CUSTOM ISO
   Giao diện 3 cột: Tuỳ chỉnh Windows · Gỡ bloatware · Tích hợp phần mềm (lấy từ tab Cài phần mềm WIN).
   Bấm "Tạo Windows ISO": v7.7 Win11 Builder chạy ngay trong Win AIO (w11b.py) - không còn Win11Builder.exe.
   Tiến độ từng bước + nhật ký DISM hiện ngay dưới thanh trạng thái, có nút Hủy. */
let CI = null, CIQ = {tw: "", twOn: false, bx: "", bxF: "all", bxCat: "", sw: "", swOn: false, swG: 0}, CIED = [], ciTimer = 0;
const ciFold = s => (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const CI_TW_IC = {netfx35: "🧩", netfx48: "🧩", tzauto: "🕒", nowu: "⛔", hyperv: "🖥️", nocortana: "🔇", nobing: "🔍", clocksec: "⏱️", gpedit: "📜",
  nohvci: "🛡️", tbtrans: "🪟", sharelan: "🖧", shareprint: "🖨️", oldmenu: "🖱️", showhidden: "🙈", desktopicons: "🖥️", nowidgets: "🧱", ctxtools: "📋",
  nouac: "🔓", notelemetry: "📡", showext: "📄", nofaststart: "⚡", longpath: "📏", numlock: "🔢", noedgefirst: "🌐", visualfx: "✨", nobitlocker: "🔐",
  noads: "🚫", hiperf: "🚀"};
const CI_SAFE = {safe: ["An toàn", "ok"], keep: ["Nên giữ", "keep"], opt: ["Tùy chọn", "opt"]};
const CI_CATS = {office: ["🗂️", "Văn phòng"], media: ["🖼️", "Ảnh/Video"], game: ["🎮", "Xbox/Game"], suggest: ["💡", "Gợi ý"], util: ["⚙️", "Tiện ích"], system: ["🧩", "Hệ thống"]};

async function cisoShow() {
  const w = $("cisowrap"); if (!w) return;
  if (!CI) {
    w.innerHTML = `<div class="hint" style="padding:20px">Đang nạp Custom ISO...</div>`;
    CI = await api("ciso_info");
    if (!CI) { w.innerHTML = `<div class="warnbox">Không nạp được Custom ISO.</div>`; return; }
    if (!G.length) { try { const r = await api("groups"); G = r.groups; } catch (e) { /* bỏ qua */ } }
  }
  cisoRender();
}

function ciSave() { clearTimeout(ciTimer); ciTimer = setTimeout(() => api("ciso_save", CI.state), 400); }
function ciApps() {            // phần mềm có nguồn tải trong tab Cài phần mềm WIN, theo nhóm
  return G.map(g => ({id: g.id, name: g.name, apps: (g.apps || []).filter(a => (a.src || "").trim() && !/^(ps|cmd|open|office):/i.test(a.src.trim()))}))
          .filter(g => g.apps.length);
}

function cisoRender() {
  const S = CI.state, C = CI.cat, w = $("cisowrap");
  const tz = C.tz.map(t => `<option value="${esc(t.id)}"${t.id === S.tz ? " selected" : ""}>${esc(t.name)}</option>`).join("");
  w.innerHTML = `
  <div class="ci-top">
    <div class="ci-f ci-iso"><label>💿 ISO gốc</label><div class="ci-row">
      <input id="ciIso" placeholder="Tệp ISO Windows 10/11" value="${esc(S.iso || "")}" spellcheck="false">
      <button class="btn blue" id="ciPick">📂 Chọn ISO</button><button class="btn ghostg" id="ciGet" title="Tự tải ISO Windows 11 mới nhất chính chủ Microsoft (gồm Home / Pro / Education) rồi chọn luôn">⬇ Tải ISO</button></div></div>
    <div class="ci-f"><label>🪟 Phiên bản</label><div class="ci-row"><select id="ciEd"></select><button class="btn sm" id="ciEdR" title="Đọc lại phiên bản trong ISO">↻</button><button class="btn sm" id="ciOem" title="Chọn đúng bản Windows (Home / Home Single Language / Pro...) theo key hãng gắn trong BIOS máy đang chạy tool - cài xong Windows tự kích hoạt">🔑</button></div></div>
    <div class="ci-f ci-sm"><label>🗜️ Kiểu nén</label><select id="ciOpt"><option value="1"${S.optimize ? " selected" : ""}>Tối ưu dung lượng</option><option value="0"${S.optimize ? "" : " selected"}>Nhanh (giữ nguyên)</option></select></div>
    <div class="ci-f"><label>🕒 Múi giờ</label><select id="ciTz">${tz}</select></div>
    <div class="ci-f ci-btn"><label>&nbsp;</label><button class="btn" id="ciSet">⚙ Thiết lập ISO</button></div>
  </div>
  <div class="ci-auto">
    <span class="ci-tg${S.drivers ? " on" : ""}" id="ciDrv" title="Bấm để bật / tắt. Khi build tool tự tải bản mới nhất trên trang Intel (dùng lại bản đã tải trong 14 ngày) và thêm vào ISO: cài Win thấy ổ SSD chạy RAID/VMD, có Wi-Fi ngay.">
      <i></i>🔧 Tự thêm driver <b>Intel RST</b> (Core đời 8 → Core Ultra 3) + <b>Wi-Fi Intel</b> mới nhất</span>
    <span class="ci-tg${S.wifi_auto ? " on" : ""}" id="ciWifi" title="Bấm để bật / tắt. Lấy tên + mật khẩu Wi-Fi máy này đang dùng, cài Win xong máy tự kết nối (để Win AIO tự cài phần mềm).">
      <i></i>📶 Tự kết nối Wi-Fi <b id="ciWifiN">đang dùng</b></span>
    <span class="ci-tg on fixed" title="Win AIO + danh sách phần mềm đã chọn được đưa vào C:\\WinAIO. Lần đăng nhập đầu tự mở và tự cài."><i></i>📦 Tự cài phần mềm đã chọn ở lần đăng nhập đầu</span>
    <span class="ci-tg${S.offline ? " on" : ""}" id="ciOff" title="Bấm để bật / tắt. Lúc build tải sẵn bộ cài các phần mềm đã chọn vào ISO (winget, GitHub, Google Drive, link tải...): cài Win xong không cần mạng vẫn cài được. App Microsoft Store và lệnh vẫn cài qua mạng. ISO nặng thêm đúng bằng dung lượng các bộ cài.">
      <i></i>📥 Tải sẵn bộ cài vào ISO <b>(không cần mạng)</b></span>
    <span class="sp"></span><span class="ci-hint">Quy trình: ⬇ Tải ISO → chọn mục → 💿 Tạo Windows ISO. Mọi thứ còn lại tool tự làm.</span>
  </div>
  <div class="ci-cols">
    <div class="ci-col" style="--ac:#2563eb"><div class="ci-h"><b>🪟 TUỲ CHỈNH WINDOWS</b><span class="ci-n" id="ciTwN"></span><span class="sp"></span>
        <button class="btn sm" id="ciTwDef">Mặc định</button><button class="btn sm" id="ciTwAll">Hết</button><button class="btn sm" id="ciTwNone">Bỏ</button></div>
      <div class="ci-s"><input id="ciTwQ" placeholder="🔍 Tìm tùy chỉnh..." value="${esc(CIQ.tw)}"><span class="ci-seg" id="ciTwSeg"><b data-v="0">Tất cả</b><b data-v="1">Đã bật</b></span></div>
      <div class="ci-list" id="ciTwL"></div></div>
    <div class="ci-col" style="--ac:#ea580c"><div class="ci-h"><b>🧹 GỠ BLOATWARE</b><span class="ci-n" id="ciBxN"></span><span class="sp"></span>
        <button class="btn sm" id="ciBxMenu">Chọn ▾</button></div>
      <div class="ci-s"><input id="ciBxQ" placeholder="🔍 Tìm bloatware..." value="${esc(CIQ.bx)}"><span class="ci-seg" id="ciBxSeg"><b data-v="all">Tất cả</b><b data-v="rm">Sẽ gỡ</b><b data-v="keep">Giữ</b></span></div>
      <div class="ci-chips" id="ciBxC"></div><div class="ci-note">Gạt tắt = gỡ app khỏi bộ cài khi build. Rê chuột vào nhãn để xem gói.</div>
      <div class="ci-list" id="ciBxL"></div></div>
    <div class="ci-col ci-wide" style="--ac:#16a34a"><div class="ci-h"><b>📦 TÍCH HỢP PHẦN MỀM</b><span class="ci-n" id="ciSwN"></span><span class="sp"></span>
        <button class="btn sm" id="ciSwNone">Bỏ</button></div>
      <div class="ci-s"><input id="ciSwQ" placeholder="🔍 Tìm phần mềm..." value="${esc(CIQ.sw)}"><span class="ci-seg" id="ciSwSeg"><b data-v="0">Tất cả</b><b data-v="1">Đã chọn</b></span></div>
      <div class="ci-chips" id="ciSwC"></div>
      <div class="ci-list ci-grid" id="ciSwL"></div></div>
  </div>
  <div class="ci-bar"><span class="led sm ok"><i></i></span><b id="ciStat">Sẵn sàng</b><span class="ci-pill" id="ciP1"></span><span class="ci-pill" id="ciP2"></span><span class="ci-pill" id="ciP3"></span>
    <span class="ci-msg" id="ciMsg"></span><span class="sp"></span>
    <button class="btn" id="ciLogB" hidden>📜 Nhật ký</button><button class="btn" id="ciStop" hidden>⏹ Hủy build</button>
    <button class="btn red shine" id="ciGo">💿 Tạo Windows ISO</button></div>
  <div class="ci-prog" id="ciProg" hidden><div class="ci-pt"><b id="ciPs"></b><span class="sp"></span><b id="ciPp"></b></div>
    <div class="ci-pb"><i id="ciPi"></i></div><div class="ci-log" id="ciLog"></div></div>`;
  ciEdFill(); ciTw(); ciBx(); ciSw(); ciBar(); ciWire(); ciRunShow(CI.run); ciPoll();
  if (S.wifi_auto) ciWifiName();
  if (S.iso && !CIED.length && window.pywebview) ciReadEd(true);
}

function ciEdFill() {
  const S = CI.state, el = $("ciEd");
  if (!CIED.length) { el.innerHTML = `<option value="${esc(S.edition || "")}">${esc(S.edition || "Chọn ISO để đọc phiên bản")}</option>`; return; }
  if (!CIED.some(e => e.name === S.edition)) {          // mặc định bản Pro như Win11 Builder
    const pro = CIED.find(e => /\bPro$/i.test(e.name)) || CIED[0]; S.edition = pro.name; ciSave();
  }
  el.innerHTML = CIED.map(e => `<option value="${esc(e.name)}"${e.name === S.edition ? " selected" : ""}>${e.index} · ${esc(e.name)}</option>`).join("");
  ciBar();
}
async function ciReadEd(quiet) {
  const iso = CI.state.iso; if (!iso) return quiet ? null : toast("Hãy chọn file ISO trước", "err");
  $("ciMsg").textContent = "Đang đọc phiên bản trong ISO...";
  const r = await runJob("ciso_editions", "Đọc phiên bản trong ISO", [iso]);
  $("ciMsg").textContent = "";
  if (r.ok) { CIED = r.result.editions; ciEdFill(); toast(`💿 ISO có ${CIED.length} phiên bản (${r.result.file})`); }
}

function ciTw() {
  const S = CI.state, on = new Set(S.tweaks), q = ciFold(CIQ.tw);
  const L = CI.cat.tweaks.filter(t => (!q || ciFold(t.text + " " + t.info).includes(q)) && (!CIQ.twOn || on.has(t.key)));
  $("ciTwL").innerHTML = L.map(t => `<div class="ci-it${on.has(t.key) ? " on" : ""}" data-k="${t.key}"><span class="ci-ic">${CI_TW_IC[t.key] || "•"}</span>
      <span class="ci-tx">${esc(t.text)}${t.w11 ? ` <i class="ci-tag w11">W11</i>` : ""}${t.def ? ` <i class="ci-tag def">Khuyên dùng</i>` : ""}</span>
      ${t.key === "ctxtools" ? `<button class="btn sm ci-ctx">Chọn (${S.ctx.length})</button>` : ""}
      <span class="ci-i" title="${esc(t.info || t.text)}">ⓘ</span><span class="ci-sw${on.has(t.key) ? " on" : ""}"></span></div>`).join("") ||
    `<div class="hint" style="padding:12px">Không có mục phù hợp</div>`;
  $("ciTwN").textContent = `${S.tweaks.length}/${CI.cat.tweaks.length}`;
  $("ciTwSeg").querySelectorAll("b").forEach(b => b.classList.toggle("on", (b.dataset.v === "1") === CIQ.twOn));
  ciBar();
}
function ciBx() {
  const S = CI.state, rm = new Set(S.appx), q = ciFold(CIQ.bx), A = CI.cat.appx;
  const cnt = c => A.filter(a => a.cat === c).length, rmc = c => A.filter(a => a.cat === c && rm.has(a.key)).length;
  $("ciBxC").innerHTML = `<b class="${CIQ.bxCat ? "" : "on"}" data-c="">☰ Tất cả ${rm.size}/${A.length}</b>` +
    Object.entries(CI_CATS).map(([k, v]) => `<b class="${CIQ.bxCat === k ? "on" : ""}" data-c="${k}">${v[0]} ${v[1]} ${rmc(k)}/${cnt(k)}</b>`).join("");
  const L = A.filter(a => (!CIQ.bxCat || a.cat === CIQ.bxCat) && (!q || ciFold(a.name + " " + a.pkg).includes(q)) &&
    (CIQ.bxF === "all" || (CIQ.bxF === "rm") === rm.has(a.key)));
  $("ciBxL").innerHTML = L.map(a => { const sf = CI_SAFE[a.safety] || ["", ""], keep = !rm.has(a.key);
    return `<div class="ci-it bx${keep ? "" : " rm"}" data-k="${a.key}"><span class="ci-ic">${(CI_CATS[a.cat] || ["📦"])[0]}</span>
      <span class="ci-tx"><b>${esc(a.name)}</b> <i class="ci-tag s-${sf[1]}">${sf[0]}</i><small>${esc(a.pkg)}</small></span>
      <span class="ci-st">${keep ? "Đang giữ" : "Sẽ gỡ"}</span><span class="ci-sw${keep ? " on" : ""}"></span></div>`; }).join("") ||
    `<div class="hint" style="padding:12px">Không có mục phù hợp</div>`;
  $("ciBxN").textContent = `${A.length}/${A.length} mục · Sẽ gỡ ${rm.size}`;
  $("ciBxSeg").querySelectorAll("b").forEach(b => b.classList.toggle("on", b.dataset.v === CIQ.bxF));
  ciBar();
}
function ciSw() {
  const S = CI.state, sel = new Set(S.apps.map(Number)), q = ciFold(CIQ.sw), GR = ciApps();
  const all = GR.flatMap(g => g.apps);
  S.apps = S.apps.filter(i => all.some(a => a.id === Number(i)));        // bỏ nút đã xóa
  const pre = (CI.presets || []).filter(p => (p.apps || []).length);
  $("ciSwC").innerHTML = pre.map(p => `<b class="pre" data-p="${p.id}" title="Chọn nhanh theo Hồ sơ cài đặt: ${(p.apps || []).length} phần mềm">⭐ ${esc(p.name)}</b>`).join("") +
    `<b class="${CIQ.swG ? "" : "on"}" data-g="0">☰ Mọi nhóm ${all.length}</b>` +
    GR.map(g => `<b class="${CIQ.swG === g.id ? "on" : ""}" data-g="${g.id}">${esc(g.name)} ${g.apps.filter(a => sel.has(a.id)).length ? `<i>${g.apps.filter(a => sel.has(a.id)).length}/</i>` : ""}${g.apps.length}</b>`).join("");
  const L = GR.filter(g => !CIQ.swG || g.id === CIQ.swG).flatMap(g => g.apps)
    .filter(a => (!q || ciFold(a.name + " " + (a.note || "")).includes(q)) && (!CIQ.swOn || sel.has(a.id)));
  $("ciSwL").innerHTML = L.map(a => `<label class="ci-app${sel.has(a.id) ? " on" : ""}" data-id="${a.id}" title="${esc((a.note || "") + "\n" + a.src)}">
      <span class="ci-ic">${esc(a.icon || "📦")}</span><span class="ci-tx">${esc(a.name)}</span><input type="checkbox"${sel.has(a.id) ? " checked" : ""}></label>`).join("") ||
    `<div class="hint" style="padding:12px">Không có phần mềm phù hợp</div>`;
  $("ciSwN").textContent = `Đã chọn ${S.apps.length}`;
  $("ciSwSeg").querySelectorAll("b").forEach(b => b.classList.toggle("on", (b.dataset.v === "1") === CIQ.swOn));
  ciBar();
}
function ciBar() {
  if (!$("ciP1")) return;
  const S = CI.state;
  $("ciP1").textContent = `${S.tweaks.length} tùy chỉnh`; $("ciP2").textContent = `${S.appx.length} app gỡ`; $("ciP3").textContent = `${S.apps.length} phần mềm`;
  $("ciStat").textContent = S.iso ? (S.edition ? S.edition : "Chưa chọn phiên bản") : "Chọn ISO để tiếp tục";
}

function ciWire() {
  if ($("ciOem")) $("ciOem").onclick = () => ciOemPick();
  const S = CI.state, C = CI.cat;
  const setIso = p => { if (p === S.iso && CIED.length) return; S.iso = p; $("ciIso").value = p; CIED = []; S.edition = ""; ciEdFill(); ciSave(); ciBar(); if (p) ciReadEd(); };
  $("ciPick").onclick = async () => { const p = await api("pick_file_abs"); if (p) setIso(p); else if (p === null && !window.pywebview) toast("Bản trình duyệt: hãy gõ đường dẫn ISO vào ô", "err"); };
  $("ciIso").onchange = () => setIso($("ciIso").value.trim().replace(/^"|"$/g, ""));
  $("ciGet").onclick = () => ciGetIso();
  $("ciDrv").onclick = () => { S.drivers = !S.drivers; $("ciDrv").classList.toggle("on", S.drivers); ciSave(); };
  $("ciOff").onclick = () => { S.offline = !S.offline; $("ciOff").classList.toggle("on", S.offline); ciSave(); };
  $("ciWifi").onclick = () => { S.wifi_auto = !S.wifi_auto; $("ciWifi").classList.toggle("on", S.wifi_auto); ciSave(); if (S.wifi_auto) ciWifiName(); };
  $("ciEd").onchange = () => { S.edition = $("ciEd").value; ciSave(); ciBar(); };
  $("ciEdR").onclick = () => ciReadEd();
  $("ciOpt").onchange = () => { S.optimize = $("ciOpt").value === "1"; ciSave(); };
  $("ciTz").onchange = () => { S.tz = $("ciTz").value; ciSave(); };
  $("ciSet").onclick = ciSettings;
  // tuỳ chỉnh
  $("ciTwQ").oninput = () => { CIQ.tw = $("ciTwQ").value; ciTw(); };
  $("ciTwSeg").onclick = e => { const b = e.target.closest("b"); if (b) { CIQ.twOn = b.dataset.v === "1"; ciTw(); } };
  $("ciTwDef").onclick = () => { S.tweaks = [...CI_DEF_TW]; ciSave(); ciTw(); };
  $("ciTwAll").onclick = () => { S.tweaks = C.tweaks.map(t => t.key); ciSave(); ciTw(); };
  $("ciTwNone").onclick = () => { S.tweaks = []; ciSave(); ciTw(); };
  $("ciTwL").onclick = e => {
    const it = e.target.closest(".ci-it"); if (!it) return;
    if (e.target.closest(".ci-ctx")) return ciCtx();
    if (e.target.closest(".ci-i")) return;
    const k = it.dataset.k, on = new Set(S.tweaks); on.has(k) ? on.delete(k) : on.add(k);
    S.tweaks = C.tweaks.map(t => t.key).filter(x => on.has(x)); ciSave(); ciTw();
  };
  // bloatware
  $("ciBxQ").oninput = () => { CIQ.bx = $("ciBxQ").value; ciBx(); };
  $("ciBxSeg").onclick = e => { const b = e.target.closest("b"); if (b) { CIQ.bxF = b.dataset.v; ciBx(); } };
  $("ciBxC").onclick = e => { const b = e.target.closest("b"); if (b) { CIQ.bxCat = b.dataset.c; ciBx(); } };
  $("ciBxL").onclick = e => {
    const it = e.target.closest(".ci-it"); if (!it) return;
    const k = it.dataset.k, rm = new Set(S.appx); rm.has(k) ? rm.delete(k) : rm.add(k);
    S.appx = C.appx.map(a => a.key).filter(x => rm.has(x)); ciSave(); ciBx();
  };
  $("ciBxMenu").onclick = () => dialog({title: "🧹 Chọn nhanh bloatware", width: 460, body: `<div class="ci-menu">
      <button class="btn" data-m="safe">✔ Gỡ các app <b>An toàn</b> (mặc định)</button>
      <button class="btn" data-m="noKeep">Gỡ tất cả trừ app <b>Nên giữ</b></button>
      <button class="btn" data-m="all">Gỡ tất cả ${C.appx.length} app</button>
      <button class="btn" data-m="none">Giữ tất cả (không gỡ gì)</button></div>`,
    buttons: [{text: "Đóng"}],
    onOpen: c => c.q(".ci-menu").onclick = e => { const b = e.target.closest("[data-m]"); if (!b) return; const m = b.dataset.m;
      S.appx = C.appx.filter(a => m === "all" || (m === "safe" && a.safety === "safe" && a.key !== "weather") || (m === "noKeep" && a.safety !== "keep")).map(a => a.key);
      ciSave(); ciBx(); c.close(); }});
  // phần mềm
  $("ciSwQ").oninput = () => { CIQ.sw = $("ciSwQ").value; ciSw(); };
  $("ciSwSeg").onclick = e => { const b = e.target.closest("b"); if (b) { CIQ.swOn = b.dataset.v === "1"; ciSw(); } };
  $("ciSwC").onclick = e => {
    const b = e.target.closest("b"); if (!b) return;
    if (b.dataset.p) {                                  // hồ sơ cài đặt: chọn đúng các phần mềm trong hồ sơ
      const p = CI.presets.find(x => String(x.id) === b.dataset.p), by = {};
      ciApps().flatMap(g => g.apps).forEach(a => { const k = ciFold(a.name).trim(); if (!(k in by)) by[k] = a.id; });
      S.apps = [...new Set((p.apps || []).map(n => typeof n === "number" ? n : by[ciFold(String(n)).trim()]).filter(i => i != null))];
      CIQ.swOn = true; CIQ.swG = 0; ciSave(); ciSw();
      return toast(`⭐ Đã chọn ${S.apps.length} phần mềm theo hồ sơ "${p.name}"`);
    }
    CIQ.swG = Number(b.dataset.g); ciSw(); };
  $("ciSwNone").onclick = () => { S.apps = []; ciSave(); ciSw(); };
  $("ciSwL").onclick = e => {
    const it = e.target.closest(".ci-app"); if (!it) return; e.preventDefault();
    const id = Number(it.dataset.id), sel = new Set(S.apps.map(Number)); sel.has(id) ? sel.delete(id) : sel.add(id);
    S.apps = [...sel]; ciSave(); ciSw();
  };
  $("ciStop").onclick = async () => { if (await confirmBox("⏹ Hủy build", "Hủy build ISO đang chạy? Tool sẽ gỡ mount và dọn thư mục tạm.", "⏹ Hủy build", true)) { await api("ciso_cancel"); toast("Đang hủy build..."); } };
  $("ciLogB").onclick = () => { CIQ.log = !CIQ.log; ciRunShow(CI.run); };
  $("ciGo").onclick = ciGo;
}
const CI_DEF_TW = ["nobitlocker", "noads", "showext", "nofaststart", "oldmenu", "numlock", "noedgefirst"];

function ciCtx() {
  const S = CI.state, sel = new Set(S.ctx);
  dialog({title: "📋 Tiện ích chuột phải", width: 520, body: `<div class="ci-ctxl">${CI.cat.ctx.map(c =>
      `<label class="ci-chk"><input type="checkbox" value="${c.key}"${sel.has(c.key) ? " checked" : ""}> ${esc(c.text)}</label>`).join("")}</div>`,
    buttons: [{text: "Huỷ"}, {text: "✓ Lưu", cls: "red", def: true, click: c => {
      S.ctx = [...c.el.querySelectorAll(".ci-ctxl input:checked")].map(x => x.value);
      if (S.ctx.length && !S.tweaks.includes("ctxtools")) S.tweaks.push("ctxtools");
      ciSave(); ciTw(); }}]});
}

function ciSettings() {
  const S = CI.state;
  dialog({title: "⚙ Thiết lập ISO (autounattend)", width: 620, body: `<div class="ci-form">
      <label>Tên máy <small>(trống = ngẫu nhiên; chữ không dấu, số, "-", tối đa 15 ký tự)</small><input id="csPc" maxlength="15" value="${esc(S.pcname || "")}"></label>
      <label>Tài khoản Admin tạo sẵn <small>(trống = nhập khi cài)</small><input id="csUser" maxlength="20" value="${esc(S.user || "")}"></label>
      <label>Mật khẩu <small>(trống = không mật khẩu)</small><input id="csPass" type="text" value="${esc(S.pass || "")}"></label>
      <label class="ci-chk"><input type="checkbox" id="csTpm"${S.tpm ? " checked" : ""}> Bỏ qua kiểm tra TPM / Secure Boot / RAM (cài được máy cũ)</label>
      <label class="ci-chk"><input type="checkbox" id="csMsa"${S.msa ? " checked" : ""}> Bỏ qua tài khoản Microsoft, không bắt có mạng khi cài</label>
      <label class="ci-chk"><input type="checkbox" id="csClean"${S.cleanup ? " checked" : ""}> Build xong xóa thư mục tạm W11B_Temp (bỏ chọn để giữ lại, ghi USB bằng Rufus)</label>
      <label class="ci-chk"><input type="checkbox" id="csOpen"${S.open_done !== false ? " checked" : ""}> Build xong tự mở thư mục chứa ISO</label>
      <label>Ngôn ngữ ISO khi bấm ⬇ Tải ISO <small>(Microsoft không có bản tiếng Việt; muốn giao diện tiếng Việt thì chọn gói tiếng Việt ở mục Nâng cao bên dưới)</small>
        <select id="csLang">${(CI.langs || ["English"]).map(l => `<option${l === (S.lang || "English") ? " selected" : ""}>${esc(l)}</option>`).join("")}</select></label>
      <label>Thư mục lưu ISO xuất <small>(trống = ${esc(CI.out_default)}; cần ổ NTFS trống ~3 lần dung lượng ISO)</small>
        <div class="ci-row"><input id="csOut" value="${esc(S.out_dir || "")}" placeholder="${esc(CI.out_default)}"><button class="btn sm" id="csOutP">📂</button></div></label>
      <div class="ci-adv"><b>🏗️ Nâng cao (Win11 Builder trong tool)</b> <small>để trống = không dùng · tool tự nhớ cho các lần build sau</small>
        ${[["x_other", "🔌 Driver khác", "thư mục hoặc .zip có file .inf (LAN, card đồ họa...)", "both"],
           ["x_updates", "🩹 Bản cập nhật Windows (KB)", "file .msu / .cab hoặc thư mục chứa chúng · mất thêm 10–30 phút", "both"],
           ["x_fonts", "🔤 Font chữ", "thư mục, .zip hoặc .ttf / .otf / .ttc", "both"],
           ["x_lang", "🇻🇳 Gói tiếng Việt", "thư mục có Language Pack vi-vn (.cab / .esd) + LanguageFeatures (từ ISO Languages and Optional Features)", "folder"],
           ["x_script", "📜 Script lần đăng nhập đầu", ".cmd / .bat / .ps1 / .exe chạy sau khi vào Desktop", "file"]].map(([k, t, h, kind]) =>
          `<label>${t} <small>(${h})</small><div class="ci-row"><input id="cs_${k}" value="${esc(S[k] || "")}" spellcheck="false">` +
          (kind !== "folder" ? `<button class="btn sm" data-pf="${k}" title="Chọn file">📄</button>` : "") +
          (kind !== "file" ? `<button class="btn sm" data-pd="${k}" title="Chọn thư mục">📂</button>` : "") + `</div></label>`).join("")}
        <label class="ci-chk"><input type="checkbox" id="csLangDef"${S.x_lang_def !== false ? " checked" : ""}> Đặt tiếng Việt làm ngôn ngữ mặc định (khi có gói tiếng Việt)</label></div></div>`,
    buttons: [{text: "Huỷ"}, {text: "✓ Lưu", cls: "red", def: true, click: c => {
      const pc = c.q("#csPc").value.trim();
      if (pc && (!/^[A-Za-z0-9-]{1,15}$/.test(pc) || /^\d+$/.test(pc))) { toast("Tên máy chỉ gồm chữ không dấu, số, dấu '-', tối đa 15 ký tự, không toàn số", "err"); return false; }
      Object.assign(S, {pcname: pc, user: c.q("#csUser").value.trim(), pass: c.q("#csPass").value, tpm: c.q("#csTpm").checked, msa: c.q("#csMsa").checked,
        cleanup: c.q("#csClean").checked, out_dir: c.q("#csOut").value.trim(), open_done: c.q("#csOpen").checked, lang: c.q("#csLang").value,
        x_lang_def: c.q("#csLangDef").checked});
      ["x_other", "x_updates", "x_fonts", "x_lang", "x_script"].forEach(k => { S[k] = c.q("#cs_" + k).value.trim().replace(/^"|"$/g, ""); });
      ciSave(); toast("✓ Đã lưu thiết lập ISO"); }}],
    onOpen: c => { c.q("#csOutP").onclick = async () => { const p = await api("pick_folder_abs"); if (p) c.q("#csOut").value = p; };
      c.el.querySelectorAll("[data-pf],[data-pd]").forEach(b => b.onclick = async () => {
        const p = await api(b.dataset.pf ? "pick_file_abs" : "pick_folder_abs"); if (p) c.q("#cs_" + (b.dataset.pf || b.dataset.pd)).value = p; }); }});
}

async function ciGo() {
  const S = CI.state;
  if (!S.iso && !(await ciGetIso(true))) return;
  if (!S.edition && CI.state.iso) await ciReadEd(true);
  if (!S.edition) return toast("Hãy chọn phiên bản Windows (bấm ↻ để đọc ISO)", "err");
  const names = ciApps().flatMap(g => g.apps).filter(a => S.apps.map(Number).includes(a.id)).map(a => a.name);
  const ok = await confirmBox("💿 Tạo Windows ISO", `Phiên bản: ${S.edition}\n${S.tweaks.length} tùy chỉnh · gỡ ${S.appx.length} app · ` +
    `${names.length} phần mềm${names.length ? (S.offline ? " (tải sẵn bộ cài vào ISO, cài Win xong không cần mạng)" : " (Win AIO tự cài ở lần đăng nhập đầu, cần mạng)") : ""}.\n` +
    (S.drivers ? "Tự thêm driver Intel RST + Wi-Fi bản mới nhất.\n" : "") + (S.wifi_auto ? `Tự kết nối Wi-Fi ${$("ciWifiN") ? $("ciWifiN").textContent : ""}.\n` : "") + "\n" +
    "Build chạy ngay trong Win AIO (không mở tool riêng), mất khoảng 15–40 phút. Theo dõi từng bước + nhật ký ngay dưới tab này.", "💿 Tạo ISO", false);
  if (!ok) return;
  clearTimeout(ciTimer); await api("ciso_save", S);
  $("ciMsg").textContent = "Đang chuẩn bị...";
  const r = await runJob("ciso_build", "Custom ISO", [S]);
  if (r.ok) { toast("💿 " + r.result.text); const R = await api("ciso_status"); CI.run = R; CI.wasRun = 1; CI.seen = 0; ciRunShow(R); } else $("ciMsg").textContent = "";
}

async function ciGetIso(thenBuild) {
  const S = CI.state, lang = S.lang || "English";
  const ok = await confirmBox("⬇ Tải ISO Windows 11", `Tải ISO Windows 11 bản mới nhất chính chủ Microsoft (gồm Home / Pro / Education), ngôn ngữ ${lang}, khoảng 7 GB, vào Data\\ISO.\n` +
    "Tải dở thì lần sau bấm lại sẽ tải tiếp. Đổi ngôn ngữ trong ⚙ Thiết lập ISO." + (thenBuild ? "\n\nTải xong tool tự đọc ISO, chọn bản Pro rồi build luôn." : ""), "⬇ Tải ISO", false);
  if (!ok) return false;
  const r = await runJob("ciso_get_iso", "Tải ISO Windows 11 mới nhất", [lang]);
  if (!r.ok) return false;
  S.iso = r.result.path; S.edition = ""; CIED = []; $("ciIso").value = S.iso; ciEdFill(); ciBar();
  toast("✔ " + r.result.text);
  await ciReadEd(true);
  return true;
}
async function ciWifiName() {
  try { const w = await api("ciso_wifi"); if ($("ciWifiN")) $("ciWifiN").textContent = w && w.ssid ? `"${w.ssid}"` : "(máy này chưa nối Wi-Fi)"; } catch (e) { /* bỏ qua */ }
}
function ciRunShow(R) {
  const el = $("ciMsg"); if (!el || !R) return;
  const run = R.phase === "build", mins = Math.max(0, Math.floor((Date.now() / 1000 - R.t0) / 60));
  el.textContent = run ? `⏳ ${R.text} · ${mins} phút` : R.text; el.className = "ci-msg " + (R.phase || "");
  $("ciGo").disabled = run; $("ciStop").hidden = !run; $("ciLogB").hidden = !(R.log || []).length;
  const pg = $("ciProg"); if (!pg) return;
  const show = run || CIQ.log; pg.hidden = !show || !(R.log || []).length && !run;
  if (pg.hidden) return;
  const pct = run ? (R.pct || 0) : (R.ok ? 100 : (R.pct || 0));
  $("ciPs").textContent = run ? (R.step || "Chuẩn bị...") : R.text; $("ciPp").textContent = `${Math.round(pct)}%`;
  $("ciPi").style.width = pct + "%"; pg.className = "ci-prog " + (R.phase || "");
  const lg = $("ciLog"), atEnd = lg.scrollTop + lg.clientHeight >= lg.scrollHeight - 30;
  lg.innerHTML = (R.log || []).slice(-250).map(x => `<div class="${x.k || ""}"><i>${x.t}</i>${esc(x.s)}</div>`).join("");
  if (atEnd) lg.scrollTop = lg.scrollHeight;
}
let ciPollT = 0;
function ciPoll() {
  clearInterval(ciPollT);
  ciPollT = setInterval(async () => {
    if (!$("cisowrap") || !document.getElementById("pg-ciso").classList.contains("on")) return;
    const R = await api("ciso_status"); CI.run = R; ciRunShow(R);
    if (R && R.phase !== "build" && !CI.seen && CI.wasRun) { CI.seen = 1; CI.wasRun = 0; toast(R.text, R.ok ? "" : "err"); }
    if (R && R.phase === "build") { CI.wasRun = 1; CI.seen = 0; }
  }, 1500);
}
