"""Training from the CSV gives the model in models/, it predicts the held-out EM rows, and its netlists hold their values."""
import os, json, subprocess, sys
import numpy as np, pandas as pd
import rlgc
from rlgc import common as K, predict as P, spice, train
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); M = rlgc.load(ROOT+'/models/sg13g2.json')

def test_training_reproduces_the_model(tmp_path):
    o = str(tmp_path/'m.json'); train.main([ROOT+'/data/lines.csv', ROOT+'/data/stubs.csv', '--out', o]); m = rlgc.load(o)
    for l in M['layers']:
        for k in 'RLC': assert np.allclose(m['layers'][l][k], M['layers'][l][k], rtol=1e-3)

def test_held_out_rows():
    for f, lim in (('holdout', .008), ('composed', .005)): assert max(e.max() for _, e in P.evaluate(M, K.read_csv(f'{ROOT}/data/{f}.csv'), quiet=True)[1]) < lim

def test_spice_branch_fits_the_loss():
    f = np.array(M['freqs_GHz']); p = P.line_rlgc(M, 'TopMetal2', 6, f); z = spice.z_branch(spice.branch(p['R']*50, p['L']*50, f), f)
    assert np.allclose(z.real, p['R']*50, rtol=.05) and np.allclose(z.imag/(2e9*np.pi*f), p['L']*50, rtol=.02)

def test_rlgc_table_gives_the_same_netlist(tmp_path):
    t = str(tmp_path/'r.csv'); spice.write_rlgc(t, M, 'Metal5', 3); a = spice.subckt_from_rlgc(t, 90, 'x')[0]; b = spice.subckt(M, 'line', 'Metal5', 3, 90, name='x')[0]
    body = lambda s: [l for l in s.split('\n') if l[:1] in 'RLC']; assert body(a) == body(b)

def test_piece_list(tmp_path):
    (tmp_path/'p.csv').write_text('kind,layer,width_um,length_um,stub_um,name\nline,TopMetal2,4,100,,w1\nT,TopMetal2,4,,,tee\nL,Metal3,2,30,,\n'); o = tmp_path/'w.sp'
    spice.main([ROOT+'/models/sg13g2.json', '--pieces', str(tmp_path/'p.csv'), '-o', str(o)]); assert [l.split()[1] for l in o.read_text().split('\n') if l.startswith('.subckt')] == ['w1', 'tee', 'L_Metal3_w2_l30']

def test_worked_example_prints_the_documented_numbers():
    d = ROOT+'/docs/extraction/'; o = subprocess.run([sys.executable, d+'example.py'], capture_output=True, text=True); assert o.returncode == 0, o.stderr
    for x in ('0.93641+0.00218j', '3984.3j', 'L = 0.5041 pH', 'R = 8.97 mohm/um   L = 0.4084 pH', 'largest |dS| 0.0006', 'L = -0.263 pH', 'C = 1.435 fF'): assert x in o.stdout, x
