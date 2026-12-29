"""python -m rlgc <command> [options]; add -h to a command for its options.

  train       fit the model from CSV files of S-parameters
  predict     R, L, G, C, S-parameters and a subcircuit of one line, L corner or T junction
  spice       a library of subcircuits from a list of pieces, or one line from an RLGC table
  annotate    put the interconnect named in a netlist or xschem schematic into it, ready to simulate
  touchstone  add an .s2p or .s3p file to a training CSV
"""
import importlib, sys

def main():
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    if c not in ('train', 'predict', 'spice', 'annotate', 'touchstone'): print(__doc__); raise SystemExit(0 if c in ('', '-h', '--help') else 2)
    importlib.import_module('rlgc.'+c).main(sys.argv[2:])

if __name__ == '__main__': main()
