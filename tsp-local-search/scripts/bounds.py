"""Reference values for measuring tour quality: the subtour LP (Held-Karp) lower bound, and the exact optimum for small n.

Usage: python3 scripts/bounds.py FILE [--exact]. Needs numpy and scipy (the HiGHS solver).
"""
import argparse
import sys

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, maximum_flow

NEIGHBOURS = 10    # the LP starts with the edges to the 10 nearest cities of every city
TOLERANCE = 1e-6   # an edge with reduced cost below -TOLERANCE is added to the LP
FLOW_SCALE = 10 ** 6  # the max-flow routine needs integer capacities, so x is scaled by this


def read_points(text):
    """Parse the input format (n, then n lines "x y") into an n x 2 array."""
    lines = text.split('\n')
    return np.array([list(map(int, line.split())) for line in lines[1:] if line.strip()], dtype=float)


def distances(points):
    """All pairwise Euclidean distances, computed the same way as in code/main.cpp."""
    dx = points[:, None, 0] - points[None, :, 0]
    dy = points[:, None, 1] - points[None, :, 1]
    return np.sqrt(dx * dx + dy * dy)


def violated_cuts(n, edges, x):
    """Sets S of cities with x(edges leaving S) < 2: the parts of a disconnected support graph,
    or else minimum cuts between city 0 and every other city found with max flow."""
    used = x > 1e-9
    weights = coo_matrix((x[used], (edges[used, 0], edges[used, 1])), shape=(n, n)).tocsr()
    weights = weights + weights.T
    parts, label = connected_components(weights, directed=False)
    if parts > 1:
        return [label == q for q in range(parts)]
    capacity = weights.copy()
    capacity.data = np.floor(capacity.data * FLOW_SCALE)  # rounding down only makes cuts look smaller
    capacity = capacity.astype(np.int32)
    cuts = []
    for t in range(1, n):
        flow = maximum_flow(capacity, 0, t)
        if flow.flow_value < (2 - 1e-5) * FLOW_SCALE:
            residual = capacity - flow.flow
            residual.data = np.maximum(residual.data, 0)
            residual.eliminate_zeros()
            side = np.zeros(n, bool)
            side[breadth_first_order(residual, 0, directed=True, return_predecessors=False)] = True
            if not any((side == old).all() for old in cuts):
                cuts.append(side)
    return cuts


def lower_bound(points):
    """Optimum of the subtour LP: minimise sum d_e x_e with 0 <= x_e <= 1, two units of x at every
    city and at least two units leaving every proper subset S. No tour is shorter than this value.
    Cuts are added while some are violated, and edges while some have a negative reduced cost."""
    n = len(points)
    if n <= 3:  # only one tour exists
        return sum(float(np.hypot(*(points[i] - points[(i + 1) % n]))) for i in range(n))
    D = distances(points)
    order = np.argsort(D, axis=1, kind='stable')
    edges = {(min(a, b), max(a, b)) for a in range(n) for b in order[a, 1:NEIGHBOURS + 1]}
    for a in range(n):  # the tour 0, 1, ..., n-1 keeps the first LP feasible
        edges.add((min(a, (a + 1) % n), max(a, (a + 1) % n)))
    cuts = []
    while True:
        E = np.array(sorted(edges))
        m = len(E)
        degree = csr_matrix((np.ones(2 * m), (np.concatenate([E[:, 0], E[:, 1]]), np.tile(np.arange(m), 2))),
                            shape=(n, m))
        A_ub = b_ub = None
        if cuts:
            S = np.array(cuts)
            A_ub = csr_matrix(-(S[:, E[:, 0]] != S[:, E[:, 1]]).astype(float))  # -x(cut) <= -2
            b_ub = -2 * np.ones(len(cuts))
        result = linprog(D[E[:, 0], E[:, 1]], A_ub=A_ub, b_ub=b_ub, A_eq=degree, b_eq=2 * np.ones(n),
                         bounds=(0, 1), method='highs')
        assert result.status == 0, result.message
        new = violated_cuts(n, E, result.x)
        if new:
            cuts.extend(new)
            continue
        # reduced cost of every edge under the dual values; a negative one could lower the LP
        reduced = D - result.eqlin.marginals[:, None] - result.eqlin.marginals[None, :]
        for side, z in zip(cuts, result.ineqlin.marginals if cuts else []):
            if z != 0:
                reduced += z * (side[:, None] != side[None, :])
        np.fill_diagonal(reduced, np.inf)
        add = {(int(a), int(b)) for a, b in zip(*np.nonzero(np.triu(reduced < -TOLERANCE, 1)))} - edges
        if not add:
            return float(result.fun)
        edges |= add


def optimum(points):
    """Exact shortest tour length: an integer program on all edges with the degree constraints;
    whenever the solution splits into several cycles, add a cut for each and solve again."""
    n = len(points)
    if n <= 3:
        return lower_bound(points)
    D = distances(points)
    iu, ju = np.triu_indices(n, 1)
    m = len(iu)
    degree = csr_matrix((np.ones(2 * m), (np.concatenate([iu, ju]), np.tile(np.arange(m), 2))), shape=(n, m))
    cuts = []
    while True:
        constraints = [LinearConstraint(degree, 2, 2)]
        if cuts:
            constraints.append(LinearConstraint(csr_matrix(np.array(cuts)), 2, np.inf))
        result = milp(D[iu, ju], constraints=constraints, integrality=np.ones(m), bounds=Bounds(0, 1))
        assert result.status == 0, result.message
        x = np.round(result.x) > 0.5
        parts, label = connected_components(coo_matrix((np.ones(x.sum()), (iu[x], ju[x])), shape=(n, n)),
                                             directed=False)
        if parts == 1:
            return float(result.fun)
        for q in range(parts):
            side = label == q
            cuts.append((side[iu] != side[ju]).astype(float))


def main():
    """Print the lower bound (and the optimum with --exact) for one input file."""
    parser = argparse.ArgumentParser()
    parser.add_argument('file')
    parser.add_argument('--exact', action='store_true', help='also solve exactly (only for small n)')
    args = parser.parse_args()
    points = read_points(open(args.file).read())
    print(f'{lower_bound(points):.6f}', f'{optimum(points):.6f}' if args.exact else '')


if __name__ == '__main__':
    sys.exit(main())
