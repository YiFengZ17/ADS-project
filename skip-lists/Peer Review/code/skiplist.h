// The skip list used by main.cpp (command driver) and bench.cpp (performance test program).
#ifndef SKIPLIST_H
#define SKIPLIST_H

#include <new>
#include <random>
#include <vector>

typedef long long Key;

const int MAX_LEVEL_BITS = 32;  // MaxLevel = 32 / (bits per coin), enough for 2^32 keys

// one node: the key, the number of forward pointers, and the pointers themselves,
// which are stored right after the node in the same memory block (as in Pugh's C code)
struct Node {
    Key key;
    int level;

    // the forward pointers next()[0 .. level-1]; next()[0] is the bottom level
    Node **next() { return reinterpret_cast<Node **>(this + 1); }
};

class SkipList {
public:
    long long steps = 0;  // key comparisons done so far; a check against the end of a level counts too

    // an empty list where a node reaches the next level with probability p = 1 / 2^bits
    explicit SkipList(int bits = 1, unsigned long long seed = 1)
        : coin_bits(bits), max_level(MAX_LEVEL_BITS / bits), rng(seed) {
        head = make_node(0, max_level);  // the header has the largest level; its key is never used
    }

    // free every node, then the header
    ~SkipList() {
        Node *x = head->next()[0];
        while (x) {
            Node *after = x->next()[0];
            free_node(x);
            x = after;
        }
        free_node(head);
    }

    SkipList(const SkipList &) = delete;
    SkipList &operator=(const SkipList &) = delete;

    // return true if the key is in the list
    bool search(Key key) {
        Node *update[MAX_LEVEL_BITS];
        Node *x = locate(key, update)->next()[0];
        return x && x->key == key;
    }

    // insert the key; return false if it is already there (keys are distinct)
    bool insert(Key key) {
        Node *update[MAX_LEVEL_BITS];
        Node *x = locate(key, update)->next()[0];
        if (x && x->key == key) return false;
        int lvl = random_level();
        if (lvl > level) {  // the new node is the first one on the levels above the old top
            for (int i = level; i < lvl; i++) update[i] = head;
            level = lvl;
        }
        x = make_node(key, lvl);
        for (int i = 0; i < lvl; i++) {  // splice the node in after update[i] on each of its levels
            x->next()[i] = update[i]->next()[i];
            update[i]->next()[i] = x;
        }
        count++;
        return true;
    }

    // delete the key; return false if it is not in the list
    bool remove(Key key) {
        Node *update[MAX_LEVEL_BITS];
        Node *x = locate(key, update)->next()[0];
        if (!x || x->key != key) return false;
        for (int i = 0; i < x->level; i++) update[i]->next()[i] = x->next()[i];  // unlink on every level
        free_node(x);
        while (level > 1 && head->next()[level - 1] == nullptr) level--;  // drop empty top levels
        count--;
        return true;
    }

    // number of keys in the list
    long long size() const { return count; }

    // the highest level in use (1 for an empty list); every search starts here
    int top_level() const { return level; }

    // the largest level a node may get
    int level_cap() const { return max_level; }

    // the keys linked on level i (0 is the bottom level), in list order
    std::vector<Key> keys_on_level(int i) const {
        std::vector<Key> keys;
        for (Node *x = head->next()[i]; x; x = x->next()[i]) keys.push_back(x->key);
        return keys;
    }

    // total number of forward pointers in all nodes except the header
    long long pointer_count() const {
        long long total = 0;
        for (Node *x = head->next()[0]; x; x = x->next()[0]) total += x->level;
        return total;
    }

private:
    Node *head;
    int level = 1;        // current top level of the list
    long long count = 0;  // number of keys
    int coin_bits;        // one coin flip uses this many random bits, so p = 1 / 2^coin_bits
    int max_level;
    std::mt19937_64 rng;  // raw output of mt19937_64 is the same with every compiler

    // walk down from the top level; update[i] becomes the last node on level i whose key is < key
    Node *locate(Key key, Node **update) {
        Node *x = head;
        for (int i = level - 1; i >= 0; i--) {
            while (true) {
                Node *y = x->next()[i];
                steps++;
                if (!y || y->key >= key) break;  // the end of a level acts as a key larger than all keys
                x = y;
            }
            update[i] = x;
        }
        return x;
    }

    // flip coins until one fails; the level is 1 plus the number of successes, at most max_level
    int random_level() {
        const unsigned long long mask = (1ULL << coin_bits) - 1;
        int lvl = 1;
        while (lvl < max_level && (rng() & mask) == 0) lvl++;  // success with probability 1 / 2^coin_bits
        return lvl;
    }

    // allocate one block for the node and its forward pointers, all set to null
    static Node *make_node(Key key, int lvl) {
        void *memory = ::operator new(sizeof(Node) + lvl * sizeof(Node *));
        Node *x = new (memory) Node{key, lvl};
        for (int i = 0; i < lvl; i++) new (x->next() + i) Node *(nullptr);
        return x;
    }

    // give the block of one node back
    static void free_node(Node *x) { ::operator delete(x); }
};

#endif
