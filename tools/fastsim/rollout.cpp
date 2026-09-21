// Batch rollout: read one trace-file path per line from stdin (or argv), replay
// each recorded two-seat action stream in the kag::Sim at the file's own seed,
// and print "<path> <money0> <money1>". No timing, no repetition — this is the
// screening engine's episode oracle.
//
// Part of the vendored community C++ port (see NOTICE.md in this directory);
// card CARD-FASTSIM-ROLLOUT-SEARCH-20260921 offline tooling only. Never shipped.
#include "sim.hpp"
#include <cstdio>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

using namespace kag;
struct Turn { Action a[2]; };

static void read_config(std::istream& in, Config& cfg) {
    std::streampos pos = in.tellg();
    std::string tok;
    if (!(in >> tok)) return;
    if (tok != "CONFIG") { in.clear(); in.seekg(pos); return; }
    in >> cfg.episode_steps >> cfg.board_size >> cfg.starting_money
       >> cfg.max_orders >> cfg.turns_per_day >> cfg.shed_capacity
       >> cfg.weed_chance >> cfg.shop_unlock_interval
       >> cfg.shop_sell_interval >> cfg.center_sell_interval >> cfg.hire_mult;
}

static bool load(const std::string& path, uint64_t& seed, Config& cfg,
                 std::vector<Turn>& turns) {
    std::ifstream in(path);
    if (!in) return false;
    int n;
    if (!(in >> seed >> n)) return false;
    read_config(in, cfg);
    turns.resize(n);
    for (int t = 0; t < n; ++t)
        for (int p = 0; p < 2; ++p) {
            int nu, no; in >> nu >> no;
            if (!in) return false;
            Action& a = turns[t].a[p];
            a.n_units = std::min(nu, MAX_UNITS);
            for (int i = 0; i < nu; ++i) {
                int op, arg, cnt; in >> op >> arg >> cnt;
                if (i < MAX_UNITS) a.units[i] = { (uint8_t)op, (uint8_t)arg, (int16_t)cnt };
            }
            a.n_orders = std::min(no, 16);
            for (int i = 0; i < no; ++i) {
                int op, item, cnt; in >> op >> item >> cnt;
                if (i < 16) a.orders[i] = { (uint8_t)op, (uint8_t)item, cnt };
            }
        }
    return true;
}

int main(int argc, char** argv) {
    std::istream* src = &std::cin;
    std::ifstream argfile;
    std::vector<std::string> paths;
    if (argc > 1) {
        argfile.open(argv[1]);
        if (!argfile) { std::fprintf(stderr, "cannot open %s\n", argv[1]); return 2; }
        src = &argfile;
    }
    std::string path;
    uint64_t seed;
    std::vector<Turn> turns;
    while (std::getline(*src, path)) {
        if (path.empty()) continue;
        Config cfg;
        seed = 0;
        if (!load(path, seed, cfg, turns)) {
            std::printf("%s LOAD_FAIL 0 0\n", path.c_str());
            continue;
        }
        cfg.seed = seed;
        Sim sim(cfg);
        for (auto& tn : turns) sim.step(tn.a[0], tn.a[1]);
        std::printf("%s %.0f %.0f\n", path.c_str(), sim.st.farms[0].money,
                    sim.st.farms[1].money);
    }
    return 0;
}
