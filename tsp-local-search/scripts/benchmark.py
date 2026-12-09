"""Run the experiments with code/gen.cpp and code/main.cpp, then draw the figures and print the tables."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
ALGORITHMS = ('hc', 'hc-restart', 'sa')
TYPES = ('uniform', 'cluster', 'grid')
SIZES = (50, 100, 150, 200, 300, 400, 500)
INSTANCES = (1, 2, 3)          # three inputs of each type and size
SEEDS = range(1, 11)           # ten measured runs per input, one random seed each
WARMUP_SEED = 0                # one extra run before them, not counted
LONG_FACTOR = 500              # the reference runs use 10 times more SA steps than the default
LONG_SEEDS = (101, 102)
BUDGET_N = 200                 # size used for the budget and convergence experiments
FACTORS = (1, 3, 10, 25, 50, 150)
LABELS = {'hc': 'HC (one climb)', 'hc-restart': 'HC with restarts', 'sa': 'SA'}
# colors from the palette used in the earlier projects; markers add a second cue
STYLE = {'hc': ('#eb6834', 's'), 'hc-restart': ('#eda100', 'D'), 'sa': ('#2a78d6', 'o')}


def instance(n, kind, seed):
    """Generate one input file with code/gen.cpp, or reuse it if it exists."""
    path = DATA / 'instances' / f'{kind}-{n}-{seed}.in'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w') as out:
            subprocess.run([str(ROOT / 'build/gen'), str(n), kind, str(seed)], stdout=out, check=True)
    return path


def solve(algo, path, seed, factor=None, mode='stats'):
    """Run the solver once; in stats mode return its numbers as a dict, in trace mode the trace lines."""
    args = [str(ROOT / 'build/tsp'), algo, str(seed), mode] + ([str(factor)] if factor else [])
    with path.open() as source:
        out = subprocess.run(args, stdin=source, capture_output=True, text=True, timeout=3600, check=True).stdout
    if mode == 'trace':
        return [tuple(map(float, line.split())) for line in out.split('\n') if line]
    _, n, _, length, evals, accepted, found, local, ms = out.split()
    return {'n': int(n), 'length': float(length), 'evals': int(evals), 'accepted': int(accepted),
            'found_at': int(found), 'local_opt': int(local), 'ms': float(ms)}


def run_size():
    """Experiment 1: every type and size, 3 inputs, 1 warmup + 10 seeds per algorithm; one run at a time."""
    rows = []
    for kind in TYPES:
        for n in SIZES:
            for inst in INSTANCES:
                path = instance(n, kind, inst)
                for algo in ALGORITHMS:
                    solve(algo, path, WARMUP_SEED)
                    for seed in SEEDS:
                        rows.append(dict(solve(algo, path, seed), type=kind, inst=inst, seed=seed, algo=algo))
                    times = [r['ms'] for r in rows[-len(SEEDS):]]
                    print(f'size {kind} n={n} input {inst} {algo}: median {statistics.median(times):.2f} ms',
                          flush=True)
    return rows


def run_reference():
    """Long SA runs (10 times more steps, 2 seeds) to find good reference tours; run in parallel."""
    jobs = [(kind, n, inst, seed) for kind in TYPES if kind != 'grid' for n in SIZES for inst in INSTANCES
            for seed in LONG_SEEDS]

    def one(job):
        kind, n, inst, seed = job
        return dict(solve('sa', instance(n, kind, inst), seed, LONG_FACTOR), type=kind, inst=inst, seed=seed)

    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(one, jobs))
    print(f'reference: {len(rows)} long SA runs', flush=True)
    return rows


def run_budget():
    """Experiment 2: n = 200 uniform, SA and HC with restarts at several budgets (quality only, in parallel)."""
    jobs = [(algo, inst, seed, f) for algo in ('hc-restart', 'sa') for inst in INSTANCES for seed in range(1, 6)
            for f in FACTORS]

    def one(job):
        algo, inst, seed, f = job
        return dict(solve(algo, instance(BUDGET_N, 'uniform', inst), seed, f), algo=algo, inst=inst, seed=seed,
                    factor=f)

    with ThreadPoolExecutor(8) as pool:
        rows = list(pool.map(one, jobs))
    print(f'budget: {len(rows)} runs', flush=True)
    return rows


def run_trace():
    """Experiment 3: how the tour length changes during one run of each algorithm (n = 200 uniform, input 1)."""
    path = instance(BUDGET_N, 'uniform', 1)
    return {algo: solve(algo, path, 1, mode='trace') for algo in ALGORITHMS}


def references(size_rows, long_rows):
    """Reference length of every input: 100n for grid, else the shortest tour found in any run."""
    ref = {}
    for r in size_rows + long_rows:
        key = (r['type'], r['n'], r['inst'])
        ref[key] = min(ref.get(key, float('inf')), r['length'])
    for key in ref:
        if key[0] == 'grid':
            assert ref[key] >= 100 * key[1] - 1e-6, key
            ref[key] = 100 * key[1]
    return ref


def summary(size_rows, ref):
    """Per (type, algorithm, n): median time, mean gap in %, the smallest and largest gap, and other counts."""
    groups = {}
    for r in size_rows:
        groups.setdefault((r['type'], r['algo'], r['n']), []).append(r)
    result = {}
    for key, group in groups.items():
        per_input = [statistics.median(g['ms'] for g in group if g['inst'] == i) for i in INSTANCES]
        gaps = [100 * (g['length'] / ref[(g['type'], g['n'], g['inst'])] - 1) for g in group]
        result[key] = {'time': statistics.median(per_input), 'tmin': min(g['ms'] for g in group),
                       'tmax': max(g['ms'] for g in group), 'gap': statistics.mean(gaps), 'gmin': min(gaps),
                       'gmax': max(gaps), 'local': sum(g['local_opt'] for g in group) / len(group),
                       'evals': statistics.mean(g['evals'] for g in group),
                       'accepted': statistics.mean(g['accepted'] for g in group),
                       'found': statistics.mean(g['found_at'] / g['evals'] for g in group if g['evals'])}
    return result


def setup_axis(ax, title):
    """Common look of one panel: title, small ticks, light grid, no top/right lines."""
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=7)
    ax.grid(True, which='major', color='#e4e4e0', linewidth=0.6)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)


def save(fig, name):
    """Write one figure as PNG and PDF."""
    for suffix in ('png', 'pdf'):
        fig.savefig(ROOT / f'figures/{name}.{suffix}', dpi=200)


def plot_size(data, plt):
    """Two figures: time against n (all types in one panel each) and gap against n."""
    for what, ylabel, name in (('time', 'median time (ms)', 'time'), ('gap', 'gap to reference (%)', 'quality')):
        fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.7), sharey=(what == 'time'))
        for ax, kind in zip(axes, TYPES):
            for algo in ALGORITHMS:
                d = [data[(kind, algo, n)] for n in SIZES]
                ys = [v[what] for v in d]
                low, high = ('tmin', 'tmax') if what == 'time' else ('gmin', 'gmax')
                err = [[y - v[low] for y, v in zip(ys, d)], [v[high] - y for y, v in zip(ys, d)]]
                color, marker = STYLE[algo]
                ax.errorbar(SIZES, ys, yerr=err, color=color, marker=marker, markersize=3.2, linewidth=1.3,
                            capsize=1.5, label=LABELS[algo])
            if what == 'time':
                ax.set_yscale('log')
            ax.set_xticks((100, 200, 300, 400, 500))
            ax.set_xlabel('number of cities n', fontsize=8)
            setup_axis(ax, kind)
        axes[0].set_ylabel(ylabel, fontsize=8)
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='upper center', ncol=len(labels), frameon=False, fontsize=7.5)
        fig.tight_layout(rect=(0, 0, 1, 0.9))
        save(fig, name)
        plt.close(fig)


def plot_convergence(trace, budget_rows, ref, plt):
    """Left: gap to reference during one run. Right: final gap against the number of moves tried."""
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.4, 2.9))
    base = ref[('uniform', BUDGET_N, 1)]
    for algo in ('hc-restart', 'hc', 'sa'):
        color, marker = STYLE[algo]
        xs = [p[0] for p in trace[algo]]
        if algo == 'sa':
            cur = [max(0.05, 100 * (p[1] / base - 1)) for p in trace[algo]]
            left.plot(xs, cur, color=color, linewidth=0.8, alpha=0.45, label='SA, current')
        ys = [max(0.05, 100 * (p[2] / base - 1)) for p in trace[algo]]
        style = '--' if algo == 'hc' else '-'
        left.plot(xs, ys, color=color, linewidth=1.4, linestyle=style, label=LABELS[algo] + ', best')
        if algo == 'hc':
            left.scatter([xs[-1]], [ys[-1]], color=color, marker=marker, s=24, zorder=4)
    left.set_xscale('log')
    left.set_yscale('log')
    left.set_xlabel('moves tried', fontsize=8)
    left.set_ylabel('gap to reference (%)', fontsize=8)
    setup_axis(left, f'one run, n = {BUDGET_N}, uniform')
    left.legend(frameon=False, fontsize=6.5, loc='lower left')
    for algo in ('hc-restart', 'sa'):
        xs, ys, lo, hi = [], [], [], []
        for f in FACTORS:
            group = [r for r in budget_rows if r['algo'] == algo and r['factor'] == f]
            gaps = [100 * (r['length'] / ref[('uniform', BUDGET_N, r['inst'])] - 1) for r in group]
            xs.append(statistics.mean(r['evals'] for r in group))
            ys.append(statistics.mean(gaps))
            lo.append(ys[-1] - min(gaps))
            hi.append(max(gaps) - ys[-1])
        color, marker = STYLE[algo]
        right.errorbar(xs, ys, yerr=[lo, hi], color=color, marker=marker, markersize=3.2, linewidth=1.3,
                       capsize=1.5, label=LABELS[algo])
    right.set_xscale('log')
    right.set_xlabel('moves tried (budget)', fontsize=8)
    right.set_ylabel('gap to reference (%)', fontsize=8)
    setup_axis(right, f'final result, n = {BUDGET_N}, uniform')
    right.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, 'convergence')
    plt.close(fig)


def plot_tours(plt):
    """Draw the tours found by one hill climb and by SA on the same uniform input."""
    path = instance(100, 'uniform', 1)
    pts = [tuple(map(int, line.split())) for line in path.read_text().split('\n')[1:] if line]
    fig, axes = plt.subplots(1, 2, figsize=(6.0, 3.1))
    for ax, algo in zip(axes, ('hc', 'sa')):
        out = subprocess.run([str(ROOT / 'build/tsp'), algo, '1'], stdin=path.open(), capture_output=True,
                             text=True, check=True).stdout.split('\n')
        tour = list(map(int, out[1].split()))
        xs = [pts[i][0] for i in tour + tour[:1]]
        ys = [pts[i][1] for i in tour + tour[:1]]
        ax.plot(xs, ys, color=STYLE[algo][0], linewidth=1.0)
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=5, color='#52514e', zorder=3)
        ax.set_aspect('equal')
        ax.set_xticks([])
        ax.set_yticks([])
        setup_axis(ax, f'{LABELS[algo]}: length {float(out[0]):.0f}')
        ax.grid(False)
    fig.tight_layout()
    save(fig, 'tours')
    plt.close(fig)


def tables(data, size_rows, budget_rows, ref):
    """Print the numbers used in the report tables and text."""
    print('\ntime (ms), median over inputs of the median over seeds')
    for kind in TYPES:
        for algo in ALGORITHMS:
            print(f'| {kind} | {algo} | ' + ' | '.join(f"{data[(kind, algo, n)]['time']:.3g}" for n in SIZES) + ' |')
    print('\ngap to reference (%), mean over 30 runs (min-max)')
    for kind in TYPES:
        for algo in ALGORITHMS:
            print(f'| {kind} | {algo} | ' + ' | '.join(
                f"{data[(kind, algo, n)]['gap']:.2f} ({data[(kind, algo, n)]['gmin']:.2f}-"
                f"{data[(kind, algo, n)]['gmax']:.2f})" for n in SIZES) + ' |')
    print('\nother numbers: evals, accepted, best found at (fraction of the run), share of 2-opt local optima')
    for kind in TYPES:
        for algo in ALGORITHMS:
            for n in (50, 200, 500):
                v = data[(kind, algo, n)]
                print(f"{kind} {algo} n={n}: evals {v['evals']:.0f}, accepted {v['accepted']:.0f}, "
                      f"found at {v['found']:.3f}, local opt {v['local']:.2f}")
    sa_wins = sum(1 for r in size_rows if r['algo'] == 'sa' for q in size_rows
                  if q['algo'] == 'hc-restart' and (q['type'], q['n'], q['inst'], q['seed']) ==
                  (r['type'], r['n'], r['inst'], r['seed']) and r['length'] < q['length'] - 1e-6)
    print(f'\nSA shorter than HC with restarts in {sa_wins} of {len(size_rows) // 3} paired runs')
    for kind in ('uniform', 'cluster'):
        hits = [r for r in size_rows if r['type'] == kind and abs(r['length'] - ref[(kind, r['n'], r['inst'])]) < 1e-6]
        print(f'{kind}: reference reached by ' + ', '.join(
            f"{a} {sum(1 for r in hits if r['algo'] == a)}" for a in ALGORITHMS) + ' runs')
    print('\nbudget experiment: mean gap (%) by factor')
    for algo in ('hc-restart', 'sa'):
        cells = []
        for f in FACTORS:
            group = [r for r in budget_rows if r['algo'] == algo and r['factor'] == f]
            gaps = [100 * (r['length'] / ref[('uniform', BUDGET_N, r['inst'])] - 1) for r in group]
            cells.append(f'{f}: {statistics.mean(gaps):.2f} ({statistics.mean(r["ms"] for r in group):.1f} ms)')
        print(f'{algo}: ' + ', '.join(cells))


def main():
    """Run the experiments (or load them), then draw the figures and print the tables."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--plot-only', action='store_true', help='redraw from data/*.json')
    args = parser.parse_args()
    names = ('size', 'reference', 'budget', 'trace')
    if args.plot_only:
        size_rows, long_rows, budget_rows, trace = (json.loads((DATA / f'{k}.json').read_text()) for k in names)
    else:
        size_rows = run_size()  # timed runs first, one at a time, before the parallel runs
        long_rows, budget_rows, trace = run_reference(), run_budget(), run_trace()
        DATA.mkdir(exist_ok=True)
        for k, v in zip(names, (size_rows, long_rows, budget_rows, trace)):
            (DATA / f'{k}.json').write_text(json.dumps(v, indent=1) + '\n')
    # budget runs are on inputs of the size experiment, so they may also improve the reference
    ref = references(size_rows, long_rows + [dict(r, type='uniform') for r in budget_rows])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    (ROOT / 'figures').mkdir(exist_ok=True)
    data = summary(size_rows, ref)
    plot_size(data, plt)
    plot_convergence(trace, budget_rows, ref, plt)
    plot_tours(plt)
    tables(data, size_rows, budget_rows, ref)


if __name__ == '__main__':
    main()
