"""Every comparison of table pairs with whole domains as units.   usage: table_domains.py
Reads the run files, checks that the counts are those of tables/pairs.tex, adds the p-value of random sign flips of whole domains (100,000 flips, seed 0) and writes results/numbers_pairs_domains.json and tables_color/pairs_dom.tex"""
import json, os, re, numpy as np, pandas as pd; from scipy.stats import binomtest
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = ['ff', 'add', 'cg', 'cea']; W = ['hmax', 'gc', 'blind']; i, j, a, s = 'ins_t0.5', 'ins_t0.75', 'alt', 'slices'
def load(L, *F):
    d = pd.DataFrame([json.loads(l) for f in F for l in open(f'{H}/results/{f}.jsonl')]); d['id'] = d.dom + '/' + d.task; d = d.drop_duplicates(['id', 'cfg'], keep='last'); d.loc[~(d.solved & (d.time <= L)), 'time'] = np.nan; return d.pivot(index='id', columns='cfg', values='time')
def flip(x, y, B=100000):
    x = x.astype(int) - y.astype(int); w, l = int((x > 0).sum()), int((x < 0).sum()); v = x.groupby(x.index.str.split('/').str[0]).sum().to_numpy().astype(float); v = v[v != 0]
    if w + l == 0: return [0, 0, 1., 0, 0, 1.]
    g = np.random.default_rng(0); r = np.abs(np.concatenate([g.choice([-1., 1.], (B // 10, len(v))) @ v for _ in range(10)])); return [w, l, float(binomtest(w, w + l).pvalue), int((v > 0).sum()), int((v < 0).sum()), float((1 + (r >= abs(v.sum()) - 1e-9).sum()) / (B + 1)) if len(v) else 1.]
def rows(t, L, c, SS):
    """c: names of insured .5, insured .75, alternation"""
    o = t.notna().copy(); o['slices'] = len(SS) * t[SS].min(axis=1) <= L; return [flip(o[x], o[y]) if x else None for x, y in ((c[0], c[2]), (c[0], s), (c[1], c[2]), (c[1], s))]
pv = lambda p: '$<$.0001' if p < 1e-4 else '1.00' if p > .995 else (f'{p:.4f}' if p < .0095 else f'{p:.3f}' if p < .0995 else f'{p:.2f}').lstrip('0')
if __name__ == '__main__':
    main = load(30, 'main'); fresh = load(30, 'fresh'); N3 = (i, j, a); l3 = load(300, 'l300')
    F = [('first sample, first run', rows(main, 30, N3, S)), ('first sample, second run', rows(load(30, 'second'), 30, N3, S)), ('first sample, 120 seconds', rows(load(120, 'long', 'long_rest'), 120, N3, S)),
         ('first sample, seven hand-made', rows(load(30, 'second', 'weak', 'pool7')[S + W + ['alt7', 'ins7_t0.5']], 30, ('ins7_t0.5', None, 'alt7'), S + W)), ('fresh tasks, four hand-made', rows(fresh, 30, N3, S)), ('fresh tasks, half of them, 300 seconds', rows(l3, 300, N3, S)),
         ('fresh tasks, preferred operators', rows(load(30, 'fresh_po'), 30, ('inspo_t0.5', None, 'altpo'), [c + 'po' for c in S])), ('fresh tasks, seven hand-made', rows(load(30, 'fresh', 'fresh7'), 30, ('ins7_t0.5', None, 'alt7'), S + W)),
         ('fresh tasks, four random projections', rows(load(30, 'pdb_fresh'), 30, N3, [f'pdb{k}' for k in (1, 2, 3, 4)])), ('fresh tasks, four by a language model', rows(load(30, 'written_fresh'), 30, N3, [c for c in load(30, 'written_fresh').columns if c not in (a, i, j, 'ind_t')]))]
    old = open(f'{H}/tables/pairs.tex').read(); bad = 0; out = []
    for k, (n, r) in enumerate(F):
        was = re.findall(r'(\d+):(\d+)', re.search(re.escape(n) + r' &(.*)', old)[1]); now = [(str(x[0]), str(x[1])) for x in r if x]; bad += was != now; print(n, 'same counts' if was == now else ('DIFFERENT', was, now), [round(x[5], 4) for x in r if x], [tuple(x[3:5]) for x in r if x])
        out.append((r'\rowcolor{tabzebra}' if k % 2 else '') + n + ' & ' + ' & '.join('-- & -- & --' if x is None else f'{x[0]}:{x[1]} & {pv(x[2])} & {pv(x[5])}' for x in r) + r'\\' + ('\n\\midrule' if k == 3 else ''))
    P = {'four hand-made': rows(fresh, 30, (i, j, a), S)}; o = main.notna(); o['slices'] = 4 * main[S].min(axis=1) <= 30; q = fresh.notna(); q['slices'] = 4 * fresh[S].min(axis=1) <= 30; z = load(30, 'pdb_fresh'); u = z.notna(); u['slices'] = 4 * z[[f'pdb{k}' for k in (1, 2, 3, 4)]].min(axis=1) <= 30; f1 = flip(q['ind_t'], q[a]); X = {'first|alt|slices': flip(o[a], o[s]), 'first|ind|alt': flip(o['ind_t'], o[a]), 'fresh|ind|ins.5': flip(q['ind_t'], q[i]), 'fresh|alt|slices': flip(q[a], q[s]), 'fresh|ind|alt': f1, 'proj|alt|slices': flip(u[a], u[s])}
    for L in (30, 60, 120, 300): t = load(L, 'l300'); X[f'l300|{L}'] = rows(t, L, N3, S)
    print(json.dumps(X)); assert not bad; json.dump(dict(rows=dict(F), more=X), open(f'{H}/results/numbers_pairs_domains.json', 'w'), indent=1); h = r'\multicolumn{3}{c}'
    open(f'{H}/tables_color/pairs_dom.tex', 'w', newline='\n').write('{\\tabstyle\n\\begin{tabular}{l' + 'r' * 12 + '}\n\\toprule\n\\rowcolor{tabhead}& \\multicolumn{6}{c}{$\\lambda=.5$ against} & \\multicolumn{6}{c}{$\\lambda=.75$ against}\\\\\n\\cmidrule(lr){2-7}\\cmidrule(lr){8-13}\n\\rowcolor{tabhead}& ' + ' & '.join([h + '{alternation}', h + '{time slices}'] * 2) + '\\\\\n\\rowcolor{tabhead}experiment' + ' & only one & $p$ & $p_{\\mathrm{dom}}$' * 4 + '\\\\\n\\midrule\n' + '\n'.join(out) + '\n\\bottomrule\n\\end{tabular}}%\n')
    # LAMA as the guest, against LAMA alone
    def lama(f, g, L):
        b = load(L, f)[S].min(axis=1).fillna(np.inf); d = pd.DataFrame([json.loads(l) for l in open(f'{H}/results/{g}.jsonl')]); d['id'] = d.dom + '/' + d.task; d = d.set_index('id').reindex(b.index); return {k: {v: flip(((t <= (1 - v) * L) | (b <= v * L / 4)), t <= L) for v in (.1, .25, .5)} for k, t in (('total', d.total.where(d.solved.astype(bool) & (d.total <= L), np.inf)), ('search', d.time.where(d.solved.astype(bool) & (d.time <= L), np.inf)))}
    Y = {'30 s, 827 tasks': lama('fresh', 'lama_clean', 30), '300 s, 414 tasks': lama('l300', 'lama300', 300)}; print(json.dumps(Y)); json.dump(dict(rows=dict(F), more=X, lama=Y), open(f'{H}/results/numbers_pairs_domains.json', 'w'), indent=1)
