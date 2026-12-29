"""Exact Python copy of the gates task (src/family.py) for tiny sizes, with the searches of Definition 1 and Algorithm 1; first-in-first-out ties."""
import heapq, itertools, os
def gates(K, n, m):
    I = range(K); road = {}; toll = {}
    def r(a, b, c=1, p=None): (toll if p is not None else road).setdefault(a, []).append((b, c, p))
    for i in I:
        r('s', f'c{i}_1')
        for k in range(1, n): r(f'c{i}_{k}', f'c{i}_{k+1}' if k < n - 1 else 'g')
        for k in range(1, n - 1): r(f'c{i}_{k}', 'g', 3, i)
        r(f'c{i}_1', f'z{i}', n)
        for j in I: r(f'z{i}', f'v{j}', n if j == i else 1)
        r(f'v{i}', 'g', 1, i)
        for k in range(1, n): r(f'w{i}_{k}', f'w{i}_{k+1}')
        r(f'w{i}_{n}', f'v{i}')
    full = (1 << m) - 1
    def succ(s):
        l, P, L = s; o = [((b, P, L), c) for b, c, _ in road.get(l, [])] + [((b, P, L), c) for b, c, p in toll.get(l, []) if P >> p & 1]
        for i in I:
            if l == f'w{i}_{n}' and not P >> i & 1: o.append(((l, P | 1 << i, L), 1))
            if l == f'v{i}':
                o += [((l, P, L | 1 << j), 1) for j in range(m) if not L >> j & 1]
                if L == full: o.append(((f'w{i}_1', P, L), 1))
        return o
    def heur(i):   # projection onto the location and the permits other than i: levers and permit i are ignored
        ab = lambda s: (s[0], s[1] | 1 << i); locs = {'s', 'g'} | {b for d in (road, toll) for a in d for b in [a] + [x[0] for x in d[a]]} | {f'w{j}_1' for j in I}; N = [(l, P) for l in locs for P in range(1 << K) if P >> i & 1]; rev = {}
        for l, P in N:
            for (t, c) in succ((l, P, full)): rev.setdefault(ab(t), []).append(((l, P), c))
        D = {}; q = [(0, x) for x in N if x[0] == 'g']; heapq.heapify(q)
        while q:
            d, x = heapq.heappop(q)
            if x in D: continue
            D[x] = d
            for y, c in rev.get(x, []): y in D or heapq.heappush(q, (d + c, y))
        return lambda s: D.get(ab(s), 10 ** 9)
    return ('s', 0, 0), lambda s: [t for t, _ in succ(s)], lambda s: s[0] == 'g', [heur(i) for i in I]
class Lane:
    """one search with its own open lists; pop() gives its next state, feed() hands it the successors"""
    def __init__(s, H, s0): s.H, s.L, s.n, s.turn, s.seen, s.done = H, [[] for _ in H], itertools.count(), 0, {s0}, set(); s.push(s0)
    def push(s, x): k = next(s.n); [heapq.heappush(l, (h(x), k, x)) for l, h in zip(s.L, s.H)]
    def pop(s):
        l = s.L[s.turn]; s.turn = (s.turn + 1) % len(s.L)
        while True:
            x = heapq.heappop(l)[2]
            if x not in s.done: s.done.add(x); return x
    def feed(s, S):
        for t in S:
            if t not in s.seen: s.seen.add(t); s.push(t)
def alone(H, T):
    s0, succ, goal, _ = T; a = Lane(H, s0); k = 0
    while True:
        S = succ(a.pop()); k += 1
        if any(map(goal, S)): return k
        a.feed(S)
def insured(T, lam):
    s0, succ, goal, H = T; K = len(H); lanes = [Lane([h], s0) for h in H] + [Lane(H, s0)]; E = {}; c = [0] * (K + 1); ev = []
    while True:
        nh, ng = sum(c[:K]), c[K]; i = min(range(K), key=lambda j: c[j]) if (1 - lam) * nh < lam * ng else K; c[i] += 1; rep = []
        while True:
            x = lanes[i].pop()
            if x in E: rep.append(x); lanes[i].feed(E[x]); continue
            E[x] = succ(x); break
        ev.append((i, rep, x))
        if any(map(goal, E[x])): return ev, c
        lanes[i].feed(E[x])
if __name__ == '__main__':
    import json
    for r in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'family.json'))):
        if r['kind'] == 'gates' and r['K'] == 2 and r['m'] <= 12:
            T = gates(2, r['n'], r['m']); H = T[3]; print(r['m'], 'python', [alone([h], T) for h in H], alone(H, T), len(insured(T, .5)[0]), '| planner', r['solo0'], r['solo1'], r['alt'], r['ins'])
