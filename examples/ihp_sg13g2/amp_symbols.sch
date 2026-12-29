v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {The same 80 GHz cascode, drawn with the interconnect symbols.} -560 -330 0 0 0.35 0.35 {}
N -40 0 -20 0 {lab=GND}
N -40 -110 -20 -110 {lab=GND}
N -40 -80 -40 -60 {lab=x}
N -40 -60 -40 -30 {lab=x}
N -80 -110 -130 -110 {lab=vc}
N -560 0 -530 0 {lab=in}
N -450 0 -420 0 {lab=i1}
N -360 0 -310 0 {lab=g}
N -270 0 -220 0 {lab=g2}
N -140 0 -80 0 {lab=b}
N -290 20 -290 40 {lab=g3}
N -290 120 -290 140 {lab=vb}
N -40 30 -40 50 {lab=e}
N -40 -140 -40 -180 {lab=c}
N -40 -180 0 -180 {lab=c}
N 0 -180 40 -180 {lab=c}
N 0 -200 0 -180 {lab=c}
N 120 -180 180 -180 {lab=c1}
N 200 -160 200 -120 {lab=c3}
N 200 -40 200 10 {lab=vdd}
N 220 -180 270 -180 {lab=c2}
N 350 -180 380 -180 {lab=o}
N 440 -180 470 -180 {lab=o2}
N 550 -180 600 -180 {lab=out}
N 0 -260 120 -260 {lab=vdd}
N 330 -60 330 -80 {lab=vdd}
C {sg13g2_pr/npn13G2.sym} -60 0 0 0 {name=Q1
model=npn13G2
spiceprefix=X
Nx=8
dtemp=9.3
format="@spiceprefix@name @pinlist @model Nx=@Nx selft=0 dtemp=@dtemp"}
C {devices/gnd.sym} -20 0 0 0 {name=g1 lab=GND}
C {sg13g2_pr/npn13G2.sym} -60 -110 0 0 {name=Q2
model=npn13G2
spiceprefix=X
Nx=8
dtemp=9.8
format="@spiceprefix@name @pinlist @model Nx=@Nx selft=0 dtemp=@dtemp"}
C {devices/gnd.sym} -20 -110 0 0 {name=g2 lab=GND}
C {devices/lab_pin.sym} -40 -60 1 0 {name=n3 sig_type=std_logic lab=x}
C {devices/vsource.sym} -130 -80 0 0 {name=VC value="1.807" savecurrent=false}
C {devices/gnd.sym} -130 -50 0 0 {name=g4 lab=GND}
C {devices/vsource.sym} -560 30 0 0 {name=V1 value="dc 0 ac 1 portnum 1 z0 50" savecurrent=false}
C {devices/gnd.sym} -560 60 0 0 {name=g5 lab=GND}
C {devices/lab_pin.sym} -545 0 1 0 {name=n6 sig_type=std_logic lab=in}
C {rlgc_line.sym} -490 0 0 0 {name=WIN
layer=TopMetal2
w=4
l=40
bends=0
arm=default
gnd=0
spiceprefix=X}
C {sg13g2_pr/cap_rfcmim.sym} -390 0 3 0 {name=C1
model=cap_rfcmim
lvs_model=rfcmim
w=20.0e-6
l=20.0e-6
wfeed=19.0e-6
m=1
mm_ok=0
spiceprefix=X}
C {devices/gnd.sym} -390 30 0 0 {name=g7 lab=GND}
C {devices/lab_pin.sym} -335 0 1 0 {name=n8 sig_type=std_logic lab=g}
C {rlgc_t.sym} -290 0 0 0 {name=JB
layer=TopMetal2
w=4
arm=default
gnd=0
spiceprefix=X}
C {rlgc_line.sym} -180 0 0 0 {name=WLG
layer=TopMetal2
w=4
l=26
bends=0
arm=default
gnd=0
spiceprefix=X}
C {devices/lab_pin.sym} -110 0 1 0 {name=n9 sig_type=std_logic lab=b}
C {rlgc_line.sym} -290 80 1 0 {name=WLB
layer=TopMetal2
w=4
l=112
bends=0
arm=default
gnd=0
spiceprefix=X}
C {devices/vsource.sym} -290 170 0 0 {name=VB value="0.8575" savecurrent=false}
C {devices/gnd.sym} -290 200 0 0 {name=g10 lab=GND}
C {rlgc_line.sym} -40 90 1 0 {name=WLE
layer=TopMetal1
w=8
l=16
bends=0
arm=default
gnd=0
spiceprefix=X}
C {devices/gnd.sym} -40 130 0 0 {name=g11 lab=GND}
C {devices/lab_pin.sym} 20 -180 1 0 {name=n12 sig_type=std_logic lab=c}
C {devices/res.sym} 0 -230 0 0 {name=RL
value=130
m=1}
C {rlgc_line.sym} 80 -180 0 0 {name=WC
layer=TopMetal2
w=4
l=30
bends=0
arm=default
gnd=0
spiceprefix=X}
C {rlgc_t.sym} 200 -180 0 0 {name=JC
layer=TopMetal2
w=4
arm=default
gnd=0
spiceprefix=X}
C {rlgc_line.sym} 200 -80 1 0 {name=WLC
layer=TopMetal2
w=4
l=180
bends=1
arm=default
gnd=0
spiceprefix=X}
C {devices/lab_pin.sym} 200 10 1 0 {name=n13 sig_type=std_logic lab=vdd}
C {rlgc_line.sym} 310 -180 0 0 {name=WLO
layer=TopMetal2
w=4
l=32
bends=0
arm=default
gnd=0
spiceprefix=X}
C {sg13g2_pr/cap_rfcmim.sym} 410 -180 3 0 {name=C2
model=cap_rfcmim
lvs_model=rfcmim
w=7.0e-6
l=7.0e-6
wfeed=6.0e-6
m=1
mm_ok=0
spiceprefix=X}
C {devices/gnd.sym} 410 -150 0 0 {name=g14 lab=GND}
C {rlgc_line.sym} 510 -180 0 0 {name=WOUT
layer=TopMetal2
w=4
l=60
bends=1
arm=default
gnd=0
spiceprefix=X}
C {devices/lab_pin.sym} 575 -180 1 0 {name=n15 sig_type=std_logic lab=out}
C {devices/vsource.sym} 600 -150 0 0 {name=V2 value="dc 0 ac 0 portnum 2 z0 50" savecurrent=false}
C {devices/gnd.sym} 600 -120 0 0 {name=g16 lab=GND}
C {devices/lab_pin.sym} 80 -260 1 0 {name=n17 sig_type=std_logic lab=vdd}
C {devices/vsource.sym} 330 -30 0 0 {name=VDD value="1.95" savecurrent=false}
C {devices/gnd.sym} 330 0 0 0 {name=g18 lab=GND}
C {devices/lab_pin.sym} 330 -80 1 0 {name=n19 sig_type=std_logic lab=vdd}
C {devices/code_shown.sym} -560 260 0 0 {name=MODELS only_toplevel=true value="
.lib cornerHBT.lib hbt_typ
.lib cornerCAP.lib cap_typ
.temp 27
"}
C {devices/code_shown.sym} -140 260 0 0 {name=SIM only_toplevel=true value="
.control
sp lin 221 10g 120g
wrdata sparam.txt S_1_1 S_2_1 S_1_2 S_2_2
.endc
"}
