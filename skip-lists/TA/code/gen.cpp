// Test data generator. Usage: ./gen N random|sorted|mixed seed
// Prints operation lines ("I key", "D key", "S key"); a line "# name" starts each phase.
// The first phase "build" inserts N keys (shuffled or increasing); the later phases are timed (see the README).
// The same arguments give the same data with any compiler.

#include <algorithm>
#include <climits>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;

typedef long long ll;

const ll MAX_N = 10000000;     // largest N we accept
const ll MAX_QUERIES = 50000;  // searches (and mixed operations) per phase, at most N
const ll UPDATE_SHARE = 10;    // an insert or delete phase has N / UPDATE_SHARE operations, at most MAX_QUERIES

// random integer in [lo, hi]; we do not use uniform_int_distribution,
// because GCC and Clang give different numbers with it for the same seed
ll uniform(mt19937_64 &rng, ll lo, ll hi) {
    unsigned long long range = (unsigned long long)(hi - lo) + 1;
    unsigned long long limit = ULLONG_MAX - ULLONG_MAX % range;  // a multiple of range
    unsigned long long x = rng();
    while (x >= limit) x = rng();  // drop the few values that would make small results more likely
    return lo + (ll)(x % range);
}

// shuffle by hand (Fisher-Yates), because std::shuffle also differs between libraries
void shuffle_keys(mt19937_64 &rng, vector<ll> &keys) {
    for (ll i = (ll)keys.size() - 1; i > 0; i--) swap(keys[i], keys[uniform(rng, 0, i)]);
}

// n keys first, first + step, first + 2 * step, ...
vector<ll> key_range(ll n, ll first, ll step) {
    vector<ll> keys(n);
    for (ll i = 0; i < n; i++) keys[i] = first + step * i;
    return keys;
}

// print one phase: its name, then one "op key" line per key
void print_phase(const string &name, char op, const vector<ll> &keys) {
    cout << "# " << name << '\n';
    for (ll k : keys) cout << op << ' ' << k << '\n';
}

// read the arguments and print one operation sequence
int main(int argc, char **argv) {
    if (argc != 4) {
        cerr << "usage: gen N random|sorted|mixed seed\n";
        return 1;
    }
    ll n = atoll(argv[1]);
    string type = argv[2];
    mt19937_64 rng((unsigned long long)atoll(argv[3]));
    if (n < 1 || n > MAX_N) {
        cerr << "need 1 <= N <= 10^7\n";
        return 1;
    }
    ll queries = min(n, MAX_QUERIES);
    ll updates = max(1LL, min(n / UPDATE_SHARE, MAX_QUERIES));
    if (type == "random" || type == "sorted") {
        vector<ll> present = key_range(n, 2, 2);  // 2, 4, ..., 2N
        vector<ll> absent = key_range(n, 1, 2);   // 1, 3, ..., 2N - 1: one absent key before each present key
        if (type == "random") shuffle_keys(rng, present);
        print_phase("build", 'I', present);
        shuffle_keys(rng, present);
        print_phase("search-hit", 'S', vector<ll>(present.begin(), present.begin() + queries));
        shuffle_keys(rng, absent);
        print_phase("search-miss", 'S', vector<ll>(absent.begin(), absent.begin() + queries));
        vector<ll> added;
        if (type == "random") {  // new odd keys in random order, then delete them in another random order
            shuffle_keys(rng, absent);
            added.assign(absent.begin(), absent.begin() + updates);
            print_phase("insert", 'I', added);
            shuffle_keys(rng, added);
        } else {  // keys larger than all others, in increasing order; then delete them in the same order
            added = key_range(updates, 2 * n + 1, 1);
            print_phase("insert", 'I', added);
        }
        print_phase("delete", 'D', added);  // the list has the same keys as after the build again
    } else if (type == "mixed") {
        vector<ll> all = key_range(2 * n, 1, 1);  // 1, 2, ..., 2N
        shuffle_keys(rng, all);
        all.resize(n);  // a random half of 1..2N, in random order
        print_phase("build", 'I', all);
        cout << "# mixed\n";
        const char ops[3] = {'I', 'D', 'S'};
        for (ll i = 0; i < queries; i++) {
            char op = ops[uniform(rng, 0, 2)];
            cout << op << ' ' << uniform(rng, 1, 2 * n) << '\n';
        }
    } else {
        cerr << "unknown type " << type << "\n";
        return 1;
    }
    return 0;
}
