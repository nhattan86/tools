<p align="center"><img src="docs/media/vi-active.svg" alt="Tiếng Việt" height="40"> <a href="README.en.md"><img src="docs/media/en.svg" alt="English" height="40"></a></p>

[![Tools Studio · Xem video 30 giây](docs/media/cover.svg)](docs/media/demo.mp4)

<p align="center"><a href="docs/media/demo.mp4">Video giới thiệu 30 giây</a> · <a href="docs/updates.md">Cập nhật có chữ ký</a></p>

# Tools Studio

Bạn chỉ cần lấy ba trang từ một tập PDF? Mở **split.exe**, thả tệp vào cửa sổ, gõ `4,1-2` và lưu. Bản mới sẽ có trang 4, 1, 2 theo đúng thứ tự đó. Nếu muốn tìm một công cụ khác, mở **Studio.exe** và gõ tên tác vụ bằng tiếng Việt hoặc tiếng Anh.

<p align="center"><img width="900" src="docs/media/pages.png" alt="Chọn trang 1, 3, 4 và 5 từ sáu hình thu nhỏ trong công cụ Tách trang PDF"></p>

## Chạy trên Windows x64

**Bản xem trước 0.1.0.** Nhánh này cung cấp mã nguồn và video. Bộ cài có thể dựng tại máy theo hướng dẫn bên dưới. Hiện chưa có bản phát hành công khai đã ký.

- **Có bộ ZIP** — Giải nén toàn bộ vào một thư mục mới. Chạy `Install.exe` để thêm Studio và 13 lối mở vào Start cho tài khoản Windows hiện tại. Để chạy trực tiếp, mở `Studio.exe` hoặc một EXE trong bảng. Giữ nguyên thư mục `_internal` và các tệp đi kèm.
- **Có mã nguồn** — Dùng Python 3.11 x64 trên Windows 10 hoặc 11. Mở PowerShell trong thư mục dự án và chạy các lệnh sau.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launch.py
```

Mở riêng một tiện ích bằng cách thêm tên EXE bỏ phần mở rộng, ví dụ `.\.venv\Scripts\python.exe launch.py split`. Các script Python cũ ở thư mục gốc được giữ để đối chiếu. Ứng dụng mới bắt đầu từ `launch.py`.

## Chọn đúng công cụ

| Mở trực tiếp | Công việc | Mẹo sử dụng |
| --- | --- | --- |
| `pdfimages.exe` | PDF sang ảnh | Chọn trang, DPI và PNG hoặc JPEG. Để trống ô trang để xuất toàn bộ. |
| `imgpdf.exe` | Ảnh sang PDF | Chọn nhiều ảnh và kéo để đổi thứ tự trước khi lưu. |
| `split.exe` | Tách PDF | Chọn hình thu nhỏ hoặc nhập dải trang. Để trống sẽ lấy tất cả. |
| `compress.exe` | Nén PDF | So sánh số byte trước và sau. Nếu tệp đã tối ưu, kích thước có thể giữ nguyên. |
| `convert.exe` | Đổi định dạng ảnh | Chọn PNG, JPEG, WebP, BMP hoặc TIFF. JPEG không giữ nền trong suốt. |
| `blur.exe` | Làm mờ ảnh | Kéo để chọn từng vùng. Chọn màu đặc khi cần che kín. |
| `cutout.exe` | Tách nền | Xuất PNG trong suốt. Lần đầu cần xác nhận tải mô hình U²-Net nhỏ khoảng 4,6 MB. |
| `mask.exe` | Che vùng video | Vùng cố định suốt video, giữ âm thanh. Kiểm tra lại nếu vật thể di chuyển. |
| `frames.exe` | Trích khung hình | Chọn video hoặc webcam và khoảng cách giữa hai ảnh tính bằng giây. |
| `camera.exe` | Ghi webcam | Chọn số camera và tốc độ khung hình. Dừng để hoàn tất MP4. |
| `screen.exe` | Quay màn hình | Khoanh vùng trên sơ đồ màn hình chính hoặc chọn toàn màn hình chính. Mic và âm thanh hệ thống bật riêng. |
| `download.exe` | Tải video | Chỉ dùng liên kết HTTPS YouTube hoặc Facebook mà bạn có quyền tải. Danh sách phát cần bật riêng. |
| `password.exe` | Tạo mật khẩu | Chọn độ dài và nhóm ký tự. Chỉ sao chép khi cần vì lịch sử clipboard có thể giữ nội dung. |

## Không gian làm việc

<p align="center"><img width="49%" src="docs/media/studio.png" alt="Studio ở chế độ tối"> <img width="49%" src="docs/media/light.png" alt="Studio ở chế độ sáng"></p>

Chọn giao diện sáng, tối hoặc theo Windows. Trong **Cài đặt**, bạn có thể tắt hiệu ứng kính và chuyển động. Thanh ngôn ngữ có tiếng Việt, Anh, Trung giản thể và phồn thể, Nhật, Hàn, Pháp, Đức, Tây Ban Nha, Bồ Đào Nha, Nga và Ả Rập. Một số thông báo kỹ thuật còn bằng tiếng Anh.

## Dữ liệu và giới hạn

- Tài liệu, ảnh và video được xử lý trên máy. Tách nền cần tải mô hình ở lần đầu. Chức năng tải video và kiểm tra bản phát hành cần mạng. Lịch sử tải tùy chọn chỉ lưu tên miền và ngày tại máy.
- Làm mờ không bảo đảm giấu được thông tin nhạy cảm. Hãy dùng màu đặc, xem lại toàn bộ kết quả và kiểm tra cả âm thanh trước khi chia sẻ.
- Nếu webcam hoặc âm thanh không hoạt động, kiểm tra quyền Windows và thiết bị mặc định. Âm thanh hệ thống cần thiết bị WASAPI loopback. Một số video yêu cầu đăng nhập, xác minh hoặc chỉ có HLS/DASH sẽ không tải được.
- Bản này chưa có khóa tin cậy để nhận OTA. Ứng dụng từ chối cập nhật khi thiếu khóa. Xem [quy trình ký và kiểm tra bản cập nhật](docs/updates.md).

## Kiểm thử và đóng gói

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe launch.py --smoke-test
.\packaging\build.ps1
```

Quy trình đóng gói dùng PyInstaller và trình biên dịch C# của .NET Framework trên Windows. Kết quả nằm ở `dist/ToolsStudio-0.1.0-windows-x64.zip`. Bản dựng sẽ dừng nếu tệp ZIP đích đã tồn tại. Kiểm thử tự động dùng dữ liệu mẫu và thiết bị giả lập. Trước khi phân phối, kiểm tra trên máy Windows sạch, thử thiết bị thực, rà giấy phép phụ thuộc và ký bộ cài.
