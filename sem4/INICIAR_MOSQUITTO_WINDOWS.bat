@echo off
cd /d "%~dp0"
if not exist mosquitto\data mkdir mosquitto\data
"C:\Program Files\mosquitto\mosquitto.exe" -c mosquitto\mosquitto.conf -v
pause
