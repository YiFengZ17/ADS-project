# Traveling Salesman Problem

Author: YiFeng Zheng
Reviewer: YuJie Sun

Group number: 17

Date: 2026-12-09

## Abstract

We solve the planar Euclidean Traveling Salesman Problem (TSP) with two local search algorithms: Hill Climbing (HC) and Simulated Annealing (SA). Both algorithms share the same 2-opt neighborhood, where one move reverses a segment of the tour, so our tests compare only the search strategies. We also include a restarted Hill Climbing variant that uses the same number of move evaluations as SA. Across three city layouts (uniform, clustered and grid) with 50 to 500 cities, one hill climb finishes in under 5 ms but gets trapped in local optima that are 5% to 11% longer than our reference tours. Restarting HC helps on small inputs but still degrades as $n$ grows. SA takes roughly 10 to 13 times longer than restarted HC for the same move count, yet finds shorter tours in 564 of 630 paired runs and stays within 1.1% to 3.4% of the reference across all sizes up to 500 cities.

# Introduction

A delivery driver or a drilling machine often needs to visit a set of locations and return to the start while traveling as little as possible. This is the Traveling Salesman Problem (TSP). We are given $n$ cities as points $(x_i, y_i)$ in the plane, with the Euclidean distance $\sqrt{(x_a - x_b)^2 + (y_a - y_b)^2}$ between every pair of cities $a$ and $b$. We want a tour, that is, an ordering of all $n$ cities visited once each and returning from the last city back to the first, whose total length is as small as possible.

Our program reads `n` on the first line and then `n` lines of integer coordinates `x y`. In its default output mode it prints the total length of the tour on the first line and the $n$ city indices (from $0$ to $n-1$) in visiting order on the second line. It also supports a statistics mode for timing and a trace mode that records the tour length as the search runs.

The hard part is that TSP is NP-hard [1, ch. 34], so no fast exact algorithm is known for general inputs. Checking every possible tour is out of the question even at the smallest size in our tests: for $n = 50$ cities, fixing the starting city and ignoring direction still leaves $(50 - 1)!/2 \approx 3.0 \times 10^{62}$ distinct tours. Instead of searching for a proven optimum, we use local search: start from a valid tour and repeatedly change a small part of it to find a short tour within acceptable time. This project implements Hill Climbing and Simulated Annealing on the same neighborhood and compares how they explore, escape local optima and converge.

# Algorithm Specification

## Tour Representation and the 2-opt Neighborhood

We store a tour as an array $t[0 \dots n-1]$ that is a permutation of $\{0, \dots, n-1\}$. City $t[i]$ connects to $t[(i+1)\bmod n]$. Before the search starts, we compute the Euclidean distance between every pair of cities and keep it in a flat $n \times n$ table `d`, so looking up any edge length takes $O(1)$ time.

Both algorithms use the **2-opt** neighborhood [2]. A 2-opt move picks two non-adjacent edges $(t[i], t[i+1])$ and $(t[j], t[j+1])$ with $0 \le i < j < n$, removes them, and reconnects the two open paths the only other way that still forms a single cycle: $(t[i], t[j])$ and $(t[i+1], t[j+1])$. Reconnecting this way reverses the segment $t[i+1 \dots j]$. We skip trivial pairs where $j = i+1$ or $(i, j) = (0, n-1)$, because they share an endpoint and do not change the tour. That leaves $n(n-3)/2$ distinct 2-opt moves for $n \ge 4$.

**Why 2-opt.** First, computing the change in length $\Delta$ needs only four table lookups:

$$\Delta(i, j) = d(t[i], t[j]) + d(t[i+1], t[j+1]) - d(t[i], t[i+1]) - d(t[j], t[j+1]),$$

so evaluating a candidate move takes $O(1)$ time without recomputing the whole tour. Second, in the plane, if two edges cross each other, replacing them with the two non-crossing edges strictly shortens the tour by the triangle inequality; thus any tour that cannot be improved by a 2-opt move has no self-crossings.

For example, consider four cities forming a square: $0=(0,0)$, $1=(10,10)$, $2=(10,0)$, $3=(0,10)$, in the crossing order $t = [0, 1, 2, 3]$ of length $20 + 20\sqrt{2} \approx 48.28$. The 2-opt move $(i=0, j=2)$ removes edges $(0,1)$ and $(2,3)$ (the two diagonals) and adds $(0,2)$ and $(1,3)$, reversing $t[1 \dots 2]$ to give $[0, 2, 1, 3]$ of length $40$. When applying a move we reverse whichever side of the cycle has fewer cities, $t[i+1 \dots j]$ or its complement, since reversing the complement produces the same undirected cycle in fewer swaps.

## Hill Climbing

**Why.** Hill Climbing (HC) is the simplest greedy local search: it moves only to shorter tours and stops as soon as no single 2-opt move improves the tour.

**How one climb works.** We start from a uniformly random permutation (Fisher–Yates shuffle) and use **first-improvement** scanning:

1. **Scan.** Loop over all non-trivial pairs $(i, j)$ in lexicographic order ($0 \le i < n-2$, $i+2 \le j < n$).
2. **Accept.** Compute $\Delta(i, j)$. If $\Delta(i, j) < -\varepsilon$ (with $\varepsilon = 10^{-9}$ to avoid floating-point drift), apply the move immediately, update the tour length, and keep scanning.
3. **Stop.** Repeat full scans until an entire pass over all $n(n-3)/2$ moves finds no improvement. The resulting tour is a 2-opt **local optimum**: no single 2-opt move can shorten it.

We choose first-improvement instead of best-improvement (which checks all $n(n-3)/2$ moves before making one change) because early in a random tour many edges cross, and accepting each fix at once removes crossings much faster.

**Restarted Hill Climbing.** A single hill climb stops early because it cannot undo bad choices. To compare HC and SA fairly under the same number of move evaluations, we also implement `hc-restart`: whenever a climb reaches a local optimum and move evaluations remain in the budget, we generate a new random tour and climb again, returning the shortest tour found across all climbs.

## Simulated Annealing

**Why.** Hill Climbing only goes downhill, so once it enters a valley whose bottom is not the global optimum, it is stuck. Simulated Annealing (SA) [3] borrows an idea from slow cooling of metals: at first, when the *temperature* $T$ is high, the search occasionally accepts a longer tour so it can climb out of shallow valleys; as $T$ drops toward zero, it accepts fewer uphill moves and settles into a deep valley.

**How our SA works.** Starting from a random tour, we run a fixed number of random 2-opt trials $M = F \cdot n^2$ (by default $F = 50$, so $M = 50n^2$):

1. **Choose the starting temperature.** Before the main loop, we sample $1{,}000$ random non-trivial 2-opt moves on the initial random tour without applying them, and compute the mean positive change $\bar{\Delta}_+$. We set $T_0 = \bar{\Delta}_+ / \ln(1 / 0.5)$ so that an average uphill move is accepted with probability $0.5$ at the start.
2. **Propose and decide.** At each step, pick a non-trivial move $(i, j)$ uniformly at random and compute $\Delta = \Delta(i, j)$. Following the Metropolis rule [4], if $\Delta \le 0$ we always apply the move; if $\Delta > 0$ we draw $u \in [0, 1)$ uniformly and apply the move when $u < e^{-\Delta / T}$.
3. **Track the best tour.** Because uphill moves can make the current tour worse, we keep a separate copy of the shortest tour seen at any step and return that copy at the end.
4. **Cool down.** After every step we multiply $T$ by a constant factor $\alpha = (10^{-3})^{1/M}$, so the temperature decreases geometrically from $T_0$ to $T_{\text{end}} = 10^{-3} T_0$ over the $M$ steps.

Setting $T_0$ from the input's own edge differences makes the schedule adapt automatically to different coordinate scales and city layouts without manual tuning per input.

## Correctness and Termination

**Valid tour.** Both algorithms begin with a permutation of $\{0, \dots, n-1\}$. A 2-opt move only reverses a contiguous segment of the cyclic permutation, which keeps every city appearing exactly once. Therefore every intermediate and returned tour is a valid Hamiltonian cycle.

**Exact length.** Our incremental formula $\Delta(i, j)$ subtracts the two removed edges and adds the two new edges; all other $n-2$ edges stay untouched (their direction flips on the reversed segment, which does not change symmetric Euclidean distances). At the end of each run we recompute the printed length directly from the final tour array to avoid accumulated rounding error.

**Termination and local optimality.** In Hill Climbing, every accepted move reduces the tour length by more than $\varepsilon = 10^{-9}$, and a tour length is bounded below by $0$, so the loop must terminate in finitely many steps. When one climb finishes without hitting a budget limit, the last pass checked every non-trivial pair $(i, j)$ and found $\Delta(i, j) \ge -\varepsilon$, so the output is guaranteed to be a 2-opt local optimum. Simulated Annealing runs for exactly $M$ steps and always terminates; however, because it samples moves at random rather than scanning all pairs, its returned tour is not guaranteed to be a 2-opt local optimum when $T_{\text{end}}$ is still positive or a few improving pairs were not sampled near the end.

# Testing Results

## Method

We tested on Ubuntu 24.04.4 LTS with an AMD Ryzen 7 H 255 CPU, GCC 13.3.0 (`g++ -std=c++17 -O2 -Wall -Wextra -Wpedantic`), and Python 3.12. We also compiled once with AddressSanitizer and UndefinedBehaviorSanitizer (`-fsanitize=address,undefined`) to check for memory and undefined-behavior bugs.

Our checker (`scripts/check.py`) verifies every output tour independently: it checks that the output is a permutation of $0 \dots n-1$, recomputes the Euclidean tour length from scratch to match the printed length, checks that `hc` always stops at a 2-opt local optimum, checks that no algorithm ever returns a tour shorter than a known optimum, and checks the `stats` counters. For small inputs it also runs step-by-step Python rewrites of `hc`, `hc-restart` and `sa` using the same `mt19937_64` random stream and requires identical tours and move counters.

## Correctness Tests

| Test group (count) | Result | Purpose |
| --- | --- | --- |
| Hand-made cases (8) | PASS | Known optima worked out by hand: 1 city, 2 cities, 3-4-5 triangle, crossing square, all identical points, 12-city convex polygon, 10 cities on a line, and a $4 \times 4$ grid. |
| Random small inputs (400) | PASS | $n \le 30$ with coordinate spans from $1$ to $10^9$ (including duplicate cities and ties); exact match with Python rewrites, and brute-force check on all 114 cases with $n \le 8$. |
| Generated inputs (45) | PASS | All three generator types (`uniform`, `cluster`, `grid`) for $n \in \{4, 10, 50, 100, 200\}$, 3 seeds each; valid tours and grid length $\ge 100n$. |
| Large inputs (6) | PASS | $n = 500$ (default SA budget) and $n = 2{,}000$ (short budget) across all three types; valid tours and grid lower bound. |
| Bad inputs and arguments (15) | PASS | Empty input, $n \le 0$, $n > 2{,}000$, missing coordinates, non-numeric tokens, trailing garbage, out-of-range coordinates, and invalid CLI flags must all exit with an error. |
| Generator check (19) | PASS | `code/gen.cpp` must produce the exact same input as a Python reference of `mt19937_64` across compilers, and reject invalid arguments (such as odd grid sizes). |

All 493 cases pass. On the 114 random inputs with $n \le 8$ where we compute the exact optimum by brute force, `hc` reaches the optimum in 109 cases, `hc-restart` in all 114, and `sa` (with a tiny test budget of $1$ to $5 \cdot n^2$ steps) in 108 cases. Under AddressSanitizer and UndefinedBehaviorSanitizer, we run the quick subset of 111 cases and get zero errors.

## Test Data

All test inputs for the experiments come from our generator `code/gen.cpp`, which takes `n type seed` and prints $n$ integer city coordinates in $[0, 10000]^2$. It avoids `uniform_int_distribution` so any compiler produces the same input for the same arguments. The three layouts are:

1. **uniform**: each city's $x$ and $y$ are drawn uniformly at random from $[0, 10000]$.
2. **cluster**: we place $k = \lfloor n / 50 \rfloor + 2$ cluster centers in $[400, 9600]^2$ and sample each city around a random center using the average of two uniform offsets in $[-400, 400]$. This creates tight groups of cities separated by long gaps, similar to towns along a highway.
3. **grid**: we arrange $n$ cities on a rectangular grid of spacing $100$ whose side lengths are as square as possible with at least one even side, then shuffle their input order. Because every city is at distance at least $100$ from its nearest neighbor and an even-sided grid admits a snake-like cycle of unit steps, the exact optimal tour length is $OPT = 100n$.

For `grid` inputs we measure solution quality directly as the percentage gap above $OPT = 100n$. For `uniform` and `cluster` inputs $OPT$ is unknown for $n \ge 50$, so we measure the percentage gap above a **reference tour** $L_{\text{ref}}$, defined as the shortest tour found across all normal runs plus two extra long SA runs ($500n^2$ steps each) per input.

## Run Time and Solution Quality

We test seven sizes $n \in \{50, 100, 150, 200, 300, 400, 500\}$ across all three layouts, with 3 generated inputs per layout and size. On each input, each algorithm runs 1 warmup (`seed` 0) followed by 10 measured runs (`seed` 1 to 10). Timing covers only the search itself—not program start-up, input reading, or building the distance table—and the timed runs execute sequentially one at a time. For each layout and size we report the median across the 3 inputs of the per-input median time, and the mean gap over all 30 runs.

**Table 1.** Median run time (ms) and mean gap to reference (%) across 3 inputs $\times$ 10 seeds per setting. For `grid`, the reference is the exact optimum $100n$.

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

Figures 1 and 2 plot the run time (log scale on the vertical axis) and the percentage gap against $n$, with error bars showing the smallest and largest value across all 30 runs at each size.

![Median run time against the number of cities n (log y-axis), one panel per layout](../figures/time.pdf)

![Mean gap to reference (%) against n, one panel per layout; error bars show min to max](../figures/quality.pdf)

To inspect convergence speed directly, Figure 3 shows two views on `uniform` data with $n = 200$: on the left, the gap to reference during one single run (`seed = 1`) against the number of moves tried; on the right, the final mean gap (over 3 inputs $\times$ 5 seeds) when we vary the move-budget factor $F \in \{1, 3, 10, 25, 50, 150\}$.

![Left: search progress in one run (log-log); right: final gap against move budget (n = 200, uniform)](../figures/convergence.pdf)

Figure 4 illustrates the geometric difference on a 100-city uniform input (`seed = 1`). Both tours have zero edge crossings, yet Hill Climbing is trapped with long awkward detours, whereas SA untangles the global shape and saves 2,362 units (3.1%).

![Tours found on the same 100-city uniform input by one hill climb (left) and SA (right)](../figures/tours.pdf)

# Analysis and Comments

## Time and Space Complexity

**Space complexity.** Both algorithms store the $n$ coordinates, the $n \times n$ distance table, and the current tour (plus a copy of the best tour in SA and `hc-restart`). Total space is $O(n^2)$ due to the distance table, and the auxiliary working space during each update is $O(1)$.

**Time complexity.** Precomputing the distance table takes $O(n^2)$ time. In both algorithms, evaluating one 2-opt move takes $O(1)$ time, while applying an accepted move reverses at most $\lfloor n/2 \rfloor$ cities, taking $O(n)$ time.

For **Hill Climbing**, one full scan evaluates $n(n-3)/2 = \Theta(n^2)$ moves. In the worst case, 2-opt hill climbing on Euclidean instances can require an exponential number of improving moves before reaching a local optimum [5]. In practice on our random inputs, however, a single climb accepts only $O(n)$ moves (about $124$ at $n=50$, $771$ at $n=200$, and $2{,}361$ at $n=500$ on `uniform`) and needs only $6$ to $10$ scans, so its measured time grows roughly like $O(n^2)$: going from $n=100$ to $n=500$ ($25\times$ larger $n^2$) increases `uniform` HC time from $0.243$ ms to $4.82$ ms ($20\times$).

For **Simulated Annealing**, the loop performs exactly $M = F \cdot n^2$ move evaluations plus $1{,}000$ warm-up samples. Let $A$ be the number of accepted moves; each accepted move costs $O(n)$, so the total time is $O(M + A \cdot n) = O(F n^3)$ in the worst case (if a constant fraction of all moves are accepted). In our runs on `uniform`, SA accepts roughly $9\%$ of all proposed moves across every size ($11{,}160$ of $126{,}000$ at $n=50$ and $1.14 \times 10^6$ of $1.25 \times 10^7$ at $n=500$), and its time grows by $18.5\times$ from $n=100$ ($40.9$ ms) to $n=500$ ($756$ ms)—between $n^2$ ($25\times$) and $n^3$ ($125\times$), because small reversals dominate near the end while evaluation overhead is $O(n^2)$.

**Why SA is 10 to 13 times slower than restarted HC for the same move count.** At $n=500$ (`uniform`), both `hc-restart` and `sa` evaluate exactly $12.501 \times 10^6$ moves, yet `hc-restart` finishes in $59.1$ ms while `sa` takes $756$ ms. Three implementation-level costs explain this gap:

1. **Far more tour reversals.** During the hot phase, SA accepts $1.14 \times 10^6$ moves, compared with only $32{,}562$ accepted moves in `hc-restart`—**35 times** more $O(n)$ array reversals.
2. **Per-move math and randomness.** Each SA step generates random indices, draws a uniform float, and computes `exp(-delta / T)` on uphill moves, whereas HC uses simple nested integer loops with no random calls or transcendental math.
3. **Cache locality.** HC scans `(i, j)` sequentially along the tour array, while SA jumps to random pairs on every step.

## Neighborhood Exploration Strategies

Even though both algorithms share the exact same 2-opt moves, they explore the neighborhood in completely different ways.

**Deterministic scan vs. random sampling.** Hill Climbing scans all $n(n-3)/2$ pairs systematically and never skips a pair. This guarantees that when it stops, no improving 2-opt move remains anywhere in the tour: in our tests, 100% of single HC runs (and 97%–100% of `hc-restart` runs) end at a strict 2-opt local optimum. In contrast, SA samples moves at random. When $n$ is large, some improving moves may never be picked during the cold tail, or $T_{\text{end}}$ may still allow tiny fluctuations. On `uniform` at $n=500$, 67% of SA runs end at a 2-opt local optimum; on `grid`, 97% do; on `cluster`, 0% do, because inter-cluster edges are much longer than intra-cluster edges, so $T_0$ (and hence $T_{\text{end}} = 10^{-3} T_0$) remains warm relative to short local edges inside a cluster.

**Immediate commitment vs. exploration.** First-improvement HC greedily commits to whichever shortening move appears first in index order. This quickly removes crossings, but locks in the tour's large-scale shape early based on the accidental initial permutation. SA resists locking in early: while $T$ is high, it freely breaks and reforms long edges, exploring many global shapes before committing to local details.

## Mechanisms to Escape Local Optima

The biggest behavioral difference between the two algorithms is how they react once no single 2-opt move can improve the current tour.

**Single HC has no escape.** Once a climb finishes, the tour has no crossings, yet it can still have inefficient detours (as in Figure 4, left) that require temporarily lengthening the tour—or changing three or more edges at once—to fix. Because HC refuses every move with $\Delta \ge 0$, it stops immediately. As a result, its mean gap on `uniform` stays between $7.4\%$ and $11.4\%$, and it never finds the exact optimum on any of the 210 `grid` runs.

**Random restarts vs. thermal jumps.** Restarted HC escapes a local optimum by throwing away the entire tour and starting over from a fresh random permutation. At small $n$ this works reasonably well: at $n=50$ (`uniform`), `hc-restart` cuts the mean gap from $7.38\%$ to $2.34\%$, nearly matching SA ($2.08\%$). However, as $n$ grows, the number of poor local optima grows rapidly while the fixed $50n^2$ budget buys fewer independent climbs (about $20$ climbs at $n=50$, dropping to $13$ climbs at $n=500$ on `uniform`). Consequently, `hc-restart`'s gap climbs steadily with $n$: from $2.34\%$ to $8.31\%$ on `uniform`, $0.29\%$ to $5.17\%$ on `cluster`, and $1.88\%$ to $5.64\%$ on `grid`.

SA escapes local optima **without** discarding good parts of the tour. By accepting uphill moves with probability $e^{-\Delta/T}$, it makes small detours to climb over energy barriers and reorganize medium-scale clusters of edges while keeping the rest of the tour intact. Because it builds continuously on its previous work, SA's gap barely grows with $n$: at $n=500$ it achieves $2.74\%$ on `uniform`, $1.42\%$ on `cluster`, and $1.72\%$ on `grid`. Across all 630 paired runs in Table 1, SA beats `hc-restart` in **564 runs (89.5%)**, and on `grid` it hits the exact optimum $100n$ in 18 runs ($13$ at $n=50$, $3$ at $n=100$, $2$ at $n=150$), versus only 1 run for `hc-restart` and 0 for single HC.

## Convergence Speed and Effect of Move Budget

Figure 3 reveals a clear crossover in convergence speed.

**Early convergence (HC wins).** In the left panel (`n = 200`, `uniform`), HC drops from $881\%$ gap to $11.0\%$ gap in $1.18 \times 10^5$ moves and terminates at the orange square (while `hc-restart` reaches $7.5\%$ and SA finishes at $3.6\%$). During those same first $10^5$ moves, SA is still in its hot phase: the light-blue current-tour curve bounces around $600\%$–$700\%$ gap because uphill moves are accepted almost as often as downhill ones. Consistently, in the right panel, when the budget is tiny ($F = 1$ or $F = 3$, i.e., $4 \times 10^4$ or $1.2 \times 10^5$ moves), `hc-restart` beats SA ($25.35\%$ vs. $32.14\%$, and $9.88\%$ vs. $12.06\%$), because SA cools too abruptly or spends too much of a tiny budget wandering uphill.

**Late convergence (SA wins).** After $10^5$ moves, `hc-restart` gains very little from extra restarts: its mean gap falls only from $8.62\%$ at $F = 10$ to $5.45\%$ at $F = 150$, and on average it finds its best tour halfway through the run (fraction $0.49$–$0.58$ of total evaluations), because every restart is an independent draw from the same distribution of local optima. SA behaves the opposite way: once $T$ cools into the productive range (between $3 \times 10^5$ and $1.5 \times 10^6$ moves in Figure 3, left), its tour length plunges steeply past both HC curves and keeps improving late into the run (its best tour is found at fraction $0.83$–$0.99$ of the run for $n \ge 200$). On the budget curve, SA overtakes `hc-restart` by $F = 10$ ($6.39\%$ vs. $8.62\%$) and continues dropping down to $1.25\%$ at $F = 150$.

## Effect of City Layout

The three layouts highlight how problem structure shapes both algorithms:

- **Uniform** has the widest gaps for all methods ($11.43\%$ HC, $8.31\%$ HC-restart, $2.74\%$ SA at $n=500$), because cities have no natural grouping and many global orderings look locally plausible.
- **Cluster** is easiest in relative gap ($1.42\%$ SA at $n=500$), because bad edges connecting distant clusters are huge and quickly removed by 2-opt. Yet once cities are grouped into clusters, HC still struggles to optimize the order in which clusters are visited ($8.58\%$ gap at $n=500$), whereas SA arranges the inter-cluster path cleanly even though its intra-cluster edges are not fully polished.
- **Grid** has many equal-length edges and long straight corridors, creating countless *staircase* local optima with extra diagonal steps of length $\sqrt{2} \cdot 100$ instead of $100$. Single HC gets stuck with roughly $6\%$–$7\%$ extra length across all sizes, while SA keeps the true optimality gap below $1.74\%$ up to $n = 500$.

## Limitations and Improvements

1. **Unpolished SA endpoints on clustered inputs.** Because SA samples moves randomly and stops at $T_{\text{end}} = 10^{-3} T_0$, its returned tour is not always a 2-opt local optimum—especially on `cluster` inputs where small intra-cluster edges stay warm relative to $T_0$. Running one fast deterministic HC pass (taking $<5$ ms) at the end of SA would remove all remaining 2-opt crossings and short detours at negligible cost.
2. **Slow random search over all $n(n-3)/2$ pairs.** As $n$ grows, most random 2-opt pairs connect far-apart cities and are almost always rejected once $T$ is low. Restricting candidate moves to each city's $k$ nearest neighbors (a candidate list) would focus evaluations on promising local edges and greatly speed up SA.
3. **Reference quality for non-grid inputs.** For `uniform` and `cluster` inputs we measure gaps against our best long SA run rather than a proven exact optimum, so the true optimality gaps on those two layouts may be slightly larger than reported.

# Conclusion

We implemented Hill Climbing (single climb and restarted) and Simulated Annealing for the planar Traveling Salesman Problem on a shared 2-opt neighborhood, and tested them on uniform, clustered and grid inputs from 50 to 500 cities. Hill Climbing converges in a few milliseconds by scanning moves deterministically and accepting every improvement, but it cannot undo early mistakes and gets stuck $5\%$ to $11\%$ above our references; restarting it helps on small instances and tight budgets, yet still degrades as $n$ increases. Simulated Annealing runs 10 to 13 times slower than restarted Hill Climbing for the same move count due to frequent tour reversals, random sampling and `exp` evaluations, and converges late in the schedule, but its probabilistic uphill moves let it escape local optima without losing global structure—achieving shorter tours in 89.5% of paired runs and staying within $1.7\%$ of the exact optimum on 500-city grids.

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

The source code is in the `code/` folder of the submission. `code/main.cpp` implements the 2-opt neighborhood (`move_delta`, `apply_move`, `is_local_optimum`), Hill Climbing (`climb`, `hill_climbing`), restarted Hill Climbing (`hill_climbing_restart`), and Simulated Annealing (`simulated_annealing`), along with `tour`, `stats`, and `trace` output modes in `main`. `code/gen.cpp` is the portable test data generator for the `uniform`, `cluster`, and `grid` layouts. The `README.md` shows how to compile and run them.
