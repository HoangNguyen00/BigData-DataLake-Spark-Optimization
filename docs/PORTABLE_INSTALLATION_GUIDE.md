# Hướng dẫn cài đặt bộ All-in-One Windows x64

## Phạm vi

Bộ chạy ứng dụng cục bộ trên Windows x64, không cần Java/Python/Spark cài sẵn, VS Code hoặc Codex. Java và Python nằm trong runtime; không sao chép .venv. Đây là bộ kiểm thử bàn giao kỹ thuật. Xem RUNTIME_MANIFEST.md về các giới hạn quyền phân phối; chưa coi là bản phát hành công khai đã rà soát giấy phép đầy đủ.

## Yêu cầu máy nhận

Windows 10/11 x64, PowerShell 5.1 và WMI/CIM sẵn có của Windows. Kiểm tra trước khi setup: ít nhất 2 CPU logic, 8 GiB RAM, 4 GiB dung lượng trống ngoài bộ đã giải nén. Khuyến nghị RAM 16 GiB và ổ trống 8 GiB để giữ nhiều lần chạy. Ngưỡng 8 GiB là điều kiện preflight, chưa được kiểm chứng trên máy chỉ có 8 GiB; máy thử có khoảng 15,84 GiB. Chi tiết dung lượng đo nằm trong PORTABLE_TEST_REPORT.md.

Khuyến nghị giải nén vào đường dẫn ngắn như D:\DataLakeKit. Không dùng thư mục mạng, OneDrive hoặc đường dẫn có ký tự điều khiển của CMD. Đã kiểm thử và xác định không hỗ trợ đường dẫn có khoảng trắng hoặc tiếng Việt ở bộ phiên bản này. Spark launcher xử lý TEMP không đặt dấu nháy; Native Parquet còn tạo đường dẫn chứa %20 thay cho khoảng trắng. Script setup chủ động từ chối vị trí này; giải nén vào đường dẫn ASCII không có khoảng trắng như D:\DataLakeKit.

## Sáu file khởi chạy

1. Giải nén 06_BaiTapNhom_AllInOne_Windows_x64.zip. Mở thư mục 06_BaiTapNhom_Portable.
2. Chạy 01_SETUP.bat. Script kiểm tra kiến trúc/tài nguyên/checksum, bootstrap pip từ wheel và cài toàn bộ requirements-lock.txt bằng --no-index --no-cache-dir. Đợi SETUP_RESULT=PASS. Có thể chạy lại.
3. Chạy 02_START_SPARK.bat. Chỉ khởi động Master/Worker thuộc bộ này; Worker 2 cores, 2048 MiB. Kiểm thử executor và Parquet thật trước khi báo CLUSTER_START=PASS.
4. Chạy 03_RUN_PRACTICES.bat, chọn bài 1–5 hoặc 6 để chạy cả năm. Mỗi lần tạo runs/<timestamp>, giữ nguyên kết quả báo cáo gốc trong results, Data Lake gốc và ảnh. Nếu thiếu Silver thì tự tạo Bài 1 trước. Bài 2 chỉ ghi bản benchmark trong runs.
5. Chạy 04_OPEN_SPARK_UI.bat để mở Master UI. Worker UI được in trên màn hình; Application UI lấy đúng SPARK_WEB_UI do ứng dụng in. Trong menu Bài 4 chọn giữ UI, chỉ nhấn Enter sau khi tự chụp xong.
6. Chạy 06_CHECK_SYSTEM.bat để kiểm tra thư viện, Local Parquet và Standalone nếu cluster đang hoạt động. Nếu cluster chưa chạy, kết quả Standalone là N/A kèm hướng dẫn.
7. Chạy 05_STOP_SPARK.bat khi xong; chỉ dừng cây tiến trình có PID và marker khớp thư mục bộ portable, không dừng Java/Python khác.

## Chạy có tham số

```powershell
.\03_RUN_PRACTICES.bat -Choice 4 -HoldUI
.\03_RUN_PRACTICES.bat -Choice 5 -Year 2011 -Month 11 -Country France
.\03_RUN_PRACTICES.bat -Choice 6
.\03_RUN_PRACTICES.bat -Choice 7
```

Các BAT có pause để người dùng đọc kết quả. Khi tự động kiểm thử có thể đặt `$env:PORTABLE_AUTOMATED='1'`. `04_OPEN_SPARK_UI.bat -NoOpen` chỉ in URL.

## Thành phần portable và lần thiết lập đầu

Java ZIP của Microsoft được giải nén sẵn; Python Embeddable chính thức được cấu hình application-local. Không dùng venv và không giả định Embeddable hỗ trợ venv. Pip được bootstrap từ wheel đã đóng gói, chỉ dùng để cài các phiên bản đã khóa vào runtime/python/Lib/site-packages. Không hỗ trợ nâng cấp tùy ý bằng pip trong bộ đã kiểm thử. Python worker được kiểm tra thực tế; không chỉ kiểm tra import.

MSVCR100/MSVCP100 trích xuất từ bộ Microsoft VC2010 chính thức, để application-local trong thư mục Java/native, không chạy bộ cài hệ thống. Tài liệu EULA đi kèm. Hadoop Native giữ nguyên binary đã kiểm thử, Spark/Scala/Hadoop Client dùng JAR từ wheel PySpark, không cài riêng.

Không sửa PATH hệ thống, registry, Python mặc định hoặc Java đang cài. Biến môi trường chỉ trong tiến trình BAT/PowerShell/Java con. Temp, pip/log kiểm thử và cache Matplotlib nằm trong logs. Các hoạt động bình thường của Windows như Defender/Prefetch/Event Log vẫn do hệ điều hành quản lý.

## Di chuyển và xử lý lỗi

Dừng cluster bằng 05_STOP_SPARK.bat trước khi di chuyển; chạy lại 01_SETUP.bat ở vị trí mới. Interpreter dùng đường dẫn tương đối; không phụ thuộc console-script .exe của pip. Luôn dùng các BAT hoặc python -m, không gọi các script pip có đường dẫn cũ.

Nếu cổng 7077/8080/8081 đang bận, script từ chối khởi động và không dừng phần mềm khác. Tạo portable_ports.json cạnh BAT, ví dụ `{"master":17077,"master_ui":18080,"worker_ui":18081}` rồi chạy lại. Các chương trình được adapter định tuyến đúng master này.

Nếu thiếu DLL/native hoặc checksum không khớp, không bỏ qua kiểm tra: giải nén lại bộ gốc và xem logs. Không tắt Defender/Firewall. Nếu tài khoản/chính sách không cho phép WMI tạo tiến trình, script báo lỗi rõ; không tự thay chính sách bảo mật hoặc yêu cầu quyền quản trị.

Ảnh đã được người dùng chụp: giữ nguyên nội dung/tên chưa chuẩn, không tự suy đoán cách gán. Chỉ đánh dấu bản nộp hoàn chỉnh khi đủ 24 ảnh được ánh xạ đúng tên. Xem SCREENSHOT_DELIVERY_STATUS.json.

## Ba gói bàn giao

AllInOne chứa runtime, wheelhouse, dữ liệu nguồn và Data Lake đã chốt. Source có mã, raw, tài liệu/kết quả/ảnh, không chứa runtime; không phải bộ chạy độc lập. Report Materials phục vụ tổng hợp Word, không chứa runtime, jars hoặc dữ liệu lớn. ZIP không chứa .venv hay kết quả chạy lại trong runs. Script xuất không ghi đè ZIP đã tồn tại.

