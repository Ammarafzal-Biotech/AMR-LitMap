@echo off
cd /d D:\AMR-LitMap
python -m pip install -r "%~dp0requirements.txt"
python "%~dp0prepare_complete_proteome.py"
python -m streamlit run "%~dp0app.py"
pause
