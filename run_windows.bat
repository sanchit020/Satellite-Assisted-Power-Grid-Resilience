@echo off
cd /d %~dp0
if not exist .venv\Scripts\activate.bat py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
call build_cpp.bat
streamlit run app.py
