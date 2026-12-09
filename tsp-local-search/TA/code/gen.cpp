// Test data generator. Usage: ./gen n uniform|cluster|grid seed
// Prints n, then n lines "x y" with integer coordinates in [0, 10000].
// grid puts the cities on a k x m grid with spacing 100 (n must be even), so the best tour is exactly 100n.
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

const ll MAX_N = 2000;      // same limit as the main program
const ll SIDE = 10000;      // cities lie in the square [0, SIDE] x [0, SIDE]
const ll CLUSTERS = 5;      // number of cluster centres
const ll RADIUS = 500;      // a city is at most RADIUS away from its centre in x and in y
const ll SPACING = 100;     // distance between neighbouring grid points

// random integer in [lo, hi]; we do not use uniform_int_distribution,
// because GCC and Clang give different numbers with it for the same seed
ll uniform(mt19937_64 &rng, ll lo, ll hi) {
    unsigned long long range = (unsigned long long)(hi - lo) + 1;
    unsigned long long limit = ULLONG_MAX - ULLONG_MAX % range;  // a multiple of range
    unsigned long long x = rng();
    while (x >= limit) x = rng();  // drop the few values that would make small results more likely
    return lo + (ll)(x % range);
}

// offset in [-RADIUS, RADIUS] that is more likely near 0: the sum of two halves (a triangle shape)
ll offset(mt19937_64 &rng) {
    return uniform(rng, -RADIUS / 2, RADIUS / 2) + uniform(rng, -RADIUS / 2, RADIUS / 2);
}

// k x m grid points with spacing SPACING, k the largest divisor of n with k * k <= n
vector<pair<ll, ll>> grid_points(ll n) {
    ll k = 1;
    for (ll d = 1; d * d <= n; d++)
        if (n % d == 0) k = d;
    vector<pair<ll, ll>> points;
    for (ll r = 0; r < k; r++)
        for (ll c = 0; c < n / k; c++) points.push_back({c * SPACING, r * SPACING});
    return points;
}

// read the arguments and print one test case
int main(int argc, char **argv) {
    if (argc != 4) {
        cerr << "usage: gen n uniform|cluster|grid seed\n";
        return 1;
    }
    ll n = atoll(argv[1]);
    string type = argv[2];
    mt19937_64 rng((unsigned long long)atoll(argv[3]));
    if (n < 1 || n > MAX_N) {
        cerr << "need 1 <= n <= 2000\n";
        return 1;
    }

    vector<pair<ll, ll>> points;
    if (type == "uniform") {
        for (ll i = 0; i < n; i++) {
            ll x = uniform(rng, 0, SIDE);
            points.push_back({x, uniform(rng, 0, SIDE)});
        }
    } else if (type == "cluster") {
        vector<pair<ll, ll>> centres;
        for (ll c = 0; c < CLUSTERS; c++) {
            ll x = uniform(rng, RADIUS, SIDE - RADIUS);  // keep every cluster inside the square
            centres.push_back({x, uniform(rng, RADIUS, SIDE - RADIUS)});
        }
        for (ll i = 0; i < n; i++) {
            pair<ll, ll> c = centres[uniform(rng, 0, CLUSTERS - 1)];
            ll x = c.first + offset(rng);
            points.push_back({x, c.second + offset(rng)});
        }
    } else if (type == "grid") {
        if (n % 2 != 0) {
            cerr << "grid needs an even n\n";
            return 1;
        }
        points = grid_points(n);
        // shuffle by hand (std::shuffle also differs between libraries), so the input order is no hint
        for (ll i = n - 1; i > 0; i--) swap(points[i], points[uniform(rng, 0, i)]);
    } else {
        cerr << "unknown type " << type << "\n";
        return 1;
    }

    cout << n << '\n';
    for (auto &p : points) cout << p.first << ' ' << p.second << '\n';
    return 0;
}
