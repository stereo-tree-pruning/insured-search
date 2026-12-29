#ifndef HEURISTICS_WRITTEN_HEURISTIC_H
#define HEURISTICS_WRITTEN_HEURISTIC_H

#include "../heuristic.h"

#include <map>
#include <string>
#include <vector>

/*
  Four domain-dependent heuristics for each of twelve domains, written by a
  language model in one pass from the PDDL domain files, before any
  search was run, and not revised afterwards. written(0) ... written(3) pick
  the heuristic; the domain is recognised by its action names.
*/
namespace written_heuristic {
struct Fact {
    int pred = -1;
    std::vector<int> a;
};

class WrittenHeuristic : public Heuristic {
    const int which;
    std::string domain;
    std::map<std::string, int> ids;
    std::vector<std::string> names;
    std::vector<std::vector<Fact>> facts;     // [variable][value]
    std::vector<Fact> goals;
    std::vector<std::vector<int>> ops;        // schema and arguments
    std::vector<int> costs;
    // tables filled once per task
    std::vector<int> p_of, q_of, r_of;        // meaning depends on the domain
    std::vector<std::vector<int>> dist, dist2;
    std::vector<std::vector<int>> list1, list2;
    std::map<std::vector<int>, std::vector<int>> table;
    // scratch, one entry per object
    std::vector<int> u, v, w, x, y, z;

    int id(const std::string &s);
    int find(const std::string &s) const;
    std::vector<Fact> truths(const State &state) const;
    void prepare();
    std::vector<std::vector<int>> all_pairs(
        const std::vector<std::vector<std::pair<int, int>>> &graph) const;
    int blocks(const std::vector<Fact> &s);
    int childsnack(const std::vector<Fact> &s);
    int floortile(const std::vector<Fact> &s);
    int miconic(const std::vector<Fact> &s);
    int rovers(const std::vector<Fact> &s);
    int satellite(const std::vector<Fact> &s);
    int sokoban(const std::vector<Fact> &s);
    int transport(const std::vector<Fact> &s);
    int gripper(const std::vector<Fact> &s);
    int logistics(const std::vector<Fact> &s);
    int driverlog(const std::vector<Fact> &s);
    int zenotravel(const std::vector<Fact> &s);
protected:
    virtual int compute_heuristic(const State &ancestor_state) override;
public:
    WrittenHeuristic(
        const std::shared_ptr<AbstractTask> &task, int which,
        bool cache_estimates, const std::string &description,
        utils::Verbosity verbosity);
};
}

#endif
