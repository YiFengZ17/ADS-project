"""Correctness tests: answers must match a Python set, the levels must match a Python skip list
that uses the same random numbers, and the structure must keep the skip list invariants."""
import argparse
import bisect
from pathlib import Path
import random
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64) - 1
KEY_MIN, KEY_MAX = -(1 << 63), (1 << 63) - 1
CAP = {2: 32, 4: 16}    # MaxLevel for p = 1/2 and p = 1/4, as in code/skiplist.h
BITS = {2: 1, 4: 2}     # random bits per coin flip
MAX_QUERIES, UPDATE_SHARE = 50000, 10  # the same constants as code/gen.cpp


class MT64:
    """The mt19937_64 engine, written from the C++ standard, to check the generator and the levels."""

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


class PySkipList:
    """The skip list written again in Python, with the same coin flips, so the levels must be equal."""

    def __init__(self, inv_p=2, seed=1):
        """Empty list; levels[k] is the sorted key list of level k + 1, height maps a key to its level."""
        self.rng, self.mask, self.cap = MT64(seed), (1 << BITS[inv_p]) - 1, CAP[inv_p]
        self.levels, self.height, self.top, self.steps = [[] for _ in range(self.cap)], {}, 1, 0

    def count_steps(self, key):
        """Comparisons of one search: one per level from the top, plus one per right move."""
        steps = 0
        for k in range(self.top - 1, -1, -1):
            row = self.levels[k]
            higher = self.levels[k + 1] if k + 1 < self.cap else []
            h = bisect.bisect_left(higher, key)
            start = bisect.bisect_right(row, higher[h - 1]) if h > 0 else 0  # where level k+2 left us
            steps += 1 + bisect.bisect_left(row, key) - start  # right moves over level-(k+1) nodes, then stop
        self.steps += steps

    def random_level(self):
        """Same coin flips as random_level() in code/skiplist.h."""
        level = 1
        while level < self.cap and (self.rng() & self.mask) == 0:
            level += 1
        return level

    def insert(self, key):
        """Insert, drawing a level only when the key is new (as the C++ code does)."""
        self.count_steps(key)
        if key in self.height:
            return 'exists'
        level = self.random_level()
        self.height[key] = level
        for k in range(level):
            bisect.insort(self.levels[k], key)
        self.top = max(self.top, level)
        return 'inserted'

    def remove(self, key):
        """Delete and lower the top level while it is empty."""
        self.count_steps(key)
        if key not in self.height:
            return 'missing'
        for k in range(self.height.pop(key)):
            row = self.levels[k]
            del row[bisect.bisect_left(row, key)]
        while self.top > 1 and not self.levels[self.top - 1]:
            self.top -= 1
        return 'deleted'

    def search(self, key):
        """Search and count the comparisons."""
        self.count_steps(key)
        return 'found' if key in self.height else 'missing'

    def dump(self):
        """The same text as the P command."""
        lines = [f'size {len(self.height)} levels {self.top}']
        for k in range(self.top - 1, -1, -1):
            lines.append(f'{k + 1}:' + ''.join(f' {x}' for x in self.levels[k]))
        return lines


def run(binary, text, args=()):
    """Run a program on the given input and return its output lines; it must succeed quietly."""
    result = subprocess.run([str(binary), *map(str, args)], input=text, capture_output=True, text=True,
                            timeout=1200)
    assert result.returncode == 0 and not result.stderr, (args, result.stderr)
    return result.stdout.split('\n')[:-1]


def reference(text, inv_p=2, seed=1):
    """Expected output of code/main.cpp: answers from the Python skip list (checked against a set)."""
    sl, keys, out = PySkipList(inv_p, seed), set(), []
    for line in text.split('\n'):
        part = line.split()
        if not part or part[0].startswith('#'):
            continue
        if part[0] == 'P':
            out += sl.dump()
            continue
        op, key = part[0], int(part[1])
        if op == 'I':
            answer = sl.insert(key)
            assert (answer == 'inserted') == (key not in keys)
            keys.add(key)
        elif op == 'D':
            answer = sl.remove(key)
            assert (answer == 'deleted') == (key in keys)
            keys.discard(key)
        else:
            answer = sl.search(key)
            assert (answer == 'found') == (key in keys)
        out.append(answer)
    return out


def check_dump(lines, cap):
    """Invariants of one printed structure: sorted levels, each level a subsequence of the one below."""
    size, top = int(lines[0].split()[1]), int(lines[0].split()[3])
    assert 1 <= top <= cap and len(lines) == top + 1, lines[0]
    levels = [list(map(int, line.split(':')[1].split())) for line in reversed(lines[1:])]
    assert [line.split(':')[0] for line in lines[1:]] == [str(k) for k in range(top, 0, -1)]
    assert len(levels[0]) == size, 'bottom level must hold every key'
    for k, row in enumerate(levels):
        assert all(a < b for a, b in zip(row, row[1:])), f'level {k + 1} not sorted'
        if k > 0:
            below = set(levels[k - 1])
            assert all(x in below for x in row), f'level {k + 1} is not part of level {k}'
    assert size == 0 or levels[-1], 'the top level must not be empty'
    return levels


def check_text(binary, text, label, inv_p=2, seed=1):
    """Run one command text and compare every line with the reference; check all printed structures."""
    args = (inv_p, seed)
    got = run(binary, text, args)
    want = reference(text, inv_p, seed)
    assert got == want, f'{label}: output differs from the Python reference'
    i = 0
    while i < len(got):  # every "size ..." block is one P dump
        if got[i].startswith('size '):
            top = int(got[i].split()[3])
            check_dump(got[i:i + top + 1], CAP[inv_p])
            i += top + 1
        else:
            i += 1
    return got


def hand_made(binary):
    """Small cases with answers worked out by hand."""
    cases = [
        ('', []),
        ('S 5\nD 5\nP\n', ['missing', 'missing', 'size 0 levels 1', '1:']),
        ('I 5\nI 5\nS 5\n', ['inserted', 'exists', 'found']),
        ('I 1\nI 3\nD 2\nS 1\nS 3\nS 2\n', ['inserted', 'inserted', 'missing', 'found', 'found', 'missing']),
        ('I 3\nI 1\nI 2\nD 1\nD 2\nD 3\nS 2\nP\n',
         ['inserted'] * 3 + ['deleted'] * 3 + ['missing', 'size 0 levels 1', '1:']),
        ('I 7\nD 7\nI 7\nS 7\nD 7\nD 7\n', ['inserted', 'deleted', 'inserted', 'found', 'deleted', 'missing']),
        (f'I {KEY_MIN}\nI {KEY_MAX}\nI 0\nS {KEY_MIN}\nS {KEY_MAX}\nD {KEY_MIN}\nS {KEY_MIN}\nS -1\n',
         ['inserted'] * 3 + ['found', 'found', 'deleted', 'missing', 'missing']),
        ('# comment\n\n  I\t4  \r\nS 4\n#S 4\n', ['inserted', 'found']),
        ('I -3\nI -10\nI 8\nS -10\nS -4\n', ['inserted'] * 3 + ['found', 'missing']),
    ]
    count = 0
    for text, want in cases:
        for inv_p in (2, 4):
            got = check_text(binary, text, f'hand {text!r}', inv_p)
            assert got == want, f'hand {text!r}: got {got}'
            count += 1
    return count


def random_sequences(binary, count, rng):
    """Random command lists with many repeated keys, compared line by line with the Python skip list."""
    for t in range(count):
        inv_p, seed = rng.choice((2, 4)), rng.randrange(1 << 64)
        span = rng.choice((1, 3, 10, 50, 1000, 1 << 62))
        lines = []
        for _ in range(rng.randint(0, 300)):
            if rng.random() < 0.03:
                lines.append('P')
                continue
            op = rng.choice('IIIDDS')
            key = rng.randint(-span, span) if span < 1 << 62 else rng.choice((KEY_MIN, KEY_MAX, rng.randint(-span, span)))
            lines.append(f'{op} {key}')
        lines.append('P')
        check_text(binary, '\n'.join(lines) + '\n', f'random {t}', inv_p, seed)
    return count


def level_statistics(binary, quick):
    """Many keys: the share of nodes on each level must be close to p^(k-1), pointers per node to 1/(1-p)."""
    n = 20000 if quick else 200000
    count = 0
    for inv_p in (2, 4):
        for seed in (1, 2):
            text = ''.join(f'I {k}\n' for k in range(n)) + 'P\n'
            got = run(binary, text, (inv_p, seed))
            levels = check_dump(got[n:], CAP[inv_p])
            p = 1 / inv_p
            sizes = [len(row) for row in levels]
            pointers = sum(sizes)
            assert abs(pointers / n - 1 / (1 - p)) < 0.02, f'pointers per node {pointers / n}'
            for k in range(1, len(sizes)):
                if sizes[k - 1] >= 2000:  # enough nodes for a stable share
                    assert abs(sizes[k] / sizes[k - 1] - p) < 0.05, f'level {k + 1}: {sizes[k] / sizes[k - 1]}'
            count += 1
    return count


def uniform(rng, lo, hi):
    """Same as uniform() in code/gen.cpp."""
    size = hi - lo + 1
    limit = MASK - MASK % size
    x = rng()
    while x >= limit:
        x = rng()
    return lo + x % size


def shuffle(rng, keys):
    """Same as shuffle_keys() in code/gen.cpp."""
    for i in range(len(keys) - 1, 0, -1):
        j = uniform(rng, 0, i)
        keys[i], keys[j] = keys[j], keys[i]


def python_gen(n, kind, seed):
    """The same rules as code/gen.cpp, written again in Python."""
    rng = MT64(seed)
    queries = min(n, MAX_QUERIES)
    updates = max(1, min(n // UPDATE_SHARE, MAX_QUERIES))
    out = []

    def phase(name, op, keys):
        """One "# name" line, then one line per key."""
        out.append(f'# {name}\n')
        out.extend(f'{op} {k}\n' for k in keys)

    if kind in ('random', 'sorted'):
        present = list(range(2, 2 * n + 1, 2))
        absent = list(range(1, 2 * n, 2))
        if kind == 'random':
            shuffle(rng, present)
        phase('build', 'I', present)
        shuffle(rng, present)
        phase('search-hit', 'S', present[:queries])
        shuffle(rng, absent)
        phase('search-miss', 'S', absent[:queries])
        if kind == 'random':
            shuffle(rng, absent)
            added = absent[:updates]
            phase('insert', 'I', added)
            shuffle(rng, added)
        else:
            added = list(range(2 * n + 1, 2 * n + 1 + updates))
            phase('insert', 'I', added)
        phase('delete', 'D', added)
    else:
        every = list(range(1, 2 * n + 1))
        shuffle(rng, every)
        phase('build', 'I', every[:n])
        out.append('# mixed\n')
        for _ in range(queries):
            op = 'IDS'[uniform(rng, 0, 2)]
            out.append(f'{op} {uniform(rng, 1, 2 * n)}\n')
    return ''.join(out)


def gen_text(gen, n, kind, seed):
    """Output of code/gen.cpp."""
    return subprocess.run([str(gen), str(n), kind, str(seed)], capture_output=True, text=True, check=True).stdout


def portable_generator(gen):
    """gen.cpp must print exactly what the Python version of the standard engine gives."""
    count = 0
    for kind in ('random', 'sorted', 'mixed'):
        for n, seed in ((1, 0), (2, 1), (17, 2), (1000, 3), (12345, 4), (60000, 5)):
            assert gen_text(gen, n, kind, seed) == python_gen(n, kind, seed), f'generator differs: {kind} {n} {seed}'
            count += 1
    return count


def generated(binary, gen, quick):
    """Generated operation files (with a final P) for both values of p, compared with Python."""
    sizes = (1, 10, 100, 1000) if quick else (1, 2, 10, 100, 1000, 5000, 20000)
    count = 0
    for kind in ('random', 'sorted', 'mixed'):
        for n in sizes:
            for seed in (1, 2):
                text = gen_text(gen, n, kind, seed) + 'P\n'
                for inv_p in (2, 4):
                    check_text(binary, text, f'gen {kind} {n} {seed} p=1/{inv_p}', inv_p, seed)
                    count += 1
    return count


def large_cases(binary, gen):
    """Large files: answers must match a Python set (the Python skip list is too slow here)."""
    count = 0
    for kind, n in (('random', 200000), ('sorted', 200000), ('mixed', 200000), ('random', 1000000)):
        text = gen_text(gen, n, kind, 9)
        got = run(binary, text + 'P\n', (2, 9))
        keys, want = set(), []
        for line in text.split('\n'):
            if not line or line[0] == '#':
                continue
            op, key = line[0], int(line[2:])
            if op == 'I':
                want.append('exists' if key in keys else 'inserted')
                keys.add(key)
            elif op == 'D':
                want.append('deleted' if key in keys else 'missing')
                keys.discard(key)
            else:
                want.append('found' if key in keys else 'missing')
        assert got[:len(want)] == want, f'large {kind} {n}'
        levels = check_dump(got[len(want):], CAP[2])
        assert levels[0] == sorted(keys), f'large {kind} {n}: wrong keys'
        count += 1
    return count


def parse_bench(lines):
    """Phase lines of code/bench.cpp as {name: (count, comparisons per operation, hits)}."""
    result = {}
    for line in lines:
        part = line.split()
        if part[0] == 'phase':
            median, low, high = map(float, part[3:6])
            assert 0 < low <= median <= high, line
            result[part[1]] = (int(part[2]), None if part[6] == '-' else float(part[6]), int(part[7]))
    return result


def python_phase_steps(text, inv_p, seed):
    """Comparisons per operation in every timed phase, from the Python skip list."""
    sl, name, ops, result = PySkipList(inv_p, seed), None, 0, {}
    for line in text.split('\n'):
        if line.startswith('#'):
            if name and name != 'build':
                result[name] = sl.steps / ops
            name, ops, sl.steps = line[2:], 0, 0
            continue
        if line:
            op, key = line[0], int(line[2:])
            (sl.insert if op == 'I' else sl.remove if op == 'D' else sl.search)(key)
            ops += 1
    result[name] = sl.steps / ops
    return result


def bench_runs(bench, gen, quick):
    """The performance test program: right phases and hits on every structure, and the same
    comparison counts as the Python skip list for the first replay."""
    count = 0
    for kind in ('random', 'sorted', 'mixed'):
        for n in ((1, 50, 1000) if quick else (1, 50, 1000, 3000)):
            text = gen_text(gen, n, kind, 3)
            hits = {}
            for structure in ('skip2', 'skip4', 'set', 'list'):
                phases = parse_bench(run(bench, text, (structure, 3, 3)))
                hits[structure] = {name: v[2] for name, v in phases.items()}
                if kind == 'mixed':
                    assert list(phases) == ['mixed'] and phases['mixed'][0] == min(n, MAX_QUERIES)
                else:
                    assert list(phases) == ['search-hit', 'search-miss', 'insert', 'delete']
                    for name, (ops, _, hit) in phases.items():
                        assert hit == (0 if name == 'search-miss' else ops), f'bench {structure} {kind} {n} {name}'
                if structure.startswith('skip'):
                    want = python_phase_steps(text, 2 if structure == 'skip2' else 4, 3)
                    for name, (_, steps, _) in phases.items():
                        assert steps is not None and abs(steps - want[name]) <= 1e-4 * want[name], \
                            f'bench steps {structure} {name}'
                count += 1
            assert len({str(h) for h in hits.values()}) == 1, f'bench {kind} {n}: structures disagree'
    return count


def bad_inputs(binary, bench, gen):
    """Broken input or arguments must give an error and no output."""
    count = 0
    for text in ('X 5\n', 'I\n', 'I 5 6\n', 'I five\n', 'I 9223372036854775808\n', 'I 1.5\n', 'P 3\n',
                 'i 5\n', 'I +5\n', 'S 1\nD\n'):
        result = subprocess.run([str(binary)], input=text, capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', text
        count += 1
    for args in (('3',), ('2', 'abc'), ('2', '1', 'x'), ('2', '-1')):
        result = subprocess.run([str(binary), *args], input='I 1\n', capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', args
        count += 1
    good = '# build\nI 1\n# search\nS 1\n'
    for args, text in (((), good), (('skip3', '10'), good), (('skip2', '0'), good), (('skip2', 'x'), good),
                       (('skip2', '1', 'y'), good), (('skip2', '1'), 'I 1\nS 1\n'), (('skip2', '1'), '# build\nI 1\n'),
                       (('skip2', '1'), '# build\nI 1\n# s\nP\n'), (('skip2', '1'), '# build\nI 1\n# s\nS  1\n')):
        result = subprocess.run([str(bench), *args], input=text, capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', (args, text)
        count += 1
    for args in ((), ('0', 'random', '1'), ('5', 'zigzag', '1'), ('5', 'random')):
        result = subprocess.run([str(gen), *args], capture_output=True, text=True)
        assert result.returncode == 1 and result.stdout == '', args
        count += 1
    return count


def no_leaks(binary, bench, gen):
    """On macOS, the system tool `leaks` must find no leaked block (LeakSanitizer is not supported there)."""
    if not shutil.which('leaks'):
        return 0
    text = gen_text(gen, 2000, 'mixed', 1)
    count = 0
    for command in ([str(binary)], [str(binary), '4'], [str(bench), 'skip2', '1'], [str(bench), 'list', '1']):
        result = subprocess.run(['leaks', '--atExit', '--', *command], input=text, capture_output=True, text=True)
        assert result.returncode == 0 and ' 0 leaks for 0 total leaked bytes' in result.stdout, command
        count += 1
    return count


def main():
    """Run all test groups and print one line per group."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--binary', type=Path, default=ROOT / 'build/skiplist')
    parser.add_argument('--bench', type=Path, default=ROOT / 'build/bench')
    parser.add_argument('--gen', type=Path, default=ROOT / 'build/gen')
    parser.add_argument('--quick', action='store_true', help='fewer cases, for the sanitizer build')
    args = parser.parse_args()
    rng = random.Random(2026)
    groups = [
        ('hand-made cases', lambda: hand_made(args.binary)),
        ('random sequences vs Python skip list', lambda: random_sequences(args.binary, 150 if args.quick else 1000, rng)),
        ('level statistics', lambda: level_statistics(args.binary, args.quick)),
        ('generated files vs Python skip list', lambda: generated(args.binary, args.gen, args.quick)),
        ('performance test program', lambda: bench_runs(args.bench, args.gen, args.quick)),
        ('bad inputs rejected', lambda: bad_inputs(args.binary, args.bench, args.gen)),
        ('generator matches the C++ standard engine', lambda: portable_generator(args.gen)),
    ]
    if not args.quick:
        groups.append(('large cases vs Python set', lambda: large_cases(args.binary, args.gen)))
        groups.append(('no leaks (macOS leaks tool)', lambda: no_leaks(args.binary, args.bench, args.gen)))
    total = 0
    for label, test in groups:
        count = test()
        total += count
        print(f'PASS {label}: {count} cases', flush=True)
    print(f'PASS all: {total} cases')


if __name__ == '__main__':
    main()
