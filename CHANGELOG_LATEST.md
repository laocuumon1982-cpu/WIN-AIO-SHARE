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
