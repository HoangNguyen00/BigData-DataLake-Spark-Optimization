> Cập nhật 02/12/2026: các phần dưới ghi nhận lịch sử theo phiên kiểm thử. Hiện tại repository Private đã tồn tại, dự án làm việc có 24 ảnh, ba ZIP lịch sử giữ nguyên. Bản sửa fix/code-review chưa merge. Xem [CODE_REVIEW_FIX_REPORT.md](CODE_REVIEW_FIX_REPORT.md). Các câu “chưa tạo repository”, “thiếu ảnh”, “chưa chạy khôi phục mới” bên dưới chỉ mô tả thời điểm cũ.

# Báo cáo kiểm thử thực tế



Ngày thực hiện: 02/12/2026, múi giờ Asia/Saigon. Môi trường dùng nguyên trạng .venv, Java 17 và Spark Standalone 1 Master/1 Worker, 2 cores. Không chạy lại Bài 1–2.



| Điều kiện | Kết quả | Minh chứng |

|---|---|---|

| Cú pháp Python mới và script hỗ trợ | PASS | compileall; logs/final_checks.log |

| Cú pháp PowerShell | PASS | PowerShell AST parser |

| Cluster và thư viện | PASS | logs/environment_validation.log |

| Chạy tuần tự Bài 3→4→5, fail-fast | PASS | logs/remaining_validation.log và logs/03_run_*, 04_run_*, 05_run_* |

| Cache: count materialize, tách chi phí, kế hoạch, kết quả, unpersist | PASS | results/03_optimization_metrics.json và execution_plans.txt |

| Join: khóa dimension duy nhất, SortMergeJoin/BroadcastHashJoin, count/revenue | PASS | results/03_execution_plans.txt |

| AQE: cùng 32 shuffle partitions, kế hoạch sau action, coalesced | PASS | results/03_execution_plans.txt |

| REST: không cộng Driver, task metrics thật, retry dedup | PASS | results/04_rest_snapshot.json |

| Không --hold-ui tự kết thúc | PASS | runner đã chuyển tiếp sang Bài 5 |

| --hold-ui giữ cache/session, Enter giải phóng và thoát | PASS | logs/hold_ui_validation.json, 04_hold_ui_test.log |

| Event Log kết thúc hợp lệ | PASS | logs/events04, kiểm tra SparkListenerApplicationEnd |

| Toàn bộ Silver đúng count/revenue và Gold exceptAll hai chiều | PASS | results/05_retail_summary.json |

| Bộ lọc year/month/country France 11/2011 | PASS | results/filtered_france, logs/05_filtered_execution.log |

| JSON/PNG và checksum tệp bảo vệ | PASS | logs/artifact_validation.json |

| CSV: tổng dòng và doanh thu đối chiếu JSON | PASS | logs/final_checks.log |

| Đóng gói khi thiếu ảnh bị từ chối | PASS | logs/export_guard_validation.log |

| Chụp đủ ảnh thủ công | CHƯA HOÀN THÀNH | Người dùng tiếp tục theo SCREENSHOT_GUIDE.md |



## Lỗi phát sinh và xử lý



Windows PowerShell với ErrorActionPreference=Stop coi thông báo WARN ở stderr của Spark là NativeCommandError, khiến lần gọi đầu bị dừng. Runner đổi sang Continue trong lúc gọi native command, sau đó kiểm tra LASTEXITCODE và dấu PASS, rồi khôi phục Stop. WARN không được dùng để kết luận thất bại tính toán.



Ghi tiếng Việt qua pipeline PowerShell→Python ban đầu mất dấu do encoding stdin. Đã ghi lại tài liệu UTF-8 trực tiếp và kiểm tra chuỗi tiếng Việt. Không ảnh hưởng dữ liệu gốc.



Lần kiểm tra ban đầu có Application UI chuyển sang 4041 do 4040 chưa được giải phóng. Chương trình luôn in sc.uiWebUrl thực tế. Lần xác minh chính chạy tuần tự và không thay tài nguyên giữa phương án.



Phạm vi đo cache được làm rõ: collect sau khi dựng truy vấn, không gồm chi phí materialize; join/AQE gồm dựng truy vấn và collect. Chỉ sửa mô tả metadata, giữ nguyên toàn bộ số đo runtime.



## Giới hạn kiểm thử



Không chủ động gây lỗi executor hoặc retry để kiểm tra tình huống cụm hỏng. Logic retry dedup được áp dụng lên snapshot thực, không giả lập dữ liệu. Không xác minh các ảnh cũ nằm ngoài workspace. Không tạo/chụp ảnh màn hình, không tạo Word. Nhánh xuất ZIP hoàn chỉnh chờ đủ ảnh; hiện đã kiểm tra cú pháp và guard từ chối ảnh thiếu, chưa kiểm thử đóng gói bộ ảnh hoàn chỉnh. PNG đã kiểm tra cấu trúc và xem trực tiếp dashboard. Cluster còn chạy sau kiểm thử; session giữ UI chỉ mở khi người dùng chạy lại --hold-ui.



## Tệp và thay đổi



Tạo mới src/practice_common.py, src/03_spark_optimization.py, src/04_performance_monitoring.py, src/05_retail_analytics_app.py; scripts/run_remaining_practices.ps1, export_report_materials.ps1, validate_deliverables.py, update_validation_report.py; README.md, requirements.txt; bốn tài liệu trong docs; kết quả 03_*, 04_*, 05_* cùng results/filtered_france; logs thực thi, snapshot kiểm thử và Event Log.



Không sửa mã nguồn Bài 1–2, setup/start/check/stop cluster, dữ liệu raw/benchmark/Data Lake, kết quả 01/02 và ảnh có sẵn. Các tệp mới được cập nhật trong quá trình sửa lỗi. Kiểm tra SHA-256 trước/sau ghi trong protected_before.json và artifact_validation.json.
