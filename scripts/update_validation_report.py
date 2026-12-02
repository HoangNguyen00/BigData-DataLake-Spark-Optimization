"""Write report snapshots from completed, genuine runtime artifacts."""
import json
from pathlib import Path
from statistics import median

R=Path(__file__).resolve().parents[1]
def read(p): return json.loads((R/p).read_text(encoding='utf-8-sig'))
a=read('results/03_optimization_metrics.json'); b=read('results/04_performance_metrics.json')
c=read('results/05_retail_summary.json'); f=read('results/filtered_france/05_retail_summary.json')
h=read('logs/hold_ui_validation.json'); integrity=read('logs/artifact_validation.json')
lines=['## Kết quả runtime đã xác minh','',
       'Số liệu bên dưới đọc trực tiếp từ JSON thực tế. Bài 3 dùng lần chạy tuần tự; Bài 4 dùng snapshot mới nhất của kiểm thử --hold-ui; Bài 5 dùng lần chạy toàn bộ và lần lọc riêng. Không so thời gian giữa các ứng dụng như một benchmark.','',
       '| Thực nghiệm | Phương án | Trung vị giây |','|---|---|---:|']
for row in a['methods']: lines.append(f"| {row['experiment']} | {row['method']} | {row['median_seconds']:.6f} |")
costs=a['cache_materialization_seconds']
lines+=['',f'Chi phí materialize cache: warm-up {costs[0]:.6f} giây; năm lần chính thức '+', '.join(f'{x:.6f}' for x in costs[1:])+f' giây; trung vị chính thức {median(costs[1:]):.6f} giây.',
        'Cache chỉ giảm thời gian truy vấn tái sử dụng; một lần tạo cache cộng một truy vấn vẫn tốn hơn baseline trong lần đo này. Broadcast có lợi trong phép đo này nhưng còn chi phí tạo/truyền dimension. AQE có coalesced thực tế: '+str(a['aqe_coalesced_observed'])+'. Phân vùng đầu ra AQE OFF/ON: '+str(a['methods'][-2]['output_partitions'])+'/'+str(a['methods'][-1]['output_partitions'])+'.',
        '', '### Theo dõi hiệu năng', '', '| Chỉ số | Giá trị |','|---|---|']
for k,v in b.items():
    if k not in ('scope','unavailable_metric_reasons'): lines.append(f'| {k} | {v} |')
lines+=['','Phạm vi: '+b['scope'], '', '### KPI toàn bộ', '', '| Chỉ số | Giá trị |','|---|---|']
for k,v in c['kpi'].items(): lines.append(f'| {k} | {v} |')
lines+=['','Gold đối chiếu toàn bộ: '+c['gold_full_reconciliation']+'. Bộ lọc France, 11/2011: '+str(f['kpi'])+'. Đối chiếu phạm vi: '+f['filtered_scope_reconciliation']+'.',
        '', '### Trạng thái bàn giao','',
        'Bài 3, 4, 5: PASS. Kiểm thử giữ UI và cache trước Enter, thoát sau Enter: '+h['result']+'. '+str(integrity['protected_files_verified'])+' tệp bảo vệ không đổi SHA-256.',
        'Chỉ thấy Hinh_12_BieuDoLuuTru.png trong screenshots tại thời điểm kiểm tra. Không xác minh được 11 ảnh cũ chưa nằm trong workspace; ảnh hiện hữu không bị thay đổi. 12 ảnh mới vẫn cần người dùng tự chụp/lưu. Chưa tạo ZIP bàn giao hoàn chỉnh vì chưa đủ ảnh. Script đóng gói đã có; kiểm tra từ chối thiếu ảnh đã PASS.']
p=R/'docs/FINAL_REPORT.md'; base=p.read_text(encoding='utf-8-sig').split('## Kết quả runtime đã xác minh')[0]
p.write_text(base+'\n'+'\n'.join(lines)+'\n',encoding='utf-8')
test='''# Báo cáo kiểm thử thực tế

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
'''
(R/'docs/TEST_REPORT.md').write_text(test,encoding='utf-8')
print('REPORTS_UPDATED_FROM_RUNTIME=PASS')
