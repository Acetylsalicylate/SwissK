# SwissK

[English](README.md) | Русский

Небольшое окно для поиска и запуска инструментов по названию и тегам. Наведите курсор на результат, чтобы прочитать краткое описание. Enter открывает первый результат, Escape очищает поиск.

В Pickle нажмите **Pick**, чтобы выбрать цвет с экрана Windows, или нажмите на круговую палитру. HEX и RGBA можно выделить и скопировать. Escape или правая кнопка мыши отменяют выбор с экрана.

Для AnyToAny нужен FFmpeg в PATH или ffmpeg.exe рядом с конвертером. Для сборки CoolTaskManager нужны CMake и компилятор с поддержкой C++23, например Visual Studio с компонентом «Разработка классических приложений на C++». Первая сборка загружает Dear ImGui.

Откройте PowerShell в корне репозитория и выполните команды.

    git submodule update --init --recursive
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\build_all.ps1
    .\SwissK.exe

Отдельно собрать Pickle можно этой командой.

    .\build.ps1 -App Pickle

Флаг `-App` принимает имя из `apps.json`, например `SwissK`, `AnyToAny` или `CoolTaskManager`.

Для первой сборки через MinGW выберите генератор командой `$env:CMAKE_GENERATOR = 'MinGW Makefiles'`. Компилятор, mingw32-make и библиотеки среды выполнения MinGW должны быть доступны в PATH.

Для запуска окна поиска из исходников используйте `.\.venv\Scripts\python.exe apps/SwissK/main.py`. Исходники приложений находятся в apps, а команды сборки, теги и описания задаются в apps.json.

После ошибки в `build_all.ps1` введите `y`, чтобы собрать остальные приложения, или `n`, чтобы остановиться. При переносе готовой сборки положите `SwissK.exe` рядом с папкой `dist`.

GitHub Actions собирает все приложения на Windows для каждого пулл-реквеста. Команда `.\build_all.ps1 -NonInteractive` запускает все сборки без запроса и возвращает код ошибки, если хотя бы одно приложение не собралось.
