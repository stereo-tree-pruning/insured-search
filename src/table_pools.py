"""How far each search falls behind the better of alternation and equal time slicing, over all pools of heuristics: results/numbers*.json -> tables/shortfall.tex, results/numbers_shortfall.json. Run after analyse.py, analyse_more.py and analyse_pdb.py (both pools)."""
import json, os; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); J = lambda f: json.load(open(f'{H}/results/{f}.json')); v = lambda x: v(x['second']) if isinstance(x, dict) and 'second' in x else x['solved'] if isinstance(x, dict) else x[0] if isinstance(x, list) else x  # 'second': the second round of runs on the first sample
A, M, P, W = J('numbers'), J('numbers_more'), J('numbers_pdb'), J('numbers_written'); s, f, po, f7 = M['second'], M['fresh'], M['second_po'], M['fresh7']
F = {r: {} for r in ('po', '7')}
import pandas as pd
def raw(name, t=30): d = pd.DataFrame([json.loads(l) for l in open(f'{H}/results/{name}.jsonl')]); d['id'] = d.dom + '/' + d.task; d = d.drop_duplicates(['id', 'cfg'], keep='last'); d['time'] = d.time.where(d.solved & (d.time <= t)); return d.pivot(index='id', columns='cfg', values='time')
fp = raw('fresh_po'); assert len(fp) == 827; sl = [c for c in fp if c.endswith('po') and c not in ('altpo', 'fdaltpo') and not c.startswith('ins')]; assert len(sl) == 4, list(fp)
T = [('hand-made, four', f, s), ('hand-made, seven', dict(alt=f7['alt7'], slices=f7['slices7'], **{'ins_t0.5': f7['ins7_t0.5']}), dict(alt=A['pool']['seven']['alt'], slices=A['pool']['seven']['slices'], **{'ins_t0.5': A['pool']['seven']['ins']})),
     ('hand-made, four, preferred operators', dict(alt=int(fp.altpo.notna().sum()), slices=int((4 * fp[sl].min(axis=1) <= 30).sum()), **{'ins_t0.5': int(fp['inspo_t0.5'].notna().sum())}), dict(alt=po['altpo'], slices=None, **{'ins_t0.5': po['inspo_t0.5']})),
     ('random projections, four', P['fresh'], P['main']), ('written by a language model, four', W['fresh'], W['main'])]
if __name__ == '__main__':
    L, N = [], {}
    for nm, *S in T:
        r = nm
        for k, d in zip(('fresh', 'first'), S):
            miss = 'slices' in d and d['slices'] is None  # single searches with preferred operators were not run on the first sample
            if miss: r += f" & {v(d['alt'])} & -- & {v(d['ins_t0.5'])}"; continue
            d = {q: v(next(d[c] for c in cs if c in d)) for q, cs in dict(alt=('alt', 'alt7'), slices=('slices', 'slices7'), ins=('ins_t0.5', 'ins7_t0.5')).items()}; b = max(d['alt'], d['slices']); N.setdefault(k, {})[nm] = d | {q + '_behind': [b - d[q], round(100 * (b - d[q]) / b, 1)] for q in d}
            r += ''.join(f' & {d[q]}' + (f" ({d[q] - b})".replace('-', '$-$') if d[q] < b else '') for q in ('alt', 'slices', 'ins'))
        L.append(r + r'\\')
    N['worst'] = {k: {q: [max(x[q + '_behind'][0] for x in N[k].values()), max(x[q + '_behind'][1] for x in N[k].values())] for q in ('alt', 'slices', 'ins')} for k in ('fresh', 'first')}
    L.append(r'\midrule largest shortfall' + ''.join(f" & {N['worst'][k][q][0]} ({N['worst'][k][q][1]:.0f}\\%)" for k in ('fresh', 'first') for q in ('alt', 'slices', 'ins')) + r'\\')
    open(f'{H}/tables/shortfall.tex', 'w', newline='\n').write('\\begin{tabular}{lrrrrrr}\n\\toprule\n& \\multicolumn{3}{c}{fresh tasks} & \\multicolumn{3}{c}{first sample}\\\\\\cmidrule(lr){2-4}\\cmidrule(lr){5-7}\npool of heuristics & alternation & time slices & insured & alternation & time slices & insured\\\\\\midrule\n' + '\n'.join(L) + '\n\\bottomrule\n\\end{tabular}\n'); json.dump(N, open(f'{H}/results/numbers_shortfall.json', 'w'), indent=1); print('\n'.join(L)); print(N['worst'])
