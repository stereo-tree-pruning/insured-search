"""Tests with domains as units, and unequal shares.   usage: analyse_domains.py
Tests: for two searches and every domain the difference of the numbers of solved tasks; the sign of a domain's difference is exchangeable if the two searches are equally good there. Two-sided p from 100,000 random sign flips of whole domains, next to the test of the paper, which treats tasks as independent
Shares: components are alternation and the four single searches; a portfolio with shares w solves a task if some component i needs at most 30 w_i seconds. Grid of step .1 over all shares, chosen on the first sample (ties: closest to equal shares), evaluated on the fresh tasks. The grid, the criterion and the split were fixed before the first run"""
import json, itertools, os, numpy as np, pandas as pd; from scipy.stats import binomtest
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = ['ff', 'add', 'cg', 'cea']; N = {}
def load(f):
    d = pd.DataFrame([json.loads(l) for l in open(f'{H}/results/{f}.jsonl')]); d['id'] = d.dom + '/' + d.task; d = d.drop_duplicates(['id', 'cfg'], keep='last'); d.loc[~(d.solved & (d.time <= 30)), 'time'] = np.nan; return d.pivot(index='id', columns='cfg', values='time')
def flip(a, b, B=100000):
    x = (a.astype(int) - b.astype(int)); dom = x.index.str.split('/').str[0]; v = x.groupby(dom).sum().to_numpy().astype(float); v = v[v != 0]; w, l = int((x > 0).sum()), int((x < 0).sum())
    if not len(v): return dict(won=w, lost=l, domains=[0, 0], p_tasks=1., p_domains=1.)
    g = np.random.default_rng(0); r = np.abs(np.concatenate([g.choice([-1., 1.], (B // 10, len(v))) @ v for _ in range(10)])); return dict(won=w, lost=l, domains=[int((v > 0).sum()), int((v < 0).sum())], p_tasks=float(f'{binomtest(w, w + l).pvalue:.3g}'), p_domains=float(f'{(1 + (r >= abs(v.sum()) - 1e-9).sum()) / (B + 1):.3g}'))
first, fresh = load('second'), load('fresh'); print(list(fresh.columns), len(first), len(fresh)); fresh_po = load('fresh_po'); pdb = load('pdb_fresh')
for nm, t, K, SS in (('first', first, 4, S), ('fresh', fresh, 4, S), ('projections', pdb, 4, [f'pdb{i}' for i in (1, 2, 3, 4)])):
    o = t.notna().copy(); o['slices'] = (4 * t[SS].min(axis=1)) <= 30
    for l in (.5, .75): o[f'portfolio{l}'] = np.minimum(t.alt.fillna(np.inf) / (1 - l), 4 * t[SS].min(axis=1).fillna(np.inf) / l) <= 30
    P = [(a, b) for a, b in (('ins_t0.5', 'alt'), ('ins_t0.75', 'alt'), ('ind_t', 'alt'), ('ins_t0.5', 'slices'), ('ins_t0.75', 'slices'), ('ind_t', 'slices'), ('alt', 'slices'), ('ins_t0.5', 'portfolio0.5'), ('ins_t0.75', 'portfolio0.75')) if a in o and b in o]; N[nm] = {f'{a}|{b}': flip(o[a], o[b]) for a, b in P} | {'solved': {k: int(v) for k, v in o.sum().items()}}
def lama(f):
    try: t = load(f)
    except Exception as e: return print(f, e)
    print(f, list(t.columns), len(t)); o = t.notna(); return o
for f in ('lama_clean', 'lama300', 'l300'): lama(f)
C = ['alt'] + S; X = np.array([c for c in itertools.product(range(11), repeat=5) if sum(c) == 10]) / 10
def solved(t, w): T = t[C].fillna(np.inf).to_numpy(); return (T[None] <= 30 * w[:, None, :] + 1e-12).any(2)
A = solved(first, X); s = A.sum(1); eq = np.array([.2] * 5); best = np.flatnonzero(s == s.max()); w = X[best[np.abs(X[best] - eq).sum(1).argmin()]]; dom = first.index.str.split('/').str[0]; U = sorted(set(dom)); g = np.random.default_rng(0); fold = dict(zip(g.permutation(U), itertools.cycle(range(10)))); cv = np.zeros(len(first), bool); fd = np.array([fold[d] for d in dom])
for k in range(10): z = A[:, fd != k].sum(1); b = np.flatnonzero(z == z.max()); j = b[np.abs(X[b] - eq).sum(1).argmin()]; cv[fd == k] = A[j][fd == k]
o = fresh.notna(); L = pd.Series(solved(fresh, w[None])[0], index=fresh.index); E = pd.Series(solved(fresh, np.array([[0, .25, .25, .25, .25]]))[0], index=fresh.index); E5 = pd.Series(solved(fresh, eq[None])[0], index=fresh.index); F = solved(fresh, X).sum(1); one = max(S, key=lambda c: first[c].notna().sum())
N['shares'] = dict(components=C, chosen=w.tolist(), first_best=int(s.max()), first_equal4=int(solved(first, np.array([[0, .25, .25, .25, .25]]))[0].sum()), first_cv=int(cv.sum()), n_best=len(best), fresh_chosen=int(L.sum()), fresh_equal4=int(E.sum()), fresh_equal5=int(E5.sum()), fresh_best_possible=int(F.max()), fresh_best_shares=X[F.argmax()].tolist(), rank_on_fresh=int((F > L.sum()).sum() + 1), of=len(X), chosen_vs_equal4=flip(L, E), chosen_vs_alt=flip(L, o.alt), chosen_vs_ins5=flip(L, o['ins_t0.5']), best_single_first=one, fresh_single={c: int(o[c].sum()) for c in S})
print(json.dumps(N, indent=0)); json.dump(N, open(f'{H}/results/numbers_domains.json', 'w'), indent=1)
