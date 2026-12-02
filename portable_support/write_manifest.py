import hashlib
import json
from pathlib import Path

R=Path(__file__).resolve().parents[1]; S=R/'portable_build/06_BaiTapNhom_Portable'
sources=json.loads((R/'portable_build/downloads/sources.json').read_text())
inventory=json.loads((R/'portable_build/runtime_inventory.json').read_text())
lines=['# Runtime manifest và nguồn gốc bộ bàn giao','',
       '## Phiên bản và giấy phép','',
       '| Thành phần | Phiên bản/phương án | Giấy phép và nguồn |','|---|---|---|',
       '| Java | Microsoft OpenJDK 17.0.21.1, ZIP Windows x64, release repack -1 | GPLv2 + Classpath Exception và các notice đi kèm runtime/java/legal; https://learn.microsoft.com/java/openjdk/download |',
       '| Python | CPython 3.11.9 x64 Embeddable application-local | PSF License và third-party notices; https://www.python.org/downloads/release/python-3119/ |',
       '| PySpark / Spark | 3.5.8; wheel dựng trước từ sdist chính thức | Apache-2.0, LICENSE/NOTICE và bundled dependency licenses trong wheel |',
       '| Scala | 2.12.18, JAR đi kèm Spark | BSD-3-Clause và notices trong phân phối Spark |',
       '| Hadoop Client | 3.3.4, JAR đi kèm Spark | Apache-2.0 và third-party notices trong Spark |',
       '| Hadoop Native | Windows 3.3.5, giữ binary của dự án | Binary khớp cdarlint/winutils/hadoop-3.3.5/bin; Apache Hadoop upstream LICENSE/NOTICE kèm theo; quyền phân phối bản build không chính thức chưa xác minh đầy đủ |',
       '| VC2010 dependency | MSVCR100/MSVCP100 10.0.40219.1 lấy từ cab của bộ VC2010 SP1 chính thức | Microsoft EULA trong runtime/licenses/VC2010-EULA.rtf; không cài vào hệ thống |',
       '| Dữ liệu Online Retail | Bản Excel gốc và CSV chuyển đổi | CC BY 4.0, Chen (2015), UCI; xem DATA_ATTRIBUTION.md |',
       '', '## Giới hạn giấy phép cần giữ khi chuyển giao','',
       'Kho binary cdarlint/winutils không có LICENSE rõ ràng ở trang gốc đã kiểm tra. Đã đối chiếu SHA-256 binary đang dùng với upstream, giữ Apache Hadoop LICENSE/NOTICE, nhưng điều này không chứng minh đầy đủ quyền phân phối mọi thành phần của bản build bên thứ ba. Chưa xác minh tư cách cấp phép của đơn vị phân phối đối với VC Redistributable. Không tuyên bố đã hoàn tất rà soát quyền phát hành công khai. Bộ ZIP hiện là bộ đánh giá/bàn giao kỹ thuật trong phạm vi dự án; người phân phối cần giải quyết các quyền và nghĩa vụ trước phát hành rộng rãi.',
       'Java GPLv2/ClassPath Exception có nghĩa vụ phân phối riêng; giữ nguyên legal/notice và tham chiếu mã nguồn tương ứng: https://github.com/microsoft/openjdk-jdk17u/tree/release/jdk-17.0.21.1_2. Liên kết nguồn không tự nó thay thế việc đánh giá nghĩa vụ GPL của người phân phối.',
       'Microsoft mô tả điều kiện phân phối VC tại https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist. Không chạy bộ cài VC; chỉ giải nén trong workspace. Phiên bản DLL trích xuất 10.0.40219.1 được ghi chính xác, không gọi là DLL .325 chỉ vì tên phiên bản gói tải.',
       '', '## Xác minh nguồn','',
       'Java ZIP khớp SHA-256 do Microsoft công bố. Python tải qua HTTPS chính thức; python.exe có Authenticode Valid (PSF); ZIP được ghi SHA-256 nội bộ. Metadata windows-3.11.9.json hiện trỏ biến thể embeddable tái đóng gói khác tên/hash, vì vậy không dùng hash đó để tuyên bố xác minh ZIP embed-amd64 gốc. Bộ VC tải từ liên kết Microsoft Learn, chữ ký Authenticode Valid (Microsoft). Các hash sau là hash đã đo từ file nhận được; chỉ Java có đối chiếu file SHA chính thức độc lập trong lần xây dựng này.',
       '', '| Tệp tải | Bytes | SHA-256 | Nguồn |','|---|---:|---|---|']
for x in sources:
    if 'sha256' in x: lines.append(f"| {x['file']} | {x['bytes']} | {x['sha256']} | {x['url']} |")
lines+=['','## Dung lượng runtime giải nén trước setup','','| Thư mục | Bytes | MiB |','|---|---:|---:|']
for part in ['java','python','wheels','hadoop','licenses']:
    size=sum(p.stat().st_size for p in (S/'runtime'/part).rglob('*') if p.is_file())
    lines.append(f'| runtime/{part} | {size} | {size/1048576:.3f} |')
lines+=['','## Wheelhouse khóa đầy đủ','',
       'requirements-lock.txt lấy từ pip freeze --all của môi trường đã hoạt động, gồm phụ thuộc gián tiếp, pip và setuptools. Wheelhouse không phải bản sao site-packages/.venv. PySpark sdist đã được dựng wheel trên máy xây dựng; máy nhận không cần build dependencies. Tất cả license tìm thấy trong wheel được giữ trong runtime/licenses/wheels; các giấy phép Spark/JAR vẫn nằm nguyên trong wheel.','',
       '| Wheel | Bytes | SHA-256 |','|---|---:|---|']
for p in sorted((S/'runtime/wheels').glob('*.whl')):
    lines.append(f'| {p.name} | {p.stat().st_size} | {hashlib.sha256(p.read_bytes()).hexdigest()} |')
lines+=['','Manifest từng tệp runtime: runtime/checksums.json (SHA-256). Bản CSV đầy đủ: docs/RUNTIME_FILES.csv. Kiểm tra checksum trước cài đặt không thay thế xác minh nguồn hoặc nghĩa vụ giấy phép.','',
       'Python chỉ cài gói từ wheel cục bộ. Không cài venv hoặc dùng Python hệ thống; CPython Embeddable đã được cấu hình ._pth riêng để bật site-packages/import site. Phạm vi hỗ trợ là đúng bộ phiên bản và workload đã kiểm thử, không cam kết tương đương một bản Python phát triển đầy đủ.']
text='\n'.join(lines)+'\n'
(R/'docs/RUNTIME_MANIFEST.md').write_text(text,encoding='utf-8')
import csv
with (R/'docs/RUNTIME_FILES.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=['path','bytes','sha256']); w.writeheader(); w.writerows(inventory)
print('RUNTIME_MANIFEST_WRITTEN')
