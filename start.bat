@echo off
title NeedWise Enterprise Server
echo ========================================================
echo   Starting NeedWise Full-Stack Server...
echo ========================================================
echo.
start "" http://localhost:8000
python run.py
pause
