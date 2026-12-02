# Báo cáo sửa sau code review độc lập

Ngày 02/12/2026, Windows x64, cùng máy xây dựng. Nguồn review: `969a791b5a11420f19f132d6d5702b910f0683e8`. Nhánh `fix/code-review`; chưa merge `main`. Repository Private: [HoangNguyen00/BigData-DataLake-Spark-Optimization](https://github.com/HoangNguyen00/BigData-DataLake-Spark-Optimization/tree/fix/code-review). Commit bàn giao chính là commit chứa báo cáo này, dùng `git rev-parse HEAD` để lấy SHA đầy đủ.

## Lỗi trước và kết quả sau

| Mã | Trước sửa | Sau sửa và kiểm chứng |
|---|---|---|
| F01 | Broadcast hint trên cả hai phía; kế hoạch cũ BuildLeft broadcast Silver | Chỉ `d.join(F.broadcast(dim), 'Country')`; 38 khóa dimension duy nhất. Sáu action xác minh BroadcastHashJoin BuildRight, BroadcastExchange và HashAggregate thuộc nhánh Country/CountryLabel, Revenue chỉ thuộc trái. Baseline SortMergeJoin, AQE tắt, auto broadcast -1. Đối chiếu toàn bộ bảng tổng hợp quốc gia với truy vấn không join PASS; tổng dòng/doanh thu giữ nguyên. |
| F02 | Có thể PASS khi chỉ thấy AdaptiveSparkPlan | Bắt buộc AQEShuffleRead coalesced và phân vùng đầu ra giảm; không đạt thì báo AQE_EXPERIMENT_NOT_MET. Kế hoạch cuối thật và số phân vùng 32 → 1: PASS. |
| F03 | Bộ lọc có thể ghi vào results mặc định; CSV rỗng thiếu header | Có bất kỳ bộ lọc year/month/country và không truyền output-dir: tự tạo results/filtered/timestamp_uuid. CSV dùng schema cột kể cả không có dòng. Sáu trường hợp thực tế PASS; kết quả toàn bộ không đổi hash khi chạy các bộ lọc. output-dir chỉ định tường minh vẫn là lựa chọn của người dùng. |
| F04 | Chưa kiểm tra đầy đủ wheel trước cài | Khóa đủ 18 gói, kiểm tra SHA trước pip, cài offline với --require-hashes. PySpark sdist khóa SHA, build lại thật và ghi SHA wheel mới; build staging kiểm tra lại manifest. Wheel hỏng được cách ly, không bỏ qua nguồn gốc. |
| F05 | Chỉ có .venv chưa chứng minh cài xong; chưa thử restore thật | Kiểm tra Python, phiên bản tất cả gói, import và pip check. Cài vào .venv.preparing; ngắt trước/sau cài được phục hồi. .venv khỏe mạnh không bị thay; bản hỏng mặc định giữ nguyên, cần --replace-unhealthy để lưu bản cũ rồi chuyển. Checkout riêng đã khôi phục, chạy lại và Parquet thật PASS. |
| F06 | Báo cáo Bài 4 còn trộn phiên 0010; trạng thái ảnh/repository lỗi thời | FINAL_REPORT dùng toàn bộ JSON phiên 0011. README và tài liệu có trạng thái hiện hành, phân biệt tài liệu lịch sử, 24 ảnh gốc, ba ZIP cũ và kết quả review riêng. |
| F07 | Quyền phân phối binary chưa được chứng minh đủ | Đã đối chiếu nguồn, giấy phép/EULA được giữ và ghi giới hạn cụ thể trong RUNTIME_MANIFEST. Chưa xác minh đủ quyền phân phối Hadoop Native/VC2010 và nghĩa vụ toàn bộ runtime; không tuyên bố sẵn sàng phát hành công khai. |

## Bài 3 mới, chờ duyệt thay bộ cũ

Application `app-20261202133048-0014`, Spark 3.5.8, Standalone `spark://127.0.0.1:7077`, một Worker, 2 cores, executor 1 GiB. Mỗi phương án một warm-up và năm lần đo, luân phiên. Không reset OS/JVM cache. Kiểm tra kế hoạch không tính vào khoảng thời gian đo. Kiểm thử dùng bản sao Silver/Gold trong `portable_build/review_fix/apps`, không viết vào dữ liệu/kết quả chốt.

| Phương án | Trung vị giây |
|---|---:|
| no_cache | 0.672380 |
| cache | 0.516323 |
| sort_merge | 1.538892 |
| broadcast dimension | 1.130208 |
| aqe_off | 3.617443 |
| aqe_on | 1.007012 |

530104 dòng, 10666684.544000 GBP, 5588376 đơn vị giữ nguyên. Mọi bảng kết quả so sánh bằng nhau. Cache collect không gồm materialization: warm-up 2.535732 giây; năm lần 1.416962, 1.361838, 1.136526, 1.392927, 1.393158 giây. Không diễn giải thời gian này thành bảo đảm hiệu năng trên máy khác.

Tệp mới: [JSON](../results/code_review/03_optimization_metrics.json), [CSV](../results/code_review/03_optimization_metrics.csv), [kế hoạch](../results/code_review/03_execution_plans.txt), [biểu đồ](../results/code_review/03_optimization_comparison.png), [log thực thi](../logs/code_review/03_run.log). Giữ nguyên mọi `results/03_*` cũ để đối chiếu lịch sử, không tiếp tục dùng BuildLeft cũ để kết luận broadcast dimension. Chưa thay ảnh hoặc bộ kết quả cũ cho đến khi người dùng duyệt.

## Hồi quy ứng dụng tổng hợp

| Ca | Dòng | Doanh thu GBP | Kết quả |
|---|---:|---:|---|
| Không lọc | 530104 | 10666684.544000 | PASS, đối chiếu Gold hai chiều |
| France tháng 11/2011 | 1544 | 31758.710000 | PASS, thư mục riêng |
| Chỉ năm 2011 | 488624 | 9842938.404000 | PASS, đúng năm, thư mục riêng |
| Chỉ tháng 11 | 83369 | 1509496.330000 | PASS, đúng tháng, thư mục riêng |
| Quốc gia không tồn tại | 0 | 0.000000 | PASS, cả ba CSV có header đúng schema |
| Tháng 13 | — | — | PASS, argparse từ chối với exit code 2 |

Full KPI: 19960 hóa đơn, 4338 khách hàng xác định, 5588376 đơn vị. [Kết quả máy đọc](../results/code_review/05_regression.json), [log](../logs/code_review/05_run.log). Đầu ra đầy đủ/đã lọc của kiểm thử chỉ nằm trong fixture cục bộ; không đưa thêm dữ liệu lớn vào Git.

## Khôi phục và Portable thực tế

`scripts/test_review_restore.py` tạo checkout fixture từ nguồn, không sao chép .venv. Bootstrap dùng Python 3.11.9 sẵn có chỉ để tạo venv mới. Runtime/published wheels lấy từ cache gốc có SHA khóa; sdist PySpark tải từ nguồn khóa vì cache cũ chưa có. Không tuyên bố mọi runtime đã tải lại online trong đợt này.

1. Ngắt có chủ đích sau tạo venv: tiến trình thất bại như dự kiến, .venv.preparing được giữ, chưa có active .venv.
2. Sửa hỏng bản sao riêng của wheel cycler và PySpark, không sửa cache gốc. Chạy tiếp: cycler khôi phục theo SHA, PySpark build lại từ sdist xác thực, hai wheel hỏng được cách ly.
3. Ngắt có chủ đích sau cài: pip cài thật 18 gói thành công, candidate khỏe mạnh được giữ; lần sau tiếp tục mà không cài lại toàn bộ.
4. Phát hiện lỗi giải nén VC2010 yêu cầu elevation (`WinError 740`); sửa chỉ chạy giải nén với RunAsInvoker, không cài hệ thống. Chạy lại hoàn tất.
5. Rerun khỏe mạnh: không thay metadata gói đã cài. Kiểm tra phiên bản/import/pip check PASS; cache check chỉ đọc PASS.
6. Python mới của fixture chạy Parquet local và Standalone: Hadoop Native loaded=True, 100 dòng, tổng id 4950, hai phân vùng mỗi phân vùng 50 dòng: PASS.
7. Build staging mới trong fixture và lần kiểm tra lại với builder cuối: PASS; runtime inventory lần đầu 708081473 byte. Portable SETUP thực sự cài offline, pip check và smoke test local: PASS. Portable Standalone PASS, app-20261202134301-0021; DLL VC2010 thực sự nạp từ runtime/java/bin trong staging.

PySpark sdist SHA-256: `54cca0767b21b40e3953ad1d30f8601c53abf9cbda763653289cdcfcac52313c`.
Wheel build mới SHA-256: `88f858be7306308af500fe0f29f82cabdc16ef11d05613cdbfcab456fe2301d9`, khác wheel lịch sử, được chấp nhận vì nguồn khóa và checksum mới đã ghi nhận. Receipt là bằng chứng cục bộ, không phải signed attestation; quá trình build dùng pip build isolation, công cụ build không được khóa toàn bộ nên không cam kết reproducible wheel.

[Bằng chứng khôi phục](../results/code_review/restore_regression.json), các log `logs/code_review/restore_*.log`, `restored_parquet_*.log`, `cache_check.log`, `staging_build.log`, `portable_setup.log`, `portable_standalone.log`. Hai log interrupted chứa traceback dự kiến, không phải ca chưa sửa. Log bàn giao đổi đường dẫn cá nhân thành placeholder; số liệu thực nghiệm giữ nguyên.

## Dữ liệu, đồng bộ và sản phẩm

Bài 1/2 không sửa hoặc chạy lại. Snapshot bảo vệ trước sửa gồm 184 tệp: raw/benchmark/Data Lake, kết quả cũ, 24 ảnh, mã Bài 1/2 và ba ZIP cũ. Kết quả đối chiếu cuối ở `results/code_review/final_verification.json`. Snapshot PowerShell ban đầu lỗi encoding một số tên ảnh tiếng Việt; đối chiếu bằng SHA trước thử nghiệm với tệp duy nhất trong cùng thư mục, không đoán tên. Danh mục cuối dùng tên thực tế. Ba ZIP gốc và bản hard link bàn giao không ghi đè; không tạo ZIP mới hoặc Word, không tự chụp ảnh.

Sau kiểm thử, đồng bộ các tệp mã/tài liệu liên quan vào dự án làm việc `06_BaiTapNhom`, sao lưu bản trước trong fixture riêng và băm hai phía. Danh sách chính xác ở `results/code_review/source_sync.json`. Không đồng bộ đè thư mục kết quả lịch sử. Các staging/ZIP đã bàn giao vẫn là phiên bản trước sửa, không được mô tả là đã cập nhật. Bản mới trong Git và dự án làm việc có kết quả review riêng.

Bài 4 chỉ dùng `app-20261202121322-0011`: Jobs 14, Stages 14, Tasks 15, Worker Executor 1, Cores 2, Executor Run Time 4135 ms, JVM GC 83 ms. Không chạy lại Bài 4 hoặc đổi JSON thực nghiệm.

## Việc cần người dùng rà soát

- Chụp lại thủ công hình 13,14,15,16 theo [SCREENSHOT_GUIDE](SCREENSHOT_GUIDE.md), lưu phiên bản mới. Hình 20 cần cập nhật nếu đang hiển thị app khác 0011; chưa xác nhận ánh xạ toàn bộ tên ảnh tự đặt. Các ảnh gốc bảo toàn.
- Duyệt kết quả Bài 3 mới trước khi thay bộ lịch sử/đóng gói lại. Chưa merge main; không force push.
- Kiểm thử cùng một máy Windows; chưa kiểm thử máy vật lý khác hoặc lỗi executor đang hoạt động. Portable từ source checkout không kèm ảnh và Data Lake đã chạy đủ năm bài. Không chạy lại Bài 1/2 để làm đầy staging.
- Quyền phân phối runtime còn giới hạn F07; không công bố Public hoặc phát hành runtime mới.
