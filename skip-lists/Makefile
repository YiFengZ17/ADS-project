CXX ?= g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -Wpedantic
SANFLAGS = -std=c++17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined -fno-omit-frame-pointer
PYTHON ?= python3
.PHONY: all check sanitize benchmark report package-code
all: build/skiplist build/bench build/gen
build/skiplist: code/main.cpp code/skiplist.h
	mkdir -p build
	$(CXX) $(CXXFLAGS) code/main.cpp -o $@
build/bench: code/bench.cpp code/skiplist.h
	mkdir -p build
	$(CXX) $(CXXFLAGS) code/bench.cpp -o $@
build/gen: code/gen.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
check: all
	$(PYTHON) scripts/check.py --binary build/skiplist --bench build/bench --gen build/gen
sanitize: build/gen
	mkdir -p build
	$(CXX) $(SANFLAGS) code/main.cpp -o build/skiplist-san
	$(CXX) $(SANFLAGS) code/bench.cpp -o build/bench-san
	$(PYTHON) scripts/check.py --binary build/skiplist-san --bench build/bench-san --gen build/gen --quick
benchmark: all
	$(PYTHON) scripts/benchmark.py
report:
	$(PYTHON) scripts/build_report.py --compile
package-code: check
	$(PYTHON) scripts/package_code.py
