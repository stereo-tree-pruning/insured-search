#include "written_heuristic.h"

#include "../plugins/plugin.h"
#include "../utils/logging.h"
#include "../utils/system.h"

#include <algorithm>
#include <climits>
#include <iostream>
#include <queue>
#include <set>
#include <sstream>

// macros of the Windows headers
#undef near
#undef far
#undef FAR
#undef IN

using namespace std;

namespace written_heuristic {
static const int FAR = 1000;

static vector<string> split(string s) {
    for (char &c : s)
        if (c == '(' || c == ')' || c == ',')
            c = ' ';
    istringstream in(s);
    vector<string> r;
    string t;
    while (in >> t)
        r.push_back(t);
    return r;
}

static int number_in(const string &s) {
    string d;
    for (char c : s)
        if (isdigit(static_cast<unsigned char>(c)))
            d += c;
    return d.empty() ? 0 : stoi(d);
}

int WrittenHeuristic::id(const string &s) {
    auto [it, fresh] = ids.insert({s, static_cast<int>(names.size())});
    if (fresh)
        names.push_back(s);
    return it->second;
}

int WrittenHeuristic::find(const string &s) const {
    auto it = ids.find(s);
    return it == ids.end() ? -2 : it->second;
}

vector<vector<int>> WrittenHeuristic::all_pairs(
    const vector<vector<pair<int, int>>> &graph) const {
    int n = graph.size();
    vector<vector<int>> d(n);
    for (int s = 0; s < n; ++s) {
        if (graph[s].empty())
            continue;
        d[s].assign(n, FAR);
        d[s][s] = 0;
        priority_queue<pair<int, int>, vector<pair<int, int>>, greater<>> q;
        q.push({0, s});
        while (!q.empty()) {
            auto [c, i] = q.top();
            q.pop();
            if (c > d[s][i])
                continue;
            for (auto [j, k] : graph[i])
                if (c + k < d[s][j]) {
                    d[s][j] = c + k;
                    q.push({c + k, j});
                }
        }
    }
    return d;
}

static int look(const vector<vector<int>> &d, int a, int b) {
    if (a == b)
        return 0;
    if (a < 0 || b < 0 || d[a].empty())
        return FAR;
    return d[a][b];
}

WrittenHeuristic::WrittenHeuristic(
    const shared_ptr<AbstractTask> &task, int which, bool cache_estimates,
    const string &description, utils::Verbosity verbosity)
    : Heuristic(task, cache_estimates, description, verbosity), which(which) {
    for (VariableProxy var : task_proxy.get_variables()) {
        facts.emplace_back();
        for (int i = 0; i < var.get_domain_size(); ++i) {
            vector<string> t = split(var.get_fact(i).get_name());
            Fact f;
            if (t.size() > 1 && t[0] == "Atom") {
                f.pred = id(t[1]);
                for (size_t k = 2; k < t.size(); ++k)
                    f.a.push_back(id(t[k]));
            }
            facts.back().push_back(f);
        }
    }
    for (FactProxy g : task_proxy.get_goals())
        goals.push_back(facts[g.get_variable().get_id()][g.get_value()]);
    for (OperatorProxy op : task_proxy.get_operators()) {
        vector<int> o;
        for (const string &t : split(op.get_name()))
            o.push_back(id(t));
        ops.push_back(o);
        costs.push_back(op.get_cost());
    }
    auto has = [&](const string &a) {
        int i = find(a);
        return any_of(ops.begin(), ops.end(), [&](const vector<int> &o) {
            return o[0] == i;
        });
    };
    if (has("stack")) domain = "blocks";
    else if (has("make_sandwich") || has("make_sandwich_no_gluten")) domain = "childsnack";
    else if (has("paint-up") || has("paint-down")) domain = "floortile";
    else if (has("board") && has("depart")) domain = "miconic";
    else if (has("navigate") || has("communicate_image_data") || has("communicate_soil_data") || has("communicate_rock_data")) domain = "rovers";
    else if (has("turn_to")) domain = "satellite";
    else if (has("push-to-goal")) domain = "sokoban";
    else if (has("pick-up") && has("drive")) domain = "transport";
    else if (has("pick") && has("move")) domain = "gripper";
    else if (has("load-truck") && has("walk")) domain = "driverlog";
    else if (has("load-truck") || has("load-airplane")) domain = "logistics";
    else if (has("fly") && has("refuel")) domain = "zenotravel";
    else {
        cerr << "written(): unknown domain" << endl;
        utils::exit_with(utils::ExitCode::SEARCH_INPUT_ERROR);
    }
    prepare();
    if (log.is_at_least_normal())
        log << "Written heuristic " << which << " for " << domain << endl;
}

vector<Fact> WrittenHeuristic::truths(const State &state) const {
    vector<Fact> s;
    s.reserve(facts.size());
    for (size_t i = 0; i < facts.size(); ++i) {
        const Fact &f = facts[i][state[i].get_value()];
        if (f.pred >= 0)
            s.push_back(f);
    }
    return s;
}

/* Static facts are not part of the grounded task; they are read off the
   names of the grounded actions. */
void WrittenHeuristic::prepare() {
    int n = names.size();
    p_of.assign(n, -1);
    q_of.assign(n, -1);
    r_of.assign(n, -1);
    list1.assign(n, {});
    list2.assign(n, {});
    vector<vector<pair<int, int>>> g(n), g2(n);
    auto add = [](vector<int> &l, int i) {
        if (std::find(l.begin(), l.end(), i) == l.end())
            l.push_back(i);
    };
    for (size_t k = 0; k < ops.size(); ++k) {
        const vector<int> &o = ops[k];
        const string &a = names[o[0]];
        if (domain == "childsnack") {
            if (a == "serve_sandwich") { p_of[o[2]] = o[4]; q_of[o[2]] = 0; }
            if (a == "serve_sandwich_no_gluten") { p_of[o[2]] = o[4]; q_of[o[2]] = 1; }
            if (a == "make_sandwich_no_gluten") { r_of[o[2]] = 1; r_of[o[3]] = 1; }
        } else if (domain == "miconic") {
            if (a == "board") p_of[o[2]] = o[1];
            if (a == "depart") q_of[o[2]] = o[1];
        } else if (domain == "rovers") {
            if (a == "navigate") g[o[2]].push_back({o[3], 1});
            if (a == "sample_soil" || a == "sample_rock") add(table[{o[0], o[3]}], o[1]);
            if (a == "take_image") {
                vector<int> &t = table[{o[0], o[3], o[5]}];
                t.insert(t.end(), {o[1], o[2], o[4]});
            }
            if (a == "calibrate") { add(list1[o[2]], o[4]); }
            if (a == "communicate_soil_data" || a == "communicate_rock_data") add(list2[0], o[4]);
            if (a == "communicate_image_data") add(list2[0], o[5]);
        } else if (domain == "satellite") {
            if (a == "switch_on") { p_of[o[1]] = o[2]; add(list2[o[2]], o[1]); }
            if (a == "calibrate") q_of[o[2]] = o[3];
            if (a == "take_image") add(list1[o[4]], o[3]);
        } else if (domain == "sokoban") {
            if (a == "move") g[o[2]].push_back({o[3], 1});
            if (a == "push-to-goal" || a == "push-to-nongoal") {
                g2[o[5]].push_back({o[4], 1});    // backwards: to -> from
                if (a == "push-to-goal") p_of[o[5]] = 1;
            }
        } else if (domain == "transport") {
            if (a == "drive") {
                g[o[2]].push_back({o[3], 1});
                g2[o[2]].push_back({o[3], max(1, costs[k])});
            }
        } else if (domain == "logistics") {
            if (a == "drive-truck") { p_of[o[2]] = p_of[o[3]] = p_of[o[1]] = o[4]; }
            if (a == "fly-airplane") { q_of[o[2]] = q_of[o[3]] = 1; }
        } else if (domain == "driverlog") {
            if (a == "drive-truck") g[o[2]].push_back({o[3], 1});
            if (a == "walk") g2[o[2]].push_back({o[3], 1});
        }
    }
    if (domain == "logistics") {    // cities with one place have no drive action
        for (const vector<int> &o : ops)
            if (names[o[0]] == "load-truck" || names[o[0]] == "unload-truck") {
                if (p_of[o[2]] < 0) p_of[o[2]] = p_of[o[3]] >= 0 ? p_of[o[3]] : o[3];
                if (p_of[o[3]] < 0) p_of[o[3]] = p_of[o[2]];
            }
        for (int i = 0; i < n; ++i)
            if (q_of[i] == 1 && p_of[i] < 0) p_of[i] = i;
    }
    if (domain == "sokoban") {
        // list1: for every place, its push distance to the nearest goal; dist2[goal][place]
        dist = all_pairs(g);
        dist2 = all_pairs(g2);
        for (int i = 0; i < n; ++i) {
            if (p_of[i] != 1) continue;
            if (dist2[i].empty()) { dist2[i].assign(n, FAR); dist2[i][i] = 0; }
            list2[0].push_back(i);
        }
        r_of.assign(n, FAR);
        for (int t : list2[0])
            for (int i = 0; i < n; ++i)
                r_of[i] = min(r_of[i], dist2[t][i]);
    } else {
        dist = all_pairs(g);
        dist2 = all_pairs(g2);
    }
    if (domain == "blocks") {
        // p_of: goal support; q_of: 1 if the block is mentioned as a support or on a table goal
        for (const Fact &f : goals) {
            if (names[f.pred] == "on") { p_of[f.a[0]] = f.a[1]; q_of[f.a[1]] = f.a[0]; }
            if (names[f.pred] == "ontable") p_of[f.a[0]] = -3;
        }
    }
}

/* ---- blocks: u = support in the state (-1 none, -3 table, -4 held), v = block above ---- */
int WrittenHeuristic::blocks(const vector<Fact> &s) {
    int n = names.size(), held = -1;
    u.assign(n, -1);
    v.assign(n, -1);
    static const string ON = "on", TABLE = "ontable", HOLD = "holding";
    vector<int> B;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == ON) { u[f.a[0]] = f.a[1]; v[f.a[1]] = f.a[0]; B.push_back(f.a[0]); }
        else if (p == TABLE) { u[f.a[0]] = -3; B.push_back(f.a[0]); }
        else if (p == HOLD) { u[f.a[0]] = -4; held = f.a[0]; B.push_back(f.a[0]); }
    }
    // well placed: everything below agrees with the goal
    w.assign(n, -1);
    auto well = [&](auto &&self, int b) -> int {
        if (w[b] >= 0) return w[b];
        if (u[b] == -4) return w[b] = 0;
        if (u[b] == -3) return w[b] = (p_of[b] < 0);
        if (p_of[b] == -1 && q_of[u[b]] < 0) return w[b] = self(self, u[b]);
        return w[b] = (p_of[b] == u[b]) && self(self, u[b]);
    };
    int bad = 0;
    for (int b : B) bad += !well(well, b);
    if (which == 0) return 2 * bad - (held >= 0);
    if (which == 1) {    // open goals, deeper ones in the goal towers count more
        int h = 0;
        for (const Fact &f : goals) {
            if (names[f.pred] != ON) { h += names[f.pred] == TABLE && u[f.a[0]] != -3; continue; }
            if (u[f.a[0]] == f.a[1] && w[f.a[0]] == 1) continue;
            int up = 1;
            for (int b = q_of[f.a[0]]; b >= 0; b = q_of[b]) ++up;
            h += up;
        }
        return h;
    }
    if (which == 2) {    // blocks lying on top of the blocks of open goals
        int h = 0;
        for (const Fact &f : goals) {
            if (names[f.pred] != ON) continue;
            if (u[f.a[0]] == f.a[1]) continue;
            h += 2;
            for (int b = v[f.a[0]]; b >= 0; b = v[b]) ++h;
            for (int b = v[f.a[1]]; b >= 0; b = v[b]) ++h;
        }
        return h;
    }
    // each badly placed block moves once (2 steps); one that lies above a block that must later be below it moves twice
    int h = -(held >= 0);
    for (int b : B) {
        if (w[b] == 1) continue;
        h += 2;
        set<int> under;
        for (int c = u[b]; c >= 0; c = u[c]) under.insert(c);
        for (int c = p_of[b]; c >= 0; c = p_of[c])
            if (under.count(c)) { h += 2; break; }
    }
    return h;
}

/* ---- childsnack: p_of child = place, q_of child = allergic, r_of ingredient = gluten free ---- */
int WrittenHeuristic::childsnack(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, 0);     // child served
    v.assign(n, -1);    // tray -> place
    w.assign(n, 0);     // sandwich: gluten free
    x.assign(n, 0);     // tray: sandwiches, y: gluten-free ones
    y.assign(n, 0);
    int kitchen = 0, kitchen_free = 0, tray = 0, tray_free = 0, bread = 0, content = 0;
    for (const Fact &f : s) if (names[f.pred] == "no_gluten_sandwich") w[f.a[0]] = 1;
    vector<int> trays;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "served") u[f.a[0]] = 1;
        else if (p == "at") { v[f.a[0]] = f.a[1]; trays.push_back(f.a[0]); }
        else if (p == "at_kitchen_sandwich") { ++kitchen; kitchen_free += w[f.a[0]]; }
        else if (p == "ontray") { ++tray; tray_free += w[f.a[0]]; ++x[f.a[1]]; y[f.a[1]] += w[f.a[0]]; }
        else if (p == "at_kitchen_bread") bread += r_of[f.a[0]] == 1;
        else if (p == "at_kitchen_content") content += r_of[f.a[0]] == 1;
    }
    int left = 0, left_free = 0;
    map<int, pair<int, int>> places;
    for (const Fact &g : goals) {
        int c = g.a[0];
        if (u[c]) continue;
        ++left; left_free += q_of[c] == 1;
        ++places[p_of[c]].first; places[p_of[c]].second += q_of[c] == 1;
    }
    int far = 0;
    for (auto &[pl, k] : places) {
        bool here = false;
        for (int t : trays) here = here || (v[t] == pl);
        far += !here;
    }
    if (which == 0) return left + max(0, left - tray - kitchen) + max(0, left - tray) + far;
    int short_free = max(0, left_free - tray_free - kitchen_free);
    bool lost = short_free > min(bread, content);
    if (which == 1) {
        int a = left_free, b = left - left_free;
        int h = left + far + max(0, a - tray_free - kitchen_free) + max(0, a - tray_free) +
            max(0, b - (tray - tray_free) - (kitchen - kitchen_free)) + max(0, b - (tray - tray_free));
        return h + (lost ? FAR : 0);
    }
    if (which == 2) return max(0, 10 * left - 3 * min(tray, left) - 2 * min(kitchen, left)) + (left ? far : 0);
    int h = left + (lost ? FAR : 0);
    for (auto &[pl, k] : places) {    // what the best tray still lacks for this place
        int best = INT_MAX;
        for (int t : trays) {
            int c = (v[t] != pl) + 2 * max(0, k.first - x[t]) + 2 * max(0, k.second - y[t]);
            best = min(best, c);
        }
        h += best == INT_MAX ? 5 : best;
    }
    return h;
}

/* ---- floortile: tiles are named tile_ROW-COLUMN ---- */
int WrittenHeuristic::floortile(const vector<Fact> &s) {
    int n = names.size();
    if (table.empty())
        for (int i = 0; i < n; ++i)
            if (names[i].rfind("tile_", 0) == 0) {
                size_t k = names[i].find('-');
                table[{number_in(names[i].substr(5, k - 5)), number_in(names[i].substr(k + 1))}] = {i};
            }
    auto cell = [&](int r, int c) {
        auto it = table.find({r, c});
        return it == table.end() ? -1 : it->second[0];
    };
    auto rc = [&](int t) {
        size_t k = names[t].find('-');
        return make_pair(number_in(names[t].substr(5, k - 5)), number_in(names[t].substr(k + 1)));
    };
    u.assign(n, -1);    // painted colour
    vector<int> pos, col;
    map<int, int> where, color;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "painted") u[f.a[0]] = f.a[1];
        else if (p == "robot-at") where[f.a[0]] = f.a[1];
        else if (p == "robot-has") color[f.a[0]] = f.a[1];
    }
    int open = 0, dead = 0, near = 0, order = 0;
    set<int> colors;
    for (const Fact &g : goals) {
        int t = g.a[0];
        if (u[t] == g.a[1]) continue;
        if (u[t] >= 0) { dead += 1; ++open; continue; }
        ++open; colors.insert(g.a[1]);
        auto [r, c] = rc(t);
        int a = cell(r - 1, c), b = cell(r + 1, c), best = FAR;
        bool ga = a >= 0 && u[a] < 0, gb = b >= 0 && u[b] < 0;
        if (!ga && !gb) ++dead;
        for (auto [rob, at] : where) {
            auto [rr, cc] = rc(at);
            for (int k = 0; k < 2; ++k) {
                if (!(k ? gb : ga)) continue;
                int d = abs(rr - (k ? r + 1 : r - 1)) + abs(cc - c);
                best = min(best, d + (color[rob] != g.a[1]));
            }
        }
        near += min(best, FAR);
        // a neighbour below that is painted first cuts this tile off
        if (a >= 0 && u[a] >= 0) order += 3;
    }
    if (which == 0) return open + near + FAR * dead;
    set<int> have;
    for (auto [rob, c] : color) have.insert(c);
    int change = 0;
    for (int c : colors) change += !have.count(c);
    if (which == 1) return 2 * open + change;
    if (which == 2) return 3 * open + order + FAR * dead;
    // assign the open tiles one by one to the robot that gets there first
    int h = FAR * dead + change;
    vector<pair<pair<int, int>, int>> T;
    for (const Fact &g : goals)
        if (u[g.a[0]] < 0) T.push_back({rc(g.a[0]), g.a[1]});
    sort(T.rbegin(), T.rend());
    map<int, int> load;
    map<int, pair<int, int>> at;
    for (auto [rob, t] : where) at[rob] = rc(t);
    for (auto &[t, c] : T) {
        int best = INT_MAX, who = -1;
        for (auto [rob, p] : at) {
            int d = load[rob] + abs(p.first - (t.first - 1)) + abs(p.second - t.second) + (color[rob] != c) + 1;
            if (d < best) { best = d; who = rob; }
        }
        if (who < 0) { h += 5; continue; }
        load[who] = best; at[who] = {t.first - 1, t.second}; color[who] = c;
    }
    for (auto [rob, l] : load) h += l;
    return h;
}

/* ---- miconic: p_of = origin, q_of = destination, floors by number ---- */
int WrittenHeuristic::miconic(const vector<Fact> &s) {
    int n = names.size(), lift = -1, waiting = 0, inside = 0;
    u.assign(n, 0);
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "lift-at") lift = f.a[0];
        else if (p == "boarded") u[f.a[0]] |= 1;
        else if (p == "served") u[f.a[0]] |= 2;
    }
    set<int> from, to;
    int here = 0, lo = INT_MAX, hi = INT_MIN, again = 0;
    for (const Fact &g : goals) {
        int p = g.a[0];
        if (u[p] & 2) continue;
        to.insert(q_of[p]);
        if (u[p] & 1) { ++inside; here += q_of[p] == lift; }
        else { ++waiting; from.insert(p_of[p]); here += p_of[p] == lift; }
    }
    if (which == 0) return 2 * waiting + inside;
    set<int> all(from);
    all.insert(to.begin(), to.end());
    if (which == 1) return 2 * waiting + inside + static_cast<int>(all.size()) - static_cast<int>(all.count(lift));
    if (which == 2) {
        int l = lift < 0 ? 0 : number_in(names[lift]);
        for (int f : all) { lo = min(lo, number_in(names[f])); hi = max(hi, number_in(names[f])); }
        if (all.empty()) return 0;
        return 2 * waiting + inside + (max(hi, l) - min(lo, l)) + min(abs(hi - l), abs(l - lo));
    }
    for (int f : from) again += to.count(f);    // probably visited twice
    return 4 * waiting + 2 * inside + static_cast<int>(from.size() + to.size()) - again / 2 - here;
}

/* ---- rovers ---- */
int WrittenHeuristic::rovers(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, -1);    // rover -> waypoint
    v.assign(n, 0);     // camera calibrated
    set<vector<int>> have;
    map<int, int> full;
    vector<int> R;
    set<vector<int>> done;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at") { u[f.a[0]] = f.a[1]; R.push_back(f.a[0]); }
        else if (p == "calibrated") v[f.a[0]] = 1;
        else if (p == "full") full[f.a[0]] = 1;
        else if (p.rfind("have_", 0) == 0 || p.rfind("communicated_", 0) == 0) {
            vector<int> k = f.a;
            k.insert(k.begin(), f.pred);
            (p[0] == 'h' ? have : done).insert(k);
        }
    }
    const vector<int> &talk = list2[0];    // waypoints from which the lander is visible
    static const int UNKNOWN = 6;
    auto to_talk = [&](int l) {
        int b = FAR;
        for (int t : talk) b = min(b, look(dist, l, t));
        return b;
    };
    int soil = find("have_soil_analysis"), rock = find("have_rock_analysis"), image = find("have_image");
    int stage = 0, travel = 0, next = FAR, h3 = 0, samples = 0;
    map<int, int> load;
    for (const Fact &g : goals) {
        vector<int> k = g.a;
        k.insert(k.begin(), g.pred);
        if (done.count(k)) continue;
        const string &p = names[g.pred];
        bool img = p == "communicated_image_data";
        int hp = img ? image : p == "communicated_soil_data" ? soil : rock;
        int best = FAR, owner = -1, st = img ? 3 : 2, first = FAR;
        bool got = false;
        for (int r : R) {
            vector<int> q = g.a;
            q.insert(q.begin(), {hp, r});
            if (!have.count(q)) continue;
            got = true;
            int d = to_talk(u[r]);
            if (d < best) { best = d; owner = r; first = d; }
        }
        if (got) st = 1;
        else if (!img) {
            ++samples;
            auto it = table.find({find(p == "communicated_soil_data" ? "sample_soil" : "sample_rock"), g.a[0]});
            if (it != table.end())
                for (int r : it->second) {
                    int d = look(dist, u[r], g.a[0]), e = d + to_talk(g.a[0]) + load[r];
                    if (e < best) { best = e; owner = r; first = d; }
                }
        } else {
            auto it = table.find({find("take_image"), g.a[0], g.a[1]});
            if (it != table.end())
                for (size_t i = 0; i + 2 < it->second.size(); i += 3) {
                    int r = it->second[i], l = it->second[i + 1], c = it->second[i + 2], d, e;
                    if (v[c]) { d = look(dist, u[r], l); e = d; }
                    else {
                        d = FAR; e = FAR;
                        for (int t : list1[c]) { int a = look(dist, u[r], t); if (a + look(dist, t, l) < e) { e = a + look(dist, t, l); d = a; } }
                    }
                    e += to_talk(l) + load[r] - (v[c] ? 1 : 0);
                    if (e < best) { best = e; owner = r; first = d; if (v[c]) st = 2; else st = 3; }
                }
        }
        stage += st;
        travel += min(best, UNKNOWN * 10);
        next = min(next, first);
        h3 += st + min(first, UNKNOWN * 10);
        if (which == 3 && owner >= 0) load[owner] += 1 + first / 2;
    }
    if (stage == 0) return 0;
    if (which == 0) return stage;
    if (which == 1) return stage + travel;
    if (which == 2) return 5 * stage + min(next, 50);
    int busy = 0;
    for (auto [st, k] : full) busy += k;
    return h3 + min(busy, samples);
}

/* ---- satellite: p_of instrument = satellite, q_of instrument = calibration target ---- */
int WrittenHeuristic::satellite(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, -1);    // satellite -> direction
    v.assign(n, 0);     // instrument on
    w.assign(n, 0);     // instrument calibrated
    x.assign(n, 0);     // satellite has power
    set<pair<int, int>> have;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "pointing") u[f.a[0]] = f.a[1];
        else if (p == "power_on") v[f.a[0]] = 1;
        else if (p == "calibrated") w[f.a[0]] = 1;
        else if (p == "power_avail") x[f.a[0]] = 1;
        else if (p == "have_image") have.insert({f.a[0], f.a[1]});
    }
    int open = 0, turns = 0, single = 0, close = 0;
    set<int> modes;
    auto setup = [&](int i) {    // steps until the instrument is ready
        int sat = p_of[i];
        if (v[i] && w[i]) return 0;
        int c = 1 + (u[sat] != q_of[i]);
        if (!v[i]) c += 1 + !x[sat];
        return c;
    };
    for (const Fact &g : goals) {
        if (names[g.pred] == "pointing") { turns += u[g.a[0]] != g.a[1]; continue; }
        if (have.count({g.a[0], g.a[1]})) continue;
        ++open; modes.insert(g.a[1]);
        int best = 10, near = 1;
        for (int i : list1[g.a[1]]) {
            if (p_of[i] < 0) continue;
            int c = setup(i), t = c || u[p_of[i]] != g.a[0];
            best = min(best, c + t + 1);
            if (!c && !t) near = 0;
        }
        single += best; close += near;
    }
    if (which == 0) return 2 * open + turns;
    if (which == 1) return single + turns;
    int prep = 0;
    for (int m : modes) {
        int b = 10;
        for (int i : list1[m]) if (p_of[i] >= 0) b = min(b, setup(i));
        prep += b;
    }
    if (which == 2) return prep + open + close + turns;
    int ready = 0;    // more ready instruments share the work
    for (int m : modes)
        for (int i : list1[m]) ready += v[i] && w[i];
    return 6 * open + 2 * prep + turns - min(ready, 4) + close;
}

/* ---- sokoban: r_of place = pushes to the nearest goal, dist = player's paths, dist2[goal][place] ---- */
int WrittenHeuristic::sokoban(const vector<Fact> &s) {
    int n = names.size(), player = -1;
    vector<int> S;
    u.assign(n, 0);    // place holds a stone
    set<int> home;
    vector<pair<int, int>> at;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at") at.push_back({f.a[0], f.a[1]});
        else if (p == "at-goal") home.insert(f.a[0]);
    }
    for (auto [o, l] : at) {
        if (names[o].rfind("player", 0) == 0) player = l;
        else { S.push_back(l); u[l] = 1; }
    }
    int sum = 0, open = 0, near = FAR, close = FAR;
    for (int l : S) {
        int d = r_of[l];
        sum += d;
        if (d > 0) { ++open; near = min(near, look(dist, player, l)); close = min(close, d); }
    }
    if (open == 0) return 0;
    if (which == 0) return sum;
    if (which == 1) {    // stones to different goals, shortest pairs first
        vector<tuple<int, int, int>> E;
        for (size_t i = 0; i < S.size(); ++i)
            for (int t : list2[0]) E.emplace_back(dist2[t][S[i]], static_cast<int>(i), t);
        sort(E.begin(), E.end());
        vector<char> a(S.size(), 0);
        v.assign(n, 0);
        int h = 0;
        for (auto [d, i, t] : E)
            if (!a[i] && !v[t]) { a[i] = 1; v[t] = 1; h += d; }
        return h;
    }
    if (which == 2) return 2 * sum + max(0, min(near, 50) - 1);
    // stones off the goals first; stones that touch cannot be pushed freely
    int touch = 0;
    for (int l : S)
        if (r_of[l] > 0)
            for (int m : S) touch += m != l && look(dist, l, m) == 1;
    return 10 * open + close + touch;
}

/* ---- transport: dist = number of roads, dist2 = length of roads ---- */
int WrittenHeuristic::transport(const vector<Fact> &s) {
    int n = names.size();
    static const string AT = "at", IN = "in", CAP = "capacity";
    u.assign(n, -1);    // position
    v.assign(n, -1);    // carried by
    w.assign(n, 0);     // free space
    vector<int> T;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == AT) u[f.a[0]] = f.a[1];
        else if (p == IN) v[f.a[0]] = f.a[1];
        else if (p == CAP) { w[f.a[0]] = number_in(names[f.a[1]]); T.push_back(f.a[0]); }
    }
    const vector<vector<int>> &d = which == 3 ? dist2 : dist;
    int each = 0, stage = 0, next = FAR, acts = 0, tours = 0;
    set<int> stops;
    map<int, int> far;
    for (const Fact &g : goals) {
        int p = g.a[0], t = g.a[1];
        if (u[p] == t && v[p] < 0) continue;
        if (v[p] >= 0) {
            int k = look(d, u[v[p]], t);
            each += k + 1; stage += 1; acts += 1; next = min(next, k);
            stops.insert(t); far[v[p]] = max(far[v[p]], k);
        } else {
            int b = FAR;
            for (int c : T) b = min(b, look(d, u[c], u[p]) + (w[c] == 0 ? 2 : 0));
            each += b + look(d, u[p], t) + 2; stage += 2; acts += 2; next = min(next, b);
            stops.insert(t); stops.insert(u[p]); tours += b + look(d, u[p], t);
        }
    }
    if (stage == 0) return 0;
    if (which == 0) return each;
    if (which == 1) return 10 * stage + min(next, 100);
    if (which == 2) {
        for (int c : T) stops.erase(u[c]);
        return acts + 2 * static_cast<int>(stops.size());
    }
    for (auto [c, k] : far) tours += k;
    return acts + tours;
}

int WrittenHeuristic::gripper(const vector<Fact> &s) {
    int n = names.size(), robby = -1, hands = 0;
    u.assign(n, -1);
    v.assign(n, 0);
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at-robby") robby = f.a[0];
        else if (p == "at") u[f.a[0]] = f.a[1];
        else if (p == "carry") v[f.a[0]] = 1;
        else if (p == "free") ++hands;
    }
    int away = 0, held = 0, goal = -1;
    for (const Fact &g : goals) {
        goal = g.a[1];
        if (v[g.a[0]]) ++held;
        else away += u[g.a[0]] != g.a[1];
    }
    if (away + held == 0) return 0;
    if (which == 0) {    // two balls per trip
        int trips = (away + 1) / 2;
        return 2 * away + held + 2 * trips - (robby != goal && away > 0 && held < 2 ? 1 : 0) + (held && robby != goal ? 1 : 0);
    }
    if (which == 1) return 2 * away + held;
    if (which == 2) return 2 * ((away + 1) / 2) + (held > 0) + (robby == goal && held == 0);
    bool useful = (robby == goal && held > 0) || (robby != goal && away > 0 && hands > 0) || (robby != goal && hands == 0);
    return 3 * away + 2 * held + !useful;
}

/* ---- logistics: p_of place or truck = city, q_of place = airport ---- */
int WrittenHeuristic::logistics(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, -1);
    v.assign(n, -1);
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at") u[f.a[0]] = f.a[1];
        else if (p == "in") v[f.a[0]] = f.a[1];
    }
    if (list1[0].empty()) {    // vehicles: trucks in list1[0], airplanes in list2[0]
        set<int> t, a;
        for (const vector<int> &o : ops) {
            if (names[o[0]] == "load-truck") t.insert(o[2]);
            if (names[o[0]] == "load-airplane") a.insert(o[2]);
        }
        list1[0].assign(t.begin(), t.end());
        list2[0].assign(a.begin(), a.end());
        list1[0].push_back(-1);
    }
    auto truck_at = [&](int l) { for (int t : list1[0]) if (t >= 0 && u[t] == l) return true; return false; };
    auto plane_at = [&](int l) { for (int t : list2[0]) if (u[t] == l) return true; return false; };
    int legs = 0, wait = 0, left = 0;
    set<int> trucks_to, planes_to;
    set<pair<int, int>> cities;
    for (const Fact &g : goals) {
        int p = g.a[0], t = g.a[1], c = p_of[t], l = v[p] >= 0 ? u[v[p]] : u[p];
        if (v[p] < 0 && u[p] == t) continue;
        if (l < 0) { legs += 2; ++left; continue; }    // a vehicle that appears as a goal
        ++left;
        bool plane = v[p] >= 0 && q_of[l] == 1 && p_of[v[p]] < 0;
        int here = p_of[l];
        if (plane) {
            legs += 1; if (l != t || true) planes_to.insert(q_of[t] == 1 ? t : c);
            if (q_of[t] != 1) { legs += 2; trucks_to.insert(t); }
        } else if (here == c) {
            legs += v[p] >= 0 ? 1 : 2; trucks_to.insert(t);
            if (v[p] < 0) { if (!truck_at(l)) { ++wait; trucks_to.insert(l); } }
        } else {
            if (v[p] >= 0) legs += 1;                      // out of the truck at the airport
            else if (q_of[l] != 1) { legs += 2; if (!truck_at(l)) { ++wait; trucks_to.insert(l); } }
            else if (!plane_at(l)) { ++wait; planes_to.insert(l); }
            legs += 2; planes_to.insert(q_of[t] == 1 ? t : c); cities.insert({here, c});
            if (q_of[t] != 1) { legs += 2; trucks_to.insert(t); }
        }
    }
    if (which == 0) return legs;
    if (which == 1) return legs + static_cast<int>(trucks_to.size() + planes_to.size());
    if (which == 2) return 2 * legs + wait;
    return 5 * left + legs + static_cast<int>(cities.size() + planes_to.size());
}

/* ---- driverlog: dist = roads, dist2 = paths ---- */
int WrittenHeuristic::driverlog(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, -1);
    v.assign(n, -1);    // package -> truck, driver -> truck
    w.assign(n, -1);    // truck -> driver
    if (list1[0].empty()) {
        set<int> t, d;
        for (const vector<int> &o : ops)
            if (names[o[0]] == "board-truck") { d.insert(o[1]); t.insert(o[2]); }
        list1[0].assign(t.begin(), t.end());
        list2[0].assign(d.begin(), d.end());
        list1[0].push_back(-1);
        for (int i : t) p_of[i] = 1;
        for (int i : d) p_of[i] = 2;
    }
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at") u[f.a[0]] = f.a[1];
        else if (p == "in") v[f.a[0]] = f.a[1];
        else if (p == "driving") { v[f.a[0]] = f.a[1]; w[f.a[1]] = f.a[0]; }
    }
    auto walk = [&](int a, int b) { return min(look(dist2, a, b), 30); };
    auto drive = [&](int a, int b) { return min(look(dist, a, b), 30); };
    auto start = [&](int t) {    // steps until the truck has a driver
        if (w[t] >= 0) return 0;
        int b = 30;
        for (int d : list2[0]) b = min(b, 1 + (v[d] >= 0 ? 1 + walk(u[v[d]], u[t]) : walk(u[d], u[t])));
        return b;
    };
    int pack = 0, pack_d = 0, truck = 0, truck_d = 0, man = 0, man_d = 0;
    for (const Fact &g : goals) {
        int o = g.a[0], t = g.a[1];
        if (p_of[o] == 1) {
            if (u[o] != t) { ++truck; truck_d += drive(u[o], t) + start(o); }
        } else if (p_of[o] == 2) {
            if (v[o] >= 0) { ++man; man_d += 1 + walk(u[v[o]], t); }
            else if (u[o] != t) { ++man; man_d += walk(u[o], t); }
        } else if (v[o] >= 0) {
            pack += 1; pack_d += 1 + drive(u[v[o]], t);
        } else if (u[o] != t) {
            int b = 60;
            for (int k : list1[0]) if (k >= 0) b = min(b, start(k) + drive(u[k], u[o]));
            pack += 2; pack_d += 2 + drive(u[o], t) + b;
        }
    }
    if (which == 0) return pack + truck + man;
    if (which == 1) return pack_d + truck_d + man_d;
    if (which == 2) return 3 * pack + 2 * truck_d + man_d;
    if (pack) return 100 * pack + min(pack_d, 99) + 50 * (truck > 0);
    return truck ? 20 * truck + min(truck_d, 19) + man : man_d;
}

int WrittenHeuristic::zenotravel(const vector<Fact> &s) {
    int n = names.size();
    u.assign(n, -1);
    v.assign(n, -1);
    w.assign(n, -1);    // plane -> fuel
    vector<int> P;
    for (const Fact &f : s) {
        const string &p = names[f.pred];
        if (p == "at") u[f.a[0]] = f.a[1];
        else if (p == "in") v[f.a[0]] = f.a[1];
        else if (p == "fuel-level") { w[f.a[0]] = number_in(names[f.a[1]]); P.push_back(f.a[0]); }
    }
    int steps = 0, wait = 0, planes = 0, fuel = 0;
    set<int> to, from;
    set<pair<int, int>> trips;
    for (const Fact &g : goals) {
        int o = g.a[0], t = g.a[1];
        if (w[o] >= 0) { planes += u[o] != t; if (u[o] != t) trips.insert({o, t}); continue; }
        if (v[o] >= 0) { steps += 1; if (u[v[o]] != t) { to.insert(t); trips.insert({v[o], t}); } continue; }
        if (u[o] == t) continue;
        steps += 2; to.insert(t); trips.insert({u[o], t});
        bool here = false;
        for (int p : P) here = here || u[p] == u[o];
        if (!here) { ++wait; from.insert(u[o]); }
    }
    for (int p : P) fuel += w[p];
    if (which == 0) return steps + planes;
    if (which == 1) return steps + planes + static_cast<int>(to.size() + from.size());
    if (which == 2) return 2 * steps + 2 * planes + wait + static_cast<int>(trips.size());
    int flights = static_cast<int>(trips.size() + from.size());
    return steps + planes + flights + max(0, flights - fuel);
}

int WrittenHeuristic::compute_heuristic(const State &ancestor_state) {
    State state = convert_ancestor_state(ancestor_state);
    vector<Fact> s = truths(state);
    int h = 0;
    if (domain == "blocks") h = blocks(s);
    else if (domain == "childsnack") h = childsnack(s);
    else if (domain == "floortile") h = floortile(s);
    else if (domain == "miconic") h = miconic(s);
    else if (domain == "rovers") h = rovers(s);
    else if (domain == "satellite") h = satellite(s);
    else if (domain == "sokoban") h = sokoban(s);
    else if (domain == "transport") h = transport(s);
    else if (domain == "gripper") h = gripper(s);
    else if (domain == "logistics") h = logistics(s);
    else if (domain == "driverlog") h = driverlog(s);
    else h = zenotravel(s);
    return max(0, h);
}

class WrittenHeuristicFeature
    : public plugins::TypedFeature<TaskIndependentEvaluator> {
public:
    WrittenHeuristicFeature() : TypedFeature("written") {
        document_title("Domain-dependent heuristics written by a language model");
        add_option<int>("which", "0, 1, 2 or 3");
        add_heuristic_options_to_feature(*this, "written");
        document_property("admissible", "no");
        document_property("safe", "yes");
    }
    virtual shared_ptr<TaskIndependentEvaluator> create_component(
        const plugins::Options &opts) const override {
        return components::make_auto_task_independent_component<WrittenHeuristic, Evaluator>(
            opts.get<int>("which"),
            get_heuristic_arguments_from_options(opts));
    }
};

static plugins::FeaturePlugin<WrittenHeuristicFeature> _plugin;
}
