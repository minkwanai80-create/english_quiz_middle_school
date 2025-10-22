@echo off
echo ================================
echo 영어 단어 시험 프로그램 - 로컬 서버
echo ================================
echo.
echo Flask 설치 확인 중...
python -c "import flask" 2>nul
if errorlevel 1 (
    echo Flask가 설치되지 않았습니다. 설치 중...
    pip install -r requirements.txt
)

echo.
echo 서버를 시작합니다...
echo 브라우저에서 다음 주소로 접속하세요:
echo   - PC: http://localhost:5000
echo   - 모바일 (같은 WiFi): http://[PC IP]:5000
echo.
echo 종료하려면 Ctrl+C를 누르세요.
echo.

python app.py



