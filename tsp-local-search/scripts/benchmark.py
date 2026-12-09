"""Run the experiments with code/gen.cpp and the timing mode of code/main.cpp, then draw the figures and print the tables."""
import argparse
import json
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
sys.path.insert(0, str(ROOT / 'scripts'))
from bounds import lower_bound, optimum, read_points  # noqa: E402

SIZES = (50, 100, 200, 300, 400, 500)
KINDS = ('uniform', 'cluster', 'grid')
INSTANCES = (1, 2, 3)   # generator seeds
RUNS = 5                # runs per instance (seeds 1..5) after one warmup run
EXACT_LIMIT = 100       # the exact optimum is computed for n up to this
ALGORITHMS = ('hc', 'sa', 'hc-restart', 'hc-first')
ALPHAS = (0.8, 0.9, 0.95, 0.98, 0.99)   # cooling experiment, with the default 300 n moves per level
STEPS = (10, 30, 100, 300, 1000)        # cooling experiment, with the default alpha = 0.95
COOL_N = 200
TRACE_N = 500
LABELS = {'hc': 'HC (best improvement)', 'hc-first': 'HC (first improvement)', 'sa': 'SA',
          'hc-restart': 'HC with restarts'}
# colors checked with the dataviz palette validator in this order (blue, orange, green, yellow);
# markers add a second cue and every figure has a table or labels next to it
STYLE = {'hc': ('#2a78d6', 'o'), 'sa': ('#eb6834', 's'), 'hc-restart': ('#1baf7a', '^'),
         'hc-first': ('#eda100', 'v')}
INK = '#52514e'


def instance(n, kind, seed):
    """Generate one input file with code/gen.cpp, or reuse it if it exists."""
    path = DATA / 'instances' / f'{kind}-{n}-{seed}.in'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w') as out:
            subprocess.run([str(ROOT / 'build/gen'), str(n), kind, str(seed)], stdout=out, check=True)
    return path


def references():
    """Lower bound (and the optimum for small n) of every instance; grids have OPT = 100 n. Cached in JSON."""
    path = DATA / 'reference.json'
    ref = json.loads(path.read_text()) if path.exists() else {}
    for n in SIZES:
        for kind in KINDS:
            for seed in INSTANCES:
                name = f'{kind}-{n}-{seed}'
                if name in ref:
                    continue
                if kind == 'grid':
                    ref[name] = {'lb': 100.0 * n, 'opt': 100.0 * n}
                else:
                    points = read_points(instance(n, kind, seed).read_text())
                    ref[name] = {'lb': lower_bound(points), 'opt': optimum(points) if n <= EXACT_LIMIT else None}
                print(f'reference {name}: {ref[name]}', flush=True)
                DATA.mkdir(exist_ok=True)
                path.write_text(json.dumps(ref, indent=1) + '\n')
    return ref


def timed(algo, path, runs, extra=()):
    """Run the timing mode: 1 warmup and `runs` runs with seeds 1..runs; return one dict per run."""
    with path.open() as source:
        out = subprocess.run([str(ROOT / 'build/tsp'), algo, '--runs', str(runs)] + list(extra), stdin=source,
                             capture_output=True, text=True, check=True).stdout
    rows = []
    for line in out.split('\n'):
        if line.startswith('run '):
            _, seed, length, ms, evals, moves, restarts = line.split()
            rows.append({'seed': int(seed), 'length': float(length), 'ms': float(ms), 'evals': int(evals),
                         'moves': int(moves), 'restarts': int(restarts)})
    return rows


def run_main(ref):
    """Experiment 1: every size and type, 3 instances, 5 runs each; restarts get the median SA time."""
    rows = []
    for n in SIZES:
        for kind in KINDS:
            for seed in INSTANCES:
                path = instance(n, kind, seed)
                name = f'{kind}-{n}-{seed}'
                sa_ms = None
                for algo in ('hc', 'hc-first', 'sa', 'hc-restart'):
                    extra = ['--budget', f'{sa_ms:.3f}'] if algo == 'hc-restart' else []
                    runs = timed(algo, path, RUNS, extra)
                    if algo == 'sa':
                        sa_ms = statistics.median(r['ms'] for r in runs)
                    for r in runs:
                        r.update(n=n, kind=kind, instance=seed, algo=algo, lb=ref[name]['lb'], opt=ref[name]['opt'],
                                 gap=100 * (r['length'] / ref[name]['lb'] - 1))
                    rows.extend(runs)
                    print(f"main {name} {algo}: median {statistics.median(r['ms'] for r in runs):.2f} ms, "
                          f"mean gap {statistics.mean(r['gap'] for r in runs):.2f}%", flush=True)
    return rows


def run_cooling(ref):
    """Experiment 2: SA with other cooling factors and level lengths, n = 200 uniform, 3 instances x 3 runs."""
    rows = []
    settings = [('alpha', a, ['--alpha', str(a)]) for a in ALPHAS] + [('steps', s, ['--steps', str(s)]) for s in STEPS]
    for seed in INSTANCES:
        path = instance(COOL_N, 'uniform', seed)
        lb = ref[f'uniform-{COOL_N}-{seed}']['lb']
        for what, value, extra in settings:
            for r in timed('sa', path, 3, extra):
                r.update(instance=seed, what=what, value=value, gap=100 * (r['length'] / lb - 1))
                rows.append(r)
        print(f'cooling instance {seed} done', flush=True)
    return rows


def run_trace(ref):
    """Experiment 3: convergence traces of all algorithms on one n = 500 uniform instance (run seed 1)."""
    path = instance(TRACE_N, 'uniform', 1)
    traces = {}
    for algo in ('hc', 'hc-first', 'sa', 'hc-restart'):
        extra = ['--budget', f"{traces['sa'][-1][0]:.3f}"] if algo == 'hc-restart' else []
        with path.open() as source:
            out = subprocess.run([str(ROOT / 'build/tsp'), algo, '--seed', '1', '--trace'] + extra, stdin=source,
                                 capture_output=True, text=True, check=True).stdout
        traces[algo] = [list(map(float, line.split()[1:])) for line in out.split('\n') if line.startswith('trace ')]
        tour = [int(v) - 1 for v in out.strip().split('\n')[-1].split()]
        traces[algo + '-tour'] = tour
    traces['lb'] = ref[f'uniform-{TRACE_N}-1']['lb']
    return traces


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


def groups(rows, key):
    """Group rows by (kind, algo, key)."""
    result = {}
    for r in rows:
        result.setdefault((r['kind'], r['algo'], r[key]), []).append(r)
    return result


def plot_size(rows, plt):
    """Two figures: median time against n (log-log) and mean gap against n, one panel per data type."""
    data = groups(rows, 'n')
    for what, ylabel, name in (('ms', 'median CPU time (ms)', 'time'), ('gap', 'gap to lower bound (%)', 'gap')):
        fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.9), sharey=(what == 'ms'))
        for ax, kind in zip(axes, KINDS):
            for k, algo in enumerate(ALGORITHMS):
                if what == 'ms' and algo == 'hc-restart':
                    continue  # its time is set equal to the SA time
                values = [[r[what] for r in data[(kind, algo, n)]] for n in SIZES]
                mid = [statistics.median(v) if what == 'ms' else statistics.mean(v) for v in values]
                err = [[m - min(v) for m, v in zip(mid, values)], [max(v) - m for m, v in zip(mid, values)]]
                color, marker = STYLE[algo]
                # shift the gap curves a little sideways so that the error bars do not cover each other
                xs = SIZES if what == 'ms' else [n + 6 * (k - 1.5) for n in SIZES]
                ax.errorbar(xs, mid, yerr=err, color=color, marker=marker, markersize=3.5, linewidth=1.4,
                            capsize=1.5, elinewidth=0.8, label=LABELS[algo])
            if what == 'ms':
                ax.set_xscale('log')
                ax.set_yscale('log')
                ax.set_xticks((50, 100, 200, 500))
                ax.set_xticklabels(['50', '100', '200', '500'])
            else:
                ax.set_ylim(bottom=0)
            ax.set_xlabel('number of cities n', fontsize=8)
            setup_axis(ax, kind)
        axes[0].set_ylabel(ylabel, fontsize=8)
        handles, labels = axes[0].get_legend_handles_labels()
        fig.legend(handles, labels, loc='upper center', ncol=len(labels), frameon=False, fontsize=7.5)
        fig.tight_layout(rect=(0, 0, 1, 0.9))
        save(fig, name)
        plt.close(fig)


def plot_trace(traces, plt):
    """Convergence on one n = 500 instance: best (and SA current) gap against time; SA temperature and acceptance."""
    lb = traces['lb']
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    ax = axes[0]
    for algo in ALGORITHMS:
        rows = traces[algo]
        ms = [max(r[0], 1e-3) for r in rows]
        color, marker = STYLE[algo]
        ax.step(ms, [100 * (r[3] / lb - 1) for r in rows], where='post', color=color, linewidth=1.4,
                label=LABELS[algo])
        ax.plot(ms[-1], 100 * (rows[-1][3] / lb - 1), marker=marker, color=color, markersize=5)
    sa = traces['sa']
    ax.plot([max(r[0], 1e-3) for r in sa], [100 * (r[2] / lb - 1) for r in sa], color=STYLE['sa'][0],
            linewidth=0.8, linestyle=':', label='SA, current tour')
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlabel('CPU time (ms, log scale)', fontsize=8)
    ax.set_ylabel('gap to lower bound (%, log scale)', fontsize=8)
    setup_axis(ax, f'tour length over time, uniform n = {TRACE_N}')
    ax.legend(frameon=False, fontsize=6.5, loc='lower left')
    ax = axes[1]
    levels = list(range(1, len(sa)))
    ax.plot(levels, [100 * r[5] for r in sa[1:]], color=STYLE['sa'][0], linewidth=1.4, label='accepted moves (%)')
    ax.plot(levels, [100 * r[4] / sa[1][4] for r in sa[1:]], color=INK, linewidth=1.0, linestyle='--',
            label='temperature (% of start)')
    ax.set_yscale('log')
    ax.set_xlabel('temperature level', fontsize=8)
    ax.set_ylabel('percent (log scale)', fontsize=8)
    setup_axis(ax, 'SA: temperature and accepted moves')
    ax.legend(frameon=False, fontsize=6.5, loc='lower left')
    fig.tight_layout()
    save(fig, 'convergence')
    plt.close(fig)


def plot_cooling(cool_rows, main_rows, plt):
    """Mean gap against median time for SA with different alpha and level lengths, with HC points for reference."""
    fig, ax = plt.subplots(figsize=(7.4, 2.5))
    for what, values, color, marker, text in (('alpha', ALPHAS, STYLE['sa'][0], 's', 'SA, alpha changes (300n moves per level)'),
                                              ('steps', STEPS, INK, 'D', 'SA, moves per level change (alpha = 0.95)')):
        xs, ys = [], []
        for v in values:
            rs = [r for r in cool_rows if r['what'] == what and r['value'] == v]
            xs.append(statistics.median(r['ms'] for r in rs))
            ys.append(statistics.mean(r['gap'] for r in rs))
        ax.plot(xs, ys, color=color, marker=marker, markersize=4, linewidth=1.2, label=text)
        for x, y, v in zip(xs, ys, values):
            ax.annotate(f'{v}n' if what == 'steps' else f'{v}', (x, y), textcoords='offset points',
                        xytext=(4, 3 if what == 'alpha' else -9), fontsize=6.5, color=INK)
    for algo in ('hc', 'hc-first'):
        rs = [r for r in main_rows if r['kind'] == 'uniform' and r['n'] == COOL_N and r['algo'] == algo]
        color, marker = STYLE[algo]
        ax.plot(statistics.median(r['ms'] for r in rs), statistics.mean(r['gap'] for r in rs), marker=marker,
                color=color, markersize=6, linestyle='none', label=LABELS[algo])
    ax.set_xscale('log')
    ax.set_xlabel('median CPU time (ms, log scale)', fontsize=8)
    ax.set_ylabel('mean gap to lower bound (%)', fontsize=8)
    ax.set_ylim(bottom=0)
    setup_axis(ax, f'uniform n = {COOL_N}: quality against time')
    ax.legend(frameon=False, fontsize=6.5, loc='upper right')
    fig.tight_layout()
    save(fig, 'cooling')
    plt.close(fig)


def plot_tours(traces, plt):
    """Draw the final tours of HC (best improvement) and SA on the trace instance."""
    points = read_points(instance(TRACE_N, 'uniform', 1).read_text())
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
    for ax, algo in zip(axes, ('hc', 'sa')):
        tour = traces[algo + '-tour'] + traces[algo + '-tour'][:1]
        ax.plot(points[tour, 0], points[tour, 1], color=STYLE[algo][0], linewidth=0.8)
        ax.plot(points[:, 0], points[:, 1], 'o', color=INK, markersize=1.2)
        gap = 100 * (traces[algo][-1][3] / traces['lb'] - 1)
        setup_axis(ax, f'{LABELS[algo]}: gap {gap:.1f}%')
        ax.set_aspect('equal')
        ax.grid(False)
        for side in ('left', 'bottom'):
            ax.spines[side].set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.tight_layout()
    save(fig, 'tours')
    plt.close(fig)


def tables(rows, cool_rows, ref):
    """Print the numbers used in the report tables."""
    data = groups(rows, 'n')
    for kind in KINDS:
        print(f'\n{kind}: n | HC gap | HC ms | first gap | first ms | SA gap | SA ms | restart gap  (mean gap %, median ms)')
        for n in SIZES:
            cells = []
            for algo in ('hc', 'hc-first', 'sa', 'hc-restart'):
                rs = data[(kind, algo, n)]
                cells.append(f"{statistics.mean(r['gap'] for r in rs):.2f}")
                if algo != 'hc-restart':
                    cells.append(f"{statistics.median(r['ms'] for r in rs):.3g}")
            print(f'| {n} | ' + ' | '.join(cells) + ' |')
    print('\nwork per run (mean): n | kind | HC steps | HC evals | first steps | first evals | SA evals | SA moves | restarts')
    for kind in KINDS:
        for n in SIZES:
            m = {a: data[(kind, a, n)] for a in ALGORITHMS}
            mean = lambda a, k: statistics.mean(r[k] for r in m[a])  # noqa: E731
            print(f"| {n} | {kind} | {mean('hc', 'moves'):.0f} | {mean('hc', 'evals'):.3g} | {mean('hc-first', 'moves'):.0f} | "
                  f"{mean('hc-first', 'evals'):.3g} | {mean('sa', 'evals'):.3g} | {mean('sa', 'moves'):.3g} | "
                  f"{mean('hc-restart', 'restarts'):.0f} |")
    print('\nbest and worst runs (gap %): n | kind | HC min-max | SA min-max | restart min-max | SA better than HC in runs')
    for kind in KINDS:
        for n in SIZES:
            m = {a: data[(kind, a, n)] for a in ALGORITHMS}
            span = lambda a: f"{min(r['gap'] for r in m[a]):.2f}-{max(r['gap'] for r in m[a]):.2f}"  # noqa: E731
            wins = sum(s['length'] < h['length'] - 1e-6 for s, h in zip(m['sa'], m['hc']))
            print(f"| {n} | {kind} | {span('hc')} | {span('sa')} | {span('hc-restart')} | {wins}/{len(m['sa'])} |")
    print('\nexact optimum for small n: instance | LB | OPT | LB below OPT (%) | SA runs at OPT | HC runs at OPT | SA mean gap to OPT | HC mean gap to OPT')
    for name, v in ref.items():
        if v['opt'] is None or name.startswith('grid'):
            continue
        kind, n, seed = name.split('-')
        pick = lambda a: [r for r in rows if r['kind'] == kind and r['n'] == int(n) and r['instance'] == int(seed) and r['algo'] == a]  # noqa: E731
        at = lambda a: sum(abs(r['length'] - v['opt']) < 1e-4 for r in pick(a))  # noqa: E731
        to_opt = lambda a: statistics.mean(100 * (r['length'] / v['opt'] - 1) for r in pick(a))  # noqa: E731
        print(f"| {name} | {v['lb']:.1f} | {v['opt']:.1f} | {100 * (1 - v['lb'] / v['opt']):.2f} | {at('sa')}/5 | "
              f"{at('hc')}/5 | {to_opt('sa'):.2f} | {to_opt('hc'):.2f} |")
    print('\ncooling: setting | mean gap % | median ms')
    for what, values in (('alpha', ALPHAS), ('steps', STEPS)):
        for v in values:
            rs = [r for r in cool_rows if r['what'] == what and r['value'] == v]
            print(f"| {what} {v} | {statistics.mean(r['gap'] for r in rs):.2f} | "
                  f"{statistics.median(r['ms'] for r in rs):.3g} | evals {statistics.mean(r['evals'] for r in rs):.3g} |")


def trace_summary(traces):
    """Print the facts about the trace run used in the text."""
    lb = traces['lb']
    for algo in ALGORITHMS:
        rows = traces[algo]
        print(f"trace {algo}: {len(rows)} points, end {rows[-1][0]:.1f} ms, final gap {100 * (rows[-1][3] / lb - 1):.2f}%, "
              f"evals {rows[-1][1]:.3g}")
    sa = traces['sa']
    for target in (20, 10, 5):
        hit = next((r for r in sa if 100 * (r[3] / lb - 1) <= target), None)
        if hit:
            print(f'SA first within {target}%: {hit[0]:.1f} ms')
    print(f'SA levels: {len(sa) - 1}, start T {sa[1][4]:.1f}, first acceptance {sa[1][5]:.3f}')
    worst_up = max(r[2] - r[3] for r in sa)
    print(f'SA largest current - best: {worst_up:.1f}')


def main():
    """Run the experiments (or load them), then draw the figures and print the tables."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--plot-only', action='store_true', help='redraw from data/*.json')
    args = parser.parse_args()
    if args.plot_only:
        ref = json.loads((DATA / 'reference.json').read_text())
        rows = json.loads((DATA / 'main.json').read_text())
        cool_rows = json.loads((DATA / 'cooling.json').read_text())
        traces = json.loads((DATA / 'trace.json').read_text())
    else:
        ref = references()
        rows = run_main(ref)
        (DATA / 'main.json').write_text(json.dumps(rows, indent=1) + '\n')
        cool_rows = run_cooling(ref)
        (DATA / 'cooling.json').write_text(json.dumps(cool_rows, indent=1) + '\n')
        traces = run_trace(ref)
        (DATA / 'trace.json').write_text(json.dumps(traces) + '\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    (ROOT / 'figures').mkdir(exist_ok=True)
    plot_size(rows, plt)
    plot_trace(traces, plt)
    plot_cooling(cool_rows, rows, plt)
    plot_tours(traces, plt)
    tables(rows, cool_rows, ref)
    trace_summary(traces)


if __name__ == '__main__':
    main()
