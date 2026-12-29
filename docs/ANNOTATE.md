# Wires in a netlist or schematic

    python -m rlgc annotate MODEL DESIGN -o OUT.sp [--ideal] [--freq 80] [-I DIR] [--rcfile xschemrc]

DESIGN is a SPICE netlist, or an xschem `.sch` file, which is netlisted first. OUT.sp is one self-contained netlist with the
wires in it. DESIGN is never changed. `--ideal` keeps all wires perfect, for a comparison.
The command prints every piece with its R, L, C and nodes, and notes what lies outside the trained range.

There are two ways to say what the wires are. They can be mixed.

## 1. Comment lines

They go anywhere in the netlist, or in a text block (`code_shown.sym`) of the schematic. Inside a `.subckt` they
describe the nets of that subcircuit. Without this tool they are plain comments, so the design still simulates as it is.

| line | meaning |
|---|---|
| `*rlgc default layer=TopMetal2 width=4` | for the lines that follow |
| `*rlgc line net=out length=120` | the net has two terminals; the line goes between them |
| `*rlgc line from=Q1.c to=C2.1 length=60` | from one terminal to another |
| `*rlgc line replace=L2 length=150` | an ideal two-terminal element, usually an inductor, becomes a line |
| `*rlgc T name=J1` | junction: ports 1 and 2 are the through line, 3 is the branch |
| `*rlgc L name=K1` | corner with ports 1 and 2; `bends=` on a line is usually simpler |

Where a wire can end (`from=`, `to=`, and `1=`, `2=`, `3=` of a T or L). A comma joins several ends:

| end | meaning |
|---|---|
| `Q1.b`, `C2.1`, `C1.minus` | a pin of an element, by name or number. Names of subcircuit pins are read from the `.subckt` line, also in included files. `Q1` finds `XQ1` |
| `J1.2` | a port of a T, an L or a named line |
| `port:out` | the port `out` of the surrounding `.subckt` |
| `net:vdd` | the net `vdd` with everything on it that is not named elsewhere; also a way to end a stub on another net |
| `open` | nothing: an open stub |

Other keys: `bends=2` puts corners in a line at equal distances, `arm=6` changes the arm of a T, L or bend (default 10 um),
`name=` names a piece, and `keep=C2.1` chooses the terminal that keeps the net's name.

A junction with a line on each side:

    *rlgc default layer=TopMetal2 width=4
    *rlgc T name=J1 3=LB.1
    *rlgc line from=C1.2 to=J1.1 length=40
    *rlgc line from=J1.2 to=Q1.b length=25
    *rlgc line replace=LB length=112

## 2. Symbols in xschem

`rlgc_line.sym`, `rlgc_l.sym` and `rlgc_t.sym` have the properties `layer`, `w`, `l`, `bends`, `arm` and `gnd`. Add their
folder to the library path in your xschemrc:

    append XSCHEM_LIBRARY_PATH :/path/to/rlgc-interconnect/rlgc/xschem

Such a netlist cannot be simulated before `rlgc annotate` has run. For perfect wires use `--ideal`: each symbol
becomes a short.

`rlgc annotate` finds the xschemrc of `$PDK_ROOT/$PDK`, or one beside the schematic. You can also use xschem's Netlist
button and give the resulting file to `rlgc annotate`.

## Rules

- **Lengths** are in um along the centre of the wire, from terminal or junction centre to the next one. The arms of a T or L
  are taken off the lines that touch it, and off a line for its own bends. A line shorter than those arms is refused; use a
  smaller `arm=`, but more than half the width.
- **Every terminal** of a net must be on the wire. If one is missing, the command stops and names it.
- **Net names.** A net is split where a line goes in. The old name stays with the port of the subcircuit if it is one,
  otherwise with the first terminal named. Check this if you probe `v(out)`; `keep=` changes it. The new nets are `out_w1`,
  `out_w2` and so on.
- **Ground** of every wire is node 0; the symbols have a `gnd` property.
- **Not modelled:** vias, layer changes, width steps, coupling. A note is printed where layers or widths meet.
  Put your own R and L in the schematic for vias.

Numbers must be plain; parameters such as `length={x}` are not supported.
