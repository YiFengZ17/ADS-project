"""Correctness tests: every tour must be valid, match a Python version of the same search, and respect known optima."""
import argparse
import itertools
import math
from pathlib import Path
import random
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ALGORITHMS = ('hc', 'hc-restart', 'sa')
MASK = (1 << 64) - 1
EPS = 1e-9            # same as in main.cpp
REL_EPS = 1e-14       # same as in main.cpp
DEFAULT_FACTOR = 50   # same as in main.cpp
T0_SAMPLES = 1000
START_ACCEPT = 0.5
END_RATIO = 1e-3


class MT64:
    """The mt19937_64 engine, written from the C++ standard, so Python can repeat the C++ runs."""

    def __init__(self, seed):
        """Seed the state the same way as the C++ engine."""
        self.mt = [seed & MASK] + [0] * 311
        for i in range(1, 312):
            self.mt[i] = (6364136223846793005 * (self.mt[i - 1] ^ (self.mt[i - 1] >> 62)) + i) & MASK
        self.i = 312

    def __call__(self):
        """Return the next 64-bit number."""
        if self.i >= 312:
            for k in range(312):
                y = (self.mt[k] & 0xFFFFFFFF80000000) | (self.mt[(k + 1) % 312] & 0x7FFFFFFF)
                self.mt[k] = self.mt[(k + 156) % 312] ^ (y >> 1) ^ (0xB5026F5AA96619E9 if y & 1 else 0)
            self.i = 0
        y = self.mt[self.i]
        self.i += 1
        y ^= (y >> 29) & 0x5555555555555555
        y ^= (y << 17) & 0x71D67FFFEDA60000
        y ^= (y << 37) & 0xFFF7EEE000000000
        return (y ^ (y >> 43)) & MASK


def below(rng, n):
    """Same as below() in main.cpp: a random integer in [0, n)."""
    limit = MASK - MASK % n
    v = rng()
    while v >= limit:
        v = rng()
    return v % n


def input_text(pts):
    """Write a case in the input format: "n", then one "x y" per line."""
    return f'{len(pts)}\n' + ''.join(f'{x} {y}\n' for x, y in pts)


def distances(pts):
    """Distance table, computed exactly like main.cpp (integer square, then sqrt)."""
    return [[math.sqrt(float((xa - xb) ** 2 + (ya - yb) ** 2)) for xb, yb in pts] for xa, ya in pts]


def tour_length(d, t):
    """Length of a closed tour, adding the edges in the same order as main.cpp."""
    total = 0.0
    for i in range(len(t)):
        total += d[t[i]][t[(i + 1) % len(t)]]
    return total


def trivial(n, i, j):
    """A move that reverses one city or all cities but one changes nothing."""
    return j == i + 1 or (i == 0 and j == n - 1)


def delta(d, t, i, j):
    """Change in length of the 2-opt move (i, j)."""
    n = len(t)
    a, b, c, e = t[i], t[i + 1], t[j], t[(j + 1) % n]
    return d[a][c] + d[b][e] - d[a][b] - d[c][e]


def improves(d, t, i, j, x):
    """Same as improves() in main.cpp: the move must save more than EPS and than the rounding error."""
    n = len(t)
    a, b, c, e = t[i], t[i + 1], t[j], t[(j + 1) % n]
    return x < -max(EPS, REL_EPS * (d[a][c] + d[b][e] + d[a][b] + d[c][e]))


def apply(t, i, j):
    """Reverse t[i+1..j], or the other part of the cycle if it is shorter (as main.cpp does)."""
    n = len(t)
    inner = j - i
    if inner <= n - inner:
        t[i + 1:j + 1] = t[i + 1:j + 1][::-1]
        return
    l, r = (j + 1) % n, i
    for _ in range((n - inner) // 2):
        t[l], t[r] = t[r], t[l]
        l = (l + 1) % n
        r = (r - 1) % n


def local_optimum(d, t):
    """True if no 2-opt move makes the tour shorter."""
    n = len(t)
    return all(trivial(n, i, j) or not improves(d, t, i, j, delta(d, t, i, j))
               for i in range(n - 2) for j in range(i + 2, n))


def random_tour(n, rng):
    """Fisher-Yates shuffle, as in main.cpp."""
    t = list(range(n))
    for i in range(n - 1, 0, -1):
        j = below(rng, i + 1)
        t[i], t[j] = t[j], t[i]
    return t


def climb(d, t, state, budget):
    """First-improvement hill climbing; state holds the evals and accepted counters."""
    n = len(t)
    improved = True
    while improved:
        improved = False
        for i in range(n - 2):
            for j in range(i + 2, n):
                if trivial(n, i, j):
                    continue
                if state['evals'] >= budget:
                    return
                state['evals'] += 1
                if improves(d, t, i, j, delta(d, t, i, j)):
                    apply(t, i, j)
                    state['accepted'] += 1
                    improved = True


def py_hc(d, rng, budget):
    """Python version of hill_climbing()."""
    state = {'evals': 0, 'accepted': 0}
    t = random_tour(len(d), rng)
    climb(d, t, state, math.inf)
    return t, state['evals'], state['accepted'], state['evals']


def py_hc_restart(d, rng, budget):
    """Python version of hill_climbing_restart()."""
    state = {'evals': 0, 'accepted': 0}
    best, best_tour, found = math.inf, None, 0
    while True:
        t = random_tour(len(d), rng)
        climb(d, t, state, budget)
        length = tour_length(d, t)
        if length < best - EPS:
            best, best_tour, found = length, t, state['evals']
        if state['evals'] >= budget or len(d) < 4:
            break
    return best_tour, state['evals'], state['accepted'], found


def random_move(n, rng):
    """Same as random_move() in main.cpp."""
    while True:
        i = below(rng, n)
        j = below(rng, n - 1)
        if j >= i:
            j += 1
        if i > j:
            i, j = j, i
        if not trivial(n, i, j):
            return i, j


def py_sa(d, rng, steps):
    """Python version of simulated_annealing()."""
    n = len(d)
    t = random_tour(n, rng)
    if n < 4:
        return t, 0, 0, 0
    evals = accepted = found = 0
    length = tour_length(d, t)
    total, ups = 0.0, 0
    for _ in range(T0_SAMPLES):
        i, j = random_move(n, rng)
        evals += 1
        x = delta(d, t, i, j)
        if x > 0:
            total += x
            ups += 1
    T = total / ups / math.log(1 / START_ACCEPT) if ups > 0 else 1.0
    cool = END_RATIO ** (1.0 / steps)
    best, best_tour = length, t[:]
    for _ in range(steps):
        i, j = random_move(n, rng)
        evals += 1
        x = delta(d, t, i, j)
        if x <= 0 or (x > 0 and (rng() >> 11) * (1.0 / 9007199254740992.0) < math.exp(-x / T)):
            apply(t, i, j)
            length += x
            accepted += 1
            if length < best - EPS:
                best, best_tour, found = length, t[:], evals
        T *= cool
    return best_tour, evals, accepted, found


PYTHON = {'hc': py_hc, 'hc-restart': py_hc_restart, 'sa': py_sa}


def run(binary, algo, seed, text, mode='tour', factor=None, timeout=600):
    """Run the solver and return its stdout split into lines."""
    args = [str(binary), algo, str(seed), mode] + ([str(factor)] if factor else [])
    result = subprocess.run(args, input=text, capture_output=True, text=True, timeout=timeout)
    assert result.returncode == 0 and not result.stderr, (algo, result.stderr)
    return result.stdout.split('\n')


def check_case(binary, pts, label, seed=1, factor=None, compare=False, opt=None, timeout=600):
    """Run all algorithms on one case and check the tours; return {algorithm: length}."""
    n = len(pts)
    d = distances(pts)
    text = input_text(pts)
    results = {}
    for algo in ALGORITHMS:
        lines = run(binary, algo, seed, text, 'tour', factor, timeout)
        length = float(lines[0])
        tour = list(map(int, lines[1].split()))
        assert sorted(tour) == list(range(n)), f'{label}: {algo} is not a tour'
        real = tour_length(d, tour)
        assert abs(real - length) <= 1e-3 + 1e-9 * real, f'{label}: {algo} printed a wrong length'
        if algo == 'hc':
            assert local_optimum(d, tour), f'{label}: hc did not stop at a local optimum'
        if opt is not None:
            assert real >= opt - 1e-6 * max(1.0, opt), f'{label}: {algo} is shorter than the optimum'
        stats = run(binary, algo, seed, text, 'stats', factor, timeout)[0].split()
        assert stats[0] == algo and int(stats[1]) == n and stats[3] == lines[0], f'{label}: {algo} stats'
        assert int(stats[7]) == int(local_optimum(d, tour)), f'{label}: {algo} local optimum flag'
        if compare:  # repeat the same search in Python with the same random numbers
            steps = (factor or DEFAULT_FACTOR) * n * n
            budget = steps if algo == 'sa' else steps + T0_SAMPLES
            want, evals, accepted, found = PYTHON[algo](d, MT64(seed), budget)
            assert tour == want, f'{label}: {algo} tour differs from Python'
            assert list(map(int, stats[4:7])) == [evals, accepted, found], f'{label}: {algo} counters differ'
        results[algo] = real
    return results


def brute_force(pts):
    """Exact optimum by trying every order that starts at city 0 (small n only)."""
    d = distances(pts)
    n = len(pts)
    if n <= 3:
        return tour_length(d, list(range(n)))
    return min(tour_length(d, [0] + list(p)) for p in itertools.permutations(range(1, n)))


def polygon(k, radius):
    """k integer points close to a circle; they are in convex position."""
    return [(round(radius * math.cos(2 * math.pi * i / k)), round(radius * math.sin(2 * math.pi * i / k)))
            for i in range(k)]


def hand_made(binary):
    """Small cases with a known best length; `exact` means every algorithm must reach it."""
    poly = polygon(12, 1000)
    shuffled = [poly[i] for i in (0, 6, 3, 9, 1, 7, 4, 10, 2, 8, 5, 11)]
    poly_len = tour_length(distances(poly), list(range(12)))
    line = [(x * 10, 0) for x in (3, 9, 0, 6, 1, 8, 4, 2, 7, 5)]
    grid = [(c * 100, r * 100) for r in range(4) for c in range(4)]
    cases = [
        ([(5, 5)], 0, True),                                  # one city
        ([(0, 0), (3, 4)], 10, True),                         # two cities: go there and back
        ([(0, 0), (3, 0), (3, 4)], 12, True),                 # 3-4-5 triangle
        ([(0, 0), (10, 10), (10, 0), (0, 10)], 40, True),     # square given in crossing order
        ([(7, 7)] * 5, 0, True),                              # all cities at the same point
        (shuffled, poly_len, True),                           # convex position: no crossing means optimal
        (line, 180, False),                                   # all cities on one line
        (grid, 1600, False),                                  # 4 x 4 grid with spacing 100
    ]
    for pts, opt, exact in cases:
        results = check_case(binary, pts, f'hand {pts[:3]}', compare=True, opt=opt)
        if exact:
            for algo, length in results.items():
                assert abs(length - opt) <= 1e-6 * max(1, opt), f'hand {pts[:3]}: {algo} gives {length}, not {opt}'
    return len(cases)


def random_small(binary, count, rng):
    """Random cases with n <= 30 and few SA steps, compared with the Python versions step by step."""
    hits = {a: 0 for a in ALGORITHMS}
    tried = 0
    for k in range(count):
        n = rng.randint(1, 30)
        span = rng.choice((1, 5, 100, 10000, 10 ** 9))  # small spans give many equal distances
        pts = [(rng.randint(-span, span), rng.randint(-span, span)) for _ in range(n)]
        opt = brute_force(pts) if n <= 8 else None
        results = check_case(binary, pts, f'random {k}', seed=rng.randint(0, 10 ** 6),
                             factor=rng.randint(1, 5), compare=True, opt=opt)
        if opt is not None:
            tried += 1
            for algo, length in results.items():
                hits[algo] += abs(length - opt) <= 1e-6 * max(1.0, opt)
    print(f'  n <= 8: optimum reached in {tried} cases by ' +
          ', '.join(f'{a} {hits[a]}' for a in ALGORITHMS), flush=True)
    return count


def huge_repeated(binary):
    """Coordinates near 1e9 with repeated points: hc must still stop (this used to loop forever)."""
    count = 0
    for k in range(3):
        rng = random.Random(100 + k)
        cells = [(rng.randint(0, 99), rng.randint(0, 99)) for _ in range(200)]
        pts = [(x * 10 ** 7, y * 10 ** 7) for x, y in cells]
        check_case(binary, pts, f'huge repeated {k}', seed=1, factor=1, compare=True, timeout=60)
        count += 1
    return count


def parse(text):
    """Read the city list from an input file's text."""
    lines = text.split('\n')
    return [tuple(map(int, line.split())) for line in lines[1:] if line]


def generated(binary, gen, quick):
    """All generator types with the default SA length: valid tours, grid tours never below 100n."""
    sizes = (4, 10, 50) if quick else (4, 10, 50, 100, 200)
    count = 0
    for kind in ('uniform', 'cluster', 'grid'):
        for n in sizes:
            for seed in ((1,) if quick else (1, 2, 3)):
                text = subprocess.run([str(gen), str(n), kind, str(seed)], capture_output=True, text=True,
                                      check=True).stdout
                pts = parse(text)
                assert len(pts) == n
                check_case(binary, pts, f'gen {kind} {n} {seed}', seed=seed, compare=n <= 10,
                           opt=100 * n if kind == 'grid' else None)
                count += 1
    return count


def large_cases(binary, gen):
    """n = 500 with the default SA length, and n = 2000 with a short one: valid tours."""
    count = 0
    for n, factor in ((500, None), (2000, 2)):
        for kind in ('uniform', 'cluster', 'grid'):
            text = subprocess.run([str(gen), str(n), kind, '7'], capture_output=True, text=True, check=True).stdout
            check_case(binary, parse(text), f'large {kind} {n}', seed=7, factor=factor,
                       opt=100 * n if kind == 'grid' else None)
            count += 1
    return count


def python_gen(n, kind, seed):
    """The same rules as code/gen.cpp, written again in Python."""
    rng = MT64(seed)

    def uniform(lo, hi):
        """Same as uniform() in gen.cpp."""
        return lo + below(rng, hi - lo + 1)

    def half(v):
        """C++ integer division by 2, which rounds toward zero."""
        return v // 2 if v >= 0 else -((-v) // 2)

    side, radius, step = 10000, 400, 100
    pts = []
    if kind == 'uniform':
        for _ in range(n):
            x = uniform(0, side)
            y = uniform(0, side)
            pts.append((x, y))
    elif kind == 'cluster':
        k = n // 50 + 2
        centers = []
        for _ in range(k):
            x = uniform(radius, side - radius)
            y = uniform(radius, side - radius)
            centers.append((x, y))
        for _ in range(n):
            cx, cy = centers[uniform(0, k - 1)]
            dx = uniform(-radius, radius)
            dx = half(dx + uniform(-radius, radius))
            dy = uniform(-radius, radius)
            dy = half(dy + uniform(-radius, radius))
            pts.append((min(side, max(0, cx + dx)), min(side, max(0, cy + dy))))
    else:
        rows = math.isqrt(n)
        while rows >= 2 and not (n % rows == 0 and (rows % 2 == 0 or (n // rows) % 2 == 0)):
            rows -= 1
        cols = n // rows
        assert rows >= 2 and (cols - 1) * step <= side
        pts = [(c * step, r * step) for r in range(rows) for c in range(cols)]
        for i in range(n - 1, 0, -1):
            j = uniform(0, i)
            pts[i], pts[j] = pts[j], pts[i]
    return input_text(pts)


def portable_generator(gen):
    """gen.cpp must print exactly what the Python version of the standard engine gives; bad arguments fail."""
    count = 0
    for kind in ('uniform', 'cluster', 'grid'):
        for n, seed in ((4, 0), (50, 1), (150, 2), (500, 3), (2000, 4)):
            text = subprocess.run([str(gen), str(n), kind, str(seed)], capture_output=True, text=True,
                                  check=True).stdout
            assert text == python_gen(n, kind, seed), f'generator differs: {kind} {n} {seed}'
            count += 1
    for args in (('51', 'grid', '1'), ('206', 'grid', '1'), ('0', 'uniform', '1'), ('10', 'ring', '1'),
                 ('10', 'uniform')):
        result = subprocess.run([str(gen), *args], capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', args
        count += 1
    return count


def bad_inputs(binary):
    """Broken input or arguments must give an error instead of a wrong answer."""
    cases = ('', '0\n', '-1\n', '2001\n' + '0 0\n' * 2001, '2\n1 1\n', '1\n1\n', '1\n1 x\n',
             '1\n1 1\n7\n', '1\n1000000001 0\n')
    for text in cases:
        result = subprocess.run([str(binary), 'sa', '1'], input=text, capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', text
    arg_cases = ([], ['sa'], ['unknown', '1'], ['sa', '1', 'fast'], ['sa', '1', 'stats', '0'],
                 ['sa', '1', 'stats', '5', 'x'], ['sa', 'abc'], ['sa', '-1'], ['sa', '1', 'stats', '10x'],
                 ['sa', '1', 'stats', '1000001'])
    for args in arg_cases:
        result = subprocess.run([str(binary), *args], input='1\n1 1\n', capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', args
    return len(cases) + len(arg_cases)


def main():
    """Run all test groups and print one line per group."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, default=ROOT / 'build/tsp')
    parser.add_argument('--gen', type=Path, default=ROOT / 'build/gen')
    parser.add_argument('--quick', action='store_true', help='fewer cases, for the sanitizer build')
    args = parser.parse_args()
    rng = random.Random(2026)
    groups = [
        ('hand-made cases', lambda: hand_made(args.binary)),
        ('random small cases vs Python', lambda: random_small(args.binary, 60 if args.quick else 400, rng)),
        ('generated cases', lambda: generated(args.binary, args.gen, args.quick)),
        ('huge coordinates with repeated points', lambda: huge_repeated(args.binary)),
        ('bad inputs rejected', lambda: bad_inputs(args.binary)),
        ('generator matches the C++ standard engine', lambda: portable_generator(args.gen)),
    ]
    if not args.quick:
        groups.append(('large cases', lambda: large_cases(args.binary, args.gen)))
    total = 0
    for label, test in groups:
        count = test()
        total += count
        print(f'PASS {label}: {count} cases', flush=True)
    print(f'PASS all: {total} cases')


if __name__ == '__main__':
    main()
