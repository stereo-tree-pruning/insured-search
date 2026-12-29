"""Independent reference implementation of solo, alternation and insured search on explicit or implicit graphs, and machine checks of the results."""
import sys, heapq, itertools, random
class Goal(Exception): pass
class Lane:
    """GBFS with one list per heuristic in hs (one heuristic = solo search, several = alternation). step() returns the state it expands next."""
    def __init__(s, G, hs, tie): s.G, s.hs, s.tie = G, hs, tie; s.Q = [[] for _ in hs]; s.seen = set(); s.done = set(); s.c = itertools.count(); s.turn = 0; s.pops = []; s.add(G.init)
    def add(s, v):
        if v in s.seen: return
        s.seen.add(v); k = next(s.c); k = k if s.tie == 'fifo' else -k if s.tie == 'lifo' else random.random()
        for q, h in zip(s.Q, s.hs): heapq.heappush(q, (s.G.h(h, v), k, v))
    def next(s):
        K = len(s.hs)
        for a in range(K):
            j = (s.turn + a) % K
            while s.Q[j] and s.Q[j][0][2] in s.done: heapq.heappop(s.Q[j])
            if s.Q[j]: s.turn = (j + 1) % K; v = heapq.heappop(s.Q[j])[2]; s.done.add(v); s.pops.append((s.hs[j], v)); return v
        return None
class Search:
    """share = fraction of the real expansions for the solo lanes; 0 alternation, 1 independent lanes."""
    def __init__(s, G, hs, share, tie='fifo', limit=10**7):
        s.G = G; s.home = [Lane(G, [h], tie) for h in hs] if share > 0 else []; s.guest = Lane(G, hs, tie) if share < 1 else None; s.real = set(); s.nh = s.ng = 0; s.per = [0] * len(hs); s.share = share; s.limit = limit
        try:
            while len(s.real) < limit and s.step(): pass
            s.found = False
        except Goal: s.found = True
        s.n = len(s.real)
    def advance(s, L):
        """advance a lane until it expands a new state; free replays in between"""
        while True:
            v = L.next()
            if v is None: return False
            new = v not in s.real; s.real.add(v)
            for w in s.G.succ(v):
                if s.G.goal(w): raise Goal
                L.add(w)
            if new: return True
    def step_home(s):
        for i in sorted(range(len(s.home)), key=lambda i: s.per[i]):
            s.nh += 1; s.per[i] += 1
            if s.advance(s.home[i]): return True
            s.nh -= 1; s.per[i] = 10**9
        return False
    def step_guest(s):
        s.ng += 1
        if s.advance(s.guest): return True
        s.ng -= 1; return False
    def step(s):
        if s.guest is None: return s.step_home()
        if not s.home: return s.step_guest()
        a = s.nh * (1 - s.share) < s.ng * s.share; return (s.step_home() or s.step_guest()) if a else (s.step_guest() or s.step_home())
class Explicit:
    def __init__(s, adj, H, goals): s.adj, s.H, s.goals, s.init = adj, H, goals, 0
    def succ(s, v): return s.adj[v]
    def h(s, i, v): return s.H[i][v]
    def goal(s, v): return v in s.goals
def rand_graph(r):
    n = r.randint(8, 60); K = r.randint(2, 4); adj = [r.sample(range(n), min(n, r.randint(1, 3))) for _ in range(n)]; m = r.choice([3, 6, 20]); H = [[r.randint(0, m) for _ in range(n)] for _ in range(K)]; goals = {r.randrange(1, n)}
    for i in range(K):
        for g in goals: H[i][g] = 0
    return Explicit(adj, H, goals), K, n
def hwm(G, i, n):
    """bottleneck value of the best path from the initial state to a goal"""
    best = {0: G.h(i, 0)}; q = [(best[0], 0)]
    while q:
        d, v = heapq.heappop(q)
        if d > best[v]: continue
        for w in G.succ(v):
            if G.goal(w): return d
            e = max(d, G.h(i, w))
            if e < best.get(w, 10**9): best[w] = e; heapq.heappush(q, (e, w))
    return None
def reach(G, ok):
    S = {0}; q = [0]
    while q:
        v = q.pop()
        for w in G.succ(v):
            if w not in S and not G.goal(w) and ok(w): S.add(w); q.append(w)
    return S
def structure(seed):
    """Theorem 1: where solo and alternation can expand; alternation <= K min |L_i|; insured bounds for every share."""
    random.seed(seed); r = random.Random(seed); G, K, n = rand_graph(r); th = [hwm(G, i, n) for i in range(K)]
    if th[0] is None: return 0
    R = reach(G, lambda w: True); hs = list(range(K)); tie = r.choice(['fifo', 'lifo', 'random']); L = [{v for v in R if G.h(i, v) <= th[i]} | {0} for i in hs]; H = [reach(G, lambda w: G.h(i, w) <= th[i]) for i in hs]; T = []
    for i in hs:
        s = Search(G, [i], 0, tie); assert s.found and s.real <= H[i] and H[i] <= L[i]; T.append(s.n)
    A = Search(G, hs, 0, tie); assert A.found and all(v in L[i] for i, v in A.guest.pops); assert A.n <= K * min(len(x) for x in L)
    if tie != 'random':   # the bounds compare with the deterministic solo and alternation runs
        for lam in (.2, .5, .8): s = Search(G, hs, lam, tie); assert s.found and s.nh + s.ng == s.n and s.n <= A.n / (1 - lam) + 1 + 1e-9 and s.n <= K * min(T) / lam + 1 + 1e-9, (s.nh, s.ng, A.n, T, lam)
        s = Search(G, hs, 1, tie); assert s.n <= K * min(T)
    return 1
class Gate:
    """K corridors c_j (easy for h_j). The first corridor state also generates a gate z_j that is attractive for every other heuristic;
    expanding it opens K islands, island i with the lowest value of h_i. trap = number of switches of an island (2^trap states) or None for an endless chain."""
    def __init__(s, K, length=None, trap=None, goal=None): s.K, s.n, s.trap, s.g, s.init = K, length, trap, goal, ('I', 0, 0)
    def succ(s, v):
        a, i, k = v
        if a == 'I': return [('c', j, 1) for j in range(s.K)]
        if a == 'c': return [('c', i, k + 1)] + ([('z', i, 0)] if k == 1 else [])
        if a == 'z': return [('v', j, 0) for j in range(s.K)]
        return [('v', i, k + 1)] if s.trap is None else [('v', i, k ^ 1 << j) for j in range(s.trap)]
    def goal(s, v): return v == s.g if s.g else (v[0] == 'c' and v[2] == s.n)
    def h(s, j, v): a, i, k = v; return 5 if a == 'I' else (2 if i == j else 4) if a == 'c' else (4 if i == j else 1) if a == 'z' else (0 if i == j else 4)
class Help:
    """Sharing helps: n phases, phase t is informative for heuristic t mod K and a trap of size 2^n for the others."""
    def __init__(s, n, K): s.n, s.K, s.init = n, K, (0, 0)
    def succ(s, v): t, b = v; return [(t + 1, 0)] + [(t, b ^ 1 << j) for j in range(s.n)]
    def goal(s, v): return v[0] == s.n
    def h(s, j, v):
        t, b = v
        # informed heuristic of the phase that ends in t+1 prefers the exit, the others prefer to stay
        return 2 * (s.n - t) if (t - 1) % s.K == j or b == 0 and t == 0 else 2 * (s.n - t) + (3 if b == 0 else 0)
class Relay:
    """n rooms; room t opens for one lever setting code[t]; heuristic i sees the Hamming distance to it only if t = i mod K."""
    def __init__(s, n, m, K, code): s.n, s.m, s.K, s.code, s.init = n, m, K, code, (0, 0)
    def succ(s, v): t, x = v; return [(t, x ^ 1 << j) for j in range(s.m)] + ([(t + 1, 0)] if x == s.code[t] else [])
    def goal(s, v): return v[0] == s.n
    def h(s, i, v): t, x = v; return (s.m + 1) * (s.n - t) + (bin(x ^ s.code[t]).count('1') if t % s.K == i else 0)
def worst_code(n, m, K, i, tie):
    """adversary: in the rooms heuristic i does not see, the code is the last setting that the search expands"""
    code = []
    for t in range(n):
        if t % K == i: code.append((1 << m) - 1); continue
        class Blind(Relay):
            def succ(s, v): return [(0, v[1] ^ 1 << j) for j in range(m)]
        g = Blind(1, m, K, [0]); g.h = lambda i, v: 0; g.goal = lambda v: False; L = Lane(g, [0], tie); last = None
        while (v := L.next()) is not None:
            last = v[1]
            for w in g.succ(v): L.add(w)
        code.append(last)
    return code
if __name__ == '__main__':
    w = sys.argv[1]
    if w == 'structure': a, b = int(sys.argv[2]), int(sys.argv[3]); print('structure ok', sum(structure(s) for s in range(a, b)), 'of', b - a)
    if w == 'harm':
        for K in (2, 3):
            for n in range(4, 13 if K == 2 else 11): G = Gate(K, length=n, trap=n); T = [Search(G, [i], 0).n for i in range(K)]; print('harm', K, n, 'solo', T, 'alternation', Search(G, list(range(K)), 0).n, 'insured', Search(G, list(range(K)), .5).n, 'independent', Search(G, list(range(K)), 1).n, flush=True)
    if w == 'help':
        for K in (2, 3):
            for n in range(4, 13 if K == 2 else 11): G = Help(n, K); T = [Search(G, [i], 0).n for i in range(K)]; print('help', K, n, 'solo', T, 'alternation', Search(G, list(range(K)), 0).n, 'insured', Search(G, list(range(K)), .5).n, 'independent', Search(G, list(range(K)), 1).n, flush=True)
    if w == 'lower':
        for K in (2, 3, 5):
            for lam in (.2, .5, .75):
                s = Search(Gate(K), list(range(K)), lam, limit=20000); u = [sum(a == 'c' and i == j for a, i, k in s.real) for j in range(K)]; v = [sum(a == 'v' and i == j for a, i, k in s.real) for j in range(K)]
                A = Search(Gate(K, goal=('v', 0, 2000)), list(range(K)), 0).n; T = Search(Gate(K, goal=('c', 0, 2000)), [0], 0).n; na = Search(Gate(K, goal=('v', 0, 2000)), list(range(K)), lam).n; nt = Search(Gate(K, goal=('c', 0, 2000)), list(range(K)), lam).n
                print('lower', K, lam, 'corridors', u, 'islands', v, 'alternation', A, 'solo', T, 'a=%.3f (1/(1-lam)=%.3f) b=%.3f (1/lam=%.3f)' % (na / A, 1 / (1 - lam), nt / K / T, 1 / lam))
    if w == 'relay':
        for tie in ('fifo', 'lifo'):
            for K in (2, 3):
                for m in (4, 6, 8, 10):
                    for i in range(K): c = worst_code(2 * K, m, K, i, tie); G = Relay(2 * K, m, K, c); T = Search(G, [i], 0, tie).n; A = Search(G, list(range(K)), 0, tie).n; b = 2 * (K - 1) * 2 ** m; assert T >= b and A <= K * (m + 2) * 2 * K, (T, b, A); print('relay', tie, K, m, 'solo', i, T, '>=', b, 'alternation', A, flush=True)
