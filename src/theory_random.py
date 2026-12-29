"""Theorem 4 for randomised algorithms. (1) The inequality for pairs of arms on random orders of expansion: rho J_jl + J_lj / rho >= sum_{d,e <= D} min(rho / d^2, 1 / (rho e^2)) >= 2 ln D - |ln rho| - const.
(2) Randomised schedules on the 2K arms: every arm in turn is extended to a length that grows geometrically, with a random order and a random phase. a and b are the expected expansions over K d in a chain and in a corridor (constant in d by the random phase); (a - 1)(b - 1) >= 1."""
import numpy as np, itertools
g = np.random.default_rng(0); D = 400; d = np.arange(1, D + 1.); low = np.inf; n = 0
for t in range(3000):
    kind = t % 3; N = 2 * D
    if kind == 0: s = g.random(N) < g.random()                                     # independent steps
    elif kind == 1: s = np.repeat(np.arange(200) % 2, np.maximum(1, (g.uniform(1.01, 3) ** np.minimum(np.arange(200), 12) * g.random()).astype(int)))[:N] == 1   # growing blocks
    else: s = np.sin(np.cumsum(g.normal(size=N)) * g.uniform(.01, 1)) > g.uniform(-.9, .9)
    s = np.concatenate([s, np.ones(D, bool), np.zeros(D, bool)]) if g.random() < .5 else np.concatenate([s, np.zeros(D, bool), np.ones(D, bool)])
    x = np.flatnonzero(s)[:D]; y = np.flatnonzero(~s)[:D]                            # times at which the arms reach d = 1..D
    J, I = (np.searchsorted(y, x) / d ** 2).sum(), (np.searchsorted(x, y) / d ** 2).sum()
    for r in (.1, .5, 1, 3, 10): B = np.minimum(r / d[:, None] ** 2, 1 / (r * d[None] ** 2)).sum(); v = r * J + I / r; assert v >= B - 1e-9; low = min(low, B - 2 * np.log(D) + abs(np.log(r))); n += 1
print(f'{n} checks of the inequality for pairs of arms (D = {D}); right side minus (2 ln D - |ln rho|) at least {low:.2f}')
def schedule(K, p, r, order, m=400):
    """2K arms with weights p (corridors) and 1 - p (chains), turn i extends arm order[i mod 2K] to w r^(i + phase): expected total length at the moment an arm reaches d, divided by K d"""
    W = np.r_[np.full(K, p), np.full(K, 1 - p)][order]; k = 2 * K; ph = (np.arange(m) + .5) / m * k; out = np.zeros(k)
    for j in range(k):   # arm order[j] is extended at turns j + k z; depth d = 1
        i = np.ceil((-np.log(W[j]) / np.log(r) - ph - j) / k) * k + j; tot = np.ones(m)
        for l in range(k):
            if l != j: last = i - ((i - l) % k); tot += W[l] * r ** (last + ph)
        out[order[j]] = tot.mean() / K
    return out[K:].mean(), out[:K].mean()
R = []
for K in (2, 3, 4):
    for p, r in itertools.product((.1, .25, .5, .75, .9), (1.001, 1.05, 1.3, 2., 4.)): O = [schedule(K, p, r, g.permutation(2 * K)) for _ in range(20)]; a, b = np.mean(O, 0); R.append((K, p, r, a, b, (a - 1) * (b - 1)))
R = np.array(R); i = R[:, 5].argmin(); print(f'{len(R)} randomised schedules: (a-1)(b-1) between {R[:, 5].min():.4f} and {R[:, 5].max():.1f}; the smallest at K={R[i, 0]:.0f}, share {R[i, 1]}, growth {R[i, 2]}'); assert R[:, 5].min() > 1 - 5e-3
for p in (.25, .5, .75): z = R[(R[:, 1] == p) & (R[:, 2] == 1.001) & (R[:, 0] == 2)][0]; print(f'share {p}: a={z[3]:.3f}, b={z[4]:.3f}; insured search {1 / (1 - p):.3f}, {1 / p:.3f}')
