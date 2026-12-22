from pathlib import Path
import sys
import unittest
import tempfile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detector import HybridDetector, FEATURES

class DetectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.model_path = Path(cls.tmp.name) / "model.joblib"
        cls.train_path = ROOT / "data" / "normal_train.csv"
        cls.detector = HybridDetector(cls.model_path, cls.train_path)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rule_threshold(self):
        sample = dict(failed_count_60s=5, failed_count_300s=5, success_count_60s=0,
                      failure_ratio=1.0, unique_accounts=1, avg_interval=30,
                      success_after_failure=0, off_hours=0)
        result = self.detector.analyze(sample, threshold=5)
        self.assertTrue(result["rule_flag"])

    def test_validation_requires_all_features(self):
        with self.assertRaises(ValueError):
            self.detector.analyze({"failed_count_60s": 2})

    def test_prediction_fields(self):
        sample = dict(failed_count_60s=1, failed_count_300s=2, success_count_60s=2,
                      failure_ratio=.33, unique_accounts=1, avg_interval=60,
                      success_after_failure=0, off_hours=0)
        result = self.detector.analyze(sample)
        self.assertIn("ml_flag", result)
        self.assertIn("hybrid_level", result)

if __name__ == "__main__":
    unittest.main()
