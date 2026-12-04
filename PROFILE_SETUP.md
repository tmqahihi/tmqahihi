# Hồ sơ tmqahihi

Giải nén ZIP rồi đưa **nội dung bên trong** vào thư mục gốc của repository. Khi dùng GitHub Desktop, sao chép các tệp vào bản clone, kiểm tra danh sách thay đổi rồi commit và push lên nhánh mặc định. README, `profile.config.json`, `generate_cards.py`, `profile_art.py`, `assets/` và `.github/` phải nằm đúng cấp. Các SVG và workflow bị tải nhầm ra gốc từ phiên bản cũ không được bản này sử dụng.

## Chỉnh nội dung

Chỉnh bio, các đoạn giới thiệu kỹ năng và thứ tự sáu dự án trong `profile.config.json`. Hai dự án đầu tiên có thẻ riêng và tất cả dự án đều có liên kết trong README. Portfolio, email và mạng xã hội chỉ hiện khi có URL đã cấu hình và được bật. Lệnh dưới đây dựng lại giao diện, giữ số liệu và lịch đóng góp gần nhất. Cần Python 3.10 trở lên.

```sh
python -B generate_cards.py --offline --sync-all
```

## GitHub Actions

**Autonomous Zero-Tolerance Validation Pipeline** kiểm tra SVG và đường dẫn ảnh. **Sync Sovereign Cyberdeck Profile** lấy số liệu thật từ GitHub. **Generate Ultra Snake Animation** cập nhật cả ảnh nội bộ và hai đường dẫn cũ ở nhánh `output`. Có thể chạy hai workflow này lần đầu trong tab Actions. Nếu chưa có dữ liệu, phần hoạt động trong README hiện trạng thái chờ. Hai workflow đồng bộ cần quyền ghi nội dung repository.

Tệp `.well-known/security.txt` là chính sách đã có trong kho. Phần liên hệ công khai trên README được cấu hình độc lập.
