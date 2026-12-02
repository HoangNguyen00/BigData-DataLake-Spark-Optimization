"""Collect real test evidence and prepare final staging, leaving originals intact."""
import hashlib
import json
from pathlib import Path
import shutil

R=Path(__file__).resolve().parents[1]; B=R/'portable_build'; S=B/'06_BaiTapNhom_Portable'; K=B/'test_relocated/kit_v2'; L=B/'logs'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads((B/'protected_originals.json').read_text(encoding='utf-8'))
changed=[p for p,h in before.items() if not (R/p).exists() or sha(R/p)!=h]; assert not changed,changed
baseline_dirs=('src/','data/raw/','datalake/','results/','screenshots/')
kit_changed=[p for p,h in before.items() if p.replace('\\','/').startswith(baseline_dirs) and (K/p).exists() and sha(K/p)!=h]
assert not kit_changed,kit_changed
for phase in ['post','relocated','safety','dependency']:
    assert json.loads((L/(phase+'_validation.json')).read_text(encoding='utf-8'))['result']=='PASS'
full=(L/'clean_all_practices_v3.log').read_text(encoding='utf-16',errors='replace')
# Native logs redirected by Windows PowerShell are UTF-16; other harness logs are UTF-8.
for i in range(1,6): assert f'PRACTICE_{i:02}_RESULT=PASS' in full,i
integrity={'result':'PASS','original_files_verified':len(before),'original_changed':changed,'clean_copy_baseline_changed':kit_changed}
(B/'final_integrity.json').write_text(json.dumps(integrity,indent=2),encoding='utf-8')
for file in (R/'portable_support').glob('portable_*'):
    if file.is_file(): shutil.copy2(file,S/'scripts'/file.name)
shutil.copy2(R/'portable_support/export_packages.py',S/'scripts/export_packages.py')
shutil.copy2(R/'scripts/export_portable_packages.ps1',S/'scripts/export_portable_packages.ps1')
shutil.copytree(R/'portable_support',S/'portable_support',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
evidence=S/'logs/portable_validation'; evidence.mkdir(parents=True,exist_ok=True)
for p in L.glob('*'):
    if p.is_file(): shutil.copy2(p,evidence/p.name)
for name in ['protected_originals.json','original_integrity.json','final_integrity.json','wheel_sources.json']:
    if (B/name).exists(): shutil.copy2(B/name,evidence/name)
full_run=next(p.parent for p in (K/'runs').glob('*/run_manifest.json') if json.loads(p.read_text())['practices']==[1,2,3,4,5])
shutil.copytree(full_run/'results',S/'results/portable_clean_validation',dirs_exist_ok=True)
shutil.copytree(full_run/'logs',evidence/'full_run_logs',dirs_exist_ok=True)
runtime=sum(p.stat().st_size for p in (S/'runtime').rglob('*') if p.is_file())
staging=sum(p.stat().st_size for p in S.rglob('*') if p.is_file())
installed_python=sum(p.stat().st_size for p in (K/'runtime/python').rglob('*') if p.is_file())
report=f'''# Báo cáo kiểm thử All-in-One Portable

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

Đã kiểm tra SHA-256 của {len(before)} tệp gốc; không đổi mã nguồn/nghiệp vụ, dữ liệu, kết quả, ảnh hay tài liệu cũ. Không ghi đè log cũ. Cluster gốc 7077/8080/8081 được giữ hoạt động; cluster thử dùng 17077/18080/18081 và đã dừng bằng PID/marker đúng dự án.

## Dung lượng và trạng thái bàn giao

Runtime trước setup: {runtime} bytes ({runtime/1048576:.3f} MiB). Python sau cài đặt ở bản thử: {installed_python} bytes ({installed_python/1048576:.3f} MiB). Staging trước bản sao tài liệu cuối: {staging} bytes. Dung lượng từng ZIP và SHA-256 chính xác nằm trong PACKAGES.json cạnh ba ZIP; không ghi kích thước tự tham chiếu vào trong chính ZIP.

Yêu cầu preflight: 2 CPU logic, 8 GiB RAM và 4 GiB trống sau giải nén; khuyến nghị 16 GiB RAM/8 GiB trống để giữ nhiều lần chạy. Đây là ngưỡng kiểm tra, chưa đo trên máy chỉ 8 GiB RAM. Không có thay đổi cài đặt ngoài thư mục dự án do bộ setup; hoạt động hệ điều hành vẫn do Windows quản lý.

Có 24 PNG được người dùng cung cấp; hiện chỉ 3 tên đúng dạng Hinh_N_*. Không sửa hoặc tự ánh xạ ảnh. Các ZIP là bản kiểm thử bàn giao, chưa đánh dấu bản nộp hoàn chỉnh. Quyền phân phối Hadoop Native không chính thức, tư cách phân phối VC và nghĩa vụ giấy phép Java cần người phân phối xác minh tiếp; xem RUNTIME_MANIFEST.md. Không coi đây là bản phát hành công khai đã rà soát giấy phép đầy đủ.

## Tệp mới và thay đổi

Tệp mới ở dự án chính: requirements-lock.txt; scripts/export_portable_packages.ps1; portable_support/* (acquisition/build/runtime adapters/tests/export); docs/PORTABLE_INSTALLATION_GUIDE.md, PORTABLE_TEST_REPORT.md, RUNTIME_MANIFEST.md, RUNTIME_FILES.csv, DATA_ATTRIBUTION.md; portable_build chứa runtime staging, bản thử, log/hash và ZIP.

Không sửa tệp hiện hữu của dự án chính. Trong staging tạo sáu BAT, scripts/portable_*, README hướng dẫn portable; giữ README gốc dưới docs/ORIGINAL_README.md. Các file src của năm bài được sao chép nguyên byte. Adapter chỉ định tuyến master và đường dẫn vào/ra sang runs/<timestamp>, không thay thuật toán, kiểu dữ liệu hay phép đo.
'''
(R/'docs/PORTABLE_TEST_REPORT.md').write_text(report,encoding='utf-8')
for name in ['PORTABLE_INSTALLATION_GUIDE.md','PORTABLE_TEST_REPORT.md','RUNTIME_MANIFEST.md','RUNTIME_FILES.csv','DATA_ATTRIBUTION.md']:
    shutil.copy2(R/'docs'/name,S/'docs'/name)
shutil.copy2(R/'README.md',S/'docs/ORIGINAL_README.md')
readme='''# Data Lake & Spark — All-in-One Windows x64

Giải nén vào đường dẫn ASCII không có khoảng trắng, ví dụ D:\\DataLakeKit. Chạy 01_SETUP.bat → 02_START_SPARK.bat → 03_RUN_PRACTICES.bat. Dừng bằng 05_STOP_SPARK.bat. Không cần cài Java/Python/VS Code/Codex và không sao chép .venv.

Xem [hướng dẫn](docs/PORTABLE_INSTALLATION_GUIDE.md), [kiểm thử](docs/PORTABLE_TEST_REPORT.md), [runtime/giấy phép](docs/RUNTIME_MANIFEST.md). Kết quả báo cáo gốc nằm trong results; lần chạy lại nằm riêng trong runs. Bài 4 hỗ trợ giữ UI; Bài 5 có bộ lọc năm/tháng/quốc gia.

Cả năm bài đã PASS trong bản sao sạch trên cùng máy hiện tại. Chưa kiểm thử máy vật lý khác. Khoảng trắng/tiếng Việt trong đường dẫn chưa được hỗ trợ ở bộ Spark/native này; setup từ chối các vị trí đó. Các caveat quyền phân phối được ghi rõ trong manifest.

AllInOne chứa runtime; Source và Report Materials không chứa runtime và không phải bộ chạy độc lập. Có 24 PNG người dùng cung cấp nhưng tên chưa chuẩn hóa hết; chưa đánh dấu bản nộp hoàn chỉnh. README của dự án gốc được giữ trong docs/ORIGINAL_README.md.
'''
(S/'README.md').write_text(readme,encoding='utf-8')
print('FINAL_STAGING=PASS',integrity)
