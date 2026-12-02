# Runtime manifest và nguồn gốc bộ bàn giao



## Phiên bản và giấy phép



| Thành phần | Phiên bản/phương án | Giấy phép và nguồn |

|---|---|---|

| Java | Microsoft OpenJDK 17.0.21.1, ZIP Windows x64, release repack -1 | GPLv2 + Classpath Exception và các notice đi kèm runtime/java/legal; https://learn.microsoft.com/java/openjdk/download |

| Python | CPython 3.11.9 x64 Embeddable application-local | PSF License và third-party notices; https://www.python.org/downloads/release/python-3119/ |

| PySpark / Spark | 3.5.8; wheel dựng trước từ sdist chính thức | Apache-2.0, LICENSE/NOTICE và bundled dependency licenses trong wheel |

| Scala | 2.12.18, JAR đi kèm Spark | BSD-3-Clause và notices trong phân phối Spark |

| Hadoop Client | 3.3.4, JAR đi kèm Spark | Apache-2.0 và third-party notices trong Spark |

| Hadoop Native | Windows 3.3.5, giữ binary của dự án | Binary khớp cdarlint/winutils/hadoop-3.3.5/bin; Apache Hadoop upstream LICENSE/NOTICE kèm theo; quyền phân phối bản build không chính thức chưa xác minh đầy đủ |

| VC2010 dependency | MSVCR100/MSVCP100 10.0.40219.1 lấy từ cab của bộ VC2010 SP1 chính thức | Microsoft EULA trong runtime/licenses/VC2010-EULA.rtf; không cài vào hệ thống |

| Dữ liệu Online Retail | Bản Excel gốc và CSV chuyển đổi | CC BY 4.0, Chen (2015), UCI; xem DATA_ATTRIBUTION.md |



## Giới hạn giấy phép cần giữ khi chuyển giao



Kho binary cdarlint/winutils không có LICENSE rõ ràng ở trang gốc đã kiểm tra. Đã đối chiếu SHA-256 binary đang dùng với upstream, giữ Apache Hadoop LICENSE/NOTICE, nhưng điều này không chứng minh đầy đủ quyền phân phối mọi thành phần của bản build bên thứ ba. Chưa xác minh tư cách cấp phép của đơn vị phân phối đối với VC Redistributable. Không tuyên bố đã hoàn tất rà soát quyền phát hành công khai. Bộ ZIP hiện là bộ đánh giá/bàn giao kỹ thuật trong phạm vi dự án; người phân phối cần giải quyết các quyền và nghĩa vụ trước phát hành rộng rãi.

Java GPLv2/ClassPath Exception có nghĩa vụ phân phối riêng; giữ nguyên legal/notice và tham chiếu mã nguồn tương ứng: https://github.com/microsoft/openjdk-jdk17u/tree/release/jdk-17.0.21.1_2. Liên kết nguồn không tự nó thay thế việc đánh giá nghĩa vụ GPL của người phân phối.

Microsoft mô tả điều kiện phân phối VC tại https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist. Không chạy bộ cài VC; chỉ giải nén trong workspace. Phiên bản DLL trích xuất 10.0.40219.1 được ghi chính xác, không gọi là DLL .325 chỉ vì tên phiên bản gói tải.



## Xác minh nguồn



Java ZIP khớp SHA-256 do Microsoft công bố. Python tải qua HTTPS chính thức; python.exe có Authenticode Valid (PSF); ZIP được ghi SHA-256 nội bộ. Metadata windows-3.11.9.json hiện trỏ biến thể embeddable tái đóng gói khác tên/hash, vì vậy không dùng hash đó để tuyên bố xác minh ZIP embed-amd64 gốc. Bộ VC tải từ liên kết Microsoft Learn, chữ ký Authenticode Valid (Microsoft). Các hash sau là hash đã đo từ file nhận được; chỉ Java có đối chiếu file SHA chính thức độc lập trong lần xây dựng này.



| Tệp tải | Bytes | SHA-256 | Nguồn |

|---|---:|---|---|

| vcredist2010_x64.exe | 10277328 | f3b7a76d84d23f91957aa18456a14b4e90609e4ce8194c5653384ed38dada6f3 | https://download.microsoft.com/download/1/6/5/165255E7-1014-4D0A-B094-B6A430A6BFFC/vcredist_x64.exe |

| java.zip | 187838519 | 364901796b376c427b4a0ff1caebc7ed37c0b055d6a1846b2e2258fc3b166683 | https://aka.ms/download-jdk/microsoft-jdk-17.0.21.1-1-windows-x64.zip |

| java.sha256.txt | 105 | a67eee2ed7a3ffa02f8c14ef02d75346b41d52871a378720ed20381a6e8eec97 | https://aka.ms/download-jdk/microsoft-jdk-17.0.21.1-1-windows-x64.zip.sha256sum.txt |

| python-3.11.9-embed-amd64.zip | 11249023 | 009d6bf7e3b2ddca3d784fa09f90fe54336d5b60f0e0f305c37f400bf83cfd3b | https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip |

| python-release.json | 10395 | 4c7835f4258301aeb8a9e228c4c69325166a35c807f84e12df77658c2ce53584 | https://www.python.org/ftp/python/3.11.9/windows-3.11.9.json |

| python-LICENSE.txt | 13936 | 3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf | https://raw.githubusercontent.com/python/cpython/v3.11.9/LICENSE |

| hadoop-Apache-LICENSE.txt | 15217 | fa8e3b89be48cb181a94c68f24e108606faeed435d4fed4550c52c2cb7221e85 | https://raw.githubusercontent.com/apache/hadoop/rel/release-3.3.5/LICENSE.txt |

| hadoop-Apache-NOTICE.txt | 1541 | bd8d44431e4ce7a8d03d194d6d11f6d1b3206de594885825ef7ce98ee40c456e | https://raw.githubusercontent.com/apache/hadoop/rel/release-3.3.5/NOTICE.txt |

| hadoop-upstream.dll | 84992 | d3dd64afdc85f2a7eb5345abf2ecaa744b0a157de40859313337d47f81ee1c7b | https://raw.githubusercontent.com/cdarlint/winutils/master/hadoop-3.3.5/bin/hadoop.dll |

| winutils-upstream.exe | 112640 | a0ca6e358357c41ef56ebdb02c38e4a4d55da7ca7a13001678bb2ef7d644adea | https://raw.githubusercontent.com/cdarlint/winutils/master/hadoop-3.3.5/bin/winutils.exe |



## Dung lượng runtime giải nén trước setup



| Thư mục | Bytes | MiB |

|---|---:|---:|

| runtime/java | 319227950 | 304.439 |

| runtime/python | 21665537 | 20.662 |

| runtime/wheels | 365000232 | 348.091 |

| runtime/hadoop | 1634976 | 1.559 |

| runtime/licenses | 547358 | 0.522 |



## Wheelhouse khóa đầy đủ



requirements-lock.txt lấy từ pip freeze --all của môi trường đã hoạt động, gồm phụ thuộc gián tiếp, pip và setuptools. Wheelhouse không phải bản sao site-packages/.venv. PySpark sdist đã được dựng wheel trên máy xây dựng; máy nhận không cần build dependencies. Tất cả license tìm thấy trong wheel được giữ trong runtime/licenses/wheels; các giấy phép Spark/JAR vẫn nằm nguyên trong wheel.



| Wheel | Bytes | SHA-256 |

|---|---:|---|

| contourpy-1.3.3-cp311-cp311-win_amd64.whl | 225234 | 3519428f6be58431c56581f1694ba8e50626f2dd550af225f82fb5f5814d2a42 |

| cycler-0.12.1-py3-none-any.whl | 8321 | 85cef7cff222d8644161529808465972e51340599459b8ac3ccbac5a854e0d30 |

| et_xmlfile-2.0.0-py3-none-any.whl | 18059 | 7a91720bc756843502c3b7504c77b8fe44217c85c537d85037f0f536151b2caa |

| fonttools-4.69.1-cp311-cp311-win_amd64.whl | 1862650 | 0bac72578753c83e902f44be7c881b8b415569da7ce815a192603729ef30eba8 |

| kiwisolver-1.5.1-cp311-cp311-win_amd64.whl | 70744 | 1a7587dc335f2c0f5bd577fd0540bd16c66006bdb60f759a1059f025e6c4f071 |

| matplotlib-3.11.2-cp311-cp311-win_amd64.whl | 9329982 | a24d5fd36e4f0e742c3851dcd20810e56a95633a342e4bf6cb591c678e8fe61f |

| numpy-2.4.6-cp311-cp311-win_amd64.whl | 12608406 | 1e254a00cdf42b1e4d5b3d68d33af63268d41340d8885df2ab6470f2e1500147 |

| openpyxl-3.1.5-py2.py3-none-any.whl | 250910 | 5282c12b107bffeef825f4617dc029afaf41d0ea60823bbb665ef3079dc79de2 |

| packaging-26.4-py3-none-any.whl | 140049 | 81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2 |

| pandas-3.1.2-cp311-cp311-win_amd64.whl | 10900220 | 8d05bf79cd3527d60b2d43f64f3463ed959697e5eada0e26dcfb742d49058441 |

| pillow-13.0.0-cp311-cp311-win_amd64.whl | 7278471 | d7710eb676e9bb68965cb045be0d333b4c0d7f9dfbaa7fbf121385b1588683d3 |

| pip-26.3-py3-none-any.whl | 1950951 | f3b60b20ffaadd4415ed7957212a38ac63fa4c5fa375bd0f4a797777940fad13 |

| py4j-0.10.9.9-py2.py3-none-any.whl | 203008 | c7c26e4158defb37b0bb124933163641a2ff6e3a3913f7811b0ddbe07ed61533 |

| pyparsing-3.3.3-py3-none-any.whl | 126420 | ece8c00a69cf01b45d0b1dedabb469c90d8caf996d4fda40f147627a122849a4 |

| pyspark-3.5.8-py2.py3-none-any.whl | 318353049 | 233b53534d779a5fd03c07cba5d1e652a867b76fb01597edb005218a55481acc |

| python_dateutil-4.0.0-py3-none-any.whl | 92853 | a5e246f79eb80475e691bf93862cead98decd8a498cf53ba0516fcdc0f50dc1c |

| setuptools-65.5.0-py3-none-any.whl | 1232695 | f62ea9da9ed6289bfe868cd6845968a2c854d1427f8548d52cae02a42b4f0356 |

| tzdata-2026.6-py2.py3-none-any.whl | 348210 | 0a10eec6e13ef16b627fabed9a5f2ba61a62b1c67f327305f4e7e412a70b4aec |



Manifest từng tệp runtime: runtime/checksums.json (SHA-256). Bản CSV đầy đủ: docs/RUNTIME_FILES.csv. Kiểm tra checksum trước cài đặt không thay thế xác minh nguồn hoặc nghĩa vụ giấy phép.



Python chỉ cài gói từ wheel cục bộ. Không cài venv hoặc dùng Python hệ thống; CPython Embeddable đã được cấu hình ._pth riêng để bật site-packages/import site. Phạm vi hỗ trợ là đúng bộ phiên bản và workload đã kiểm thử, không cam kết tương đương một bản Python phát triển đầy đủ.


## Rà soát F07 ngày 02/12/2026

Chưa đủ căn cứ tuyên bố runtime đủ điều kiện phát hành công khai. Hash xác nhận toàn vẹn, không cấp quyền phân phối.

- Hadoop Native lấy binary từ [cdarlint/winutils](https://github.com/cdarlint/winutils), không phải Apache phát hành binary chính thức. GitHub metadata tại lần kiểm tra trả license=null. LICENSE/NOTICE [Apache Hadoop 3.3.5](https://github.com/apache/hadoop/tree/rel/release-3.3.5) được giữ, nhưng chưa xác minh toàn bộ nguồn build, giấy phép dependency và quyền phân phối binary Windows này.
- VC2010 lấy installer Microsoft khóa SHA; staging giữ EULA 1033/eula.rtf, chỉ giải nén DLL application-local. [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist?view=msvc-170) đặt điều kiện giấy phép Visual Studio khi phân phối; chưa xác minh quyền của chủ bộ bàn giao và danh sách DLL theo EULA đúng phiên bản 2010. Tài liệu hiện tại không thay thế EULA 2010.
- Microsoft OpenJDK giữ legal/license của ZIP. [FAQ chính thức](https://learn.microsoft.com/en-us/java/openjdk/faq) mô tả GPLv2 với Classpath Exception; phải đáp ứng nghĩa vụ nguồn/thông báo khi phân phối. Chưa kiểm toán nghĩa vụ phát hành đầy đủ.
- Python giữ PSF LICENSE; wheel giữ dist-info/license, Spark/JAR giữ license trong wheel. Nguồn/hash khóa trong PINNED_RUNTIME_SOURCES.json và WHEEL_SOURCES.json. Chưa đánh giá pháp lý toàn bộ dependency/JAR hoặc cung cấp bộ corresponding source hoàn chỉnh.

Repository Private chỉ chứa nguồn/tài liệu/kết quả nhỏ. Ba ZIP cũ bảo toàn lịch sử; trạng thái private hay checksum đúng không đồng nghĩa quyền phân phối được xác nhận. Không phát hành ZIP runtime mới trong đợt này.
