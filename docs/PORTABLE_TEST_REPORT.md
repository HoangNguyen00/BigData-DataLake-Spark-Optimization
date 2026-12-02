> Cập nhật 02/12/2026: các phần dưới ghi nhận lịch sử theo phiên kiểm thử. Hiện tại repository Private đã tồn tại, dự án làm việc có 24 ảnh, ba ZIP lịch sử giữ nguyên. Bản sửa fix/code-review chưa merge. Xem [CODE_REVIEW_FIX_REPORT.md](CODE_REVIEW_FIX_REPORT.md). Các câu “chưa tạo repository”, “thiếu ảnh”, “chưa chạy khôi phục mới” bên dưới chỉ mô tả thời điểm cũ.

# Báo cáo kiểm thử All-in-One Portable



Ngày 02/12/2026 (Asia/Saigon). Kiểm thử bản sao sạch trên cùng máy Windows x64 hiện tại, 8 CPU logic, 15,84 GiB RAM. Chưa kiểm thử trên máy vật lý thứ hai.



## Kết quả xác minh



| Điều kiện | Kết quả | Minh chứng trong logs/portable_validation |

|---|---|---|

| Cài mới Python application-local, không sao chép .venv | PASS | clean_setup.log |

| 18 wheel, --no-index --no-cache-dir; pip check; import khoa học | PASS | clean_setup.log, wheel_source_verification.log |

| 17 wheel phát hành khớp SHA-256 PyPI; PySpark wheel dựng từ sdist 3.5.8 | PASS | wheel_sources.json, wheelhouse_build.log |

| Java ZIP SHA chính thức; Python/VC Authenticode | PASS | sources và authenticode.json |

| Local Mode: Python worker, NumPy, Parquet Snappy phân vùng | PASS | clean_setup.log |

| Standalone: executor 2 cores/1 GiB, Worker 2048 MiB, Python worker, Native/Parquet | PASS | clean_cluster_start_v4.log |

| Java/Scala/Hadoop Client đúng phiên bản, Native thật được nạp | PASS | smoke JSON/log; MSVCR100 nạp từ runtime/java/bin |

| Cả năm bài bằng menu 6, kết quả dữ liệu/Gold/chữ ký đúng | PASS | clean_all_practices_v3.log; results/portable_clean_validation |

| Khởi động trùng không tạo thêm daemon | PASS | duplicate_start.log |

| Menu 0, 7; lựa chọn sai 9 báo lỗi | PASS | menu_exit.log, menu_system_check.log, invalid_menu_choice.log |

| Mở UI: kiểm tra đúng URL, không mở trình duyệt khi thử | PASS | ui_url_test.log (-NoOpen) |

| Bài 4 giữ session/cache trước Enter và kết thúc sau Enter | PASS | portable_hold_ui.log, post_validation.json |

| Di chuyển sang đường dẫn ASCII mới, setup lại, local/standalone và bộ lọc | PASS | relocated_*.log, relocated_validation.json |

| Thiếu Silver: tự chạy Bài 1 rồi Bài 5 có lọc | PASS | dependency_recovery.log; dependency_validation.json |

| Xung đột cổng: từ chối, listener vẫn hoạt động | PASS | port_conflict_guard.log |

| PID không thuộc dự án: từ chối dừng, tiến trình thử còn sống | PASS | foreign_pid_guard.log |

| Stop và stop lặp lại an toàn | PASS | clean_final_stop.log, idempotent_stop.log, relocated_stop.log |

| PE import audit các C runtime bắt buộc có trong bộ | PASS | pe_dependency_audit.json |

| Tệp gốc và baseline trong bản sao không đổi | PASS | final_integrity.json |

| Đường dẫn có khoảng trắng | KHÔNG HỖ TRỢ | spaces_setup_failure.log |

| Đường dẫn tiếng Việt kèm khoảng trắng | KHÔNG HỖ TRỢ | unicode_setup_failure.log |

| Guard đường dẫn ASCII/không khoảng trắng | PASS | path_guard_spaces.log, path_guard_unicode.log |



Kiểm thử menu 6 gọi đầy đủ cùng bộ xử lý của các lựa chọn 1–5; 4 và 5 còn được chạy riêng. Không thực hiện click tự động vào trình duyệt. Nhánh mở trình duyệt thật dùng Start-Process URL; chỉ kiểm tra chế độ -NoOpen để giữ nguyên UI người dùng.



## Ngoại tuyến và cô lập môi trường



Lần cài mới sử dụng toàn bộ wheel cục bộ, --no-index, --no-cache-dir, PIP_CONFIG_FILE=NUL, không dùng pip cache hoặc tải build dependencies. PATH tiến trình được thay bằng Java/Python/Hadoop trong bộ và tiện ích Windows; PYTHONHOME/PYTHONPATH bị xóa, user site tắt. Đường dẫn Python worker và DLL nạp được ghi trực tiếp trong smoke.



Các kiểm thử sau đặt HTTP_PROXY/HTTPS_PROXY tới cổng loopback không phục vụ, chỉ cho loopback đi thẳng để Spark/UI hoạt động. Không vô hiệu hóa mạng/Firewall toàn máy; không phải thử nghiệm trên host hoàn toàn ngắt vật lý Internet hoặc sandbox mạng cấp OS. Có bằng chứng cài và chạy bằng nội dung cục bộ; chưa tuyên bố đã xác minh mọi máy Windows hoặc mạng bị cô lập ở cấp hệ điều hành.



## Lỗi thực tế và cách xử lý



1. Daemon tạo bằng Start-Process giữ handle của pipeline BAT, làm lời gọi không trả về. Đổi sang Win32_Process.Create với cửa sổ ẩn và redirect riêng; PID theo dõi là cmd wrapper sở hữu cây Java con.

2. WMI không tự kế thừa môi trường gọi: Executor lỗi Cannot find any build directories. Truyền whitelist môi trường cho daemon, đặc biệt SPARK_HOME và SPARK_SCALA_VERSION=2.12. Không sửa mã nghiệp vụ.

3. Parser PowerShell yêu cầu dấu phân cách biến trước dấu hai chấm; đã sửa và kiểm tra AST.

4. Spark spark-class2.cmd không quote LAUNCHER_OUTPUT chứa TEMP; đường dẫn có khoảng trắng gây lỗi file tạm. Với Parquet còn xuất hiện thư mục Test%20Kit khác Test Kit dù đọc lại dữ liệu có thể thành công. Đường dẫn tiếng Việt/khoảng trắng gây JAVA_GATEWAY_EXITED và lỗi tìm Java. Giữ nguyên bộ phiên bản; setup từ chối đường dẫn này và hướng dẫn giải nén ASCII, không khoảng trắng. Không tuyên bố đã cô lập riêng ảnh hưởng Unicode với mọi biến thể đường dẫn; chỉ xác nhận các trường hợp thử thực tế thất bại.



## Kết quả và bảo toàn



Cả năm bài PASS. Silver 530104 dòng; doanh thu bán hàng dương 10666684.544000 GBP; Gold khớp. Bộ lọc France 11/2011: 1544 dòng, 31758.710000 GBP. Các thời gian benchmark chạy lại được giữ riêng, có thể khác số liệu báo cáo gốc; không dùng chúng để thay số đã chốt.



Đã kiểm tra SHA-256 của 192 tệp gốc; không đổi mã nguồn/nghiệp vụ, dữ liệu, kết quả, ảnh hay tài liệu cũ. Không ghi đè log cũ. Cluster gốc 7077/8080/8081 được giữ hoạt động; cluster thử dùng 17077/18080/18081 và đã dừng bằng PID/marker đúng dự án.



## Dung lượng và trạng thái bàn giao



Runtime trước setup: 708157932 bytes (675.352 MiB). Python sau cài đặt ở bản thử: 603430294 bytes (575.476 MiB). Staging trước bản sao tài liệu cuối: 840636335 bytes. Dung lượng từng ZIP và SHA-256 chính xác nằm trong PACKAGES.json cạnh ba ZIP; không ghi kích thước tự tham chiếu vào trong chính ZIP.



Yêu cầu preflight: 2 CPU logic, 8 GiB RAM và 4 GiB trống sau giải nén; khuyến nghị 16 GiB RAM/8 GiB trống để giữ nhiều lần chạy. Đây là ngưỡng kiểm tra, chưa đo trên máy chỉ 8 GiB RAM. Không có thay đổi cài đặt ngoài thư mục dự án do bộ setup; hoạt động hệ điều hành vẫn do Windows quản lý.



Có 24 PNG được người dùng cung cấp; hiện chỉ 3 tên đúng dạng Hinh_N_*. Không sửa hoặc tự ánh xạ ảnh. Các ZIP là bản kiểm thử bàn giao, chưa đánh dấu bản nộp hoàn chỉnh. Quyền phân phối Hadoop Native không chính thức, tư cách phân phối VC và nghĩa vụ giấy phép Java cần người phân phối xác minh tiếp; xem RUNTIME_MANIFEST.md. Không coi đây là bản phát hành công khai đã rà soát giấy phép đầy đủ.



## Tệp mới và thay đổi



Tệp mới ở dự án chính: requirements-lock.txt; scripts/export_portable_packages.ps1; portable_support/* (acquisition/build/runtime adapters/tests/export); docs/PORTABLE_INSTALLATION_GUIDE.md, PORTABLE_TEST_REPORT.md, RUNTIME_MANIFEST.md, RUNTIME_FILES.csv, DATA_ATTRIBUTION.md; portable_build chứa runtime staging, bản thử, log/hash và ZIP.



Không sửa tệp hiện hữu của dự án chính. Trong staging tạo sáu BAT, scripts/portable_*, README hướng dẫn portable; giữ README gốc dưới docs/ORIGINAL_README.md. Các file src của năm bài được sao chép nguyên byte. Adapter chỉ định tuyến master và đường dẫn vào/ra sang runs/<timestamp>, không thay thuật toán, kiểu dữ liệu hay phép đo.


## Kiểm tra ZIP cuối sau xuất

Cả ba ZIP kiểm tra CRC PASS. AllInOne đối chiếu 649 tệp runtime với SHA-256 trong archive, mã nguồn Python khớp nguyên byte với dự án gốc, chứa đủ 24 PNG. 192 tệp gốc tiếp tục giữ nguyên checksum. Xem portable_build/dist/FINAL_VERIFICATION.json và PACKAGES.json.

| Gói | Bytes | MiB |
|---|---:|---:|
| 06_BaiTapNhom_AllInOne_Windows_x64.zip | 611659594 | 583.32 |
| 06_BaiTapNhom_Source.zip | 33577084 | 32.02 |
| DataLake_Spark_Report_Materials.zip | 2889965 | 2.76 |
