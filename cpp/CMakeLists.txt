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

enable_testing()
add_test(NAME collision_tests COMMAND collision_tests)
