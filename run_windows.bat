@echo off
cd /d "%~dp0"
if not exist .venv (
  py -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist models\ocsvm_pipeline.joblib (
  python scripts\train_model.py
)
python app.py
pause
