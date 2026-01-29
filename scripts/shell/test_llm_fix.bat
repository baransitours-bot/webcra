@echo off
REM Test LLM Fix - Run this on Windows after fixing the code

echo ================================================================
echo LLM FIX TEST - Windows
echo ================================================================
echo.

REM Activate venv (adjust path if your venv is named differently)
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo WARNING: venv not found at venv\Scripts\activate.bat
    echo Continuing with system Python...
)

echo.
echo Running test script...
echo.

python test_api_key_loading.py

echo.
echo ================================================================
echo.

if %ERRORLEVEL% EQU 0 (
    echo ✅ SUCCESS! LLM is now working.
    echo.
    echo Next steps:
    echo 1. Restart Streamlit: streamlit run app.py
    echo 2. Go to Classifier page
    echo 3. Run classification
    echo 4. Check logs - should see: ✅ LLM extracted VISA: [name]
) else (
    echo ❌ Test failed. Check output above for errors.
)

echo.
pause
