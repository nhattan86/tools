# Cập nhật Tools Studio trên Windows x64

## Trạng thái

Bản dựng thiếu `studio/root.json` sẽ từ chối kiểm tra cập nhật trước khi gửi yêu cầu mạng. Tiện ích đang cài vẫn dùng được. Để bật OTA lần đầu, người quản lý phát hành cần cung cấp bản cài có root công khai đã xác minh qua kênh tin cậy và phát hành gói đã ký.

## Chuẩn bị GitHub Release ổn định

1. Quản lý khóa root ngoại tuyến và tách khỏi các khóa targets, snapshot, timestamp. Giữ toàn bộ khóa riêng bên ngoài mã nguồn và gói cài. Chỉ đưa metadata root công khai vào `studio/root.json` trong bản PyInstaller. Cập nhật `CURRENT` trong `studio/updates.py` cùng số phiên bản bộ cài.
2. Chọn số phiên bản dạng `1.2.3`, tăng so với bản đã phát hành. Dùng tag `v1.2.3`. Nén **nội dung** thư mục PyInstaller vào `ToolsStudio-1.2.3-windows-x64.zip`. Đặt `ToolsStudio.exe`, EXE tiện ích và thư mục `_internal` ngay tại gốc ZIP. Chạy thử `ToolsStudio.exe --smoke-test` trên Windows x64 sạch. Giới hạn ZIP 2 GiB, giải nén 8 GiB, tối đa 50.000 mục.
3. Tạo `stable.json` UTF-8 tối đa 64 KiB, ví dụ `{"version":"1.2.3","notes":"Cải thiện xem trước PDF."}`. Đưa cả tệp này và ZIP vào targets của TUF với kích thước byte và SHA-256. Ký targets, snapshot rồi timestamp bằng các khóa tương ứng. Tăng phiên bản metadata khi thay đổi, đặt thời hạn và lên lịch ký lại trước khi hết hạn.
4. Với root đặt `consistent_snapshot=false`, đính kèm `targets.json`, `snapshot.json`, `timestamp.json`, `stable.json` và ZIP vào cùng bản phát hành. Khi xoay root, đính kèm đầy đủ chuỗi root mới theo số thứ tự như `2.root.json` và `3.root.json` để máy dùng bản cũ có thể cập nhật. Giữ chuỗi này trên mỗi bản mới. Kiểm tra đủ tệp trước khi đặt bản đó làm Latest.
5. Kiểm tra tải từ [GitHub Releases](https://github.com/nhattan86/tools/releases/latest) khi chưa đăng nhập. Dịch vụ chỉ dùng HTTPS trên đường dẫn phát hành của kho này và máy chủ tải tài sản `release-assets.githubusercontent.com`. Không cần token trên máy người dùng.

## Kiểm tra và kích hoạt

Gọi `check()` trên luồng nền. Kết quả `None` nghĩa là đã ở phiên bản hiện tại. Với bản mới, hiển thị `version`, `size` tính bằng byte và `notes` dạng văn bản thuần. Chỉ gọi `install(release)` sau khi người dùng đồng ý. Dùng lại đối tượng đã hiển thị để phát hiện thay đổi nội dung giữa hai bước. Bắt `UpdateError` để báo lỗi và cho phép tiếp tục dùng bản hiện có.

[python-tuf](https://theupdateframework.readthedocs.io/en/latest/api/tuf.ngclient.updater.html) xác thực metadata và tệp tải xuống. Dịch vụ lưu metadata tại `%LOCALAPPDATA%\ToolsStudio\metadata` và khóa thao tác đồng thời. Bản mới phải qua kiểm tra khởi động trước khi chuyển đến `versions\1.2.3` và thay thế `current.txt`. Lối mở dùng phiên bản mới ở lần chạy tiếp theo. Các tiến trình cũ tiếp tục chạy.

Nếu máy mất mạng, dung lượng thấp, metadata hết hạn hoặc kiểm tra khởi động thất bại, hãy khắc phục nguyên nhân rồi thử lại. Giữ nguyên thư mục metadata để duy trì khả năng phát hiện hạ phiên bản. Nếu máy dừng đột ngột sau khi chuyển thư mục nhưng trước khi đổi con trỏ, dịch vụ sẽ từ chối ghi đè thư mục trùng tên. Kiểm tra lại bằng bộ cài tin cậy trước khi khôi phục.

## Kiểm thử cô lập

Chạy `.venv\Scripts\python.exe -m pytest tests/test_updates.py -q`. Bộ thử dùng kho trong bộ nhớ, khóa tạm thời và mô phỏng tiến trình khởi động. Cần kiểm chứng riêng kết nối GitHub thực, bản cài đóng gói và khóa sản xuất trước khi triển khai.
