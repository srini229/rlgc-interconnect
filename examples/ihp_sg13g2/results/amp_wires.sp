** sch_path: amp.sch
**.subckt amp
XQ1 x b net2 GND npn13G2 Nx=8 selft=0 dtemp=9.3
XQ2 c net1 x GND npn13G2 Nx=8 selft=0 dtemp=9.8
VC net1 GND 1.807
V1 in GND dc 0 ac 1 portnum 1 z0 50
XC1 in_w1 g GND cap_rfcmim w=20.0e-6 l=20.0e-6 wfeed=19.0e-6 m=1 mm_ok=0
* replaced: LB g net4 56p m=1
VB net4 GND 0.8575
* replaced: LG g b 13p m=1
* replaced: LE net2 GND 5p m=1
RL vdd c 130 m=1
* replaced: LC vdd c 90p m=1
VDD vdd GND 1.95
* replaced: LO c net3 16p m=1
XC2 net3 out GND cap_rfcmim w=7.0e-6 l=7.0e-6 wfeed=6.0e-6 m=1 mm_ok=0
V2 out_w1 GND dc 0 ac 0 portnum 2 z0 50
**** begin user architecture code

.lib cornerHBT.lib hbt_typ
.lib cornerCAP.lib cap_typ
.temp 27

.control
sp lin 221 10g 120g
wrdata sparam.txt S_1_1 S_2_1 S_1_2 S_2_2
.endc

*rlgc-done default layer=TopMetal2 width=4
*rlgc-done line net=in length=40
Xrlgc_in_1 in in_w1 0 rlgc_line_topmetal2_w4_l40
*rlgc-done T name=JB 1=C1.minus 2=LG.1 3=LB.1
Xrlgc_JB g g_w1 g_w2 0 rlgc_t_topmetal2_w4_a10
*rlgc-done line replace=LB length=112
Xrlgc_LB g_w2 net4 0 rlgc_line_topmetal2_w4_l102
*rlgc-done line replace=LG length=26
Xrlgc_LG g_w1 b 0 rlgc_line_topmetal2_w4_l16
*rlgc-done line replace=LE length=16 layer=TopMetal1 width=8
Xrlgc_LE net2 GND 0 rlgc_line_topmetal1_w8_l16
*rlgc-done line from=Q2.c,RL.2 to=JC.1 length=30
Xrlgc_w_6 c c_w1 0 rlgc_line_topmetal2_w4_l20
*rlgc-done T name=JC 2=LO.1 3=LC.2
Xrlgc_JC c_w1 c_w2 c_w3 0 rlgc_t_topmetal2_w4_a10
*rlgc-done line replace=LC length=180 bends=1
Xrlgc_LC_0 vdd rlgc_lc_1 0 rlgc_line_topmetal2_w4_l75
Xrlgc_LC_b0 rlgc_lc_1 rlgc_lc_2 0 rlgc_l_topmetal2_w4_a10
Xrlgc_LC_1 rlgc_lc_2 c_w3 0 rlgc_line_topmetal2_w4_l75
*rlgc-done line replace=LO length=32
Xrlgc_LO c_w2 net3 0 rlgc_line_topmetal2_w4_l22
*rlgc-done line net=out length=60 bends=1
Xrlgc_out_10_0 out rlgc_out_10_1 0 rlgc_line_topmetal2_w4_l20
Xrlgc_out_10_b0 rlgc_out_10_1 rlgc_out_10_2 0 rlgc_l_topmetal2_w4_a10
Xrlgc_out_10_1 rlgc_out_10_2 out_w1 0 rlgc_line_topmetal2_w4_l20

**** end user architecture code
**.ends
.GLOBAL GND

* interconnect written by rlgc annotate
* line on TopMetal2, width 4 um, length 40 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l40 p1 p2 gnd
Cna0 p1 gnd 8.18428e-16
Rn0s0 p1 n0_1 0.0749129
Ln0s1 n0_1 n0_2 9.69779e-12
Rn0p2 n0_2 n0_3 0.03156
Ln0p2 n0_2 n0_3 1.8509e-12
Rn0p3 n0_3 n0_4 0.0865046
Ln0p3 n0_3 n0_4 4.45188e-13
Rn0p4 n0_4 n1 0.352212
Ln0p4 n0_4 n1 2.7479e-13
Cnb0 n1 gnd 8.18428e-16
Cna1 n1 gnd 8.18428e-16
Rn1s0 n1 n1_1 0.0749129
Ln1s1 n1_1 n1_2 9.69779e-12
Rn1p2 n1_2 n1_3 0.03156
Ln1p2 n1_2 n1_3 1.8509e-12
Rn1p3 n1_3 n1_4 0.0865046
Ln1p3 n1_3 n1_4 4.45188e-13
Rn1p4 n1_4 p2 0.352212
Ln1p4 n1_4 p2 2.7479e-13
Cnb1 p2 gnd 8.18428e-16
.ends rlgc_line_topmetal2_w4_l40

* T on TopMetal2, width 4 um, arm 10 um (junction centre to pin)
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_t_topmetal2_w4_a10 p1 p2 p3 gnd
Rj1s0 p1 j1_1 0.0406179
Lj1s1 j1_1 j1_2 4.88146e-12
Rj1p2 j1_2 j1_3 0.0204177
Lj1p2 j1_2 j1_3 5.13573e-13
Rj1p3 j1_3 j1_4 0.0477961
Lj1p3 j1_3 j1_4 2.24201e-13
Rj1p4 j1_4 c 0.162741
Lj1p4 j1_4 c 1.30302e-13
Rj2s0 p2 j2_1 0.0406179
Lj2s1 j2_1 j2_2 4.88146e-12
Rj2p2 j2_2 j2_3 0.0204175
Lj2p2 j2_2 j2_3 5.13554e-13
Rj2p3 j2_3 j2_4 0.0477955
Lj2p3 j2_3 j2_4 2.24203e-13
Rj2p4 j2_4 c 0.162741
Lj2p4 j2_4 c 1.30303e-13
Rj3s0 p3 j3_1 0.0127495
Lj3s1 j3_1 j3_2 1.25062e-12
Rj3p2 j3_2 j3_3 0.0424084
Lj3p2 j3_2 j3_3 3.79801e-13
Rj3p3 j3_3 c 0.0990241
Lj3p3 j3_3 c 9.26955e-14
Cj c gnd 1.34226e-15
.ends rlgc_t_topmetal2_w4_a10

* line on TopMetal2, width 4 um, length 102 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l102 p1 p2 gnd
Cna0 p1 gnd 1.0435e-15
Rn0s0 p1 n0_1 0.0955139
Ln0s1 n0_1 n0_2 1.23647e-11
Rn0p2 n0_2 n0_3 0.040239
Ln0p2 n0_2 n0_3 2.3599e-12
Rn0p3 n0_3 n0_4 0.110293
Ln0p3 n0_3 n0_4 5.67615e-13
Rn0p4 n0_4 n1 0.449071
Ln0p4 n0_4 n1 3.50357e-13
Cnb0 n1 gnd 1.0435e-15
Cna1 n1 gnd 1.0435e-15
Rn1s0 n1 n1_1 0.0955139
Ln1s1 n1_1 n1_2 1.23647e-11
Rn1p2 n1_2 n1_3 0.040239
Ln1p2 n1_2 n1_3 2.3599e-12
Rn1p3 n1_3 n1_4 0.110293
Ln1p3 n1_3 n1_4 5.67615e-13
Rn1p4 n1_4 n2 0.449071
Ln1p4 n1_4 n2 3.50357e-13
Cnb1 n2 gnd 1.0435e-15
Cna2 n2 gnd 1.0435e-15
Rn2s0 n2 n2_1 0.0955139
Ln2s1 n2_1 n2_2 1.23647e-11
Rn2p2 n2_2 n2_3 0.040239
Ln2p2 n2_2 n2_3 2.3599e-12
Rn2p3 n2_3 n2_4 0.110293
Ln2p3 n2_3 n2_4 5.67615e-13
Rn2p4 n2_4 n3 0.449071
Ln2p4 n2_4 n3 3.50357e-13
Cnb2 n3 gnd 1.0435e-15
Cna3 n3 gnd 1.0435e-15
Rn3s0 n3 n3_1 0.0955139
Ln3s1 n3_1 n3_2 1.23647e-11
Rn3p2 n3_2 n3_3 0.040239
Ln3p2 n3_2 n3_3 2.3599e-12
Rn3p3 n3_3 n3_4 0.110293
Ln3p3 n3_3 n3_4 5.67615e-13
Rn3p4 n3_4 p2 0.449071
Ln3p4 n3_4 p2 3.50357e-13
Cnb3 p2 gnd 1.0435e-15
.ends rlgc_line_topmetal2_w4_l102

* line on TopMetal2, width 4 um, length 16 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l16 p1 p2 gnd
Cna0 p1 gnd 6.54742e-16
Rn0s0 p1 n0_1 0.0599303
Ln0s1 n0_1 n0_2 7.75823e-12
Rn0p2 n0_2 n0_3 0.025248
Ln0p2 n0_2 n0_3 1.48072e-12
Rn0p3 n0_3 n0_4 0.0692037
Ln0p3 n0_3 n0_4 3.56151e-13
Rn0p4 n0_4 p2 0.28177
Ln0p4 n0_4 p2 2.19832e-13
Cnb0 p2 gnd 6.54742e-16
.ends rlgc_line_topmetal2_w4_l16

* line on TopMetal1, width 8 um, length 16 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal1_w8_l16 p1 p2 gnd
Cna0 p1 gnd 1.18296e-15
Rn0s0 p1 n0_1 0.0545535
Ln0s1 n0_1 n0_2 4.81331e-12
Rn0p2 n0_2 n0_3 0.0360083
Ln0p2 n0_2 n0_3 3.16126e-12
Rn0p3 n0_3 n0_4 0.06029
Ln0p3 n0_3 n0_4 2.56538e-13
Rn0p4 n0_4 p2 0.234283
Ln0p4 n0_4 p2 1.80568e-13
Cnb0 p2 gnd 1.18296e-15
.ends rlgc_line_topmetal1_w8_l16

* line on TopMetal2, width 4 um, length 20 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l20 p1 p2 gnd
Cna0 p1 gnd 8.18428e-16
Rn0s0 p1 n0_1 0.0749129
Ln0s1 n0_1 n0_2 9.69779e-12
Rn0p2 n0_2 n0_3 0.03156
Ln0p2 n0_2 n0_3 1.8509e-12
Rn0p3 n0_3 n0_4 0.0865046
Ln0p3 n0_3 n0_4 4.45188e-13
Rn0p4 n0_4 p2 0.352212
Ln0p4 n0_4 p2 2.7479e-13
Cnb0 p2 gnd 8.18428e-16
.ends rlgc_line_topmetal2_w4_l20

* line on TopMetal2, width 4 um, length 75 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l75 p1 p2 gnd
Cna0 p1 gnd 1.02303e-15
Rn0s0 p1 n0_1 0.0936411
Ln0s1 n0_1 n0_2 1.21222e-11
Rn0p2 n0_2 n0_3 0.03945
Ln0p2 n0_2 n0_3 2.31362e-12
Rn0p3 n0_3 n0_4 0.108131
Ln0p3 n0_3 n0_4 5.56485e-13
Rn0p4 n0_4 n1 0.440265
Ln0p4 n0_4 n1 3.43487e-13
Cnb0 n1 gnd 1.02303e-15
Cna1 n1 gnd 1.02303e-15
Rn1s0 n1 n1_1 0.0936411
Ln1s1 n1_1 n1_2 1.21222e-11
Rn1p2 n1_2 n1_3 0.03945
Ln1p2 n1_2 n1_3 2.31362e-12
Rn1p3 n1_3 n1_4 0.108131
Ln1p3 n1_3 n1_4 5.56485e-13
Rn1p4 n1_4 n2 0.440265
Ln1p4 n1_4 n2 3.43487e-13
Cnb1 n2 gnd 1.02303e-15
Cna2 n2 gnd 1.02303e-15
Rn2s0 n2 n2_1 0.0936411
Ln2s1 n2_1 n2_2 1.21222e-11
Rn2p2 n2_2 n2_3 0.03945
Ln2p2 n2_2 n2_3 2.31362e-12
Rn2p3 n2_3 n2_4 0.108131
Ln2p3 n2_3 n2_4 5.56485e-13
Rn2p4 n2_4 p2 0.440265
Ln2p4 n2_4 p2 3.43487e-13
Cnb2 p2 gnd 1.02303e-15
.ends rlgc_line_topmetal2_w4_l75

* L on TopMetal2, width 4 um, arm 10 um (junction centre to pin)
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_l_topmetal2_w4_a10 p1 p2 gnd
Rj1s0 p1 j1_1 0.0321052
Lj1s1 j1_1 j1_2 3.09622e-12
Rj1p2 j1_2 j1_3 0.0130753
Lj1p2 j1_2 j1_3 5.64447e-13
Rj1p3 j1_3 j1_4 0.0356663
Lj1p3 j1_3 j1_4 1.81222e-13
Rj1p4 j1_4 c 0.148532
Lj1p4 j1_4 c 1.16857e-13
Rj2s0 p2 j2_1 0.0321052
Lj2s1 j2_1 j2_2 3.09622e-12
Rj2p2 j2_2 j2_3 0.0130753
Lj2p2 j2_2 j2_3 5.64447e-13
Rj2p3 j2_3 j2_4 0.0356663
Lj2p3 j2_3 j2_4 1.81222e-13
Rj2p4 j2_4 c 0.148532
Lj2p4 j2_4 c 1.16857e-13
Cj c gnd 1.41607e-15
.ends rlgc_l_topmetal2_w4_a10

* line on TopMetal2, width 4 um, length 22 um
* valid from 1 to 120 GHz; isolated line over a solid ground plane; gnd = that plane
.subckt rlgc_line_topmetal2_w4_l22 p1 p2 gnd
Cna0 p1 gnd 9.00271e-16
Rn0s0 p1 n0_1 0.0824042
Ln0s1 n0_1 n0_2 1.06676e-11
Rn0p2 n0_2 n0_3 0.034716
Ln0p2 n0_2 n0_3 2.03599e-12
Rn0p3 n0_3 n0_4 0.0951551
Ln0p3 n0_3 n0_4 4.89707e-13
Rn0p4 n0_4 p2 0.387434
Ln0p4 n0_4 p2 3.02269e-13
Cnb0 p2 gnd 9.00271e-16
.ends rlgc_line_topmetal2_w4_l22

.end
