# Traveling Salesman Problem — submission snapshot

This bundle contains only the `code/` folder, this README and one report PDF in this directory:

```text
.
├── README.md
├── <report>.pdf
└── code/
    ├── main.cpp   # Hill Climbing, Hill Climbing with restarts and Simulated Annealing (2-opt)
    └── gen.cpp    # test data generator for the three city layouts in the report
```

Use Linux, WSL or macOS with a C++17 compiler (GCC or Clang). Run the commands below from the submission directory, keeping the same shell. All generated files go to an external temporary directory.

## Build and run the sample

```bash
ADS_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ads-p7.XXXXXX")"
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/main.cpp -o "$ADS_RUN_DIR/tsp"
printf '6\n0 0\n20 10\n10 0\n0 10\n20 0\n10 10\n' > "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/tsp" hc 1 < "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/tsp" sa 1 < "$ADS_RUN_DIR/sample.in"
```

The input is `n` on the first line (number of cities), then one integer pair `x y` per city. Distances are Euclidean. The command is `tsp ALGORITHM SEED [tour|stats|trace [FACTOR]] < input`, where `SEED` is a non-negative integer, `FACTOR` is an integer from 1 to 1000000, and `ALGORITHM` is `hc` (one climb), `hc-restart` (restarts with the same move budget as SA) or `sa` (Simulated Annealing). The default mode `tour` prints the tour length on the first line and the city indices (0 to `n-1`) in visiting order on the second line. On the sample (a 2 by 3 grid with spacing 10), both `hc` and `sa` print `60.000` on the first line.

## Sanitizer check

```bash
g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer code/main.cpp -o "$ADS_RUN_DIR/tsp-san"
"$ADS_RUN_DIR/tsp-san" sa 1 stats < "$ADS_RUN_DIR/sample.in"
```

The output should report tour length `60.000` and no sanitizer messages. This is a small check, not the full test suite reported in the PDF.

## Generate data and measure a run

`gen.cpp` takes `n type seed` and prints one input with integer coordinates in `[0, 10000]`. `type` is `uniform`, `cluster` or `grid`; for `grid` the cities lie on a grid of spacing 100 with an even side, so the shortest tour has length exactly `100n` (`n` must be even, and sizes that would need more than 101 columns, such as `206`, are rejected). The same arguments give the same input with any compiler.

In `stats` mode, `tsp` times only the search (after reading input and building the distance table) and prints one line: `algorithm n seed length evals accepted found_at is_local_opt time_ms`. By default `sa` tries `50 * n * n` random 2-opt moves (controlled by `FACTOR`), and `hc-restart` gets the same total number of move evaluations. In `trace` mode, `tsp` prints `evals current_length best_length` along the search.

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/gen.cpp -o "$ADS_RUN_DIR/gen"
"$ADS_RUN_DIR/gen" 200 grid 1 > "$ADS_RUN_DIR/grid200.in"
"$ADS_RUN_DIR/tsp" hc 1 stats < "$ADS_RUN_DIR/grid200.in"
"$ADS_RUN_DIR/tsp" hc-restart 1 stats < "$ADS_RUN_DIR/grid200.in"
"$ADS_RUN_DIR/tsp" sa 1 stats < "$ADS_RUN_DIR/grid200.in"
```

For this 200-city grid input the best possible length is `20000.000`. The report's experiments use three inputs per type and size (`seed` 1 to 3), and one warmup run (`seed` 0) followed by ten measured runs (`seed` 1 to 10) for each algorithm. New timings depend on the machine, while tour lengths for the same arguments are identical across compilers.

## Full checks

The Python checker (tour validity, local-optimum check, brute-force check on small inputs, step-by-step Python versions of all algorithms) and the scripts that run the experiments and draw the figures are kept in the working directory and are not part of this bundle.
