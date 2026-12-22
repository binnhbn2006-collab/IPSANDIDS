from pathlib import Path
import sys
import pandas as pd
from sklearn.metrics import confusion_matrix, classification_report
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detector import HybridDetector, FEATURES, DEFAULT_THRESHOLD

if __name__ == "__main__":
    detector = HybridDetector(ROOT/"models"/"ocsvm_pipeline.joblib", ROOT/"data"/"normal_train.csv")
    df = pd.read_csv(ROOT/"data"/"test_labeled.csv")
    X = df[FEATURES].astype(float)
    y = df["label"].astype(int).to_numpy()

    ml_pred = (detector.pipeline.predict(X) == -1).astype(int)
    rule_pred = (df["failed_count_60s"].to_numpy() >= DEFAULT_THRESHOLD).astype(int)
    hybrid_pred = ((ml_pred == 1) | (rule_pred == 1)).astype(int)

    for name, pred in [
        ("Rule-based", rule_pred),
        ("OCSVM", ml_pred),
        ("Hybrid (Rule OR OCSVM)", hybrid_pred)
    ]:
        print("\\n" + "="*60)
        print(name)
        print("Confusion matrix [[TN, FP], [FN, TP]]:")
        print(confusion_matrix(y, pred, labels=[0,1]))
        print(classification_report(y, pred, target_names=["Normal", "Anomaly"], zero_division=0))
