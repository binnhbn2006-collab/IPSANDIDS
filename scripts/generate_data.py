from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(20261221)

FEATURES = [
    "failed_count_60s", "failed_count_300s", "success_count_60s",
    "failure_ratio", "unique_accounts", "avg_interval",
    "success_after_failure", "off_hours"
]

def normal_rows(n):
    rows = []
    for _ in range(n):
        f60 = int(rng.choice([0,1,2,3,4], p=[.38,.28,.18,.11,.05]))
        f300 = max(f60, int(f60 + rng.poisson(1.5)))
        s60 = int(rng.poisson(1.4))
        total = f60 + s60
        ratio = f60 / total if total else 0.0
        unique = int(rng.choice([1,2,3], p=[.78,.18,.04]))
        if f60 >= 3 and rng.random() < .25:
            unique = max(unique, 2)
        interval = float(rng.uniform(18,240) if total <= 1 else rng.uniform(12,180))
        after = int(f60 > 0 and s60 > 0 and rng.random() < .18)
        off = int(rng.random() < .16)
        rows.append([f60,f300,s60,ratio,unique,interval,after,off])
    return rows

def anomaly_rows(n):
    rows=[]
    for i in range(n):
        typ=i%4
        if typ==0:
            f60=int(rng.integers(5,16)); f300=int(rng.integers(max(f60,8),31))
            s60=int(rng.integers(0,2)); unique=int(rng.integers(1,4))
            interval=float(rng.uniform(1,14)); after=int(rng.random()<.25); off=int(rng.random()<.65)
        elif typ==1:
            f60=int(rng.integers(3,9)); f300=int(rng.integers(10,41))
            s60=int(rng.integers(0,2)); unique=int(rng.integers(4,16))
            interval=float(rng.uniform(2,25)); after=int(rng.random()<.1); off=int(rng.random()<.55)
        elif typ==2:
            f60=int(rng.integers(1,5)); f300=int(rng.integers(5,21))
            s60=int(rng.integers(1,6)); unique=int(rng.integers(1,5))
            interval=float(rng.uniform(2,35)); after=1; off=int(rng.random()<.7)
        else:
            f60=int(rng.integers(2,6)); f300=int(rng.integers(8,26))
            s60=int(rng.integers(0,4)); unique=int(rng.integers(2,8))
            interval=float(rng.uniform(3,40)); after=int(rng.random()<.35); off=1
        total=f60+s60
        ratio=f60/total if total else 0.0
        rows.append([f60,f300,s60,ratio,unique,interval,after,off])
    return rows

if __name__ == "__main__":
    pd.DataFrame(normal_rows(1800), columns=FEATURES).to_csv(OUT/"normal_train.csv", index=False)
    normal = pd.DataFrame(normal_rows(300), columns=FEATURES)
    anomaly = pd.DataFrame(anomaly_rows(300), columns=FEATURES)
    normal["label"] = 0
    anomaly["label"] = 1
    pd.concat([normal, anomaly]).sample(frac=1, random_state=42).reset_index(drop=True).to_csv(
        OUT/"test_labeled.csv", index=False
    )
    print("Đã tạo normal_train.csv (1800 mẫu bình thường) và test_labeled.csv (600 mẫu có nhãn).")
