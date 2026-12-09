# SwissK

English | [Русский](README_RU.md)

A small launcher for finding and opening tools by name or tag. Hover over a result to read its description. Enter opens the first result, and Escape clears the search.

In Pickle, click **Pick** to sample a color from the Windows desktop or click the color wheel. You can select and copy the HEX and RGBA values. Press Escape or right-click to cancel screen sampling.

AnyToAny needs FFmpeg on `PATH` or `ffmpeg.exe` next to the converter. Building CoolTaskManager requires CMake and a C++23 compiler, such as Visual Studio with the **Desktop development with C++** workload. The first build downloads Dear ImGui.

Run these commands in PowerShell from the repository root.

    git submodule update --init --recursive
    py -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\build_all.ps1
    .\SwissK.exe

To build Pickle by itself, run the following command.

    .\build.ps1 -App Pickle

The `-App` flag accepts any application name in `apps.json`, including `SwissK`, `AnyToAny`, and `CoolTaskManager`.

Before your first MinGW build, select the generator with `$env:CMAKE_GENERATOR = 'MinGW Makefiles'`. The compiler, `mingw32-make`, and the MinGW runtime libraries must be on `PATH`.

To run the launcher from source, use `.\.venv\Scripts\python.exe apps/SwissK/main.py`. Application source files are in `apps`. Build commands, tags, and descriptions are defined in `apps.json`.

After a failure in `build_all.ps1`, enter `y` to build the remaining applications or `n` to stop. Keep `SwissK.exe` next to the `dist` directory when moving a build.

GitHub Actions builds all applications on Windows for each pull request. Run `.\build_all.ps1 -NonInteractive` to try every build without prompting and return a failure if any application fails.
