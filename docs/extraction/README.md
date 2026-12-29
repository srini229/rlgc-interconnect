# From S-parameters to R, L, G and C: the expressions, with one worked example

The example is one line from the training data, **TopMetal2, 8 um wide, at 100 GHz**, simulated in two lengths, 60 and 150 um.
Every number below can be checked with a calculator, and

    python docs/extraction/example.py

prints them all from the CSV files, under the same step numbers. The same expressions are in `rlgc/common.py` and `rlgc/train.py`.

The idea in short: a line repeats itself every micrometre, and the EM ports at its ends do not. Two lengths of the same line
have the same ports, so what differs between them is pure line.

## 1. Start: S-parameters

From `data/lines.csv`, with 50 ohm reference. The line is symmetric, so S22 = S11 and S12 = S21.

| length | S11 | S21 |
|---|---|---|
| 60 um | 0.0282 + 0.0691j | 0.9457 - 0.2956j |
| 150 um | 0.1037 + 0.1113j | 0.7665 - 0.6026j |

S-parameters describe waves, so the line is hard to see in them. The next step turns them into voltages and currents.

## 2. S to ABCD

An ABCD matrix gives voltage and current at one end from those at the other end. Its use here: pieces in a row are a
**product** of matrices. With $Z_0$ = 50 ohm,

```math
\begin{aligned}
A &= \frac{(1+S_{11})(1-S_{22})+S_{12}S_{21}}{2S_{21}} &
B &= Z_0\frac{(1+S_{11})(1+S_{22})-S_{12}S_{21}}{2S_{21}} \\
C &= \frac{1}{Z_0}\frac{(1-S_{11})(1-S_{22})-S_{12}S_{21}}{2S_{21}} &
D &= \frac{(1-S_{11})(1+S_{22})+S_{12}S_{21}}{2S_{21}}
\end{aligned}
```

| length | A = D | B (ohm) | C (mS) |
|---|---|---|---|
| 60 um | 0.9570 + 0.0015j | 0.633 + 18.732j | -0.002 + 4.491j |
| 150 um | 0.7944 + 0.0068j | 1.247 + 39.127j | -0.023 + 9.431j |

Already readable: B is mostly the series impedance of the wire (inductive), C mostly its shunt admittance (capacitive).

A uniform line of length $l$ has

```math
\begin{bmatrix} A & B \\ C & D \end{bmatrix} =
\begin{bmatrix} \cosh\gamma l & Z_c\sinh\gamma l \\ \sinh(\gamma l)/Z_c & \cosh\gamma l \end{bmatrix}
```

where $\gamma$ says how fast the wave is damped and turns per um, and $Z_c$ is its ratio of voltage to current.

### What goes wrong with one length

Use the 60 um line alone and believe that formula: $\gamma = \text{arccosh}(A)/l$ gives 4905 rad/m for the imaginary part, and
in the end L = 0.504 pH/um and C = 0.121 fF/um. Both are about 23 % too high. The EM ports have an inductance
and a capacitance of their own, and we have spread them over the 60 um as if they were wire.

## 3. The propagation constant, from two lengths

With a port $P$ at one end and its mirror image $P'$ at the other, the two simulations are

```math
M_1 = P\ T(l_1)\ P' \qquad M_2 = P\ T(l_2)\ P'
```

so the right-hand port cancels:

```math
M_2 M_1^{-1} = P\ T(l_2-l_1)\ P^{-1}
```

The matrix $P$ around the outside changes the entries but not the trace. The trace of a line is $2\cosh$, so

```math
\gamma = \frac{1}{l_2-l_1}\ \text{arccosh}\left(\frac{1}{2}\text{trace}(M_2M_1^{-1})\right)
```

**No knowledge of the ports is needed.** Here half the trace is 0.93641 + 0.00218j, and over the 90 um of difference

```math
\gamma = 68.9 + 3984\,j \text{ per metre}
```

By hand: arccos(0.93641) = 0.3586 rad, and 0.3586 / 90 um = 3984 rad/m. That is a loss of 0.60 dB/mm and a wavelength of
2π / 3984 = 1577 um. The square root and arccosh have two signs; take the one with a positive real part, since a wire loses power.

## 4. The characteristic impedance, then R, L, G and C

From the line matrix, $B/C = Z_c^2$, so

```math
Z_c = \sqrt{B/C}
```

For 60 um: $\sqrt{18.73 / 0.004491}$ = 64.6 ohm. In full, 64.59 - 1.10j. Then, with $\omega = 2\pi f$ = 6.283e11 rad/s,

```math
R + j\omega L = \gamma Z_c \qquad\qquad G + j\omega C = \gamma / Z_c
```

By hand, with the large parts only:

- L = 3984 · 64.59 / 6.283e11 = 4.10e-7 H/m = **0.410 pH/um**
- C = 3984 / 64.59 / 6.283e11 = 9.82e-11 F/m = **0.098 fF/um**
- R is the small real part, 68.9 · 64.59 + 3984 · 1.10 = 8.8e3 ohm/m = **8.8 mohm/um**. Both terms matter.
- G comes out near zero, as it should: the dielectric in the EM setup has no loss.

The two lengths give 0.4095 and 0.4084 pH/um, so this is already close. But $Z_c$ still has the ports in it.

## 5. The ports

A port is modelled as a series R and L, then a shunt C on the line side. With $z = R_p + j\omega L_p$ and $y = j\omega C_p$,

```math
P = \begin{bmatrix} 1+zy & z \\ y & 1 \end{bmatrix} \qquad
P' = \begin{bmatrix} 1 & z \\ y & 1+zy \end{bmatrix} \qquad
T = P^{-1} M P'^{-1}
```

The fit of step 6 gives $R_p$ = 0.05 ohm, $L_p$ = 2.73 pH, $C_p$ = 0.66 fF. Two things to notice:

- 2.73 pH is what 2.73 / 0.408 = 6.7 um of this line has, and 0.66 fF is what 0.66 / 0.0986 = 6.7 um has. Each port acts like
  almost 7 um of extra line. Two of them on a 60 um line are 13.4 um, or 22 %, which is the error of step 2.
- $\sqrt{L_p/C_p}$ is 64 ohm, the same as the line. That is why $Z_c$ in step 4 was right although the ports were
  still there. This is luck of this port and this line, not a rule.

With the ports removed, each length by itself gives nearly the same line:

| length | R (mohm/um) | L (pH/um) | C (fF/um) |
|---|---|---|---|
| 60 um | 9.27 | 0.4133 | 0.0988 |
| 150 um | 9.01 | 0.4100 | 0.0987 |

## 6. All lengths together: least squares

Steps 3 to 5 use two lengths and need the port from somewhere. `rlgc train` therefore turns the question around. It looks for the
line and the port that reproduce **all** simulated lengths at **all** frequencies at once:

```math
\min \sum_{l}\sum_{f} w_f^2 \sum_{k=1,2}
\left| S^{\text{model}}_{1k}(f,l) - S^{\text{EM}}_{1k}(f,l) \right|^2
\qquad S^{\text{model}} = \text{S of } P\ T(l)\ P'
```

- **Unknowns:** R, L, G, C at each frequency, shared by all lengths, and one $R_p$, $L_p$, $C_p$ shared by everything. With 6 frequencies
  that is 27 numbers.
- **Data:** 4 lengths, 6 frequencies, S11 and S12, real and imaginary: 96 numbers.
- **Weight:** $w_f^2 = \max(1, 20\text{ GHz}/f)$. At 1 GHz the line is almost a perfect through and R and L hardly show, so those errors
  count more.
- **Start:** $\gamma$ from the shortest and the longest line as in step 3, and 50 ohm.
- Lines shorter than 20 um are left out: their two ports couple directly, which this port model does not contain.

| at 100 GHz | R (mohm/um) | L (pH/um) | G (uS/um) | C (fF/um) |
|---|---|---|---|---|
| step 4, by hand from 60 and 150 um | 8.84 | 0.4095 | 0.014 | 0.0982 |
| step 6, least squares | 8.97 | 0.4084 | 0.000 | 0.0986 |

**Check on a line that was not used**, 35 um long. Put the fitted values into the line matrix, add the ports, and convert back to S:

| | S11 | S21 |
|---|---|---|
| predicted | 0.0135 + 0.0468j | 0.9752 - 0.1964j |
| EM | 0.0138 + 0.0472j | 0.9749 - 0.1969j |

The largest difference is 0.0006.

## 7. Other widths and frequencies

R, L and C change smoothly with width, roughly as powers of it, and a power is a straight line on log-log axes. Between two widths
$w_a$ and $w_b$:

```math
\ln L(w) = (1-x)\ln L(w_a) + x\ln L(w_b) \qquad x = \frac{\ln(w/w_a)}{\ln(w_b/w_a)}
```

For 6 um, between 4 um (0.4978 pH/um) and 8 um (0.4084 pH/um): x = ln 1.5 / ln 2 = 0.585, and
L = 0.4978^0.415 · 0.4084^0.585 = 0.443 pH/um. The model uses all four trained widths and a smooth curve (PCHIP) in place of the
straight line, and gets 0.447.

Between frequencies the same is done against $\sqrt{f}$, because the skin effect makes R grow with $\sqrt{f}$. G is interpolated
without the logarithm, since it can be zero.

## 8. L and T: what a junction has more, or less, than plain line

Take the T, TopMetal2, 12 um wide, at 40 GHz, simulated with 60 um arms. The ports and 50 um of line are removed from each arm
as in step 5, and a block with 10 um arms is left. It is read as a **star**: a series $z_i = R_i + j\omega L_i$ in each arm, and a
capacitor C from the centre to ground.

Convert the block to Z-parameters, $Z = Z_0 (I-S)^{-1}(I+S)$. In a star, a current into port 1 lifts all ports by the voltage of the
centre, and port 1 also by the drop in its own arm. Subtracting leaves the arm:

```math
z_1 = Z_{11} + Z_{23} - Z_{12} - Z_{13}
```

and the same for the other two with the indices exchanged. For an L there is no third port, and $z_1 = Z_{11} - Z_{12}$. The centre
follows from tying all ports together. The current then sees the arms in parallel, in series with C. With $Y = Z^{-1}$:

```math
\frac{1}{j\omega C} = \frac{1}{\sum_{ij} Y_{ij}} - \frac{1}{\sum_i 1/z_i}
```

| | junction | same length of plain line | difference, as um of line |
|---|---|---|---|
| L, arms 1 and 2 (through) | 3.37 pH each | 3.56 pH (10 um) | -0.5 um |
| L, arm 3 (branch) | -0.26 pH | 3.56 pH (10 um) | -10.7 um |
| C, centre | 1.44 fF | 3.44 fF (30 um) | -17.5 um |

These numbers make sense on a drawing:

- The three 10 um arms start at the centre and **overlap** there. The metal of the T covers less area than 30 um of line, so C is smaller.
- The branch current spreads into the 12 um wide through line almost at once. The first 6 um of the branch are inside that line.
- The small negative inductance is not an error. It stands for the mutual inductance between the arms, which a star has no other place
  for. In the SPICE netlist it is set to zero, because all elements there are positive.

What is stored in the model is the last column. In um of line the corrections change little with frequency and about linearly with width,
so two widths are enough.

## 9. Into SPICE

The line is cut into sections of at most 1/50 wavelength. Each has half of its C at either end and R and L between them. R and L depend on
frequency, and SPICE elements do not, so the series branch is $R_0 + j\omega L_0$ plus up to three pairs of R and L in parallel:

```math
Z(\omega) = R_0 + j\omega L_0 + \sum_k \frac{j\omega L_k R_k}{R_k + j\omega L_k}
```

At low frequency the current takes $L_k$ and avoids $R_k$. At high frequency it is pushed into $R_k$, so the resistance rises as in the
real wire. See `rlgc/spice.py`, and [ANNOTATE.md](../ANNOTATE.md) for use in a design.

## Assumptions

One quasi-TEM wave on each line, the same port on every structure, symmetric lines, and nothing nearby. A solid ground plane keeps the
first one true here.
