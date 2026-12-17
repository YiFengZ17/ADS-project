# Traveling Salesman Problem

Author: YiFeng Zheng
Reviewer: YuJie Sun

Group number: 17

Date: 2026-12-09

## Abstract

We solve the Traveling Salesman Problem on the 2D plane with two local search algorithms: Hill Climbing and Simulated Annealing. Both algorithms use the same 2-opt move, which reverses one part of the tour, so our tests compare only how they search. We also test a restarted Hill Climbing that tries the same number of moves as Simulated Annealing. On uniform, clustered and grid inputs with 50 to 500 cities, one hill climb finishes in under 5 ms, but gets stuck in tours that are 5% to 11% longer than our reference tours on uniform and grid inputs, and 1% to 9% longer on clustered inputs. Restarting Hill Climbing helps when $n$ is small, yet gets worse as $n$ grows. Simulated Annealing takes 8 to 13 times longer than restarted Hill Climbing for the same move count, but finds shorter tours in 564 of 630 paired runs and stays within 3.5% of the reference up to 500 cities.

# Introduction

In the Traveling Salesman Problem, we are given $n$ cities as points $(x_i, y_i)$ on the 2D plane. The distance between two cities $a$ and $b$ is the Euclidean distance $\sqrt{(x_a - x_b)^2 + (y_a - y_b)^2}$. We want to find a tour: a loop that visits every city once and goes back from the last city to the first, with the smallest total length.

Our program reads `n` on the first line and then `n` lines of integer coordinates `x y`. By default it prints the tour length on the first line, and the $n$ city indices from `0` to `n-1` in visiting order on the second line. It also has a `stats` mode for timing and a `trace` mode that logs the tour length during the search.

The hard part is that the problem is NP-hard [1, ch. 34], so we do not have a fast exact algorithm for large inputs. Trying every tour is impossible even at the smallest size we test: for $n = 50$ cities, fixing the start and ignoring direction still leaves $(50 - 1)!/2 \approx 3.0 \times 10^{62}$ tours. So instead of finding a proven best tour, we use local search: start from a random tour and keep making small changes to shorten it. In this project we write Hill Climbing and Simulated Annealing on the same move rule, and compare how they explore, get out of traps and converge. Below we shorten Hill Climbing to HC and Simulated Annealing to SA.

# Algorithm Specification

## Tour and 2-opt Moves

We store a tour as an array $t[0 \dots n-1]$ that holds each city $0, \dots, n-1$ once, with an edge from $t[i]$ to $t[(i+1)\bmod n]$. Before the search begins, we compute the distance between every pair of cities and save it in an $n \times n$ table `d`, so any edge length is looked up in $O(1)$ time.

Both algorithms use **2-opt** moves [2]. A 2-opt move picks two edges $(t[i], t[i+1])$ and $(t[j], t[j+1])$ with $0 \le i < j < n$ that do not share a city, cuts them, and reconnects the two pieces the only other way that keeps one loop: $(t[i], t[j])$ and $(t[i+1], t[j+1])$. This simply reverses the part $t[i+1 \dots j]$ of the array. Pairs with $j = i+1$ or $(i, j) = (0, n-1)$ share a city and change nothing, so we skip them. That leaves $n(n-3)/2$ useful moves when $n \ge 4$.

We choose 2-opt for two reasons. First, we can find the change in tour length $\Delta$ with only four lookups:

$$\Delta(i, j) = d(t[i], t[j]) + d(t[i+1], t[j+1]) - d(t[i], t[i+1]) - d(t[j], t[j+1]),$$

so checking one move takes $O(1)$ time instead of adding up all $n$ edges. Second, if two edges cross on the plane, replacing them with the two non-crossing edges always makes the tour shorter by the triangle inequality. So any tour that no 2-opt move can improve has no edge crossings.

For example, take four corners of a square: $0=(0,0)$, $1=(10,10)$, $2=(10,0)$, $3=(0,10)$, in the crossing order $t = [0, 1, 2, 3]$ of length $20 + 20\sqrt{2} \approx 48.28$. The 2-opt move $i=0, j=2$ cuts the two diagonals $(0,1)$ and $(2,3)$ and adds $(0,2)$ and $(1,3)$. Reversing $t[1 \dots 2]$ gives $[0, 2, 1, 3]$ of length $40$. When we apply a move in code, we reverse whichever side of the loop has fewer cities, $t[i+1 \dots j]$ or the rest of the loop, because both give the same tour and reversing the shorter side takes fewer swaps.

## Hill Climbing

Hill Climbing is the simplest greedy search: it only accepts moves that make the tour shorter, and stops when no move helps.

We start from a random tour made by Fisher–Yates shuffle and scan for the first move that improves it:

1. **Scan.** Check every useful pair $(i, j)$ in order with $0 \le i < n-2$ and $i+2 \le j < n$.
2. **Accept.** Compute $\Delta(i, j)$. If $\Delta(i, j) < -\varepsilon$, where $\varepsilon = \max(10^{-9}, 10^{-14} S)$ and $S$ is the total length of the four edges in the move, apply the move right away, update the tour length, and keep scanning.
3. **Stop.** Repeat full scans until one whole scan finds no improving move. The tour is now a **local optimum**: no single 2-opt move can make it shorter.

We take the first improving move we see instead of scanning all $n(n-3)/2$ pairs to pick the best one. Early in a random tour many edges cross, so fixing each crossing right away cleans up the tour much faster.

A single hill climb stops early because it can never undo an early bad choice. To compare HC and SA with the same number of move checks, we also write `hc-restart`: whenever a climb stops and we still have move checks left in the budget, we build a new random tour and climb again, keeping the shortest tour we ever find.

## Simulated Annealing

Hill Climbing only goes downhill, so once it falls into a valley that is not the best tour, it is stuck. Simulated Annealing [3] borrows an idea from slowly cooling metal. At the start, when the *temperature* $T$ is high, the search can sometimes accept a longer tour, which lets it climb out of a shallow valley. As $T$ cools down toward zero, worse moves become rare and the search settles into a deeper valley.

Starting from a random tour, our SA tries a fixed number of random 2-opt moves, $M = F \cdot n^2$, with $F = 50$ by default:

1. **Set the starting temperature.** Before the main loop, we try $1{,}000$ random 2-opt moves on the initial tour without changing it, and take the mean positive change $\bar{\Delta}_+$. We set $T_0 = \bar{\Delta}_+ / \ln(1/0.5)$ so that an average uphill move is accepted half of the time at the start.
2. **Try a move.** Pick a random useful pair $(i, j)$ and compute $\Delta = \Delta(i, j)$. Using the Metropolis rule [4], if $\Delta \le 0$ we always accept it; if $\Delta > 0$ we draw a random number $u \in [0, 1)$ and accept it only when $u < e^{-\Delta / T}$.
3. **Keep the best tour.** Because uphill moves can make the current tour worse, we save a copy of the shortest tour seen so far and return that copy at the end.
4. **Cool down.** After each step we multiply $T$ by $\alpha = (10^{-3})^{1/M}$, so $T$ drops smoothly from $T_0$ to $T_{\text{end}} = 10^{-3} T_0$ over the $M$ steps.

Choosing $T_0$ from the input itself means the same code works on different coordinate scales and city layouts without tuning $T_0$ by hand for each input.

## Correctness and Termination

Both algorithms start with a list containing each city $0 \dots n-1$ once. A 2-opt move only reverses one part of the loop, so no city is added or lost, and every tour we visit or print is a valid loop.

Our formula for $\Delta(i, j)$ removes two old edges and adds two new ones; the other $n-2$ edges stay the same, since reversing their direction does not change Euclidean distance. At the end of each run we still add up all $n$ edges from scratch to print the exact length without rounding drift.

In Hill Climbing, every accepted move shortens the tour by more than $\varepsilon \ge 10^{-9}$, and the length can never go below $0$, so the climb must stop in finitely many steps. We let $\varepsilon$ grow with $S$ because of rounding: with coordinates near $10^9$, the computed $\Delta$ can be off by more than $10^{-7}$, so with a fixed $10^{-9}$ a move that changes nothing could look like an improvement, and HC could keep undoing and redoing such moves forever. On our test data $S < 6 \times 10^4$, so $\varepsilon$ is always $10^{-9}$. When a climb stops on its own, the last full scan checked every useful pair $(i, j)$ and found $\Delta(i, j) \ge -\varepsilon$, so the answer is always a 2-opt local optimum. Simulated Annealing runs for $M$ steps and always stops. However, because it picks moves at random instead of checking every pair, its final tour is not guaranteed to be a local optimum if $T_{\text{end}}$ is still a bit warm or if a few good pairs were missed near the end.

# Testing Results

## Method

We ran all tests on Ubuntu 24.04.4 LTS with an AMD Ryzen 7 H 255 CPU, GCC 13.3.0 with `-std=c++17 -O2 -Wall -Wextra -Wpedantic`, and Python 3.12. We also compiled once with AddressSanitizer and UndefinedBehaviorSanitizer using `-fsanitize=address,undefined` to catch memory or undefined-behavior bugs. We also reran all correctness tests on macOS with Apple clang 21, and every case gave the same result.

Our Python checker `scripts/check.py` tests every output independently. It checks that the tour visits each city $0 \dots n-1$ once, recomputes the length from scratch to match the printed number, checks that `hc` stops at a 2-opt local optimum, checks that no tour is shorter than a known best length, and verifies the counters in `stats` mode. On small inputs it also runs Python copies of `hc`, `hc-restart` and `sa` with the same `mt19937_64` random stream and checks that they produce the exact same tours and counts.

## Correctness Tests

| Test group (count) | Result | Purpose |
| --- | --- | --- |
| Hand-made cases (8) | PASS | Small cases with answers worked out by hand: 1 city, 2 cities, 3-4-5 triangle, crossing square, all points the same, 12-city polygon, 10 cities on a line, and a $4 \times 4$ grid. |
| Random small inputs (400) | PASS | $n \le 30$ with coordinate ranges from $1$ to $10^9$ and repeated points; exact match with Python copies, plus brute-force check on all 114 cases with $n \le 8$. |
| Generated inputs (45) | PASS | All three layouts `uniform`, `cluster` and `grid` for $n \in \{4, 10, 50, 100, 200\}$, 3 seeds each; valid tours and grid length $\ge 100n$. |
| Large inputs (6) | PASS | $n = 500$ with default SA budget and $n = 2{,}000$ with a short budget for all three layouts; valid tours and grid lower bound. |
| Huge coordinates (3) | PASS | 200 cities with coordinates up to $9.9 \times 10^8$ and many repeated points, where a fixed $\varepsilon = 10^{-9}$ made HC loop forever; every algorithm must stop and match the Python copies. |
| Bad inputs and flags (19) | PASS | Empty input, $n \le 0$, $n > 2{,}000$, missing or bad numbers, extra text, out-of-range coordinates, and bad command-line flags, seeds or budget factors must exit with an error. |
| Generator check (20) | PASS | `code/gen.cpp` must match a Python copy of `mt19937_64` byte for byte, and reject bad arguments such as odd grid sizes or grids too wide for the square. |

All 501 cases pass. On the 114 random inputs with $n \le 8$ where brute force gives the exact optimum, `hc` hits it in 109 cases, `hc-restart` in all 114, and `sa` in 108 cases under a small test budget of $1$ to $5 \cdot n^2$ moves. Under the sanitizers we run 119 smaller cases and see no errors.

## Test Data

All test inputs for our experiments come from `code/gen.cpp`. It takes `n type seed` and prints $n$ integer points in $[0, 10000]^2$. We avoid `uniform_int_distribution` so GCC and Clang generate the exact same input for the same arguments. The three layouts are:

1. **uniform**: each city gets random $x$ and $y$ in $[0, 10000]$.
2. **cluster**: we pick $k = \lfloor n / 50 \rfloor + 2$ centers in $[400, 9600]^2$ and place each city near a random center by averaging two random offsets in $[-400, 400]$. This makes tight groups of cities with long roads between them.
3. **grid**: we put $n$ cities on a rectangular grid with spacing $100$, as close to a square as possible with at least one even side, and shuffle their order. Because every neighbor is at least $100$ away and an even-sided grid has a simple snake loop of step $100$, the shortest tour has length exactly $OPT = 100n$.

For `grid` inputs we measure quality by the percent gap above $OPT = 100n$. For `uniform` and `cluster` inputs we do not know $OPT$ when $n \ge 50$, so we measure the percent gap above a **reference tour**: the shortest tour found by any normal run or by two extra long SA runs of $500n^2$ steps each on that input.

## Run Time and Solution Quality

We test seven sizes $n \in \{50, 100, 150, 200, 300, 400, 500\}$ on all three layouts, with 3 inputs per layout and size. On each input, each algorithm runs 1 warmup with `seed` 0 and then 10 measured runs with `seed` 1 to 10. We time only the search itself, not program start-up, reading input, or filling the distance table, and run the timed tests one at a time. Table 1 lists the median over the 3 inputs of the per-input median time, and the mean gap over all 30 runs.

**Table 1.** Median run time in ms and mean gap to reference in % over 3 inputs $\times$ 10 seeds per setting. For `grid`, the reference is the exact optimum $100n$. `HC-r` is restarted HC.

| Layout | Algo / Metric | $n=50$ | $n=100$ | $n=150$ | $n=200$ | $n=300$ | $n=400$ | $n=500$ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| uniform | HC (ms) | 0.044 | 0.243 | 0.501 | 0.753 | 1.47 | 2.69 | 4.82 |
| uniform | HC-r (ms) | 1.21 | 4.03 | 7.77 | 12.7 | 21.6 | 38.3 | 59.1 |
| uniform | SA (ms) | 9.45 | 40.9 | 89.6 | 126 | 227 | 418 | 756 |
| uniform | HC gap (%) | 7.38 | 9.71 | 9.13 | 11.02 | 11.23 | 10.36 | 11.43 |
| uniform | HC-r gap (%) | 2.34 | 4.95 | 5.70 | 6.56 | 7.36 | 7.83 | 8.31 |
| uniform | SA gap (%) | 2.08 | 3.10 | 2.21 | 3.44 | 2.22 | 2.19 | 2.74 |
| cluster | HC (ms) | 0.027 | 0.114 | 0.317 | 0.485 | 1.40 | 2.62 | 4.31 |
| cluster | HC-r (ms) | 0.510 | 1.83 | 4.52 | 7.79 | 18.3 | 38.4 | 56.6 |
| cluster | SA (ms) | 5.25 | 20.8 | 52.1 | 93.2 | 219 | 435 | 742 |
| cluster | HC gap (%) | 1.41 | 2.67 | 4.34 | 4.77 | 5.37 | 6.94 | 8.58 |
| cluster | HC-r gap (%) | 0.29 | 1.05 | 2.21 | 2.38 | 3.51 | 3.95 | 5.17 |
| cluster | SA gap (%) | 0.27 | 0.58 | 0.78 | 0.88 | 1.69 | 1.18 | 1.42 |
| grid | HC (ms) | 0.022 | 0.087 | 0.206 | 0.402 | 1.11 | 1.84 | 3.26 |
| grid | HC-r (ms) | 0.511 | 2.12 | 4.93 | 8.32 | 19.7 | 38.6 | 60.0 |
| grid | SA (ms) | 4.85 | 20.3 | 48.6 | 92.5 | 222 | 421 | 729 |
| grid | HC gap (%) | 5.38 | 6.29 | 6.20 | 6.44 | 6.68 | 7.17 | 7.10 |
| grid | HC-r gap (%) | 1.88 | 3.19 | 3.98 | 4.46 | 5.23 | 5.31 | 5.64 |
| grid | SA gap (%) | 1.05 | 1.33 | 1.12 | 1.74 | 1.48 | 1.59 | 1.72 |

Figures 1 and 2 show the run time on a log y-axis and the gap against $n$. The error bars go from the smallest to the largest value across all 30 runs.

![Median run time against the number of cities n on a log y-axis, one panel per layout](../figures/time.pdf)

![Mean gap to reference in percent against n, one panel per layout; error bars show min to max](../figures/quality.pdf)

Figure 3 shows convergence on `uniform` data with $n = 200$. The left panel tracks one single run with `seed = 1` as moves are tried; the right panel shows the final mean gap over 3 inputs $\times$ 5 seeds when we change the budget factor $F \in \{1, 3, 10, 25, 50, 150\}$.

![Left: search progress in one run on log-log axes; right: final gap against move budget for n = 200 uniform](../figures/convergence.pdf)

Figure 4 shows two tours on the same 100-city `uniform` input with `seed = 1`. Neither tour has any crossing edges, yet HC keeps several awkward detours, while SA finds a cleaner loop and saves 2,362 units, or 3.1%.

![Tours found on the same 100-city uniform input by one hill climb on the left and SA on the right](../figures/tours.pdf)

# Analysis and Comments

## Time and Space Complexity

Both algorithms store the $n$ points, the $n \times n$ distance table, and the tour, plus one copy of the best tour in SA and `hc-restart`. So total space is $O(n^2)$ from the distance table, and extra working space per move is $O(1)$.

Filling the distance table takes $O(n^2)$ time. Checking one 2-opt move takes $O(1)$ time, and applying an accepted move reverses at most $\lfloor n/2 \rfloor$ cities, which takes $O(n)$ time.

For **Hill Climbing**, each full scan checks $n(n-3)/2 = \Theta(n^2)$ moves. In the worst case, 2-opt hill climbing on 2D points can take an exponential number of steps [5]. On our random inputs, however, one climb only accepts $O(n)$ moves, about $124$ at $n=50$, $771$ at $n=200$, and $2{,}361$ at $n=500$ on `uniform`, and finishes in $6$ to $10$ scans. So in practice HC grows close to $O(n^2)$: from $n=100$ to $n=500$, where $n^2$ is $25\times$ larger, `uniform` HC time grows $20\times$ from $0.243$ ms to $4.82$ ms.

For **Simulated Annealing**, the loop checks $M = F \cdot n^2$ moves plus $1{,}000$ warm-up checks. If $A$ moves are accepted, the total time is $O(M + A \cdot n)$, which is $O(F n^3)$ in the worst case. On `uniform` data, SA accepts about $9\%$ of all tries at every size: $11{,}160$ of $126{,}000$ at $n=50$, and $1.14 \times 10^6$ of $1.25 \times 10^7$ at $n=500$. Its time grows $18.5\times$ from $40.9$ ms at $n=100$ to $756$ ms at $n=500$, which is close to $O(n^2)$ because many late reversals are short and move checks take most of the time.

**Why SA is 8 to 13 times slower than `hc-restart` for the same move count.** At $n=500$ on `uniform`, both `hc-restart` and `sa` check $12.501 \times 10^6$ moves, yet `hc-restart` takes $59.1$ ms while `sa` takes $756$ ms. Three things explain this:

1. **Many more reversals.** While $T$ is high, SA accepts $1.14 \times 10^6$ moves, while `hc-restart` accepts only $32{,}562$. That is 35 times more $O(n)$ array reversals.
2. **Extra work per move.** SA has to draw random numbers and compute `exp(-delta / T)` on uphill moves, whereas HC only runs two simple integer loops.
3. **Memory access.** HC scans the tour array in order, while SA jumps to random positions on every step.

## How the Two Algorithms Explore the Neighborhood

Even though both algorithms use the same 2-opt moves, they walk through the neighborhood very differently.

Hill Climbing scans all $n(n-3)/2$ pairs in order and never misses a pair. So when a climb stops, we know no improving 2-opt move exists anywhere: in our tests, 100% of `hc` runs and 97% to 100% of `hc-restart` runs end at a local optimum. SA picks moves at random, so when $n$ is large it can miss a few small improvements near the end. At $n=500$, 67% of SA runs on `uniform` and 97% on `grid` end at a 2-opt local optimum, while on `cluster` 0% do. In `cluster` data, roads between clusters are much longer than roads inside a cluster, so $T_0$ is large and $T_{\text{end}} = 10^{-3} T_0$ is still slightly warm for tiny moves inside a cluster.

HC also locks in its global shape early. Because it takes the first shorter move it sees, it removes crossings quickly, but the rough outline of the tour depends heavily on the random start. SA does not lock in right away: while $T$ is high it keeps breaking and rebuilding long edges, so it tries many global shapes before settling down.

## How They Escape Local Optima

The main difference between the two algorithms is what happens when no single 2-opt move can shorten the tour.

Single **HC** has no way out. As Figure 4 shows, a tour with no crossings can still have long detours that need a temporary worse step or a multi-edge change to fix. Since HC rejects every move with $\Delta \ge 0$, it stops right there. Its mean gap on `uniform` stays between $7.4\%$ and $11.4\%$, and it never reaches the exact optimum in any of the 210 `grid` runs.

**Restarted HC** tries to escape by throwing the whole tour away and climbing again from a new random start. When $n$ is small this helps a lot: at $n=50$ on `uniform`, it cuts the mean gap from $7.38\%$ to $2.34\%$, almost matching SA at $2.08\%$. However, as $n$ grows there are far more poor local optima, and the same $50n^2$ budget buys fewer climbs, dropping from about 20 climbs at $n=50$ to only 13 at $n=500$ on `uniform`. So `hc-restart` gets steadily worse with $n$: its gap rises from $2.34\%$ to $8.31\%$ on `uniform`, $0.29\%$ to $5.17\%$ on `cluster`, and $1.88\%$ to $5.64\%$ on `grid`.

**SA** climbs out of traps without throwing away the good parts of the tour. Accepting a worse move with chance $e^{-\Delta/T}$ lets it make a small detour to rearrange a bad region while keeping the rest of the tour intact. Because it builds on its progress instead of starting over, its gap barely grows with $n$: at $n=500$ it stays at $2.74\%$ on `uniform`, $1.42\%$ on `cluster`, and $1.72\%$ on `grid`. Across all 630 paired runs in Table 1, SA beats `hc-restart` in **564 runs**, or **89.5%**. On `grid`, SA hits the exact optimum $100n$ in 18 runs, with $13$ at $n=50$, $3$ at $n=100$, and $2$ at $n=150$, while `hc-restart` hits it only once and single HC never does.

## Convergence Speed and Move Budget

Figure 3 shows that HC is faster at first, while SA wins once the budget is large enough.

In the left panel for $n = 200$ on `uniform`, HC drops from $881\%$ gap to $11.0\%$ in $1.18 \times 10^5$ moves and stops at the orange square, while `hc-restart` later reaches $7.5\%$ and SA reaches $3.6\%$. During those first $10^5$ moves, SA is still hot: the light-blue current curve bounces around $600\%$ to $700\%$ gap because uphill moves happen almost as often as downhill ones. In the right panel, when the budget is tiny at $F = 1$ or $F = 3$, at most $1.2 \times 10^5$ moves, `hc-restart` beats SA with $25.35\%$ vs. $32.14\%$ and $9.88\%$ vs. $12.06\%$, because SA spends too much of a tiny budget wandering uphill.

After $10^5$ moves, `hc-restart` improves very slowly: its mean gap only drops from $8.62\%$ at $F = 10$ to $5.45\%$ at $F = 150$. On average it finds its best tour about halfway through the run, at fraction $0.49$ to $0.58$, because each restart is an independent try. SA does the opposite: once $T$ cools into the middle range between $3 \times 10^5$ and $1.5 \times 10^6$ moves in Figure 3, the tour drops steeply past both HC curves and keeps improving near the end, finding its best tour at fraction $0.83$ to $0.99$ for $n \ge 200$. On the right panel, SA passes `hc-restart` by $F = 10$ with $6.39\%$ vs. $8.62\%$, and falls to $1.25\%$ at $F = 150$.

## Effect of City Layout

The three layouts affect the two algorithms in different ways:

- **Uniform** has the largest gaps for every method, reaching $11.43\%$ for HC, $8.31\%$ for HC-r, and $2.74\%$ for SA at $n=500$, because the cities have no clear groups and many different global loops look fine locally.
- **Cluster** gives the smallest relative gaps, only $1.42\%$ for SA at $n=500$, because long edges jumping back and forth between clusters are easy for 2-opt to remove. Even so, HC often visits the clusters in a poor order with an $8.58\%$ gap at $n=500$, while SA orders the clusters well even if a few tiny edges inside clusters are not finished.
- **Grid** has many equal distances and straight lines, which create lots of *staircase* traps with diagonal steps of length $100\sqrt{2}$ instead of $100$. Single HC stays $5\%$ to $7\%$ above $OPT$, whereas SA stays within $1.74\%$ of $OPT$ at every size up to $n = 500$.

## Limitations and Improvements

1. SA stops at $T_{\text{end}} = 10^{-3} T_0$ and picks moves at random, so on `cluster` inputs it often leaves small improving 2-opt moves inside clusters. Running one quick HC scan taking under 5 ms right after SA would clean these up at almost no cost.
2. When $n$ is large, most random 2-opt pairs join cities that are far apart and are rejected once $T$ is low. Only trying moves between each city and its $k$ nearest neighbors would waste far fewer tries and make SA much faster.
3. On `uniform` and `cluster` inputs we compare against our best long SA run instead of the true optimum, so the real gaps on those two layouts may be slightly higher.

# Conclusion

We implemented Hill Climbing, both single-climb and restarted, and Simulated Annealing for 2D TSP using the same 2-opt moves, and tested them on uniform, clustered and grid inputs from 50 to 500 cities. Hill Climbing finishes in a few milliseconds by scanning moves in order, but gets stuck up to $11\%$ above our references; restarting it helps on small inputs and tiny budgets, yet still gets worse as $n$ grows. Simulated Annealing is 8 to 13 times slower than restarted HC for the same move count because it accepts many more reversals and computes `exp` on random moves, and it converges late in the run. However, allowing uphill moves lets it escape traps without throwing away the tour, so it beats restarted HC in 89.5% of paired runs and stays within $1.7\%$ of the exact optimum on 500-city grids.

# References

[1] T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, *Introduction to Algorithms*, 4th ed. Cambridge, MA, USA: MIT Press, 2022, ch. 34. [Publisher](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/).

[2] G. A. Croes, "A method for solving traveling-salesman problems," *Operations Research*, vol. 6, no. 6, pp. 791–812, 1958, doi: [10.1287/opre.6.6.791](https://doi.org/10.1287/opre.6.6.791).

[3] S. Kirkpatrick, C. D. Gelatt Jr., and M. P. Vecchi, "Optimization by simulated annealing," *Science*, vol. 220, no. 4598, pp. 671–680, 1983, doi: [10.1126/science.220.4598.671](https://doi.org/10.1126/science.220.4598.671).

[4] N. Metropolis, A. W. Rosenbluth, M. N. Rosenbluth, A. H. Teller, and E. Teller, "Equation of state calculations by fast computing machines," *The Journal of Chemical Physics*, vol. 21, no. 6, pp. 1087–1092, 1953, doi: [10.1063/1.1699114](https://doi.org/10.1063/1.1699114).

[5] M. Englert, H. Röglin, and B. Vöcking, "Worst case and probabilistic analysis of the 2-Opt algorithm for the TSP," *Algorithmica*, vol. 68, no. 1, pp. 190–264, 2014, doi: [10.1007/s00453-013-9801-4](https://doi.org/10.1007/s00453-013-9801-4).

# Author List

YiFeng Zheng: code, tests, experiments and report.

YuJie Sun: independent reproduction and approval.

# Declaration

We hereby declare that all work in this project, titled “Traveling Salesman Problem,” is our independent effort as a group.

# Signatures

YiFeng Zheng

YuJie Sun

# Source Code Appendix

The source code is in the `code/` folder of the submission. `code/main.cpp` holds the 2-opt helpers `move_delta`, `apply_move` and `is_local_optimum`, Hill Climbing `climb` and `hill_climbing`, restarted Hill Climbing `hill_climbing_restart`, and Simulated Annealing `simulated_annealing`, plus the `tour`, `stats` and `trace` modes in `main`. `code/gen.cpp` is the test data generator for `uniform`, `cluster`, and `grid` inputs. The `README.md` shows how to compile and run them.
