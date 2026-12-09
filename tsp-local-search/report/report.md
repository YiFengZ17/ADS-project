# Local Search for the Traveling Salesman Problem

Author: YiFeng Zheng
Reviewer: YuJie Sun

Group number: 17

Date: 2026-12-09

## Abstract

We look for short round trips through $n$ cities in the plane with two local search methods, Hill Climbing (HC) and Simulated Annealing (SA). Both start from the same random tour and change it with the same small step, the 2-opt move, which cuts two edges and reverses the part between them. HC looks at all $n(n-3)/2$ moves and takes the best one until no move helps; SA tries one random move at a time and sometimes accepts a longer tour, less and less often as a "temperature" falls. We tested them on three kinds of generated inputs with 50 to 500 cities and measured the gap to a lower bound (or to the known optimum). HC stops within 0.2 s at $n=500$, but its tours are 7% to 11% too long; SA needs about 1 s and gets within 1.7% to 4.1%. Restarting HC from new random tours for the same time as SA works well at $n=50$, but falls far behind SA for larger inputs (8.8% against 4.1% at $n=500$ on uniform inputs). We explain the difference by how the two methods use the neighbourhood, how SA can climb out of a local optimum, and how their running times grow with $n$.

# Introduction

A salesman has to visit $n$ cities and come back home. Every city is a point $(x,y)$ in the plane, and the cost of going from one city to another is the straight-line (Euclidean) distance between them. A tour visits every city exactly once and returns to the first one, so it is a closed loop. The problem is to find a tour that is as short as possible. This is the Traveling Salesman Problem (TSP).

Our program reads $n$ on the first line and then one line `x y` per city, with integer coordinates. The distances are computed as real numbers and are not rounded. The program prints the length of the tour it found and then the tour itself, as a list of the cities 1 to $n$ in visiting order, starting from city 1.

The hard part is the number of tours. With $n$ cities there are $(n-1)!/2$ different tours, which is about $3\times10^{62}$ already for $n=50$, so we can not try them all. The problem is NP-hard even when the cities are points in the plane [1], so we do not expect a fast exact algorithm either. Local search is a practical way out: start with some tour, and keep making small changes that make it shorter. The project asks us to build two classic local search methods, Hill Climbing and Simulated Annealing, and to explain how and why they behave differently: how they explore the possible changes, how they get out of a tour that no small change can improve, and how fast they converge.

# Algorithm Specification

## Tours and 2-opt Moves

We store a tour as an array $t[0..n-1]$ of cities: the tour goes from $t[0]$ to $t[1]$ and so on, and from $t[n-1]$ back to $t[0]$. A local search needs a set of small changes that it may make to a tour; the tours that one change can reach are called the *neighbourhood* of the tour. We use the 2-opt move, which goes back to Croes [2].

**The move.** A 2-opt move $(i,j)$ with $i<j$ removes the two edges $(t[i],t[i+1])$ and $(t[j],t[j+1])$ and adds the edges $(t[i],t[j])$ and $(t[i+1],t[j+1])$ (the index $j+1$ is taken modulo $n$). To keep one closed loop, the part $t[i+1..j]$ is reversed. All other edges stay the same, because a reversed part keeps its edges.

**The change in length.** Let $a=t[i]$, $b=t[i+1]$, $c=t[j]$, $e=t[j+1]$, and let $d(\cdot,\cdot)$ be the distance. The move changes the length by

$$\Delta(i,j) = d(a,c)+d(b,e)-d(a,b)-d(c,e).$$

So we know the effect of a move in $O(1)$ time from four entries of a distance table, without building the new tour. Only applying the move costs more, $O(n)$, because of the reversal.

**Which moves count.** When $j=i+1$, or when $i=0$ and $j=n-1$, the two removed edges touch each other and the move gives the same tour again. All other pairs give a different tour, so every tour has $n(n-3)/2$ neighbours, for example 124,250 for $n=500$.

**A small example.** Take the corners of a square with side 10 in the order $(0,0)$, $(10,10)$, $(10,0)$, $(0,10)$. This tour crosses itself and has length $20\sqrt2+20\approx48.3$. The move $(0,2)$ removes the two diagonals and adds two sides of the square: $\Delta=10+10-2\cdot10\sqrt2\approx-8.3$, and we get the best tour, of length 40.

## Hill Climbing

**Idea.** Hill Climbing only ever goes downhill: it makes a change only when the change shortens the tour. When no move helps, the tour is a *2-opt local optimum*, and the method stops.

**Best improvement (our main HC).** In every step we compute $\Delta(i,j)$ for all $n(n-3)/2$ moves and apply the move with the most negative $\Delta$. We stop when no move shortens the tour by more than $10^{-7}$. This small margin keeps rounding errors in the four distances from counting as an improvement.

**First improvement.** We also wrote the other common rule: scan the moves in the order of $(i,j)$, apply the first move with $\Delta<-10^{-7}$ at once, and go on scanning from the next move. The method stops after one full pass over all moves without any change. Each step is much cheaper, but each step also gains less.

**With restarts.** HC can not leave a local optimum by itself. The usual fix is to start again from a new random tour and keep the best local optimum. Our restart version runs first-improvement HC again and again until a given CPU time budget is used up. We use first improvement here because one climb is about 75 times faster than with best improvement at $n=500$, so the same budget gives many more local optima. In the experiments it gets the same CPU time as SA on the same input.

## Simulated Annealing

**Idea.** Kirkpatrick, Gelatt and Vecchi introduced SA as an optimization method [4]. It borrows the acceptance rule of Metropolis et al. [3] from physics: a move that makes the tour longer by $\Delta>0$ is still accepted with probability $e^{-\Delta/T}$, where $T>0$ is called the temperature. When $T$ is high, almost every move is accepted and the tour wanders around freely. As $T$ falls, longer tours are accepted less often, and at the end the method behaves like hill climbing.

**One step.** We pick a random move $(i,j)$: draw $i$ and $j$ uniformly from $0..n-1$, swap them if $i>j$, and draw again if the pair does not change the tour. Then we compute $\Delta(i,j)$. If $\Delta\leq0$ we accept the move. Otherwise we draw a random number $u\in[0,1)$ and accept if $u<e^{-\Delta/T}$. To apply an accepted move we reverse the shorter of the two parts, $t[i+1..j]$ or the rest of the tour $t[j+1..n-1],t[0..i]$. Both give the same loop, only read in the other direction, so a move costs at most $n/2$ swaps. We also keep a copy of the best tour seen so far; this is the tour we print.

**Start temperature.** We want about half of the uphill moves to be accepted at the start. So we try 1,000 random moves on the start tour, take the average $\bar\Delta$ of the positive changes, and set $T_0=\bar\Delta/\ln2$. Then a move with $\Delta=\bar\Delta$ is accepted with probability $e^{-\ln2}=0.5$.

**Cooling.** We use geometric cooling: we try $300n$ random moves at one temperature (one *level*), and then multiply $T$ by $\alpha=0.95$. At $n=500$ one level tries 150,000 moves, a little more than the 124,250 neighbours of a tour.

**Stopping.** We stop when five levels in a row accept fewer than $0.1\%$ of their moves and find no new best tour. Only moves that really change the length (by more than $10^{-7}$) count as accepted here. On a grid many moves have $\Delta=0$ exactly; SA accepts them, but if they counted, the run would never look frozen.

**Why these values.** We chose $\alpha=0.95$ and $300n$ moves per level after a few trial runs on one input with 500 cities, as a point where more time gives only slightly better tours; Section 3.6 checks this choice with other values of both. It is known that SA reaches an optimal state with probability tending to 1 if the temperature falls as slowly as $c/\log(1+k)$ after $k$ moves, with $c$ large enough [5]. That schedule is far too slow in practice. Our geometric schedule is fast but has no such guarantee, so SA is a heuristic here, just like HC.

## Fair Comparison

All methods start from the same tour. The seed of a run fixes a random order of the cities (a Fisher–Yates shuffle), and HC, first-improvement HC, the restart version and SA all start from this order. So when we compare the methods with seeds 1 to 5, they get the same five start tours. We use the `mt19937_64` generator of the C++ standard with our own functions for a random integer in a range and a random real number, because the distribution classes of the standard library give different numbers in different libraries. We measure CPU time instead of wall-clock time, because other programs were running on our test machine.

Table 1 sums up how the four methods use the neighbourhood.

**Table 1.** The four local search methods. A move is *evaluated* when its $\Delta$ is computed.

| Method | Moves evaluated per step | Accepts a longer tour | Stops when |
| --- | --- | --- | --- |
| HC, best improvement | all $n(n-3)/2$, takes the best | never | no move helps |
| HC, first improvement | up to the first helpful one | never | a full pass without change |
| HC with restarts | as first improvement | never, but jumps to a new random tour | the time budget is used |
| SA | one random move | with probability $e^{-\Delta/T}$ | five frozen levels in a row |

## Reference Values for Measuring Quality

To say how good a tour is, we need to compare it with the best tour, which we do not know in general. We use three references.

**A lower bound for every input.** We solve a linear program (LP). Every edge $e$ gets a value $x_e$ between 0 and 1; every city must have exactly two units of $x$ on its edges, and every proper subset $S$ of the cities must have at least two units on the edges that leave $S$. A tour, with $x_e=1$ on its edges and 0 elsewhere, follows all these rules, so the smallest possible $\sum_e d(e)\,x_e$ is never larger than the length of the shortest tour. Dantzig, Fulkerson and Johnson used this LP for the TSP [6]. Held and Karp computed the bound in another way, with spanning trees, and showed that the best bound of their method equals the optimum of this LP [7]; it is often called the Held–Karp bound. We solve the LP with the HiGHS solver in SciPy. We start with the edges to the 10 nearest cities of every city, add a subset rule whenever a minimum cut shows a broken one, and add an edge whenever its reduced cost is negative, until neither happens. For uniform and cluster inputs we report the *gap* $100\cdot(L-LB)/LB$ percent, where $L$ is the tour length and $LB$ the bound.

**The exact optimum for small inputs.** For $n\leq100$ we also found the shortest tour itself with an integer program: the same rules with $x_e\in\{0,1\}$, where we add a subset rule for every separate loop in the solution and solve again, until the solution is one loop. This tells us how far the bound is below the optimum.

**Grid inputs with a known optimum.** If the $n$ cities form a $k\times m$ grid with spacing $s$, both sides are at least 2 and $n$ is even, the shortest tour has length exactly $ns$. A tour has $n$ edges, and every edge joins two different grid points, so it is at least $s$ long; hence every tour is at least $ns$ long. A tour of exactly this length exists. Since $n=km$ is even, one side, say the number of columns $m$, is even. Start at the bottom-left corner and go up the first column; then go down and up the other $m-1$ columns in a snake that stays above the bottom row. Because $m$ is even, the snake ends at the right end of the second row, and we come back along the whole bottom row. Every edge of this tour has length $s$. For grid inputs we measure the gap against $ns$, so it is the real distance to the optimum.

## Correctness

**Every output is a tour.** The start tour is an order of all cities, and the only change we ever make is to reverse some positions, which keeps every city exactly once. The program computes the printed length again from the final tour, so the printed length is always the real length.

**The change formula.** A 2-opt move replaces exactly the edges $(a,b)$ and $(c,e)$ by $(a,c)$ and $(b,e)$, as shown in 2.1, and reversing the other part gives the same loop. So $\Delta(i,j)$ is exactly the change in length. In our tests we also add up all applied changes and compare the sum with the real length at the end.

**HC stops in a local optimum.** Each step shortens the tour by more than $10^{-7}$, so no tour can appear twice, and there are finitely many tours; therefore HC stops. It stops only when no move shortens the tour, so the result is a 2-opt local optimum. In the plane such a tour never crosses itself. If the edges $(a,b)$ and $(c,e)$ crossed at a point $p$, then $d(a,c)\leq d(a,p)+d(p,c)$ and $d(b,e)\leq d(b,p)+d(p,e)$ by the triangle inequality, and the right sides add up to $d(a,b)+d(c,e)$. So the move $(i,j)$ would not make the tour longer, and it makes it strictly shorter unless the four points lie on one line. The number of steps is finite but not small in the worst case: there are inputs in the plane on which 2-opt hill climbing takes an exponential number of steps [8].

**SA stops.** The temperature falls by the factor $\alpha<1$ after every level, so after enough levels almost no move that changes the length is accepted and the stopping rule applies; we also stop after 10,000 levels in any case. The printed tour is the best tour seen during the run.

# Testing Results

## Method

We tested on macOS 26.6 with an Apple M5 CPU, Apple Clang 21.0.0 and Python 3.9.6. We compile with `-std=c++17 -O2 -Wall -Wextra -Wpedantic` without warnings, and also once with AddressSanitizer and UndefinedBehaviorSanitizer to find memory errors.

The checker is a separate Python script. For every output it checks that the tour contains every city once and starts at city 1, and that the printed length equals the length computed again in Python. For the three hill climbing versions it tries all $n(n-3)/2$ moves on the final tour and checks that none of them shortens it, so the tour is really a 2-opt local optimum. It also compares the results with the exact optimum: for $n\leq10$ from a dynamic program over subsets of cities, and $100n$ on grids. No result may be shorter than the optimum.

## Correctness Tests

| Test group (count) | Result | Purpose |
| --- | --- | --- |
| Hand-made cases (108) | PASS | 1, 2 and 3 cities, a crossing square, all cities at one point, cities on a line, repeated cities, a $2\times3$ grid and coordinates at $\pm10^6$; all four methods with three seeds. For $n\leq4$ every method must give the optimum, and SA and the restart version must give it on all these cases. |
| Tiny random cases (800) | PASS | 200 inputs with 4 to 10 cities, some on a $4\times4$ area with many equal distances, against the exact optimum. SA found the optimum in all 200. |
| Generated cases (144) | PASS | All three generator types with $n$ from 4 to 500 and two seeds: valid tours, right lengths, local optima, never below $100n$ on grids. |
| Sum of changes (16) | PASS | With `--trace` the program keeps the length by adding the $O(1)$ changes; at the end this sum must equal the real length. All methods must start from the same tour, and the SA temperature must fall by exactly $\alpha$ per level. |
| Seeds and timing mode (4) | PASS | The same seed gives the same tour, and the timing mode prints the same lengths as the normal mode. |
| Bad inputs (18) | PASS | Empty input, $n=0$, missing or extra numbers, a coordinate above $10^6$, $n>2000$, unknown methods and broken options must give an error. |
| Generator check (23) | PASS | The generator must give the same data on every compiler, so we compare it with a Python version; wrong arguments must be rejected. |
| Bound and optimum (22) | PASS | The LP bound is never above the optimum from the dynamic program, and the integer program finds the same optimum. |

All 1,135 cases pass. With the sanitizers we run a smaller set of 380 cases, with no error. The example of 2.1 is one of the hand-made cases: every method turns the crossing square into the tour of length 40.

## Test Data

All test inputs come from our generator `code/gen.cpp`. It takes $n$, a type and a seed, and prints integer coordinates in $[0,10000]$. The three types are:

1. **uniform**: every coordinate is uniform in $[0,10000]$.
2. **cluster**: we choose 5 random centres, and every city lies near a random centre, at most 500 away in $x$ and in $y$ (each offset is the sum of two uniform numbers, so it is more likely to be small). A good tour must visit each cluster in one piece and use only a few long edges between clusters.
3. **grid**: a $k\times m$ grid with spacing 100, where $k$ is the largest divisor of $n$ with $k^2\leq n$ (for example $20\times25$ for $n=500$). The cities are shuffled, so their input order gives no hint. As shown in 2.5, the best tour has length exactly $100n$.

We use $n=50,100,200,300,400,500$, three inputs (generator seeds 1 to 3) of every type and size, and five runs on every input (seeds 1 to 5, that is, five start tours).

## Run Time and Tour Quality

The timing mode of `code/main.cpp` is our performance test program (`tsp METHOD --runs 5`). It runs the method once to warm up and then five times with seeds 1 to 5, and measures the CPU time of each run. We time only the method, not reading the input or building the distance table. Since one SA run takes up to about 1 s at $n=500$, we use five runs per input instead of ten, and report the median over the 15 runs on the three inputs. The restart version gets the median SA time on the same input as its budget, so its time equals the SA time and is not listed again. The whole experiment took about 6.5 minutes.

Tables 2 to 4 give the results. Figure 1 shows the times on log-log axes, so a straight line of slope $k$ means growth like $n^k$. Figure 2 shows the gaps. In both figures the error bars go from the smallest to the largest of the 15 runs; in Figure 2 the curves are moved a little sideways so that the bars do not cover each other.

**Table 2.** Uniform inputs: mean gap to the lower bound in percent, and median CPU time in ms, over 15 runs. "First" is first-improvement HC; "Restart" is first-improvement HC with restarts, given the SA time.

| $n$ | HC gap | HC ms | First gap | First ms | SA gap | SA ms | Restart gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | 7.88 | 0.116 | 10.43 | 0.020 | 2.11 | 53.2 | 1.72 |
| 100 | 8.32 | 1.06 | 11.87 | 0.080 | 1.63 | 98.3 | 2.18 |
| 200 | 9.86 | 9.24 | 12.42 | 0.314 | 3.08 | 239 | 5.48 |
| 300 | 10.64 | 34.0 | 13.44 | 0.680 | 3.86 | 358 | 7.41 |
| 400 | 10.95 | 79.8 | 13.51 | 1.37 | 4.22 | 572 | 8.39 |
| 500 | 11.13 | 160 | 13.67 | 2.10 | 4.09 | 850 | 8.78 |

**Table 3.** Cluster inputs, with the same columns as Table 2.

| $n$ | HC gap | HC ms | First gap | First ms | SA gap | SA ms | Restart gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | 1.99 | 0.118 | 3.41 | 0.020 | 0.09 | 65.9 | 0.03 |
| 100 | 3.16 | 1.11 | 3.63 | 0.094 | 0.68 | 144 | 0.84 |
| 200 | 4.83 | 9.52 | 5.95 | 0.312 | 1.20 | 306 | 2.51 |
| 300 | 5.95 | 32.6 | 7.15 | 0.776 | 1.56 | 531 | 3.71 |
| 400 | 7.04 | 80.2 | 7.99 | 1.20 | 2.28 | 868 | 4.65 |
| 500 | 6.76 | 166 | 8.68 | 2.09 | 2.44 | 1,180 | 5.59 |

**Table 4.** Grid inputs, with the same columns as Table 2. Here the bound is the optimum $100n$, so the gap is the real distance to the best tour.

| $n$ | HC gap | HC ms | First gap | First ms | SA gap | SA ms | Restart gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 50 | 5.46 | 0.091 | 5.52 | 0.018 | 0.11 | 38.4 | 0.00 |
| 100 | 6.63 | 0.850 | 5.85 | 0.060 | 1.16 | 86.2 | 1.44 |
| 200 | 6.34 | 7.48 | 6.49 | 0.266 | 1.38 | 206 | 3.15 |
| 300 | 6.43 | 26.7 | 6.97 | 0.570 | 1.53 | 342 | 4.00 |
| 400 | 6.83 | 70.6 | 7.15 | 1.03 | 1.62 | 546 | 4.41 |
| 500 | 6.78 | 132 | 7.25 | 1.55 | 1.71 | 774 | 4.90 |

![Median CPU time against n (log-log), one panel per input type](../figures/time.pdf)

![Mean gap to the lower bound against n, one panel per input type](../figures/gap.pdf)

For $n=50$ and 100 we also know the exact optimum of the uniform and cluster inputs, and Table 5 compares the methods with it.

**Table 5.** Small inputs: how far the bound lies below the optimum, and the mean gap to the optimum, in percent over 15 runs. The number in brackets is how many of the 15 runs found an optimal tour.

| Type | $n$ | Bound below OPT | HC | First | SA | Restart |
| --- | --- | --- | --- | --- | --- | --- |
| uniform | 50 | 1.60 | 6.15 (0) | 8.66 (0) | 0.47 (4) | 0.09 (10) |
| uniform | 100 | 0.76 | 7.50 (0) | 11.03 (0) | 0.85 (4) | 1.40 (0) |
| cluster | 50 | 0.03 | 1.96 (1) | 3.38 (0) | 0.07 (10) | 0.00 (14) |
| cluster | 100 | 0.41 | 2.73 (0) | 3.20 (0) | 0.26 (2) | 0.42 (0) |

On the 50-city grids, best-improvement HC found the optimum in 1 of the 15 runs, SA in 14 and the restart version in all 15. For $n\geq200$ no method found the optimum of a grid.

## Convergence on One Input

To see how the tour gets shorter over time, we ran every method once with tracing on the first uniform input with 500 cities, from the start tour of seed 1. Figure 3 (left) shows the gap of the best tour found so far against the CPU time; for SA, the dotted line also shows the current tour. The restart version gets the time of this SA run. Figure 3 (right) shows, for every SA level, the temperature and the share of tried moves that were accepted and changed the length.

![Convergence on one uniform input with n = 500 (left), and the SA temperature and accepted moves per level (right)](../figures/convergence.pdf)

The start tour is 1,455% longer than the bound. Best-improvement HC makes 615 steps in 168 ms and ends at 10.09%; first-improvement HC ends at 11.33% after 4.7 ms (tracing makes both a little slower than in Table 2). The restart version climbs 377 times in 850 ms. Its local optima lie between 8.84% and 16.02% (mean 12.59%), and the best of them, 8.84%, is its result. SA runs 115 levels. Its best tour is still 23% too long after 634 ms, reaches the 10% of HC at about 655 ms, and ends at 2.34% after 850 ms. In the first level SA accepts 64% of the tried moves, and in the last levels about 0.01%.

## Effect of the Cooling Schedule

Two settings decide how long SA runs: the cooling factor $\alpha$ and the number of moves per level. We changed one at a time on the three uniform inputs with 200 cities, with three runs on each (after one warmup run), and plotted the mean gap against the median time in Figure 4, together with the two HC versions.

![Mean gap against median CPU time for SA with different cooling factors and level lengths, uniform inputs with n = 200](../figures/cooling.pdf)

With $\alpha=0.95$, raising the level length from $10n$ to $1000n$ moves lowers the gap from 8.26% to 2.35%, while the time grows from 10.3 ms to 764 ms. With $300n$ moves per level, raising $\alpha$ from 0.8 to 0.99 lowers the gap from 4.45% to 2.40%, at 70 ms and 1,070 ms. Both curves lie almost on one line, so what matters is mainly the total number of tried moves, not how they are split into levels. Our default ($\alpha=0.95$, $300n$) gives 2.88% in about 0.22 s; three to five times more time gains only another 0.5 percentage points.

## Final Tours

Figure 5 draws the final tours of best-improvement HC and SA from Figure 3. The HC tour is a 2-opt local optimum, so by 2.6 it does not cross itself. The SA tour is almost one as well: only two 2-opt moves would still shorten it, by less than 4 units together (0.002%). The difference is elsewhere: the HC tour has more long edges that jump across the square, and it comes back to some regions several times; the SA tour moves through the square in a more orderly way.

![Final tours of HC (best improvement) and SA on the uniform input with n = 500 from Figure 3](../figures/tours.pdf)

# Analysis and Comments

## Time and Space Complexity

**Best-improvement HC.** One step evaluates all $n(n-3)/2$ moves in $O(1)$ each and reverses one part in $O(n)$, so a step costs $O(n^2)$. With $S$ steps the run takes $O(Sn^2)$ time. $S$ has no polynomial bound in the worst case [8], but in our tests it is close to $n$: from about $0.9n$ at $n=50$ to $1.2n$ at $n=500$ (601 steps on average for uniform inputs with 500 cities). So in practice the time grows a little faster than $n^3$. Table 2 agrees: from $n=200$ to 500 (2.5 times more cities) the time grows 17 times, while $2.5^3\approx15.6$. One evaluated move costs only about 2 ns, because the inner loop is just four table lookups.

**First-improvement HC.** It needs more steps (about $4.4n$ at $n=500$), but finds each of them after a short scan. In total it makes only 4 to 7 full passes over the neighbourhood, so its time grows about like $n^2$: 6.7 times from $n=200$ to 500, close to $2.5^2=6.25$. At $n=500$ it is 76 times faster than best improvement.

**SA.** With $K$ levels of $300n$ moves, SA evaluates $300nK$ moves in $O(1)$ each and applies $A$ of them in $O(n)$ each, so the time is $O(nK+An)$. $K$ depends on how far the temperature must fall before the run freezes; it was between 67 and 146 in our runs and grew only slowly with $n$. About 12% of all tried moves are accepted, most of them at the hot start, so $A$ also grows roughly like $nK$, and the reversals make the time grow faster than linearly. In Table 2 SA becomes 3.6 times slower from $n=200$ to 500, which is about $n^{1.4}$. One evaluated move costs about 50 ns, much more than in HC, because SA draws random numbers, computes $e^{-\Delta/T}$, and reverses parts of the tour for many accepted moves.

**Space.** All methods keep the $n\times n$ distance table, which takes $O(n^2)$ space (2 MB for $n=500$), and one or two tours of $O(n)$. Without the table we would need only $O(n)$ space, but every $\Delta$ would then compute four square roots.

## Neighbourhood Exploration

The two methods look at the same neighbourhood in very different ways. Best-improvement HC checks every one of the 124,250 neighbours at $n=500$ before it moves once, and it always takes the steepest way down. It uses 75 million evaluations for about 600 steps, so almost all of its work goes into choosing a move. SA does the opposite: it evaluates one random neighbour and decides at once. At $n=500$ it evaluates 16.5 million moves and applies 1.9 million of them that change the length, so it moves about 3,000 times more often than HC, but each move is chosen with almost no information.

This has two effects. First, HC is deterministic once the start tour is fixed: it can only reach the local optimum that lies "below" its start tour, following the steepest path. SA follows a random path, so it can end far away from the start. Second, a random move is a poor choice when most moves are bad. Near the end of an SA run more than 99.9% of the tried moves are rejected (Figure 3, right), and SA spends many evaluations to find the few moves that still help. So one evaluation is cheap for HC, but SA needs many more of them to finish.

First improvement lies in between. Its scan stops at the first helpful move, so a step is cheap, but it takes a step that may be much smaller than the best one. In our tests it ends 1 to 3 percentage points worse than best improvement on uniform and cluster inputs (Tables 2 and 3), so taking the largest step at each point leads to somewhat better local optima here. On grids the two are almost equal, because many moves there have the same change and the "best" move is not much better than the first one.

## Escaping Local Optima

A 2-opt local optimum is a trap for HC: every neighbour is at least as long, so HC stops, even when the tour is 11% too long, as on uniform inputs with 500 cities. The only way out for HC is to start again. Restarts work well when there are few different local optima: for 50 cities the restart version makes about 2,900 climbs in 53 ms and finds an optimal tour of the uniform inputs in 10 of 15 runs (Table 5), more often than SA. But the number of local optima grows very fast with $n$, and almost all of them are far from the best tour. On the input of Figure 3 the 377 local optima found by restarts all lie between 8.8% and 16.0%, and none comes near the 2.34% of SA. So the best of a few hundred random local optima gets worse as $n$ grows: on uniform inputs the restart gap grows from 1.72% at $n=50$ to 8.78% at $n=500$, while the SA gap only grows from 2.11% to 4.09%.

SA escapes in another way: it accepts a longer tour with probability $e^{-\Delta/T}$. At a high temperature it can climb over almost any barrier; later only small uphill moves are accepted. So SA can leave a local optimum through a short uphill path and fall into a better one nearby, without throwing away the good parts of its tour as a restart does. Figure 3 shows this even late in the run: at level 94 the current tour is 3.20% above the bound while the best tour so far is at 2.89%, so SA has just accepted some uphill moves; four levels later it has found a tour at 2.64%, and it ends at 2.34%. Over all 270 runs of Tables 2 to 4, SA ends with a shorter tour than HC from the same start tour in 267 runs. In two of the other three, both found an optimal tour (50 cities); in the last one (cluster, $n=100$) HC was better by 0.13 percentage points.

The layout of the cities also matters. On cluster inputs all methods do better, because most edges are short edges inside a cluster, and the hard part, the order of the five clusters, has very few choices. On grids every edge is at least 100 long, and a local optimum usually keeps a few diagonal or longer edges; HC stays at 5% to 7% above the optimum for all sizes, while SA keeps the gap below 1.8%.

## Convergence Speed

HC converges much faster. At $n=500$ best-improvement HC stops after 160 ms and first improvement after 2 ms, while SA needs 850 ms on uniform inputs. For small inputs the difference is even larger: at $n=50$ SA is about 450 times slower than HC (53 ms against 0.12 ms), because SA always goes through all its temperature levels, even when its tour is already optimal. The ratio shrinks as $n$ grows, because the HC time grows like $n^3$ and the SA time only like about $n^{1.4}$; at $n=500$ SA is about 5 times slower.

Figure 3 also shows *how* the two converge. HC improves from its first step and the gap falls steadily until it stops. SA improves slowly for a long time: at a high temperature it accepts so many uphill moves that the current tour stays far from good, and after 75% of the run its best tour is still more than 20% too long, worse than every HC result. Only when the temperature has fallen to about 100, less than a third of a typical edge in a good tour (about 340 here), does SA behave almost like a descent, and in the last quarter of the run it goes from 20% down to 2.34%. In other words, SA spends its early time exploring and its late time improving, while HC only improves. Stopping SA early would give a worse tour than HC, so SA needs its whole schedule.

The cooling schedule sets the speed of SA (Figure 4). A shorter schedule gives a faster but worse SA. With only $10n$ moves per level it takes 10 ms at $n=200$, about as long as best-improvement HC (9.24 ms), and is still better than HC (8.26% against 9.86%). Each further increase of time lowers the gap by less. So there is no single best method: if we need a tour within a few milliseconds, first-improvement HC is the right choice; with ten to a hundred times more time, SA gives clearly shorter tours than HC with restarts in the same time.

## Limitations and Improvements

1. SA spends most of its moves on random pairs of cities that are far apart, and most of these moves are rejected. Trying only moves between nearby cities (for example among the 10 nearest neighbours of a city), and starting at a lower temperature, would make SA much faster for the same quality.
2. Both methods use only the 2-opt move. Richer moves, such as moving one city or a short segment to another place (Or-opt), or 3-opt, would give HC better local optima and give SA more ways to improve.
3. Our times are CPU times on a machine where other programs were running, and we made only five SA runs per input. The absolute times may vary between repeats, although the tour lengths for a given seed do not.

# Conclusion

We implemented Hill Climbing and Simulated Annealing with 2-opt moves and an $O(1)$ evaluation of each move, and compared them from the same random start tours on uniform, clustered and grid inputs with 50 to 500 cities. HC checks the whole neighbourhood and always moves down, so it converges quickly (0.16 s at $n=500$ with best improvement, 2 ms with first improvement) but stops at the first local optimum, 7% to 11% above the lower bound for 500 cities. SA tries one random move at a time and also accepts longer tours with probability $e^{-\Delta/T}$, so it can leave local optima, and ends within 1.7% to 4.1% of the bound at $n=500$, at the cost of about 5 times more time. Restarting HC for the same time helps for 50 cities but much less for larger inputs, because random local optima are almost all far from the best tour. In short, HC is fast but short-sighted, and SA is slower but finds clearly shorter tours.

# References

[1] C. H. Papadimitriou, "The Euclidean travelling salesman problem is NP-complete," *Theoretical Computer Science*, vol. 4, no. 3, pp. 237–244, 1977, doi: [10.1016/0304-3975(77)90012-3](https://doi.org/10.1016/0304-3975(77)90012-3).

[2] G. A. Croes, "A method for solving traveling-salesman problems," *Operations Research*, vol. 6, no. 6, pp. 791–812, 1958, doi: [10.1287/opre.6.6.791](https://doi.org/10.1287/opre.6.6.791).

[3] N. Metropolis, A. W. Rosenbluth, M. N. Rosenbluth, A. H. Teller, and E. Teller, "Equation of state calculations by fast computing machines," *The Journal of Chemical Physics*, vol. 21, no. 6, pp. 1087–1092, 1953, doi: [10.1063/1.1699114](https://doi.org/10.1063/1.1699114).

[4] S. Kirkpatrick, C. D. Gelatt, and M. P. Vecchi, "Optimization by simulated annealing," *Science*, vol. 220, no. 4598, pp. 671–680, 1983, doi: [10.1126/science.220.4598.671](https://doi.org/10.1126/science.220.4598.671).

[5] B. Hajek, "Cooling schedules for optimal annealing," *Mathematics of Operations Research*, vol. 13, no. 2, pp. 311–329, 1988, doi: [10.1287/moor.13.2.311](https://doi.org/10.1287/moor.13.2.311).

[6] G. Dantzig, R. Fulkerson, and S. Johnson, "Solution of a large-scale traveling-salesman problem," *Journal of the Operations Research Society of America*, vol. 2, no. 4, pp. 393–410, 1954, doi: [10.1287/opre.2.4.393](https://doi.org/10.1287/opre.2.4.393).

[7] M. Held and R. M. Karp, "The traveling-salesman problem and minimum spanning trees," *Operations Research*, vol. 18, no. 6, pp. 1138–1162, 1970, doi: [10.1287/opre.18.6.1138](https://doi.org/10.1287/opre.18.6.1138).

[8] M. Englert, H. Röglin, and B. Vöcking, "Worst case and probabilistic analysis of the 2-Opt algorithm for the TSP," *Algorithmica*, vol. 68, no. 1, pp. 190–264, 2014, doi: [10.1007/s00453-013-9801-4](https://doi.org/10.1007/s00453-013-9801-4).

# Author List

YiFeng Zheng: code, tests, experiments and report.

YuJie Sun: independent reproduction and approval.

# Declaration

We hereby declare that all work in this project, titled “Local Search for the Traveling Salesman Problem,” is our independent effort as a group.

# Signatures

YiFeng Zheng

YuJie Sun

# Source Code Appendix

The source code is in the `code/` folder of the submission. `code/main.cpp` has both algorithms: `hill_climb_best` (our main HC), `hill_climb_first` and `hill_climb_restart` with the shared `first_improvement`, and `anneal` (SA) with `start_temperature`. A move is evaluated by `move_delta` and applied by `reverse_segment` or `reverse_shorter`; `main` reads the input and runs the chosen method. The timing mode (`tsp METHOD --runs R`, function `time_runs`) is our performance test program: it produced all the times in Chapter 3. `code/gen.cpp` is the test data generator. The lower bound and the exact optimum of Section 2.5 come from a helper script in our working directory, not from the submitted code. The `README.md` shows how to compile and run the programs.
