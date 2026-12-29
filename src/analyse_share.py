"""How large should the insured share be when LAMA is the guest? Independent runs: a task counts as solved within the limit L if LAMA needs at most (1 - share) L or the fastest of the four single searches at most share * L / 4.
30 s: the 827 fresh tasks (lama_clean.jsonl, fresh.jsonl). 300 s: the random half of 414 tasks (lama300.jsonl, l300.jsonl). The share .1 was fixed as the main comparison after .25, .5 and .75 had been computed for 30 s and before any other share. usage: analyse_share.py [30]      (30: only the first part)
Output: results/numbers_share.json, tables/share.tex"""
import os, sys, json, numpy as np, pandas as pd; from scipy.stats import binomtest
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results'); H = ['ff', 'add', 'cg', 'cea']; SH = [0, .05, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]; key = ['dom', 'task']; rd = lambda n: pd.DataFrame(map(json.loads, open(os.path.join(R, n))))
def load(a, l, top):
    a, l = rd(a), rd(l); l = l.set_index(key); assert not l.index.duplicated().any(); t = a[a.solved & (a.time <= top)].pivot(index=key, columns='cfg', values='time').reindex(l.index); ok = l.solved.astype(bool) & (l.time <= top); return t[H].min(axis=1).fillna(np.inf), l.total.where(ok, np.inf), t
def curve(best, lama, L):
    A, B = lama <= L, best <= L; out = dict(lama=int(A.sum()), single=int(B.sum()), either=int((A | B).sum()), lost_by_lama=int((B & ~A).sum()), share={})
    for s in SH:
        m = (lama <= (1 - s) * L) | (best <= s * L / 4) if s else A; w, q = int((m & ~A).sum()), int((A & ~m).sum()); out['share'][str(s)] = dict(solved=int(m.sum()), won=w, given_up=q, p=float(binomtest(w, w + q).pvalue) if w + q else 1., lost=int((B & ~m).sum()), promised=int((best <= s * L / 4).sum()))
    return out
b, l, _ = load('fresh.jsonl', 'lama_clean.jsonl', 30); assert len(b) == 827; N = {'30 s, 827 tasks': curve(b, l, 30)}
if sys.argv[1:] != ['30']:
    b, l, t = load('l300.jsonl', 'lama300.jsonl', 300); assert len(b) == 414
    for L in (10, 30, 60, 120, 300): N[f'{L} s, 414 tasks'] = curve(b, l, L) | dict(ins5=int((t['ins_t0.5'] <= L).sum()), alt=int((t.alt <= L).sum()))
    P = N['30 s, 827 tasks']; Q = {L: N[f'{L} s, 414 tasks'] for L in (10, 30, 60, 120, 300)}; pv = lambda p: '$<$.001' if p < .001 else f'{p:.3f}'.replace('0.', '.', 1) if p < 1 else '1'; rows = []
    for x in SH[1:-1]:
        d, e = P['share'][str(x)], Q[300]['share'][str(x)]; rows.append(('$\\lambda=' + f'{x}'.replace('0.', '.') + '$') + f" & {d['solved']} & {d['won']}:{d['given_up']} & {pv(d['p'])} & " + ' & '.join(str(Q[L]['share'][str(x)]['solved']) for L in Q) + f" & {e['won']}:{e['given_up']} & {pv(e['p'])}" + r'\\')
    ln = lambda n, k: f'{n} & {P[k]} & & & ' + ' & '.join(str(Q[L][k]) for L in Q) + r' & & \\'; f = lambda n, d: f"{n} & {d(P)} & & & " + ' & '.join(str(d(Q[L])) for L in Q) + r' & & \\'
    out = ['\\begin{tabular}{lrrrrrrrrrr}\n\\toprule\n& \\multicolumn{3}{c}{827 tasks, 30 s} & \\multicolumn{7}{c}{414 tasks}\\\\\\cmidrule(lr){2-4}\\cmidrule(l){5-11}\nshare insured & solved & only one & $p$ & 10 s & 30 s & 60 s & 120 s & 300 s & only one & $p$\\\\\\midrule', ln('none (LAMA alone)', 'lama')] + rows + [f('all (four searches in equal slices)', lambda d: d['share']['1']['solved']), '\\midrule', ln('LAMA or one of the four, chosen afterwards', 'either'), '\\bottomrule\n\\end{tabular}\n']
    open(os.path.join(os.path.dirname(R), 'tables', 'share.tex'), 'w', newline='\n').write('\n'.join(out))
    json.dump(N, open(os.path.join(R, 'numbers_share.json'), 'w'), indent=1)
for k, v in N.items(): print(k, {a: c for a, c in v.items() if a != 'share'}); print(pd.DataFrame(v['share']).T.to_string())
