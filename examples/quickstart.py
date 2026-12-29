"""Insured search on two small graph families, without a planner.

Gate: following one heuristic leads straight to the goal, sharing states opens a trap for every heuristic.
Help: every heuristic is informative in turn, so a single heuristic gets lost and sharing helps.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
from theory import Search, Gate, Help

print(f"{'graph':8}{'n':>4}{'best single':>13}{'alternation':>13}{'insured':>9}{'bound':>7}")
for name, make in (('Gate', lambda n: Gate(2, length=n, trap=n)), ('Help', lambda n: Help(n, 2))):
    for n in (6, 8, 10):
        G, K, lam = make(n), 2, .5
        single = min(Search(G, [i], share=0).n for i in range(K))          # one heuristic
        alternation = Search(G, range(K), share=0).n                       # shared open lists
        insured = Search(G, range(K), share=lam).n                         # half of the expansions for the single searches
        bound = min(alternation / (1 - lam), K * single / lam) + 1         # Theorem 3
        assert insured <= bound
        print(f'{name:8}{n:4}{single:13}{alternation:13}{insured:9}{bound:7.0f}')
