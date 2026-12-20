"""Top file / CLI entry for UVM testbench generator.

I split the code into 3 parts:
  spec.py      - Signal and Spec classes (input checking)
  templates.py - SystemVerilog templates
  generator.py - generate() and coverage_feedback()

This file just joins them together, so old imports like
"from uvm_gen import Spec, generate" still work.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from spec import Signal, Spec
from generator import generate, coverage_feedback

__all__ = ["Signal", "Spec", "generate", "coverage_feedback"]

if __name__ == "__main__":
    spec = Spec.from_json(sys.argv[1])
    print(json.dumps(generate(spec, sys.argv[2]), indent=2))
