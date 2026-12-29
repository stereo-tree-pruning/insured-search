"""Workflow of insured search (Algorithm 1) with a complete trace: gates task of Figure 1(a), K=2, n=m=6, lambda=.5, first-in-first-out ties.
gates_trace.py recomputes the trace; its counts agree with the planner (results/family.json), which is asserted here."""
from style import *; from flow import Flow; import gates_trace as G
LAM, M = .5, 6; T = G.gates(2, M, M); ev, cnt = G.insured(T, LAM); solo = [G.alone([h], T) for h in T[3]]; A = G.alone(T[3], T); N = len(ev); bound = int(min(A / (1 - LAM), 2 * min(solo) / LAM) + 1)
r = next(r for r in json.load(open(os.path.join(R, 'family.json'))) if (r['kind'], r['K'], r['m']) == ('gates', 2, M)); assert (r['solo0'], r['solo1'], r['alt'], r['ins']) == (*solo, A, N) and N <= bound and ev[-1][0] == 1; print(solo, A, N, cnt, bound)
BL, OR = C['blue'], C['orange']; d = Flow(FULL, 2.16); Y = [1.66, 1.36, .86]; X = lambda k: 3.13 + .13 * k
# scheduler
d.head(0, 1.62, 'a', 'Scheduler'); d.text(.05, 1.75, '$n_h$, $n_g$: states expanded so far\nby home lanes and guest lane', 6.1, SEC, 'left')
d.box(.05, 1.27, 1.2, .27, ec=EDGE, lw=.8); d.text(.65, 1.405, r'$(1-\lambda)\,n_h<\lambda\,n_g$ ?', 7.2); d.icon('scales', 1.47, 1.75, .2)
d.line((1.25, 1.47), (1.86, 1.47), c=BL, lw=1.1); d.text(1.53, 1.54, 'yes', 6.3, DARK['blue']); d.text(1.54, 1.385, 'fewest first', 5.8, SEC); d.line((.9, 1.27), (.9, Y[2]), (1.86, Y[2]), c=OR, lw=1.1); d.text(1.42, Y[2] + .07, 'no', 6.3, DARK['orange'])
# lanes with the trace
d.head(1.82, 3.9, 'b', 'Lanes', 'each keeps its own open lists and replays one search')
for y, h, c in (((Y[0] + Y[1]) / 2, .61, 'blue'), (Y[2], .29, 'orange')): d.area(1.88, y - h / 2, 3.40, h, TINT[c] + '99')
for i, (n, s, ic) in enumerate((('home lane 1', 'replays $\\mathrm{Solo}_1$', 'home'), ('home lane 2', 'replays $\\mathrm{Solo}_2$', 'home'), ('guest lane', 'replays Alt', 'conference-call'))):
    c = OR if i == 2 else BL; d.icon(ic, 2.02, Y[i], .19); d.text(2.17, Y[i] + .055, n, 6.4, ha='left'); d.text(2.17, Y[i] - .058, s, 5.9, SEC, 'left'); d.a.plot([X(0) - .1, X(N - 1) + .02], [Y[i]] * 2, color='#9aa2ae', lw=.6, zorder=1)
    for k, (j, rep, x) in enumerate(ev):
        if j != i: continue
        d.dot(X(k), Y[i], c)
        for u in range(len(rep)): d.dot(X(k) - .085 - .075 * u, Y[i], c, 3, True)
for k in range(N): d.text(X(k), .645, str(k + 1), 5.4)
d.text((X(0) + X(N - 1)) / 2, .535, 'counted expansions', 6.2)
y = 1.108; d.dot(2.75, y, BL); d.dot(2.84, y, OR); d.text(2.92, y, 'new state, counted', 6, ha='left'); d.dot(4.02, y, BL, 3, True); d.text(4.09, y, 'in $E$ already: free', 6, ha='left')
# goal, memory, loop
d.line((X(N - 1) + .07, Y[1]), (5.42, Y[1])); d.icon('finish-flag', 5.55, Y[1], .21); d.text(5.55, Y[1] - .15, 'goal:\nstop', 6.1, va='top')
d.box(2.5, .08, 2.34, .27, fc=PALE, ec=EDGE, lw=.7); d.icon('database', 2.65, .215, .18); d.text(2.79, .215, '$E$: all expanded states and their successors', 6.1, ha='left')
d.line((5.28, Y[2]), (5.40, Y[2]), (5.40, .215), (4.84, .215)); d.text(5.46, .5, 'every\nnew state', 6.1, ha='left'); d.line((2.5, .215), (.35, .215), (.35, 1.27)); d.text(1.42, .29, 'add 1 to $n_h$ or $n_g$, choose again', 6.1)
# guarantee
x = 5.92; d.head(x, 1.08, 'c', 'Theorem 3', ic='shield'); d.text(x + .04, 1.80, r'home lanes: $n_h\leq K\,T_{\min}$', 6.3, DARK['blue'], 'left'); d.text(x + .04, 1.65, r'guest lane: $n_g\leq A$', 6.3, DARK['orange'], 'left')
d.text(x + .04, 1.45, 'with the scheduler:', 6.1, SEC, 'left'); d.text(x + .04, 1.21, r'$N\leq\min\!\left(\frac{A}{1-\lambda},\frac{K\,T_{\min}}{\lambda}\right)\!+1$', 6.4, ha='left')
d.text(x + .04, .93, 'expansions in this run', 6.1, SEC, 'left')
for k, (n, v, c) in enumerate((('$T_{\\min}$', min(solo), 'grey'), ('$N$', N, 'blue'), ('bound', bound, 'grey'), ('$A$', A, 'orange'))):
    y = .75 - .17 * k; d.text(x + .3, y, n, 6.3, ha='right'); w = .52 * v / A; d.a.add_patch(plt.Rectangle((x + .35, y - .05), w, .1, fc=C[c] if n != 'bound' else 'white', ec=EDGE, lw=.45, zorder=3)); d.text(x + .39 + w, y, str(v), 6.1, ha='left')
p = d.check(); print(*p, sep='\n'); save(d.f, 'fig0_workflow'); assert not p
