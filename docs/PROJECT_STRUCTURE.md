> Cập nhật 02/12/2026: các phần dưới ghi nhận lịch sử theo phiên kiểm thử. Hiện tại repository Private đã tồn tại, dự án làm việc có 24 ảnh, ba ZIP lịch sử giữ nguyên. Bản sửa fix/code-review chưa merge. Xem [CODE_REVIEW_FIX_REPORT.md](CODE_REVIEW_FIX_REPORT.md). Các câu “chưa tạo repository”, “thiếu ảnh”, “chưa chạy khôi phục mới” bên dưới chỉ mô tả thời điểm cũ.

# Cấu trúc dự án sau sắp xếp

## Ba khu vực độc lập

```text
TH_NhapMonBigData/
├── 06_BaiTapNhom/                  # dự án làm việc, môi trường và dữ liệu gốc
│   ├── .venv/, tools/              # giữ nguyên tại chỗ
│   ├── src/, scripts/, portable_support/, docs/
│   ├── data/, datalake/, results/, logs/, screenshots/
│   ├── portable_build/             # giữ cache/staging/test còn phụ thuộc
│   │   └── dist/                   # ZIP gốc vẫn tồn tại
│   └── organization_audit/         # kiểm kê, checksum, nhật ký sắp xếp
├── 06_BaiTapNhom_GitHub/           # source-only, chưa git init/commit/push
│   ├── src/, scripts/, portable_support/
│   ├── config/, data/README.md
│   ├── docs/, results/, logs/      # đầu ra chọn lọc; log đã làm sạch bản sao
│   ├── 01_SETUP.bat ... 06_CHECK_SYSTEM.bat
│   ├── README.md, requirements*.txt
│   └── .gitignore, .gitattributes
└── 06_BaiTapNhom_BanGiao/
    ├── AllInOne/                  # ZIP All-in-One
    ├── Source/                    # ZIP mã nguồn cũ đã chốt
    ├── ReportMaterials/           # ZIP phục vụ báo cáo
    ├── Word/                     # để trống
    ├── Archive/                  # di chuyển có kiểm tra hash, không xóa
    └── PACKAGES.json, DELIVERY_LOCATIONS.json, FINAL_VERIFICATION.json
```

Trước sắp xếp, tất cả runtime/cache/staging/test/ZIP cùng nằm trong dự án làm việc; chưa có hai thư mục sibling GitHub/BanGiao. Tổng kích thước file trước sắp xếp: 4993545209 bytes. Bảng dưới là snapshot sau phân loại, trước khi ghi báo cáo kiểm kê cuối. Không cộng dung lượng logical của hard link như một bản sao vật lý.

| Thành phần gốc | Trước (MiB) | Sau (MiB) |
|---|---:|---:|
| README.md | 0.001 | 0.001 |
| requirements-lock.txt | 0.000 | 0.000 |
| requirements.txt | 0.000 | 0.000 |
| .deps | 2.092 | 0.000 |
| .venv | 556.840 | 556.840 |
| data | 156.355 | 156.355 |
| datalake | 51.080 | 51.080 |
| docs | 0.123 | 0.123 |
| logs | 6.175 | 6.175 |
| portable_build | 3983.127 | 3983.117 |
| portable_support | 0.122 | 0.128 |
| results | 0.616 | 0.616 |
| screenshots | 1.730 | 1.730 |
| scripts | 0.049 | 0.072 |
| src | 0.144 | 0.144 |
| tools | 3.760 | 3.760 |

## Phân tích phụ thuộc và các phép di chuyển

Không tìm thấy tham chiếu thực thi tới .deps trong src/scripts/portable_support. Python thực tế tải OpenPyXL và các thư viện từ .venv/Lib/site-packages. .deps là bản thư viện tạm thời ban đầu nên chuyển vào Archive. Các fixture lỗi path đã kết thúc, không được builder/finalize đọc; giữ byte trong Archive. Không xóa tệp hoặc runtime.

| Nguồn tương đối | Đích trong BanGiao/Archive | Tệp | Bytes |
|---|---|---:|---:|
| .deps | .deps | 401 | 2194015 |
| portable_build/Test%20Kit | portable_build/Test%20Kit | 10 | 2407 |
| portable_build/guard Test | portable_build/guard Test | 2 | 4386 |
| portable_build/kiem_thu_Đường_dẫn | portable_build/kiem_thu_Đường_dẫn | 2 | 4386 |
| portable_build/Đường dẫn thử | portable_build/Đường dẫn thử | 0 | 0 |

portable_build/downloads, wheelhouse và staging được build_staging.py/acquire_runtime.py/write_manifest.py sử dụng trực tiếp. portable_build/test_relocated/kit_v2 và log/manifest còn được finalize_portable.py, check_pe_dependencies.py cùng công cụ kiểm thử tham chiếu. Vì vậy các thư mục này giữ tại chỗ; chưa tự di chuyển toàn bộ test/staging chỉ để làm nhẹ cây thư mục.

## Ba ZIP bàn giao

Ba file trong BanGiao là hard link NTFS tới file gốc portable_build/dist. Cùng file ID/nội dung trên cùng volume, không tạo thêm khoảng 618 MiB dữ liệu ZIP. Giữ đường dẫn dist vì exporter mặc định và tài liệu lịch sử còn tham chiếu. Coi các ZIP đã chốt là bất biến: sửa qua một hard link sẽ sửa cùng nội dung; công cụ export hiện từ chối ghi đè ZIP tồn tại.

| Gói trong BanGiao | MiB | SHA-256 |
|---|---:|---|
| AllInOne/06_BaiTapNhom_AllInOne_Windows_x64.zip | 583.32 | 8c1dbaf1e93d8b53b2194fa7e9566342dcfe6b33345533b1d0b7126c28db07bd |
| Source/06_BaiTapNhom_Source.zip | 32.02 | 20e203294cd014872614a3b31815f5a2671bf345ad6d523c18dbc68d38a3c060 |
| ReportMaterials/DataLake_Spark_Report_Materials.zip | 2.76 | 911b77dd8ad3dc25fb0bc599c1a414efdacd1ea8dc2a0cd9d3ce2fff9d7056f8 |

SHA-256 và CRC cả ba đều PASS, khớp PACKAGES.json. Các bộ ZIP cũ không được xây lại sau dọn dẹp; Source ZIP là snapshot lần bàn giao Portable trước, còn thư mục GitHub là bản mã nguồn mới được chuẩn hóa. Không đánh đồng hai phiên bản. Word để trống; không tạo báo cáo Word.

## Nội dung được chọn vào GitHub

Toàn bộ mã Python thực hành, scripts và portable_support được giữ; src/*.py giống nguyên byte. BAT của staging được giữ làm mẫu cùng scripts/portable_* tương ứng, mẫu cổng ở config. Giữ results JSON/CSV/TXT/PNG, kế hoạch thực thi và các log tĩnh cần thiết. Không sao chép nguyên thư mục làm việc. Danh sách tệp và checksum nằm trong REPOSITORY_FILES.json; tài liệu này và chính manifest được loại khỏi phép tự băm để tránh tự tham chiếu.

Không đưa lên: .venv/.deps/tools/runtime/wheelhouse/staging/portable_build; raw/benchmark/Data Lake; daemon logs, PID, cache, ZIP/JAR/DLL/EXE; 24 ảnh minh chứng chưa được người dùng xác nhận cho GitHub. Thư mục screenshots rỗng được ignore, còn ảnh gốc giữ nguyên. results/*.png là biểu đồ phân tích đã chốt, không phải các ảnh màn hình đang chờ xác nhận.

## Chỉnh sửa chỉ trên bản sao GitHub

README viết lại cho source-only; tài liệu/JSON/log thay đường dẫn máy bằng PROJECT_ROOT/PYTHON_HOME/USER_HOME, không thay số liệu. scripts/prepare_github_repository.py trong bản sao bỏ quy tắc chứa đường dẫn Python riêng của máy xây dựng. export_packages.py (hai vị trí) ghi trạng thái số ảnh thực có của lần build mới thay vì nói có 24 ảnh khi checkout không chứa ảnh. Các thay đổi này không tác động thuật toán thực hành hoặc log gốc. Không thêm thành viên/tài khoản/token vào metadata.

Đã thêm restore_build_inputs.py và build_portable_from_checkout.ps1 ở cả dự án làm việc và bản GitHub; chúng là công cụ mới, không sửa script cũ. READ-ONLY cache check đã PASS với nguồn/runtime/wheelhouse hiện có. Build -PlanOnly PASS và liệt kê rõ các đầu vào bị Git ignore. Nhánh tải/cài mới chưa được thực thi ở đợt này; không tải lại runtime hay chạy benchmark để dọn thư mục. Hướng dẫn đầy đủ ở REBUILD_FROM_SOURCE.md. Công cụ finalize/test lịch sử cần đúng fixtures/log đã mô tả, không phải bootstrap checkout.

## Kiểm thử và bảo toàn

221 tệp quan trọng (gồm dữ liệu/Data Lake/kết quả/ảnh và ZIP) giữ nguyên SHA-256. Các tệp chuyển Archive được băm trước/sau. Đủ 24 ảnh ở dự án làm việc; không có ảnh trong screenshots của GitHub. Không có binary runtime, file >10 MiB, .git hoặc repository lồng nhau trong bản sạch.

Cú pháp tất cả Python và PowerShell PASS; import an toàn các module thực hành PASS, không gọi main và không chạy lại benchmark. Không import src/00_check_parquet.py vì file đó thực thi Spark ở top level. Nguồn module phụ trợ đầy đủ, BAT có scripts/portable_* tương ứng. Native binary và .venv nguyên vị trí; import thư viện từ .venv PASS. Spark Master/Worker chính vẫn ALIVE, Worker 2 cores/2048 MiB; không khởi động/dừng cluster trong đợt này.

Quét token phổ biến/private key/đường dẫn tài khoản không có phát hiện trong bản sạch. Quét này không thay thế đánh giá bí mật theo chính sách của tổ chức. Chỉ log đã chọn mới được đưa vào; log gốc không bị sửa. .gitignore được kiểm tra cấu trúc và danh mục tệp thực, chưa thử bằng index Git vì chưa git init.

Đã sẵn sàng để người dùng rà soát thư mục mã nguồn trước khi tạo Git repository/commit/push. Chưa tạo remote, chưa commit hoặc push. Các giới hạn Portable về đường dẫn, máy thử và quyền phân phối vẫn giữ trong RUNTIME_MANIFEST.md; ảnh chưa được công khai và bản khôi phục online mới chỉ được kiểm tra cấu trúc/cache.
