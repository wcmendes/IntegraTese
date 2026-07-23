@echo off
echo ============================================
echo   IntegraTese - Interface Web
echo   Abrindo em http://localhost:8501
echo ============================================
echo.
python -m streamlit run app.py --server.headless true
pause
