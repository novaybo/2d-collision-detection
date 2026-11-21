CXX ?= g++
CXXFLAGS ?= -O3 -march=native -std=c++17 -Wall -Wextra -Wpedantic
CPPFLAGS += -Iinclude
LDFLAGS ?=

BUILD_DIR := build

CORE_SRCS := src/circle.cpp src/rectangle.cpp src/spatial_hash.cpp \
             src/collision_engine.cpp src/world.cpp
CORE_OBJS := $(CORE_SRCS:src/%.cpp=$(BUILD_DIR)/%.o)

.PHONY: all bench test clean

all: $(BUILD_DIR)/collision_bench $(BUILD_DIR)/collision_tests

$(BUILD_DIR)/%.o: src/%.cpp
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -c $< -o $@

$(BUILD_DIR)/collision_bench: app/benchmark.cpp $(CORE_OBJS)
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $^ -o $@ $(LDFLAGS)

$(BUILD_DIR)/collision_tests: tests/test_collision.cpp $(CORE_OBJS)
	@mkdir -p $(dir $@)
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $^ -o $@ $(LDFLAGS)

bench: $(BUILD_DIR)/collision_bench

test: $(BUILD_DIR)/collision_tests
	./$(BUILD_DIR)/collision_tests

clean:
	rm -rf $(BUILD_DIR)
