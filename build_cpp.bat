@echo off
setlocal
if exist "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" (
  call "C:\Program Files (x86)\Microsoft Visual Studio\18\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64 >nul 2>nul
  cl /nologo /O2 /std:c++17 /LD cpp\edmonds_karp.cpp /Fecpp\edmonds_karp.dll >nul 2>nul
  if exist "cpp\edmonds_karp.dll" (
    echo Built cpp\edmonds_karp.dll with MSVC
    del cpp\edmonds_karp.obj cpp\edmonds_karp.exp cpp\edmonds_karp.lib 2>nul
    exit /b 0
  )
)

where g++ >nul 2>nul
if not errorlevel 1 (
  g++ -O2 -shared -o cpp\edmonds_karp.dll cpp\edmonds_karp.cpp
  if not errorlevel 1 (
    echo Built cpp\edmonds_karp.dll with g++
    exit /b 0
  )
)

echo No suitable C++ compiler succeeded. Python fallback will be active.
exit /b 0
