"""Main generator: takes a Spec and writes all UVM files."""
from __future__ import annotations
import time
from pathlib import Path

from spec import Spec
from templates import (T_DRIVER, T_ENV, T_IF, T_MONITOR, T_SB,
                       T_TOP, T_TXN, _decl)

def generate(spec: Spec, outdir) -> dict:
    spec.validate()
    t0 = time.perf_counter()
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    ins  = [s for s in spec.signals if s.dir == "input"]
    outs = [s for s in spec.signals if s.dir == "output"]
    files = {
        f"{spec.dut}_if.sv": T_IF.substitute(
            dut=spec.dut, clock=spec.clock, reset=spec.reset,
            decls="\n".join(_decl(s) for s in spec.signals)),
        f"{spec.dut}_txn.sv": T_TXN.substitute(
            dut=spec.dut,
            fields="\n".join(
                ("  rand " if s in ins else "  ") +
                (f"bit [{s.width-1}:0] {s.name};" if s.width > 1
                 else f"bit {s.name};") for s in spec.signals)),
        f"{spec.dut}_driver.sv": T_DRIVER.substitute(
            dut=spec.dut, clock=spec.clock,
            drive="\n".join(f"      vif.{s.name} <= req.{s.name};" for s in ins)),
        f"{spec.dut}_monitor.sv": T_MONITOR.substitute(
            dut=spec.dut, clock=spec.clock,
            sample="\n".join(f"      t.{s.name} = vif.{s.name};"
                             for s in spec.signals)),
        f"{spec.dut}_scoreboard.sv": T_SB.substitute(
            dut=spec.dut,
            coverpoints="\n".join(f"    cp_{s.name}: coverpoint t.{s.name};"
                                  for s in ins)),
        f"{spec.dut}_env.sv": T_ENV.substitute(dut=spec.dut,
                                               num_txns=spec.num_txns),
        "tb_top.sv": T_TOP.substitute(
            dut=spec.dut, clock=spec.clock, reset=spec.reset,
            conns="".join(f", .{s.name}(vif.{s.name})" for s in spec.signals)),
    }
    pkg = (f"package {spec.dut}_pkg;\n  import uvm_pkg::*;\n"
           '  `include "uvm_macros.svh"\n' +
           "".join(f'  `include "{n}"\n' for n in files
                   if n not in (f"{spec.dut}_if.sv", "tb_top.sv")) +
           "endpackage\n")
    files[f"{spec.dut}_pkg.sv"] = pkg
    for name, text in files.items():
        (out / name).write_text(text)
    return {"files": sorted(files),
            "total_lines": sum(t.count("\n") for t in files.values()),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2)}

def coverage_feedback(report: dict) -> list:
    """Given {bin: hit_count}, suggest next sequences for unhit bins.
    Deterministic heuristic; an LLM policy can replace this ranking."""
    unhit = [b for b, hits in sorted(report.items()) if hits == 0]
    return [f"add directed/random sequence targeting bin '{b}'" for b in unhit]

