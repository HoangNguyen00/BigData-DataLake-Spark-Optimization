> Cập nhật 02/12/2026: các phần dưới ghi nhận lịch sử theo phiên kiểm thử. Hiện tại repository Private đã tồn tại, dự án làm việc có 24 ảnh, ba ZIP lịch sử giữ nguyên. Bản sửa fix/code-review chưa merge. Xem [CODE_REVIEW_FIX_REPORT.md](CODE_REVIEW_FIX_REPORT.md). Các câu “chưa tạo repository”, “thiếu ảnh”, “chưa chạy khôi phục mới” bên dưới chỉ mô tả thời điểm cũ.

# Hướng dẫn thực hành năm bài

## Chuẩn bị

Tại thư mục dự án chạy `. .\scripts\setup_env.ps1` rồi `.\scripts\check_spark_cluster.ps1`. Dùng Python bằng `& $env:PYSPARK_PYTHON`. Chỉ khởi động cluster nếu chưa chạy. Không cài lại môi trường.

## Bài 1: tổ chức Data Lake

1. Chuyển Excel sang CSV (src/00_prepare_data.py); sao chép Bronze và kiểm tra SHA-256.
2. Ép kiểu; tách trường bắt buộc lỗi, hóa đơn hủy, số lượng và giá không dương theo thứ tự ưu tiên. Giữ CustomerID thiếu và không tự loại dòng trùng.
3. Tính Revenue decimal; ghi Silver Parquet Snappy, partitionBy year/month.
4. Tổng hợp Gold theo tháng, Country, StockCode và đối chiếu doanh thu.

Ví dụ: `sales.withColumn('Revenue', (F.col('Quantity') * F.col('UnitPrice')).cast('decimal(28,6)'))`.

Lệnh gốc chỉ tham khảo, không chạy lại: `& $env:PYSPARK_PYTHON src/01_build_datalake.py`. Bronze 541909 dòng, Silver 530104, tách riêng 11805, 13 tháng; doanh thu bán hàng dương 10666684.544000 GBP. 132220 dòng hợp lệ thiếu CustomerID vẫn giữ. Bài tập: giải thích lý do giữ chúng khi tính doanh thu.

## Bài 2: tối ưu lưu trữ

1. Tạo CSV, Parquet không nén, Snappy, Snappy phân vùng.
2. Đối chiếu số dòng, doanh thu, số lượng và tổng mã băm dòng.
3. Truy vấn tháng 11/2011, groupBy Country; một warm-up, năm lần đo, luân phiên thứ tự.
4. So sánh trung vị, dung lượng và PartitionFilters.

Ví dụ: `sales.write.option('compression','snappy').partitionBy('year','month').parquet(path)`.

Lệnh gốc không chạy lại: `& $env:PYSPARK_PYTHON src/02_storage_optimization.py`. MiB: 61.750 / 12.833 / 7.713 / 5.213; trung vị giây: 0.525 / 0.333 / 0.305 / 0.322. Phân vùng giảm 91.56% dung lượng, Snappy không phân vùng nhanh nhất lần đo này. Bài tập: giải thích giảm dung lượng không bảo đảm nhanh nhất.

## Bài 3: tối ưu Spark

1. Chạy `& $env:PYSPARK_PYTHON src/03_spark_optimization.py`.
2. Cache: groupBy Country trên cùng Silver; `d.cache(); d.count()` materialize, ghi riêng chi phí. Kiểm tra InMemoryTableScan. Unpersist trước baseline và sau lần cache.
3. Join: dimension Country lấy từ dữ liệu thật, khóa duy nhất; tắt AQE và autoBroadcastJoinThreshold=-1. Hint merge/broadcast, kiểm tra SortMergeJoin/BroadcastHashJoin, tổng dòng/doanh thu.
4. AQE: cùng groupBy StockCode, cùng 32 shuffle partitions ban đầu; lưu kế hoạch sau collect, kiểm tra AdaptiveSparkPlan và coalesced thực tế.
5. Một warm-up, năm lần chính thức mỗi phương án, perf_counter, collect, trung vị và luân phiên. Dựng cache ngoài phép đo trước mỗi lần cache để baseline không dùng nhầm cache. Không xóa cache hệ điều hành/JVM. Chi phí cache gồm một warm-up và năm lần dựng chính thức.
6. Xem results/03_*. output_partitions là phân vùng đầu ra truy vấn, không phải tổng task.

Bài tập: tính chi phí tổng khi tái dùng một và mười lần; không mặc định tối ưu luôn nhanh hơn.

## Bài 4: theo dõi hiệu năng

1. Chạy `& $env:PYSPARK_PYTHON src/04_performance_monitoring.py --hold-ui`.
2. Workload lọc tháng 11/2011, cache, broadcast join, groupBy quốc gia/sản phẩm, sắp xếp. Ví dụ: `sc.setJobGroup('04-products','Reuse cached sales')`.
3. Mở URL thực in trên Terminal; xem Jobs, Stages, Executors, SQL, Storage. Không cộng Driver vào worker executor.
4. REST chọn stage attempt thành công cao nhất, mỗi stage/task index giữ task attempt thành công cao nhất. Không cộng trùng retry/speculative; tài nguyên attempt thất bại không nằm trong số tổng.
5. Đơn vị ms/bytes/records nằm trong tên trường; duration tại snapshot không gồm giữ UI. REST snapshot trong results; Event Log thật trong logs/events04.
6. Chụp xong nhấn Enter để unpersist và dừng session. Không có --hold-ui thì tự thoát.

Bài tập: phân biệt tổng executor run time và thời gian trôi qua; nhận xét GC/spill.

## Bài 5: ứng dụng phân tích

1. Chạy `& $env:PYSPARK_PYTHON src/05_retail_analytics_app.py`.
2. Kiểm tra chữ ký Silver; dùng Snappy phân vùng, cache tái sử dụng, AQE. Tính KPI, tháng, quốc gia và sản phẩm theo StockCode.
3. So sánh hai chiều exceptAll với cả ba Gold; không ghi đè Gold.
4. Lọc: `& $env:PYSPARK_PYTHON src/05_retail_analytics_app.py --year 2011 --month 11 --country France --output-dir results/filtered_france`.
5. Đối chiếu chữ ký phạm vi lọc với phép lọc độc lập và tổng các bảng với KPI. Gold toàn bộ kiểm tra riêng.
6. Xem CSV đầy đủ, JSON, dashboard PNG trong đúng thư mục. Không có giao dịch thì doanh thu/số lượng bằng 0.

Ví dụ `F.countDistinct('InvoiceNo')` đếm hóa đơn, không phải số dòng. CustomerID thiếu không tính là khách hàng. Doanh thu bán hàng dương không phải doanh thu thuần/lợi nhuận. Bài tập: giải thích tháng 12/2011 chưa đủ tháng và vì sao dùng StockCode thay Description làm khóa.
