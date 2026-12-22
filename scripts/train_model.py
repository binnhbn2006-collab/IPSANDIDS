from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detector import HybridDetector

if __name__ == "__main__":
    detector = HybridDetector(ROOT/"models"/"ocsvm_pipeline.joblib", ROOT/"data"/"normal_train.csv")
    print("Đã huấn luyện và lưu mô hình OCSVM:", ROOT/"models"/"ocsvm_pipeline.joblib")
    print("Số đặc trưng:", 8)
