@echo off
cd /d "%~dp0"
echo FunPay Live Monitor - окно графика откроется через несколько секунд...
python -u funpay_monitor.py
pause
