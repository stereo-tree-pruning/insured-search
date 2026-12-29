"""Insured search against alternation and equal time slicing in every experiment, from the numbers_*.json files (no new computation).
tables/pools.tex: solved counts and tasks that only one of the two solves, lambda = .5, short form. tables/pairs.tex: both shares with p-values."""
import json, os
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results'); T = os.path.join(os.path.dirname(R), 'tables'); J = lambda n: json.load(open(os.path.join(R, n + '.json')))
M, L, P, W, S, N = J('numbers_more'), J('numbers_300'), J('numbers_pdb'), J('numbers_written'), J('numbers_shortfall'), J('numbers')
from scipy.stats import binomtest
pt = lambda x: list(x) + [float(binomtest(min(x[0], x[1]), x[0] + x[1]).pvalue)] if len(x) == 2 else x
fp = M['fresh_po']; f7 = M['fresh7']['pairs']; s2 = M['second_pairs']; fr = M['fresh']['pairs']; l3 = L['pairs']['300']; a, s, i, j = 'alt', 'slices', 'ins_t0.5', 'ins_t0.75'
g = lambda d, x, y: d.get(f'{x}|{y}')
ROWS = [  # name, solved (alternation, slices, insured), pairs .5 against alternation and slices, pairs .75
 ('four hand-made', 827, None, [g(fr, i, a), g(fr, i, s), g(fr, j, a), g(fr, j, s)]),
 ('\\quad 300 seconds', 414, (L['solved'][a][4], L['solved'][s][4], L['solved'][i][4]), [g(l3, i, a), g(l3, i, s), g(l3, j, a), g(l3, j, s)]),
 ('\\quad preferred operators', 827, None, [g(fp, 'inspo_t0.5', 'altpo'), g(fp, 'inspo_t0.5', 'slicespo'), None, None]),
 ('seven hand-made', 827, None, [g(f7, 'ins7_t0.5', 'alt7'), g(f7, 'ins7_t0.5', 'slices7'), None, None]),
 ('four random projections', 657, None, [g(P['fresh']['pairs'], x, y) for x, y in ((i, a), (i, s), (j, a), (j, s))]),
 ('four by a language model', 160, None, [g(W['fresh']['pairs'], x, y) for x, y in ((i, a), (i, s), (j, a), (j, s))])]
if __name__ == '__main__':
    print(json.dumps(S)[:900])
    import re; t = open(os.path.join(T, 'shortfall.tex')).read(); num = lambda k: [int(re.match(r'\s*(\d+)', c)[1]) for c in re.search(r'^' + re.escape(k) + r' &(.*?)\\\\', t, re.M)[1].split('&')[:3]]
    key = {'four hand-made': 'hand-made, four', '\\quad preferred operators': 'hand-made, four, preferred operators', 'seven hand-made': 'hand-made, seven', 'four random projections': 'random projections, four', 'four by a language model': 'written by a language model, four'}
    out, full = [], []
    for n, tasks, sol, pr in ROWS:
        sol = sol or num(key[n]); assert all(x is None or len(x) in (2, 3) for x in pr), (n, pr); pr = [x and pt(x) for x in pr]
        assert sol[2] - sol[0] == pr[0][0] - pr[0][1] and sol[2] - sol[1] == pr[1][0] - pr[1][1], (n, sol, pr); c = lambda x: f'{x[0]}:{x[1]}' + ('$^{*}$' if x[2] < .05 else '')
        out.append(f'{n} & {tasks} & {sol[0]} & {sol[1]} & {sol[2]} & {c(pr[0])} & {c(pr[1])}\\\\')
    pv = lambda p: '$<$.0001' if p < 1e-4 else '1.00' if p > .995 else (f'{p:.4f}' if p < .0095 else f'{p:.3f}' if p < .0995 else f'{p:.2f}').lstrip('0')
    F = [('first sample, first run', [g(M['main_pairs'], x, y) for x, y in ((i, a), (i, s), (j, a), (j, s))]), ('first sample, second run', [g(s2, x, y) for x, y in ((i, a), (i, s), (j, a), (j, s))]), ('first sample, 120 seconds', [g(M['long']['vs'], x, y) for x, y in ((i, a), (i, s), (j, a), (j, s))]),
         ('first sample, seven hand-made', [N['pool']['pairs']['ins7_t0.5|alt7'], N['pool']['pairs']['ins7_t0.5|slices7'], None, None])] + [('fresh tasks, ' + n.replace('\\quad ', '').replace('300 seconds', 'half of them, 300 seconds'), p) for n, _, _, p in ROWS]
    for n, p in F: full.append(n + ' & ' + ' & '.join('-- & --' if x is None else (lambda x: f'{x[0]}:{x[1]} & {pv(x[2])}')(pt(x)) for x in p) + '\\\\' + ('\\midrule' if n == F[3][0] else ''))
    open(os.path.join(T, 'pools.tex'), 'w', newline='\n').write('\\begin{tabular}{lrrrrrr}\n\\toprule\n& & \\multicolumn{3}{c}{solved} & \\multicolumn{2}{c}{only one}\\\\\\cmidrule(lr){3-5}\\cmidrule(lr){6-7}\nheuristics & tasks & alt. & slices & insured & alt. & slices\\\\\\midrule\n' + '\n'.join(out) + '\n\\bottomrule\n\\end{tabular}\n')
    open(os.path.join(T, 'pairs.tex'), 'w', newline='\n').write('\\begin{tabular}{lrrrrrrrr}\n\\toprule\n& \\multicolumn{4}{c}{$\\lambda=.5$ against} & \\multicolumn{4}{c}{$\\lambda=.75$ against}\\\\\\cmidrule(lr){2-5}\\cmidrule(lr){6-9}\nexperiment & \\multicolumn{2}{c}{alternation} & \\multicolumn{2}{c}{time slices} & \\multicolumn{2}{c}{alternation} & \\multicolumn{2}{c}{time slices}\\\\\\midrule\n' + '\n'.join(full) + '\n\\bottomrule\n\\end{tabular}\n')
    print(open(os.path.join(T, 'pools.tex')).read(), open(os.path.join(T, 'pairs.tex')).read())
