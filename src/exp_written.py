"""Pools of heuristics written by a language model: four domain-dependent heuristics per domain (written_heuristic.cc), for the domains of the IPC 2023 learning track that are in the suite and four classical ones.
The heuristics were written in one pass from the PDDL domain files before the first run and not revised afterwards; searches, shares and limits are those of the main experiment.
usage: exp_written.py main|fresh [workers]"""
import runfd, os, sys, json, glob
from exp_fresh import NEW
DOM = ('blocks', 'childsnack', 'floortile', 'miconic', 'rovers', 'satellite', 'sokoban', 'transport', 'gripper', 'logistics00', 'driverlog', 'zenotravel')
P = [f'written({i})' for i in range(4)]; E = ', '.join(P); L = 30; M = f'max_time={L}'
C = {f'wr{i}': f'lanes([{p}], {M})' for i, p in enumerate(P)}
C |= {'alt': f'lanes([{E}], {M})', 'ins_t0.5': f'lanes([{E}], insurance=0.5, timed=true, {M})', 'ins_t0.75': f'lanes([{E}], insurance=0.75, timed=true, {M})', 'ind_t': f'lanes([{E}], insurance=1.0, timed=true, {M})'}
def tasks_of(sample):
    if sample == 'fresh': runfd.SAS = NEW
    return sorted((os.path.basename(os.path.dirname(f)), os.path.basename(f)[:-4]) for f in glob.glob(os.path.join(runfd.SAS, '*', '*.sas')) if os.path.basename(os.path.dirname(f)).split('-')[0] in DOM and 'adl' not in os.path.basename(os.path.dirname(f)))   # the ADL versions of miconic have other actions
if __name__ == '__main__':
    runfd.EXE = os.path.join(runfd.R, 'fd_ext', 'builds', 'written', 'bin', os.path.basename(runfd.EXE)); T = tasks_of(sys.argv[1]); print(len(T), 'tasks', len({t[0] for t in T}), 'domains')
    runfd.main(C, os.path.join(runfd.R, 'results', f'written_{sys.argv[1]}.jsonl'), L, int(sys.argv[2]) if len(sys.argv) > 2 else 8, T)
