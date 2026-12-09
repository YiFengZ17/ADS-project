CXX ?= g++
CXXFLAGS = -std=c++17 -O2 -Wall -Wextra -Wpedantic
SANFLAGS = -std=c++17 -O1 -g -Wall -Wextra -Wpedantic -fsanitize=address,undefined -fno-omit-frame-pointer
PYTHON ?= python3
.PHONY: all check sanitize benchmark report package-code
all: build/tsp build/gen
build/tsp: code/main.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
build/gen: code/gen.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) $< -o $@
check: all
	$(PYTHON) scripts/check.py --binary build/tsp --gen build/gen
sanitize:
	mkdir -p build
	$(CXX) $(SANFLAGS) code/main.cpp -o build/tsp-san
	$(CXX) $(SANFLAGS) code/gen.cpp -o build/gen-san
	$(PYTHON) scripts/check.py --binary build/tsp-san --gen build/gen-san --quick
benchmark: all
	$(PYTHON) scripts/benchmark.py
report:
	$(PYTHON) scripts/build_report.py --compile
package-code: check
	$(PYTHON) scripts/package_code.py
