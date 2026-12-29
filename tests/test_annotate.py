"""The annotator: what it does to nets, what it refuses, and ngspice against full EM of whole paths."""
import json, os, re, shutil, subprocess, sys
import numpy as np, pandas as pd, pytest
import rlgc
from rlgc import common as K, predict as P, spice
from rlgc.annotate import annotate, Problem
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); M = rlgc.load(ROOT+'/models/sg13g2.json')
D = '*rlgc default layer=TopMetal2 width=4\n'
BASE = 'title\nV1 in 0 1\nR1 in A 50\nC1 a b 1p\nR2 b 0 50\nL1 b 0\n+ 60p\n'

def run(ann, base=BASE, **k): return annotate(base+ann+'\n.end\n', M, **k)
def card(t, n): return next(l for l in t.split('\n') if l.split()[:1] == [n]).split()
def sizes(pieces): return {p.name: round(p.metal, 6) for _, p in pieces if p.kind == 'line'}

def test_two_terminal_net():
    t, p, _ = run(D+'*rlgc line net=a length=100')
    assert card(t, 'R1')[2] == 'A' and card(t, 'C1')[1] == 'a_w1' and card(t, 'Xrlgc_a_1')[1:3] == ['a', 'a_w1']
    assert t.count('.subckt') == 1 and t.rstrip().endswith('.end') and '*rlgc line' not in t

def test_junction_arms_come_off_the_lines():
    t, p, _ = run(D+'*rlgc T name=J 3=L1.1\n*rlgc line from=C1.2 to=J.1 length=40\n*rlgc line from=J.2 to=R2.1 length=25\n*rlgc line replace=L1 length=120')
    assert sizes(p) == {'w_2': 30, 'w_3': 15, 'L1': 110} and '* replaced: L1 b 0\n* replaced: + 60p' in t

def test_bends():
    _, p, _ = run(D+'*rlgc line net=a length=100 bends=2'); assert sizes(p) == {'a_1': 60}
    t, _, _ = run(D+'*rlgc line net=a length=100 bends=2'); assert len(re.findall(r'^Xrlgc_a_1_', t, re.M)) == 5

def test_probe_name_and_rest_of_net():
    t, _, _ = run(D+'*rlgc line net=a length=50 keep=C1.1'); assert card(t, 'R1')[2] == 'a_w1' and card(t, 'C1')[1] == 'a'
    t, _, _ = run(D+'*rlgc line from=C1.2 to=net:b length=50'); assert card(t, 'C1')[2] == 'b_w1' and card(t, 'R2')[1] == 'b' and card(t, 'L1')[1] == 'b'

def test_open_and_grounded_stub():
    t, _, _ = run(D+'*rlgc T name=J 1=R1.2 2=C1.1\n*rlgc line from=J.3 to=open length=60'); n = card(t, 'Xrlgc_w_2')[2]; assert re.findall(r'(?m)^[^*\n]*\b'+n+r'\b', t) == [f"Xrlgc_w_2 {card(t, 'Xrlgc_w_2')[1]} {n}"]
    for n in ('0', 'gnd'):
        t, _, _ = run(D+f'*rlgc T name=J 1=R1.2 2=C1.1\n*rlgc line name=S from=J.3 to=net:{n} length=60'); assert card(t, 'Xrlgc_S')[2] == '0' and card(t, 'R2')[2] == '0' and card(t, 'V1')[2] == '0'

def test_line_to_another_net_either_order():
    b = BASE+'V2 vdd 0 1\nR3 vdd x 10\nR4 x 0 1\n'
    t, _, _ = run(D+'*rlgc T name=J 1=R1.2 2=C1.1\n*rlgc line name=S from=net:vdd to=J.3 length=60', b); assert card(t, 'Xrlgc_S')[1] == 'vdd' and card(t, 'R3')[1] == 'vdd'

def test_subckt_scope_and_ports():
    b = 'title\n.subckt amp in out\nR1 in out 5\n.ends\nXA p q amp\nR9 in 0 1\n'
    t, p, _ = annotate(b.replace('.ends', D+'*rlgc line from=port:out to=R1.2 length=80\n.ends'), M)
    assert card(t, 'R1')[2] == 'out_w1' and card(t, 'Xrlgc_w_1')[1:3] == ['out', 'out_w1'] and card(t, 'R9')[1] == 'in' and p[0][0] == 'amp'

def test_pin_names_from_a_library(tmp_path):
    (tmp_path/'m.lib').write_text('.lib typ\n.include n.sp\n.endl\n'); (tmp_path/'n.sp').write_text('.subckt npn c b e\n+ bn\n.ends\n')
    b = 'title\n.lib m.lib typ\nXQ1 o i 0 0 npn Nx=8 le = 1u\nR1 o x 5\nR2 x 0 1\nR3 i 0 1\n'
    t, _, _ = annotate(b+D+'*rlgc line from=Q1.C to=R1.1 length=30', M, str(tmp_path)); assert card(t, 'R1')[1] == 'o_w1' and card(t, 'XQ1')[5] == 'npn'

def test_symbols_and_ideal():
    b = 'title\nR1 a 0 50\nR2 b 0 50\nXW a j 0 rlgc_line layer=TopMetal2 w=4 l=50 bends=0 arm=default\nXJ j b s 0 rlgc_t layer=TopMetal2 w=4 arm=default\nR3 s 0 50\n'
    t, p, _ = annotate(b, M); assert sizes(p) == {'XW': 40}
    t, _, _ = annotate(b, M, ideal=True); assert '.subckt' not in t and card(t, 'Rrlgc_XW_0')[1:3] == ['a', 'j']
    t, _, _ = run(D+'*rlgc line net=a length=50', ideal=True); assert card(t, 'C1')[1] == 'a' and '.subckt' not in t

def test_control_block_is_untouched():
    c = '.control\nlet a = 1\nr1 in a 50\n+ x\n.endc\n'; t, _, _ = run(c+D+'*rlgc line net=a length=50'); assert c in t

def test_second_run_changes_nothing():
    t, _, _ = run(D+'*rlgc line net=a length=50'); u, p, _ = annotate(t, M); assert u == t and not p

@pytest.mark.parametrize('ann,msg', [
    ('*rlgc line net=b length=50', 'has 3 terminals'), ('*rlgc line from=C1.2 to=R2.1 length=50', 'L1.p is not on the wire'),
    ('*rlgc line net=zz length=50', 'no net zz'), ('*rlgc line net=a', 'needs length'), ('*rlgc line net=a length=1e-4', 'lengths are in um'),
    ('*rlgc line from=R1.2 to=Q9.c length=50', 'no element Q9'), ('*rlgc line from=R1.7 to=C1.1 length=50', 'has no pin 7'),
    ('*rlgc line net=a length=50 layer=Metal9', 'not in the model'), ('*rlgc line net=a length=15 bends=1', 'shorter than'),
    ('*rlgc line from=R1.2,C1.1 to=C1.2,R2.1,L1.1 length=50', 'joins net a to net b'), ('*rlgc line from=R1.2 to=C1.2 length=50', 'C1.p is not on the wire'), ('*rlgc lin net=a length=5', 'unknown'),
    ('*rlgc line net=a lenght=50', 'does not take lenght'), ('*rlgc T name=J 1=R1.2\n*rlgc line from=C1.1 to=open length=50', 'does not reach')])
def test_refusals(ann, msg):
    with pytest.raises(Problem, match=msg): run(D+ann)

NG = pytest.mark.skipif(not shutil.which('ngspice'), reason='needs ngspice')

@NG
def test_annotated_nets_against_full_em(tmp_path):
    """Each EM row is a whole path that no training row contains. The netlist has nothing but port resistors on one net."""
    d = K.read_csv(ROOT+'/data/composed.csv'); F = K.freqs_of(d); worst = 0
    for r in d.to_dict('records'):
        n = 3 if r['kind'] == 'T' else 2; f = K.row_freqs(r, F); S = np.zeros((len(f), n, n), complex); st = r['stub_um'] if n == 3 and r['stub_um'] == r['stub_um'] else r['length_um']
        for j in range(n):
            o = str(tmp_path/'o'); b = ['title']+[f"V{i+1} s{i+1} 0 dc 0 ac {2*(i == j)}\nR{i+1} s{i+1} net 50" for i in range(n)]+[f"*rlgc default layer={r['layer']} width={r['width_um']:g}", f"*rlgc {r['kind']} name=J"]
            b += [f"*rlgc line from=R{i+1}.2 to=J.{i+1} length={st if i == 2 else r['length_um']:g}" for i in range(n)]
            t, _, _ = annotate('\n'.join(b), M); nodes = [card(t, f'R{i+1}')[2] for i in range(n)]
            c = ['.control', 'set wr_singlescale', 'option numdgt=12']+[l for k, x in enumerate(f) for l in (f'ac lin 1 {x:g}g {x:g}g', f'wrdata {o}{k} '+' '.join(f'v({q})' for q in nodes))]+['.endc', '.end']
            (tmp_path/'t.sp').write_text(t+'\n'+'\n'.join(c)); subprocess.run(['ngspice', '-b', str(tmp_path/'t.sp')], capture_output=True)
            for k in range(len(f)): v = np.loadtxt(f'{o}{k}').ravel()[1:]; S[k, :, j] = v[::2]+1j*v[1::2]-(np.arange(n) == j)
        q = K.terminate(S, [K.port_abcd(P.port_of(M, r['layer'], r['width_um']), f)]*n); e = abs(q-K.s_of(r, f)).max(); worst = max(worst, e); print(r['kind'], r['layer'], round(e, 4))
    assert worst < .006

@NG
@pytest.mark.skipif(not os.environ.get('PDK_ROOT'), reason='needs the IHP open PDK in PDK_ROOT')
def test_demo_runs():
    r = subprocess.run([sys.executable, ROOT+'/examples/ihp_sg13g2/run_demo.py'], capture_output=True, text=True); assert r.returncode == 0, r.stderr
