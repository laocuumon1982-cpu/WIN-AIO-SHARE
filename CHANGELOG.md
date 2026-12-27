# Win AIO by Duy Anh v7.20

- **Khung nhật ký**: nền đen hẳn, chữ trắng to hơn. Bỏ hiệu ứng sọc màn hình và quầng sáng quanh chữ nên chữ rõ nét hơn (dòng lỗi vẫn màu đỏ, dòng nhắc vẫn màu vàng).
- **Kho bộ cài WIN**: thêm khung **NTRIVER.ORG** nằm dưới MASSGRAVE.DEV, bấm mở trang https://ntriver.org/download-windows-office (danh sách ISO / ESD Windows, Windows Server, Office bản gốc kèm SHA-256).

# Win AIO by Duy Anh v7.19

- **NSFW Image Studio**: thay file cài nhúng trong tool bằng bản **v5.1** (thay v4.9). Máy đã có nút cũ tự đổi sang bản mới khi mở tool.

# Win AIO by Duy Anh v7.19

- **NSFW Image Studio**: thay file cài nhúng trong tool bằng bản **v5.1** (thay v4.9). Máy đã có nút cũ tự đổi sang bản mới khi mở tool.

# Win AIO by Duy Anh v7.18

**Chạy nhanh hơn**
- **Trang Thông tin hiện ngay**: phần đọc chậm (bản quyền, BitLocker, Secure Boot, TPM...) chạy song song, đọc xong tự ghép vào. Trong lúc đó các ô hiện "Đang kiểm tra...".
- **Trang Nguồn & Ổ USB không chạy PowerShell mỗi 6 giây nữa**: tool kiểm tra ổ bằng Windows API, chỉ khi cắm hoặc rút ổ mới đọc lại danh sách (60 giây làm mới 1 lần).
- **Hỏi bản mới nhất trên GitHub**: tool nhớ kết quả 45 phút. Khi GitHub báo hết lượt hỏi (60 lần/giờ), tool tự đọc trang Releases để lấy bản mới.
- File exe bỏ bớt thư viện Python không dùng tới, style.css được nén lại khi build.

**Tải nhanh hơn, chắc hơn**
- **Tải nhiều luồng**: file từ 32 MB tải 6 luồng song song (máy chủ phải cho tải từng đoạn).
- **Tải tiếp**: bấm Dừng hoặc mất mạng thì phần đã tải được giữ lại, lần sau tải tiếp. Mạng chập chờn thì tool tự thử lại.
- **Kiểm tra file tải về**: so dung lượng thật với dung lượng máy chủ báo, file thiếu không được đem đi cài.
- **Google Drive hết lượt tải**: báo rõ lý do, không mở trình duyệt nữa. Nếu có bộ cài tải sẵn thì cài bằng bộ cài đó.
- **Tải trước**: trong lúc đang cài phần mềm này, tool tải sẵn phần mềm kế tiếp trong hàng đợi. Nút đang tải trước hiện "⏬ tải trước %". Tắt được trong Cài đặt.

**Tính năng mới**
- **📦 Tải sẵn bộ cài**: tích chọn phần mềm rồi bấm để tải trước bộ cài (link web, GitHub, winget). Nút đã tải sẵn có nhãn 📦. Máy không có mạng, hoặc link hỏng, thì tool cài bằng bộ cài này.
- **🔋 Pin**: độ chai (% dung lượng gốc), dung lượng, số lần sạc.
- **SMART ổ cứng**: nhiệt độ, % hao mòn SSD, số giờ đã chạy, lỗi đọc/ghi.
- **🧩 Driver thiếu**: chip "Thiếu N driver" trên trang Thông tin, bấm vào xem danh sách thiết bị lỗi, có nút 🔎 tìm driver trên Microsoft Update Catalog theo mã phần cứng.
- **🗂 Lịch sử máy theo HWID**: máy khách mang tới lần sau, tool biết đã làm mấy lần, ngày nào cài gì. Có ô ghi chú (tên khách, bảo hành...).
- **🧾 Báo cáo bàn giao**: biên bản PDF gồm thông tin máy, bản quyền, pin, ổ cứng, driver, phần mềm đã cài hôm nay, ghi chú và chỗ ký. PDF được in bằng Microsoft Edge có sẵn trong Windows. Tên cửa hàng đổi trong Cài đặt (mặc định Hoàng Phát 360).
- **🔑 Key BIOS**: trang Thông tin hiện bản Windows của key hãng gắn trong BIOS (Home / Home Single Language / Pro...). Custom ISO có nút 🔑 tự chọn đúng bản đó, cài xong Windows tự kích hoạt khi có mạng.

# Win AIO by Duy Anh v7.17

- **Office Macro Cleaner** (UNINSTALLER TOOL): đổi sang link tải thẳng file `OfficeMacroCleaner_v2.1_Portable.rar` trên Codeberg, tự giải nén bằng mật khẩu `123` (máy chưa có 7-Zip thì tool tự cài). Máy đã có nút cũ tự đổi link khi mở tool.

# Win AIO by Duy Anh v7.16

- **NSFW Image Studio**: file cài nhúng trong tool đổi sang bản **v4.9** (thay v4.8). Máy đã có nút cũ tự trỏ sang file mới khi mở tool.

# Win AIO by Duy Anh v7.15

- Nhúng **winaio.db mới** của Duy Anh (chép đè dữ liệu mọi máy ở lần mở đầu tiên như các bản trước): nút Tool Test Laptop đã dùng link Google Drive mới, mật khẩu giải nén hp360.

# Win AIO by Duy Anh v7.14

- **🔗 Kiểm tra link tải**: nút mới cạnh "Kiểm tra update" (Cài phần mềm WIN) và trong Cài đặt. Tool hỏi từng nguồn của mọi nút - winget (ID còn trong kho không), GitHub (còn kho, còn bản phát hành, còn file khớp mẫu), Google Drive (file còn, còn chia sẻ công khai, có đang hết lượt tải), MediaFire, link web, file nhúng - chỉ hỏi máy chủ, không tải cả file. Nút hỏng hiện nhãn **LINK HỎNG** đỏ, nút chưa chắc hiện **CẦN XEM** cam, kèm bảng danh sách có nút ✎ Sửa. Mặc định tự kiểm tra ngầm 7 ngày / lần (tắt được trong Cài đặt).
- **⇩⇧ Xuất / nhập cấu hình bằng 1 file `.winaio`** (Cài đặt): chứa toàn bộ nhóm, nút, tab, hồ sơ cài đặt, link web, nút PowerShell và cài đặt của tool - thay cho việc gửi config.json + winaio.db. Nhập file giữ nguyên mật khẩu Admin và nhật ký của máy đang dùng, bản cũ tự sao lưu vào Data\Backup\TruocKhiNhap_...; file .json kiểu cũ vẫn nhập được.

# Win AIO by Duy Anh v7.13

- **Tên máy chính xác hơn**: Lenovo (và máy ghi mã máy vào Model) giờ hiện tên bán ra kèm mã, ví dụ `Lenovo Yoga Air 14 IMH9 (83CV)` thay vì `LENOVO 83CV`, `ThinkPad T14 Gen 2i (20XW00ABUS)`. Tên lấy từ ô Version / System Family trong BIOS (bảng SMBIOS) như các tool kiểm tra máy khác.

# Win AIO by Duy Anh v7.12

- Nút **Tool Test Laptop** (nhóm Tiện ích) và **🧪 Tool Test for Win** (tab Test máy WIN) dùng chung link Google Drive mới, tự giải nén bằng mật khẩu `hp360`. Máy đã có nút cũ tự đổi sang link mới khi mở tool.

# Win AIO by Duy Anh v7.11

- Nhúng **config.json + winaio.db mới** của Duy Anh (chép đè dữ liệu mọi máy ở lần mở đầu tiên như các bản trước).
- Tab **Test máy WIN**: thêm nút **🧪 Tool Test for Win** ở góc phải hàng tab - bấm là tự tải từ Google Drive của Duy Anh, giải nén rồi mở (tiến độ ở thanh dưới cùng).

# Win AIO by Duy Anh v7.10

- Sửa lỗi **kéo nguyên nhóm sang tab khác bị treo** (Admin › Cài phần mềm WIN): tool tắt chuột trên nhóm ngay lúc bắt đầu kéo làm khung trình duyệt của tool treo; giờ đổi sau khi đã bắt đầu kéo. Kéo nhóm thả lên tab, kéo đổi chỗ nhóm, kéo nút đều chạy mượt.
- Kéo thả nhẹ hơn: phần nhận file kéo từ Explorer không còn xử lý mỗi lần rê chuột, và không nhận các lần kéo thả bên trong tool.

# Win AIO by Duy Anh v7.9

- TIỆN ÍCH: thêm **LocalSend** ngay dưới Everything (gửi file giữa máy tính và điện thoại cùng Wi-Fi, bản zip portable mới nhất từ GitHub).
- ARTCRAFT OFFICE: thêm **Artcraft Launcher** lên đầu nhóm (cài, cập nhật, mở mọi app ArtCraft; bản portable mới nhất).
- "Mã máy" đổi tên thành **Hardware ID (HWID)**.
- Bỏ ô **Quyền Admin** và **winget** ở góc dưới thanh bên: tool luôn chạy quyền Admin, winget tự cài / cập nhật bản mới nhất ngầm khi mở tool.

# Win AIO by Duy Anh v7.8

- **🔑 Mã máy (Hardware ID)** dạng `XXXX-XXXX-XXXX-XXXX` hiện ở Thông tin & khởi động (bấm để copy, có trong "Copy tất cả"). Win AIO tính từ phần cứng: UUID mainboard, serial máy, serial mainboard, mã CPU (đọc thẳng bảng SMBIOS), rồi băm lại. Cùng máy luôn ra mã này, cài lại Windows không đổi, thay mainboard thì đổi; thay ổ cứng, RAM, card mạng không ảnh hưởng. Để sẵn cho việc khóa bản quyền theo máy sau này.

# Win AIO by Duy Anh v7.7

- **🏗️ Win11 Builder chạy ngay trong Win AIO**: chuyển toàn bộ code Win11 Builder (C#) vào tool, không còn file Win11Builder.exe nhúng, không mở tool riêng. Bấm 💿 Tạo Windows ISO ở tab Custom ISO là build luôn: thanh tiến độ từng bước, nhật ký DISM, nút ⏹ Hủy build.
- Custom ISO › ⚙ Thiết lập ISO thêm mục **Nâng cao**: driver khác, bản cập nhật KB, font chữ, gói tiếng Việt (đặt làm mặc định), script lần đăng nhập đầu.
- Kho bộ cài WIN: thẻ Win11 Builder giờ mở thẳng tab Custom ISO.
- **⬛ Màn đen máy khách**: thêm khung xem trước màn hình khách (tiêu đề, dòng phụ, logo, thanh tiến độ, đổi ngay khi gõ), giao diện đổi sang tông màu của Win AIO.
- GitHub giờ thử thật mỗi lần phát hành: build 1 ISO bằng DISM + IMAPI2 rồi mở ra kiểm tra autounattend, phiên bản giữ lại, registry, font, shortcut, Wi-Fi.

# Win AIO by Duy Anh v7.6

- **⬛ Màn đen máy khách** chạy ngay trong Win AIO (code Maintenance Curtain chuyển vào tool): sửa lỗi màn đen tự tắt sau 1 giây ở v7.5. GitHub giờ thử thật mỗi lần phát hành: bật màn đen, giữ qua nhịp kiểm tra an toàn, mở khóa bằng Shift+A từ xa, tự mở khi mất remote.

# Win AIO by Duy Anh v7.5

- **⬛ Màn đen máy khách chạy ngay trong Win AIO** - code dự án Maintenance Curtain được chuyển vào Win AIO (curtain.py), không còn tải / mở tool riêng:
  - Giao diện giống Maintenance Curtain: **BẬT / TẮT MÀN ĐEN**, **Chuông**, **Mini**, **Xong**; 2. Cô lập máy khách (khóa phím, khóa chuột, tắt loa, ẩn trỏ, chống sleep, ẩn khỏi remote WDA, ẩn taskbar, hạ đèn nền DDC-CI); 3. Màn hình đen & tiến độ (mẫu, tiêu đề, phụ đề, logo, tiến độ / tự động, đen tuyền, Áp dụng khi đang bật, Xem thử 3 giây); 4. Phím mở khóa 2 phía (Ctrl/Alt/Shift + phím, số lần), tự mở sau X phút, tự mở khi mất remote X giây; Nhật ký hoạt động + trạng thái đang bật (thời gian, số lần đã chặn).
  - Màn đen vẽ giữa **từng màn hình** khi máy khách có nhiều màn hình.
  - An toàn: tắt Win AIO là trả lại phím chuột; nếu lần trước Win AIO bị tắt ngang khi đang bật, lần mở sau tự hiện lại taskbar, con trỏ, loa.
- Bỏ file MaintenanceCurtain.exe nhúng ở v7.4.

# Win AIO by Duy Anh v7.4

- **Maintenance Curtain** (Nguồn & Ổ USB › ⬛ Màn đen máy khách) **nhúng sẵn trong tool**: bấm là mở ngay, không cần tải từ GitHub (mỗi lần phát hành Win AIO tự lấy bản Maintenance Curtain mới nhất để nhúng).
- **Win11 Builder v1.17** vẫn nhúng sẵn (Custom ISO và nút Win11 Builder dùng bản trong tool, không tải).

# Win AIO by Duy Anh v7.3

- Nhóm **Hỗ trợ từ xa**: bỏ nút "Bật màn hình đen máy khách" (đã có tab riêng **Nguồn & Ổ USB › ⬛ Màn đen máy khách**), thay bằng **Google Chrome Remote Desktop** (cài bản mới nhất qua winget, cài xong vào remotedesktop.google.com/access để đặt tên máy + mã PIN).

# Win AIO by Duy Anh v7.2

- **Nguồn & Ổ USB › ⬛ Màn đen máy khách** (Maintenance Curtain): remote sang máy khách, màn hình của khách đen "đang bảo trì", khóa phím chuột của khách - bạn vẫn thấy desktop và thao tác từ xa.
  - Sửa tiêu đề / dòng phụ (xem trước ngay), chọn phím mở khóa + số lần nhấn, tự mở sau tối đa X phút, tự mở khi bạn không thao tác X giây, bật/tắt từng tính năng (khóa phím, khóa chuột, tắt loa, ẩn con trỏ, ẩn Taskbar...).
  - **⬛ Mở Maintenance Curtain**: tự tải bản mới nhất từ GitHub, ghi cấu hình, mở bằng quyền Admin. **📂 Thư mục** để copy exe + config.ini sang máy khách.
- **🧠 Máy chạy nổi AI** chuyển sang **Thiết lập Windows** (tab nhỏ cạnh Defender).

# Win AIO by Duy Anh v7.1

- **🔍 Tìm nhanh toàn tool (Ctrl+K)** - hoặc nút 🔍 Tìm nhanh trên cùng: gõ "rufus", "take own", "wifi", "zalo", "tắt máy"... (không dấu cũng được) là nhảy đúng trang, tab nhỏ, nút tiện ích hay phần mềm và nháy sáng chỗ đó. Mục "Mở nhanh" (Device Manager, Registry...) bấm Enter là mở luôn.
- **Máy chạy nổi model AI → cài luôn**
  - Thanh trạng thái **Ollama** (đã cài chưa, bản nào, đã tải model nào, ổ chứa model còn trống bao nhiêu) + nút **⬇ Cài Ollama**.
  - Mỗi model có nút **⬇ Tải** (chưa có Ollama thì tự cài trước, kiểm tra ổ còn đủ chỗ, có %, dừng được, tải dở lần sau tải tiếp) và **▶ Chạy** (mở cửa sổ chat) khi đã tải.
  - **🎨 App AI trong tool - máy này chạy nổi không?**: NSFW Image Studio, StabilityMatrix, AI FaceSwap, Transub, VieNeu-TTS, Dịch Manga, pyVideoTrans... đối chiếu VRAM card NVIDIA của máy → Chạy tốt / Chạy được, hơi chậm / Không nổi, có nút **⬇ Cài** ngay.

# Win AIO by Duy Anh v7.0

Tab **Nguồn & Ổ USB** chia 3 tab nhỏ, thêm 2 mục mới:

- **🔓 Chiếm quyền · Xóa file cứng đầu** (Take Ownership)
  - **Kéo thả** file / thư mục từ Explorer vào là biết ngay **chương trình nào đang giữ file** (Windows Restart Manager) - hết cảnh "file đang được mở, không xóa được". Nút **Đóng app** / **Đóng tất cả** (dịch vụ thì dừng dịch vụ, Explorer thì khởi động lại).
  - **CHIẾM QUYỀN**: đổi chủ sở hữu (Administrators hoặc tài khoản này) + cấp Full Control, gồm mọi thư mục / file con.
  - **Xóa hẳn**: tự đóng chương trình đang giữ file, chiếm quyền, bỏ thuộc tính chỉ đọc rồi xóa; còn kẹt thì hẹn Windows xóa khi khởi động lại.
  - **Khôi phục quyền**: thừa kế lại quyền mặc định.
  - Thêm / gỡ **Take Ownership** trong menu chuột phải. Windows, gốc ổ đĩa, Program Files, ProgramData, Users được bảo vệ.
- **🧠 Máy chạy nổi model AI nào?** (dùng [llmfit](https://github.com/AlexsJones/llmfit))
  - Tự dò CPU, RAM, GPU, VRAM (NVIDIA, AMD, Intel), liệt kê các model chạy được, chấm điểm 4 tiêu chí: vừa bộ nhớ, tốc độ, chất lượng, ngữ cảnh; tính cả bản lượng tử hóa, nhiều GPU, model MoE.
  - Lọc theo mục đích (Lập trình, Suy luận, Đọc ảnh...), copy lệnh `ollama run` để tải đúng model.
  - **⚡ Đo tốc độ thật** (llmfit bench, cần Ollama / llama.cpp / LM Studio đang chạy), **🖥️ Giao diện đầy đủ** (terminal), **🌐 Web dashboard**.

# Win AIO by Duy Anh v6.9

- Custom ISO: thêm lựa chọn **📥 Tải sẵn bộ cài vào ISO (không cần mạng)**
  - Lúc build, tool tải sẵn bộ cài các phần mềm đã chọn vào `C:\WinAIO\Data\Downloads` trong ISO: app winget (tải bằng `winget download`, tự lấy tham số cài im lặng từ manifest), GitHub, Google Drive, MediaFire, link tải trực tiếp.
  - Cài Win xong, lần đăng nhập đầu Win AIO cài ngay các bộ cài có sẵn, **không cần mạng**; app Microsoft Store / lệnh vẫn cài qua mạng khi có mạng.
- Nút MS Office không còn trong danh sách Tích hợp phần mềm (Office cài bằng cửa sổ riêng, không tự cài được ở lần đăng nhập đầu).

# Win AIO by Duy Anh v6.8

Custom ISO tự động hơn - quy trình chỉ còn: ⬇ Tải ISO → chọn mục → 💿 Tạo Windows ISO.

- **⬇ Tải ISO**: tự tải ISO Windows 11 bản mới nhất chính chủ Microsoft (gồm Home / Pro / Education), tải dở thì tải tiếp, tải xong tự đọc ISO và chọn bản **Pro**. Bấm Tạo Windows ISO khi chưa có ISO cũng tự tải rồi build luôn.
- **Tự thêm driver Intel RST** (Core đời 8 → Core Ultra Series 3) **+ Wi-Fi Intel** bản mới nhất vào ISO - bật sẵn, không cần chọn gì (dùng lại bản đã tải trong 14 ngày).
- **Tự kết nối Wi-Fi** đang dùng trên máy này sau khi cài Win (để Win AIO tự cài phần mềm ngay).
- Chọn nhanh phần mềm theo **Hồ sơ cài đặt** (⭐ Máy văn phòng, Máy kế toán, Máy game...).
- Kiểm tra ổ đĩa còn đủ chỗ trước khi build; theo dõi Win11 Builder build xong → báo trong Nhật ký + thanh dưới, tự mở thư mục chứa ISO.
- Thiết lập ISO: chọn ngôn ngữ ISO khi tải, bật/tắt tự mở thư mục khi xong.

# Win AIO by Duy Anh v6.7

- Tab mới **🛠️ Custom ISO** (dưới Kho bộ cài WIN): tạo bộ cài Windows riêng với giao diện 3 cột
  - **Tuỳ chỉnh Windows** (29 mục: .NET 3.5, tắt BitLocker tự mã hóa, chuột phải kiểu Win 10, tiện ích chuột phải, tắt quảng cáo, Num Lock...)
  - **Gỡ bloatware** (37 app, nhãn An toàn / Nên giữ / Tùy chọn, lọc theo nhóm)
  - **Tích hợp phần mềm** chọn từ tab Cài phần mềm WIN: Win AIO được đưa vào `C:\WinAIO` trong bộ cài, lần đăng nhập đầu tự mở, chờ có mạng rồi cài các phần mềm đã chọn.
  - Chọn ISO, phiên bản (tự đọc từ ISO), kiểu nén, múi giờ, Thiết lập ISO (tên máy, tài khoản, mật khẩu, bỏ TPM / tài khoản Microsoft, nơi lưu ISO).
  - Bấm **💿 Tạo Windows ISO**: Win11 Builder nhúng sẵn mở bằng quyền Admin, đọc ISO xong tự build.
- Win11 Builder nhúng sẵn lên **v1.17**: thêm chế độ `--autobuild` và chỉ giữ 1 phiên bản Windows đã chọn.

# Win AIO by Duy Anh v6.6

- Nút **Hoàng Phát 360 - Tool so sánh giá** đổi tên thành **HP360 - Tool so sánh giá**.
- Anhdv Boot: nút 🌐 mở link Anhdv Boot trên Google Drive.

# Win AIO by Duy Anh v6.5

- NSFW Image Studio: file cài nhúng trong tool lên bản **v4.8**.
- Công cụ USB boot & cài Win: **WinPE AVL** đổi tên thành **AVL WinPE**, hiện key `AVLWinPE20261210` (bấm vào key để copy).
- Nhóm TIỆN ÍCH: thêm nút **Hoàng Phát 360 - Tool so sánh giá** (Quét Giá iPhone, bản portable, luôn tải bản mới nhất trên GitHub).

# Win AIO by Duy Anh v6.4

Bản lớn gộp các thay đổi từ v6.0 đến v6.4:

- **Cài phần mềm WIN** chia thành các tab nhỏ (Văn phòng · Internet & Liên lạc · Video · Ảnh · AI · Tiện ích & Hệ thống · Active & Kho), Admin sửa / sắp xếp / chuyển nhóm giữa các tab.
- 4 cột nhãn thẳng hàng: **Trên máy** · **Update** (bấm 🔄 Kiểm tra update để so với bản mới nhất) · **GPU** · **Nguồn tải**.
- **Thanh trượt cỡ nút** 50–200%, bấm 💾 Lưu để nhớ cỡ nút riêng cho từng máy.
- Nhiều phần mềm mới: MChat, RustDesk, Manga Downloader (link MediaFire), CIT-PDF portable, CapCut, Dịch Book & Sub, HardSub OCR, MKVToolNix, PotPlayer, EasyDrv7, Internet Download Manager, AI FaceSwap, StabilityMatrix, pyVideoTrans, Concat, CapCap, ViFast TTS, Dịch Manga, Patchy, PhotoCraft, PDFCraft...
- Nhóm **POWERSHELL**: 4 nút tự đặt tên và nhập lệnh PowerShell, bấm là mở cửa sổ chạy lệnh.
- **Hỗ trợ từ xa**: thêm RustDesk và nút Bật màn hình đen máy khách (Maintenance Curtain).
- **Công cụ USB boot & cài Win**: thêm WinPE AVL 26H2 (tải ISO mới nhất, kiểm tra sha256), Win11 Builder v1.16 nhúng sẵn; Ventoy luôn lấy bản mới nhất. 6 ô nằm 1 hàng.
- Kho Driver IRST (4 bản Intel RST) + driver Wi-Fi Intel.
- NSFW Image Studio v4.5.1 nhúng sẵn trong tool.
- **Thiết lập Windows** gộp Dọn rác và Sao lưu; thêm Hiện file ẩn, Num Lock khi khởi động, các mục menu chuột phải (Take Ownership, CMD/PowerShell Admin tại đây, Copy/Move to Folder...).
- Gộp Test máy WIN · MAC; bỏ Hàng đợi; Nhật ký cao hơn, có nút ✕ thu gọn; logo robot viền LED xanh.
- App Microsoft Store cài xong tự tạo lối tắt Desktop và mở app.
- Tool có sẵn danh sách nút và bố cục của Duy Anh: lần đầu mở bản này sẽ chép config.json + winaio.db mới vào thư mục Data (file cũ giữ lại đuôi .truoc_khi_chep.bak).

# Nhật ký thay đổi

## v5.19
- Mục KHÁC: thêm nút 📝 Ghi chú (trên Nhật ký) - mở file Excel ghi chú nhúng sẵn trong tool bằng Excel trên máy; file đã khóa bằng mật khẩu Office, ai có mật khẩu mới xem được.

## v5.18
- Cài phần mềm MAC: bỏ các tab Adobe Photoshop, Illustrator, Lightroom, Premiere, AutoCAD - chỉ còn tab MS Office for macOS.

## v5.17
- Cài phần mềm MAC: thêm tab Adobe Photoshop, Illustrator, Lightroom, Premiere, AutoCAD - link tải chính chủ Adobe/Autodesk, dùng thử, yêu cầu hệ thống + bảng phiên bản tương thích theo macOS.

## v5.16
- Tiện ích cài Win dạo: sửa tự nhập mật khẩu - điền thẳng mật khẩu vào ô nhập của tool rồi bấm nút "✅ OK" (tool dùng giao diện AutoIt, bản trước không nhận ra ô nhập và nút OK).

## v5.15
- Tiện ích cài Win dạo: mở tool xong tự tìm hộp nhập mật khẩu (kể cả cửa sổ con), điền mật khẩu rồi bấm nút OK để vào thẳng tool (không thấy nút OK thì nhấn Enter); kết quả ghi vào nhật ký.
- Nhật ký: nút "🧹 Xóa nhật ký cũ" (không cần Admin) - chọn xóa cũ giữ lại hôm nay, hoặc xóa sạch tất cả.
- Bỏ tab Web.
- Nhóm UNINSTALLER TOOL: thêm nút Office Macro Cleaner (Yansuo, bản Portable mới nhất từ Codeberg, tự giải nén mật khẩu 123 rồi mở).

## v5.14
- Kho Firmware iOS: thêm thẻ "iTunes (64-bit)" - nút Tải & cài iTunes luôn lấy bản 64-bit mới nhất từ Apple (đã có đúng bản thì dùng lại) rồi mở bộ cài.
- Nhóm UNINSTALLER TOOL: bỏ nút 360 Total Security Remover và WPS Office Utility & Cleaner; thêm nút Total Cleaner (Google Drive, tự giải nén mật khẩu 123 rồi mở).
- File .zip có mật khẩu giờ giải nén bằng 7-Zip / WinRAR (máy chưa có thì tự cài 7-Zip).
- Tiện ích cài Win dạo: tải bản mới nhất, mở tool xong tự nhập mật khẩu và bấm Enter.

## v5.13
- Thanh bên: mục CÀI ĐẶT chia 3 nhóm:
  + WINDOWS: Cài phần mềm WIN (đổi tên từ Cài phần mềm) · Kho bộ cài WIN
  + MACOS: Cài phần mềm MAC (đổi tên từ Kho phần mềm Mac) · Kho bộ cài MAC
  + iOS: Kho Firmware iOS
- Nhóm ACTIVE: thêm nút "MS Office MacOS" (chưa có link - Admin bấm ✎ để thêm).

## v5.12
- Thêm tab "Kho phần mềm Mac" (dưới Kho bộ cài MAC), thẻ con "MS Office for macOS": bộ cài Office cho Mac chính chủ Microsoft, mỗi bản ghi rõ dùng cho macOS nào:
  + Mới nhất (Microsoft 365 / Office 2024 / 2021): macOS 14 Sonoma trở lên - có thêm từng app Word, Excel, PowerPoint, Outlook, OneNote
  + 16.101: macOS 13 Ventura · 16.88: macOS 12 Monterey · 16.77: macOS 11 Big Sur · 16.66: macOS 10.15 Catalina · 16.54: macOS 10.14 Mojave · 16.43: macOS 10.13 High Sierra
  + Mỗi bản có nút tải bộ Office và bộ Office + Teams (lưu vào Data\Kho Mac\MS Office để chép sang Mac), nút 📋 chép link để mở bằng Safari trên Mac.
  + Cần tài khoản Microsoft 365 hoặc key Office bản quyền để kích hoạt.

## v5.11
- Tối ưu chạy ổn định và nhanh hơn:
  + Mở tool: đọc thông tin máy chạy song song với kiểm tra mạng (máy mất mạng không phải chờ thêm ~6 giây mới hiện thông tin máy).
  + Lệnh chạy quá thời gian hoặc máy thiếu chương trình (winget, PowerShell...) không còn làm hỏng chức năng đang chạy, chỉ báo lỗi rõ ràng; lệnh lỡ hỏi Y/N không còn treo.
  + PowerShell gọi theo đường dẫn đầy đủ trong Windows (máy có PATH bị hỏng vẫn chạy).
  + Trang Nguồn & Ổ USB: chỉ quét lại ổ khi cắm / rút ổ hoặc sau 30 giây (trước đây mở PowerShell 6 giây / lần) - nhẹ máy hơn hẳn; nút ⟳ Làm mới vẫn quét ngay.
  + Vòng cập nhật trạng thái không bị dồn lệnh khi máy đang bận.
  + Dữ liệu (SQLite) ghi nhanh hơn trên USB / ổ chậm.
  + Sửa cảnh báo cú pháp có thể thành lỗi ở Python bản mới.

## v5.10
- Cài phần mềm: vị trí nhóm cố định theo hình mẫu (5 cột, kiểu Tự vừa màn hình):
  + Cột 1: MICROSOFT OFFICE · ARTCRAFT OFFICE · OFFICE · VĂN PHÒNG - PDF · BỘ GÕ TIẾNG VIỆT
  + Cột 2: TRÌNH DUYỆT WEB · HỖ TRỢ TỪ XA · NHẮN TIN - HỌP
  + Cột 3: ĐA PHƯƠNG TIỆN · TTS & SUB · UNINSTALLER TOOL
  + Cột 4: GIẢ LẬP ANDROID · LẬP TRÌNH · THƯ VIỆN HỆ THỐNG
  + Cột 5: NÉN - GIẢI NÉN · TIỆN ÍCH · ACTIVE · KHO PHẦN MỀM (2 nhóm cuối chỉ hiện khi đăng nhập đầy đủ)
- GitHub chỉ giữ bản mới nhất: mỗi lần phát hành bản mới, các bản cũ tự bị xóa.

## v5.9
- Bắt buộc dùng bản mới nhất: nhập đúng mật khẩu xong, tool luôn kiểm tra bản mới trên GitHub. Có bản mới thì tự tải, thay file exe và mở lại - chưa cập nhật xong thì không vào được tool (khóa cả phía chương trình). Không kiểm tra được (mất mạng) thì báo và có nút Thử lại.
- Kiểm tra bản mới có đường dự phòng khi API GitHub chặn (quá 60 lần / giờ trên 1 mạng): đọc thẳng trang Releases.

## v5.8
- Đăng nhập 2 mức:
  + Mật khẩu thường: vào tool nhưng ẩn nhóm ACTIVE và KHO PHẦN MỀM ở tab Cài phần mềm (ẩn từ phía chương trình, không chỉ giấu trên giao diện); không xuất / nhập / khôi phục danh sách nút.
  + Mật khẩu đầy đủ: mở full, thấy mọi nhóm.
  + Đang ở mức thường mà mở 🔒 Admin hoặc tab Cài đặt bằng mật khẩu đầy đủ thì tool chuyển sang mức đầy đủ và hiện luôn 2 nhóm bị ẩn.

## v5.7
- Mở tool phải nhập mật khẩu Admin (không có gợi ý mật khẩu). Nhập sai báo "Mật khẩu không đúng"; chưa đăng nhập thì mọi chức năng của tool đều bị khóa.
- Đăng nhập xong tool tự kiểm tra bản mới trên GitHub: có bản mới là tự tải, thay file exe và mở lại luôn (dữ liệu Data giữ nguyên).
- Vào tab Cài đặt luôn hỏi lại mật khẩu Admin (cùng mật khẩu lúc mở tool).
- Bỏ mục đổi mật khẩu trong Cài đặt; máy đã đổi mật khẩu ở bản cũ được đưa về mật khẩu mặc định.

## v5.6
- Đổi tên tab "Bảo trì Windows" thành "Thiết lập Windows" (nội dung giữ nguyên).

## v5.5
- Test máy MAC › Cách dùng trên máy Mac: thêm cách mở SoiMac bằng web https://laocuumon1982-cpu.github.io/SoiMac/ (nút 📋 Chép link, 🌐 Mở thử); cách mở từ USB vẫn giữ (không cần mạng).

## v5.4
- Đổi tên tab "Test máy" thành "Test máy WIN".
- Thêm tab "Test máy MAC" với SoiMac - trang kiểm tra Mac cũ trước khi mua (5 bước: chọn máy theo đời kèm lỗi hay gặp · kiểm tra ngoài, iCloud, MDM · lệnh Terminal · test màn hình, bàn phím, trackpad, loa, camera / mic · kết quả % và báo cáo):
  + Chép SoiMac.html ra USB bằng 1 nút (tự tìm USB / ổ rời), hoặc chọn thư mục khác.
  + Xem trước SoiMac trên máy Windows.
  + Hướng dẫn mở trên Mac bằng Safari (không cần cài, không cần mạng).

## v5.3
- Cài phần mềm: bỏ nút WPS Office. Tách nhóm văn phòng thành 4 nhóm, thứ tự trên xuống:
  + MICROSOFT OFFICE: MS Office, Tiện ích văn phòng
  + ARTCRAFT OFFICE: WordCraft, GridCraft, DeckCraft
  + OFFICE: LibreOffice, OnlyOffice (đổi tên từ ONLYOFFICE)
  + VĂN PHÒNG - PDF: Foxit PDF Reader, Sumatra PDF, Notepad++
  Máy đang dùng bản cũ tự đổi theo khi mở bản mới (các nút khác giữ nguyên).

## v5.2
- Bỏ tab Claude (mục Khác). Phiên đăng nhập Claude mà bản 5.0 / 5.1 đã tạo trên máy (%LOCALAPPDATA%\WinAIO\Claude) được tự xóa khi mở bản này.

## v5.1
- Tab Claude: bỏ nút "Xem gói & mức dùng". Cửa sổ Claude giờ ưu tiên mở bằng Google Chrome (chế độ ứng dụng, không thanh địa chỉ), máy không có Chrome thì dùng Microsoft Edge; mỗi trình duyệt một hồ sơ riêng trong %LOCALAPPDATA%\WinAIO\Claude, không đụng tới Chrome / Edge đang dùng. Đăng xuất & xóa phiên đóng được cả cửa sổ Chrome lẫn Edge của tool.

## v5.0
- Mục Khác: thêm tab 🤖 Claude
  + Mở app Claude: mở app Claude máy tính (đang chạy thì đưa lên trước), dùng đúng tài khoản đang đăng nhập trong app. Máy chưa cài thì mở trang tải claude.ai/download.
  + Cửa sổ Claude: mở claude.ai trong cửa sổ riêng (Microsoft Edge chế độ ứng dụng). Đăng nhập 1 lần, lần sau tự vào.
  + Gói & mức sử dụng: mở thẳng trang Usage của Claude (gói đang dùng, mức đã dùng).
  + Đăng xuất & xóa phiên: đóng cửa sổ Claude của tool, xóa sạch phiên đăng nhập trên máy đó.
  + Riêng tư: phiên đăng nhập chỉ lưu trên máy đó (%LOCALAPPDATA%\WinAIO\Claude), không nằm trong thư mục Data, không lên GitHub, không vào file sao lưu của tool. Tool không lưu tài khoản, mật khẩu hay dự án.
  + App Claude và cửa sổ Claude được mở bằng quyền người dùng thường (dù tool đang chạy quyền Admin) để đăng nhập, kéo thả file bình thường.

## v4.9
- Kho bộ cài WIN: xếp lại 4 công cụ từ trái qua phải: Ventoy · Rufus · AVL Win Master · Anhdv Boot.
- Thông tin & khởi động › Lưu trữ: ổ nào đang bị KHÓA BitLocker hiện cảnh báo đỏ (khung cảnh báo + dòng ổ màu đỏ "ĐANG KHÓA BITLOCKER"); ổ mã hóa BitLocker đang mở khóa có biểu tượng 🔐.

## v4.8
- Bỏ giao diện Robot AI, chỉ giữ giao diện Mặc định · Sáng (bỏ luôn nút ◐ Giao diện; máy đang dùng Robot AI tự về giao diện Sáng).
- Khởi động đặc biệt: nút "Chọn ổ khởi động" đổi biểu tượng thành USB.
- Bảo trì Windows › Tiện ích nhanh: bỏ nhóm "Microsoft Defender" (các chức năng Defender vẫn ở thẻ Defender).
- Kho bộ cài WIN: làm lại thành 1 thẻ "Công cụ USB boot & cài Win" gồm 4 ô gọn: Rufus · AVL Win Master · Anhdv Boot · Ventoy. Mỗi ô có mô tả ngắn, nhãn (Miễn phí / 🔑 Cần KEY bản quyền / ⚠ Format phân vùng cài), nút 🌐 trang chủ và nút Tải & mở. Ô Ventoy bấm "Tạo USB Ventoy" mới mở phần chọn USB / cài Ventoy / chép ISO.

## v4.7
- Giao diện mới "Robot AI" (máy móc · robot · AI), là giao diện mặc định: nền thép tối có lưới mạch, khung HUD có vạch góc phát sáng, nút kim loại góc vát, nút chính màu xanh năng lượng, chữ kiểu máy (Bahnschrift / Consolas), logo lục giác. Nút "◐ Giao diện" chọn Robot AI hoặc Mặc định · Sáng (giữ nguyên như cũ); bỏ các giao diện Mặc định · Tối, Giao diện 01.
- Gộp 3 tab Quản lý, Tiện ích Windows, Sửa lỗi & thiết lập thành 1 tab "Bảo trì Windows", chia 2 nhóm thẻ con:
  + WINDOWS: Tiện ích nhanh · Sửa lỗi & thiết lập · Chạy cùng Win · Driver · Defender
  + PHẦN MỀM: Gỡ tận gốc · MS Store · Cập nhật app (vẫn hiện số app có bản mới)
- Đổi tên "Kho iOS" thành "Kho Firmware iOS".
- Kho bộ cài WIN: thêm ghi chú 🔑 "Cần KEY bản quyền" cho Anhdv Boot Tool (Premium) và AVL Win Master.

## v4.6
- Kho bộ cài WIN: thêm thẻ Anhdv Boot Tool. Mỗi lần bấm "Tải & mở", tool hỏi máy chủ cập nhật của chính Anhdv (api.anhdv.top) lấy số bản mới nhất (hiện 26.5.3), tải đúng file AnhdvBootTool.exe bản đó vào Data\Tools\AnhdvBootTool, kiểm tra sha256 rồi mở bằng quyền Admin. Bản cũ tự xóa; đã có bản mới nhất thì mở luôn không tải lại.

## v4.5
- Kho bộ cài WIN: AVL Win Master. Kho bộ cài MAC: macUSB, Apple Configurator 2.

## v4.4
- Transub-Player: tải bản portable (.zip) thay bộ cài; tự mở đúng exe chính của bản portable.

## v4.3
- Giao diện 01: tab Thông tin & khởi động làm lại theo hình mẫu (thẻ màu riêng, hình minh họa 3D, icon Mở nhanh có ô màu).

## v4.2
- Thêm "Giao diện 01" (Navy / Xanh trắng: kính mờ, viền neon, icon 3D); nút ◐ Giao diện chọn giữa Mặc định và Giao diện 01.

## v4.1
- Bộ nút mặc định + tab Web mặc định theo file sao lưu mới của Duy Anh (24/11/2026 22:24).

## v4.0
- Nhóm TTS & SUB: CIT Voice Studio, Subtitle Translator, LaziBook, VieNeu-TTS.

## v3.9
- Nút Transub-Player (nhóm Đa phương tiện).

## v3.8
- Bộ nút mặc định + tab Web mặc định theo file sao lưu mới của Duy Anh (24/11/2026 17:18).

## v3.7
- Bộ nút mặc định + tab Web mặc định theo file sao lưu của Duy Anh (24/11/2026).

## v3.6
- HiBit Uninstaller về nhóm UNINSTALLER TOOL; 3uTools chuyển sang tab Kho iOS.

## v3.5
- Nút 3uTools (64-bit) luôn lấy bản mới nhất trên 3u.com; nguồn page:.

## v3.4
- Sửa: nút WPS Utility / 360 Remover giải nén được file rar có mật khẩu.

## v3.3
- Nút WPS Utility / 360 Remover lấy file .rar trong kho Codeberg; tự giải nén .rar / .7z.

## v3.2
- Nhóm UNINSTALLER TOOL (WPS Utility, 360 Remover, 360 Security Uninstaller, Avast Clear); nút PicView tự đặt làm trình xem ảnh mặc định; nguồn codeberg:.

## v3.1
- Nút Tiện ích văn phòng (luôn tải bản mới nhất).

## v3.0
- MS Office: Office 365 đủ biến thể, ODT mới nhất, Gỡ Office tận gốc, Bản quyền Office / Windows (key, điện thoại, OEM, đổi Volume, dọn crack), Thiết lập Office cho văn bản Việt Nam.

## v2.9
- Vòng GPU (VRAM đang dùng) thay vòng nhiệt độ CPU; nút Tải & mở Rufus trong Kho bộ cài WIN.

## v2.8
- Kho driver IRST, bộ font chữ đầy đủ gắn sẵn, nút Tiện ích cài Win dạo (bản mới nhất), đổi tên Kho bộ cài MAC.

## v2.7
- Đổi tên Kho bộ cài WIN; thêm Kho bộ cài Mac (bộ cài macOS từ máy chủ Apple) và Kho iOS (IPSW theo ipsw.me).

## v2.6
- Sửa lỗi Windows 1 chạm, Dọn Win 11, Thiết lập máy mới, font tiếng Việt, hồ sơ cài đặt, chuyển phần mềm sang Win mới, USB boot Ventoy, Driver, nhiệt độ CPU, test hiệu năng; tối ưu tốc độ giao diện.

## v2.5
- Quản lý › Cập nhật app: kiểm tra & cập nhật phần mềm đã cài qua winget, số báo trên menu.

## v2.4.2
- Cài mới: nhóm CRACK với 3 nút trống; cập nhật không xóa link đã gắn trong nút.

## v2.4.1
- Tab Web mặc định 12 nút trống để tự gắn link.

## v2.4
- Tab Web: nút mở trang web hay dùng, Admin thêm / sửa / xóa / đổi chỗ.

## v2.3.2
- Kho ISO Win: thêm lại các nút mở trang massgrave.dev theo từng bản Windows.

## v2.3.1
- Kho ISO Win: chọn bản rồi tải thẳng trong tool (link gốc Microsoft, có %, tải tiếp), lấy link cho IDM.

## v2.3
- Tab Kho ISO Win (massgrave.dev + Microsoft), kiểm tra SHA-256 ISO; thêm ONLYOFFICE.

## v2.2.2
- Danh sách mặc định theo cách đã sắp (5 cột); nhóm Tự thêm (IDM, Adobe Reader); xóa nguồn link crack.

## v2.2.1
- Tự vừa màn hình: nút ◀ ▲ ▼ ▶ di chuyển nhóm đủ 4 hướng, chính xác; giữ nguyên cách chia cột đã sắp.

## v2.2
- Kéo thả nhóm và nút phần mềm trong tab Cài phần mềm (Admin).

## v2.1.9
- Nhóm ArtCraft Office Portable, WhatsApp, CIT Voice Studio, Subtitle Translator; nguồn github: luôn bản mới nhất; winget hỗ trợ ID Microsoft Store.

## v2.1.8
- Đổi mật khẩu Admin mặc định; thêm YouTube Downloader Pro; dọn ghi chú cũ.

## v2.1.7
- winget tải nhanh hơn (wininet, chỉ kho winget); mở tool tự kiểm tra / tự sửa ID winget, nhãn ID LỖI; tải lỗi tự làm mới kho và thử lại.

## v2.1.6
- 15 phần mềm chuyển sang winget, sửa ID AnyDesk; nhóm Kho phần mềm (Fshare, Google Drive); test màn hình toàn màn hình thật.

## v2.1.5
- Sửa lỗi cài Zalo PC (link cũ chết) -> cài bằng winget; báo lỗi mạng dễ hiểu; tự kiểm tra link tải khi build.

## v2.1.4
- Mở tool phóng to toàn màn hình, nhóm Hệ thống lên đầu menu; nút Cài phần mềm / Tiện ích tự to ra vừa khung.

## v2.1.3
- Thông tin & khởi động tự phóng to cho đầy màn hình; bảng đèn trạng thái to, không bị cắt chữ.

## v2.1.2
- Thông tin & khởi động vừa 1 màn hình; nút Cài phần mềm thoáng hơn; cột trái không phải kéo.

## v2.1.1
- Kiểu xếp "Tự vừa màn hình": nút nhỏ gọn, không phải kéo lên xuống (Cài phần mềm, Tiện ích Windows).

## v2.1
- Trang Quản lý (khởi động, gỡ tận gốc, MS Store, Defender), Dọn dẹp (rác, phân tích ổ, CapCut, macro Excel, metadata ảnh), Sao lưu (thư mục người dùng, Zalo, Zalo nhiều tài khoản, trình duyệt); xóa mũi tên shortcut; nhóm Mạng; menu gọn; tự sắp xếp nhóm.

## v2.0.2
- Sửa lỗi "invalid originating onefile parent process" sau khi tự cập nhật.

## v2.0
- Khởi động đặc biệt (BIOS, chọn ổ khởi động 1 lần, Safe Mode, Recovery); test sức khỏe ổ cứng (SMART).

## v1.9
- Tab Test máy (màn hình, cảm ứng, bàn phím, loa, micro, trackpad, webcam, pin) + phiếu kiểm tra; cập nhật từ repo WIN-AIO-SHARE.

## v1.8.1
- Sửa lỗi danh sách ổ không hiện ở v1.8 (CLIXML của PowerShell).

## v1.8
- Nhóm Microsoft Defender (bật/tắt Real-time Protection), menu chuột phải kiểu cũ / Win 11; bỏ nút Nguồn hiệu suất cao.

## v1.7
- Thanh % tải về và % cài đặt riêng; % hiện ngay trên nút đang chạy.

## v1.6
- Sắp xếp lại tab Tiện ích Windows (thẻ nhóm, nút đều 2 cột); tab Cài phần mềm nút gọn hơn.

## v1.5
- Tự kiểm tra và cập nhật winget khi mở tool (chạy ngầm); tab Hệ thống làm lại với đồng hồ CPU/RAM trực tiếp.

## v1.4
- Tự chạy lại winget khi lỗi 0x8A150002 (winget cũ), giải thích mã lỗi winget.
- Kiểu xếp Lưới (mặc định): di chuyển nhóm ◀ ▶ ▲ ▼ theo ô lưới; vẫn giữ kiểu Cột dọc.

## v1.3
- Nhóm xếp theo cột dọc (2-6 cột), Admin đổi vị trí nhóm ◀ ▲ ▼ ▶ và vị trí nút ▲▼; danh sách mặc định mới.

## v1.2
- Nút "MS Office": cài / gỡ Office 2016-2024 / 365 bằng ODT chính chủ (Online hoặc Offline), ghim Desktop, nhập key Office.

## v1.1
- Gộp Power & USB Eject (tab "Nguồn & Ổ USB"), thông tin máy chi tiết, 1 file exe (Data chỉ tạo khi cần), nút Cập nhật từ GitHub, dự phòng trình duyệt khi thiếu WebView2.

## v1.0 (bản thử)
- Giao diện kiểu PikPak Auto Save, tab Hệ thống / Cài phần mềm / Tiện ích Windows / Nhật ký / Cài đặt.
- Mở tool không cần mật khẩu; mật khẩu Admin mở nút ✎ sửa tên nút, đổi nguồn app, thêm / xóa nút và nhóm.
