/* Win AIO by Duy Anh - v7.18: pin + SMART, driver thiếu, lịch sử máy (HWID), báo cáo bàn giao, tải sẵn bộ cài, key BIOS cho Custom ISO */

/* ---------------------------------------------------------------- Thông tin máy: pin, SMART, driver */
function drvChip(si) {
  if (!si.slow) return `<span class="chip dchip"><i>🧩</i><span class="spin sm"></span> Đang quét driver...</span>`;
  const n = (si.drivers || []).length;
  return n ? `<span class="chip dchip bad cp2" id="drvChip" title="Bấm để xem thiết bị thiếu / lỗi driver và tìm driver"><i>🧩</i>Thiếu <b>${n}</b> driver ▸</span>`
           : `<span class="chip dchip ok" title="Trình quản lý thiết bị không còn thiết bị nào bị lỗi / thiếu driver"><i>🧩</i>Đủ driver ✓</span>`;
}
function smartRow(sm) {
  if (!sm) return "";
  const c = [];
  if (sm.temp) c.push(`<span class="${sm.temp >= 60 ? "sbad" : ""}" title="Nhiệt độ ổ">🌡 ${sm.temp}°C</span>`);
  if (sm.wear !== null && sm.wear !== undefined) c.push(`<span class="${sm.wear >= 80 ? "sbad" : sm.wear >= 50 ? "swarn" : ""}" title="SSD đã dùng hết bao nhiêu % tuổi thọ (Wear)">Hao mòn ${sm.wear}%</span>`);
  if (sm.hours) c.push(`<span title="Tổng số giờ ổ đã chạy (Power On Hours)">⏱ ${sm.hours.toLocaleString("vi-VN")} giờ</span>`);
  if (sm.rerr) c.push(`<span class="sbad" title="Tổng lỗi đọc">⚠ ${sm.rerr} lỗi đọc</span>`);
  if (sm.werr) c.push(`<span class="sbad" title="Tổng lỗi ghi">⚠ ${sm.werr} lỗi ghi</span>`);
  return c.length ? `<div class="smart">${c.join("")}</div>` : "";
}
function batCard(b) {
  const h = b.health, col = h === undefined || h === null ? "b-blue" : h >= 80 ? "b-green" : h >= 60 ? "b-orange" : "b-red";
  const wh = x => x ? (x / 1000).toFixed(1) + " Wh" : "";
  return scard("🔋", "#16a34a", "PIN", `<div class="big">${h !== undefined && h !== null ? `Còn ${h}% <em>· dung lượng gốc</em>` : "Đọc được pin"}</div>` +
    (h !== undefined && h !== null ? `<div class="lbar"><span>Sức khỏe</span><div class="bar"><div class="${col}" style="width:${h}%"></div></div><b>${h}%</b></div>` : "") +
    kv([["Dung lượng", b.full && b.design ? `${wh(b.full)} / thiết kế ${wh(b.design)}` : ""], ["Số lần sạc", b.cycles ? b.cycles + " lần" : ""],
        ["Pin hiện tại", b.charge !== null && b.charge !== undefined ? b.charge + "%" : ""], ["Pin", [b.maker, b.name].filter(Boolean).join(" · ")],
        ["Đánh giá", h === undefined || h === null ? "" : goodBad(h >= 80 ? "Pin còn tốt" : h >= 60 ? "Pin hơi chai" : "Pin chai nhiều - nên thay", h >= 80 ? true : h >= 60 ? null : false), true]]));
}
const CMERR = {1: "Chưa cấu hình đúng", 3: "Driver hỏng", 10: "Không khởi động được", 12: "Thiếu tài nguyên", 18: "Cần cài lại driver", 19: "Lỗi registry",
  24: "Không thấy thiết bị", 28: "Chưa cài driver", 31: "Driver không chạy", 37: "Driver lỗi", 39: "Driver hỏng / thiếu", 43: "Thiết bị báo lỗi", 45: "Đang rút ra", 52: "Driver chưa ký"};
function drvQuery(id) {                       // PCI\VEN_8086&DEV_A0E8&SUBSYS... -> VEN_8086&DEV_A0E8 ; ACPI\INT33A1 -> INT33A1
  const m = /(VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4})/i.exec(id) || /(VID_[0-9A-F]{4}&PID_[0-9A-F]{4})/i.exec(id) || /(HID_[0-9A-F]{4}&PID_[0-9A-F]{4})/i.exec(id);
  return m ? m[1] : (id || "").split("\\").pop().split("&")[0];
}
function driversBox(list) {
  const rows = list.map((x, i) => `<tr><td><b>${esc(x.name || "Thiết bị không rõ")}</b><small>${esc(CMERR[x.code] || "Mã lỗi " + x.code)}</small></td>
    <td class="mono">${esc(x.id)}</td><td class="nw"><button class="btn sm" data-f="${i}" title="Tìm driver theo mã phần cứng trên Microsoft Update Catalog">🔎 Tìm driver</button>
    <button class="btn sm" data-c="${i}" title="Copy mã phần cứng">⧉</button></td></tr>`).join("");
  dialog({title: `🧩 Thiết bị thiếu / lỗi driver (${list.length})`, width: 860,
    body: `<div class="hint" style="margin:0 0 8px">Tool đọc từ Trình quản lý thiết bị (thiết bị có dấu chấm than vàng). "🔎 Tìm driver" mở Microsoft Update Catalog theo mã phần cứng.
      Hoặc vào tab Driver để Windows Update tự tìm.</div><div class="drvt"><table>${rows}</table></div>`,
    left: `<button class="btn" id="dvDm">⚙ Mở Device Manager</button>`,
    buttons: [{text: "Đóng", cls: "red", def: true}],
    onOpen: c => {
      c.el.querySelectorAll("[data-f]").forEach(b => b.onclick = () => api("open_url", "https://www.catalog.update.microsoft.com/Search.aspx?q=" + encodeURIComponent(drvQuery(list[+b.dataset.f].id))));
      c.el.querySelectorAll("[data-c]").forEach(b => b.onclick = () => { copyLocal(list[+b.dataset.c].id); toast("Đã copy: " + list[+b.dataset.c].id); });
      c.q("#dvDm").onclick = () => api("open_url", "devmgmt.msc");
    }});
}

/* ---------------------------------------------------------------- Lịch sử máy theo HWID */
async function machineChip() {
  const el = $("mHist"); if (!el) return;
  try {
    const m = await api("machine_info");
    if (!m || !m.hwid || !$("mHist")) return;
    $("mHistN").textContent = m.visits > 1 ? `Đã làm ${m.visits} lần` : "Máy mới tới lần đầu";
    el.hidden = false; el.classList.toggle("again", m.visits > 1);
    el.title = `Lịch sử máy này (theo Hardware ID): lần đầu ${m.first || ""} · gần nhất ${m.last || ""}` + (m.note ? `\nGhi chú: ${m.note}` : "") + "\nBấm để xem";
  } catch (e) { /* chưa có HWID */ }
}
const MLK = {visit: ["🔌", "Mang tới"], install: ["📦", "Đã cài"], report: ["🧾", "Báo cáo"], note: ["📝", "Ghi chú"]};
async function machineBox() {
  const m = await api("machine_info");
  if (!m || !m.hwid) return toast("Chưa đọc được Hardware ID của máy", "err");
  const days = {};
  (m.log || []).forEach(([ts, k, t]) => { const d = String(ts).slice(0, 10); (days[d] = days[d] || []).push([String(ts).slice(11, 16), k, t]); });
  const html = Object.entries(days).map(([d, items]) => `<div class="mhd"><b>📅 ${esc(d)}</b><span>${items.filter(x => x[1] === "install").length} phần mềm</span></div>` +
    items.map(([t, k, x]) => `<div class="mhl ${k}"><span>${esc(t)}</span><i>${(MLK[k] || ["•"])[0]}</i>${esc(x)}</div>`).join("")).join("") || '<div class="hint">Chưa có gì.</div>';
  const r = await dialog({title: `🗂 Lịch sử máy ${m.name || ""} ${m.model ? "· " + m.model : ""}`, width: 720,
    body: `<div class="mhs"><span>🔑 <b>${esc(m.hwid)}</b></span><span>Lần đầu: <b>${esc(m.first || "")}</b></span><span>Đã mang tới: <b>${m.visits || 1} lần</b></span></div>
      <label class="mnote">📝 Ghi chú về máy (khách, tình trạng, bảo hành...)<textarea id="mNote" rows="3" placeholder="vd: Anh Nam 09xx - thay SSD 512GB, bảo hành 12 tháng">${esc(m.note || "")}</textarea></label>
      <div class="mhlist">${html}</div>`,
    buttons: [{text: "Đóng", value: null}, {text: "💾 Lưu ghi chú", cls: "red", def: false, click: c => c.q("#mNote").value}]});
  if (r !== null && r !== undefined) { await api("machine_note", r); toast("Đã lưu ghi chú cho máy này"); machineChip(); }
}

/* ---------------------------------------------------------------- Báo cáo bàn giao */
async function reportBox() {
  const si = ST.sysinfo;
  if (!si || !si.pc) return toast("Đợi đọc xong thông tin máy", "err");
  let m = {}; try { m = await api("machine_info"); } catch (e) { /* */ }
  const note = await dialog({title: "🧾 Báo cáo bàn giao máy", width: 560,
    body: `<div class="msg">Tạo biên bản (PDF) gồm: thông tin máy, bản quyền, pin, ổ cứng + SMART, driver, phần mềm đã cài hôm nay, chỗ ký của khách và kỹ thuật.${si.slow ? "" : "\n⏳ Pin / SMART / driver đang được quét - đợi vài giây sẽ đầy đủ hơn."}</div>
      <label class="mnote">Ghi chú in trên báo cáo<textarea id="rpNote" rows="4" placeholder="vd: Cài lại Win 11 Pro, thay keo tản nhiệt, vệ sinh máy. Bảo hành phần mềm 1 tháng.">${esc(m.note || "")}</textarea></label>`,
    buttons: [{text: "Hủy", value: null}, {text: "🧾 Tạo báo cáo", cls: "red", def: true, click: c => c.q("#rpNote").value}]});
  if (note === null || note === undefined) return;
  try {
    const r = await api("report_make", note, true);
    toast(`🧾 Đã tạo báo cáo${r.pdf ? " PDF" : ""} (${r.n} phần mềm) → ${r.path}`);
    if (r.html) { const w = window.open("", "_blank"); if (w) { w.document.write(r.html); w.document.close(); } }
  } catch (e) { alertBox("Chưa tạo được báo cáo", String(e.message || e)); }
}

/* ---------------------------------------------------------------- Tải sẵn bộ cài (cài khi không có mạng) */
async function loadCached() { try { CACHED = new Set(await api("dl_cached")); if (typeof renderGroups === "function" && G.length) renderGroups(); } catch (e) { /* */ } }
async function predownload() {
  const ids = [...picked];
  if (!ids.length) return toast("Tích chọn (ô vuông trước tên) các phần mềm muốn tải sẵn trước", "err");
  if (!(await confirmBox("📦 Tải sẵn bộ cài", `Tải sẵn bộ cài ${ids.length} phần mềm đã chọn vào thư mục tải (Data\\Downloads)?\n\n` +
      "Sau đó máy không có mạng (hoặc link Google Drive hết lượt) tool vẫn cài được bằng bộ cài này. Nút đã tải sẵn có nhãn 📦.\n" +
      "Nút winget tải qua \"winget download\"; app Microsoft Store và nút lệnh vẫn phải cài qua mạng.", "⬇ Tải sẵn", false))) return;
  const r = await runJob("apps_predownload", "Tải sẵn bộ cài", [ids]);
  if (r.ok) { CACHED = new Set(r.result.ids || []); renderGroups(); doneBox("📦 Tải sẵn bộ cài", r.result); }
}
document.addEventListener("DOMContentLoaded", () => {
  const go = document.getElementById("bGo"); if (!go) return;
  const b = document.createElement("button"); b.className = "btn"; b.id = "bPreDl"; b.innerHTML = "📦 Tải sẵn bộ cài";
  b.title = "Tải trước bộ cài các phần mềm đã tích chọn - cài được cả khi máy không có mạng (nút có nhãn 📦)";
  b.onclick = predownload; go.parentElement.insertBefore(b, go);
  const t = setInterval(() => { if (window.__started) { clearInterval(t); setTimeout(loadCached, 1500); } }, 500);
});

/* ---------------------------------------------------------------- Custom ISO: chọn bản theo key BIOS */
async function ciOemPick() {
  const sel = $("ciEd"); if (!sel) return;
  toast("🔑 Đang đọc key Windows trong BIOS máy này...");
  let o = {}; try { o = await api("ciso_oem"); } catch (e) { /* */ }
  if (!o || !o.edition) return alertBox("Không có key BIOS", "Máy này không có key Windows gắn trong BIOS (máy ráp, máy đời cũ hoặc hãng không gắn key).\nHãy chọn phiên bản bằng tay.");
  if (typeof CIED !== "undefined" && !CIED.length) return alertBox("🔑 Key BIOS máy này", `Máy này có key Windows ${o.edition} gắn trong BIOS (${o.key || ""}).\nChọn ISO trước rồi bấm 🔑 để tool chọn đúng bản Windows ${o.edition}.`);
  const want = o.edition.toLowerCase(), opts = [...sel.options];
  const rank = x => { const n = x.text.replace(/^\d+\s*·\s*/, "").replace(/^Windows\s+\d+\s*/i, "").trim().toLowerCase(); return n === want ? 2 : n.startsWith(want + " ") ? 0 : n.includes(want) ? 1 : -1; };
  const hit = opts.filter(x => rank(x) === 2)[0] || opts.filter(x => rank(x) === 1)[0];
  if (!hit) return alertBox("ISO không có bản này", `Key BIOS là Windows ${o.edition} nhưng ISO đang chọn không có bản đó.\nPhiên bản trong ISO: ${opts.map(x => x.text).join(", ") || "(chưa đọc ISO)"}`);
  sel.value = hit.value; sel.dispatchEvent(new Event("change"));
  toast(`🔑 Key BIOS: Windows ${o.edition} → đã chọn "${hit.text}" (cài xong tự kích hoạt khi có mạng)`);
}
