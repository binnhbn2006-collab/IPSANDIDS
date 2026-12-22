from pathlib import Path
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import OneClassSVM

FEATURES = [
    "failed_count_60s", "failed_count_300s", "success_count_60s",
    "failure_ratio", "unique_accounts", "avg_interval",
    "success_after_failure", "off_hours"
]
DEFAULT_THRESHOLD = 5

class HybridDetector:
    def __init__(self, model_path: Path, train_path: Path):
        self.model_path = Path(model_path)
        self.train_path = Path(train_path)
        self.pipeline = None
        self._load_or_train()

    @property
    def ready(self):
        return self.pipeline is not None

    def _load_or_train(self):
        self.model_path.parent.mkdir(parents=True, exist_ok=True)
        if self.model_path.exists():
            try:
                self.pipeline = joblib.load(self.model_path)
                return
            except Exception:
                self.pipeline = None
        if not self.train_path.exists():
            raise FileNotFoundError(
                f"Không tìm thấy {self.train_path}. Hãy chạy: python scripts/generate_data.py"
            )
        train = pd.read_csv(self.train_path)
        missing = set(FEATURES) - set(train.columns)
        if missing:
            raise ValueError(f"Dữ liệu huấn luyện thiếu cột: {sorted(missing)}")
        self.pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("ocsvm", OneClassSVM(kernel="rbf", nu=0.05, gamma="scale"))
        ])
        # Chỉ dùng các mẫu được thiết kế là bình thường để huấn luyện One-Class SVM.
        self.pipeline.fit(train[FEATURES].astype(float))
        joblib.dump(self.pipeline, self.model_path)

    @staticmethod
    def validate(features):
        if not isinstance(features, dict):
            raise ValueError("features phải là một đối tượng JSON.")
        clean = {}
        for name in FEATURES:
            if name not in features:
                raise ValueError(f"Thiếu đặc trưng: {name}")
            value = float(features[name])
            if not pd.notna(value):
                raise ValueError(f"Giá trị {name} không hợp lệ.")
            clean[name] = value
        if clean["failed_count_60s"] < 0 or clean["failed_count_300s"] < 0:
            raise ValueError("Số lần đăng nhập không thể âm.")
        if clean["unique_accounts"] < 0 or clean["avg_interval"] < 0:
            raise ValueError("Số tài khoản và khoảng thời gian không thể âm.")
        if not 0 <= clean["failure_ratio"] <= 1:
            raise ValueError("failure_ratio phải nằm trong khoảng 0–1.")
        for name in ["success_after_failure", "off_hours"]:
            if clean[name] not in (0, 1):
                raise ValueError(f"{name} chỉ nhận 0 hoặc 1.")
        return clean

    def analyze(self, features, threshold=DEFAULT_THRESHOLD):
        x = self.validate(features)
        X = pd.DataFrame([[x[name] for name in FEATURES]], columns=FEATURES)
        ml_prediction = int(self.pipeline.predict(X)[0])
        ml_score = float(self.pipeline.decision_function(X)[0])
        ml_flag = ml_prediction == -1

        # Luật chính kế thừa bản NetGuard Lab ban đầu.
        rule_flag = x["failed_count_60s"] >= int(threshold)

        if rule_flag and ml_flag:
            level = "HIGH"
            decision = "Hai phương pháp cùng phát hiện bất thường; ưu tiên xác minh."
            reason = "Đạt ngưỡng đăng nhập thất bại và OCSVM đánh giá mẫu nằm ngoài vùng bình thường."
        elif rule_flag:
            level = "MEDIUM"
            decision = "Luật phát hiện đáng nghi; OCSVM chưa đánh dấu bất thường."
            reason = "Số lần thất bại đạt ngưỡng luật. Cần kiểm tra bối cảnh và tài khoản."
        elif ml_flag:
            level = "MEDIUM"
            decision = "OCSVM phát hiện hành vi khác thường dù chưa đạt ngưỡng luật."
            reason = "Mẫu đặc trưng nằm ngoài vùng hành vi bình thường đã học."
        else:
            level = "LOW"
            decision = "Chưa phát hiện dấu hiệu theo hai phương pháp."
            reason = "Không đạt ngưỡng luật và OCSVM xếp mẫu vào vùng bình thường."

        return {
            "rule_flag": bool(rule_flag),
            "ml_flag": bool(ml_flag),
            "ml_prediction": ml_prediction,
            "ml_score": round(ml_score, 6),
            "hybrid_level": level,
            "decision": decision,
            "reason": reason,
            "features": x
        }
