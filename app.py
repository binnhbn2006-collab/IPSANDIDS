from pathlib import Path
from flask import Flask, render_template, request, jsonify
import pandas as pd

from detector import HybridDetector, FEATURES, DEFAULT_THRESHOLD

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "ocsvm_pipeline.joblib"
TRAIN_PATH = BASE_DIR / "data" / "normal_train.csv"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

detector = HybridDetector(MODEL_PATH, TRAIN_PATH)
blocked_ips = set()
event_history = []

def clean_ip(value):
    value = str(value or "").strip()
    return value[:64] if value else "unknown"

@app.get("/")
def index():
    return render_template("index.html", features=FEATURES, threshold=DEFAULT_THRESHOLD)

@app.get("/api/status")
def status():
    return jsonify({
        "model_ready": detector.ready,
        "model_name": "One-Class SVM (RBF)",
        "rule_threshold": DEFAULT_THRESHOLD,
        "blocked_count": len(blocked_ips),
        "event_count": len(event_history),
        "training_mode": "normal-only synthetic baseline"
    })

@app.post("/api/analyze")
def analyze():
    payload = request.get_json(silent=True) or {}
    ip = clean_ip(payload.get("ip"))
    features = payload.get("features", {})
    threshold = payload.get("threshold", DEFAULT_THRESHOLD)

    if ip in blocked_ips:
        result = {
            "ip": ip, "rule_flag": False, "ml_flag": False,
            "hybrid_level": "BLOCKED", "decision": "Yêu cầu bị chặn trong mô phỏng",
            "reason": "IP đang nằm trong danh sách chặn mô phỏng.",
            "ml_score": None, "features": features, "blocked": True
        }
    else:
        try:
            threshold = int(threshold)
            if threshold < 1 or threshold > 100:
                raise ValueError("Ngưỡng phải nằm trong khoảng 1–100.")
            result = detector.analyze(features, threshold)
            result["ip"] = ip
            result["blocked"] = False
        except Exception as exc:
            return jsonify({"error": str(exc)}), 400

    event_history.insert(0, result)
    del event_history[100:]
    return jsonify(result)

@app.post("/api/demo")
def demo():
    payload = request.get_json(silent=True) or {}
    scenario = payload.get("scenario", "normal")
    threshold = int(payload.get("threshold", DEFAULT_THRESHOLD))
    samples = {
        "normal": {
            "ip": "198.51.100.24",
            "features": dict(failed_count_60s=1, failed_count_300s=2, success_count_60s=3,
                             failure_ratio=0.25, unique_accounts=1, avg_interval=72,
                             success_after_failure=1, off_hours=0)
        },
        "bruteforce": {
            "ip": "192.0.2.18",
            "features": dict(failed_count_60s=8, failed_count_300s=12, success_count_60s=0,
                             failure_ratio=1.0, unique_accounts=1, avg_interval=5,
                             success_after_failure=0, off_hours=1)
        },
        "password_spray": {
            "ip": "192.0.2.30",
            "features": dict(failed_count_60s=4, failed_count_300s=18, success_count_60s=0,
                             failure_ratio=1.0, unique_accounts=8, avg_interval=8,
                             success_after_failure=0, off_hours=1)
        },
        "unusual_success": {
            "ip": "192.0.2.44",
            "features": dict(failed_count_60s=3, failed_count_300s=11, success_count_60s=2,
                             failure_ratio=0.6, unique_accounts=2, avg_interval=9,
                             success_after_failure=1, off_hours=1)
        }
    }
    if scenario not in samples:
        return jsonify({"error": "Kịch bản không hợp lệ."}), 400
    data = samples[scenario]
    result = detector.analyze(data["features"], threshold)
    result["ip"] = data["ip"]
    result["scenario"] = scenario
    result["blocked"] = data["ip"] in blocked_ips
    event_history.insert(0, result)
    del event_history[100:]
    return jsonify(result)

@app.post("/api/action")
def action():
    payload = request.get_json(silent=True) or {}
    ip = clean_ip(payload.get("ip"))
    action_name = payload.get("action")
    if action_name == "block":
        blocked_ips.add(ip)
        message = f"Đã thêm {ip} vào danh sách chặn mô phỏng."
    elif action_name == "unblock":
        blocked_ips.discard(ip)
        message = f"Đã gỡ {ip} khỏi danh sách chặn mô phỏng."
    else:
        return jsonify({"error": "Hành động không hợp lệ."}), 400
    event_history.insert(0, {"ip": ip, "decision": message, "hybrid_level": "ACTION", "blocked": ip in blocked_ips})
    del event_history[100:]
    return jsonify({"message": message, "blocked_ips": sorted(blocked_ips)})

@app.post("/api/upload")
def upload():
    if "file" not in request.files:
        return jsonify({"error": "Chưa chọn file CSV."}), 400
    file = request.files["file"]
    if not file.filename.lower().endswith(".csv"):
        return jsonify({"error": "Chỉ hỗ trợ file .csv."}), 400
    try:
        df = pd.read_csv(file)
        required = set(FEATURES)
        missing = sorted(required - set(df.columns))
        if missing:
            return jsonify({"error": "Thiếu cột: " + ", ".join(missing)}), 400
        if len(df) > 500:
            return jsonify({"error": "Mỗi lần chỉ phân tích tối đa 500 dòng."}), 400
        results = []
        for idx, row in df.iterrows():
            features = {name: float(row[name]) for name in FEATURES}
            result = detector.analyze(features, DEFAULT_THRESHOLD)
            result["ip"] = clean_ip(row.get("ip", f"CSV-row-{idx+1}"))
            result["row"] = int(idx + 1)
            results.append(result)
        event_history[0:0] = results
        del event_history[100:]
        return jsonify({"count": len(results), "results": results})
    except Exception as exc:
        return jsonify({"error": f"Không đọc được CSV: {exc}"}), 400

@app.get("/api/events")
def events():
    return jsonify({"events": event_history, "blocked_ips": sorted(blocked_ips)})

@app.post("/api/reset")
def reset():
    blocked_ips.clear()
    event_history.clear()
    return jsonify({"message": "Đã xóa trạng thái mô phỏng."})

if __name__ == "__main__":
    print("NetGuard Hybrid IDS: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
