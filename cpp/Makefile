CXX ?= g++
CXXFLAGS ?= -O3 -march=native -std=c++17 -Wall -Wextra -Wpedantic
CPPFLAGS += -Iinclude
LDFLAGS ?=

BUILD_DIR := build

CORE_SRCS := src/circle.cpp src/rectangle.cpp src/spatial_hash.cpp \
             src/collision_engine.cpp src/world.cpp
CORE_OBJS := $(CORE_SRCS:src/%.cpp=$(BUILD_DIR)/%.o)

SDL_CFLAGS := $(shell pkg-config --cflags sdl2 SDL2_ttf 2>/dev/null)
SDL_LIBS := $(shell pkg-config --libs sdl2 SDL2_ttf 2>/dev/null)
HAVE_SDL := $(shell pkg-config --exists sdl2 SDL2_ttf 2>/dev/null && echo yes)

ALL_TARGETS := $(BUILD_DIR)/collision_bench $(BUILD_DIR)/collision_tests
ifeq ($(HAVE_SDL),yes)
ALL_TARGETS += $(BUILD_DIR)/collision_animate
endif

.PHONY: all bench test animate run clean

all: $(ALL_TARGETS)

$(BUILD_DIR)/%.o: src/%.cpp
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -c $< -o $@

$(BUILD_DIR)/collision_bench: app/benchmark.cpp $(CORE_OBJS)
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $^ -o $@ $(LDFLAGS)

$(BUILD_DIR)/collision_tests: tests/test_collision.cpp $(CORE_OBJS)
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $^ -o $@ $(LDFLAGS)

$(BUILD_DIR)/collision_animate: app/animate.cpp $(CORE_OBJS)
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(SDL_CFLAGS) $^ -o $@ $(SDL_LIBS) $(LDFLAGS)

bench: $(BUILD_DIR)/collision_bench

test: $(BUILD_DIR)/collision_tests
	./$(BUILD_DIR)/collision_tests

animate: $(BUILD_DIR)/collision_animate

run: $(BUILD_DIR)/collision_animate
	./$(BUILD_DIR)/collision_animate

clean:
	rm -rf $(BUILD_DIR)
