@echo off
cd /d "%~dp0"
call pip install -r requirements.txt
start streamlit run app.py
