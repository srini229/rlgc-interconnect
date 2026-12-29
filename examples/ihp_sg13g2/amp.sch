v {xschem version=3.4.4 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {80 GHz cascode stage, IHP SG13G2: ideal inductors and perfect wires. WIRES says what the layout will be.} -540 -330 0 0 0.35 0.35 {}
N -40 0 -20 0 {lab=GND}
N -40 -110 -20 -110 {lab=GND}
N -40 -80 -40 -60 {lab=x}
N -40 -60 -40 -30 {lab=x}
N -80 -110 -130 -110 {lab=vc}
N -540 0 -340 0 {lab=in}
N -280 0 -240 0 {lab=g}
N -240 0 -190 0 {lab=g}
N -240 0 -240 30 {lab=g}
N -130 0 -80 0 {lab=b}
N -40 30 -40 50 {lab=e}
N -40 -140 -40 -180 {lab=c}
N -40 -180 0 -180 {lab=c}
N 0 -180 60 -180 {lab=c}
N 60 -180 100 -180 {lab=c}
N 0 -200 0 -180 {lab=c}
N 60 -200 60 -180 {lab=c}
N 0 -260 60 -260 {lab=vdd}
N 60 -260 400 -260 {lab=vdd}
N 160 -180 190 -180 {lab=o}
N 250 -180 320 -180 {lab=out}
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
C {devices/vsource.sym} -540 30 0 0 {name=V1 value="dc 0 ac 1 portnum 1 z0 50" savecurrent=false}
C {devices/gnd.sym} -540 60 0 0 {name=g5 lab=GND}
C {devices/lab_pin.sym} -440 0 1 0 {name=n6 sig_type=std_logic lab=in}
C {sg13g2_pr/cap_rfcmim.sym} -310 0 3 0 {name=C1
model=cap_rfcmim
lvs_model=rfcmim
w=20.0e-6
l=20.0e-6
wfeed=19.0e-6
m=1
mm_ok=0
spiceprefix=X}
C {devices/gnd.sym} -310 30 0 0 {name=g7 lab=GND}
C {devices/lab_pin.sym} -215 0 1 0 {name=n8 sig_type=std_logic lab=g}
C {devices/ind.sym} -240 60 0 0 {name=LB
m=1
value=56p}
C {devices/vsource.sym} -240 120 0 0 {name=VB value="0.8575" savecurrent=false}
C {devices/gnd.sym} -240 150 0 0 {name=g9 lab=GND}
C {devices/ind.sym} -160 0 3 0 {name=LG
m=1
value=13p}
C {devices/lab_pin.sym} -105 0 1 0 {name=n10 sig_type=std_logic lab=b}
C {devices/ind.sym} -40 80 0 0 {name=LE
m=1
value=5p}
C {devices/gnd.sym} -40 110 0 0 {name=g11 lab=GND}
C {devices/lab_pin.sym} 30 -180 1 0 {name=n12 sig_type=std_logic lab=c}
C {devices/res.sym} 0 -230 0 0 {name=RL
value=130
m=1}
C {devices/ind.sym} 60 -230 0 0 {name=LC
m=1
value=90p}
C {devices/lab_pin.sym} 140 -260 1 0 {name=n13 sig_type=std_logic lab=vdd}
C {devices/vsource.sym} 400 -230 0 0 {name=VDD value="1.95" savecurrent=false}
C {devices/gnd.sym} 400 -200 0 0 {name=g14 lab=GND}
C {devices/ind.sym} 130 -180 3 0 {name=LO
m=1
value=16p}
C {sg13g2_pr/cap_rfcmim.sym} 220 -180 3 0 {name=C2
model=cap_rfcmim
lvs_model=rfcmim
w=7.0e-6
l=7.0e-6
wfeed=6.0e-6
m=1
mm_ok=0
spiceprefix=X}
C {devices/gnd.sym} 220 -150 0 0 {name=g15 lab=GND}
C {devices/lab_pin.sym} 285 -180 1 0 {name=n16 sig_type=std_logic lab=out}
C {devices/vsource.sym} 320 -150 0 0 {name=V2 value="dc 0 ac 0 portnum 2 z0 50" savecurrent=false}
C {devices/gnd.sym} 320 -120 0 0 {name=g17 lab=GND}
C {devices/code_shown.sym} -540 240 0 0 {name=MODELS only_toplevel=true value="
.lib cornerHBT.lib hbt_typ
.lib cornerCAP.lib cap_typ
.temp 27
"}
C {devices/code_shown.sym} -540 360 0 0 {name=SIM only_toplevel=true value="
.control
sp lin 221 10g 120g
wrdata sparam.txt S_1_1 S_2_1 S_1_2 S_2_2
.endc
"}
C {devices/code_shown.sym} 20 240 0 0 {name=WIRES only_toplevel=true value="
*rlgc default layer=TopMetal2 width=4
*rlgc line net=in length=40
*rlgc T name=JB 1=C1.minus 2=LG.1 3=LB.1
*rlgc line replace=LB length=112
*rlgc line replace=LG length=26
*rlgc line replace=LE length=16 layer=TopMetal1 width=8
*rlgc line from=Q2.c,RL.2 to=JC.1 length=30
*rlgc T name=JC 2=LO.1 3=LC.2
*rlgc line replace=LC length=180 bends=1
*rlgc line replace=LO length=32
*rlgc line net=out length=60 bends=1
"}
