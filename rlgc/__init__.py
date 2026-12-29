"""RLGC interconnect model from S-parameters in CSV files, and its SPICE side. Command line: python -m rlgc"""
import json, os

def load(path):
    """Read a model written by `rlgc train`."""
    return json.load(open(path))

XSCHEM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'xschem')
