@echo off
cd /d "%~dp0"
if exist ".venv\.ready" goto run
echo Setting up. This happens once.
python -m venv .venv || goto nopython
".venv\Scripts\python" -m pip install -q --disable-pip-version-check --no-deps -r requirements.txt || goto failed
".venv\Scripts\python" setup_models.py || goto failed
echo ok> ".venv\.ready"
:run
".venv\Scripts\python" server.py %*
exit /b
:nopython
echo Python 3.11 to 3.13 is needed: https://www.python.org/downloads/
pause
exit /b 1
:failed
echo Setup did not finish. Check your internet connection and run this again.
pause
exit /b 1
