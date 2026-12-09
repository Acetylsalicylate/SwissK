if(MINGW)
    # The upstream Windows entry point is wWinMain.
    cmake_language(DEFER CALL target_link_options CoolTaskManager PRIVATE -municode)
endif()
