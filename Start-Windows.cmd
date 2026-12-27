@echo off
title UCI Seat Watcher
"%SystemRoot%\System32\cscript.exe" //nologo //E:JScript "%~dp0watch.js"
if errorlevel 1 pause
