# Skip Lists — submission snapshot

This bundle contains only the `code/` folder, this README and one report PDF in this directory:

```text
.
├── README.md
├── <report>.pdf
└── code/
    ├── skiplist.h   # the skip list: search, insert, delete, random levels (included by the two programs below)
    ├── main.cpp     # command program: reads I/D/S/P commands and prints one answer per command
    ├── bench.cpp    # performance test program: times each phase of an operation file and counts comparisons
    └── gen.cpp      # test data generator for the three data types in the report
```

The skip list itself is in `skiplist.h`. The project asks for three programs: the skip list functions are used by `main.cpp`, the performance test program is `bench.cpp`, and the test data generator is `gen.cpp`. Compile each `.cpp` file on its own; `skiplist.h` is found because it is in the same folder.

Use Linux, WSL or macOS with a C++17 compiler (GCC or Clang). Run the commands below from the submission directory, keeping the same shell. All generated files go to an external temporary directory.

## Build and run the sample

```bash
ADS_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/ads-p8.XXXXXX")"
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/main.cpp -o "$ADS_RUN_DIR/skiplist"
printf 'I 30\nI 10\nI 20\nI 40\nI 10\nS 20\nS 25\nD 10\nD 15\nS 10\nP\n' > "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/skiplist" < "$ADS_RUN_DIR/sample.in"
"$ADS_RUN_DIR/skiplist" 4 7 < "$ADS_RUN_DIR/sample.in"
```

Each input line is one command: `I key` inserts, `D key` deletes, `S key` searches and `P` prints the list; keys are 64-bit signed integers, and lines starting with `#` are ignored. The program prints one line per command: `inserted` or `exists`, `deleted` or `missing`, `found` or `missing`. `P` prints `size N levels M` and then the keys on each level from the top level `M` down to level 1. A bad line gives an error message and no output.

The optional arguments are `skiplist [2|4] [SEED]`: `2` means p = 1/2 (the default) and `4` means p = 1/4; `SEED` (default 1) seeds the coin flips. For the sample, both runs first print `inserted` four times, then `exists`, `found`, `missing`, `deleted`, `missing`, `missing`. The default run then prints `size 3 levels 6` and the levels from `6: 30` down to `1: 20 30 40`; the run with `4 7` prints `size 3 levels 1` and `1: 20 30 40`. The levels depend only on the seed, so they are the same with every compiler.

## Sanitizer check

```bash
g++ -std=c++17 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer code/main.cpp -o "$ADS_RUN_DIR/skiplist-san"
"$ADS_RUN_DIR/skiplist-san" < "$ADS_RUN_DIR/sample.in"
```

The output should be the same as the default run above, with no sanitizer messages. This is a small check, not the full test suite reported in the PDF.

## Performance test program: generate data and time the structures

`gen.cpp` takes `N type seed` and prints an operation file. `type` is `random`, `sorted` or `mixed` (see the report). A line `# name` starts each phase; the first phase `build` inserts N keys. The same arguments give the same file with any compiler.

`bench STRUCTURE RUNS [SEED]` is the performance test program; every time and comparison count in the report comes from it. `STRUCTURE` is `skip2` (skip list, p = 1/2), `skip4` (p = 1/4), `set` (`std::set`) or `list` (sorted linked list). It reads the whole file, runs the build phase once without timing, then runs the other phases once as warmup and `RUNS` more times on the same list, timing only the operations (not start-up or input reading); a replay shorter than 2 ms is repeated and averaged. For skip lists it first prints `shape nodes pointers top_level`. Then it prints one line per phase: `phase name count median_ns min_ns max_ns comparisons_per_op successful_ops`, where the times are per operation and `std::set` prints `-` for comparisons.

```bash
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/gen.cpp -o "$ADS_RUN_DIR/gen"
g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic code/bench.cpp -o "$ADS_RUN_DIR/bench"
"$ADS_RUN_DIR/gen" 100000 random 1 > "$ADS_RUN_DIR/random.in"
"$ADS_RUN_DIR/bench" skip2 10 1 < "$ADS_RUN_DIR/random.in"
"$ADS_RUN_DIR/bench" set 10 < "$ADS_RUN_DIR/random.in"
```

The skip list run prints `shape 100000 199207 16` (2 pointers per node on average) and four phases `search-hit`, `search-miss` (50000 operations each), `insert` and `delete` (10000 each). The comparisons per search are `32.3025` for both searches; the successful operations are 50000, 0, 10000 and 10000. These numbers do not depend on the machine; the times do. The report uses seeds 1 to 3 for every size from 1000 to 2000000, with 10 measured runs.

## Full checks

The Python checker (a Python skip list with the same random numbers, invariant checks, bad inputs, generator portability, leak check) and the scripts that run the experiments and draw the figures are kept in the authors' working directory and are not part of this bundle.
