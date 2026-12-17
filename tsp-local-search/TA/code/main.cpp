#include <algorithm>
#include <chrono>
#include <climits>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;

typedef long long ll;
typedef unsigned long long ull;

const int MAX_N = 2000;                // largest number of cities; the distance table has n * n entries
const ll MAX_COORD = 1000000000;       // largest absolute value of a coordinate
const double EPS = 1e-9;               // a move must save more than this to count as an improvement
const double REL_EPS = 1e-14;          // ... and more than this times its four edges, to beat rounding errors
const ll DEFAULT_FACTOR = 50;          // SA tries FACTOR * n * n random moves by default
const ll MAX_FACTOR = 1000000;         // keeps FACTOR * n * n far below the range of long long
const int T0_SAMPLES = 1000;           // random moves used to choose the starting temperature
const double START_ACCEPT = 0.5;       // at the start, an average uphill move is accepted with this chance
const double END_RATIO = 1e-3;         // the final temperature is END_RATIO times the starting one
const double TRACE_GROWTH = 1.05;      // trace points are spread evenly on a log scale of the move count

// the cities and the distance between every pair of them
struct Instance {
    int n;
    vector<ll> x, y;
    vector<double> d;  // d[a * n + b] is the distance from city a to city b

    double dist(int a, int b) const { return d[(size_t)a * n + b]; }
};

// what one run returns: the tour and a few numbers that describe the search
struct Result {
    vector<int> tour;  // cities in visiting order; the tour goes back from the last one to the first
    ll evals = 0;      // number of moves whose change in length was computed
    ll accepted = 0;   // number of moves that were applied to the tour
    ll found_at = 0;   // value of evals when the returned tour was reached
};

// optional record of (moves tried, current length, best length) during one run
struct Trace {
    bool on = false;
    double next = 1;
    vector<ll> evals;
    vector<double> current, best;

    // remember a point if the move count passed the next checkpoint
    void note(ll e, double cur, double bst) {
        if (!on || e < next) return;
        evals.push_back(e);
        current.push_back(cur);
        best.push_back(bst);
        while (next <= e) next = max(next + 1, next * TRACE_GROWTH);
    }

    // always remember the last point of a run
    void finish(ll e, double cur, double bst) {
        if (!on) return;
        evals.push_back(e);
        current.push_back(cur);
        best.push_back(bst);
    }
};

// random integer in [0, n); we do not use uniform_int_distribution,
// because GCC and Clang give different numbers with it for the same seed
ull below(mt19937_64 &rng, ull n) {
    ull limit = ULLONG_MAX - ULLONG_MAX % n;  // a multiple of n
    ull v = rng();
    while (v >= limit) v = rng();  // drop the few values that would make small results more likely
    return v % n;
}

// random real number in [0, 1) made from the top 53 bits
double unit(mt19937_64 &rng) {
    return (double)(rng() >> 11) * (1.0 / 9007199254740992.0);
}

// total length of a closed tour
double tour_length(const Instance &in, const vector<int> &t) {
    double len = 0;
    for (int i = 0; i < in.n; i++) len += in.dist(t[i], t[(i + 1) % in.n]);
    return len;
}

// a tour in random order (Fisher-Yates shuffle)
vector<int> random_tour(int n, mt19937_64 &rng) {
    vector<int> t(n);
    for (int i = 0; i < n; i++) t[i] = i;
    for (int i = n - 1; i > 0; i--) swap(t[i], t[below(rng, i + 1)]);
    return t;
}

// change in length if we cut edges (t[i], t[i+1]) and (t[j], t[j+1]) and reconnect them as
// (t[i], t[j]) and (t[i+1], t[j+1]); this is the 2-opt move (i, j) with i < j
double move_delta(const Instance &in, const vector<int> &t, int i, int j) {
    int a = t[i], b = t[i + 1], c = t[j], e = t[(j + 1) % in.n];
    return in.dist(a, c) + in.dist(b, e) - in.dist(a, b) - in.dist(c, e);
}

// true if the move (i, j) with change `delta` makes the tour shorter; with coordinates near 1e9 the
// rounding error of delta is larger than EPS, so the bar grows with the length of the four edges
bool improves(const Instance &in, const vector<int> &t, int i, int j, double delta) {
    int a = t[i], b = t[i + 1], c = t[j], e = t[(j + 1) % in.n];
    double edges = in.dist(a, c) + in.dist(b, e) + in.dist(a, b) + in.dist(c, e);
    return delta < -max(EPS, REL_EPS * edges);
}

// apply the 2-opt move (i, j): reverse the path t[i+1..j], or the other part of the cycle
// if that one is shorter; both give the same new tour
void apply_move(vector<int> &t, int i, int j) {
    int n = (int)t.size();
    int inner = j - i;
    if (inner <= n - inner) {
        reverse(t.begin() + i + 1, t.begin() + j + 1);
        return;
    }
    int l = (j + 1) % n, r = i;  // reverse t[j+1..n-1] + t[0..i], going around the end
    for (int k = 0; k < (n - inner) / 2; k++) {
        swap(t[l], t[r]);
        l = (l + 1) % n;
        r = (r + n - 1) % n;
    }
}

// a move is useless if it reverses one city or the whole tour except one city
bool trivial_move(int n, int i, int j) {
    return j == i + 1 || (i == 0 && j == n - 1);
}

// true if no 2-opt move can make the tour shorter
bool is_local_optimum(const Instance &in, const vector<int> &t) {
    for (int i = 0; i + 2 < in.n; i++)
        for (int j = i + 2; j < in.n; j++)
            if (!trivial_move(in.n, i, j) && improves(in, t, i, j, move_delta(in, t, i, j))) return false;
    return true;
}

// hill climbing from tour t: scan the moves (i, j) in order and apply the first one that makes the
// tour shorter; stop when a whole scan finds nothing (a local optimum) or after `budget` evaluations
void climb(const Instance &in, vector<int> &t, Result &res, ll budget, double best_before, Trace &trace) {
    int n = in.n;
    double len = tour_length(in, t);
    bool improved = true;
    while (improved) {
        improved = false;
        for (int i = 0; i + 2 < n; i++) {
            for (int j = i + 2; j < n; j++) {
                if (trivial_move(n, i, j)) continue;
                if (res.evals >= budget) return;  // out of budget: stop in the middle of a scan
                res.evals++;
                double delta = move_delta(in, t, i, j);
                if (improves(in, t, i, j, delta)) {  // first improvement: take it at once
                    apply_move(t, i, j);
                    len += delta;
                    res.accepted++;
                    improved = true;
                }
                trace.note(res.evals, len, min(len, best_before));
            }
        }
    }
}

// HC: one hill climb from a random tour, until it reaches a local optimum
Result hill_climbing(const Instance &in, mt19937_64 &rng, ll, Trace &trace) {
    Result res;
    res.tour = random_tour(in.n, rng);
    climb(in, res.tour, res, LLONG_MAX, INFINITY, trace);
    res.found_at = res.evals;
    double len = tour_length(in, res.tour);
    trace.finish(res.evals, len, len);
    return res;
}

// HC with restarts: climb again from new random tours until the same number of evaluations
// as SA is used up, and keep the best local optimum
Result hill_climbing_restart(const Instance &in, mt19937_64 &rng, ll budget, Trace &trace) {
    Result res;
    double best = INFINITY;
    while (true) {
        vector<int> t = random_tour(in.n, rng);
        climb(in, t, res, budget, best, trace);
        double len = tour_length(in, t);
        if (len < best - EPS) {
            best = len;
            res.tour = t;
            res.found_at = res.evals;
        }
        if (res.evals >= budget || in.n < 4) break;  // with n < 4 there is no move, so no budget is used
    }
    trace.finish(res.evals, best, best);
    return res;
}

// pick a random useful move (i, j) with i < j
void random_move(int n, mt19937_64 &rng, int &i, int &j) {
    do {
        i = (int)below(rng, n);
        j = (int)below(rng, n - 1);
        if (j >= i) j++;  // j is a different city from i
        if (i > j) swap(i, j);
    } while (trivial_move(n, i, j));
}

// SA: try random moves; a shorter tour is always accepted and a longer one with chance
// exp(-delta / T); T falls by the same factor after every step, from T0 to T0 * END_RATIO
Result simulated_annealing(const Instance &in, mt19937_64 &rng, ll steps, Trace &trace) {
    int n = in.n;
    Result res;
    res.tour = random_tour(n, rng);
    if (n < 4) return res;  // only one tour exists
    vector<int> &t = res.tour;
    double len = tour_length(in, t);

    // starting temperature: an average uphill move from the random tour is accepted half of the time
    double sum = 0;
    int ups = 0;
    for (int k = 0; k < T0_SAMPLES; k++) {
        int i, j;
        random_move(n, rng, i, j);
        res.evals++;
        double delta = move_delta(in, t, i, j);
        if (delta > 0) {
            sum += delta;
            ups++;
        }
    }
    double T = ups > 0 ? sum / ups / log(1 / START_ACCEPT) : 1;
    double cool = pow(END_RATIO, 1.0 / (double)steps);  // T is multiplied by this after each step

    vector<int> best_tour = t;
    double best = len;
    for (ll s = 0; s < steps; s++) {
        int i, j;
        random_move(n, rng, i, j);
        res.evals++;
        double delta = move_delta(in, t, i, j);
        if (delta <= 0 || unit(rng) < exp(-delta / T)) {  // Metropolis rule
            apply_move(t, i, j);
            len += delta;
            res.accepted++;
            if (len < best - EPS) {  // remember the best tour seen, since the current one may get worse
                best = len;
                best_tour = t;
                res.found_at = res.evals;
            }
        }
        trace.note(res.evals, len, best);
        T *= cool;
    }
    trace.finish(res.evals, len, best);
    t = best_tour;
    return res;
}

// every algorithm takes the cities, a random generator, a move budget and a trace
typedef Result (*Algorithm)(const Instance &, mt19937_64 &, ll, Trace &);

// find an algorithm by its name, or return nullptr
Algorithm find_algorithm(const string &name) {
    if (name == "hc") return hill_climbing;
    if (name == "hc-restart") return hill_climbing_restart;
    if (name == "sa") return simulated_annealing;
    return nullptr;
}

// read "n" and then n lines "x y", and fill the distance table; return false if the input is broken
bool read_input(Instance &in) {
    ll n;
    if (!(cin >> n) || n < 1 || n > MAX_N) return false;
    in.n = (int)n;
    in.x.resize(n);
    in.y.resize(n);
    for (int i = 0; i < n; i++) {
        ll x, y;
        if (!(cin >> x >> y)) return false;
        if (llabs(x) > MAX_COORD || llabs(y) > MAX_COORD) return false;
        in.x[i] = x;
        in.y[i] = y;
    }
    string extra;
    if (cin >> extra) return false;  // nothing may follow the last city
    in.d.assign((size_t)n * n, 0);
    for (int a = 0; a < n; a++) {
        for (int b = 0; b < n; b++) {
            ll dx = in.x[a] - in.x[b], dy = in.y[a] - in.y[b];
            in.d[(size_t)a * n + b] = sqrt((double)(dx * dx + dy * dy));  // the square is exact in ll
        }
    }
    return true;
}

// read a whole decimal number in [lo, hi]; return false for signs, other characters or overflow
bool parse_number(const char *s, ull lo, ull hi, ull &out) {
    if (!*s) return false;
    out = 0;
    for (; *s; s++) {
        if (*s < '0' || *s > '9') return false;
        ull digit = (ull)(*s - '0');
        if (out > (hi - digit) / 10) return false;  // out * 10 + digit would pass hi
        out = out * 10 + digit;
    }
    return out >= lo;
}

// read the input, run the chosen algorithm, and print the tour, one stats line or the trace
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Algorithm algo = argc >= 3 ? find_algorithm(argv[1]) : nullptr;
    string mode = argc >= 4 ? argv[3] : "tour";
    ull seed = 0, factor = DEFAULT_FACTOR;
    bool numbers_ok = argc >= 3 && parse_number(argv[2], 0, ULLONG_MAX, seed) &&
                      (argc < 5 || parse_number(argv[4], 1, MAX_FACTOR, factor));
    if (!algo || argc > 5 || (mode != "tour" && mode != "stats" && mode != "trace") || !numbers_ok) {
        cerr << "usage: tsp hc|hc-restart|sa SEED [tour|stats|trace [FACTOR]] < input\n";
        return 1;
    }
    string name = argv[1];
    Instance in;
    if (!read_input(in)) {
        cerr << "bad input\n";
        return 1;
    }
    mt19937_64 rng(seed);
    ll steps = (ll)factor * in.n * in.n;  // SA steps; hc-restart gets the same number of evaluations
    ll budget = steps + T0_SAMPLES;
    Trace trace;
    trace.on = mode == "trace";

    auto start = chrono::steady_clock::now();
    Result res = algo(in, rng, name == "sa" ? steps : budget, trace);
    double ms = chrono::duration<double, milli>(chrono::steady_clock::now() - start).count();

    double len = tour_length(in, res.tour);
    cout << fixed << setprecision(3);
    if (mode == "tour") {
        cout << len << '\n';
        for (int i = 0; i < in.n; i++) cout << res.tour[i] << (i + 1 < in.n ? ' ' : '\n');
    } else if (mode == "stats") {
        cout << name << ' ' << in.n << ' ' << seed << ' ' << len << ' ' << res.evals << ' ' << res.accepted
             << ' ' << res.found_at << ' ' << (is_local_optimum(in, res.tour) ? 1 : 0) << ' ' << ms << '\n';
    } else {
        for (size_t k = 0; k < trace.evals.size(); k++)
            cout << trace.evals[k] << ' ' << trace.current[k] << ' ' << trace.best[k] << '\n';
    }
    return 0;
}
