# NetGuard Hybrid IDS

Project học tập minh họa phát hiện hành vi đăng nhập bất thường bằng cách kết hợp:
- Rule-based detection: cảnh báo khi số lần đăng nhập thất bại trong 60 giây đạt ngưỡng (mặc định 5).
- One-Class SVM (OCSVM, kernel RBF): học vùng hành vi bình thường từ dữ liệu normal-only và đánh dấu mẫu nằm ngoài vùng này.
- Hybrid decision: tổng hợp hai kết quả thành LOW / MEDIUM / HIGH; không tự động chặn chỉ dựa vào ML.
- Response simulation: quản trị viên có thể chặn/gỡ chặn IP trong bộ nhớ của ứng dụng.

> Đây là mô hình lab dùng dữ liệu tổng hợp. Ứng dụng không thu gói tin, không đọc log trực tiếp từ máy chủ và không sửa firewall thật.

## 1. Yêu cầu
- Windows 10/11, Linux hoặc macOS
- Python 3.10–3.12 (khuyến nghị 3.11)
- Kết nối Internet lần đầu để cài thư viện Python

## 2. Cài đặt trên Windows
Mở CMD/PowerShell tại thư mục `NetGuard-Hybrid-IDS`:

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts\generate_data.py
python scripts\train_model.py
python app.py
```

Hoặc trên Windows, chạy `run_windows.bat` để tự tạo môi trường, cài thư viện, huấn luyện lần đầu và mở ứng dụng. Trên Linux/macOS có thể chạy `bash run_linux.sh`.\n\nMở trình duyệt tại: http://127.0.0.1:5000

Nếu `py` không nhận diện, dùng `python` thay thế.

## 3. Cài đặt trên Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python scripts/generate_data.py
python scripts/train_model.py
python app.py
```

## 4. Thử nghiệm trên giao diện
1. Chọn một kịch bản ở mục “Nạp kịch bản mẫu”.
2. Nhấn “Nạp dữ liệu” để phân tích bằng Rule + OCSVM.
3. Xem riêng kết quả Rule-based, kết quả OCSVM, decision score và kết luận kết hợp.
4. Chọn “Chặn IP mô phỏng” hoặc “Gỡ chặn IP” để xem lịch sử hành động.
5. Có thể nhập đặc trưng thủ công hoặc tải CSV có các cột bên dưới.

## 5. Định dạng CSV
Bắt buộc có các cột:
`failed_count_60s, failed_count_300s, success_count_60s, failure_ratio, unique_accounts, avg_interval, success_after_failure, off_hours`

Có thể thêm cột `ip`. Mỗi lần tải tối đa 500 dòng, dung lượng file tối đa 2 MB.

## 6. Dữ liệu và huấn luyện
- `data/normal_train.csv`: 1.800 mẫu tổng hợp được thiết kế là bình thường; chỉ tập này được dùng để fit OCSVM.
- `data/test_labeled.csv`: 300 mẫu bình thường và 300 mẫu bất thường tổng hợp, có nhãn 0/1 để đánh giá.\n- `data/sample_upload.csv`: 20 dòng mẫu để thử chức năng tải CSV trên Dashboard.
- `scripts/generate_data.py`: tạo lại dữ liệu với seed cố định.
- `scripts/train_model.py`: huấn luyện pipeline StandardScaler + OneClassSVM và lưu `models/ocsvm_pipeline.joblib`.
- `scripts/evaluate.py`: so sánh Rule-based, OCSVM và Hybrid bằng confusion matrix, Precision, Recall, F1.

Chạy đánh giá:

```bash
python scripts/evaluate.py
```

Kết quả đánh giá phụ thuộc dữ liệu tổng hợp và cấu hình. Không dùng số liệu này để tuyên bố hiệu quả trên mạng thực tế.

## 7. Đặc trưng đầu vào
| Feature | Mô tả |
|---|---|
| failed_count_60s | Số lần xác thực thất bại trong 60 giây |
| failed_count_300s | Số lần thất bại trong 300 giây |
| success_count_60s | Số lần xác thực thành công trong 60 giây |
| failure_ratio | failed / (failed + success), nếu tổng bằng 0 thì bằng 0 |
| unique_accounts | Số tài khoản khác nhau được thử |
| avg_interval | Khoảng cách trung bình giữa các sự kiện (giây) |
| success_after_failure | 1 nếu có đăng nhập thành công sau thất bại trong cửa sổ, ngược lại 0 |
| off_hours | 1 nếu ngoài khung giờ hoạt động thông thường, ngược lại 0 |

IP chỉ dùng để nhóm/hiển thị, không đưa trực tiếp vào mô hình.

## 8. Diễn giải mô hình
- OCSVM `predict = 1`: mẫu nằm trong vùng bình thường mà mô hình học được.
- OCSVM `predict = -1`: mẫu nằm ngoài vùng bình thường.
- `decision_function`: điểm có dấu; điểm âm nằm về phía bất thường. Đây không phải xác suất tấn công.
- `nu=0.05`, `gamma=scale`, kernel RBF là cấu hình khởi đầu, cần hiệu chỉnh trên dữ liệu phù hợp.
- “Bất thường” không đồng nghĩa “tấn công”. Cần xác minh với chủ tài khoản, đối chiếu log và đánh giá tác động trước khi xử lý.

## 9. Cấu trúc project
```text
NetGuard-Hybrid-IDS/
├── app.py
├── detector.py
├── requirements.txt
├── data/
│   ├── normal_train.csv
│   └── test_labeled.csv
├── models/
├── scripts/
│   ├── generate_data.py
│   ├── train_model.py
│   └── evaluate.py
├── templates/index.html
├── static/
│   ├── app.js
│   └── style.css
└── tests/test_detector.py
```

## 10. Hạn chế và hướng phát triển
- Dữ liệu hiện tại là dữ liệu tổng hợp, chưa phản ánh đầy đủ phân bố đăng nhập thực tế.
- Chưa kết nối trực tiếp với Windows Event Log, Linux auth.log, IIS, Apache hoặc Nginx.
- Chặn IP chỉ là mô phỏng trong bộ nhớ; không có tác động lên firewall.
- Nên bổ sung định danh phiên, tài khoản, thiết bị, NAT/shared IP, xử lý dữ liệu mất/thiếu và kiểm soát drift.
- Khi triển khai thật, cần thử ở chế độ chỉ giám sát, đánh giá false positive và có quy trình rollback trước khi bật hành động tự động.

## 11. Tài liệu kỹ thuật
- scikit-learn: One-Class SVM — https://scikit-learn.org/stable/modules/generated/sklearn.svm.OneClassSVM.html
- scikit-learn: Novelty and Outlier Detection — https://scikit-learn.org/stable/modules/outlier_detection.html
- Flask documentation — https://flask.palletsprojects.com/


## 12. Kịch bản mẫu trên dữ liệu tổng hợp
Sau khi chạy `python scripts/train_model.py`, các kịch bản Dashboard được thiết kế để minh họa các trường hợp:
- Hoạt động bình thường: thường không đạt luật và không bị OCSVM đánh dấu.
- Dò đoán mật khẩu: thường đạt ngưỡng luật và bị OCSVM đánh dấu.
- Password spraying: có thể chưa đạt ngưỡng 5 lần/60 giây nhưng có đặc trưng khác vùng bình thường, minh họa giá trị bổ sung của ML.
- Đăng nhập thành công bất thường: minh họa trường hợp cần kết hợp nhiều dấu hiệu thay vì chỉ đếm lỗi.

Kết quả dự đoán có thể thay đổi khi thay dữ liệu, tham số hoặc phiên bản thư viện. Không coi các nhãn mẫu này là bằng chứng về một cuộc tấn công thực tế.
