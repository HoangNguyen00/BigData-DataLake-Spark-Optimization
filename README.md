# Data Lake và tối ưu ứng dụng Spark

Repository mã nguồn của bài tập nhóm: tổ chức Data Lake, tối ưu lưu trữ, tối ưu Spark, giám sát hiệu năng và ứng dụng phân tích Online Retail. Spark Standalone một máy vật lý; Data Lake thư mục cục bộ.

## Trạng thái

Cả năm bài và bộ Portable đã được kiểm thử thực tế trên cùng máy xây dựng. Kết quả lịch sử ở results giữ nguyên; kết quả Bài 3 sửa review ở results/code_review, chờ duyệt thay bộ cũ. Source-only: repository không chứa Java/Python runtime, .venv, Hadoop binary, dữ liệu nguồn, Data Lake hay ảnh minh chứng. Các BAT ở gốc là launcher cho bộ All-in-One sau khi staging, không chạy được ngay trên một checkout chưa thiết lập.

## Khôi phục và sử dụng

Yêu cầu để xây dựng từ nguồn: Windows x64, Python 3.11.9 x64 chính thức có pip/venv, PowerShell 5.1 và ít nhất 12 GiB trống. Java được khôi phục từ ZIP đã khóa; không cần cài Java hệ thống. Dùng đường dẫn ASCII không có khoảng trắng. Xem [hướng dẫn tái tạo](docs/REBUILD_FROM_SOURCE.md) trước khi chạy.

```powershell
# Chạy từ thư mục checkout, bằng Python 3.11.9:
python portable_support/restore_build_inputs.py
.\scripts\build_portable_from_checkout.ps1
# Mở bộ staging, chạy SETUP → START → menu:
Set-Location portable_build/06_BaiTapNhom_Portable
.\01_SETUP.bat
.\02_START_SPARK.bat
.\03_RUN_PRACTICES.bat
```

Khôi phục chỉ chuẩn bị dữ liệu/môi trường, không chạy năm bài hoặc benchmark. Nếu có cache bàn giao sẵn có thể tái dùng thay vì tải lại. Các lần chạy qua menu lưu riêng trong runs/<timestamp>, giữ nguyên results của báo cáo. Chạy trực tiếp script bài 1/2 có ghi đè dữ liệu/kết quả tại checkout, vì vậy dùng menu Portable cho lần chạy lại.

## Kết quả đã chốt

Silver: 530104 dòng bán hàng hợp lệ; doanh thu bán hàng dương 10666684.544000 GBP, không phải doanh thu thuần/lợi nhuận. 19960 hóa đơn, 4338 khách hàng xác định; Gold đã đối chiếu. Chi tiết tại [báo cáo](docs/FINAL_REPORT.md), [thực hành](docs/PRACTICE_GUIDE.md), [kiểm thử](docs/TEST_REPORT.md), [kiểm thử Portable](docs/PORTABLE_TEST_REPORT.md).

## Cấu trúc và giới hạn

Xem [PROJECT_STRUCTURE](docs/PROJECT_STRUCTURE.md) và [nguồn dữ liệu](docs/DATA_SOURCE.json). Mã xây dựng Portable trong portable_support được giữ đầy đủ; runtime và wheelhouse là đầu vào tái tạo, không đưa vào Git. restore_build_inputs kiểm tra checksum từ PINNED_RUNTIME_SOURCES.json/DATA_SOURCE.json; chế độ --check-cache đã được kiểm tra chỉ đọc. Khôi phục checkout sạch và phục hồi cài đặt bị ngắt đã được kiểm thử thực tế, xem báo cáo code review.

Bài 1/2 giữ nguyên. Bài 3 sửa phía broadcast và kiểm tra AQE; Bài 5 bảo vệ kết quả khi lọc. Tài liệu/log bản sao đã thay đường dẫn cá nhân bằng placeholder; không coi placeholder là đường dẫn chạy thực tế. Chỉ dùng docs/PROJECT_STRUCTURE.md để hiểu bố cục hiện tại; các báo cáo cũ mô tả trạng thái tại lần đo tương ứng. 24 ảnh giữ ở dự án làm việc, chờ xác nhận trước khi thêm GitHub. Biểu đồ results/*.png là đầu ra phân tích, được giữ lại.

Giới hạn path, kiểm thử một máy và quyền phân phối thành phần bên thứ ba được ghi trong [RUNTIME_MANIFEST](docs/RUNTIME_MANIFEST.md). Repository Private: [HoangNguyen00/BigData-DataLake-Spark-Optimization](https://github.com/HoangNguyen00/BigData-DataLake-Spark-Optimization). Bản sửa trên fix/code-review, chưa merge main. Xem [báo cáo sửa và kiểm thử](docs/CODE_REVIEW_FIX_REPORT.md).
