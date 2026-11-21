cmake_minimum_required(VERSION 3.16)
project(collision_engine LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

add_library(collision_core
    src/circle.cpp
    src/rectangle.cpp
    src/spatial_hash.cpp
    src/collision_engine.cpp
    src/world.cpp
)
target_include_directories(collision_core PUBLIC include)
target_compile_options(collision_core PRIVATE -Wall -Wextra)

add_executable(collision_bench app/benchmark.cpp)
target_link_libraries(collision_bench PRIVATE collision_core)

add_executable(collision_tests tests/test_collision.cpp)
target_link_libraries(collision_tests PRIVATE collision_core)

option(COLLISION_BUILD_ANIMATION "Build the SDL2 animation viewer" ON)
if(COLLISION_BUILD_ANIMATION)
    find_package(PkgConfig QUIET)
    if(PkgConfig_FOUND)
        pkg_check_modules(SDL2 QUIET sdl2)
        pkg_check_modules(SDL2_TTF QUIET SDL2_ttf)
    endif()
    if(SDL2_FOUND AND SDL2_TTF_FOUND)
        add_executable(collision_animate app/animate.cpp)
        target_include_directories(collision_animate PRIVATE
            ${SDL2_INCLUDE_DIRS} ${SDL2_TTF_INCLUDE_DIRS})
        target_link_directories(collision_animate PRIVATE
            ${SDL2_LIBRARY_DIRS} ${SDL2_TTF_LIBRARY_DIRS})
        target_link_libraries(collision_animate PRIVATE collision_core
            ${SDL2_LIBRARIES} ${SDL2_TTF_LIBRARIES})
    else()
        message(STATUS "SDL2/SDL2_ttf not found; skipping collision_animate")
    endif()
endif()

enable_testing()
add_test(NAME collision_tests COMMAND collision_tests)
