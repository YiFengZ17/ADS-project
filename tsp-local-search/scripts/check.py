"""Correctness tests: every output must be a real tour with the printed length, hill climbing must end in a
2-opt local optimum, and no result may beat the exact optimum or the lower bound."""
import argparse
import itertools
import math
from pathlib import Path
import random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from bounds import lower_bound, optimum, read_points  # noqa: E402

ALGORITHMS = ('hc', 'hc-first', 'hc-restart', 'sa')
CLIMBERS = ('hc', 'hc-first', 'hc-restart')  # their result must be a 2-opt local optimum
MASK = (1 << 64) - 1
LOCAL_EPS = 1e-6  # a move counts as improving only if it saves more than this (the program uses 1e-7)


def input_text(points):
    """Write a case in the input format: n, then one "x y" per line."""
    return f'{len(points)}\n' + ''.join(f'{x} {y}\n' for x, y in points)


def dist(p, q):
    """Euclidean distance, computed in the same way as code/main.cpp."""
    dx, dy = p[0] - q[0], p[1] - q[1]
    return math.sqrt(dx * dx + dy * dy)


def length(points, tour):
    """Length of the closed tour (a list of 0-based cities)."""
    return sum(dist(points[tour[i]], points[tour[(i + 1) % len(tour)]]) for i in range(len(tour)))


def close(a, b):
    """Two lengths are equal up to the printed precision and rounding."""
    return abs(a - b) <= 1e-5 + 1e-9 * abs(b)


def run(binary, args, text):
    """Run the program; return (printed length, 0-based tour, trace rows)."""
    result = subprocess.run([str(binary)] + args, input=text, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0 and not result.stderr, (args, result.stderr)
    lines = result.stdout.strip('\n').split('\n')
    trace = [list(map(float, line.split()[1:])) for line in lines if line.startswith('trace ')]
    rest = [line for line in lines if not line.startswith('trace ')]
    assert len(rest) == 2, f'{args}: expected a length line and a tour line'
    return float(rest[0]), [int(v) - 1 for v in rest[1].split()], trace


def improving_move(points, tour):
    """Return a 2-opt move (i, j) that shortens the tour by more than LOCAL_EPS, or None."""
    n = len(tour)
    for i in range(n - 2):
        a, b = points[tour[i]], points[tour[i + 1]]
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            c, d = points[tour[j]], points[tour[(j + 1) % n]]
            if dist(a, c) + dist(b, d) - dist(a, b) - dist(c, d) < -LOCAL_EPS:
                return i, j
    return None


def check_output(points, algo, got, label, opt=None, bound=None):
    """A valid tour from city 1, the right length, a local optimum for hill climbing, not below OPT or the bound."""
    value, tour, _ = got
    n = len(points)
    assert sorted(tour) == list(range(n)), f'{label}: {algo} is not a permutation'
    assert tour[0] == 0, f'{label}: {algo} does not start at city 1'
    assert close(value, length(points, tour)), f'{label}: {algo} printed {value}, real {length(points, tour)}'
    if algo in CLIMBERS:
        assert improving_move(points, tour) is None, f'{label}: {algo} is not a 2-opt local optimum'
    if opt is not None:
        assert value >= opt - 1e-6, f'{label}: {algo} is shorter than the optimum'
    if bound is not None:
        assert value >= bound - 1e-6, f'{label}: {algo} is shorter than the lower bound'


def held_karp_dp(points):
    """Exact optimum for small n with the dynamic program over subsets, O(2^n n^2)."""
    n = len(points)
    if n <= 3:
        return length(points, list(range(n)))
    best = {(1 << 0 | 1 << k, k): dist(points[0], points[k]) for k in range(1, n)}
    for size in range(3, n + 1):
        for subset in itertools.combinations(range(1, n), size - 1):
            mask = 1 | sum(1 << k for k in subset)
            for k in subset:
                prev = mask ^ (1 << k)
                best[(mask, k)] = min(best[(prev, m)] + dist(points[m], points[k]) for m in subset if m != k)
    full = (1 << n) - 1
    return min(best[(full, k)] + dist(points[k], points[0]) for k in range(1, n))


def hand_made(binary):
    """Small cases with known shortest tours."""
    square = [(0, 0), (10, 10), (10, 0), (0, 10)]  # given in a crossing order
    cases = [
        ([(5, 5)], 0),                                          # one city
        ([(0, 0), (3, 4)], 10),                                 # two cities: there and back
        ([(0, 0), (3, 0), (0, 4)], 12),                         # three cities: only one tour
        (square, 40),                                           # 4 cities: hill climbing must uncross
        ([(7, 7)] * 6, 0),                                      # all cities at one point
        ([(0, 0), (9, 0), (2, 0), (5, 0), (1, 0)], 18),         # cities on a line: twice the span
        ([(0, 0), (0, 0), (3, 4), (3, 4), (6, 8)], 20),         # repeated cities
        ([(0, 0), (100, 0), (200, 0), (0, 100), (100, 100), (200, 100)], 600),  # 2 x 3 grid
        ([(-1000000, -1000000), (1000000, 1000000), (-1000000, 1000000), (1000000, -1000000)], 8000000),  # limits
    ]
    count = 0
    for points, opt in cases:
        for algo in ALGORITHMS:
            for seed in (1, 2, 3):
                got = run(binary, [algo, '--seed', str(seed), '--budget', '1'], input_text(points))
                check_output(points, algo, got, f'hand {points[:3]}', opt=opt)
                # with n <= 4 every 2-opt local optimum is optimal; SA and restarts should find it on these small cases
                if len(points) <= 4 or algo in ('sa', 'hc-restart'):
                    assert close(got[0], opt), f'hand {points}: {algo} gave {got[0]}, expected {opt}'
                count += 1
    return count


def random_tiny(binary, count, rng):
    """n from 4 to 10 with random coordinates: compared with the exact optimum from the dynamic program."""
    sa_hits = total = 0
    for t in range(count):
        n = rng.randint(4, 10)
        span = rng.choice((3, 100, 10000))  # small spans give many equal distances
        points = [(rng.randint(0, span), rng.randint(0, span)) for _ in range(n)]
        opt = held_karp_dp(points)
        for algo in ALGORITHMS:
            got = run(binary, [algo, '--seed', str(t), '--budget', '2'], input_text(points))
            check_output(points, algo, got, f'tiny {t}', opt=opt)
            if algo == 'sa':
                sa_hits += close(got[0], opt)
                total += 1
    assert sa_hits >= 0.9 * total, f'SA found the optimum only {sa_hits} of {total} times'
    print(f'     SA found the exact optimum in {sa_hits} of {total} tiny cases', flush=True)
    return count * len(ALGORITHMS)


def generate(gen, n, kind, seed):
    """Run code/gen.cpp and return its text."""
    return subprocess.run([str(gen), str(n), kind, str(seed)], capture_output=True, text=True, check=True).stdout


def generated(binary, gen, quick):
    """All generator types: valid tours, local optima, and grid results never below OPT = 100 n."""
    sizes = (4, 10, 50, 100) if quick else (4, 10, 50, 100, 200, 500)
    count = 0
    for kind in ('uniform', 'cluster', 'grid'):
        for n in sizes:
            for seed in ((1,) if quick else (1, 2)):
                text = generate(gen, n, kind, seed)
                points = [tuple(map(int, line.split())) for line in text.split('\n')[1:] if line]
                opt = 100 * n if kind == 'grid' else None
                for algo in ALGORITHMS:
                    args = [algo, '--seed', str(seed), '--budget', '20']
                    if algo == 'sa' and n >= 200:
                        args += ['--steps', '30']  # shorter runs keep the test fast
                    check_output(points, algo, run(binary, args, text), f'gen {kind} {n} {seed}', opt=opt)
                    count += 1
    return count


def traces(binary, gen, quick):
    """The length kept by adding the O(1) changes must match the real length; trace values must make sense."""
    count = 0
    for kind, n in (('uniform', 60), ('cluster', 80), ('grid', 50)) + (() if quick else (('uniform', 300),)):
        text = generate(gen, n, kind, 3)
        points = [tuple(map(int, line.split())) for line in text.split('\n')[1:] if line]
        start = run(binary, ['random', '--seed', '3'], text)
        for algo in ALGORITHMS:
            value, tour, trace = run(binary, [algo, '--seed', '3', '--trace', '--budget', '10'], text)
            assert trace, f'{algo}: empty trace'
            assert close(trace[0][2], start[0]), f'{algo}: not the same start tour'
            # columns: ms, evals, current, best, temperature, accepted share
            assert close(trace[-1][3], value), f'{algo} {kind}: the sum of the changes {trace[-1][3]} != {value}'
            assert all(b[1] >= a[1] and b[3] <= a[3] + 1e-6 for a, b in zip(trace, trace[1:])), algo
            if algo in ('hc', 'hc-first'):
                assert all(b[2] < a[2] for a, b in zip(trace, trace[1:])), f'{algo}: a step did not shorten'
            if algo == 'sa':
                temps = [row[4] for row in trace[1:]]
                assert all(abs(b - 0.95 * a) <= 1e-6 * a for a, b in zip(temps, temps[1:])), 'cooling'
                assert trace[1][5] > 0.2 and trace[-1][5] < 0.001, 'SA should start hot and end frozen'
            count += 1
    return count


def seeds_and_timing(binary, gen):
    """Same seed, same result; the timing mode gives one line per run with the same lengths."""
    text = generate(gen, 40, 'uniform', 9)
    count = 0
    for algo in ('random', 'hc', 'hc-first', 'sa'):
        a = run(binary, [algo, '--seed', '5'], text)
        b = run(binary, [algo, '--seed', '5'], text)
        assert a == b, f'{algo}: not reproducible'
        lines = subprocess.run([str(binary), algo, '--seed', '5', '--runs', '3'], input=text,
                               capture_output=True, text=True, check=True).stdout.split('\n')
        runs = [line.split() for line in lines if line.startswith('run ')]
        assert [r[1] for r in runs] == ['5', '6', '7'], f'{algo}: timing seeds'
        assert close(float(runs[0][2]), a[0]), f'{algo}: timing mode gives another length'
        summary = lines[3].split()
        assert summary[0] == algo and summary[1:3] == ['40', '3'], f'{algo}: summary line {lines[3]}'
        count += 1
    return count


def bad_inputs(binary):
    """Broken input or arguments must give an error instead of a wrong answer."""
    cases = [('', ['sa']), ('0\n', ['sa']), ('2\n1 2\n', ['sa']), ('1\n1\n', ['hc']), ('1\n1 x\n', ['hc']),
             ('1\n1 2\n3\n', ['hc']), ('1\n1000001 0\n', ['hc']), ('2001\n' + '0 0\n' * 2001, ['hc']),
             ('1\n1 1\n', []), ('1\n1 1\n', ['tabu']), ('1\n1 1\n', ['sa', '--seed']),
             ('1\n1 1\n', ['sa', '--alpha', '1.5']), ('1\n1 1\n', ['sa', '--runs', '0']),
             ('1\n1 1\n', ['sa', '--steps', '0']), ('1\n1 1\n', ['sa', '--trace', '--runs', '2']),
             ('1\n1 1\n', ['hc-restart', '--budget', '-1']), ('1\n1 1\n', ['sa', '--fast', '1']),
             ('1\n1 1\n', ['sa', '--seed', '1.5'])]
    for text, args in cases:
        result = subprocess.run([str(binary)] + args, input=text, capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', (text[:20], args)
    return len(cases)


class MT64:
    """The mt19937_64 engine, written from the C++ standard, to check that gen.cpp is portable."""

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


def python_gen(n, kind, seed):
    """The same rules as code/gen.cpp, written again in Python."""
    rng = MT64(seed)

    def uniform(lo, hi):
        """Same as uniform() in gen.cpp."""
        size = hi - lo + 1
        limit = MASK - MASK % size
        x = rng()
        while x >= limit:
            x = rng()
        return lo + x % size

    side, clusters, radius, spacing = 10000, 5, 500, 100
    if kind == 'uniform':
        points = [(uniform(0, side), uniform(0, side)) for _ in range(n)]
    elif kind == 'cluster':
        centres = [(uniform(radius, side - radius), uniform(radius, side - radius)) for _ in range(clusters)]
        points = []
        for _ in range(n):
            cx, cy = centres[uniform(0, clusters - 1)]
            x = cx + uniform(-radius // 2, radius // 2) + uniform(-radius // 2, radius // 2)
            points.append((x, cy + uniform(-radius // 2, radius // 2) + uniform(-radius // 2, radius // 2)))
    else:
        k = max(d for d in range(1, n + 1) if d * d <= n and n % d == 0)
        points = [(c * spacing, r * spacing) for r in range(k) for c in range(n // k)]
        for i in range(n - 1, 0, -1):
            j = uniform(0, i)
            points[i], points[j] = points[j], points[i]
    return input_text(points)


def portable_generator(gen):
    """gen.cpp must print exactly what the Python version of the standard engine gives."""
    count = 0
    for kind in ('uniform', 'cluster', 'grid'):
        for n, seed in ((2, 0), (6, 1), (50, 2), (300, 3), (500, 4), (2000, 12345678901)):
            assert generate(gen, n, kind, seed) == python_gen(n, kind, seed), f'generator differs: {kind} {n} {seed}'
            count += 1
    for args in (['5', 'grid', '1'], ['0', 'uniform', '1'], ['2001', 'uniform', '1'], ['5', 'ring', '1'], ['5']):
        result = subprocess.run([str(gen)] + args, capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', args
        count += 1
    return count


def reference_values(gen, quick):
    """The LP bound is never above the optimum (dynamic program), and the integer program finds the optimum."""
    rng = random.Random(7)
    count = 0
    for t in range(5 if quick else 20):
        n = rng.randint(4, 10)
        points = [(rng.randint(0, 1000), rng.randint(0, 1000)) for _ in range(n)]
        opt = held_karp_dp(points)
        array = read_points(input_text(points))
        assert lower_bound(array) <= opt + 1e-6, f'bound above the optimum in case {t}'
        assert close(optimum(array), opt), f'integer program differs from the dynamic program in case {t}'
        count += 1
    for kind in ('uniform', 'cluster'):
        array = read_points(generate(gen, 60, kind, 1))
        assert lower_bound(array) <= optimum(array) + 1e-6, kind
        count += 1
    return count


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
        ('tiny cases vs exact optimum', lambda: random_tiny(args.binary, 40 if args.quick else 200, rng)),
        ('generated cases', lambda: generated(args.binary, args.gen, args.quick)),
        ('traces: O(1) changes add up to the real length', lambda: traces(args.binary, args.gen, args.quick)),
        ('seeds and timing mode', lambda: seeds_and_timing(args.binary, args.gen)),
        ('bad inputs rejected', lambda: bad_inputs(args.binary)),
        ('generator matches the C++ standard engine', lambda: portable_generator(args.gen)),
        ('lower bound and exact optimum', lambda: reference_values(args.gen, args.quick)),
    ]
    total = 0
    for label, test in groups:
        count = test()
        total += count
        print(f'PASS {label}: {count} cases', flush=True)
    print(f'PASS all: {total} cases')


if __name__ == '__main__':
    main()
