# Cập nhật an toàn

Giữ 1.0 làm mốc phát hành. Người chơi tải bộ một nút mới, tạo lại rồi chép đè thư mục `3ds`, giữ nguyên save. `data/version.txt = 0` trong kết quả buộc port tái tạo dữ liệu Việt hóa, kể cả khi đã cài bản cũ. Quy trình sau dành cho người bảo trì khi port có bản mới.

1. Sao lưu toàn bộ `/3ds/sdv3ds`, đặc biệt `save*.bin`, trước khi cập nhật.
2. Ghi lại phiên bản/hash port, định dạng data và bản dịch đang dùng.
3. Đọc changelog chính thức, so sánh định dạng dữ liệu và đường dẫn font/text.
4. Tạo hồ sơ thử mới; kiểm tra port nguyên gốc trước khi áp Việt hóa.
5. Trích xuất lại bảng chuỗi và relocation từ binary mới. Đối chiếu câu bằng
   nội dung/hash; giữ bản dịch cũ cho câu còn tương ứng, rà câu và placeholder đổi.
6. Chỉ cập nhật lock sau khi kiểm tra thực sự; không dùng offset bản cũ.
7. Chuyển đổi lại dữ liệu có patch, kiểm tra font, menu, NPC, vật phẩm, thư,
   sự kiện, giới tính và save/load. Sau đó mới đóng gói.

Updater chính thức có thể thay binary đã vá. Cập nhật chỉ CIA không bảo đảm
giữ Việt hóa: phần giao diện trong binary cần vá lại; nếu định dạng data đổi,
phải chuyển đổi lại từ Content có bản dịch. Không chép đè save khi áp font/text.

Không cam kết tương thích mọi phiên bản. Giữ gói công cụ riêng với dữ liệu game
và bộ dịch của người dùng; không đưa tài nguyên bên thứ ba lên repo phát hành.
