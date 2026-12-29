"""Main experiment: solo searches, alternation variants and insured search on the IPC tasks (30 s per run)."""
import runfd, os, sys
H = ['ff', 'add', 'cg', 'cea']; E = ', '.join(h + '()' for h in H); L = 30; M = f'max_time={L}'
C = {h: f'lanes([{h}()], {M})' for h in H}
C['alt'] = f'lanes([{E}], {M})'
C['ins_t0.5'] = f'lanes([{E}], insurance=0.5, timed=true, {M})'
C['ind_t'] = f'lanes([{E}], insurance=1.0, timed=true, {M})'
C['altpo'] = f'lanes([{E}], pref=true, {M})'
C['inspo_t0.5'] = f'lanes([{E}], insurance=0.5, timed=true, pref=true, {M})'
C['ins_e0.5'] = f'lanes([{E}], insurance=0.5, {M})'
C['dts'] = f'lanes([{E}], policy="dts", {M})'
C['type'] = f'eager(alt([{", ".join(f"single({h}())" for h in H)}, type_based([ff(), g()])]), {M})'
C['sum'] = f'eager_greedy([sum([{E}])], {M})'
C['ins_t0.25'] = f'lanes([{E}], insurance=0.25, timed=true, {M})'
C['ins_t0.75'] = f'lanes([{E}], insurance=0.75, timed=true, {M})'
if __name__ == '__main__': runfd.main(C, os.path.join(runfd.R, 'results', 'main.jsonl'), L, 8)
