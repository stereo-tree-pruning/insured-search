"""Theorem "Unequal shares" by machine.   usage: theory_shares.py [graphs]
upper: random graphs, random shares l_0 (alternation), l_1..l_K (single searches), l_i > 0, sum 1. (a) every lane in one queue, the lane with the smallest n_i / l_i is served: N <= T_i / l_i + K for all i (T_0 = A).  (b) the rule of the plug-in: guest against all home lanes as in line 5 of the algorithm, among the home lanes the smallest n_i / l_i: N <= A / l_0 + 1 and N <= T_i / l_i + (K - 1) / (1 - l_0) + 1
lower: 2K arms with random weights, extended in turn to lengths that grow geometrically, random order and phase: factor beta_j of arm j; the sum of 1 / beta_j never exceeds 1 and approaches it for slow growth"""
import sys, random, numpy as np; from theory import Lane, Goal, Explicit, rand_graph, Search
class Shares(Search):
    def __init__(s, G, hs, w, two, tie):
        s.G = G; s.real = set(); L = [Lane(G, hs, tie)] + [Lane(G, [h], tie) for h in hs]; n = [0] * len(L); dead = set(); s.found = False
        try:
            while len(dead) < len(L):
                live = [i for i in range(len(L)) if i not in dead]; home = [i for i in live if i]
                if two and 0 in live and home: nh = sum(n[1:]); live = home if w[0] * nh < (1 - w[0]) * n[0] else [0]
                i = min(live, key=lambda i: n[i] / w[i]); n[i] += 1
                if not s.advance(L[i]): n[i] -= 1; dead.add(i)
        except Goal: s.found = True
        s.n = len(s.real)
def upper(N):
    r = random.Random(0); c = 0; tight = [0, 0]
    for t in range(N):
        G, K, n = rand_graph(r); hs = list(range(K)); tie = ('fifo', 'lifo')[t % 2]; T = [Search(G, hs, 0, tie)] + [Search(G, [h], 0, tie) for h in hs]
        if not T[0].found: continue
        x = [r.expovariate(1) + .05 for _ in range(K + 1)]; w = [v / sum(x) for v in x]; c += 1
        for two in (0, 1):
            S = Shares(G, hs, w, two, tie); assert S.found
            for i in range(K + 1): b = T[i].n / w[i] + (K if not two else 1 if i == 0 else (K - 1) / (1 - w[0]) + 1); assert S.n <= b + 1e-9, (t, two, i, S.n, b); tight[two] = max(tight[two], S.n / b)
    print(f'{c} solvable graphs of {N}, both rules: no violation; largest N / bound {tight[0]:.2f}, {tight[1]:.2f}')
def beta(w, r, order, m=400):
    W = np.asarray(w)[order]; k = len(w); ph = (np.arange(m) + .5) / m * k; out = np.zeros(k)
    for j in range(k):
        i = np.ceil((-np.log(W[j]) / np.log(r) - ph - j) / k) * k + j; tot = np.ones(m)
        for l in range(k):
            if l != j: last = i - ((i - l) % k); tot += W[l] * r ** (last + ph)
        out[order[j]] = tot.mean()
    return out
def lower():
    g = np.random.default_rng(0); R = []
    for K in (2, 3, 4):
        for r in (1.001, 1.05, 1.3, 2., 4.):
            for _ in range(20): w = g.dirichlet(np.ones(2 * K)) + .01; w /= w.sum(); R.append((r, (1 / np.mean([beta(w, r, g.permutation(2 * K)) for _ in range(20)], 0)).sum()))
    R = np.array(R); print(f'{len(R)} schedules with random weights: sum of 1/beta at most {R[:, 1].max():.4f}; by growth', {float(r): (round(float(R[R[:, 0] == r, 1].min()), 3), round(float(R[R[:, 0] == r, 1].max()), 4)) for r in np.unique(R[:, 0])}); assert R[:, 1].max() <= 1 + 1e-3
if __name__ == '__main__': upper(int(sys.argv[1]) if len(sys.argv) > 1 else 10000); lower()
