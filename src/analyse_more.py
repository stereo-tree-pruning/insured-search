"""Further planning results: time limits up to 120 s, plan length, shares of the insured search by expansions, and a second run of the timed searches.
Reads results/{main,long,long_rest,lambda,repeat,second,fresh}.jsonl, writes tables/{limits,shares,second,fresh}.tex (each only when its runs are complete) and results/numbers_more.json."""
import os, json, numpy as np, pandas as pd
from scipy.stats import binomtest
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.join(H, 'results'); T = os.path.join(H, 'tables'); S = ['ff', 'add', 'cg', 'cea']; K = 4; N = {}
def rd(f, L):
    p = os.path.join(R, f); o = [json.loads(l) for l in open(p)] if os.path.exists(p) else []
    return pd.DataFrame([dict(id=r['dom'] + '/' + r['task'], dom=r['dom'], cfg=r['cfg'], t=r['time'] if r['solved'] and r['time'] is not None and r['time'] <= L else np.nan, n=r['exp'] if r['solved'] and r['time'] is not None and r['time'] <= L else np.nan, len=r['length'] if r['solved'] and r['time'] is not None and r['time'] <= L else np.nan, oom=r.get('oom', False)) for r in o], columns=['id', 'dom', 'cfg', 't', 'n', 'len', 'oom']).drop_duplicates(['id', 'cfg'], keep='last')
def pairs(o):
    """tasks solved by the first search only, by the second only, and the p-value of the exact paired test"""
    r = {}
    for a, b in (('ins_t0.5', 'alt'), ('ins_t0.75', 'alt'), ('ins_t0.5', 'slices'), ('ins_t0.75', 'slices'), ('ins_t0.5', 'ind_t'), ('ins_t0.75', 'ind_t'), ('ind_t', 'alt'), ('add', 'alt')): x, y = int((o[a] & ~o[b]).sum()), int((o[b] & ~o[a]).sum()); r[f'{a}|{b}'] = [x, y, float(f'{binomtest(x, x + y).pvalue:.2g}') if x + y else 1.]
    return r
D = rd('main.jsonl', 30); t = D.pivot(index='id', columns='cfg', values='t'); n = D.pivot(index='id', columns='cfg', values='n'); ln = D.pivot(index='id', columns='cfg', values='len'); dom = t.index.str.split('/').str[0]
NM = [('add', r'$h^{\mathrm{add}}$, best single search'), ('alt', 'alternation'), ('slices', 'equal time slices'), ('ind_t', 'separate lanes, shared states'), ('ins_t0.5', r'insured, $\lambda=.5$'), ('ins_t0.75', r'insured, $\lambda=.75$'), ('oracle', 'best of the four, chosen afterwards')]
# plan length: sum over tasks of shortest known length / length, and the median ratio where the search solves the task
ln = ln.drop(columns=['altpo', 'inspo_t0.5'], errors='ignore'); bl = ln.min(axis=1); N['length'] = {c: dict(score=round(float((bl / ln[c]).fillna(0).sum()), 1), med=round(float((ln[c] / bl).dropna().median()), 3), mean=round(float((ln[c] / bl).dropna().mean()), 3), solved=int(ln[c].notna().sum())) for c in ln}
both = ln[['alt', 'ins_t0.5', 'ins_t0.75', 'ind_t']].notna().all(axis=1); N['length_common'] = {c: round(float(np.exp(np.log(ln[c][both] / bl[both]).mean())), 3) for c in ('alt', 'ins_t0.5', 'ins_t0.75', 'ind_t')} | dict(n=int(both.sum()))
# why the alternation misses tasks that a single search solves: time per expansion against the single search with the fewest expansions, and islands
W = {(r['dom'] + '/' + r['task'], r['cfg']): r for r in map(json.loads, open(os.path.join(R, 'main.jsonl')))}; AU = {r['dom'] + '/' + r['task']: r for r in map(json.loads, open(os.path.join(R, 'audit.jsonl')))}; o = []
for i in t.index[t.alt.isna() & t[S].notna().any(axis=1)]:
    b = n.loc[i, S].astype(float).idxmin(); a = W[i, 'alt']; w = W[i, b]; u = AU.get(i, {}).get('stat'); hw = [int(v) for v in AU[i]['hwm'].split(',')] if u else []; o.append((a['time'] / a['exp'] / (max(w['time'], 1e-3) / w['exp']), a['exp'] / w['exp'], sum(u['foreign'][j] for j in range(4) if hw[j] >= 0) / max(1, sum(u['guest_pops'][j] for j in range(4) if hw[j] >= 0)) if u else np.nan))
o = np.array(o, float); N['missed'] = dict(n=len(o), slowdown=[round(float(v), 1) for v in np.nanquantile(o[:, 0], [.25, .5, .75])], fewer_expansions=int((o[:, 1] < 1).sum()), over_K=int((o[:, 1] > K).sum()), with_islands=int((o[:, 2] > 0).sum()), islands_over_half=int((o[:, 2] > .5).sum()))
# time limits: one 120-second run per task and search (long.jsonl: tasks unsolved in the main experiment, long_rest.jsonl: the others); every count comes from these runs alone
X = pd.concat([rd('long.jsonl', 120), rd('long_rest.jsonl', 120)]).drop_duplicates(['id', 'cfg'], keep='last'); LC = S + ['alt', 'ind_t', 'ins_t0.5', 'ins_t0.75']; need = len(LC) * len(t); print('120-second runs', len(X), 'of', need)
if len(X) == need:
    u = X.pivot(index='id', columns='cfg', values='t').reindex(t.index)[LC]; N['long'] = dict(runs=len(X), oom={c: int(v) for c, v in X.groupby('cfg').oom.sum().items()}); u['oracle'] = u[S].min(axis=1); u['slices'] = K * u['oracle']; L = []; LT = (5, 10, 30, 60, 120)
    for c, nm in NM: v = [int((u[c] <= l).sum()) for l in LT]; N['long'][c] = v; L.append(f'{nm} & ' + ' & '.join(map(str, v)) + r'\\')
    N['long']['singles'] = {c: [int((u[c] <= l).sum()) for l in LT] for c in S}; o = u <= 120; N['long']['vs'] = pairs(o); N['long']['lost_gained'] = {c: [int((o.oracle & ~o[c]).sum()), int((o[c] & ~o.oracle).sum())] for c in LC[4:] + ['slices']}
    open(f'{T}/limits.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrr}\n\\toprule\n& \\multicolumn{5}{c}{tasks solved within}\\\\\\cmidrule(lr){2-6}\nsearch & ' + ' & '.join(f'{l}\\,s' for l in LT) + '\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
# shares by expansions
Y = rd('lambda.jsonl', 30)
if len(Y):
    m = Y.pivot(index='id', columns='cfg', values='n').reindex(t.index); ra = rd('repeat.jsonl', 30).pivot(index='id', columns='cfg', values='n').reindex(t.index)['alt']; m['ins_e0.5'] = m['ins_e0.5'] if 'ins_e0.5' in m else n['ins_e0.5']; bn = n[S].min(axis=1); L = []; m['alt'] = ra      # all rows from runs under the same light load; counts of expansions do not depend on it
    for c, l, nm in (('alt', 0, r'0 (alternation)'), ('ins_e0.25', .25, '.25'), ('ins_e0.5', .5, '.5'), ('ins_e0.75', .75, '.75')):
        r = (m[c] / bn).dropna(); q = (m[c] / m['alt']).dropna(); w = ((m[c] - 1) / np.minimum(m['alt'].fillna(np.inf) / (1 - l), (K * bn).fillna(np.inf) / l if l else np.inf)).dropna(); assert w.max() <= 1 + 1e-9; N[c] = dict(solved=int(m[c].notna().sum()), med=round(float(r.median()), 2), p95=round(float(r.quantile(.95)), 2), max=round(float(r.max()), 1), med_alt=round(float(q.median()), 2), bound=round(float(w.max()), 4), n=len(w)); z = N[c]; L.append(f"{nm} & {z['solved']} & {z['med']:.2f} & {z['p95']:.2f} & {z['max']:.1f} & {z['med_alt']:.2f} & " + ('--' if not l else f"{z['bound']:.3f}") + r'\\')
    if len(Y) == 3 * len(t): open(f'{T}/shares.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrrr}\n\\toprule\n& & \\multicolumn{3}{c}{expansions / best single} & / altern. & / bound\\\\\\cmidrule(lr){3-5}\n$\\lambda$ & solved & median & 95\\% & max. & median & max.\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
# second run of eight searches under one load; the first run beside it
V = rd('second.jsonl', 30)
if len(V) == 8 * len(t):
    v = V.pivot(index='id', columns='cfg', values='t').reindex(t.index); L = []; N['second'] = {}
    def side(a):
        a = a.copy(); a['oracle'] = a[S].min(axis=1); a['slices'] = (K * a['oracle']).where(K * a['oracle'] <= 30); u = a['oracle'].notna(); return {c: (int(a[c].notna().sum()), int((u & a[c].isna()).sum()), int((~u & a[c].notna()).sum())) for c in S + ['alt', 'slices', 'ind_t', 'ins_t0.5', 'ins_t0.75', 'oracle']}
    A, B = side(t[list(v)]), side(v); w = v.copy(); w['slices'] = (K * w[S].min(axis=1)).where(K * w[S].min(axis=1) <= 30); N['second_pairs'] = pairs(w.notna())
    w = t.copy(); w['slices'] = (K * w[S].min(axis=1)).where(K * w[S].min(axis=1) <= 30); N['main_pairs'] = pairs(w.notna())
    for c, nm in (('ff', r'$h^{\mathrm{FF}}$'), ('add', r'$h^{\mathrm{add}}$'), ('cg', r'$h^{\mathrm{CG}}$'), ('cea', r'$h^{\mathrm{cea}}$'), ('alt', 'alternation'), ('slices', 'equal time slices'), ('ind_t', 'separate lanes, shared states'), ('ins_t0.5', r'insured, $\lambda=.5$'), ('ins_t0.75', r'insured, $\lambda=.75$'), ('oracle', 'best of the four, chosen afterwards')): N['second'][c] = dict(first=A[c], second=B[c]); L.append(f'{nm} & ' + ' & '.join(map(str, A[c] + B[c])) + r'\\')
    open(f'{T}/second.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrrr}\n\\toprule\n& \\multicolumn{3}{c}{first run} & \\multicolumn{3}{c}{second run}\\\\\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\nsearch & solved & lost & gained & solved & lost & gained\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
Z = rd('repeat.jsonl', 30)
if len(Z):
    z = Z.pivot(index='id', columns='cfg', values='t').reindex(t.index); N['repeat'] = {}
    for c in z: a, b = t[c].notna(), z[c].notna(); q = (z[c] / t[c]).dropna(); q = q[t[c] > .5]; N['repeat'][c] = dict(first=int(a.sum()), second=int(b.sum()), only_first=int((a & ~b).sum()), only_second=int((b & ~a).sum()), ratio_med=round(float(q.median()), 3), ratio_q=[round(float(v), 3) for v in q.quantile([.05, .95])], n=len(q))
# the guarantee of the timed variant on real runs: total time against min(time of alternation / (1 - share), K * fastest single / share). The proof assumes that no step of a lane is slower than in the search it replays
def timed(a):
    b, g, o = a[S].min(axis=1).fillna(np.inf), a['alt'].fillna(np.inf), {}
    for c, l in (('ins_t0.25', .25), ('ins_t0.5', .5), ('ins_t0.75', .75), ('ind_t', 1.)):
        if c not in a: continue
        B = np.minimum(g / (1 - l) if l < 1 else np.inf, K * b / l); s = a[c].notna(); r = (a[c] / B)[s & (B >= 1) & np.isfinite(B)]; o[c] = dict(n=len(r), med=round(float(r.median()), 2), p90=round(float(r.quantile(.9)), 2), p95=round(float(r.quantile(.95)), 2), max=round(float(r.max()), 2), over=int((r > 1).sum()), promised=int((B <= 30).sum()), promised_unsolved=int((~s & (B <= 30)).sum()), beyond=int((s & (B > 30)).sum()))
    return o
N['time_bound'] = timed(t)
if len(V) == 8 * len(t): N['time_bound_second'] = timed(v)
# a disjoint sample of tasks, run after the method was fixed
FR = rd('fresh.jsonl', 30)
if len(FR) and os.path.exists(f'{R}/fresh.log') and any(x.startswith('done') for x in open(f'{R}/fresh.log')):
    w = FR.pivot(index='id', columns='cfg', values='t'); w['oracle'] = w[S].min(axis=1); w['slices'] = (K * w['oracle']).where(K * w['oracle'] <= 30); d = w.index.str.split('/').str[0]; so = w.notna(); u = so['oracle']; L = []; N['fresh'] = dict(tasks=len(w), domains=int(d.nunique()), time_bound=timed(w))
    for c, nm in [(c, x) for c, x in (('ff', r'$h^{\mathrm{FF}}$'), ('add', r'$h^{\mathrm{add}}$'), ('cg', r'$h^{\mathrm{CG}}$'), ('cea', r'$h^{\mathrm{cea}}$'), ('alt', 'alternation'), ('slices', 'equal time slices'), ('ind_t', 'separate lanes, shared states'), ('ins_t0.5', r'insured, $\lambda=.5$'), ('ins_t0.75', r'insured, $\lambda=.75$'), ('oracle', 'best of the four, chosen afterwards'))]:
        z = so[c]; r = dict(solved=int(z.sum()), score=round(float(z.groupby(d).mean().sum()), 1), lost=int((u & ~z).sum()), gained=int((z & ~u).sum())); N['fresh'][c] = r; L.append(f"{nm} & {r['solved']} & {r['score']} & {r['lost']} & {r['gained']}" + r'\\' + (r'\midrule' if c in ('cea', 'ins_t0.75') else ''))
    N['fresh']['pairs'] = pairs(so)
    open(f'{T}/fresh.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrr}\n\\toprule\n& & domain & \\multicolumn{2}{c}{against the four}\\\\\\cmidrule(lr){4-5}\nsearch & solved & score & lost & gained\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
# preferred operators once more, on both samples; on the disjoint sample also against the single searches with preferred operators
def duel(o, a, b): x, y = int((o[a] & ~o[b]).sum()), int((o[b] & ~o[a]).sum()); return [x, y, float(f'{binomtest(x, x + y).pvalue:.2g}') if x + y else 1.]
PO = rd('second_po.jsonl', 30)
if len(PO) == 4 * len(t) and len(V) == 8 * len(t): o = PO.pivot(index='id', columns='cfg', values='t').notna(); a = v[S].min(axis=1); o['slices'] = (K * a <= 30).reindex(o.index); o['alt'] = v['alt'].notna().reindex(o.index); o['ins_t0.5'] = v['ins_t0.5'].notna().reindex(o.index); o['ins_t0.75'] = v['ins_t0.75'].notna().reindex(o.index); N['second_po'] = {c: int(o[c].sum()) for c in o} | {f'{x}|{y}': duel(o, x, y) for x, y in (('inspo_t0.5', 'altpo'), ('inspo_t0.5', 'fdaltpo'), ('inspo_t0.5', 'slices'), ('inspo_t0.5', 'ins_t0.5'), ('altpo', 'alt'), ('fdaltpo', 'altpo'), ('fdalt', 'alt'), ('fdaltpo', 'fdalt'), ('ins_t0.5', 'fdalt'), ('ins_t0.75', 'fdalt'))}; print('second_po', N['second_po'])
PO = rd('fresh_po.jsonl', 30); SP = [c + 'po' for c in S]
if 'fresh' in N and len(PO) == 8 * N['fresh']['tasks']:
    q = PO.pivot(index='id', columns='cfg', values='t'); f0 = FR.pivot(index='id', columns='cfg', values='t').reindex(q.index); q['oraclepo'] = q[SP].min(axis=1); q['slicespo'] = (K * q.oraclepo).where(K * q.oraclepo <= 30); z = K * f0[S].min(axis=1); q['slices'] = z.where(z <= 30); q['ind_t'] = f0['ind_t']; q['ins_t0.5'] = f0['ins_t0.5']; q['ins_t0.75'] = f0['ins_t0.75']; q['alt'] = f0['alt']; o = q.notna(); d = q.index.str.split('/').str[0]; u = o.oraclepo; L = []
    N['fresh_po'] = {f'{x}|{y}': duel(o, x, y) for x, y in (('fdalt', 'alt'), ('fdaltpo', 'altpo'), ('fdaltpo', 'fdalt'), ('ins_t0.5', 'fdalt'), ('ins_t0.75', 'fdalt'), ('ind_t', 'fdalt'), ('slices', 'fdalt'), ('inspo_t0.5', 'fdaltpo'), ('inspo_t0.5', 'altpo'), ('inspo_t0.5', 'slicespo'), ('inspo_t0.5', 'slices'), ('inspo_t0.5', 'ind_t'), ('inspo_t0.5', 'ins_t0.5'), ('altpo', 'alt'), ('slicespo', 'altpo'), ('slicespo', 'slices'))}
    for c, nm in (('ffpo', r'$h^{\mathrm{FF}}$'), ('addpo', r'$h^{\mathrm{add}}$'), ('cgpo', r'$h^{\mathrm{CG}}$'), ('ceapo', r'$h^{\mathrm{cea}}$'), ('altpo', 'alternation'), ('fdaltpo', "Fast Downward's alternation"), ('slicespo', 'equal time slices'), ('inspo_t0.5', r'insured, $\lambda=.5$'), ('oraclepo', 'best of the four, chosen afterwards')): r = dict(solved=int(o[c].sum()), score=round(float(o[c].groupby(d).mean().sum()), 1), lost=int((u & ~o[c]).sum()), gained=int((o[c] & ~u).sum())); N['fresh_po'][c] = r; L.append(f"{nm} & {r['solved']} & {r['score']} & {r['lost']} & {r['gained']}" + r'\\' + (r'\midrule' if c in ('ceapo', 'inspo_t0.5') else ''))
    print('fresh_po', N['fresh_po']); open(f'{T}/preferred.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrr}\n\\toprule\n& & domain & \\multicolumn{2}{c}{against the four}\\\\\\cmidrule(lr){4-5}\nsearch & solved & score & lost & gained\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
# the pool of seven on the disjoint sample; the first four single searches and the searches with four heuristics are those of fresh.jsonl
F7 = rd('fresh7.jsonl', 30); WK = ['hmax', 'gc', 'blind']
if 'fresh' in N and len(F7) == 6 * N['fresh']['tasks']:
    q = pd.concat([FR.pivot(index='id', columns='cfg', values='t'), F7.pivot(index='id', columns='cfg', values='t')], axis=1); a4, a7 = q[S].min(axis=1), q[S + WK].min(axis=1); q['slices'] = (4 * a4).where(4 * a4 <= 30); q['slices7'] = (7 * a7).where(7 * a7 <= 30); o = q.notna(); d = q.index.str.split('/').str[0]; u4, u7 = o[S].any(axis=1), o[S + WK].any(axis=1); L = []; N['fresh7'] = dict(tasks=len(o), union4=int(u4.sum()), union7=int(u7.sum()), single={c: int(o[c].sum()) for c in S + WK}, pairs={f'{x}|{y}': duel(o, x, y) for x, y in (('ins7_t0.5', 'alt7'), ('ind7_t', 'alt7'), ('ins7_t0.5', 'slices7'), ('ind7_t', 'slices7'), ('ins7_t0.5', 'ins_t0.5'), ('slices7', 'slices'), ('alt7', 'alt'))})
    row = lambda c, u: dict(solved=int(o[c].sum()), score=round(float(o[c].groupby(d).mean().sum()), 1), lost=int((u & ~o[c]).sum()), gained=int((o[c] & ~u).sum())); cl = lambda r: ' & '.join(f'{r[k]}' for k in ('solved', 'score', 'lost', 'gained'))
    for c, c7, nm in (('alt', 'alt7', 'alternation'), ('slices', 'slices7', 'equal time slices'), ('ind_t', 'ind7_t', 'separate lanes, shared states'), ('ins_t0.5', 'ins7_t0.5', r'insured, $\lambda=.5$')): N['fresh7'][c], N['fresh7'][c7] = row(c, u4), row(c7, u7); L.append(f"{nm} & {cl(N['fresh7'][c])} & {cl(N['fresh7'][c7])}" + r'\\')
    print('fresh7', N['fresh7']); open(f'{T}/pool_fresh.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrrrrr}\n\\toprule\n& \\multicolumn{4}{c}{four heuristics} & \\multicolumn{4}{c}{seven heuristics}\\\\\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nsearch & solved & score & lost & gained & solved & score & lost & gained\\\\\\midrule\n' + '\n'.join(L) + f"\n\\midrule\nany single search & {N['fresh7']['union4']} & & & & {N['fresh7']['union7']} & & & \\\\" + '\n\\bottomrule\n\\end{tabular}\n')
# both samples together: second run of the first sample and the disjoint sample, each under its own even load. Not a test fixed beforehand
if 'fresh' in N and len(V) == 8 * len(t):
    q = pd.concat([v, FR.pivot(index='id', columns='cfg', values='t')[list(v)]]); z = K * q[S].min(axis=1); q['slices'] = z.where(z <= 30); o = q.notna(); u = o[S].any(axis=1); N['pooled'] = dict(tasks=len(o), solved={c: int(o[c].sum()) for c in o}, lost_gained={c: [int((u & ~o[c]).sum()), int((o[c] & ~u).sum())] for c in ('alt', 'slices', 'ind_t', 'ins_t0.5', 'ins_t0.75')}, pairs=pairs(o)); print('pooled', N['pooled'])
# the same shares of time without shared states: the shared search and the single searches run independently, computed from their own runs like the equal time slices. A task counts as solved if the
# shared search needs at most (1 - share) * 30 s or the fastest single search at most share * 30 / K s; this portfolio has the bound of the theorem as well, so the comparison shows what sharing states adds
def apart(q, g, cs, l): b = q[cs].min(axis=1).fillna(np.inf); x = np.minimum(q[g].fillna(np.inf) / (1 - l), len(cs) * b / l); return x.where(x <= 30)
P1, P7, W7 = rd('second_po.jsonl', 30), rd('pool7.jsonl', 30), rd('weak.jsonl', 30); pv = lambda x: x.pivot(index='id', columns='cfg', values='t')
if all(len(x) for x in (P1, PO, P7, W7, F7)) and 'fresh' in N and 'fresh7' in N and 'fresh_po' in N and len(V) == 8 * len(t):
    q1 = pd.concat([v, pv(P1), pv(P7), pv(W7)], axis=1); q2 = pd.concat([pv(FR), pv(PO), pv(F7)], axis=1); assert len(q1) == len(t) and len(q2) == N['fresh']['tasks'] and q1.columns.is_unique and q2.columns.is_unique; L = []; N['portfolio'] = {}
    for key, i, g, cs, l, nm in (('.5', 'ins_t0.5', 'alt', S, .5, r'four heuristics, $\lambda=.5$'), ('.75', 'ins_t0.75', 'alt', S, .75, r'four heuristics, $\lambda=.75$'), ('po', 'inspo_t0.5', 'altpo', S, .5, r'guest with preferred operators, $\lambda=.5$'), ('7', 'ins7_t0.5', 'alt7', S + WK, .5, r'seven heuristics, $\lambda=.5$')):
        z = []
        for q in (q1, q2): o = pd.DataFrame(dict(a=q[i].notna(), b=apart(q, g, cs, l).notna())); z.append([int(o.a.sum()), int(o.b.sum())] + duel(o, 'a', 'b'))
        N['portfolio'][key] = dict(first=z[0], fresh=z[1]); L.append(nm + ''.join(f' & {x[0]} & {x[1]} & {x[2]}:{x[3]} & {x[4]:.2f}'.replace('& 0.', '& .') for x in z) + r'\\')
    open(f'{T}/portfolio.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrrrrr}\n\\toprule\n& \\multicolumn{4}{c}{first sample} & \\multicolumn{4}{c}{fresh tasks}\\\\\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nsearch & insured & independent & only one & $p$ & insured & independent & only one & $p$\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n')
# expansions saved by sharing states: insured search charged by expansions against the same schedule over independent searches. Runs stopped at the time limit enter with the expansions they had made, a
# lower bound; only tasks where a finished run decides the schedule count
def sched(g, h, l): H = min((x, j) for j, x in enumerate(h)); H = K * (H[0] - 1) + H[1] + 1; return min((g + np.ceil(l * (g - 1) / (1 - l) - 1e-9), 0), (H + np.floor((1 - l) * (H - 1) / l + 1e-9) + 1, 1))
Q = {(r['dom'] + '/' + r['task'], r['cfg']): r for f in ('main.jsonl', 'lambda.jsonl') for r in map(json.loads, open(os.path.join(R, f)))}; N['sharing_saves'] = {}
for c, l in (('ins_e0.25', .25), ('ins_e0.5', .5), ('ins_e0.75', .75)):
    z = []
    for i in t.index:
        r = Q.get((i, c)); w = [Q[i, x] for x in ['alt'] + S]
        if r is None or not r['solved'] or any(x['exp'] is None for x in w): continue
        e = [x['exp'] + (not x['solved']) for x in w]; y, who = sched(e[0], e[1:], l); done = w[0]['solved'] if who == 0 else w[1 + min((x, j) for j, x in enumerate(e[1:]))[1]]['solved']
        if done: z.append(r['exp'] / y)
    N['sharing_saves'][c] = dict(n=len(z), med=round(float(np.median(z)), 3), q=[round(float(x), 3) for x in np.quantile(z, [.05, .25, .75, .95])], max=round(float(max(z)), 3))
print('portfolio', N.get('portfolio'), N['sharing_saves'])
json.dump(N, open(f'{R}/numbers_more.json', 'w'), indent=1); print(json.dumps(N)[:4000])
