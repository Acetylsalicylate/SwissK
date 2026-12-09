# SwissK

Небольшое окно для поиска и запуска инструментов по названию и тегам. Enter открывает первый результат, Escape очищает поиск.

Для AnyToAny нужен FFmpeg в PATH или ffmpeg.exe рядом с конвертером. Для сборки CoolTaskManager нужны CMake и компилятор с поддержкой C++23, например Visual Studio с компонентом «Разработка классических приложений на C++». Первая сборка загружает Dear ImGui.

Из корня репозитория в PowerShell выполните:

    git submodule update --init --recursive
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\build_all.ps1
    .\dist\SwissK\SwissK.exe

Для первой сборки через MinGW выберите генератор командой `$env:CMAKE_GENERATOR = 'MinGW Makefiles'`. Компилятор, mingw32-make и библиотеки среды выполнения MinGW должны быть доступны в PATH.

Для запуска окна поиска из исходников используйте .\.venv\Scripts\python.exe main.py. Команды сборки задаются в build.json. Если переносите сборку, сохраните папки инструментов и запускающего приложения вместе внутри dist.
