"""A larger pool with weak members: the four heuristics of the main experiment plus hmax, goal count and blind.
The single searches of the three weak heuristics come from exp_rest.py. An earlier pool also had the landmark count, which depends on the paths to a state; the lanes engine
evaluates states only, so its landmark count was always 0 (a second blind search). It is outside the assumptions of the theorems and is left out."""
import runfd, os
H = ['ff()', 'add()', 'cg()', 'cea()', 'hmax()', 'goalcount()', 'blind()']; L = 30; E = ', '.join(H); M = f'max_time={L}'
C = {'alt7': f'lanes([{E}], {M})', 'ins7_t0.5': f'lanes([{E}], insurance=0.5, timed=true, {M})', 'ind7_t': f'lanes([{E}], insurance=1.0, timed=true, {M})'}
if __name__ == '__main__': runfd.main(C, os.path.join(runfd.R, 'results', 'pool7.jsonl'), L, 8)
