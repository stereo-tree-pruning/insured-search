"""Second run of the main searches, all under the same load: the eight searches of one task follow each other, nothing else runs on the machine.
exp_long.py repeat covers only three searches; this run also repeats the single searches, so that all counts of one run can be compared."""
import runfd, os
from exp_main import C
if __name__ == '__main__': runfd.main({k: C[k] for k in ('ff', 'add', 'cg', 'cea', 'alt', 'ind_t', 'ins_t0.5', 'ins_t0.75')}, os.path.join(runfd.R, 'results', 'second.jsonl'), 30, 8)
