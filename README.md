# Stardew Valley 3DS Việt hóa 1.0.1

**[Tải bộ Windows một nút](https://github.com/ronvotri/sv3ds-vn/releases/tag/v1.0.1)** · [Hướng dẫn TXT](HUONG_DAN_1_NUT.txt) · [Log hotfix](LOG_CAP_NHAT_1.0.1.txt)

**Nếu bản 1.0 crash trên máy thật ở khoảng 99%, hãy dùng 1.0.1.** Dump thực tế chỉ vào lệnh `VMOV` immediate của patch cỡ chữ: đây là lệnh VFPv3, không chạy trên ARM11/VFPv2. Bản mới thay toàn bộ bằng `VLDR` literal và kiểm tra trên mô hình ARM11 MPCore. Dòng **“Việt hóa bởi Votri Valley”** nằm ngay dưới logo. Chưa xác nhận hotfix trực tiếp trên máy thật.

1. Giải nén ZIP, mở **TAO_GAME_VIET_HOA.exe**.
2. Chọn thư mục **game PC** và **bộ dịch Kou & Luxanna**; vị trí quen thuộc được tự nhận.
3. Bấm **TẠO BỘ CHÉP THẺ**.
4. Chép thư mục `3ds` trong `BO_CHEP_THE` vào gốc thẻ SD.
5. Mở **Homebrew Launcher → sdv3ds**, chọn **Tiếng Việt** ở ô Russian/Русский, bật âm thanh, bấm A và chờ chuyển đổi.

Bộ công cụ không kèm game hay bộ dịch. Tự tải port chính thức v0.1.212, kiểm hash rồi vá cục bộ; xuất 3DSX mở bằng Homebrew Launcher. Không yêu cầu Python, SDK hoặc SMAPI. Kết quả tạo ra chứa game của người dùng, không đưa kết quả đó lên repository.

Bản 1.0 hỗ trợ **SV3DS 0.1.212 / data 168**, game PC **1.6.15.24356** và bộ dịch **Kou.ViethoaSV 1.6.1**. Bản khác sẽ bị chặn để tránh ghép sai. Cần 3DS đã có Homebrew Launcher; gói xuất **3DSX**, không phải CIA để cài bằng FBI.

Đã dịch đủ **1.373 chuỗi giao diện đã kiểm kê**, ghép 177 tập văn bản và sửa 84 mục lỗi mã hội thoại/nhánh trả lời. Chỉ chữ hội thoại NPC được tăng kích thước; các chữ khác giữ cỡ gốc. Tên riêng, đường dẫn và mã kỹ thuật được giữ khi cần.

Đã kiểm tra chuyển đổi, menu, tạo nhân vật, hội thoại và sang ngày 2 trên Azahar 2126.2; người dùng đã chấp nhận lượt chơi thử. **Chưa thử máy thật, chưa chơi xuyên suốt và chưa xác nhận riêng lượt tải lại save.** Không coi kiểm tra cấu trúc là bằng chứng đã thử mọi câu hay mọi sự kiện.

## Phương pháp

1. Giải mã XNB bằng MonoGame từ bản PC có sẵn của người dùng.
2. Đối chiếu ID, mã điều khiển, sự kiện và các trường gameplay.
3. Tạo XNB bản địa hóa trong ô `ru-RU` cho bộ chuyển đổi chính thức.
4. Ghép font Việt một trang, đưa về chiều cao dòng 15 pixel của port.
5. Vá tham chiếu chuỗi giao diện riêng của port bằng bảng relocation 3DSX,
   chỉ nhận SHA256 đã rà. Đây không phải bản build engine từ mã nguồn.

Repo port hiện được khảo sát là repo phát hành/tài liệu; chưa tìm thấy mã engine
trong repo. Thêm ngôn ngữ bằng ô Nga là thử nghiệm, không phải tính năng Việt
hóa được port chính thức hỗ trợ. [Nguồn port chính thức](https://github.com/gonzalo-araoz/SV3DS-releases).

## Công cụ hiện có

- `tools/ContentBridge`: đọc XNB bằng MonoGame từ thư mục game của người dùng; không phân phối DLL game.
- `tools/audit_translation.py`: đối chiếu cấu trúc và control.
- `tools/prepare_candidate.py`: tạo ứng viên text, giữ trường cơ chế từ PC gốc;
  kiểm đầu vào bằng `metadata/input-lock.json`.
- `tools/prepare_native_ui.py`: tạo bản thử 3DSX và báo cáo riêng tư;
  phân biệt câu Việt với câu Anh dự phòng.
- `tools/resize_bitmap_font.py`: giảm font PC về kích thước gốc của port.

`tools/windows_builder.py` và `tools/ContentBridge` tạo bộ Windows độc lập. Giao diện và chế độ kiểm tra dòng lệnh dùng chung một quy trình.
Không phân phối tài nguyên game, font hoặc bản dịch bên thứ ba trong repository.

## Bảo trì và tự dựng công cụ

Giữ bản 1.0 làm mốc. Khi cập nhật, tải bộ công cụ mới, tạo lại bộ chép thẻ rồi chép đè `3ds`; sao lưu `save*.bin` trước. Gói không chứa save. Marker `data/version.txt = 0` yêu cầu port chuyển đổi lại cả trên máy đã cài. Không dùng updater trong game để cập nhật tùy ý: binary mới cần được rà và áp lại Việt hóa.

Lập trình viên có Windows x64, Python 3.12 và .NET SDK 6 có thể chạy `BUILD_WINDOWS.ps1` để dựng **bộ công cụ**, không cần game hay bộ dịch để biên dịch EXE. Người chơi chỉ tải ZIP đã dựng; không cần các bộ lập trình này.

## Kiểm tra công cụ

`python -m unittest discover -s tests -v`

15 test đã đạt (test mã ARM cần Unicorn 2.1.2 và pin CPU ARM11 MPCore). Test hồi quy tái hiện lệnh cũ bị từ chối, kiểm cả ba nhánh đo/vẽ và ba điểm gọi NPC mới. EXE độc lập đã tạo bộ thành công, đọc lại 177 tập bằng MonoGame thật và đối chiếu khớp. ZIP có bảng SHA256 và được kiểm tra không chứa tài nguyên game.

Game: **ConcernedApe**. Port: **gonzalo-araoz**. Nguồn dịch PC: **Kou & Luxanna**. Chuyển thể/công cụ: **Votri Valley**. Xem [ghi công](NOTICE.txt), [tương thích](COMPATIBILITY.md) và [quy trình cập nhật](UPDATE_GUIDE.md).
