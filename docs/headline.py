"""Five pools of heuristics: tasks solved, relative to the better of alternation and equal time slices. usage: python docs/headline.py"""
import os, re, json, matplotlib as mpl; mpl.use('Agg'); import matplotlib.pyplot as plt
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TH = dict(light=dict(bg='#ffffff', ink='#191919', sec='#666666', grid='#e7e7e7', blue='#3965bb', orange='#e0813c', aqua='#2fa08c'), dark=dict(bg='#0d1117', ink='#efefef', sec='#9c9c9c', grid='#303030', blue='#5b86dc', orange='#d9793a', aqua='#2fa08c'))
mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Arial', 'Helvetica Neue', 'DejaVu Sans'], 'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'axes.axisbelow': True})
def num(s): return float(re.sub(r'\\$|\\^.*|\\\\%|,', '', s.replace('$-$', '-')).strip())
def table(name): return [[c.strip() for c in l.split('&')] for l in open(os.path.join(H, 'tables', name + '.tex'), encoding='utf8').read().replace('\\midrule', '').replace('\\\\', '\n').split('\n') if '&' in l]
def axes(a, t, axis='x'):
    a.tick_params(length=0, colors=t['sec']); a.grid(axis=axis, color=t['grid'], lw=.8); a.spines['bottom'].set_color(t['grid']); a.set_facecolor('none')
def legend(f, t, items, x, y):
    f.legend(handles=[plt.Line2D([], [], marker=m, color=t[c] if m == 'none' else 'none', lw=2, ls=ls, markerfacecolor=t[c], markeredgecolor='none', markersize=9, label=l) for l, c, m, ls in items], loc='upper left', bbox_to_anchor=(x, y), ncol=len(items), frameon=False, labelcolor=t['ink'], handletextpad=.4, columnspacing=1.8, borderaxespad=0, borderpad=0, handlelength=1.4)
def title(f, t, s, sub): f.text(.012, .985, s, ha='left', va='top', fontsize=14.5, fontweight='bold', color=t['ink']); f.text(.012, .9, sub, ha='left', va='top', fontsize=11, color=t['sec'])
def dot(a, t, x, y, c, s=95): a.scatter(x, y, s=s, color=t[c], edgecolor=t['bg'], lw=1.6, zorder=4, clip_on=False)
D = json.load(open(os.path.join(H, 'results', 'numbers_shortfall.json')))['fresh']
R = [('hand-made, four', 'four hand-made heuristics'), ('hand-made, four, preferred operators', '  with preferred operators'), ('hand-made, seven', 'seven hand-made heuristics'), ('random projections, four', 'four random projections'), ('written by a language model, four', 'four written by a language model')]
def draw(t):
    f, a = plt.subplots(figsize=(9.6, 3.9)); f.subplots_adjust(left=.29, right=.975, top=.7, bottom=.16); axes(a, t); title(f, t, 'Insured search stays close to whichever method is better', 'Fresh IPC tasks solved in 30 seconds, difference to the better of alternation and equal time slices (%)')
    for i, (k, n) in enumerate(R):
        v = {m: -D[k][m + '_behind'][1] for m in ('alt', 'slices', 'ins')}; a.plot([min(v.values()), max(v.values())], [-i, -i], color=t['grid'], lw=2.5, zorder=2)
        for m, c, s in (('alt', 'orange', 95), ('slices', 'aqua', 95), ('ins', 'blue', 150)): dot(a, t, v[m], -i, c, s)
        a.text(v['ins'], -i + .27, f"{v['ins']:+.1f}".replace('-', '\u2212'), ha='center', va='bottom', fontsize=10, color=t['ink'])
    a.set_yticks([-i for i in range(len(R))], [n for _, n in R], color=t['ink']); a.set_ylim(-4.5, .75); a.set_xlim(-17.5, 1.8); a.set_xticks([-15, -10, -5, 0], ['\u221215', '\u221210', '\u22125', '0 (better of the two)'])
    legend(f, t, [('insured search (\u03bb = .5)', 'blue', 'o', ''), ('alternation', 'orange', 'o', ''), ('equal time slices', 'aqua', 'o', '')], .012, .82); return f
for mode, t in TH.items(): f = draw(t); f.savefig(os.path.join(H, 'docs', f'headline-{mode}.png'), dpi=190, transparent=True); plt.close(f)
