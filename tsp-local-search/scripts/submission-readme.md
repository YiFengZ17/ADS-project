# Local Search for the TSP — submission snapshot

This bundle contains only the `code/` folder, this README and one report PDF in this directory:

```text
.
├── README.md
├── <report>.pdf
└── code/
    ├── main.cpp   # Hill Climbing (best improvement, first improvement, with restarts) and
    │              # Simulated Annealing, plus the performance test program (timing mode: --runs R)
    └── gen.cpp    # test data generator for the three city layouts in the report
```

`main.cpp` holds both algorithms and the performance test program (the timing mode, chosen with `--runs`, see below); `gen.cpp` is the test data generator.

Use Linux, WSL or macOS with a C++17 compiler (GCC or Clang). Run the commands below from the submission directory, keeping the same shell. All generated files go to an external temporary directory.

## Build and run the sample

```bash
ADS_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ads-p7.XXXXXX")"
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/main.cpp -o "$ADS_RUN_DIR/tsp"
printf '6\n0 0\n200 100\n100 0\n0 100\n200 0\n100 100\n' > "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/tsp" random < "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/tsp" hc < "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/tsp" sa < "$ADS_RUN_DIR/sample.in"
```

The input is `n` on the first line, then one line `x y` per city with integer coordinates, `|x|, |y| <= 10^6` and `1 <= n <= 2000`. Distances are Euclidean and are not rounded. The program prints the tour length (6 decimals) on the first line and the tour on the second line: the cities are numbered 1 to n in input order, and the tour starts at city 1.

The first argument picks the algorithm: `hc` (hill climbing, best improvement), `hc-first` (first improvement), `hc-restart` (first-improvement hill climbing restarted from new random tours until `--budget MS` milliseconds of CPU time are used, 100 by default), `sa` (simulated annealing) or `random` (only the random start tour). Options: `--seed S` (default 1) chooses the random start tour, which is the same for every algorithm, and the random moves of SA; `--alpha A` (default 0.95) and `--steps K` (default 300, so each temperature level tries 300n moves) set the SA cooling; `--trace` prints one `trace` line per step (hill climbing) or per temperature level (SA) before the result: `trace ms evaluated_moves current_length best_length temperature accepted_share`.

The six cities form a 2 x 3 grid with spacing 100. The random start tour has length `882.842712`; `hc` and `sa` both print `600.000000` (the shortest tour) and `1 4 6 2 5 3`.

## Sanitizer check

```bash
g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer code/main.cpp -o "$ADS_RUN_DIR/tsp-san"
"$ADS_RUN_DIR/tsp-san" sa --seed 2 < "$ADS_RUN_DIR/sample.in"
```

The first line should be `600.000000`, with no sanitizer messages. This is a small check, not the full test suite reported in the PDF.

## Performance test program: generate data and time the algorithms

`gen.cpp` takes `n type seed` and prints one case with coordinates in [0, 10000]. `type` is `uniform` (random points in the square), `cluster` (points around 5 random centres) or `grid` (a grid with spacing 100, n must be even; its shortest tour is exactly `100n`). The same arguments give the same case with any compiler.

`--runs R` is the timing mode, our performance test program; every time in the report comes from it. It runs the algorithm once with seed S as warmup and then R times with seeds S, S+1, ..., S+R-1, timing only the algorithm (CPU time, not reading the input or building the distance table). It prints one line per run, `run seed length ms evaluated_moves applied_moves restarts`, and then `algorithm n R median_ms min_ms max_ms`.

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/gen.cpp -o "$ADS_RUN_DIR/gen"
"$ADS_RUN_DIR/gen" 500 grid 1 > "$ADS_RUN_DIR/grid.in"
"$ADS_RUN_DIR/tsp" hc --runs 5 < "$ADS_RUN_DIR/grid.in"
"$ADS_RUN_DIR/tsp" sa --runs 5 < "$ADS_RUN_DIR/grid.in"
"$ADS_RUN_DIR/tsp" hc-restart --budget 500 --runs 5 < "$ADS_RUN_DIR/grid.in"
```

The best tour of this grid has length `50000`. The five `hc` runs print lengths from about 52,900 to 53,700 (6% to 7.5% above it), the `sa` runs about 50,500 to 50,900 (1% to 1.8% above), and `hc-restart` with a 500 ms budget about 52,200 to 52,700. These lengths depend only on the seeds; the lengths in the `run` lines of `hc` and `sa` should be the same on every machine (`hc-restart` depends on the time budget, so its number of restarts and its result vary).

The report's main experiment uses n = 50 to 500, the three types with generator seeds 1 to 3, and run seeds 1 to 5 after one warmup run; `hc-restart` gets the median SA time on the same input as its budget. New timings depend on the machine. The tour lengths for a given seed do not, except that SA could differ in rare cases with another C++ library, because the result of `exp` may differ in the last bit.

## Full checks

The Python checker (exact optimum by dynamic programming for tiny inputs, 2-opt local optimum test, a Python copy of the generator), the lower bound program and the scripts that run the experiments and draw the figures are kept in the authors' working directory and are not part of this bundle.
