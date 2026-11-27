@echo off
cd /d "%~dp0"
start "" /min py -3.11 serve.py
