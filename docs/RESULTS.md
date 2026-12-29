# Results on IHP SG13G2

All S-parameter errors are the largest |S_predicted - S_EM| over the matrix, with the EM ports added to the prediction, so
the EM data are used as they came out of the solver.

## EM setup

- Solver: AWS Palace 0.20 (3D finite elements, second order), the solver of IHP's gds2palace flow. Stackup:
  `SG13G2_nosub.xml` from gds2palace, IHP's version for layouts where a metal plane shields the silicon.
- Ground: Metal1, 3000 x 3000 um for every structure, 10 times the longest training line (300 um). It has the real
  thickness and conductivity. It is the bottom of the model: nothing below it is simulated.
- Signal metal is meshed inside with thin cells at each face, so the skin effect is solved, not assumed.
- Mesh: our own graded rectangular mesh (`em/em_solve.py`), the same cross-section for every length.
- Frequencies: 1, 20, 40, 80, 100, 120 GHz for lines; 1, 40, 120 for T; 40, 120 for L; 40, 100 for the composed paths.

Checks of the EM itself, TopMetal2 lines at 100 GHz:
- finer cells in the metal change the loss by about 0.4 % (from cells of 0.3 to 0.15 um) and coarser ones by 1.8 %
  (0.6 um; the runs used about 0.47 um)
- finer cells beside the line change L by +0.4 % and C by -0.4 %
- the same 60 um line meshed by gds2palace with tetrahedra comes closer to ours as its mesh is refined; at the finest
  mesh tried L differs by 0.3 %, C by 1.4 %, loss by 2.4 %, S by 0.002

## Lines

100 training lines: 5 layers, 4 widths, lengths 5, 20, 60, 150, 300 um. 15 held-out lines with other widths and lengths.

| model, same training rows | median error | worst error |
|---|---|---|
| **RLGC per um + line equations** (`rlgc train`) | 0.0002 | 0.0078 |
| Gaussian process on S | 0.0008 | 0.0215 |
| linear interpolation of S | 0.0038 | 0.0732 |
| neural net on S | 0.0078 | 0.0780 |
| random forest on S | 0.0301 | 0.2507 |

The worst case is a 12 um TopMetal2 line at 120 GHz. For training lines of 5 um the error is up to 0.022 on TopMetal2, 0.009
on TopMetal1 and 0.005 or less below. These lines are not longer than the height of the metal over the ground, so
their two EM ports couple directly, and that is not part of the line model. They are left out of the fit
(`--min-length 20`) and only reported.

## T and L

20 EM runs: T and L on 5 layers, 2 widths each, 60 um arms. The ports and the line beyond 10 um are removed; what is left
is a star: series R and L in each arm, C at the centre. Two effects of the arm length, on a T with 100 um arms at 100 GHz:

```
TopMetal2 w=8 um at [100.0] GHz, compared with EM of a T with 100 um arms
  A: EM arm    5 um: max |dS| 0.0083   excess in um of line: C -10.96  L through -1.62  L stub -6.75
  A: EM arm   10 um: max |dS| 0.0097   excess in um of line: C -12.08  L through -0.83  L stub -6.69
  A: EM arm   20 um: max |dS| 0.0081   excess in um of line: C -13.70  L through -0.38  L stub -7.59
  A: EM arm   40 um: max |dS| 0.0052   excess in um of line: C -14.94  L through -0.21  L stub -8.64
  A: EM arm  100 um: max |dS| 0.0018   excess in um of line: C -15.89  L through -0.46  L stub -9.76
  B: lumped block with   5 um arms: max |dS| 0.0015
  B: lumped block with  10 um arms: max |dS| 0.0018
  B: lumped block with  15 um arms: max |dS| 0.0025
  B: lumped block with  20 um arms: max |dS| 0.0031
  B: lumped block with  30 um arms: max |dS| 0.0044
  B: lumped block with  40 um arms: max |dS| 0.0057
  B: lumped block with  60 um arms: max |dS| 0.0083
Metal3 w=4 um at [100.0] GHz, compared with EM of a T with 100 um arms
  A: EM arm    5 um: max |dS| 0.0022   excess in um of line: C -4.03  L through -0.33  L stub -2.41
  A: EM arm   10 um: max |dS| 0.0016   excess in um of line: C -4.36  L through -0.31  L stub -2.63
  A: EM arm   20 um: max |dS| 0.0012   excess in um of line: C -4.73  L through -0.27  L stub -2.74
  A: EM arm   40 um: max |dS| 0.0008   excess in um of line: C -5.09  L through -0.25  L stub -2.77
  A: EM arm  100 um: max |dS| 0.0007   excess in um of line: C -5.54  L through -0.23  L stub -2.77
  B: lumped block with   5 um arms: max |dS| 0.0005
  B: lumped block with  10 um arms: max |dS| 0.0007
  B: lumped block with  15 um arms: max |dS| 0.0009
  B: lumped block with  20 um arms: max |dS| 0.0010
  B: lumped block with  30 um arms: max |dS| 0.0013
  B: lumped block with  40 um arms: max |dS| 0.0016
  B: lumped block with  60 um arms: max |dS| 0.0036
```

- (B) Arms of 5 to 10 um are right for the block itself: error 0.002 or less. Longer blocks get worse, because one
  lumped star no longer describes them. `--arm` changes the length, also in `rlgc predict`. It must be more than half the width.
- (A) The EM runs behind the block need longer arms than that, or the ports sit too close to the junction: 0.008 to 0.010
  with 5 to 20 um arms on TopMetal2. That is why the training runs have 60 um arms.

## Joined pieces against EM of the whole path

Lines, L and T predicted separately, joined, and compared with one EM run of the complete structure. None of these
structures or widths was used to train the T and L blocks.

| structure | arms | error at 40 / 100 GHz |
|---|---|---|
| T, TopMetal2, 8 um | 150, 150, stub 80 um | 0.0013 / 0.0037 |
| L, TopMetal2, 6 um | 150 um | 0.0019 / 0.0042 |
| T, Metal5, 3 um | 120, 120, stub 50 um | 0.0004 / 0.0006 |
| L, Metal3, 4 um | 120 um | 0.0003 / 0.0004 |
| T, TopMetal1, 8 um | 120, 120, stub 60 um | 0.0002 / 0.0011 |

## SPICE netlists

ngspice against EM: worst 0.0078 over the held-out lines, 0.0049 over the joined paths. Against the model
itself the netlists are within 0.0052. They use R, L and C only. R(f) comes from R-L pairs, so one netlist covers 1 to 120 GHz.
Below 1 GHz nothing was fitted; the resistance settles at the constant part of the fit.

## Limits

- One isolated line over a solid Metal1 plane. No coupling between lines, no slotted or distant ground, no vias or
  layer changes, no metal fill.
- T and L have the same width in all arms, and L has equal metal on both sides. Corners are square, not mitred.
- Metal2 is not in the training set. Dielectric loss is zero, as in IHP's stackup file, so G is practically zero.
- Trained widths: 2 to 16 um on TopMetal2 and TopMetal1, 1 to 8 um on Metal5, Metal4 and Metal3. T and L: 3 to 12 um and 1.5
  to 6 um. `rlgc predict` prints a warning outside the ranges.

## Fitted values

| layer | width um | R mohm/um at 40 / 80 / 100 GHz | L pH/um at 80 GHz | C fF/um | Zc ohm |
|---|---|---|---|---|---|
| TopMetal2 | 2 | 11.9 / 15.9 / 17.5 | 0.573 | 0.073 | 89 |
| TopMetal2 | 4 | 8.7 / 11.4 / 12.7 | 0.499 | 0.082 | 78 |
| TopMetal2 | 8 | 6.1 / 8.1 / 9.0 | 0.410 | 0.099 | 64 |
| TopMetal2 | 16 | 4.3 / 5.5 / 6.1 | 0.310 | 0.130 | 49 |
| TopMetal1 | 2 | 16.6 / 22.1 / 24.3 | 0.496 | 0.096 | 72 |
| TopMetal1 | 4 | 11.8 / 15.5 / 17.1 | 0.410 | 0.115 | 60 |
| TopMetal1 | 8 | 8.2 / 10.7 / 11.7 | 0.313 | 0.148 | 46 |
| TopMetal1 | 16 | 5.5 / 7.0 / 7.7 | 0.218 | 0.210 | 32 |
| Metal5 | 1 | 93.1 / 95.9 / 97.8 | 0.632 | 0.079 | 89 |
| Metal5 | 2 | 49.9 / 54.0 / 56.4 | 0.527 | 0.094 | 75 |
| Metal5 | 4 | 28.6 / 32.0 / 33.6 | 0.407 | 0.120 | 58 |
| Metal5 | 8 | 16.8 / 18.8 / 19.7 | 0.288 | 0.167 | 42 |
| Metal4 | 1 | 94.6 / 97.5 / 99.6 | 0.573 | 0.089 | 80 |
| Metal4 | 2 | 51.3 / 55.5 / 58.0 | 0.469 | 0.109 | 66 |
| Metal4 | 4 | 29.7 / 33.1 / 34.8 | 0.351 | 0.143 | 49 |
| Metal4 | 8 | 17.4 / 19.4 / 20.4 | 0.240 | 0.207 | 34 |
| Metal3 | 1 | 97.6 / 100.9 / 103.2 | 0.490 | 0.109 | 67 |
| Metal3 | 2 | 54.1 / 58.6 / 61.2 | 0.387 | 0.138 | 53 |
| Metal3 | 4 | 31.7 / 35.1 / 36.8 | 0.276 | 0.192 | 38 |
| Metal3 | 8 | 18.4 / 20.4 / 21.5 | 0.179 | 0.293 | 25 |
