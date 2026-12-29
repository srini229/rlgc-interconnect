# Demo: 80 GHz cascode stage in IHP SG13G2

    export PDK_ROOT=/path/to/IHP-Open-PDK PDK=ihp-sg13g2
    python examples/ihp_sg13g2/run_demo.py

It needs ngspice (tested with 42). xschem is optional: without it only the netlist version runs. Only the HBT and capacitor models
of the PDK are used, so no compiled OSDI models are needed.

`amp.sch` is the circuit with ideal inductors. Its WIRES block says what the layout will be. `amp.sp` is its netlist.

![The schematic with the wires in a text block](amp.png)

`amp_symbols.sch` is the same circuit drawn with the interconnect symbols:

![The same circuit with interconnect symbols](amp_symbols.png)

By hand, for the schematic:

    python -m rlgc annotate models/sg13g2.json examples/ihp_sg13g2/amp.sch -o amp_wires.sp
    ngspice amp_wires.sp        # with the .spiceinit of the PDK

## Result

| at 80 GHz | S21 dB | S11 dB | S22 dB | peak gain |
|---|---|---|---|---|
| as drawn, ideal inductors | 11.2 | -19.3 | -7.3 | 12.2 dB at 66.5 GHz |
| with the predicted wires | 10.4 | -16.8 | -9.6 | 10.9 dB at 70 GHz |

Both ways of annotating give the same result. The netlists, `sparam.csv` and `sparam.png` are in `results/`.

This is an example of the method, not a tuned amplifier. Supplies are perfect grounds, and vias and the wiring
inside the transistor cell are left out. The transistors run at a fixed temperature rise (`selft=0 dtemp=...`, 0.7 mA per
finger), because ngspice 42 treats self-heating differently in AC and transient runs.
