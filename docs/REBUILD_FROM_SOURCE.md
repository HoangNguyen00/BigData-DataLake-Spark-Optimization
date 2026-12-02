# Tái tạo dữ liệu và môi trường không lưu trong Git

Repository source-only cần Python 3.11.9 x64 chính thức có pip/venv trên Windows x64. Nếu chưa có Python, dùng bộ cài 3.11.9 từ https://www.python.org/downloads/release/python-3119/ hoặc dùng All-in-One được bàn giao riêng. Không giả định Python Embeddable hỗ trợ venv.

## Kiểm tra cache sẵn có, không tải lại

```powershell
python portable_support/restore_build_inputs.py --cache <thu-muc-downloads> --data <thu-muc-raw> --check-cache
```

Chế độ này chỉ đối chiếu SHA-256 runtime, 18 wheel và hai tệp dữ liệu với manifest. Không tạo môi trường, ghi đè tệp, tải hay chạy benchmark. Đã kiểm thử với cache của dự án làm việc.

## Chuẩn bị đầu vào

```powershell
# Có Internet:
python portable_support/restore_build_inputs.py
# Hoặc tái sử dụng bộ đã nhận:
python portable_support/restore_build_inputs.py --cache <thu-muc-downloads> --data <thu-muc-raw>
```

Script yêu cầu 12 GiB trống, tạo .venv mới nếu chưa có; môi trường đã tồn tại chỉ được kiểm tra phiên bản, không nâng cấp. Runtime tải theo nguồn/hash khóa trong docs/PINNED_RUNTIME_SOURCES.json; wheelhouse theo requirements-lock.txt. Nếu tệp cũ khác checksum, dừng và giữ nguyên tệp. Giữ nguồn/giấy phép Microsoft, Python và Hadoop. Kho dữ liệu nguồn UCI được tải, workbook kiểm tra SHA-256 trước khi chuyển CSV bằng mã gốc, CSV tiếp tục đối chiếu hash.

Script khôi phục Java vào runtime/java, Hadoop Native vào tools/hadoop-3.3.5/bin; chỉ giải nén VC2010 để lấy DLL application-local, không chạy cài đặt VC lên hệ thống. Xem RUNTIME_MANIFEST.md về quyền phân phối chưa được xác minh đầy đủ. Dữ liệu nguồn: Chen (2015), Online Retail, UCI, CC BY 4.0; DATA_ATTRIBUTION.md và DATA_SOURCE.json có nguồn, schema, số byte và hash.

Khôi phục checkout sạch đã chạy thực tế sau code review, gồm tải sdist PySpark đã khóa SHA, build wheel mới, cài offline, phục hồi sau ngắt và Parquet local/Standalone. Xem CODE_REVIEW_FIX_REPORT.md. Kiểm thử trên cùng máy Windows, không phải chứng nhận máy khác.

## Xây dựng Portable

```powershell
.\scripts\build_portable_from_checkout.ps1 -PlanOnly
.\scripts\build_portable_from_checkout.ps1
```

Build staging không cần Data Lake có sẵn; folder rỗng được tạo khi khôi phục. Khi dùng menu, nếu thiếu Silver thì adapter chạy Bài 1 trước bài phụ thuộc. Gói xây từ checkout không kèm ảnh và được ghi là bản nháp. Người dùng chỉ thêm ảnh sau khi xác nhận; không tự ánh xạ/đổi tên.

build_staging.py giữ nguyên mã thực hành, tạo runtime và sáu BAT. export_packages.py xuất ba ZIP, từ chối ghi đè ZIP cũ. Không cần chạy finalize_portable.py để đóng gói: file này là công cụ tổng hợp minh chứng của lần kiểm thử lịch sử, đòi hỏi test fixtures/log của lần đó. test_portable.py và các test_* vẫn được giữ; muốn chạy cần tạo bản sao thử riêng và cổng riêng theo PORTABLE_INSTALLATION_GUIDE.md. scripts/update_validation_report.py và validate_deliverables.py cũng là công cụ gắn với bằng chứng lịch sử; không dùng làm bootstrap checkout.

Muốn dùng chế độ .venv trực tiếp sau khôi phục, đặt `$env:JAVA_HOME` tới runtime/java rồi dot-source scripts/setup_env.ps1. Không chạy lại bài 1/2 vào bộ kết quả chốt; ưu tiên các BAT trong staging để đầu ra nằm trong runs.

Các BAT ở gốc và các scripts/portable_* là mẫu triển khai; chúng cần runtime/checksums.json của bộ staging. config/portable_ports.example.json là mẫu cổng thử, chỉ sao chép thành portable_ports.json trong bộ chạy khi cần.

## Phục hồi sau code review

Wheelhouse phải đủ 18 gói khớp requirements-lock.txt. Mọi wheel được băm trước cài, pip dùng --require-hashes; build staging kiểm tra lại. PySpark cần sdist có SHA khóa kể cả khi dùng wheel lịch sử. Wheel build mới ghi checksum trong *.whl.build.json và verified-wheels.json, không yêu cầu bằng hash wheel lịch sử. Receipt cục bộ không phải chữ ký chứng thực nguồn.

Không kết luận thành công từ sự tồn tại của .venv: kiểm tra Python 3.11.9, mọi phiên bản khóa, import và pip check. Cài trong .venv.preparing; ngắt có thể chạy lại. .venv khỏe mạnh giữ nguyên. Với .venv cũ hỏng, dừng các tiến trình dùng nó rồi truyền --replace-unhealthy để lưu bản cũ thành .venv.failed.<id> và chuyển môi trường mới; mặc định không thay nó. Wheel hỏng tại cache riêng cách ly .rejected.<id>; cache ngoài không sửa. Không chạy hai lần restore đồng thời vào một checkout. Sau đổi tên venv dùng python -m pip; console launcher có thể còn đường dẫn trước đổi tên.

VC2010 chỉ giải nén với RunAsInvoker, không cài hệ thống. ZIP cũ có hard link: không ghi đè; lần xuất sau phải dùng thư mục/tên phiên bản mới. Staging kiểm thử không kèm ảnh hoặc Data Lake đã chạy đủ năm bài. Không tạo ZIP mới trong đợt này.
