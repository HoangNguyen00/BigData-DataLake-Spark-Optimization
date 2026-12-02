# Hướng dẫn đúng 12 hình còn lại

Không tự động chụp màn hình. Không tạo ảnh Terminal từ văn bản. Người dùng tự chụp trực tiếp; PNG biểu đồ là kết quả tính toán thật có thể sao chép. Chưa xác nhận hoàn tất ảnh. Trong thư mục hiện chỉ thấy ảnh số 12, cần bổ sung các ảnh cũ đang lưu nơi khác trước khi đóng gói.

Chuẩn bị PowerShell:

```powershell
Set-Location ${PROJECT_ROOT}
. .\scripts\setup_env.ps1
```

Với Bài 3, dùng log mới nhất đã chạy để không phải benchmark lại: `$log03 = Get-ChildItem logs/03_run_*.log | Sort-Object LastWriteTime -Descending | Select-Object -First 1` rồi `Get-Content $log03.FullName`. Có thể chạy trực tiếp `& $env:PYSPARK_PYTHON src/03_spark_optimization.py` nếu muốn đo lại; kết quả mới có thể thay đổi.

| Tên file | Lệnh PowerShell | Nội dung cần chụp và thông tin bắt buộc | Chú thích báo cáo |
|---|---|---|---|
| Hinh_13_Cache.png | `Get-Content $log03.FullName` | CACHE OPTIMIZATION: no_cache/cache, 5 lần đo, trung vị và CACHE_MATERIALIZATION_SECONDS | So sánh cache, chi phí tạo cache tách riêng |
| Hinh_14_BroadcastJoin.png | `Get-Content $log03.FullName` và `Get-Content results/03_execution_plans.txt` | BROADCAST JOIN, thời gian, SortMergeJoin và BroadcastHashJoin | Dimension quốc gia khóa duy nhất, hai kết quả tương đương |
| Hinh_15_AQE.png | `Get-Content $log03.FullName` và `Get-Content results/03_execution_plans.txt` | AQE OFF/ON, AdaptiveSparkPlan, AQEShuffleRead coalesced, phân vùng đầu ra | AQE thực sự gom phân vùng sau shuffle |
| Hinh_16_BieuDoToiUuSpark.png | `Copy-Item results/03_optimization_comparison.png screenshots/Hinh_16_BieuDoToiUuSpark.png` | PNG có đủ cache/join/AQE và đơn vị giây | Trung vị năm lần đo trên cùng cấu hình |
| Hinh_17_SparkJobs.png | `& $env:PYSPARK_PYTHON src/04_performance_monitoring.py --hold-ui` | Giữ Terminal mở, mở thủ công URL SPARK_WEB_UI rồi tab Jobs; App ID và Job Groups 04-cache/04-country/04-products | Các công việc thực tế của workload giám sát |
| Hinh_18_SparkStages.png | Dùng cùng tiến trình --hold-ui hình 17, không chạy ứng dụng thứ hai | Tab Stages; stage ID, trạng thái, tasks, duration, input/shuffle | Các stage và trao đổi dữ liệu của ứng dụng |
| Hinh_19_SparkExecutors.png | Dùng cùng tiến trình --hold-ui hình 17 | Tab Executors; hàng driver và executor riêng, cores, tasks, GC, shuffle; có thể xem thêm SQL/Storage để kiểm tra cache | Executor thực tế và tài nguyên, không cộng driver |
| Hinh_20_ThongKeHieuNang.png | `Get-Content results/04_monitoring_summary.txt` trong Terminal thứ hai | Application ID, master, jobs/stages/tasks, worker executors/cores, run time/input/shuffle/GC/spill và phạm vi đo. Terminal chính phải có PRACTICE_04_RESULT=PASS | Tổng hợp REST tại snapshot trước thời gian giữ UI |
| Hinh_21_UngDungTongHop.png | `& $env:PYSPARK_PYTHON src/05_retail_analytics_app.py` sau khi nhấn Enter kết thúc Bài 4 | RETAIL ANALYTICS, KPI, 530104 dòng, 10666684.544000 GBP; hóa đơn và khách hàng là distinct | KPI bán hàng dương trên toàn bộ Silver |
| Hinh_22_DoanhThuTheoThang.png | Xem phần MONTHLY SALES của lần chạy hình 21 hoặc `Import-Csv results/05_monthly_sales.csv | Format-Table` | year/month, SalesRows, Revenue, đủ 13 tháng | Doanh thu tháng, lưu ý 12/2011 chưa đủ tháng |
| Hinh_23_TopQuocGiaSanPham.png | `Import-Csv results/05_country_sales.csv | Select-Object -First 10 | Format-Table; Import-Csv results/05_product_sales.csv | Select-Object -First 10 | Format-Table` | Top 10 Country, StockCode, Revenue; Units của sản phẩm; DATA RECONCILIATION và PASS trong log chạy | Quốc gia/sản phẩm xếp theo doanh thu, đã đối chiếu Gold |
| Hinh_24_BieuDoTongHop.png | `Copy-Item results/05_retail_dashboard.png screenshots/Hinh_24_BieuDoTongHop.png` | Ba biểu đồ tháng/quốc gia/sản phẩm, đơn vị GBP | Biểu đồ tổng hợp từ số liệu thực tế |

Sau hình 20, quay về Terminal chính nhấn Enter. Không dừng cluster. Spark UI thường ở 4040 nhưng có thể là 4041 hoặc cổng khác; luôn dùng URL thực được in. Các tab có đường dẫn /jobs/, /stages/, /executors/, /SQL/, /storage/ tương ứng.


## Hình cần cập nhật sau code review

Giữ nguyên 24 ảnh gốc; người dùng tự chụp/lưu bản mới với tên hoặc thư mục phiên bản mới. Không dùng lệnh Copy-Item đè Hinh_16 cũ trong bảng hướng dẫn lịch sử.

| Hình chuẩn | Nội dung cần chụp mới |
|---|---|
| Hinh_13_Cache.png | logs/code_review/03_run.log: cache/no_cache, năm lần đo và chi phí tạo cache, app-20261202133048-0014 |
| Hinh_14_BroadcastJoin.png | Log mới và results/code_review/03_execution_plans.txt: SortMergeJoin, BroadcastHashJoin BuildRight, BroadcastExchange ở dimension Country/CountryLabel, 38 khóa duy nhất |
| Hinh_15_AQE.png | AQEShuffleRead coalesced và phân vùng 32 → 1, cùng app mới |
| Hinh_16_BieuDoToiUuSpark.png | Mở results/code_review/03_optimization_comparison.png, chụp thủ công, giữ ảnh cũ |

Bốn hình 13–16 cần cập nhật để cùng bộ thí nghiệm Bài 3. Hình 20 đối chiếu app-20261202121322-0011: jobs14/stages14/tasks15/executor1/cores2/runtime4135ms/GC83ms. Nếu ảnh 20 dùng phiên khác, chụp lại từ results/04_monitoring_summary.txt. Chưa xác nhận ánh xạ các tên ảnh tự đặt nên không khẳng định ảnh hiện hữu đúng phiên. Các hình khác không bắt buộc thay vì F01–F05. Đọc log mới bằng Get-Content -Encoding UTF8; log không tái tạo UI sống của phiên đã kết thúc.
