<p align="center"><img src="docs/media/vi-active.svg" alt="Tiếng Việt" height="40"> <a href="README.en.md"><img src="docs/media/en.svg" alt="English" height="40"></a></p>

[![Tools Studio · Xem video 30 giây](docs/media/cover.svg)](docs/media/demo.mp4)

<p align="center"><a href="docs/media/demo.mp4">Video giới thiệu 30 giây</a> · <a href="docs/updates.md">Cập nhật có chữ ký</a></p>

# Tools Studio 2.0

**24 tiện ích cho Windows x64, dùng chung một bộ cài.** Mở `Studio.exe` để tìm theo tên, hoặc chạy thẳng từng tiện ích. Ví dụ, để gửi ba bản PDF thành một tệp, mở `merge.exe`, kéo các tài liệu vào cửa sổ, xếp lại thứ tự và bấm **Bắt đầu**.

<p align="center"><img width="860" src="docs/media/pages.png" alt="Ba tài liệu đã được xếp thứ tự trong cửa sổ Ghép PDF"></p>

## Bắt đầu

**Có bản ZIP** — Giải nén toàn bộ vào thư mục mới. Chạy `Install.exe` để tạo lối mở trong Start cho tài khoản hiện tại. Cũng có thể chạy trực tiếp trong thư mục giải nén. Giữ nguyên `_internal` và các tệp đi kèm. Bản 2.0 bỏ chức năng tải video từ mạng. Khi nâng cấp bằng bộ cài, lối mở cũ của chức năng này được vô hiệu hóa.

**Chạy từ mã nguồn** — Dùng Python 3.11 x64 trên Windows 10 hoặc 11. Mở PowerShell tại thư mục dự án.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launch.py
```

Để mở riêng một công cụ, thêm tên không có đuôi EXE, ví dụ `.\.venv\Scripts\python.exe launch.py qr`. Các script cũ ở thư mục gốc chỉ dùng để tham khảo.

### Cần cài gì thêm?

- **OCR** cần [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) cùng dữ liệu `vie` và `eng`. Thêm chương trình vào PATH hoặc đặt `TESSERACT_EXE` thành đường dẫn tuyệt đối đến `tesseract.exe`. Kiểm tra bằng `tesseract --list-langs`.
- **Xuất MP4** khi nén, che vùng, quay webcam hoặc màn hình cần [FFmpeg](https://ffmpeg.org/download.html) có libx264 và AAC. Thêm vào PATH hoặc đặt `FFMPEG_EXE` thành đường dẫn tuyệt đối đến `ffmpeg.exe`. Kiểm tra bằng `ffmpeg -version`.
- **Quay hình** cần quyền thiết bị tương ứng. Ghi âm hệ thống cần WASAPI loopback. Chỉ ghi khi có quyền và sự đồng ý cần thiết.

## Chọn công cụ

<p align="center"><img width="49%" src="docs/media/qr.png" alt="Tạo mã QR"> <img width="49%" src="docs/media/clean.png" alt="Loại metadata ảnh"></p>

### PDF & OCR

| EXE | Tác vụ | Cách dùng |
| --- | --- | --- |
| `merge.exe` | Ghép PDF | Thêm từ hai PDF, kéo để xếp thứ tự, rồi chọn tên tệp mới. |
| `split.exe` | Tách trang | Chọn hình thu nhỏ hoặc gõ `4,1-2` để lấy trang 4, 1, 2 theo thứ tự đó. Để trống để lấy tất cả. |
| `pdfimages.exe` | PDF sang ảnh | Chọn trang, DPI và PNG hoặc JPEG. |
| `imgpdf.exe` | Ảnh sang PDF | Kéo ảnh để sắp xếp trước khi lưu. |
| `compress.exe` | Nén PDF | So sánh số byte sau khi tối ưu. Tệp đã tối ưu có thể giữ nguyên kích thước. |
| `ocr.exe` | Nhận dạng chữ | Trích văn bản từ PDF hoặc ảnh ra TXT. Chọn tiếng Việt, Anh hoặc cả hai. Cần Tesseract. |

### Hình ảnh

| EXE | Tác vụ | Cách dùng |
| --- | --- | --- |
| `imgcompress.exe` | Nén ảnh hàng loạt | Chọn chất lượng JPEG. Vùng trong suốt chuyển thành nền trắng. |
| `clean.exe` | Xóa metadata ảnh | Xuất bản sao PNG đã bỏ EXIF và GPS, giữ nguyên tệp gốc. |
| `convert.exe` | Đổi định dạng ảnh | Chọn PNG, JPEG, WebP, BMP hoặc TIFF. |
| `blur.exe` | Làm mờ ảnh | Khoanh nhiều vùng. Dùng màu đặc để che kín. |
| `cutout.exe` | Tách nền | Lưu PNG trong suốt. Lần đầu cần xác nhận tải mô hình U²-Net khoảng 4,6 MB. |
| `picker.exe` | Lấy mã màu | Bấm vào điểm trên ảnh hoặc chọn màu trong hộp thoại để lấy HEX và RGB. |

### Video và ghi hình

| EXE | Tác vụ | Cách dùng |
| --- | --- | --- |
| `videocompress.exe` | Nén video | Đặt dung lượng tối đa theo MB. Nếu mức này quá thấp, hãy tăng giới hạn. |
| `mask.exe` | Che vùng video | Làm mờ hoặc tô màu ở vị trí cố định, giữ âm thanh. Vùng che không bám theo vật thể. |
| `frames.exe` | Trích khung hình | Lưu JPEG theo khoảng thời gian từ tệp hoặc webcam. |
| `camera.exe` | Ghi webcam | Chọn camera và FPS. Bấm Dừng để hoàn tất MP4. |
| `screen.exe` | Quay màn hình | Khoanh vùng hoặc chọn toàn màn hình chính. Mic và âm thanh hệ thống bật riêng. |
| `capture.exe` | Chụp màn hình | Chụp màn hình chính, nhập chú thích rồi bấm vào ảnh để đánh số. Lưu PNG. |

### Tiện ích

| EXE | Tác vụ | Cách dùng |
| --- | --- | --- |
| `qr.exe` | Tạo và đọc QR | Tạo PNG từ văn bản hoặc Wi-Fi. Đọc ảnh QR mà không tự mở liên kết. |
| `rename.exe` | Đổi tên hàng loạt | Dùng mẫu `Photo_{n:03d}`, kiểm tra từng tên mới rồi xác nhận. Thao tác đổi tên tệp gốc. |
| `duplicates.exe` | Tìm tệp trùng | So sánh nội dung bằng SHA-256. Chỉ hiển thị kết quả, không xóa tệp. |
| `docconvert.exe` | Đổi định dạng tài liệu | Trích nội dung chữ từ TXT, Markdown, HTML hoặc DOCX sang TXT hoặc DOCX. Không giữ bố cục phức tạp. |
| `clipboard.exe` | Bộ nhớ tạm | Bấm Thêm để giữ tối đa 20 đoạn văn bản trong RAM. Đóng cửa sổ để bỏ danh sách. |
| `password.exe` | Tạo mật khẩu | Chọn độ dài và nhóm ký tự. Lịch sử clipboard của hệ điều hành có thể lưu nội dung đã sao chép. |

## Giao diện và quyền riêng tư

<p align="center"><img width="49%" src="docs/media/studio.png" alt="Giao diện tối"> <img width="49%" src="docs/media/light.png" alt="Giao diện sáng"></p>

Chọn một trong 12 ngôn ngữ, giao diện sáng, tối hoặc theo Windows. Trong **Cài đặt**, có thể tắt hiệu ứng kính và chuyển động. Một số lỗi kỹ thuật hiển thị bằng tiếng Anh.

Tệp được xử lý trên máy. Tách nền tải mô hình khi được đồng ý. Bản này chưa có khóa gốc OTA sản xuất, nên không nhận bản cập nhật thật. Xem [quy trình cập nhật có chữ ký](docs/updates.md).

**Trước khi chia sẻ**, kiểm tra cả phần chữ trong ảnh và nội dung âm thanh. Xóa EXIF không xóa thông tin nhìn thấy trên ảnh. Ai quét mã QR Wi-Fi đều có thể đọc thông tin đăng nhập. Không đưa mật khẩu vào danh sách clipboard.

## Kiểm thử và đóng gói

Cài FFmpeg trước khi chạy bộ kiểm thử video. Dùng môi trường Python mới để tránh đưa thư viện thừa vào bản dựng. Trình đóng gói cần trình biên dịch C# của .NET Framework.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe launch.py --smoke-test
.\packaging\build.ps1
```

Đầu ra là `dist/ToolsStudio-2.0.0-windows-x64.zip`. Quy trình kiểm tra bộ cài trong thư mục tạm và dừng nếu ZIP đích đã tồn tại. Kiểm thử tự động dùng tệp mẫu và thiết bị mô phỏng.

## Giấy phép

Mã gốc của dự án dùng [Apache-2.0](LICENSE). Xem [NOTICE](NOTICE) và [giấy phép thành phần bên thứ ba](docs/third-party.md). Gói Windows chưa ký số. Trước khi phân phối công khai, cần bảo đảm quyền truy cập mã nguồn tương ứng của các thư viện LGPL và kiểm tra quyền sử dụng codec tại nơi phân phối.
