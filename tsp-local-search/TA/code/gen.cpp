// Test data generator. Usage: ./gen n uniform|cluster|grid seed
// Prints "n", then n lines "x y" with integer coordinates in [0, 10000].
// grid puts the cities on a grid with spacing 100 (n must be even and fit in the square),
// so the best tour is exactly 100n.
// The same arguments give the same data with any compiler.

#include <climits>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>
#include <utility>
#include <vector>
using namespace std;

typedef long long ll;
typedef unsigned long long ull;

const ll SIDE = 10000;         // all cities lie in the square [0, SIDE] x [0, SIDE]
const ll MAX_N = 2000;         // same limit as the solver
const ll CITIES_PER_CLUSTER = 50;
const ll CLUSTER_RADIUS = 400; // a city is at most this far from its center in x and in y
const ll GRID_STEP = 100;      // distance between neighbouring grid cities

// random integer in [lo, hi]; we do not use uniform_int_distribution,
// because GCC and Clang give different numbers with it for the same seed
ll uniform(mt19937_64 &rng, ll lo, ll hi) {
    ull range = (ull)(hi - lo) + 1;
    ull limit = ULLONG_MAX - ULLONG_MAX % range;  // a multiple of range
    ull v = rng();
    while (v >= limit) v = rng();  // drop the few values that would make small results more likely
    return lo + (ll)(v % range);
}

// keep a coordinate inside the square
ll clamp_side(ll v) {
    return v < 0 ? 0 : (v > SIDE ? SIDE : v);
}

// choose rows x cols = n with one even side, as close to a square as possible and inside the
// square [0, SIDE]^2; return false if none
bool grid_shape(ll n, ll &rows, ll &cols) {
    for (rows = 1; (rows + 1) * (rows + 1) <= n; rows++) {}
    for (; rows >= 2; rows--) {
        cols = n / rows;
        if ((cols - 1) * GRID_STEP > SIDE) return false;  // fewer rows only make cols larger
        if (n % rows == 0 && (rows % 2 == 0 || cols % 2 == 0)) return true;
    }
    return false;
}

// print n cities of the given type
int main(int argc, char **argv) {
    if (argc != 4) {
        cerr << "usage: gen n uniform|cluster|grid seed\n";
        return 1;
    }
    ll n = atoll(argv[1]);
    string type = argv[2];
    mt19937_64 rng(strtoull(argv[3], nullptr, 10));
    if (n < 1 || n > MAX_N || (type != "uniform" && type != "cluster" && type != "grid")) {
        cerr << "bad arguments\n";
        return 1;
    }
    vector<pair<ll, ll>> city;
    if (type == "uniform") {
        for (ll i = 0; i < n; i++) {
            ll x = uniform(rng, 0, SIDE);
            ll y = uniform(rng, 0, SIDE);
            city.push_back({x, y});
        }
    } else if (type == "cluster") {
        ll k = n / CITIES_PER_CLUSTER + 2;  // number of clusters
        vector<pair<ll, ll>> center;
        for (ll c = 0; c < k; c++) {
            ll x = uniform(rng, CLUSTER_RADIUS, SIDE - CLUSTER_RADIUS);
            ll y = uniform(rng, CLUSTER_RADIUS, SIDE - CLUSTER_RADIUS);
            center.push_back({x, y});
        }
        for (ll i = 0; i < n; i++) {
            pair<ll, ll> c = center[uniform(rng, 0, k - 1)];
            // the mean of two random offsets is more likely to be near the center;
            // one call per line, so every compiler draws the numbers in the same order
            ll dx = uniform(rng, -CLUSTER_RADIUS, CLUSTER_RADIUS);
            dx = (dx + uniform(rng, -CLUSTER_RADIUS, CLUSTER_RADIUS)) / 2;
            ll dy = uniform(rng, -CLUSTER_RADIUS, CLUSTER_RADIUS);
            dy = (dy + uniform(rng, -CLUSTER_RADIUS, CLUSTER_RADIUS)) / 2;
            city.push_back({clamp_side(c.first + dx), clamp_side(c.second + dy)});
        }
    } else {
        ll rows, cols;
        if (!grid_shape(n, rows, cols)) {
            cerr << "grid needs n = rows * cols with rows, cols >= 2, one of them even, and cols <= 101\n";
            return 1;
        }
        for (ll r = 0; r < rows; r++)
            for (ll c = 0; c < cols; c++) city.push_back({c * GRID_STEP, r * GRID_STEP});
        for (ll i = n - 1; i > 0; i--) swap(city[i], city[uniform(rng, 0, i)]);  // hide the grid order
    }
    cout << n << '\n';
    for (const auto &c : city) cout << c.first << ' ' << c.second << '\n';
    return 0;
}
