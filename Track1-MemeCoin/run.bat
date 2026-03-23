@echo off
echo.
echo  =============================================
echo   MemeRadar - Meme Coin Trend Predictor
echo   AI Dev Hype Hackathon - Track 1
echo  =============================================
echo.

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install from python.org
    pause
    exit /b 1
)

:: Setup Backend
echo [1/4] Installing backend dependencies...
cd backend
pip install -r requirements.txt -q

:: Copy env if not exists
if not exist .env (
    copy .env.example .env
    echo [INFO] Created .env file. Edit it to add Telegram credentials.
)

:: Download TextBlob corpora
echo [2/4] Downloading NLP models...
python -c "import nltk; nltk.download('punkt', quiet=True); nltk.download('averaged_perceptron_tagger', quiet=True)"
python -c "from textblob import download_corpora; download_corpora()" 2>nul

echo [3/4] Starting FastAPI backend on port 8000...
start "MemeRadar-API" cmd /k "python main.py"
cd ..

:: Wait for backend to start
timeout /t 4 /nobreak >nul

echo [4/4] Starting Streamlit dashboard on port 8501...
echo.
echo  Dashboard: http://localhost:8501
echo  API Docs:  http://localhost:8000/docs
echo.
streamlit run streamlit_app.py --server.port 8501 --browser.gatherUsageStats false

pause
