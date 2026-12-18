/* Win AIO by Duy Anh - v7.0 (tab Nguồn & Ổ USB)
   🔓 Chiếm quyền · Xóa file cứng đầu: kéo file / thư mục vào là biết ngay app nào đang giữ, đóng app, chiếm quyền, xóa hẳn.
   🧠 Máy chạy nổi model AI nào?: llmfit dò CPU / RAM / GPU / VRAM, chấm điểm từng model trước khi tải. */
let TK = {items: [], sel: new Set(), who: "admins", rec: true, lk: [], busy: false}, PWT = "pw", LLM = null, LLMQ = {uc: "", q: "", fit: "all"};
const tkHuman = b => { const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return (i ? b.toFixed(1) : b) + " " + u[i]; };

function pwTab(t) {
  PWT = t;
  document.querySelectorAll("#pwtabs > div").forEach(d => d.classList.toggle("on", d.dataset.t === t));
  if (t === "ai") { MT = "ai"; return showPage("manage"); }          // v7.2: đã chuyển sang Thiết lập Windows
  $("pwp-pw").hidden = t !== "pw"; $("pwp-own").hidden = t !== "own"; $("pwp-cur").hidden = t !== "cur";
  if (t === "own") tkShow();
  if (t === "cur") curShow();
}
document.addEventListener("DOMContentLoaded", () => {
  const tb = $("pwtabs"); if (tb) tb.onclick = e => { const d = e.target.closest("[data-t]"); if (d) pwTab(d.dataset.t); };
  // kéo thả: bản app (pywebview) gửi đường dẫn đầy đủ qua window.__dropPaths
  window.__dropPaths = paths => {
    if (!paths || !paths.length) return;
    if (document.querySelector(".page.on") && document.querySelector(".page.on").id !== "pg-power") showPage("power");
    if (PWT !== "own") pwTab("own");
    tkAdd(paths);
  };
  document.addEventListener("dragover", e => { if (PWT === "own" && $("pwp-own") && !$("pwp-own").hidden) { e.preventDefault(); $("tkDrop") && $("tkDrop").classList.add("hot"); } });
  document.addEventListener("dragleave", e => { if (!e.relatedTarget && $("tkDrop")) $("tkDrop").classList.remove("hot"); });
  document.addEventListener("drop", e => {
    if (!$("pwp-own") || $("pwp-own").hidden) return;
    e.preventDefault(); $("tkDrop") && $("tkDrop").classList.remove("hot");
    if (!window.pywebview) toast("Bản trình duyệt không lấy được đường dẫn file. Mở bằng app Win AIO để kéo thả.", "err");
  });
});

/* ============================== CHIẾM QUYỀN ============================== */
function tkShow() {
  const w = $("pwp-own"); if (w.dataset.ok) return tkRender();
  w.dataset.ok = 1;
  w.innerHTML = `
  <div class="tk-head"><b>CHIẾM QUYỀN FILE / THƯ MỤC</b><span>(TAKE OWNERSHIP) · biết ngay app nào đang giữ file · xóa file "đang được mở, không xóa được"</span>
    <span class="sp"></span><label class="tk-ctx"><input type="checkbox" id="tkCtx"> Thêm vào menu chuột phải</label></div>
  <div class="tk-grid">
    <div class="tk-left">
      <div class="tk-list" id="tkDrop"><div id="tkList"></div></div>
      <div class="tk-lk" id="tkLk"></div>
      <div class="tk-bar"><button class="btn" id="tkAddF">📄 Thêm file</button><button class="btn" id="tkAddD">📁 Thêm thư mục</button>
        <button class="btn" id="tkRm">— Bỏ mục chọn</button><button class="btn" id="tkClr">✕ Xóa hết</button>
        <span class="sp"></span><button class="btn" id="tkScan" title="Kiểm tra lại app nào đang giữ file">🔍 Kiểm tra lại</button></div>
    </div>
    <div class="tk-right">
      <div class="tk-t">Chủ sở hữu + Full Control cho</div>
      <div class="tk-who"><b data-w="admins" class="on">Administrators</b><b data-w="me">Tài khoản này</b></div>
      <label class="tk-rec on" id="tkRec"><input type="checkbox" checked> Gồm mọi thư mục / file con</label>
      <button class="tk-act own" id="tkTake"><span class="ic">🔑</span><span><b>CHIẾM QUYỀN</b><small>Đổi chủ sở hữu + cấp Full Control</small></span></button>
      <button class="tk-act del" id="tkDel"><span class="ic">🗑️</span><span><b>Xóa hẳn</b><small>Tự đóng chương trình đang giữ file</small></span></button>
      <button class="tk-act rst" id="tkReset"><span class="ic">↺</span><span><b>Khôi phục quyền</b><small>Thừa kế lại quyền mặc định</small></span></button>
      <div class="tk-note">Windows, gốc ổ C:, Program Files, ProgramData, Users được bảo vệ.</div>
    </div>
  </div>
  <div class="tk-logh">NHẬT KÝ</div><div class="tk-log" id="tkLog"></div>`;
  $("tkAddF").onclick = async () => tkAdd(await api("tk_pick", "file"));
  $("tkAddD").onclick = async () => tkAdd(await api("tk_pick", "folder"));
  $("tkRm").onclick = () => { TK.items = TK.items.filter(i => !TK.sel.has(i.path)); TK.sel.clear(); tkRender(); tkScan(); };
  $("tkClr").onclick = () => { TK.items = []; TK.sel.clear(); TK.lk = []; tkRender(); };
  $("tkScan").onclick = () => tkScan(true);
  w.querySelector(".tk-who").onclick = e => { const b = e.target.closest("[data-w]"); if (!b) return; TK.who = b.dataset.w;
    w.querySelectorAll(".tk-who b").forEach(x => x.classList.toggle("on", x === b)); };
  $("tkRec").onchange = e => { TK.rec = e.target.checked; $("tkRec").classList.toggle("on", TK.rec); };
  $("tkTake").onclick = () => tkRun("tk_take", "Chiếm quyền", [TK.who, TK.rec]);
  $("tkReset").onclick = () => tkRun("tk_reset", "Khôi phục quyền", [TK.rec]);
  $("tkDel").onclick = async () => {
    const it = tkTargets(); if (!it.length) return toast("Kéo file / thư mục vào danh sách trước", "err");
    const ok = await confirmBox("🗑️ Xóa hẳn", `Xóa vĩnh viễn ${it.length} mục (không vào Thùng rác):\n` + it.slice(0, 6).map(i => "• " + i.path).join("\n") +
      (it.length > 6 ? `\n… và ${it.length - 6} mục khác` : "") + (TK.lk.length ? `\n\nSẽ đóng: ${TK.lk.map(l => l.name).join(", ")}` : ""), "🗑️ Xóa hẳn", true);
    if (ok) tkRun("tk_delete", "Xóa hẳn", [TK.who]);
  };
  $("tkList").onclick = e => { const r = e.target.closest(".tk-it"); if (!r) return; const p = r.dataset.p;
    TK.sel.has(p) ? TK.sel.delete(p) : TK.sel.add(p); tkRender(); };
  $("tkLk").onclick = async e => {
    const b = e.target.closest("[data-k]"); if (!b) return;
    const pids = b.dataset.k === "all" ? TK.lk.filter(l => l.tcode !== 1000).map(l => l.pid) : [Number(b.dataset.k)];
    tkLog((await api("tk_kill", pids)) || []); setTimeout(() => tkScan(), 800);
  };
  $("tkCtx").onchange = async e => { const r = await api("tk_ctx", e.target.checked); e.target.checked = !!r; tkLog([r ? "✔ Đã thêm Take Ownership vào menu chuột phải" : "Đã gỡ Take Ownership khỏi menu chuột phải"]); };
  api("tk_ctx", null).then(r => { if ($("tkCtx")) $("tkCtx").checked = !!r; });
  tkRender();
}
function tkTargets() { return TK.items.filter(i => !i.protected && (!TK.sel.size || TK.sel.has(i.path))); }
async function tkAdd(paths) {
  paths = (paths || []).filter(p => p && !TK.items.some(i => i.path.toLowerCase() === p.toLowerCase()));
  if (!paths.length) return;
  TK.items.push(...paths.map(p => ({path: p, name: p.split(/[\\/]/).filter(Boolean).pop() || p, dir: false, pending: true})));
  tkRender(); await tkScan();
}
async function tkScan(manual) {
  if (!TK.items.length) { TK.lk = []; return tkRender(); }
  $("tkLk").innerHTML = `<div class="tk-lkh">🔍 Đang tìm app nào đang giữ file...</div>`;
  const r = await api("tk_info", TK.items.map(i => i.path));
  if (!r) return;
  const byP = {}; r.items.forEach(i => { byP[i.path.toLowerCase()] = i; });
  TK.items = TK.items.map(i => Object.assign(i, byP[i.path.toLowerCase()] || {}, {pending: false}));
  TK.lk = r.lockers || []; tkRender();
  if (manual) toast(TK.lk.length ? `🔒 ${TK.lk.length} chương trình đang giữ file` : "✔ Không có chương trình nào đang giữ file");
}
function tkRender() {
  if (!$("tkList")) return;
  $("tkList").innerHTML = TK.items.length ? TK.items.map(i => `<div class="tk-it${TK.sel.has(i.path) ? " sel" : ""}${i.protected ? " prot" : ""}" data-p="${esc(i.path)}">
      <span class="tk-ic">${i.dir ? "📁" : "📄"}</span><span class="tk-tx"><b>${esc(i.name)}</b><small>${esc(i.path)}</small></span>
      ${i.protected ? `<span class="tk-tag red">🛡 ${esc(i.protected)} - bảo vệ</span>` : i.exists === false ? `<span class="tk-tag red">Không còn tồn tại</span>`
        : i.pending ? `<span class="tk-tag">…</span>` : `<span class="tk-tag">${i.dir ? `${(i.count || 0).toLocaleString("vi")} file · ` : ""}${tkHuman(i.size || 0)}</span>`}</div>`).join("")
    : `<div class="tk-empty"><div class="big">⤓</div><b>Kéo thả file hoặc thư mục vào đây</b><span>Tool cho biết ngay chương trình nào đang giữ file, đóng nó, chiếm quyền hoặc xóa hẳn.</span></div>`;
  const L = TK.lk;
  $("tkLk").innerHTML = !TK.items.length ? "" : L.length ? `<div class="tk-lkh">🔒 <b>${L.length} chương trình đang giữ file</b> - đóng chúng để xóa / sửa được
      <span class="sp"></span><button class="btn sm red" data-k="all">✕ Đóng tất cả</button></div>` + L.map(l => `<div class="tk-lkr">
      <span class="tk-ic">${l.tcode === 3 ? "⚙️" : l.tcode === 4 ? "🗂️" : l.tcode === 1000 ? "⛔" : "🪟"}</span>
      <span class="tk-tx"><b>${esc(l.app && l.app !== l.name ? `${l.app} (${l.name})` : l.name)}</b><small>PID ${l.pid} · ${esc(l.type)}${l.service ? " · dịch vụ " + esc(l.service) : ""} · giữ ${l.files} file${l.path ? " · " + esc(l.path) : ""}</small></span>
      ${l.tcode === 1000 ? `<span class="tk-tag red">Không đóng được</span>` : `<button class="btn sm" data-k="${l.pid}">${l.tcode === 3 ? "⏹ Dừng dịch vụ" : l.tcode === 4 ? "🔄 Khởi động lại" : "✕ Đóng app"}</button>`}</div>`).join("")
    : `<div class="tk-lkh ok">✔ Không có chương trình nào đang giữ file. Nếu vẫn không xóa được: bấm <b>Xóa hẳn</b> (tự chiếm quyền, còn kẹt thì hẹn xóa khi khởi động lại).</div>`;
}
function tkLog(lines) {
  const el = $("tkLog"); if (!el) return;
  const t = new Date().toTimeString().slice(0, 8);
  el.innerHTML += lines.map(l => `<div class="${/^✔/.test(l) ? "ok" : /^[✖!]/.test(l) ? "warn" : ""}"><i>${t}</i> ${esc(l)}</div>`).join("");
  el.scrollTop = el.scrollHeight;
}
async function tkRun(job, label, extra) {
  const it = tkTargets(); if (!it.length) return toast("Kéo file / thư mục vào danh sách trước (mục được bảo vệ sẽ bỏ qua)", "err");
  const r = await runJob(job, label, [it.map(i => i.path), ...extra]);
  if (r.ok) { tkLog([...(r.result.log || []), r.result.text]); toast(r.result.text); }
  if (job === "tk_delete" && r.ok) TK.items = TK.items.filter(i => !it.includes(i) || (r.result.log || []).some(l => l.startsWith("!") && l.includes(i.path)));
  await tkScan();
}

/* ============================== MÁY CHẠY NỔI MODEL AI NÀO? ============================== */
const LLM_UC = [["", "Tất cả"], ["general", "Đa dụng"], ["coding", "Lập trình"], ["reasoning", "Suy luận"], ["chat", "Trò chuyện"], ["multimodal", "Đọc ảnh"], ["embedding", "Embedding"]];
const LLM_FIT = {Perfect: ["Rất vừa", "g"], Good: ["Vừa", "g"], Marginal: ["Hơi chật", "o"], "Too Tight": ["Không nổi", "r"]};
function llmShow() {
  const w = $("mp-ai"); if (w.dataset.ok) return;
  w.dataset.ok = 1;
  w.innerHTML = `
  <div class="ai-hero"><div><b>🧠 MÁY CHẠY NỔI MODEL AI NÀO?</b><span>Kiểm tra trước - tải sau. Không còn cảnh tải cả chục GB model về mới biết máy không kham nổi.</span></div>
    <span class="sp"></span><button class="btn red shine" id="aiGo">🔍 Kiểm tra máy này</button></div>
  <div class="ai-feat">🔍 Tự dò CPU, RAM, GPU, VRAM (NVIDIA · AMD · Intel) · 📊 Chấm điểm 4 tiêu chí: vừa bộ nhớ, tốc độ, chất lượng, ngữ cảnh ·
    🧠 Tính cả bản lượng tử hóa, nhiều GPU, model MoE · 🔌 Ollama, llama.cpp, LM Studio · dùng <a id="aiGh">llmfit</a> (mã nguồn mở)</div>
  <div class="ai-ol" id="aiOl"><span>🦙 Ollama: đang kiểm tra...</span></div>
  <div class="ai-img" id="aiImg"></div>
  <div id="aiSys" class="ai-sys"></div>
  <div class="ai-bar"><span class="seg" id="aiUc">${LLM_UC.map(([k, v]) => `<div data-u="${k}"${k === "" ? ` class="on"` : ""}>${v}</div>`).join("")}</span>
    <input id="aiQ" placeholder="🔍 Tìm model (qwen, llama, gemma...)"><span class="sp"></span>
    <button class="btn" id="aiBench" title="Đo tốc độ thật trên máy (cần Ollama / llama.cpp / LM Studio đang chạy)">⚡ Đo tốc độ thật</button>
    <button class="btn" id="aiTui" title="Giao diện terminal đầy đủ của llmfit: mọi model, mô phỏng phần cứng, tải model">🖥️ Giao diện đầy đủ</button>
    <button class="btn" id="aiWeb" title="Web dashboard llmfit (http://127.0.0.1:8787)">🌐 Web dashboard</button></div>
  <div class="ai-list" id="aiList"><div class="ai-empty">Bấm <b>🔍 Kiểm tra máy này</b>: tool tải llmfit (~10 MB, lần đầu), dò phần cứng và liệt kê các model chạy được, xếp theo điểm.</div></div>`;
  $("aiGo").onclick = () => llmScan();
  $("aiGh").onclick = () => api("open_url", "https://github.com/AlexsJones/llmfit");
  $("aiUc").onclick = e => { const d = e.target.closest("[data-u]"); if (!d) return; LLMQ.uc = d.dataset.u;
    $("aiUc").querySelectorAll("div").forEach(x => x.classList.toggle("on", x === d)); llmScan(); };
  $("aiQ").oninput = () => { LLMQ.q = $("aiQ").value.toLowerCase(); llmRender(); };
  ["bench", "tui", "web"].forEach(m => { $("ai" + m[0].toUpperCase() + m.slice(1)).onclick = async () => { const r = await api("llm_open", m); if (r) toast(r.text); }; });
  $("aiList").onclick = async e => {
    const c = e.target.closest("[data-cp]");
    if (c) { try { navigator.clipboard.writeText(c.dataset.cp); } catch (x) { /* bỏ qua */ } return toast("📋 Đã copy: " + c.dataset.cp); }
    const p = e.target.closest("[data-pull]");
    if (p) return olPull(p.dataset.pull, +p.dataset.gb || 0);
    const r = e.target.closest("[data-run]");
    if (r) { const x = await api("ollama_run", r.dataset.run); if (x) toast(x.text); }
  };
  $("aiOl").onclick = async e => { if (e.target.closest("#olInst")) { const r = await runJob("ollama_install", "Cài Ollama", []); if (r.ok) toast(r.result.text); olInfo(); } };
  $("aiImg").onclick = async e => { const b = e.target.closest("[data-inst]"); if (!b) return;
    await api("install", [+b.dataset.inst]); toast("⬇ Đã thêm vào hàng cài: " + b.dataset.n + " (xem tiến độ ở tab Cài phần mềm WIN)"); };
  olInfo(); aiImg();
}
let OL = {installed: false, models: []};
async function olInfo() {
  try { OL = await api("ollama_info") || OL; } catch (e) { /* bỏ qua */ }
  $("aiOl").innerHTML = OL.installed
    ? `<span class="ai-okc">🦙 Ollama ${esc(OL.version || "")} đã cài</span><span>${OL.models.length ? `Đã tải: <b>${OL.models.map(esc).join(", ")}</b>` : "Chưa tải model nào"}</span>
       <span class="sp"></span><span class="muted">Ổ chứa model còn trống ${OL.free_gb} GB · bấm <b>⬇ Tải</b> ở model muốn dùng</span>`
    : `<span class="ai-noc">🦙 Máy chưa có Ollama</span><span class="muted">Ollama là app chạy model AI offline. Bấm <b>⬇ Tải</b> ở model nào là tool tự cài Ollama rồi tải model đó.</span>
       <span class="sp"></span><button class="btn red" id="olInst">⬇ Cài Ollama</button>`;
  llmRender();
}
async function olPull(name, gb) {
  const ok = await confirmBox("⬇ Tải model về Ollama", `Tải ${name}${gb ? ` (khoảng ${gb} GB)` : ""} về Ollama` + (OL.installed ? "" : " - máy chưa có Ollama nên tool cài Ollama trước") +
    ".\nTải dở bấm Dừng, lần sau tải tiếp từ chỗ dừng.", "⬇ Tải", false);
  if (!ok) return;
  const r = await runJob("ollama_pull", "Tải " + name, [name, gb]);
  if (r.ok) { toast("✔ " + r.result.text); await olInfo(); }
}
/* App tạo ảnh / AI có trong tool: máy này chạy nổi không? (tối thiểu, khuyên dùng - GB VRAM card NVIDIA, ước tính) */
const AI_REQ = [
  [/nsfw\s*image\s*studio/i, 8, 12, "Qwen Image 2.1 qua ComfyUI: 12 GB chạy thoải mái; 8 GB dùng bản nhẹ (GGUF), chậm hơn. RAM nên 32 GB."],
  [/stabilitymatrix/i, 4, 8, "SD 1.5 cần 4 GB · SDXL 8 GB · Flux 12 GB (bản GGUF 8 GB)."],
  [/faceswap.*video/i, 6, 8, "Ghép mặt video: VRAM càng lớn xử lý càng nhanh."],
  [/faceswap/i, 4, 6, "Ghép mặt ảnh."],
  [/transub/i, 4, 6, "Whisper nghe giọng + dịch phụ đề khi xem phim."],
  [/vieneu/i, 4, 6, "Đọc văn bản giọng Việt."],
  [/hardsub/i, 4, 6, "Đọc phụ đề cứng (OCR) + dịch."],
  [/mangaforge|dịch manga/i, 4, 8, "Nhận chữ, dịch, vẽ lại trang truyện."],
  [/dichsub|dịch book/i, 4, 8, "Dịch truyện / phụ đề bằng model chạy trên máy."],
  [/pyvideotrans/i, 4, 8, "Whisper large + lồng tiếng. Không GPU vẫn chạy được nhưng rất chậm."],
  [/capcap/i, 4, 6, "Tách giọng, làm phụ đề. Không GPU vẫn chạy (chậm)."],
  [/cit[- ]voice/i, 4, 6, "Nhân bản giọng nói. Không GPU vẫn chạy (chậm)."],
];
async function aiImg() {
  let g = null; try { g = await api("ai_gpu"); } catch (e) { /* bỏ qua */ }
  if ((!g || !g.name) && LLM && LLM.system) g = {name: LLM.system.gpu_name || "", vram: LLM.system.gpu_vram_gb || 0, ram: LLM.system.total_ram_gb};
  g = g || {name: "", vram: 0};
  const nv = /nvidia|geforce|rtx|gtx|quadro|tesla/i.test(g.name || ""), apps = [];
  G.forEach(gr => (gr.apps || []).forEach(a => { const r = AI_REQ.find(x => x[0].test(a.name)); if (r && !apps.some(y => y.a.id === a.id)) apps.push({a, r, opt: GPU_OPT.test(a.name)}); }));
  if (!apps.length) { $("aiImg").innerHTML = ""; return; }
  const v = +g.vram || 0;
  $("aiImg").innerHTML = `<div class="ai-imgh"><b>🎨 App AI trong tool - máy này chạy nổi không?</b>
      <span class="muted">GPU: <b>${esc(g.name || "không đọc được")}</b>${v ? ` · ${v} GB VRAM` : ""}${g.ram ? ` · RAM ${g.ram} GB` : ""} · số GB là ước tính (card NVIDIA)</span></div>
    <div class="ai-imgl">` + apps.map(({a, r, opt}) => {
      let k, t;
      if (!nv) { [k, t] = opt ? ["o", "Chạy bằng CPU (chậm)"] : ["r", "Cần card NVIDIA"]; }
      else if (v >= r[2]) { [k, t] = ["g", "Chạy tốt"]; }
      else if (v >= r[1]) { [k, t] = ["o", "Chạy được, hơi chậm"]; }
      else { [k, t] = opt ? ["o", "Chạy CPU, rất chậm"] : ["r", "Không nổi"]; }
      return `<div class="ai-ia ${k}"><span class="ai-ic">${esc(a.icon || "🎨")}</span><span class="tk-tx"><b>${esc(a.name)}</b><small>Tối thiểu ${r[1]} GB · khuyên ${r[2]} GB VRAM · ${esc(r[3])}</small></span>
        <i class="ai-fit ${k}">${t}</i>${k !== "r" ? `<button class="btn sm" data-inst="${a.id}" data-n="${esc(a.name)}">⬇ Cài</button>` : ""}</div>`; }).join("") + `</div>`;
}
async function llmScan() {
  const r = await runJob("llm_scan", "Máy chạy nổi model AI nào?", [LLMQ.uc, 40]);
  if (!r.ok) return;
  LLM = r.result; llmSys(); llmRender(); aiImg();
}
function llmSys() {
  const s = LLM.system || {};
  const gpus = (s.gpus || []).map(g => `${esc(g.name)}${g.count > 1 ? " ×" + g.count : ""}${g.vram_gb ? ` · <b>${g.vram_gb} GB</b> VRAM` : ""}`).join("<br>") || "Không có GPU rời";
  $("aiSys").innerHTML = `
    <div class="ai-c"><i>🧩</i><span>CPU<b>${esc(s.cpu_name || "?")}</b><small>${s.cpu_cores || "?"} luồng</small></span></div>
    <div class="ai-c"><i>🧠</i><span>RAM<b>${s.total_ram_gb ?? "?"} GB</b><small>dùng được ${s.available_ram_gb ?? "?"} GB</small></span></div>
    <div class="ai-c wide"><i>🎮</i><span>GPU · ${esc(s.backend || "")}<b>${gpus}</b><small>${s.unified_memory ? "bộ nhớ dùng chung với CPU" : s.has_gpu ? "" : "chạy bằng CPU (chậm)"}</small></span></div>
    <div class="ai-c"><i>✅</i><span>Chạy được<b>${(LLM.models || []).length} model</b><small>${esc(LLM.version || "llmfit")}</small></span></div>`;
}
function llmRender() {
  if (!LLM) return;
  const M = (LLM.models || []).filter(m => !LLMQ.q || (m.name + " " + (m.provider || "")).toLowerCase().includes(LLMQ.q));
  $("aiList").innerHTML = M.length ? `<div class="ai-row h"><span>Model</span><span>Mức vừa</span><span>Điểm</span><span>Tốc độ</span><span>Bộ nhớ cần</span><span>Ngữ cảnh</span><span>Tải về Ollama</span></div>` +
    M.map((m, i) => { const f = LLM_FIT[m.fit_level] || [m.fit_level || "?", "o"], sc = m.score_components || {};
      const pull = m.ollama_name ? `ollama run ${m.ollama_name}` : "";
      const have = m.ollama_name && (OL.models || []).some(x => x === m.ollama_name || x.split(":")[0] === m.ollama_name.split(":")[0] && (x.endsWith(":latest") || !m.ollama_name.includes(":")));
      return `<div class="ai-row">
      <span class="ai-n"><b>${i + 1}. ${esc(m.name)}</b><small>${esc(m.parameter_count || "")} · ${esc(m.category || "")} · ${esc(m.best_quant || m.quantization || "")} · ${esc(m.run_mode || "")}${m.is_moe ? " · MoE" : ""}
        ${(m.capabilities || []).map(c => " · " + esc(c)).join("")}${m.installed ? ` · <em>đã có trên máy</em>` : ""}</small></span>
      <span><i class="ai-fit ${f[1]}">${f[0]}</i></span>
      <span class="ai-sc" title="Chất lượng ${sc.quality} · Tốc độ ${sc.speed} · Vừa bộ nhớ ${sc.fit} · Ngữ cảnh ${sc.context}"><b>${m.score}</b>
        <span class="ai-bars"><i style="--v:${sc.quality || 0}" title="Chất lượng"></i><i style="--v:${sc.speed || 0}" title="Tốc độ"></i><i style="--v:${sc.fit || 0}" title="Vừa bộ nhớ"></i><i style="--v:${sc.context || 0}" title="Ngữ cảnh"></i></span></span>
      <span><b>${m.estimated_tps || 0}</b> tok/s<small>${esc(m.estimate_confidence_label || "")}</small></span>
      <span><b>${m.memory_required_gb} GB</b><small>${m.utilization_pct}% của ${m.memory_available_gb} GB</small></span>
      <span>${((m.usable_context || m.context_length || 0) / 1024).toFixed(0)}K</span>
      <span class="ai-dl">${!pull ? `<small>Chưa có trên Ollama</small>` : have || m.installed ? `<button class="btn sm green" data-run="${esc(m.ollama_name)}" title="Mở cửa sổ chat với model">▶ Chạy</button>`
        : `<button class="btn sm red" data-pull="${esc(m.ollama_name)}" data-gb="${m.disk_size_gb || 0}" title="Cài Ollama (nếu chưa có) rồi tải model này">⬇ Tải</button>`}
        ${pull ? `<button class="btn sm" data-cp="${esc(pull)}" title="Copy lệnh: ${esc(pull)}">📋</button>` : ""}<small>${esc(m.ollama_name || "")}${m.disk_size_gb ? " · " + m.disk_size_gb + " GB" : ""}</small></span></div>`; }).join("")
    : `<div class="ai-empty">Không có model phù hợp${LLMQ.uc || LLMQ.q ? " với bộ lọc này" : ""}.</div>`;
}

/* ============================== MÀN ĐEN MÁY KHÁCH - chạy ngay trong Win AIO (code Maintenance Curtain) ============================== */
const CUR_KEYS = ["A", "B", "C", "D", "E", "S", "X", "Z", "F8", "F9", "F10", "F11", "F12", "Space", "Esc", "Pause"];
const CUR_L = [["BlockKeyboard", "Khóa bàn phím khách"], ["BlockMouse", "Khóa chuột khách"], ["MuteSpeakers", "Tắt loa khách"], ["HideCursor", "Ẩn trỏ chuột"],
  ["PreventSleep", "Chống máy sleep"], ["ExcludeFromCapture", "Ẩn màn đen khỏi remote (WDA)"], ["HideTaskbar", "Ẩn thanh taskbar khi bật"], ["DdcBrightness", "Hạ đèn nền 0% (DDC-CI, nếu hỗ trợ)"]];
let CUR = null, curT = 0;
async function curShow() {
  const w = $("pwp-cur");
  if (!CUR) CUR = await api("cur_get");
  if (!CUR) return;
  const c = CUR.cfg, hk = c.UnlockHotkey || "+a", mods = (hk.match(/^[\^!+#]*/) || [""])[0], key = hk.slice(mods.length);
  const tpl = Object.keys(CUR.templates);
  w.innerHTML = `<div class="mc">
    <div class="mc-hero">
      <div class="mc-scr" id="mcScr" title="Xem trước màn hình máy khách (cập nhật khi gõ)"><img id="mcScrL" alt="" hidden><b id="mcScrT"></b><small id="mcScrS"></small><i><u id="mcScrP"></u></i></div>
      <div class="mc-hd"><h3>⬛ MÀN ĐEN MÁY KHÁCH - Maintenance Curtain</h3>
        <p>Remote sang máy khách (UltraViewer, TeamViewer, AnyDesk, RustDesk...) chạy Win AIO rồi bấm Bật: khách thấy màn đen "đang bảo trì", bàn phím chuột khách bị khóa - <b>bạn vẫn thấy desktop và thao tác từ xa bình thường</b>.</p>
        <div class="mc-ok" id="mcSafe"></div>
        <div class="mc-m">Cần Windows 10 bản 2004 trở lên · chỉ dùng khi khách đã đồng ý cho bạn remote.</div>
        <div class="mc-acts"><button class="btn mc-pow blue" id="mcPow">⬛ BẬT MÀN ĐEN</button><button class="btn" id="mcPrev">👁 Xem thử 3 giây</button>
          <button class="btn" id="mcBell" title="Kêu 2 tiếng bíp trên máy khách">🔔 Chuông</button><button class="btn" id="mcMini" title="Thu nhỏ Win AIO">➖ Mini</button>
          <button class="btn" id="mcDone" title="Tắt màn đen">✔ Xong</button></div>
        <div class="mc-st" id="mcSt"></div></div></div>
    <div class="mc-grid">
      <div class="mc-card"><div class="mc-h">📝 Nội dung trên màn đen</div>
        <label class="mc-f">Mẫu<select id="mcTpl">${tpl.map(t => `<option${t === c.Template ? " selected" : ""}>${esc(t)}</option>`).join("")}</select></label>
        <label class="mc-f">Tiêu đề<input id="mcTitle" value="${esc(c.Title)}"></label>
        <label class="mc-f">Dòng phụ<input id="mcSub" value="${esc(c.Subtitle)}"></label>
        <label class="mc-f">Logo <small>(ảnh png / jpg, không bắt buộc)</small><div class="mc-r"><input id="mcLogo" value="${esc(c.LogoPath || "")}" placeholder="Không dùng logo"><button class="btn sm" id="mcLogoP">📂 Chọn</button></div></label>
        <div class="mc-r"><span>Tiến độ</span><input id="mcProg" type="range" min="0" max="100" value="${+c.Progress || 0}"><b id="mcProgV">${+c.Progress || 0}%</b>
          <label class="mc-c in"><input type="checkbox" data-k="AutoProgress"${c.AutoProgress ? " checked" : ""}> Tự chạy</label></div>
        <label class="mc-c"><input type="checkbox" data-k="PureBlack"${c.PureBlack ? " checked" : ""}> Đen tuyền (ẩn hết chữ, logo, thanh tiến độ)</label>
        <div class="mc-r"><button class="btn" id="mcApply" title="Đổi nội dung khi màn đen đang bật">✓ Áp dụng khi đang bật</button></div></div>
      <div class="mc-card"><div class="mc-h">🔒 Cô lập máy khách</div>
        <div class="mc-sw">${CUR_L.map(([k, t]) => `<label class="mc-c"><input type="checkbox" data-k="${k}"${c[k] ? " checked" : ""}> ${t}</label>`).join("")}</div>
        <div class="mc-m">Tắt màn đen hoặc tắt Win AIO là trả lại bàn phím, chuột, loa, con trỏ, taskbar ngay. Win AIO bị tắt ngang thì lần mở sau tự khôi phục.</div>
        <div class="mc-h" style="margin-top:6px">🔑 Phím mở khóa (dùng được ở cả 2 phía)</div>
        <div class="mc-r wrap"><label class="mc-c in"><input type="checkbox" id="mkC"${mods.includes("^") ? " checked" : ""}> Ctrl</label>
          <label class="mc-c in"><input type="checkbox" id="mkA"${mods.includes("!") ? " checked" : ""}> Alt</label>
          <label class="mc-c in"><input type="checkbox" id="mkS"${mods.includes("+") ? " checked" : ""}> Shift</label>
          <span>Phím</span><select id="mkK">${(CUR_KEYS.includes(key.toUpperCase()) || CUR_KEYS.includes(key) ? CUR_KEYS : [key, ...CUR_KEYS]).map(k => `<option${k.toUpperCase() === key.toUpperCase() ? " selected" : ""}>${esc(k)}</option>`).join("")}</select>
          <span>Bấm</span><select id="mkN">${[1, 2, 3, 4, 5, 6, 7, 8].map(n => `<option${n === +c.PressCount ? " selected" : ""}>${n}</option>`).join("")}</select><span>lần</span></div>
        <div class="mc-m" id="mcHk"></div>
        <div class="mc-r wrap"><span>Tự mở sau</span><input id="mcMax" type="number" min="0" max="600" value="${+c.AutoRestoreMinutes}"><span>phút</span>
          <span style="margin-left:10px">Mất remote quá</span><input id="mcIdle" type="number" min="0" max="3600" value="${+c.TechIdleSeconds}"><span>giây</span></div>
        <div class="mc-r"><span class="sp"></span><button class="btn red" id="mcSave">💾 Lưu cấu hình</button></div></div>
    </div>
    <div class="mc-card"><div class="mc-h">📜 Nhật ký hoạt động</div><div class="mc-log" id="mcLog"></div></div>
  </div>`;
  const prev = () => {
    const pure = w.querySelector('[data-k="PureBlack"]').checked, lg = $("mcLogo").value.trim();
    $("mcScrT").textContent = pure ? "" : $("mcTitle").value; $("mcScrS").textContent = pure ? "" : $("mcSub").value;
    $("mcScr").classList.toggle("pure", pure); $("mcProgV").textContent = $("mcProg").value + "%";
    $("mcScrP").style.width = (w.querySelector('[data-k="AutoProgress"]').checked ? 45 : +$("mcProg").value) + "%";
    $("mcScr").classList.toggle("auto", w.querySelector('[data-k="AutoProgress"]').checked);
    const im = $("mcScrL"); if (!pure && lg && /\.(png|jpe?g|gif|bmp)$/i.test(lg)) { im.hidden = false; api("img_data", lg).then(d => { if (d) im.src = d; else im.hidden = true; }).catch(() => { im.hidden = true; }); } else im.hidden = true;
    $("mcSafe").textContent = `🛟 Không bao giờ kẹt khách: phím mở khóa dùng được ở cả 2 phía · tự mở sau ${+$("mcMax").value || 0} phút` +
      (+$("mcIdle").value ? ` hoặc khi mất remote quá ${+$("mcIdle").value} giây` : "") + ".";
  };
  const read = () => {
    const o = {Template: $("mcTpl").value, Title: $("mcTitle").value, Subtitle: $("mcSub").value, LogoPath: $("mcLogo").value.trim(),
      Progress: Math.max(0, Math.min(100, +$("mcProg").value || 0)), AutoRestoreMinutes: +$("mcMax").value || 0, TechIdleSeconds: +$("mcIdle").value || 0,
      UnlockHotkey: ($("mkC").checked ? "^" : "") + ($("mkA").checked ? "!" : "") + ($("mkS").checked ? "+" : "") + ($("mkK").value.length === 1 ? $("mkK").value.toLowerCase() : $("mkK").value),
      PressCount: +$("mkN").value};
    w.querySelectorAll("[data-k]").forEach(x => { o[x.dataset.k] = x.checked; });
    return Object.assign(CUR.cfg, o);
  };
  const hkLbl = () => { const c2 = read(), m = c2.UnlockHotkey.match(/^[\^!+#]*/)[0];
    $("mcHk").textContent = "Tổ hợp mở khóa hiện tại: " + [m.includes("^") && "Ctrl", m.includes("!") && "Alt", m.includes("+") && "Shift", $("mkK").value].filter(Boolean).join(" + ") +
      `  ×${c2.PressCount}  (mở được từ cả máy khách lẫn remote)`; };
  hkLbl(); ["mkC", "mkA", "mkS", "mkK", "mkN"].forEach(id => $(id).onchange = hkLbl);
  prev(); ["mcTitle", "mcSub", "mcProg", "mcMax", "mcIdle"].forEach(id => $(id).oninput = prev); $("mcLogo").onchange = prev;
  w.querySelectorAll('[data-k="PureBlack"],[data-k="AutoProgress"]').forEach(x => x.addEventListener("change", prev));
  $("mcTpl").onchange = () => { const t = CUR.templates[$("mcTpl").value]; if (t) { $("mcTitle").value = t[0]; $("mcSub").value = t[1]; prev(); } };
  $("mcLogoP").onclick = async () => { const p = await api("pick_file_abs"); if (p) { $("mcLogo").value = p; prev(); } };
  $("mcSave").onclick = async () => { await api("cur_save", read()); toast("💾 Đã lưu cấu hình màn đen"); };
  $("mcPow").onclick = async () => {
    const st = await api("cur_status");
    if (st && st.active) { await api("cur_off"); return curPoll(); }
    try { const r = await api("cur_on", read()); if (r) toast(r.text); } catch (e) { toast(String(e), "err"); }
    curPoll();
  };
  $("mcDone").onclick = async () => { await api("cur_off"); curPoll(); };
  $("mcBell").onclick = () => api("cur_bell");
  $("mcMini").onclick = () => api("cur_mini");
  $("mcPrev").onclick = async () => { const r = await api("cur_preview", read()); if (r) toast(r.text); };
  $("mcApply").onclick = async () => { const st = await api("cur_status"); if (!st || !st.active) return toast("Chỉ dùng khi màn đen đang bật.", "err");
    await api("cur_apply", read()); toast("Đã áp dụng lại nội dung màn đen"); };
  curPoll();
  clearInterval(curT);
  curT = setInterval(() => { if (!$("pwp-cur").hidden && document.getElementById("pg-power").classList.contains("on")) curPoll(); }, 1500);
}
async function curPoll() {
  const st = await api("cur_status"); if (!st || !$("mcPow")) return;
  const b = $("mcPow"); b.textContent = st.active ? "⏹ TẮT MÀN ĐEN" : "⬛ BẬT MÀN ĐEN"; b.classList.toggle("red", st.active); b.classList.toggle("blue", !st.active);
  $("mcScr").classList.toggle("live", !!st.active);
  const mm = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  $("mcSt").innerHTML = st.active ? `<b class="on">● ĐANG BẬT</b> ${mm(st.on_sec)} · đã chặn ${st.blocked} lần · tự mở sau ${mm(st.left_sec)}${st.idle_max ? ` · remote im lặng ${st.idle_sec}/${st.idle_max}s` : ""}`
    : st.preview ? `<b class="pv">● Đang xem thử</b>` : `<b>○ Đang tắt</b>`;
  const lg = $("mcLog"), t = (st.log || []).join("\n") || "Chưa có hoạt động.";
  if (lg.textContent !== t) { lg.textContent = t; lg.scrollTop = 1e6; }
}
