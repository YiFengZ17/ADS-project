#include <algorithm>
#include <climits>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;

typedef long long ll;

const int MAX_N = 2000;               // largest number of cities; the distance table has n * n entries
const ll MAX_COORD = 1000000;         // largest |x| or |y| we accept
const double EPS = 1e-7;              // a move must change the length by more than this to count;
                                      // rounding errors are below 1e-8 for |x|, |y| <= MAX_COORD
const double START_ACCEPT = 0.5;      // SA starts where an average uphill move is accepted with this chance
const int SAMPLE_MOVES = 1000;        // random moves used to choose the start temperature
const double DEFAULT_ALPHA = 0.95;    // SA cooling: the temperature is multiplied by alpha after each level
const ll DEFAULT_STEPS = 300;         // SA tries steps * n random moves at each temperature level
const double FROZEN_ACCEPT = 0.001;   // a level counts as frozen if less than this share of its moves
                                      // is accepted and changes the length
const int FROZEN_LEVELS = 5;          // SA stops after this many frozen levels in a row without a new best
const int MAX_LEVELS = 10000;         // safety limit on the number of temperature levels
const double DEFAULT_BUDGET_MS = 100; // time budget of hill climbing with restarts

// random numbers: the mt19937_64 engine with our own range functions,
// so the same seed gives the same numbers with any standard library
struct Random {
    mt19937_64 engine;
    explicit Random(unsigned long long seed) : engine(seed) {}

    // integer in [lo, hi]; values above the last full multiple of the range are dropped,
    // so that every result is equally likely
    ll integer(ll lo, ll hi) {
        unsigned long long range = (unsigned long long)(hi - lo) + 1;
        unsigned long long limit = ULLONG_MAX - ULLONG_MAX % range;
        unsigned long long x = engine();
        while (x >= limit) x = engine();
        return lo + (ll)(x % range);
    }

    // real number in [0, 1) made from the top 53 bits of one engine output
    double real() { return (double)(engine() >> 11) * (1.0 / 9007199254740992.0); }
};

// the cities and the table of all pairwise Euclidean distances
struct Instance {
    int n = 0;
    vector<ll> x, y;
    vector<double> table;  // table[a * n + b] is the distance between city a and city b

    double dist(int a, int b) const { return table[(size_t)a * n + b]; }
};

// one point of a convergence trace
struct TracePoint {
    double ms;      // time since the algorithm started
    ll evals;       // number of moves whose change in length was computed so far
    double current; // length of the current tour, kept up to date by adding the changes
    double best;    // shortest length seen so far
    double temp;    // SA temperature (0 for hill climbing)
    double accept;  // share of tried moves accepted (and changing the length) in the last SA level
};

// the result of one run
struct Result {
    vector<int> tour;     // the cities in visiting order
    double length = 0;    // tour length, computed again from the tour at the end
    ll evals = 0;         // moves whose change in length was computed
    ll moves = 0;         // moves that were applied (SA: only those that changed the length)
    ll restarts = 0;      // number of start tours (restart version only)
    vector<TracePoint> trace;
};

// settings from the command line
struct Options {
    string algo;
    unsigned long long seed = 1;
    double alpha = DEFAULT_ALPHA;
    ll steps = DEFAULT_STEPS;
    double budget_ms = DEFAULT_BUDGET_MS;
    int runs = 0;        // timing mode when positive
    bool trace = false;  // print a convergence trace
};

// CPU time used by this program so far, in milliseconds; we use CPU time instead of wall-clock
// time, so that other programs running on the same machine change the results less
double cpu_ms() {
    return 1000.0 * (double)clock() / CLOCKS_PER_SEC;
}

// length of a closed tour
double tour_length(const Instance &g, const vector<int> &tour) {
    double total = 0;
    for (int i = 0; i < g.n; i++) total += g.dist(tour[i], tour[(i + 1) % g.n]);
    return total;
}

// a 2-opt move (i, j) with i < j removes the edges after positions i and j and reconnects the tour
// by reversing positions i+1..j; this is the change in length, found in O(1) time
double move_delta(const Instance &g, const vector<int> &t, int i, int j) {
    int a = t[i], b = t[i + 1], c = t[j], d = t[(j + 1) % g.n];
    return g.dist(a, c) + g.dist(b, d) - g.dist(a, b) - g.dist(c, d);
}

// true if (i, j) changes the tour: j = i + 1, or i = 0 with j = n - 1, give the same tour again
bool real_move(int n, int i, int j) {
    return j - i >= 2 && !(i == 0 && j == n - 1);
}

// reverse positions i+1..j
void reverse_segment(vector<int> &t, int i, int j) {
    reverse(t.begin() + i + 1, t.begin() + j + 1);
}

// apply move (i, j) by reversing the shorter part: reversing positions j+1..i (going round the end)
// instead of i+1..j gives the same cycle, only read in the other direction
void reverse_shorter(vector<int> &t, int i, int j) {
    int n = (int)t.size();
    if (j - i <= n - (j - i)) {
        reverse_segment(t, i, j);
        return;
    }
    int left = (j + 1) % n, right = i;
    for (int k = 0; k < (n - (j - i)) / 2; k++) {
        swap(t[left], t[right]);
        left = (left + 1) % n;
        right = (right - 1 + n) % n;
    }
}

// a random tour: shuffle 0..n-1 by hand (std::shuffle differs between libraries)
vector<int> random_tour(int n, Random &rng) {
    vector<int> tour(n);
    for (int i = 0; i < n; i++) tour[i] = i;
    for (int i = n - 1; i > 0; i--) swap(tour[i], tour[rng.integer(0, i)]);
    return tour;
}

// add a trace point if tracing is on
void record(Result &r, bool on, double start, double current, double best, double temp, double accept) {
    if (on) r.trace.push_back({cpu_ms() - start, r.evals, current, best, temp, accept});
}

// hill climbing with best improvement: look at every 2-opt move, apply the one that shortens
// the tour most, and stop when no move shortens it (a 2-opt local optimum)
Result hill_climb_best(const Instance &g, vector<int> tour, bool trace) {
    Result r;
    int n = g.n;
    double start = cpu_ms();
    double length = tour_length(g, tour);
    record(r, trace, start, length, length, 0, 0);
    while (true) {
        double best = -EPS;  // only moves that shorten the tour by more than EPS are taken
        int best_i = -1, best_j = -1;
        for (int i = 0; i + 2 < n; i++) {
            int a = tour[i], b = tour[i + 1];
            double ab = g.dist(a, b);
            for (int j = i + 2; j < n; j++) {
                if (i == 0 && j == n - 1) continue;  // same tour again
                int c = tour[j], d = tour[(j + 1) % n];
                double delta = g.dist(a, c) + g.dist(b, d) - ab - g.dist(c, d);
                if (delta < best) {
                    best = delta;
                    best_i = i;
                    best_j = j;
                }
            }
        }
        if (n >= 4) r.evals += (ll)n * (n - 3) / 2;  // one full scan of the neighbourhood
        if (best_i < 0) break;  // local optimum: no move helps
        reverse_segment(tour, best_i, best_j);
        length += best;
        r.moves++;
        record(r, trace, start, length, length, 0, 0);
    }
    r.length = tour_length(g, tour);
    r.tour = tour;
    return r;
}

// first-improvement steps on the given tour until no 2-opt move shortens it; the scan goes on
// from the move after the one just applied, and ends after one full pass without any change
double first_improvement(const Instance &g, vector<int> &tour, Result &r, bool trace, double start,
                         double best_seen) {
    int n = g.n;
    double length = tour_length(g, tour);
    bool improved = true;
    while (improved) {
        improved = false;
        for (int i = 0; i + 2 < n; i++) {
            for (int j = i + 2; j < n; j++) {
                if (!real_move(n, i, j)) continue;
                double delta = move_delta(g, tour, i, j);
                r.evals++;
                if (delta < -EPS) {  // take the first move that helps
                    reverse_segment(tour, i, j);
                    length += delta;
                    r.moves++;
                    improved = true;
                    best_seen = min(best_seen, length);
                    record(r, trace, start, length, best_seen, 0, 0);
                }
            }
        }
    }
    return length;
}

// hill climbing with first improvement from one start tour
Result hill_climb_first(const Instance &g, vector<int> tour, bool trace) {
    Result r;
    double start = cpu_ms();
    double length = tour_length(g, tour);
    record(r, trace, start, length, length, 0, 0);
    first_improvement(g, tour, r, trace, start, length);
    r.length = tour_length(g, tour);
    r.tour = tour;
    return r;
}

// hill climbing with random restarts: run first-improvement hill climbing from new random tours
// until the time budget is used up, and keep the shortest local optimum; the trace gets one point per climb
Result hill_climb_restart(const Instance &g, vector<int> tour, Random &rng, double budget_ms, bool trace) {
    Result r;
    double start = cpu_ms();
    double best = tour_length(g, tour);
    record(r, trace, start, best, best, 0, 0);
    vector<int> best_tour = tour;
    while (true) {
        double length = first_improvement(g, tour, r, false, start, best);
        r.restarts++;
        if (length < best - EPS) {
            best = length;
            best_tour = tour;
        }
        record(r, trace, start, length, best, 0, 0);
        if (cpu_ms() - start >= budget_ms) break;  // always finish at least one climb
        tour = random_tour(g.n, rng);
    }
    r.length = tour_length(g, best_tour);
    r.tour = best_tour;
    return r;
}

// pick a random 2-opt move (i, j) with i < j that changes the tour; needs n >= 4
void random_move(int n, Random &rng, int &i, int &j) {
    do {
        i = (int)rng.integer(0, n - 1);
        j = (int)rng.integer(0, n - 1);
        if (i > j) swap(i, j);
    } while (!real_move(n, i, j));
}

// start temperature: the average uphill change of some random moves on the start tour,
// scaled so that such a move is accepted with probability START_ACCEPT
double start_temperature(const Instance &g, const vector<int> &tour, Random &rng) {
    double sum = 0;
    int uphill = 0;
    for (int k = 0; k < SAMPLE_MOVES; k++) {
        int i, j;
        random_move(g.n, rng, i, j);
        double delta = move_delta(g, tour, i, j);
        if (delta > 0) {
            sum += delta;
            uphill++;
        }
    }
    if (uphill == 0 || sum == 0) return EPS;  // e.g. all cities at one point: nothing to climb
    return -(sum / uphill) / log(START_ACCEPT);
}

// simulated annealing: try one random 2-opt move at a time; a shorter tour is always accepted and
// a longer one with probability exp(-delta / T); T falls by the factor alpha after each level of
// steps * n moves, and the run stops when FROZEN_LEVELS levels in a row accept almost no move
// that changes the length and find no new best tour
Result anneal(const Instance &g, vector<int> tour, Random &rng, double alpha, ll steps, bool trace) {
    Result r;
    int n = g.n;
    double start = cpu_ms();
    double length = tour_length(g, tour);
    double best = length;
    vector<int> best_tour = tour;
    record(r, trace, start, length, best, 0, 0);
    if (n < 4) {  // no move changes a tour of 3 or fewer cities
        r.length = length;
        r.tour = tour;
        return r;
    }
    double temp = start_temperature(g, tour, rng);
    ll level_moves = steps * n;
    int frozen = 0;
    for (int level = 0; level < MAX_LEVELS && frozen < FROZEN_LEVELS; level++) {
        ll changed = 0;  // accepted moves that changed the length
        bool new_best = false;
        for (ll k = 0; k < level_moves; k++) {
            int i, j;
            random_move(n, rng, i, j);
            double delta = move_delta(g, tour, i, j);
            r.evals++;
            // Metropolis rule: downhill always, uphill with probability exp(-delta / T)
            if (delta <= 0 || rng.real() < exp(-delta / temp)) {
                reverse_shorter(tour, i, j);
                length += delta;
                if (fabs(delta) > EPS) changed++;  // moves of length 0 (common on a grid) do not count
                if (length < best - EPS) {
                    best = length;
                    best_tour = tour;
                    new_best = true;
                }
            }
        }
        r.moves += changed;
        double share = (double)changed / level_moves;
        record(r, trace, start, length, best, temp, share);
        if (share < FROZEN_ACCEPT && !new_best) frozen++;
        else frozen = 0;
        temp *= alpha;
    }
    r.length = tour_length(g, best_tour);
    r.tour = best_tour;
    return r;
}

// run the chosen algorithm from the random start tour given by the seed
Result solve(const Instance &g, const Options &opt, unsigned long long seed, bool trace) {
    Random rng(seed);
    vector<int> start = random_tour(g.n, rng);  // the same start tour for every algorithm and seed
    if (opt.algo == "hc") return hill_climb_best(g, start, trace);
    if (opt.algo == "hc-first") return hill_climb_first(g, start, trace);
    if (opt.algo == "hc-restart") return hill_climb_restart(g, start, rng, opt.budget_ms, trace);
    if (opt.algo == "sa") return anneal(g, start, rng, opt.alpha, opt.steps, trace);
    Result r;  // "random": only the start tour, for checks and as a baseline
    r.tour = start;
    r.length = tour_length(g, start);
    return r;
}

// read n and then n lines "x y"; build the distance table; return false if the input is broken
bool read_input(Instance &g) {
    ll n;
    if (!(cin >> n) || n < 1 || n > MAX_N) return false;
    g.n = (int)n;
    g.x.resize(n);
    g.y.resize(n);
    for (int i = 0; i < n; i++) {
        if (!(cin >> g.x[i] >> g.y[i])) return false;
        if (llabs(g.x[i]) > MAX_COORD || llabs(g.y[i]) > MAX_COORD) return false;
    }
    string extra;
    if (cin >> extra) return false;  // nothing may follow the last city
    g.table.assign((size_t)n * n, 0);
    for (int a = 0; a < n; a++) {
        for (int b = 0; b < n; b++) {
            double dx = (double)(g.x[a] - g.x[b]), dy = (double)(g.y[a] - g.y[b]);
            g.table[(size_t)a * n + b] = sqrt(dx * dx + dy * dy);  // dx * dx + dy * dy is exact in a double
        }
    }
    return true;
}

// read a number argument; return false if it is not a number in [lo, hi]
bool parse_number(const char *text, double lo, double hi, double &value) {
    char *end;
    value = strtod(text, &end);
    return end != text && *end == '\0' && value >= lo && value <= hi;
}

// read the command line; return false on any unknown or broken argument
bool parse_options(int argc, char **argv, Options &opt) {
    if (argc < 2) return false;
    opt.algo = argv[1];
    if (opt.algo != "hc" && opt.algo != "hc-first" && opt.algo != "hc-restart" && opt.algo != "sa" &&
        opt.algo != "random")
        return false;
    for (int k = 2; k < argc; k++) {
        string flag = argv[k];
        if (flag == "--trace") {
            opt.trace = true;
            continue;
        }
        if (k + 1 >= argc) return false;
        double v;
        const char *text = argv[++k];
        if (flag == "--seed" && parse_number(text, 0, 1e15, v) && v == floor(v)) opt.seed = (unsigned long long)v;
        else if (flag == "--alpha" && parse_number(text, 0.01, 0.9999, v)) opt.alpha = v;
        else if (flag == "--steps" && parse_number(text, 1, 1e6, v) && v == floor(v)) opt.steps = (ll)v;
        else if (flag == "--budget" && parse_number(text, 0, 1e7, v)) opt.budget_ms = v;
        else if (flag == "--runs" && parse_number(text, 1, 1000, v) && v == floor(v)) opt.runs = (int)v;
        else return false;
    }
    return !(opt.trace && opt.runs > 0);
}

// timing mode: one warmup run, then `runs` runs with seeds seed, seed+1, ...; prints one line per run
// "run seed length ms evals moves restarts" and a summary line "algo n runs median_ms min_ms max_ms"
void time_runs(const Instance &g, const Options &opt) {
    solve(g, opt, opt.seed, false);  // warmup
    vector<double> times;
    cout << fixed << setprecision(6);
    for (int k = 0; k < opt.runs; k++) {
        unsigned long long seed = opt.seed + k;
        double start = cpu_ms();
        Result r = solve(g, opt, seed, false);
        double ms = cpu_ms() - start;
        times.push_back(ms);
        cout << "run " << seed << ' ' << r.length << ' ' << ms << ' ' << r.evals << ' ' << r.moves << ' '
             << r.restarts << '\n';
    }
    sort(times.begin(), times.end());
    int m = (int)times.size();
    double median = m % 2 ? times[m / 2] : (times[m / 2 - 1] + times[m / 2]) / 2;
    cout << opt.algo << ' ' << g.n << ' ' << m << ' ' << median << ' ' << times.front() << ' ' << times.back()
         << '\n';
}

// read the options and the cities, run one algorithm, and print the tour (or the timing lines)
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    Options opt;
    if (!parse_options(argc, argv, opt)) {
        cerr << "usage: tsp hc|hc-first|hc-restart|sa|random [--seed S] [--alpha A] [--steps K]"
                " [--budget MS] [--runs R | --trace] < input\n";
        return 1;
    }
    Instance g;
    if (!read_input(g)) {
        cerr << "bad input\n";
        return 1;
    }
    if (opt.runs > 0) {
        time_runs(g, opt);
        return 0;
    }
    Result r = solve(g, opt, opt.seed, opt.trace);
    cout << fixed << setprecision(6);
    for (const TracePoint &p : r.trace)
        cout << "trace " << p.ms << ' ' << p.evals << ' ' << p.current << ' ' << p.best << ' ' << p.temp << ' '
             << p.accept << '\n';
    cout << r.length << '\n';
    // print the tour starting from city 1 (cities are numbered 1..n in input order)
    int first = (int)(find(r.tour.begin(), r.tour.end(), 0) - r.tour.begin());
    for (int k = 0; k < g.n; k++) cout << r.tour[(first + k) % g.n] + 1 << (k + 1 < g.n ? ' ' : '\n');
    return 0;
}
