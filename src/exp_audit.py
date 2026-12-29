"""Islands on real tasks: for every task with a solved solo run, count the expansions of the alternation outside the home of each heuristic.
The high-water mark of h_i is the largest value that the solved solo run expanded (solo runs of the main experiment)."""
import runfd, json, os
R = runfd.R; H = ['ff', 'add', 'cg', 'cea']; E = ', '.join(h + '()' for h in H); D = {}
for l in open(os.path.join(R, 'results', 'main.jsonl')): r = json.loads(l); D[r['dom'], r['task'], r['cfg']] = r
J = []
for (dom, task, c), r in D.items():
    if c != 'alt': continue
    S = [D.get((dom, task, h)) for h in H]; w = [s['stat']['home_maxh'][0] if s and s['solved'] and s.get('stat') and s['stat']['home_maxh'][0] >= 0 else s['stat']['guest_maxh'][0] if s and s['solved'] and s.get('stat') else -1 for s in S]
    if max(w) >= 0: J.append((dom, task, 'audit', f'lanes([{E}], audit=true, hwm=[{", ".join(map(str, w))}], max_time=20)', 20))
if __name__ == '__main__':
    out = os.path.join(R, 'results', 'audit.jsonl'); done = {(r['dom'], r['task']) for r in map(json.loads, open(out))} if os.path.exists(out) else set(); J = [j for j in J if j[:2] not in done]; print(len(J), 'runs', flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with open(out, 'a') as f, ThreadPoolExecutor(8) as ex:
        for j, o in zip(J, ex.map(runfd.run, J)): o['hwm'] = j[3].split('hwm=[')[1].split(']')[0]; f.write(json.dumps(o) + '\n'); f.flush()
    print('done')
