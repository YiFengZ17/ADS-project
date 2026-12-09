# Skip Lists

Author: YuJie Sun
Reviewer: YiFeng Zheng

Group number: 17

Date: 2026-12-09

## Abstract

A skip list is a sorted linked list with extra levels on top of it, so that a search can jump over many keys at once. Which keys reach the higher levels is decided by flipping coins. We implemented search, insertion and deletion in C++ and proved that the expected number of key comparisons in a search is at most $L(N)/p+1/(1-p)+1$, where $L(N)=\log_{1/p}N$ and $p$ is the chance that a node goes up one more level. This is $O(\log N)$, and insertion and deletion only add an expected constant number of pointer changes. We also derived an exact formula for the expected number of comparisons. We tested lists with $N$ from $10^3$ to $2\times10^6$ keys. With $p=1/2$ the measured average over 200 random lists is 20.13 comparisons per search at $N=10^3$, and over 30 lists it is 39.62 at $N=10^6$; the exact formula gives 20.16 and 40.09. The count grows by about 2 each time $N$ doubles, as the proof says, and it is the same whether the keys are inserted in random or in sorted order. The time per search grows from 26 ns to 975 ns over the same range. It grows faster than the comparison count because large lists do not fit in the CPU cache.

# Introduction

Many programs keep a changing set of keys and need three operations again and again: search for a key, insert a key and delete a key. A sorted array can search with binary search in $O(\log N)$ time, but an insertion or a deletion has to move up to $N$ elements. A sorted linked list can insert or delete by changing two pointers, but it must walk from the front to find the place, which takes $O(N)$ steps. Balanced search trees, such as red-black trees, do all three operations in $O(\log N)$ time [2, ch. 13], but they keep their balance with rotations, which have many cases and are easy to get wrong.

A skip list, introduced by Pugh [1], keeps the sorted linked list and adds more levels on top of it. Every key is on level 1, which is the ordinary sorted list. Some keys are also on level 2, a shorter sorted list that skips the keys in between, some of those are also on level 3, and so on. A search starts on the highest and shortest level, moves right as long as it does not pass the key, then goes down one level and goes on. If exactly every second key went up one level, a search would work like binary search, but one insertion would destroy such a perfect pattern. Pugh's idea is to let a coin decide: a new key goes up one more level with probability $p$, and stops with probability $1-p$. We use $p=1/2$ and also try $p=1/4$. So a sorted linked list is just a skip list with one level, and the higher levels work like express lanes over it.

In this project we implement search, insertion and deletion, prove that each of them takes $O(\log N)$ expected time, and measure lists with $N$ from $10^3$ to $2\times10^6$ keys. Our program reads one command per line: `I k` inserts the key $k$, `D k` deletes it, `S k` searches for it, and `P` prints the keys on every level. Keys are 64-bit integers and each key is stored at most once, so the program answers `inserted` or `exists`, `deleted` or `missing`, and `found` or `missing`.

The hard part is that the bound holds only on average over the coin flips. If the coins are very unlucky, every key stays on level 1 and a search walks along the whole list, which takes $N$ steps. With $10^6$ keys a sorted linked list needs about $5\times10^5$ comparisons for an average search, while a skip list with $p=1/2$ needs about 40. We have to show why bad luck is rare enough that the average stays logarithmic, and check this with measured numbers.

# Algorithm Specification

## Structure

Each key is stored in one node. A node has a key and a *level* $\ell\geq1$. It is linked into the lists of levels $1,\dots,\ell$, so it has $\ell$ forward pointers. The pointer on level $i$ points to the next node to the right that is also on level $i$, or to NIL at the end of that level. A *header* node with no key stands to the left of all nodes and has a pointer on every level. We also keep the top level $M$, the highest level that holds a node ($M=1$ when the list is empty).

Figure 1 shows a skip list with ten keys built by our program. Key 6 has level 4, keys 12 and 19 have level 3, keys 7 and 9 have level 2, and the other keys have level 1. Level 1 is the full sorted list, and each higher level is a sorted part of the level below it.

![A skip list with ten keys printed by our program. The orange boxes and arrows show the search for key 17. The header has more pointers, but only the levels in use are drawn.](../figures/example.pdf)

The level of a node is chosen when the node is inserted and never changes. Like Pugh [1], we put a cap MaxLevel on the levels. We use $\log_{1/p}2^{32}$, which is 32 for $p=1/2$ and 16 for $p=1/4$, enough for $2^{32}$ keys.

## Search

**Idea.** On a high level the nodes are far apart, so one step to the right skips many keys. When the next step would go past the key, we go down to a level where the nodes are closer together. To search for a key $x$:

1. **Start.** Begin at the header on the top level $M$.
2. **Move right.** On level $i$, look at the next node. If it exists and its key is smaller than $x$, move to it and look again.
3. **Go down.** Otherwise the next key is at least $x$, or there is none. Then $x$ is not further right on this level. Remember the current node as `update[i]` and go down to level $i-1$, staying at the same node.
4. **Finish.** After level 1 the current node is the last node with a key smaller than $x$. The key $x$ is in the list exactly when the next node on level 1 holds $x$.

In Figure 1 a search for 17 starts at the header on level 4. It moves to 6, sees NIL and goes down. On level 3 it moves to 12, sees 19 and goes down. On level 2 it sees 19 again and goes down, and on level 1 it sees 17 and stops. The next node holds 17, so the key is found.

We count one *comparison* every time step 2 or 3 looks at the next node, also when the next node is NIL. The search for 17 makes six of them (6, NIL, 12, 19, 19, 17). Pugh gives NIL a key larger than every key [1], so this is the same count as in his paper. It is our measure of the work of a search that does not depend on the machine.

## Insertion

**Idea.** A new node must be linked in at the right place on each of its levels. The search already finds these places: on level $i$ the new node goes right after `update[i]`. To insert $x$:

1. **Search.** Run the search for $x$ and keep `update[1..M]`. If $x$ is already there, stop and answer `exists`.
2. **Draw a level.** Flip coins to get the level $\ell$ of the new node (see 2.5).
3. **Raise the top.** If $\ell>M$, the new node is the first node on levels $M+1$ to $\ell$, so `update[i]` is the header for these levels, and $M$ becomes $\ell$.
4. **Link.** For $i=1,\dots,\ell$, the new node's pointer on level $i$ takes the value of `update[i]`'s pointer, and then `update[i]` points to the new node.

For example, suppose we insert 15 into Figure 1 and it gets level 2. The search for 15 stops at 12 on levels 1, 2 and 3 and at 6 on level 4. Only levels 1 and 2 change: 15 goes between 12 and 17 on level 1 and between 12 and 19 on level 2.

## Deletion

To delete $x$:

1. **Search.** Run the search for $x$. If the next node on level 1 does not hold $x$, answer `missing`.
2. **Unlink.** Let $y$ be that node. On each of its levels $i=1,\dots,\ell$, the node `update[i]` points to $y$, so we let it point to the node after $y$ instead. Then we free $y$.
3. **Lower the top.** While $M>1$ and the header points to NIL on level $M$, decrease $M$.

Step 3 keeps $M$ equal to the highest level in use, so later searches do not start on empty levels.

## Random Levels

A new node starts at level 1 and flips a coin. With probability $p$ it goes up one level and flips again; otherwise it stops. It also stops at MaxLevel. So below the cap the level is $k$ with probability $p^{k-1}(1-p)$, and a node reaches level $k$ or higher with probability $p^{k-1}$.

The coin uses the raw 64-bit output of the C++ engine `std::mt19937_64`. For $p=1/2$ one coin is one random bit (heads if the lowest bit is 0), and for $p=1/4$ it is two bits (heads if both are 0). The output of this engine is fixed by the C++ standard, so the same seed gives the same levels with every compiler. Our checker uses this to rebuild exactly the same list in Python. The seed is a command line argument.

The coins never look at the keys. Therefore the levels have the same distribution whether the keys arrive in random order or in sorted order. This is an important difference from a plain binary search tree: when the keys arrive in sorted order, it becomes a chain of $N$ nodes, and its operations then take $\Theta(N)$ time [2, ch. 12].

## Correctness

The structure keeps two rules: (a) the keys on every level are strictly increasing from left to right, and (b) a node of level $\ell$ is linked on levels $1,\dots,\ell$ and on no other level. In particular, level 1 holds every key, and every node on level $i+1$ is also on level $i$.

**Search.** We show that after the search finishes level $i$, the current node $u_i$ is the last node on level $i$ whose key is smaller than $x$ (or the header if there is none). On the top level this is clear, since the search starts at the header and moves right through the sorted level until the next key is at least $x$. Now assume it holds for level $i+1$. By rule (b) the node $u_{i+1}$ is also on level $i$, and its key is smaller than $x$, so the last node on level $i$ with a key smaller than $x$ is $u_{i+1}$ itself or lies to its right. Since level $i$ is sorted, moving right from $u_{i+1}$ until the next key is at least $x$ reaches exactly this node. So after level 1, $u_1$ is the last node of the whole list with a key smaller than $x$, and $x$ is in the list exactly when the node after $u_1$ holds $x$.

**Insertion and deletion.** By the same argument `update[i]` is the last node on level $i$ with a key smaller than $x$, so the node after it is the first one with a key of at least $x$. Putting the new node between the two keeps level $i$ sorted, and we do this on exactly the levels $1,\dots,\ell$, so both rules still hold. A deletion removes $y$ from exactly the levels it is on and does not move any other node, so again both rules hold. The levels of the other nodes never change, and step 3 of deletion keeps $M$ correct. Our checker also tests both rules after random operations (Section 3.1).

# Testing Results

## Method

We tested on macOS 26.6 with an Apple M5 CPU, Apple clang 21.0.0 and Python 3.9.6. All programs are compiled with `-std=c++17 -O2 -Wall -Wextra -Wpedantic` without warnings. We also compile the command program and the performance test program with AddressSanitizer and UndefinedBehaviorSanitizer to find memory errors. LeakSanitizer does not work on macOS, so we use the system tool `leaks` to check that every node is freed.

The checker is a separate Python script. It rebuilds the skip list in Python with the same random numbers, so for every command the answer and every printed level must be exactly the same as in Python, and the answers must also agree with a Python set. For every printed list it checks rules (a) and (b) of Section 2.6, that level 1 has all keys and that the top level is not empty. It also checks that the performance test program counts exactly as many comparisons as the Python list does.

## Correctness Tests

| Test group (count) | Result | Purpose |
| --- | --- | --- |
| Hand-made cases (18) | PASS | Nine command lists with answers worked out by hand, each for $p=1/2$ and $1/4$: empty list, a key inserted twice, a missing key deleted, all keys deleted, a deleted key inserted again, the extreme 64-bit keys. |
| Random command lists (1,000) | PASS | Up to 300 random commands with many repeated keys, random $p$ and seed; every answer and every printed level must match the Python list. |
| Level statistics (4) | PASS | $2\times10^5$ keys, each $p$, two seeds: pointers per node within 0.02 of $1/(1-p)$; share of nodes going up a level within 0.05 of $p$. |
| Generated files (84) | PASS | All three data types, $N$ from 1 to $2\times10^4$, both values of $p$, compared with the Python list. |
| Performance test program (48) | PASS | All four structures, $N$ up to 3000: right phases and successful operations, and the same comparison counts as the Python list. |
| Bad inputs (27) | PASS | Unknown commands, missing or extra numbers, keys beyond 64 bits, bad arguments, files without a build phase: all must give an error and no output. |
| Generator check (18) | PASS | The generator must give the same file with every compiler; we compare it with a Python version. |
| Large inputs (4) | PASS | $2\times10^5$ keys of every data type and $10^6$ random keys, compared with a Python set. |
| No leaks (4) | PASS | The macOS tool `leaks` finds no lost memory in either program. |

All 1,207 cases pass. With the sanitizers we run a smaller set of 301 cases and there is no error.

## Test Data

All large inputs come from our generator `code/gen.cpp`. It takes $N$, a type and a seed, and writes an operation file in which a line `# name` starts each phase. The first phase, `build`, inserts $N$ keys; the performance test program runs it once without timing. The keys are the even numbers $2,4,\dots,2N$, so the odd numbers between them are absent keys spread evenly among the present ones. The three types are:

1. **random**: the build inserts the keys in random order. Then `search-hit` searches for $S=\min(N,50000)$ random present keys and `search-miss` for $S$ random odd keys. `insert` adds $U=\min(N/10,50000)$ random odd keys, and `delete` removes them again, so the list ends with the same keys as after the build.
2. **sorted**: the build inserts the keys in increasing order. The searches are the same as above, but `insert` adds $U$ keys larger than all others in increasing order, and `delete` removes them in the same order.
3. **mixed**: the build inserts a random half of the keys $1,\dots,2N$. Then the phase `mixed` does $S$ operations, each an insertion, a deletion or a search with equal chance, on a random key from 1 to $2N$. The size stays close to $N$.

So every timed operation works on a list with between $N$ and $1.1N$ keys (in the mixed phase, close to $N$).

## Run Time

Our performance test program is `code/bench.cpp` (`bench STRUCTURE RUNS SEED < file`). It reads the whole file first and runs the build. Then it runs all other phases once to warm up and 10 more times on the same list, and reports for each phase the median time divided by the number of operations. The phases leave the same keys in the list, so each run starts from the same set. A run shorter than 2 ms is repeated, and we divide by the number of repeats. Program start-up, reading the input and the build are not timed. We use three seeds for every size and report the median of the three medians. The laptop was running other programs at the same time, so absolute times can differ by some tens of percent between sessions; the comparison counts do not change.

Besides our skip list with $p=1/2$ and $p=1/4$, the program can run two other structures with the same operations: `std::set`, which the C++ library implements as a red-black tree, and a sorted linked list. The linked list needs about $N/2$ comparisons per operation, so we only run it up to $N=10^4$.

**Table 1.** Median time per operation in ns, median of three seeds. "sorted" marks the sorted data type: the search runs on a list built in sorted order, and the updates add or remove keys larger than all others.

| Structure | Operation | $N=10^3$ | $N=10^4$ | $N=10^5$ | $N=10^6$ | $N=2\cdot10^6$ |
| --- | --- | --- | --- | --- | --- | --- |
| skip list, $p=1/2$ | search-hit | 26.2 | 126 | 280 | 975 | 1,220 |
| skip list, $p=1/2$ | search-miss | 25.6 | 127 | 276 | 949 | 1,200 |
| skip list, $p=1/2$ | insert | 121 | 215 | 374 | 1,170 | 1,500 |
| skip list, $p=1/2$ | delete | 90.0 | 177 | 352 | 1,220 | 1,520 |
| skip list, $p=1/2$ | mixed | 45.6 | 146 | 291 | 974 | 1,230 |
| skip list, $p=1/2$ | sorted search-hit | 24.8 | 120 | 256 | 686 | 788 |
| skip list, $p=1/2$ | sorted insert | 114 | 130 | 132 | 128 | 139 |
| skip list, $p=1/2$ | sorted delete | 59.4 | 58.0 | 60.9 | 64.5 | 66.9 |
| skip list, $p=1/4$ | search-hit | 21.4 | 131 | 306 | 1,640 | 2,150 |
| skip list, $p=1/4$ | insert | 97.3 | 180 | 340 | 1,770 | 2,260 |
| skip list, $p=1/4$ | delete | 85.2 | 163 | 334 | 1,760 | 2,340 |
| `std::set` | search-hit | 12.9 | 89.1 | 215 | 993 | 1,140 |
| `std::set` | insert | 30.3 | 81.9 | 238 | 1,120 | 1,360 |
| `std::set` | delete | 46.0 | 116 | 238 | 918 | 1,050 |
| `std::set` | mixed | 16.0 | 63.4 | 247 | 821 | 1,070 |
| `std::set` | sorted insert | 42.5 | 50.0 | 46.6 | 55.2 | 67.0 |
| linked list | search-hit | 841 | 15,000 | – | – | – |
| linked list | insert | 874 | 17,300 | – | – | – |

Figure 2 shows the times for all 11 sizes from $10^3$ to $2\times10^6$. The $x$ axis is logarithmic, so a time that grows like $\log N$ would be a straight line. The error bars show the fastest and the slowest of the three seeds.

![Median time per operation against N (log scale), one panel per operation](../figures/time.pdf)

Figure 3 puts the linked list next to the other structures on log-log axes, and divides the search time by the number of comparisons.

![Left: search time on log-log axes. Right: search time divided by the number of comparisons](../figures/list.pdf)

## Comparisons and Space

The number of comparisons does not depend on the machine, so we can compare it directly with the theory in Section 4.1. One list is one random sample, and its average over 50,000 searches still depends a lot on the levels of the few nodes near the top. So we also built the list from the same keys with 200 different seeds for $N\le10^5$ and 30 seeds for $N=10^6$, only counting and not timing.

Figure 4 shows the comparisons for all sizes against $\log_2N$. The filled markers are the three lists of each size, with the smallest and largest as error bars, the open circles are the means over many lists, and the lines are formula (2) and the bound from Section 4.1. The right panel shows the forward pointers per node right after the build.

![Left: comparisons per search against log2 N with the theory. Right: forward pointers per node](../figures/steps.pdf)

**Table 2.** Comparisons per search for present keys. "3 seeds" is the mean over the lists of Table 1; "many seeds" is the mean over 200 lists ($N\leq10^5$) or 30 lists ($N=10^6$). "Exact" is formula (2) and "bound" is $L(N)/p+1/(1-p)+1$, both from Section 4.1.

| Structure | Value | $N=10^3$ | $N=10^4$ | $N=10^5$ | $N=10^6$ | $N=2\cdot10^6$ |
| --- | --- | --- | --- | --- | --- | --- |
| $p=1/2$ | 3 seeds | 18.86 | 25.00 | 31.94 | 40.47 | 43.52 |
| $p=1/2$ | many seeds | 20.13 | 26.62 | 33.34 | 39.62 | – |
| $p=1/2$ | exact | 20.16 | 26.80 | 33.44 | 40.09 | 42.09 |
| $p=1/2$ | bound | 22.93 | 29.58 | 36.22 | 42.86 | 44.86 |
| $p=1/4$ | 3 seeds | 19.23 | 25.04 | 31.74 | 38.86 | 42.06 |
| $p=1/4$ | many seeds | 18.45 | 25.13 | 31.52 | 38.34 | – |
| $p=1/4$ | exact | 18.44 | 25.08 | 31.72 | 38.37 | 40.36 |
| $p=1/4$ | bound | 22.26 | 28.91 | 35.55 | 42.20 | 44.20 |
| linked list | measured | 500.5 | 5000.5 | – | – | – |

Over all sizes and seeds the pointers per node were between 1.981 and 2.039 for $p=1/2$ and between 1.316 and 1.360 for $p=1/4$, against $1/(1-p)=2$ and $4/3$. The largest differences are at $N=10^3$; from $N=10^6$ on they are below 0.2%. The top level $M$ was 22 to 25 for $p=1/2$ at $N=2\times10^6$, where $\log_2N=20.9$.

# Analysis and Comments

## Expected Cost of a Search

Fix any set of $N$ keys and any key $x$ to search for, and let $r$ be the number of keys smaller than $x$. The only random things are the levels of the $N$ nodes. They are independent, and a node has level $k$ or more with probability $p^{k-1}$. This stays true after any sequence of insertions and deletions: a node gets its level from its own coins when it is inserted, and deleting other nodes does not change it. The order of the keys plays no role. Let $L(N)=\log_{1/p}N$. In this section we ignore MaxLevel: a node reaches the cap with probability at most $2^{-30}$, so for $N\leq2\times10^6$ a list has on average less than 0.002 capped nodes. Our exact formula in Table 2 includes the cap.

**Counting the comparisons.** On every level from $M$ down to 1, the search makes one comparison for each step to the right and one more that sends it down. If $R_k$ is the number of steps to the right on level $k$, the number of comparisons is

$$C = M + \sum_{k\geq1} R_k. \qquad (1)$$

**Step 1: the top level.** The list reaches level $k$ if at least one of the $N$ nodes does. Each node does so with probability $p^{k-1}$, so by the union bound (the chance that at least one of several events happens is at most the sum of their chances) $\Pr[M\geq k]\leq\min(1,\,Np^{k-1})$. Then

$$E[M] = \sum_{k\geq1}\Pr[M\geq k] \leq \sum_{k\geq1}\min(1,\,Np^{k-1}) \leq L(N)+\frac{1}{1-p}.$$

To see the last step, write $L(N)=m+g$ with an integer $m$ and $0\leq g<1$. For $k\leq m+1$ the term is 1, which gives $m+1$. For $k\geq m+2$ we have $Np^{k-1}=p^{k-1-L(N)}$, and these terms add up to $p^{1-g}/(1-p)$. The curve $p^t$ is convex, so $p^t\leq1-t(1-p)$ for $0\leq t\leq1$, and with $t=1-g$ the total is at most $m+g+1/(1-p)$. The same union bound also shows that a top level far above $L(N)$ is rare: $\Pr[M\geq L(N)+1+t]\leq p^t$.

**Step 2: steps to the right on one level.** Pugh looks at the search path backwards, from $x$ back to the header [1]. Going backwards, at each node the path goes up if this node also has the next level (probability $p$), and otherwise goes left (probability $1-p$). So on each level the path goes left about $(1-p)/p$ times before it goes up. We make this exact. Number the nodes with keys smaller than $x$ as $1,2,\dots,r$, from the nearest to $x$ to the farthest. By the proof in Section 2.6, on level $k$ the search walks right from the last node of level $k+1$ before $x$. So it steps onto node $j$ on level $k$ exactly when node $j$ has level exactly $k$ and none of the nodes $1,\dots,j-1$ has level $k+1$ or more. The levels are independent, so

$$E[R_k] = \sum_{j=1}^{r} p^{k-1}(1-p)\,(1-p^k)^{j-1} = \frac{1-p}{p}\Bigl(1-(1-p^k)^{r}\Bigr).$$

By Bernoulli's inequality $(1-p^k)^r\geq1-rp^k$, and $r\leq N$, so $E[R_k]\leq\frac{1-p}{p}\min(1,\,Np^k)$. Summing over $k$ and using the sum from Step 1 without its first term,

$$\sum_{k\geq1}E[R_k] \leq \frac{1-p}{p}\Bigl(L(N)+\frac{1}{1-p}-1\Bigr) = \frac{1-p}{p}L(N)+1.$$

**Step 3: adding up.** Taking the expectation of (1),

$$E[C] \leq L(N)+\frac{1}{1-p}+\frac{1-p}{p}L(N)+1 = \frac{L(N)}{p}+\frac{1}{1-p}+1.$$

This is the same bound as in Pugh's paper [1], where it is found with the backward argument. For $p=1/2$ it is $2\log_2N+3$, and for $p=1/4$ it is $2\log_2N+7/3$. In both cases the expected number of comparisons is $O(\log N)$. Every comparison and every other step of the search takes constant time, so the expected time of a search is $O(\log N)$ too. This holds for every set of keys and every key $x$, present or absent.

**An exact formula.** Steps 1 and 2 used exact values before the two inequalities. Since $\Pr[M\geq k]=1-(1-p^{k-1})^N$, the exact expectation is

$$E[C] = \sum_{k\geq1}\Bigl(1-(1-p^{k-1})^{N}\Bigr) + \frac{1-p}{p}\sum_{k\geq1}\Bigl(1-(1-p^{k})^{r}\Bigr). \qquad (2)$$

In our tests $r$ is spread evenly over $0,\dots,N-1$, so we take the average of (2) over $r$; this is the "exact" row of Table 2. Each sum is close to $L(N)$ plus a constant, so (2) grows by about $\frac{1}{p}\log_{1/p}2$ when $N$ doubles, which is 2 for both $p=1/2$ and $p=1/4$.

## Insertion and Deletion

**Insertion.** An insertion first runs the search, which takes $O(\log N)$ expected time by Section 4.1. Then it flips coins: the number of flips equals the level $\ell$ of the new node, and $E[\ell]=\sum_{k\geq1}p^{k-1}=1/(1-p)$. Linking the node changes two pointers on each of its $\ell$ levels, and raising the top sets at most $\ell$ entries of `update`. So the work after the search is $O(\ell)$, which is $O(1)$ on average (2 levels for $p=1/2$), and an insertion takes $O(\log N)$ expected time.

**Deletion.** A deletion also runs the search first. Unlinking the node $y$ changes one pointer on each of its $\ell$ levels, and $\ell$ is again $1/(1-p)$ on average, because the level of $y$ came from its own coins. Before the deletion the top level held a node, so lowering the top can only remove levels on which $y$ was the only node, at most $\ell$ of them. So a deletion also takes $O(\log N)$ expected time.

By linearity of expectation, any sequence of $m$ operations on a list that never has more than $N$ keys takes $O(m\log N)$ expected time. In the worst case, however, one operation can take $O(N)$ time, if almost all nodes get level 1.

## Space Complexity

Each node has on average $1/(1-p)$ forward pointers, so $N$ nodes have $N/(1-p)$ pointers on average, plus the header with MaxLevel pointers. This is $O(N)$ expected space: 2 pointers per node for $p=1/2$ and $4/3$ for $p=1/4$, which our measurements match to within 2%. An operation needs only the array `update` with MaxLevel entries as extra space, which is $O(1)$.

## Discussion of the Test Results

**The comparison count follows the proof.** In Table 2 the means over 200 lists differ from formula (2) by at most 0.2, and the mean over 30 lists at $N=10^6$ by 0.47. From $N=10^3$ to $10^6$ the count for $p=1/2$ grows from about 20 to about 40, that is, by 2 for each doubling of $N$, as the proof predicts. Single lists scatter much more: the standard deviation over the 200 lists is about 1.7 comparisons, and the most unlucky list at $N=10^5$ needed 41.3, above the bound 36.22. This is no contradiction, because the bound is about the average over the coin flips. A sorted linked list needs $(N+1)/2$ comparisons, 5000.5 at $N=10^4$, which is 200 times more than the skip list.

**The time grows faster than $\log N$.** The comparison count rises by the same amount for each doubling of $N$, but the search time does not: it is 26 ns at $10^3$, 126 ns at $10^4$, 280 ns at $10^5$ and 975 ns at $10^6$. The right panel of Figure 3 shows why. One comparison takes about 1.4 ns at $N=10^3$, but about 24 ns at $N=10^6$, because each comparison follows a pointer to a node that may be far away in memory. A node takes 16 bytes plus 8 bytes per pointer, about 32 bytes on average for $p=1/2$. So about 4,000 nodes fit into the 128 KB first-level data cache of the M5, and about half a million into its 16 MB second-level cache. The biggest jumps in Figure 2 are where the list outgrows these caches: from $2\times10^3$ to $5\times10^3$ keys the search time grows 2.9 times, and from $2\times10^5$ to $5\times10^5$ 1.7 times. From $10^6$ to $2\times10^6$, where the list is far beyond the cache anyway, it grows only 1.25 times.

**Search hit and search miss.** A missing key $2i-1$ has exactly the same smaller keys as the present key $2i$, so by formula (2) both cost the same. In our data they even follow the same path and have the same comparison counts, and their times differ by less than 3%.

**Sorted insertion order does not hurt.** After a sorted build the comparison counts are in the same range as after a random build (40.82 against 40.47 at $10^6$), as Section 2.5 says. Searches are even faster after a sorted build, 686 ns against 975 ns at $10^6$, because the nodes were allocated in key order, so neighbours on level 1 are often close in memory. Appending keys in increasing order costs only about 130 ns and hardly depends on $N$. Its comparison count is still logarithmic (42.02 at $10^6$), but every such insertion walks along the right edge of the list, so all the nodes it reads are already in the cache. A plain binary search tree would need $N$ steps for each of these insertions.

**Insertion and deletion.** They make almost the same number of comparisons as a search (Section 4.2). For small $N$ they take 3 to 5 times as long, because they also draw a level, allocate or free memory and change pointers. These costs do not grow with $N$, so at $10^6$ insertion and deletion take only 20 to 25% longer than a search.

**Mixed operations.** In the mixed data a third of the operations are searches, and about half of the insertions and deletions stop after the search because the key is already present or missing. So a mixed operation costs a little more than a search for small $N$ (45.6 against 26.2 ns at $10^3$) and about the same as a search at $10^6$ (974 ns).

**$p=1/2$ against $p=1/4$.** Both make almost the same number of comparisons, as the proof predicts, since the leading term $L(N)/p$ is $2\log_2N$ for both. With $p=1/4$ the list uses a third fewer pointers (1.33 against 2 per node), and at $N=10^3$ it is a little faster. For large $N$, however, it is much slower: 1,640 ns against 975 ns per search at $10^6$. We think the reason is where the comparisons happen. With $p=1/4$ a search takes about $(1-p)/p=3$ steps to the right on each level instead of 1, and every such step reads a new node. Many of these steps are on the lowest levels, which hold most of the nodes and do not fit in the cache. With $p=1/2$ a larger part of the comparisons is the one that sends the search down, and that one often reads a node that was already read on the level above.

**Comparison with `std::set`.** For small $N$ the red-black tree of the C++ library is faster: 12.9 against 26.2 ns per search and 30.3 against 121 ns per insertion at $10^3$. A tree search reads one node per level of the tree, while the skip list makes about two comparisons per level (Section 4.1), and the library code is carefully tuned. We did not find out exactly where the rest of the gap in insertion comes from. For $N\geq10^6$ the two are about equally fast, since both are limited by cache misses. So in our tests the skip list matches the balanced tree in growth rate but not in constant factors for small $N$. Its advantage is that insertion and deletion are much simpler to write, with no rotations.

## Limitations and Improvements

1. The $O(\log N)$ bound is an average over the coin flips, not a worst case. A user who could see the levels could choose keys that make the list slow. Where a worst-case bound is needed, a balanced tree is safer.
2. Every node is a separate memory block, so a search on a large list causes many cache misses, and these, not the number of comparisons, decide the time for $N\geq10^5$. Storing several keys in each node, or allocating the nodes from one large array, would reduce the misses.
3. Our search reads the next node's key even when the same node was just compared on the level above. Pugh mentions a version that never compares the search key with the same node twice [1]; it would read fewer nodes, which matters most for large $N$.

# Conclusion

We implemented a skip list with search, insertion and deletion in C++. We proved that a search makes at most $L(N)/p+1/(1-p)+1$ comparisons on average, which is $O(\log N)$, that insertion and deletion only add an expected constant amount of work, and that the expected space is $N/(1-p)$ pointers. Our measurements from $N=10^3$ to $2\times10^6$ agree with this and with our exact formula: the count grows by about 2 for each doubling of $N$, the means over many lists are within 0.5 of the formula, and the insertion order makes no difference. The time grows faster than the comparison count once the list no longer fits in the CPU caches, and for $10^6$ keys the skip list is about as fast as `std::set`.

# References

[1] W. Pugh, "Skip lists: A probabilistic alternative to balanced trees," *Communications of the ACM*, vol. 33, no. 6, pp. 668–676, 1990, doi: [10.1145/78973.78977](https://doi.org/10.1145/78973.78977).

[2] T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, [*Introduction to Algorithms*](https://mitpress.mit.edu/9780262046305/introduction-to-algorithms/), 4th ed. Cambridge, MA, USA: MIT Press, 2022, chs. 12 and 13.

# Author List

YuJie Sun: code, tests, experiments and report.

YiFeng Zheng: independent reproduction and approval.

# Declaration

We hereby declare that all work in this project, titled “Skip Lists,” is our independent effort as a group.

# Signatures

YuJie Sun

YiFeng Zheng

# Source Code Appendix

The source code is in the `code/` folder of the submission. `code/skiplist.h` holds the class `SkipList` with `search`, `insert`, `remove`, the search walk `locate` and the coin flips `random_level`. `code/main.cpp` is the command program. `code/bench.cpp` is our performance test program (all data in Chapter 3), with `std::set` and the sorted linked list. `code/gen.cpp` is the test data generator. The `README.md` shows how to compile and run them.
