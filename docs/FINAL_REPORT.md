# Báo cáo: xây dựng Data Lake và tối ưu ứng dụng Spark

## Mục tiêu và phạm vi

Dự án triển khai chuỗi xử lý dữ liệu bán lẻ từ dữ liệu gốc đến báo cáo tổng hợp, đồng thời thực nghiệm lưu trữ và tối ưu Spark. Hệ thống dùng Spark Standalone trên một máy vật lý Windows, một Master và một Worker. Data Lake là các thư mục cục bộ Bronze/Silver/Gold; chưa phải hệ lưu trữ phân tán nhiều máy. Không dùng HDFS, Delta Lake, Docker hay ứng dụng web.

## Cơ sở lý thuyết

Bronze bảo toàn nguồn, Silver chuẩn hóa và phân loại dữ liệu, Gold cung cấp tổng hợp phục vụ phân tích. Parquet lưu theo cột, hỗ trợ đọc các cột cần thiết; Snappy đánh đổi nén và chi phí giải nén. Phân vùng year/month hỗ trợ partition pruning khi bộ lọc phù hợp.

Cache giữ kết quả trung gian để tái sử dụng, cần action materialize và phải tính chi phí khởi tạo. Broadcast Join truyền bảng nhỏ tới executor, giảm nhu cầu shuffle phía bảng lớn; bảng chiều phải có khóa duy nhất để tránh nhân bản giao dịch. AQE dùng thống kê runtime để điều chỉnh kế hoạch, chẳng hạn gom các phân vùng shuffle nhỏ. Bật AQE không đồng nghĩa mọi kỹ thuật tối ưu đều đã xảy ra. Tham khảo [Spark 3.5.8 Performance Tuning](https://spark.apache.org/docs/3.5.8/sql-performance-tuning.html).

Spark cung cấp UI, REST API và Event Log để quan sát Jobs, Stages, Tasks và Executors. Application UI mặc định chỉ tồn tại khi ứng dụng còn chạy; Event Log được lưu để phân tích sau. Tham khảo [Monitoring](https://spark.apache.org/docs/3.5.8/monitoring.html) và [Web UI](https://spark.apache.org/docs/3.5.8/web-ui.html).

## Dữ liệu và tổ chức lưu trữ

[UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) gồm giao dịch từ 01/12/2010 đến 09/12/2011. Tệp gốc có 541909 dòng và tám cột bao gồm định danh. Không đồng nhất số đặc trưng do UCI mô tả với số cột thực tế trong tệp.

Bronze có 541909 dòng. Silver giữ 530104 dòng bán hàng hợp lệ, tách riêng 11805 dòng: hóa đơn hủy 9288, số lượng không dương 1336, giá không dương 1181; thiếu trường bắt buộc 0. Có 132220 dòng hợp lệ thiếu CustomerID vẫn giữ để không làm mất doanh thu. Không tự loại các dòng trùng hoàn toàn. Revenue dùng decimal; doanh thu bán hàng dương bằng 10666684.544000 GBP, không phải doanh thu thuần sau hoàn trả hoặc lợi nhuận.

Silver dùng Parquet Snappy, 13 thư mục year/month. Gold gồm monthly_sales, country_sales và product_sales. StockCode làm khóa sản phẩm, tránh Description thay đổi làm tách nhóm ngoài ý muốn.

## Kết quả Bài 2 đã chốt

| Phương án | Số tệp | MiB | Trung vị giây |

|---|---:|---:|---:|

| CSV | 2 | 61.750 | 0.525 |

| Parquet không nén | 2 | 12.833 | 0.333 |

| Parquet Snappy | 2 | 7.713 | 0.305 |

| Snappy phân vùng | 13 | 5.213 | 0.322 |

Phương án phân vùng giảm 91.56% dung lượng so CSV; Snappy không phân vùng có trung vị thấp nhất trong lần đo này. Tất cả 530104 dòng được bảo toàn theo chữ ký count/revenue/quantity/hash. Truy vấn tháng 11/2011 có 83369 dòng, 23 quốc gia, doanh thu 1509496.330000 GBP. Partition pruning PASS.

## Phương pháp Bài 3

Mỗi phương án có một warm-up và năm lần đo chính thức bằng perf_counter, kết quả dùng trung vị. Thứ tự phương án luân phiên; action collect kích hoạt tính toán. Không đổi cấu hình tài nguyên và không xóa cache OS/JVM. Cache dựng ngoài phép đo, ghi riêng từng chi phí; baseline chạy khi không còn Spark cache. Join/AQE tính cả dựng truy vấn và collect; cache đo collect sau khi dựng truy vấn.

Dimension quốc gia có khóa duy nhất từ dữ liệu thật. Baseline Join tắt AQE, autoBroadcastJoinThreshold=-1 và dùng hint merge; phương án chỉ gọi F.broadcast(dim). Sau action xác minh BroadcastHashJoin BuildRight, BroadcastExchange và distinct aggregate thuộc dimension; Revenue chỉ ở phía trái. AQE dùng cùng 32 shuffle partitions ban đầu, bắt buộc có AQEShuffleRead coalesced và số phân vùng đầu ra giảm, nếu không báo AQE_EXPERIMENT_NOT_MET; ghi số phân vùng đầu ra; số này không phải tổng task của ứng dụng.

## Phương pháp Bài 4

Workload lọc tháng 11/2011, cache, groupBy, broadcast join, sắp xếp và tái dùng cache cho phân tích sản phẩm. REST snapshot lưu jobs/stages/executors/task metrics. Chỉ tổng hợp stage attempt hoàn tất thành công cao nhất, giữ task attempt thành công cao nhất cho mỗi stage/index để tránh đếm trùng retry/speculative. Tổng này không bao gồm tài nguyên của attempt thất bại. Driver không được cộng vào worker executor hoặc cores. Trường thiếu được ghi N/A kèm lý do, không giả lập bằng 0. Duration tại snapshot không gồm thời gian giữ UI.

## Phương pháp Bài 5

Ứng dụng CLI kiểm tra Silver, thống kê KPI, tổng hợp tháng/quốc gia/sản phẩm, xuất CSV/JSON/PNG. Số hóa đơn là countDistinct InvoiceNo, khác số dòng. Khách hàng chỉ đếm CustomerID xác định. Các bảng đầy đủ được đối chiếu Gold bằng exceptAll hai chiều; bộ lọc được kiểm tra chữ ký theo đúng phạm vi và tổng doanh thu giữa bảng chi tiết và KPI. Báo cáo có lọc ghi thư mục riêng để giữ kết quả toàn bộ.

## Giới hạn và nhận xét

Dữ liệu khoảng nửa triệu dòng và Worker chỉ có hai cores trên cùng máy vật lý. Chi phí khởi tạo tác vụ, JIT và OS cache có thể ảnh hưởng đáng kể. Năm lần đo là mô tả của một môi trường, không chứng minh ưu thế trên mọi hệ thống. Cache có thể chỉ có lợi sau nhiều lần tái dùng; không cộng thời gian chờ ảnh vào phép đo. Không dùng tốc độ này để suy luận hiệu năng cụm nhiều máy. Hash tổng là kiểm tra hỗ trợ, có khả năng va chạm; đối chiếu Gold dùng so sánh chính xác hai chiều. Tháng 12/2011 chưa đủ tháng nên không diễn giải giảm doanh thu như xu hướng kinh doanh chắc chắn.

Các kết quả runtime mới nhất được bổ sung ở phần tiếp theo; nguồn số liệu là JSON/log thực tế, không sửa số để làm đẹp kết quả.

## Kết quả runtime đã xác minh

Bài 3 mới: `app-20261202133048-0014`, nguồn `results/code_review/03_optimization_metrics.json`, chờ duyệt thay bộ lịch sử. Các tệp `results/03_*` cũ giữ nguyên; broadcast cũ BuildLeft không chứng minh broadcast dimension. Bài 4 chỉ dùng app-20261202121322-0011, không chạy lại.

| Thực nghiệm | Phương án | Trung vị giây |
|---|---|---:|
| CACHE OPTIMIZATION | no_cache | 0.672380 |
| CACHE OPTIMIZATION | cache | 0.516323 |
| BROADCAST JOIN | sort_merge | 1.538892 |
| BROADCAST JOIN | broadcast | 1.130208 |
| ADAPTIVE QUERY EXECUTION | aqe_off | 3.617443 |
| ADAPTIVE QUERY EXECUTION | aqe_on | 1.007012 |

Dimension 38 khóa quốc gia duy nhất; 6 lần kiểm tra BuildRight PASS. Mọi phương án giữ 530104 dòng, 10666684.544000 GBP và 5588376 đơn vị. AQE có AQEShuffleRead coalesced, phân vùng đầu ra 32 → 1. Cache materialization (warm-up rồi năm lần đo): 2.535732, 1.416962, 1.361838, 1.136526, 1.392927, 1.393158 giây, ngoài thời gian collect. Kết quả một máy, không cam kết mọi workload đều nhanh hơn.

### Theo dõi hiệu năng

| Chỉ số | Giá trị |
|---|---|
| application_id | app-20261202121322-0011 |
| spark_master | spark://127.0.0.1:7077 |
| ui_url | http://127.0.0.1:4040 |
| application_duration_seconds_at_snapshot | 15.156607421875 |
| workload_and_collection_seconds | 13.360330899988185 |
| jobs | 14 |
| completed_stage_ids | 14 |
| successful_logical_tasks | 15 |
| active_worker_executors | 1 |
| total_worker_cores | 2 |
| executor_run_time_ms | 4135 |
| input_records | 613500 |
| input_bytes | 9675575 |
| shuffle_read_bytes | 190178 |
| shuffle_write_bytes | 125358 |
| jvm_gc_time_ms | 83 |
| memory_bytes_spilled | 0 |
| disk_bytes_spilled | 0 |
| event_log_directory | logs/events04 |
| cached_rows | 83369 |
| result | PASS |

Phạm vi: All completed workload stages at snapshot. Highest successful stage attempt; highest successful task attempt per stage/index. Failed/speculative duplicates excluded. Driver excluded from executor/core counts. Duration excludes subsequent UI hold.

### KPI toàn bộ

| Chỉ số | Giá trị |

|---|---|

| sales_rows | 530104 |

| positive_sales_revenue_gbp | 10666684.544000 |

| distinct_invoices | 19960 |

| known_customers | 4338 |

| units | 5588376 |

Gold đối chiếu toàn bộ: PASS. Bộ lọc France, 11/2011: {'sales_rows': 1544, 'positive_sales_revenue_gbp': '31758.710000', 'distinct_invoices': 64, 'known_customers': 39, 'units': 17889}. Đối chiếu phạm vi: PASS.

### Trạng thái bàn giao

Repository Private đã tồn tại; bản sửa trên fix/code-review, chưa merge main. Dự án làm việc giữ đủ 24 ảnh gốc (chưa ánh xạ toàn bộ tên chuẩn); repository source-only không chứa ảnh minh chứng. Ba ZIP lịch sử đã bàn giao được bảo toàn, chưa bao gồm bản sửa code review. Không tạo Word hoặc chụp ảnh tự động. Xem [báo cáo sửa](CODE_REVIEW_FIX_REPORT.md) về kiểm thử, đồng bộ và hình cần cập nhật. Runtime chưa đủ bằng chứng để tuyên bố đủ điều kiện phát hành công khai.
