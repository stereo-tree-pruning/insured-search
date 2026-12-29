"""Figure 1: the gates and the relay tasks (schematic) and the measured number of expansions in Fast Downward (results/family.json)."""
from style import *
F = pd.DataFrame(json.load(open(os.path.join(R, 'family.json')))); f = plt.figure(figsize=(FULL, 1.75)); ax = [f.add_axes(b) for b in ([0, .02, .345, .87], [.37, .02, .25, .87], [.685, .2, .125, .69], [.875, .2, .125, .69])]
def node(a, x, y, s='', c='white', ec=EDGE, r=.17, tc=INK, fs=6.4): a.add_patch(plt.Circle((x, y), r, fc=c, ec=ec, lw=.6, zorder=3)); a.text(x, y - .01, s, ha='center', va='center', fontsize=fs, color=tc, zorder=4)
def arr(a, p, q, c=LINE, r=.17, lw=1): a.annotate('', xy=q, xytext=p, arrowprops=dict(arrowstyle='-|>', mutation_scale=6, color=c, lw=lw, shrinkA=r * 25, shrinkB=r * 25), zorder=2)
def island(a, x, y, k):
    a.add_patch(mpl.patches.FancyBboxPatch((x - .52, y - .28), 1.04, .56, boxstyle='round,pad=.02,rounding_size=.14', fc=TINT[k], ec='none', zorder=1)); g = np.random.default_rng(3)
    for u, v in zip(g.uniform(-.43, .43, 22), g.uniform(-.2, .2, 22)): a.plot(x + u, y + v, 'o', ms=2.3, color=C[k], mec=EDGE, mew=.3, zorder=2)
a = ax[0]; a.set_xlim(-.2, 5.2); a.set_ylim(-1.62, 1.62); a.axis('off'); a.set_aspect('equal', anchor='W')
node(a, 0, 0, '$s$'); node(a, 5.0, 0, '$g$', c='#dfe3e9')
for sg, k, n in ((1, 'blue', '1'), (-1, 'orange', '2')):
    c = C[k]; P = [(.75, 1.15 * sg), (1.85, 1.15 * sg), (3.0, 1.15 * sg), (4.15, 1.15 * sg)]
    for i, p in enumerate(P):
        if i == 2: [a.plot(p[0] + .13 * z, p[1], 'o', ms=1.5, color=c) for z in (-1, 0, 1)]; continue
        node(a, *p, '', c=c)
    arr(a, (0, 0), P[0], c); arr(a, P[0], P[1], c); arr(a, P[1], (2.9, P[2][1]), c); arr(a, (3.05, P[2][1]), P[3], c); arr(a, P[3], (5.0, 0), c); a.text(2.45, 1.47 * sg, f'corridor {n}: easy for $h_{n}$', fontsize=6.4, ha='center', va='center', color=DARK[k])
node(a, 1.2, 0, '$z$'); arr(a, (.75, 1.15), (1.2, 0)); arr(a, (.75, -1.15), (1.2, 0))
for sg, k, n in ((1, 'blue', 1), (-1, 'orange', 2)): island(a, 2.5, .37 * sg, k); arr(a, (1.2, 0), (2.1, .37 * sg)); a.text(3.1, .37 * sg, f'$2^m$ states,\nlow $h_{n}$', fontsize=6.1, va='center', linespacing=1.05)
a = ax[1]; a.set_xlim(-.45, 3.5); a.set_ylim(-1.5, 1.5); a.axis('off'); a.set_aspect('equal', anchor='C')
for t in range(4):
    k = 'blue' if t % 2 == 0 else 'orange'; x = t * 1.02; a.add_patch(mpl.patches.FancyBboxPatch((x - .33, -.2), .66, .92, boxstyle='square,pad=0', fc=TINT[k], ec=EDGE, lw=.6)); a.text(x, .9, f'room {t}', ha='center', fontsize=6.4)
    for j in range(4): a.plot([x - .2 + .133 * j] * 2, [.13, .39], color=C[k], lw=2, solid_capstyle='butt')
    if t < 3: arr(a, (x + .31, .26), (x + .73, .26), r=.01)
a.text(1.53, -.62, 'a door opens when its $m$ levers are on;', ha='center', fontsize=6.4); a.text(1.53, -.98, '$h_1$ sees blue levers, $h_2$ orange ones', ha='center', fontsize=6.4)
for a, k, lab in ((ax[2], 'gates', (('fd_alt', (16.4, 1.1e3), 'right', 'alternation'), ('ins', (16.3, 95), 'right', 'insured'), ('solo0', (16.3, 4.6), 'right', 'one heuristic'))), (ax[3], 'relay', (('solo0', (9.3, 9e3), 'right', 'one\nheuristic'), ('ins', (14.3, 330), 'right', 'insured'), ('fd_alt', (14.3, 32), 'right', 'alternation')))):
    d = F[(F.kind == k) & (F.K == 2)].sort_values('m')
    for q, c, mk in (('solo0', 'blue', 'o'), ('fd_alt', 'orange', 's'), ('ins', 'aqua', 'D')): a.semilogy(d.m, d[q], marker=mk, ms=3.6 if mk != 'D' else 3.4, color=C[c], **DOT); u = next(z for z in lab if z[0] == q); a.text(*u[1], u[3], ha=u[2], va='center', fontsize=6.3, color=DARK[c], linespacing=1)
    a.set_xlabel('levers $m$'); a.set_ylim(3, 3e5); a.minorticks_off(); a.set_yticks([10, 1e3, 1e5]); a.set_xticks([4, 8, 12, 16] if k == 'gates' else [4, 8, 12])
ax[2].set_ylabel('expanded states', labelpad=1)
for x, l, t in ((0, 'a', 'Gates: sharing hurts'), (.37, 'b', 'Relay: sharing helps'), (.64, 'c', 'Gates, measured'), (.835, 'd', 'Relay, measured')): f.text(x, .965, l, fontsize=9, weight='bold', va='center'); f.text(x + .017, .965, t, fontsize=7.2, va='center')
save(f, 'fig1_example')
