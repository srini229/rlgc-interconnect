** sch_path: amp.sch
**.subckt amp
XQ1 x b net2 GND npn13G2 Nx=8 selft=0 dtemp=9.3
XQ2 c net1 x GND npn13G2 Nx=8 selft=0 dtemp=9.8
VC net1 GND 1.807
V1 in GND dc 0 ac 1 portnum 1 z0 50
XC1 in g GND cap_rfcmim w=20.0e-6 l=20.0e-6 wfeed=19.0e-6 m=1 mm_ok=0
LB g net4 56p m=1
VB net4 GND 0.8575
LG g b 13p m=1
LE net2 GND 5p m=1
RL vdd c 130 m=1
LC vdd c 90p m=1
VDD vdd GND 1.95
LO c net3 16p m=1
XC2 net3 out GND cap_rfcmim w=7.0e-6 l=7.0e-6 wfeed=6.0e-6 m=1 mm_ok=0
V2 out GND dc 0 ac 0 portnum 2 z0 50
**** begin user architecture code

.lib cornerHBT.lib hbt_typ
.lib cornerCAP.lib cap_typ
.temp 27

.control
sp lin 221 10g 120g
wrdata sparam.txt S_1_1 S_2_1 S_1_2 S_2_2
.endc

*rlgc-unused default layer=TopMetal2 width=4
*rlgc-unused line net=in length=40
*rlgc-unused T name=JB 1=C1.minus 2=LG.1 3=LB.1
*rlgc-unused line replace=LB length=112
*rlgc-unused line replace=LG length=26
*rlgc-unused line replace=LE length=16 layer=TopMetal1 width=8
*rlgc-unused line from=Q2.c,RL.2 to=JC.1 length=30
*rlgc-unused T name=JC 2=LO.1 3=LC.2
*rlgc-unused line replace=LC length=180 bends=1
*rlgc-unused line replace=LO length=32
*rlgc-unused line net=out length=60 bends=1

**** end user architecture code
**.ends
.GLOBAL GND
.end
