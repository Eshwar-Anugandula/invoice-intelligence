@echo off
REM Installation script for INVOICE_INTELLIGENCE (Windows)

echo 🚀 Installing INVOICE_INTELLIGENCE...

REM Check Python version
python --version

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install Python dependencies
echo Installing Python dependencies...
pip install -r requirements.txt

REM Run Django migrations
echo Running Django migrations...
python manage.py migrate

REM Create logs directory
echo Creating logs directory...
if not exist "logs" mkdir logs

REM Install frontend dependencies
echo Installing frontend dependencies...
cd frontend
call npm install
cd ..

REM Run tests
echo Running tests...
python manage.py test_donut --test-type unit

echo ✅ Installation completed successfully!
echo.
echo To start the development servers:
echo Backend: python manage.py runserver
echo Frontend: cd frontend ^&^& npm start
echo.
echo To run all tests:
echo python manage.py test_donut --test-type all --verbose

pause

