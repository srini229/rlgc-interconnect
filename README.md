# RLGC interconnect model, with SPICE annotation

Give it S-parameters of a few lines, corners and junctions in a CSV file, from any EM tool. It fits an RLGC model that
predicts other widths and lengths, and puts the predicted interconnect into your SPICE netlist or xschem schematic.
[docs/extraction](docs/extraction/README.md) shows the expressions behind it on one worked example.
A trained model for IHP SG13G2 (TopMetal2 down to Metal3, 1 to 120 GHz) and its EM data are included.

## Install

    pip install -e .            # numpy, scipy, pandas; ngspice is needed to simulate, xschem only for schematics

## From CSV to a simulated circuit

    # 1. train: only CSV files go in
    python -m rlgc train data/lines.csv data/stubs.csv --out models/sg13g2.json --test data/holdout.csv

    # 2. predict one piece: R, L, G, C, S-parameters, and a subcircuit
    python -m rlgc predict models/sg13g2.json --layer TopMetal2 --width 6 --length 110 --freq 40,80,100 --spice line.sp

    # 3. put the wires into a design and simulate it
    python -m rlgc annotate models/sg13g2.json amp.sp  -o amp_wires.sp      # or amp.sch, from xschem
    ngspice amp_wires.sp

For step 3 the design says what its wires are, in comment lines that other tools ignore:

    *rlgc default layer=TopMetal2 width=4
    *rlgc line net=out length=120
    *rlgc line replace=L2 length=150 bends=1

The full description, with junctions and the xschem symbols, is in [docs/ANNOTATE.md](docs/ANNOTATE.md).

## Demo on the IHP open PDK

    export PDK_ROOT=/path/to/IHP-Open-PDK PDK=ihp-sg13g2
    python examples/ihp_sg13g2/run_demo.py

An 80 GHz cascode stage with npn13G2 transistors, simulated as drawn and with its wires. See
[examples/ihp_sg13g2](examples/ihp_sg13g2/README.md).

![S-parameters of the demo, ideal and with wires](examples/ihp_sg13g2/results/sparam.png)

## Subcircuits without a design

    python -m rlgc spice models/sg13g2.json --pieces pieces.csv -o wires.sp   # many pieces, one library file
    python -m rlgc predict models/sg13g2.json --layer Metal5 --width 3 --length 90 --rlgc m5.csv
    python -m rlgc spice --rlgc m5.csv --length 90 -o m5.sp                   # from a table of R, L, G, C per um

The table for the last command can come from any tool. Its columns are `freq_GHz`, `R_ohm_per_um`, `L_H_per_um`,
`G_S_per_um` and `C_F_per_um`. The netlists contain R, L and C only, so they are not tied to ngspice.

## Another technology

Replace the CSV. One row per structure:

| column | meaning |
|---|---|
| `kind` | `line`, `L` or `T` |
| `layer`, `width_um` | metal name (any text) and line width |
| `length_um` | line length; for L and T the arm, junction centre to port |
| `stub_um` | T only, optional: third arm if it differs |
| `S11_re_40GHz`, `S11_im_40GHz`, ... | 50 ohm S-parameters, one pair of columns per frequency; empty cells are allowed for L and T |

`python -m rlgc touchstone` adds an .s2p or .s3p file as a row. What to simulate, per layer:

- lines: at least two lengths (better three) of 20 um or more for each width, and three or four widths that cover the
  range you will use
- L and T: two widths, arms of about 60 um
- the same kind of port on every structure, so that it can be found and removed. The port model is a series R and L and a
  shunt C. De-embedded data works too
- a few lines of other widths and lengths for `--test`

To run the EM here instead, write a small tech file like `em/sg13g2.json`, list the structures in a CSV, and

    pip install palace-solver
    cd em && python run_sweep.py ../data/jobs_lines.csv ../data/lines.csv --tech my_tech.json

## Accuracy and limits

Largest S-parameter error against EM that was not used in training, 1 to 120 GHz: 0.008 for single lines and 0.005 for
whole paths of lines with an L or T. Netlists annotated by `rlgc annotate` and run in ngspice stay within 0.005 of the EM
of those whole paths. Details are in [docs/RESULTS.md](docs/RESULTS.md).

- Each line is alone over a solid ground plane (Metal1 in the SG13G2 data). No coupling between lines, no vias or layer
  changes, no width steps, no metal fill.
- Lines under about 20 um on TopMetal2 are less certain.
- Outside the trained widths, lengths and frequencies the tools warn and extrapolate.

## Files

| | |
|---|---|
| `rlgc/` | the package: `train`, `predict`, `spice`, `annotate`, `netlist` (SPICE parser), `touchstone`, and the xschem symbols |
| `data/`, `models/` | EM results of SG13G2 (`jobs_*.csv` are the structure lists) and the model trained on them |
| `examples/ihp_sg13g2/` | the demo |
| `em/` | the EM runner (AWS Palace); `gemmt_shim.c` is optional and makes the solver faster |
| `checks/` | comparison with other kinds of model, ngspice against EM, arm length study, figure |
| `docs/extraction/` | how R, L, G and C come out of the S-parameters, with a worked example |
| `tests/` | `pip install -e .[test] && pytest` |

## Author and licence

S. Ramprasath, Department of Electrical Engineering, Indian Institute of Technology Madras.

Copyright 2026 Indian Institute of Technology Madras. Apache License 2.0, see [LICENSE](LICENSE). [NOTICE](NOTICE) lists the outside sources: the IHP open PDK and the tools used.
