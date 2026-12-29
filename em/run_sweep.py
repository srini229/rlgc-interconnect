"""Run a list of structures in parallel and write the S-parameter CSV (one row per structure).
python run_sweep.py jobs.csv out.csv --tech sg13g2.json --plane 3000 --freqs 1,20,40,60,80,100,120 --workers 4
jobs.csv columns: kind (line, L, T), layer, width_um, length_um (arm length for L and T), stub_um (optional), set,
freqs_GHz (optional, e.g. 1;40;120: only these frequencies for this row)"""
import argparse, os, sys, json
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd, numpy as np
import em_solve as E

def sname(f, i, j, part): return f'S{i+1}{j+1}_{part}_{f:g}GHz'

def row(job, S, freqs):
    r = dict(job)
    for k, f in enumerate(freqs):
        for i in range(S.shape[1]):
            for j in range(S.shape[1]):
                r[sname(f, i, j, 're')] = round(S[k, i, j].real, 7); r[sname(f, i, j, 'im')] = round(S[k, i, j].imag, 7)
    return r

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('jobs'); a.add_argument('out')
    a.add_argument('--tech', default='sg13g2.json'); a.add_argument('--plane', type=float, default=3000)
    a.add_argument('--freqs', default='1,20,40,60,80,100,120'); a.add_argument('--workers', type=int, default=4)
    a.add_argument('--np', type=int, default=1, help='processes per solve; for big structures use --workers 1 --np 4')
    a.add_argument('--workdir', default='em_runs'); a = a.parse_args()
    fr = [float(x) for x in a.freqs.split(',')]; tech = json.load(open(a.tech)); jobs = pd.read_csv(a.jobs)
    def fof(j): return [float(x) for x in str(j['freqs_GHz']).split(';')] if 'freqs_GHz' in j else fr
    def one(j):
        n = f"{j['kind']}_{j['layer']}_w{j['width_um']:g}_l{j['length_um']:g}"
        x = (n, j['width_um'], j['length_um'], j['layer'], tech, a.plane, fof(j), a.workdir)
        if j['kind'] == 'T':
            st = j.get('stub_um'); st = None if st is None or pd.isna(st) else st
            if st: x = (n+f'_s{st:g}',)+x[1:]
            return E.solve_T(*x, stub=st, np_=a.np)
        return {'line': E.solve_line, 'L': E.solve_L}[j['kind']](*x, np_=a.np)
    rows = {}
    with ThreadPoolExecutor(a.workers) as ex:
        fut = {ex.submit(one, j): (i, j) for i, j in enumerate(jobs.to_dict('records'))}
        for f in as_completed(fut):
            i, j = fut[f]
            try: rows[i] = row({k: v for k, v in j.items() if k != 'freqs_GHz'}, f.result(), fof(j))
            except Exception as e: print('FAILED', j, repr(e)[:300], flush=True); continue
            print(len(rows), '/', len(jobs), j, flush=True)
            base = [rows[k] for k in sorted(rows)]
            pd.DataFrame(base).assign(ground_plane_um=a.plane).to_csv(a.out, index=False)
