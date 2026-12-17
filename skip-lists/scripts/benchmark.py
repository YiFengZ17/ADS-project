"""Run the experiments with code/gen.cpp and code/bench.cpp, then draw the figures and print the tables."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
SIZES = (1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000, 2000000)
LIST_LIMIT = 10000  # the sorted linked list needs about N/2 steps per operation, so it stops here
SEEDS = (1, 2, 3)
RUNS = 10
# (structure, workload) pairs that we measure
CONFIGS = (('skip2', 'random'), ('skip2', 'sorted'), ('skip2', 'mixed'), ('skip4', 'random'),
           ('set', 'random'), ('set', 'sorted'), ('set', 'mixed'), ('list', 'random'))
PHASES = ('search-hit', 'search-miss', 'insert', 'delete')
# experiment 2: comparisons only, many level seeds on the same key file (seed 1) for each N
LEVEL_SEEDS = {1000: range(101, 301), 10000: range(101, 301), 100000: range(101, 301), 1000000: range(101, 131)}
CAP = {'skip2': 32, 'skip4': 16}  # MaxLevel in code/skiplist.h
P = {'skip2': 0.5, 'skip4': 0.25}
LABELS = {('skip2', 'random'): 'skip list p=1/2', ('skip2', 'sorted'): 'skip list p=1/2, sorted keys',
          ('skip4', 'random'): 'skip list p=1/4', ('set', 'random'): 'std::set',
          ('set', 'sorted'): 'std::set, sorted keys', ('list', 'random'): 'sorted linked list'}
# the same palette as Project 6; markers add a second cue
STYLE = {('skip2', 'random'): ('#2a78d6', 'o', '-'), ('skip2', 'sorted'): ('#6250d6', 'v', '--'),
         ('skip4', 'random'): ('#1baf7a', '^', '-'), ('set', 'random'): ('#eb6834', 's', '-'),
         ('set', 'sorted'): ('#eda100', 'D', '--'), ('list', 'random'): ('#52514e', 'x', '-')}


def instance(n, kind, seed):
    """Generate one operation file with code/gen.cpp, or reuse it if it exists."""
    path = DATA / 'instances' / f'{kind}-{n}-{seed}.in'
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('w') as out:
            subprocess.run([str(ROOT / 'build/gen'), str(n), kind, str(seed)], stdout=out, check=True)
    return path


def bench(structure, path, seed):
    """Run the performance test program on one file and parse its phase lines."""
    with path.open() as source:
        out = subprocess.run([str(ROOT / 'build/bench'), structure, str(RUNS), str(seed)], stdin=source,
                             capture_output=True, text=True, timeout=3600, check=True).stdout
    result = {'phases': {}}
    for line in out.splitlines():
        part = line.split()
        if part[0] == 'shape':
            result['nodes'], result['pointers'], result['top'] = map(int, part[1:])
        else:
            name, count, median, low, high, steps, hits = part[1:]
            result['phases'][name] = {'count': int(count), 'median_ns': float(median), 'min_ns': float(low),
                                      'max_ns': float(high), 'steps': None if steps == '-' else float(steps),
                                      'hits': int(hits)}
    return result


def run_all():
    """Every configuration, size and seed: 1 warmup and 10 measured replays each."""
    rows = []
    for structure, kind in CONFIGS:
        for n in SIZES:
            if structure == 'list' and n > LIST_LIMIT:
                continue
            for seed in SEEDS:
                row = dict(bench(structure, instance(n, kind, seed), seed), structure=structure, kind=kind,
                           n=n, seed=seed)
                rows.append(row)
                first = next(iter(row['phases'].values()))
                print(f"{structure} {kind} n={n} seed {seed}: {first['median_ns']:.1f} ns", flush=True)
    return rows


def run_steps():
    """Experiment 2: comparisons per search on lists built with many different level seeds (no timing)."""
    rows = []
    for structure in ('skip2', 'skip4'):
        for n, seeds in LEVEL_SEEDS.items():
            path = instance(n, 'random', 1)
            for seed in seeds:
                with path.open() as source:
                    out = subprocess.run([str(ROOT / 'build/bench'), structure, '1', str(seed)], stdin=source,
                                         capture_output=True, text=True, check=True).stdout
                steps = next(float(line.split()[6]) for line in out.splitlines() if line.startswith('phase search-hit'))
                rows.append({'structure': structure, 'n': n, 'seed': seed, 'steps': steps})
            print(f'steps {structure} n={n}: {len(seeds)} seeds done', flush=True)
    return rows


def steps_summary(rows):
    """Mean comparisons per search and its standard error for every (structure, n)."""
    result = {}
    for structure in ('skip2', 'skip4'):
        for n in LEVEL_SEEDS:
            values = [r['steps'] for r in rows if (r['structure'], r['n']) == (structure, n)]
            result[(structure, n)] = (statistics.mean(values), statistics.stdev(values) / math.sqrt(len(values)),
                                      len(values))
    return result


def expected_steps(n, p, cap):
    """Exact expected comparisons of a search whose target has a random rank in 0..n-1 (derived in the report)."""
    a = [1.0] + [p ** (k - 1) if k <= cap else 0.0 for k in range(1, cap + 2)]  # a[k] = P(level >= k)
    top = sum(1 - (1 - a[k]) ** n for k in range(1, cap + 1))  # expected top level
    right = 0.0
    for k in range(1, cap + 1):
        if a[k + 1] > 0:
            q = a[k + 1]
            mean_miss = (1 - (1 - q) ** n) / (n * q)  # average of (1 - q)^r over r = 0..n-1
            right += (a[k] - a[k + 1]) / q * (1 - mean_miss)
        else:
            right += a[k] * (n - 1) / 2  # no higher level: every node of this level before the target
    return top + right


def pugh_bound(n, p):
    """Pugh's upper bound on the expected comparisons: L(n)/p + 1/(1-p) + 1 with L(n) = log_{1/p} n."""
    return math.log(n) / math.log(1 / p) / p + 1 / (1 - p) + 1


def summary(rows):
    """Group by (structure, workload, n, phase): median time over seeds, min and max, mean steps."""
    groups = {}
    for r in rows:
        for name, ph in r['phases'].items():
            groups.setdefault((r['structure'], r['kind'], r['n'], name), []).append(ph)
    result = {}
    for key, group in groups.items():
        times = [g['median_ns'] for g in group]
        steps = [g['steps'] for g in group if g['steps'] is not None]
        result[key] = {'time': statistics.median(times), 'tmin': min(times), 'tmax': max(times),
                       'steps': statistics.mean(steps) if steps else None,
                       'smin': min(steps) if steps else None, 'smax': max(steps) if steps else None}
    return result


def setup_axis(ax, title):
    """Common look of one panel: title, small ticks, light grid, no top/right lines."""
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=7)
    ax.grid(True, which='major', color='#e4e4e0', linewidth=0.6)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)


def short(value):
    """Write 1k, 10k, 1M for axis labels."""
    if value >= 1000000:
        return f'{value // 1000000}M'
    return f'{value // 1000}k' if value >= 1000 else str(value)


def errorbar(ax, xs, d, key, low, high, config, label=None):
    """Draw one line with min/max error bars in the style of its configuration."""
    ys = [v[key] for v in d]
    err = [[y - v[low] for y, v in zip(ys, d)], [v[high] - y for y, v in zip(ys, d)]]
    color, marker, line = STYLE[config]
    ax.errorbar(xs, ys, yerr=err, color=color, marker=marker, markersize=3.5, linewidth=1.3, linestyle=line,
                capsize=1.5, label=label or LABELS[config])


def plot_time(data, plt):
    """Time per operation against N (log x axis), one panel per operation."""
    configs = (('skip2', 'random'), ('skip2', 'sorted'), ('skip4', 'random'), ('set', 'random'))
    fig, axes = plt.subplots(1, 4, figsize=(7.4, 2.9), sharey=True)
    for ax, phase in zip(axes, PHASES):
        for config in configs:
            xs = [n for n in SIZES if config + (n, phase) in data]
            errorbar(ax, xs, [data[config + (n, phase)] for n in xs], 'time', 'tmin', 'tmax', config)
        ax.set_xscale('log')
        ax.set_xticks((1000, 10000, 100000, 1000000))
        ax.set_xticklabels([short(v) for v in (1000, 10000, 100000, 1000000)])
        ax.set_xlabel('number of keys N', fontsize=8)
        setup_axis(ax, phase)
    axes[0].set_ylabel('median time per operation (ns)', fontsize=8)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', ncol=len(labels), frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    save(fig, 'time', plt)


def plot_steps(data, rows, many, plt):
    """Comparisons per search against log2 N with the theory, and forward pointers per node."""
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axes[0]
    for structure in ('skip2', 'skip4'):
        config = (structure, 'random')
        p, color = P[structure], STYLE[config][0]
        name = 'p=1/2' if p == 0.5 else 'p=1/4'
        xs = [math.log2(n) for n in SIZES]
        errorbar(ax, xs, [data[config + (n, 'search-hit')] for n in SIZES], 'steps', 'smin', 'smax', config,
                 label=f'{name}, 3 seeds')
        ms = [n for n in LEVEL_SEEDS]
        ax.plot([math.log2(n) for n in ms], [many[(structure, n)][0] for n in ms], linestyle='none', marker='o',
                markersize=7, markerfacecolor='none', markeredgecolor=color, markeredgewidth=1.0,
                label=f'{name}, 30-200 seeds')
        fine = [2 ** (x / 10) for x in range(95, 215)]
        ax.plot([math.log2(n) for n in fine], [expected_steps(n, p, CAP[structure]) for n in fine],
                color=color, linewidth=0.9, alpha=0.7, label=f'{name}, exact (2)')
        ax.plot([math.log2(n) for n in fine], [pugh_bound(n, p) for n in fine], color=color, linewidth=0.9,
                linestyle=':', label=f'{name}, bound')
    ax.set_xlabel('log2 N', fontsize=8)
    ax.set_ylabel('comparisons per search', fontsize=8)
    ax.set_ylim(0, 48)  # room for the legend below the lines
    ax.legend(frameon=False, fontsize=6.3, loc='lower right', ncol=2, columnspacing=0.8, handlelength=1.6)
    setup_axis(ax, 'search cost (random build, keys present)')
    ax = axes[1]
    for structure in ('skip2', 'skip4'):
        config = (structure, 'random')
        per_node = {}
        for r in rows:
            if (r['structure'], r['kind']) == config:
                per_node.setdefault(r['n'], []).append(r['pointers'] / r['nodes'])
        d = [{'v': statistics.mean(per_node[n]), 'lo': min(per_node[n]), 'hi': max(per_node[n])} for n in SIZES]
        errorbar(ax, SIZES, d, 'v', 'lo', 'hi', config, label=LABELS[config] + ', measured')
        ax.axhline(1 / (1 - P[structure]), color=STYLE[config][0], linewidth=0.9, linestyle=':',
                   label=f'1/(1-p) = {1 / (1 - P[structure]):.3g}')
    ax.set_xscale('log')
    ax.set_xticks((1000, 10000, 100000, 1000000))
    ax.set_xticklabels([short(v) for v in (1000, 10000, 100000, 1000000)])
    ax.set_xlabel('number of keys N', fontsize=8)
    ax.set_ylabel('forward pointers per node', fontsize=8)
    ax.legend(frameon=False, fontsize=6.5, loc='center right')
    setup_axis(ax, 'space')
    fig.tight_layout()
    save(fig, 'steps', plt)


def plot_list(data, rows, plt):
    """Search time of all structures on log-log axes, and the time of one comparison."""
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.9))
    ax = axes[0]
    for config in (('skip2', 'random'), ('skip4', 'random'), ('set', 'random'), ('list', 'random')):
        xs = [n for n in SIZES if config + (n, 'search-hit') in data]
        errorbar(ax, xs, [data[config + (n, 'search-hit')] for n in xs], 'time', 'tmin', 'tmax', config)
    ax.set_yscale('log')
    ax.set_ylabel('time per search (ns)', fontsize=8)
    ax.legend(frameon=False, fontsize=7, loc='lower right')  # the list line runs through the upper left
    setup_axis(ax, 'search for present keys (log-log)')
    ax = axes[1]
    for config in (('skip2', 'random'), ('skip2', 'sorted'), ('skip4', 'random'), ('list', 'random')):
        per = {}
        for r in rows:
            if (r['structure'], r['kind']) == config:
                ph = r['phases']['search-hit']
                per.setdefault(r['n'], []).append(ph['median_ns'] / ph['steps'])
        xs = [n for n in SIZES if n in per]
        d = [{'v': statistics.median(per[n]), 'lo': min(per[n]), 'hi': max(per[n])} for n in xs]
        errorbar(ax, xs, d, 'v', 'lo', 'hi', config)
    ax.set_ylabel('time per comparison (ns)', fontsize=8)
    ax.legend(frameon=False, fontsize=7, loc='upper left')
    setup_axis(ax, 'search time / comparisons')
    for ax in axes:
        ax.set_xscale('log')
        ax.set_xticks((1000, 10000, 100000, 1000000))
        ax.set_xticklabels([short(v) for v in (1000, 10000, 100000, 1000000)])
        ax.set_xlabel('number of keys N', fontsize=8)
    fig.tight_layout()
    save(fig, 'list', plt)


def plot_example(plt):
    """Draw a small skip list printed by code/main.cpp, with the search path for key 17."""
    from matplotlib.patches import FancyArrowPatch, Rectangle
    keys, target, seed = (3, 6, 7, 9, 12, 17, 19, 21, 25, 26), 17, 7
    text = ''.join(f'I {k}\n' for k in keys) + 'P\n'
    out = subprocess.run([str(ROOT / 'build/skiplist'), '2', str(seed)], input=text, capture_output=True,
                         text=True, check=True).stdout.split('\n')[len(keys):]
    top = int(out[0].split()[3])
    rows = {int(line.split(':')[0]): list(map(int, line.split(':')[1].split())) for line in out[1:] if line}
    height = {k: max(level for level, row in rows.items() if k in row) for k in keys}
    x_of = {k: i + 1 for i, k in enumerate(keys)}
    x_of['head'], x_of['nil'] = 0, len(keys) + 1
    # the search path: on each level from the top, move right while the next key is smaller than the target
    path_boxes, path_moves, path_downs, node = {('head', top)}, set(), [], 'head'
    for level in range(top, 0, -1):
        path_boxes.add((node, level))
        if level < top:
            path_downs.append((node, level))
        row = rows[level]
        i = row.index(node) + 1 if node != 'head' else 0
        while i < len(row) and row[i] < target:
            path_moves.add((node, row[i], level))
            node = row[i]
            path_boxes.add((node, level))
            i += 1
    blue, orange, grey = STYLE[('skip2', 'random')][0], STYLE[('set', 'random')][0], '#52514e'
    fig, ax = plt.subplots(figsize=(6.4, 2.4))
    size = 0.56
    columns = [('head', top)] + [(k, height[k]) for k in keys]
    for name, h in columns:
        for level in range(1, h + 1):
            on_path = (name, level) in path_boxes
            ax.add_patch(Rectangle((x_of[name] - size / 2, level - size / 2), size, size,
                                   facecolor=orange if on_path else '#ffffff', edgecolor=grey, linewidth=0.8,
                                   alpha=0.85 if on_path else 1))
        label = 'head' if name == 'head' else str(name)
        ax.text(x_of[name], 0.25, label, ha='center', va='center', fontsize=8,
                fontweight='bold' if name == target else 'normal')
    ax.text(x_of['nil'], 0.25, 'NIL', ha='center', va='center', fontsize=8, color=grey)
    for level in range(1, top + 1):
        chain = ['head'] + rows[level] + ['nil']
        for a, b in zip(chain, chain[1:]):
            taken = (a, b, level) in path_moves
            ax.add_patch(FancyArrowPatch((x_of[a] + size / 2, level), (x_of[b] - size / 2 if b != 'nil' else
                                         x_of[b] - 0.25, level), arrowstyle='-|>', mutation_scale=7,
                                         color=orange if taken else blue, linewidth=1.6 if taken else 0.8))
    for name, level in path_downs:  # the search drops one level at this node
        ax.add_patch(FancyArrowPatch((x_of[name], level + 1 - size / 2), (x_of[name], level + size / 2),
                                     arrowstyle='-|>', mutation_scale=7, color=orange, linewidth=1.6))
    ax.add_patch(Rectangle((x_of[target] - size / 2, 1 - size / 2), size, size, facecolor='none',
                           edgecolor=orange, linewidth=1.8))  # the search ends here: 17 is found
    ax.set_xlim(-0.6, len(keys) + 1.6)
    ax.set_ylim(-0.1, top + 0.6)
    ax.set_yticks(range(1, top + 1))
    ax.set_yticklabels([f'level {k}' for k in range(1, top + 1)])
    ax.tick_params(labelsize=7, length=0)
    ax.set_xticks([])
    for side in ('top', 'right', 'bottom', 'left'):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    save(fig, 'example', plt)


def save(fig, name, plt):
    """Write one figure as PNG and PDF into figures/."""
    (ROOT / 'figures').mkdir(exist_ok=True)
    for suffix in ('png', 'pdf'):
        fig.savefig(ROOT / f'figures/{name}.{suffix}', dpi=200)
    plt.close(fig)


def tables(data, rows, many):
    """Print the numbers used in the report tables."""
    print('\ncomparisons per search, many level seeds: mean (standard error, seeds); exact expectation')
    for (structure, n), (mean, se, count) in many.items():
        print(f'{structure} n={n}: {mean:.2f} ({se:.2f}, {count}); exact {expected_steps(n, P[structure], CAP[structure]):.2f}')
    cols = (1000, 10000, 100000, 1000000, 2000000)
    print('\ntime per operation (ns), median over 3 seeds (min-max)')
    for structure, kind in CONFIGS:
        names = ('mixed',) if kind == 'mixed' else PHASES
        for phase in names:
            cells = []
            for n in cols:
                v = data.get((structure, kind, n, phase))
                cells.append(f"{v['time']:.3g} ({v['tmin']:.3g}-{v['tmax']:.3g})" if v else '-')
            print(f'| {structure} {kind} | {phase} | ' + ' | '.join(cells) + ' |')
    print('\ncomparisons per operation, mean over 3 seeds (min-max); exact expectation; Pugh bound')
    for structure, kind in CONFIGS:
        if structure == 'set':
            continue
        names = ('mixed',) if kind == 'mixed' else PHASES
        for phase in names:
            cells = []
            for n in cols:
                v = data.get((structure, kind, n, phase))
                cells.append(f"{v['steps']:.2f} ({v['smin']:.2f}-{v['smax']:.2f})" if v else '-')
            print(f'| {structure} {kind} | {phase} | ' + ' | '.join(cells) + ' |')
    for structure in ('skip2', 'skip4'):
        print(f'| {structure} | exact | ' + ' | '.join(f'{expected_steps(n, P[structure], CAP[structure]):.2f}'
                                                     for n in cols) + ' |')
        print(f'| {structure} | bound | ' + ' | '.join(f'{pugh_bound(n, P[structure]):.2f}' for n in cols) + ' |')
        print(f'| {structure} | 2log2N | ' + ' | '.join(f'{2 * math.log2(n):.2f}' for n in cols) + ' |')
    print('\nshape after the build: pointers per node, top level (mean, min-max over seeds); log_{1/p} N')
    for structure, kind in CONFIGS:
        if not structure.startswith('skip'):
            continue
        cells = []
        for n in cols:
            rs = [r for r in rows if (r['structure'], r['kind'], r['n']) == (structure, kind, n)]
            ppn = [r['pointers'] / r['nodes'] for r in rs]
            tops = [r['top'] for r in rs]
            cells.append(f'{statistics.mean(ppn):.4f} top {min(tops)}-{max(tops)} '
                         f'(log {math.log(n) / math.log(1 / P[structure]):.1f})')
        print(f'| {structure} {kind} | ' + ' | '.join(cells) + ' |')
    print('\ngrowth of skip2 random search-hit time and steps')
    for a, b in zip(SIZES, SIZES[1:]):
        ta, tb = data[('skip2', 'random', a, 'search-hit')], data[('skip2', 'random', b, 'search-hit')]
        print(f'{a}->{b}: time x{tb["time"] / ta["time"]:.2f}, steps +{tb["steps"] - ta["steps"]:.2f}, '
              f'log2 ratio {math.log2(b / a):.2f}')


def main():
    """Run the experiments (or load them), then draw the figures and print the tables."""
    parser = argparse.ArgumentParser()
    parser.add_argument('--plot-only', action='store_true', help='redraw from data/*.json')
    parser.add_argument('--steps-only', action='store_true',
                        help='run only experiment 2 (comparisons with many seeds), keep the timing data')
    args = parser.parse_args()
    DATA.mkdir(exist_ok=True)
    if args.plot_only or args.steps_only:
        rows = json.loads((DATA / 'results.json').read_text())
    else:
        rows = run_all()
        (DATA / 'results.json').write_text(json.dumps(rows, indent=1) + '\n')
    if args.plot_only:
        step_rows = json.loads((DATA / 'steps.json').read_text())
    else:
        step_rows = run_steps()
        (DATA / 'steps.json').write_text(json.dumps(step_rows, indent=1) + '\n')
    many = steps_summary(step_rows)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    data = summary(rows)
    plot_time(data, plt)
    plot_steps(data, rows, many, plt)
    plot_list(data, rows, plt)
    plot_example(plt)
    tables(data, rows, many)


if __name__ == '__main__':
    main()
