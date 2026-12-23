@echo off
setlocal
cd /d "%~dp0"

where javac >nul 2>nul
if errorlevel 1 (
  echo [ERROR] JDK 11 or newer was not found on PATH.
  echo         Install a JDK, open a new terminal and run this script again.
  exit /b 1
)
if not exist "lib\cloudsim-3.0.3.jar" (
  echo [ERROR] lib\cloudsim-3.0.3.jar is missing. Run this script from the project folder.
  exit /b 1
)
if not exist "lib\commons-math3-3.6.1.jar" (
  echo [ERROR] lib\commons-math3-3.6.1.jar is missing. Run this script from the project folder.
  exit /b 1
)

if exist "build\classes" rmdir /s /q "build\classes"
mkdir "build\classes"

echo Compiling simulation sources...
javac --release 11 -encoding UTF-8 -cp "lib\cloudsim-3.0.3.jar;lib\commons-math3-3.6.1.jar" -d "build\classes" src\main\java\edu\gudgk\cloudsim\scheduling\*.java
if errorlevel 1 (
  echo [ERROR] Compilation failed.
  exit /b 1
)

echo Running simulation...
java -cp "build\classes;lib\cloudsim-3.0.3.jar;lib\commons-math3-3.6.1.jar" edu.gudgk.cloudsim.scheduling.Main %*
exit /b %ERRORLEVEL%
