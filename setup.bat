@echo off
echo ================================================
echo RAG Document Chat - Setup Script for Windows
echo ================================================
echo.

REM Check Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.9 or higher
    pause
    exit /b 1
)

REM Check Node.js installation
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js is not installed or not in PATH
    echo Please install Node.js 16 or higher
    pause
    exit /b 1
)

echo Python and Node.js found!
echo.

REM Setup Backend
echo ================================================
echo Setting up Backend...
echo ================================================
cd backend

echo Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing Python dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Backend setup complete!
echo.

REM Check .env file
if not exist .env (
    echo WARNING: .env file not found!
    echo Please copy .env.example to .env and add your API keys
    echo.
)

cd ..

REM Setup Frontend
echo ================================================
echo Setting up Frontend...
echo ================================================
cd frontend

echo Installing Node.js dependencies...
call npm install
if errorlevel 1 (
    echo ERROR: Failed to install Node.js dependencies
    pause
    exit /b 1
)

echo.
echo Frontend setup complete!
echo.

cd ..

REM Summary
echo ================================================
echo Setup Complete!
echo ================================================
echo.
echo IMPORTANT: Configure your API keys in backend\.env
echo.
echo To start the application:
echo.
echo 1. Start Backend:
echo    cd backend
echo    venv\Scripts\activate
echo    python main.py
echo.
echo 2. Start Frontend (in new terminal):
echo    cd frontend
echo    npm run dev
echo.
echo See README.md for detailed instructions
echo ================================================
pause
