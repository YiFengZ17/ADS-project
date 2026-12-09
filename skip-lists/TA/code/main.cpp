#include <charconv>
#include <cstdlib>
#include <iostream>
#include <string>
#include <vector>
#include "skiplist.h"
using namespace std;

const int DEFAULT_INV_P = 2;  // p = 1/2 unless the first argument says 4

// one command of the input: 'I' insert, 'D' delete, 'S' search, 'P' print the levels
struct Command {
    char op;
    Key key;
};

// read a whole token as a number (a key or a seed); false if it is not a number or does not fit
template <typename T>
bool parse_number(const string &token, T &value) {
    const char *end = token.data() + token.size();
    auto result = from_chars(token.data(), end, value);
    return result.ec == errc() && result.ptr == end;
}

// split one line into tokens separated by spaces or tabs
vector<string> tokens_of(const string &line) {
    vector<string> tokens;
    size_t i = 0;
    while (i < line.size()) {
        while (i < line.size() && (line[i] == ' ' || line[i] == '\t' || line[i] == '\r')) i++;
        size_t start = i;
        while (i < line.size() && line[i] != ' ' && line[i] != '\t' && line[i] != '\r') i++;
        if (i > start) tokens.push_back(line.substr(start, i - start));
    }
    return tokens;
}

// read all commands first, so that a bad line gives an error before any output
bool read_commands(istream &in, vector<Command> &commands) {
    string line;
    while (getline(in, line)) {
        vector<string> t = tokens_of(line);
        if (t.empty() || t[0][0] == '#') continue;  // blank line or comment
        if (t[0] == "P" && t.size() == 1) {
            commands.push_back({'P', 0});
            continue;
        }
        Key key;
        if ((t[0] != "I" && t[0] != "D" && t[0] != "S") || t.size() != 2 || !parse_number(t[1], key)) return false;
        commands.push_back({t[0][0], key});
    }
    return true;
}

// print the size, the top level, and the keys linked on every level from the top down
void print_levels(const SkipList &list) {
    cout << "size " << list.size() << " levels " << list.top_level() << '\n';
    for (int i = list.top_level() - 1; i >= 0; i--) {
        cout << i + 1 << ':';
        for (Key k : list.keys_on_level(i)) cout << ' ' << k;
        cout << '\n';
    }
}

// read the arguments and commands, then run the commands and print one line per command
int main(int argc, char **argv) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string inv_p = argc >= 2 ? argv[1] : to_string(DEFAULT_INV_P);
    unsigned long long seed = 1;
    bool good_seed = argc < 3 || parse_number(string(argv[2]), seed);
    if (argc > 3 || (inv_p != "2" && inv_p != "4") || !good_seed) {
        cerr << "usage: skiplist [2|4] [SEED] < commands   (p = 1/2 or 1/4)\n";
        return 1;
    }
    vector<Command> commands;
    if (!read_commands(cin, commands)) {
        cerr << "bad input: every line must be 'I key', 'D key', 'S key' or 'P'\n";
        return 1;
    }
    SkipList list(inv_p == "2" ? 1 : 2, seed);  // 1 random bit per coin for p = 1/2, 2 bits for p = 1/4
    for (const Command &c : commands) {
        if (c.op == 'I') cout << (list.insert(c.key) ? "inserted" : "exists") << '\n';
        if (c.op == 'D') cout << (list.remove(c.key) ? "deleted" : "missing") << '\n';
        if (c.op == 'S') cout << (list.search(c.key) ? "found" : "missing") << '\n';
        if (c.op == 'P') print_levels(list);
    }
    return 0;
}
