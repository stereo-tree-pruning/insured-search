"""Two STRIPS families with projection heuristics (PDBs), run in the planner.

gates: K corridors to the goal. Heuristic i ignores permit i, so corridor i looks short to it and island v_i (2^m lever settings) looks
       one step from the goal. Gate z_j, next to corridor j, leads to all islands but looks expensive to heuristic j itself.
relay: n rooms in a row; room t opens when m levers are on. Heuristic i sees the levers of the rooms t = i mod K only.
"""
import os, sys, re, json, subprocess, runfd
from concurrent.futures import ThreadPoolExecutor
R = runfd.R; D = os.path.join(R, 'data', 'family')
def pddl(name, pre, acts, objs, init, goal):
    return (f'(define (domain {name}) (:requirements :strips :action-costs) (:predicates (at ?l) (road ?a ?b) (toll ?a ?b ?p) (permit ?p) (office ?l ?p) (lever ?l ?s) (off ?s) (on ?s) {pre}) (:functions (dist ?a ?b) - number (total-cost) - number)\n' + '\n'.join(acts) + ')\n',
            f'(define (problem p) (:domain {name}) (:objects {" ".join(objs)}) (:init {" ".join(init)} (= (total-cost) 0)) (:goal {goal}) (:metric minimize (total-cost)))\n')
MOVE = '(:action move :parameters (?a ?b) :precondition (and (at ?a) (road ?a ?b)) :effect (and (not (at ?a)) (at ?b) (increase (total-cost) (dist ?a ?b))))'
TOLL = '(:action pay :parameters (?a ?b ?p) :precondition (and (at ?a) (toll ?a ?b ?p) (permit ?p)) :effect (and (not (at ?a)) (at ?b) (increase (total-cost) (dist ?a ?b))))'
GET = '(:action get :parameters (?l ?p) :precondition (and (at ?l) (office ?l ?p)) :effect (and (permit ?p) (increase (total-cost) 1)))'
FLIP = '(:action flip :parameters (?l ?s) :precondition (and (at ?l) (lever ?l ?s) (off ?s)) :effect (and (not (off ?s)) (on ?s) (increase (total-cost) 1)))'
def gates(K, n, m):
    I = range(K); objs = ['s', 'g'] + [f'c{i}_{k}' for i in I for k in range(1, n)] + [f'z{i}' for i in I] + [f'v{i}' for i in I] + [f'w{i}_{k}' for i in I for k in range(1, n + 1)] + [f'p{i}' for i in I] + [f'b{j}' for j in range(m)]; init = ['(at s)']; seen = set()
    def road(a, b, c=1, p=None): init.append(f'(toll {a} {b} {p})' if p else f'(road {a} {b})'); (a, b) in seen or init.append(f'(= (dist {a} {b}) {c})'); seen.add((a, b))
    for i in I:
        road('s', f'c{i}_1')
        for k in range(1, n): road(f'c{i}_{k}', f'c{i}_{k + 1}' if k < n - 1 else 'g')
        for k in range(1, n - 1): road(f'c{i}_{k}', 'g', 3, f'p{i}')
        road(f'c{i}_1', f'z{i}', n)
        for j in I: road(f'z{i}', f'v{j}', n if j == i else 1)
        road(f'v{i}', 'g', 1, f'p{i}'); init += [f'(lever v{i} b{j})' for j in range(m)] + [f'(office w{i}_{n} p{i})', f'(exit v{i} w{i}_1)']
        for k in range(1, n): road(f'w{i}_{k}', f'w{i}_{k + 1}')
        road(f'w{i}_{n}', f'v{i}')
    init += [f'(off b{j})' for j in range(m)]
    ex = '(:action unlock :parameters (?a ?b) :precondition (and (at ?a) (exit ?a ?b) ' + ' '.join(f'(on b{j})' for j in range(m)) + ') :effect (and (not (at ?a)) (at ?b) (increase (total-cost) 1)))'
    ex = ex.replace('(:action', '(:action'); consts = '(:constants ' + ' '.join(f'b{j}' for j in range(m)) + ')'
    d, p = pddl('gates', '(exit ?a ?b)', [MOVE, TOLL, GET, FLIP, ex], [o for o in objs if o[0] != 'b'], init, '(at g)'); d = d.replace('(:predicates', consts + ' (:predicates'); return d, p
def relay(K, n, m):
    objs = [f'r{t}' for t in range(n + 1)]; lev = [f'b{t}_{j}' for t in range(n) for j in range(m)]; init = ['(at r0)'] + [f'(lever r{t} b{t}_{j})' for t in range(n) for j in range(m)] + [f'(off {b})' for b in lev]; acts = [FLIP]
    for t in range(n): acts.append(f'(:action open{t} :parameters () :precondition (and (at r{t}) ' + ' '.join(f'(on b{t}_{j})' for j in range(m)) + f') :effect (and (not (at r{t})) (at r{t + 1}) (increase (total-cost) 1)))')
    d, p = pddl('relay', '', acts, [], init, f'(at r{n})'); return d.replace('(:predicates', '(:constants ' + ' '.join(objs + lev) + ') (:predicates'), p
def build(kind, K, n, m):
    o = os.path.join(D, f'{kind}_{K}_{n}_{m}'); os.makedirs(o, exist_ok=True); d, p = (gates if kind == 'gates' else relay)(K, n, m); open(o + '/domain.pddl', 'w').write(d); open(o + '/p.pddl', 'w').write(p)
    r = subprocess.run([sys.executable, '-m', 'fast_downward.translate', o + '/domain.pddl', o + '/p.pddl', '--sas-file', o + '/p.sas'], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.path.join(R, 'fd_ext', 'src', 'translate')), cwd=o); assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]
    V = {}
    for i, b in enumerate(re.findall(r'begin_variable\n(.*?)end_variable', open(o + '/p.sas').read(), re.S)):
        for a in re.findall(r'^Atom (\S+)\(([^)]*)\)', b, re.M): V[a[0] if a[0] == 'at' else a[1]] = i
    return o, V
def heur(kind, V, K, n, m, i):
    pdb = lambda P: f'pdb(pattern=manual_pattern([{", ".join(map(str, sorted(P)))}]))'
    if kind == 'gates': return pdb([V['at']] + [V[f'p{j}'] for j in range(K) if j != i])
    return 'sum([' + ', '.join(pdb([V['at'], V[f'b{t}_{j}']]) for t in range(i, n, K) for j in range(m)) + '])'
def one(a):
    kind, K, n, m = a; o, V = build(*a); H = [heur(kind, V, K, n, m, i) for i in range(K)]; E = ', '.join(H); res = {}
    for nm, s in [(f'solo{i}', f'lanes([{h}])') for i, h in enumerate(H)] + [('alt', f'lanes([{E}])'), ('fd_alt', f'eager(alt([{", ".join(f"single({h})" for h in H)}]))'), ('ins', f'lanes([{E}], insurance=0.5)'), ('ind', f'lanes([{E}], insurance=1.0)')]:
        d = os.path.join(o, nm); os.makedirs(d, exist_ok=True)
        with open(o + '/p.sas', 'rb') as f: out = subprocess.run([runfd.EXE, '--search', s], stdin=f, capture_output=True, text=False, cwd=d, timeout=300).stdout.decode(errors='replace')
        q = re.findall(r'Expanded (\d+) state', out); res[nm] = int(q[-1]) if q and 'Solution found' in out else out[-300:]
    r = dict(kind=kind, K=K, n=n, m=m, **res); print(json.dumps(r), flush=True); return r
if __name__ == '__main__':
    q = sys.argv[1]; J = [('gates', 2, 6, 3), ('relay', 2, 4, 3)] if q == 'test' else [('gates', 2, m, m) for m in range(6, 17, 2)] + [('relay', 2, 4, m) for m in range(4, 15, 2)] + [('gates', 4, m, m) for m in range(6, 15, 2)] + [('relay', 4, 4, m) for m in range(4, 13, 2)]
    with ThreadPoolExecutor(3) as ex: A = list(ex.map(one, J))
    if q != 'test': json.dump(A, open(os.path.join(R, 'results', 'family.json'), 'w'), indent=0)
