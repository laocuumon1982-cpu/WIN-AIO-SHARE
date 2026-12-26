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
