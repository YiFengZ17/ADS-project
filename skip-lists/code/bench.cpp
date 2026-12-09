// Performance test program. Usage: ./bench skip2|skip4|set|list RUNS [SEED] < operations
// Reads an operation file from gen.cpp, runs its build phase once, then replays the other phases
// once as warmup and RUNS more times. Prints one line per phase: name, count, median/min/max ns
// per operation, comparisons per operation and successful operations (see the README).

#include <algorithm>
#include <charconv>
#include <chrono>
#include <iostream>
#include <set>
#include <string>
#include <vector>
#include "skiplist.h"
using namespace std;

const double MIN_RUN_MS = 2.0;  // a replay shorter than this is repeated, and the times are averaged
const int MAX_REPEAT = 10000;   // upper limit on the repeats of one short replay

// one operation: 'I' insert, 'D' delete, 'S' search
struct Command {
    char op;
    Key key;
};

// a group of operations that is timed as a whole, started by a line "# name" in the file
struct Phase {
    string name;
    vector<Command> ops;
};

// std::set (a red-black tree in common libraries) as the balanced tree baseline; it does not count steps
struct SetBaseline {
    long long steps = 0;
    set<Key> keys;

    // the same three operations as the skip list, each O(log N) in the worst case
    bool insert(Key k) { return keys.insert(k).second; }
    bool remove(Key k) { return keys.erase(k) > 0; }
    bool search(Key k) { return keys.count(k) > 0; }
};

// a sorted singly linked list: a skip list with only the bottom level, so each operation is O(N)
struct SortedList {
    struct Item {
        Key key;
        Item *next;
    };
    long long steps = 0;
    Item head{0, nullptr};  // header item, its key is never used

    // free all items
    ~SortedList() {
        while (head.next) {
            Item *x = head.next;
            head.next = x->next;
            delete x;
        }
    }

    // the last item whose key is < k (maybe the header); counts one comparison per item checked
    Item *before(Key k) {
        Item *x = &head;
        while (true) {
            steps++;
            if (!x->next || x->next->key >= k) return x;
            x = x->next;
        }
    }

    // true if k is in the list
    bool search(Key k) {
        Item *x = before(k)->next;
        return x && x->key == k;
    }

    // put k after the last smaller key; false if it is already there
    bool insert(Key k) {
        Item *x = before(k);
        if (x->next && x->next->key == k) return false;
        x->next = new Item{k, x->next};
        return true;
    }

    // unlink and free the item with key k; false if there is none
    bool remove(Key k) {
        Item *x = before(k);
        Item *y = x->next;
        if (!y || y->key != k) return false;
        x->next = y->next;
        delete y;
        return true;
    }
};

// what one replay of the timed phases measured
struct Replay {
    vector<double> ms;        // time of each phase
    vector<long long> hits;   // successful operations in each phase
    vector<long long> steps;  // comparisons in each phase
};

// describe a skip list: "nodes pointers top_level"; the baselines have no levels
string shape_of(const SkipList &s) {
    return to_string(s.size()) + ' ' + to_string(s.pointer_count()) + ' ' + to_string(s.top_level());
}
string shape_of(const SetBaseline &) { return ""; }
string shape_of(const SortedList &) { return ""; }

// run the operations of one phase and count the successful ones
template <class S>
long long run_phase(S &s, const Phase &phase) {
    long long hits = 0;
    for (const Command &c : phase.ops) {
        if (c.op == 'I') hits += s.insert(c.key);
        else if (c.op == 'D') hits += s.remove(c.key);
        else hits += s.search(c.key);
    }
    return hits;
}

// replay the timed phases (all but the build phase) once; only the operations are inside the timer
template <class S>
Replay replay(S &s, const vector<Phase> &phases) {
    typedef chrono::steady_clock clock;
    Replay r;
    for (size_t i = 1; i < phases.size(); i++) {
        long long steps_before = s.steps;
        auto start = clock::now();
        long long hits = run_phase(s, phases[i]);
        r.ms.push_back(chrono::duration<double, milli>(clock::now() - start).count());
        r.hits.push_back(hits);
        r.steps.push_back(s.steps - steps_before);
    }
    return r;
}

// build once, warm up once, then measure `runs` replays and print the median, min and max of every phase
template <class S>
void measure(S &s, const vector<Phase> &phases, int runs) {
    typedef chrono::steady_clock clock;
    run_phase(s, phases[0]);  // the build phase is not timed
    string shape = shape_of(s);
    auto start = clock::now();
    Replay first = replay(s, phases);  // warmup; also gives the hits and comparisons we print
    double once = chrono::duration<double, milli>(clock::now() - start).count();
    int repeat = 1;
    if (once < MIN_RUN_MS) repeat = (int)min((double)MAX_REPEAT, MIN_RUN_MS / max(once, 1e-6)) + 1;
    size_t timed = phases.size() - 1;
    vector<vector<double>> times(timed);  // times[phase][run], ns per operation
    for (int run = 0; run < runs; run++) {
        vector<double> total(timed, 0);
        for (int k = 0; k < repeat; k++) {
            Replay r = replay(s, phases);
            for (size_t i = 0; i < timed; i++) total[i] += r.ms[i];
        }
        for (size_t i = 0; i < timed; i++) {
            double ops = max((size_t)1, phases[i + 1].ops.size());
            times[i].push_back(total[i] / repeat / ops * 1e6);
        }
    }
    if (!shape.empty()) cout << "shape " << shape << '\n';
    for (size_t i = 0; i < timed; i++) {
        vector<double> &t = times[i];
        sort(t.begin(), t.end());
        double median = runs % 2 ? t[runs / 2] : (t[runs / 2 - 1] + t[runs / 2]) / 2;
        const Phase &phase = phases[i + 1];
        cout << "phase " << phase.name << ' ' << phase.ops.size() << ' ' << median << ' ' << t.front() << ' '
             << t.back() << ' ';
        if (first.steps[i] > 0) cout << (double)first.steps[i] / max((size_t)1, phase.ops.size());
        else cout << '-';  // std::set does not count
        cout << ' ' << first.hits[i] << '\n';
    }
}

// read a whole token as a number; false if it is not a number or does not fit
template <typename T>
bool parse_number(const string &token, T &value) {
    const char *end = token.data() + token.size();
    auto result = from_chars(token.data(), end, value);
    return result.ec == errc() && result.ptr == end;
}

// read the operation file; a line "# name" starts a new phase, and the first phase must be "# build"
bool read_phases(istream &in, vector<Phase> &phases) {
    string line;
    while (getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line.empty()) continue;
        if (line[0] == '#') {
            size_t start = line.find_first_not_of(" \t", 1);
            phases.push_back({start == string::npos ? "unnamed" : line.substr(start), {}});
            continue;
        }
        size_t space = line.find(' ');
        Key key;
        if (space != 1 || (line[0] != 'I' && line[0] != 'D' && line[0] != 'S') ||
            !parse_number(line.substr(2), key))
            return false;
        if (phases.empty()) phases.push_back({"all", {}});
        phases.back().ops.push_back({line[0], key});
    }
    return phases.size() >= 2 && phases[0].name == "build";
}

// read the arguments and the operations, then measure the chosen structure
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string name = argc >= 2 ? argv[1] : "";
    int runs = 0;
    unsigned long long seed = 1;
    bool good = (argc == 3 || argc == 4) && parse_number(string(argv[2]), runs) && runs >= 1 &&
                (argc == 3 || parse_number(string(argv[3]), seed)) &&
                (name == "skip2" || name == "skip4" || name == "set" || name == "list");
    if (!good) {
        cerr << "usage: bench skip2|skip4|set|list RUNS [SEED] < operations\n";
        return 1;
    }
    vector<Phase> phases;
    if (!read_phases(cin, phases)) {
        cerr << "bad input: every line must be 'I key', 'D key', 'S key' or '# phase name'\n";
        return 1;
    }
    if (name == "skip2" || name == "skip4") {
        SkipList s(name == "skip2" ? 1 : 2, seed);  // p = 1/2 or 1/4
        measure(s, phases, runs);
    } else if (name == "set") {
        SetBaseline s;
        measure(s, phases, runs);
    } else {
        SortedList s;
        measure(s, phases, runs);
    }
    return 0;
}
