"""Spec-driven UVM testbench generator (skeleton, stdlib only).

Input : JSON spec {dut, clock, reset, signals:[{name,width,dir}], transactions}
Output: interface, txn, driver, monitor, scoreboard, agent, env, test, tb_top
        SystemVerilog files rendered from templates.
Also: coverage-feedback helper that reads a coverage JSON report and
suggests which bins/sequences to add next (the feedback loop hook where
an LLM/heuristic policy plugs in).
"""
from __future__ import annotations
import json, re, time
from dataclasses import dataclass, field
from pathlib import Path
from string import Template

@dataclass
class Signal:
    name: str
    width: int = 1
    dir: str = "input"          # input | output (from DUT perspective)
    def __post_init__(self):
        if not re.fullmatch(r"[a-zA-Z_]\w*", self.name):
            raise ValueError(f"bad signal name {self.name!r}")
        if self.width < 1:
            raise ValueError("width must be >= 1")
        if self.dir not in ("input", "output"):
            raise ValueError("dir must be input/output")

@dataclass
class Spec:
    dut: str
    clock: str = "clk"
    reset: str = "rst_n"
    signals: list = field(default_factory=list)
    num_txns: int = 500
    @classmethod
    def from_json(cls, path):
        d = json.loads(Path(path).read_text())
        sigs = [Signal(**s) for s in d.pop("signals", [])]
        return cls(signals=sigs, **d)
    def validate(self):
        if not re.fullmatch(r"[a-zA-Z_]\w*", self.dut):
            raise ValueError("bad dut name")
        names = [s.name for s in self.signals]
        if len(names) != len(set(names)):
            raise ValueError("duplicate signal names")
        if not any(s.dir == "input" for s in self.signals):
            raise ValueError("need at least one DUT input to drive")
        return self

def _decl(s: Signal) -> str:
    return f"  logic [{s.width-1}:0] {s.name};" if s.width > 1 else f"  logic {s.name};"

T_IF = Template("""interface ${dut}_if(input logic ${clock});
  logic ${reset};
${decls}
endinterface
""")
T_TXN = Template("""class ${dut}_txn extends uvm_sequence_item;
${fields}
  constraint c_default { /* TODO: add protocol constraints */ }
  `uvm_object_utils(${dut}_txn)
  function new(string name="${dut}_txn"); super.new(name); endfunction
endclass
""")
T_DRIVER = Template("""class ${dut}_driver extends uvm_driver #(${dut}_txn);
  `uvm_component_utils(${dut}_driver)
  virtual ${dut}_if vif;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual ${dut}_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","${dut}_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    forever begin
      seq_item_port.get_next_item(req);
      @(posedge vif.${clock});
${drive}
      seq_item_port.item_done();
    end
  endtask
endclass
""")
T_MONITOR = Template("""class ${dut}_monitor extends uvm_monitor;
  `uvm_component_utils(${dut}_monitor)
  virtual ${dut}_if vif;
  uvm_analysis_port #(${dut}_txn) ap;
  function new(string name, uvm_component parent);
    super.new(name,parent); ap = new("ap", this);
  endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    if (!uvm_config_db#(virtual ${dut}_if)::get(this,"","vif",vif))
      `uvm_fatal("NOVIF","${dut}_if not set")
  endfunction
  task run_phase(uvm_phase phase);
    ${dut}_txn t;
    forever begin
      @(posedge vif.${clock});
      t = ${dut}_txn::type_id::create("t");
${sample}
      ap.write(t);
    end
  endtask
endclass
""")
T_SB = Template("""class ${dut}_scoreboard extends uvm_scoreboard;
  `uvm_component_utils(${dut}_scoreboard)
  uvm_analysis_imp #(${dut}_txn, ${dut}_scoreboard) imp;
  int unsigned checks, errors;
  covergroup cg_${dut} with function sample(${dut}_txn t);
${coverpoints}
  endgroup
  function new(string name, uvm_component parent);
    super.new(name,parent); imp = new("imp", this); cg_${dut} = new();
  endfunction
  function void write(${dut}_txn t);
    cg_${dut}.sample(t);
    checks++;
    // TODO: reference-model prediction + comparison
  endfunction
  function void report_phase(uvm_phase phase);
    `uvm_info("SB", $$sformatf("checks=%0d errors=%0d coverage=%.1f%%",
              checks, errors, cg_${dut}.get_coverage()), UVM_LOW)
  endfunction
endclass
""")
T_ENV = Template("""class ${dut}_agent extends uvm_agent;
  `uvm_component_utils(${dut}_agent)
  uvm_sequencer #(${dut}_txn) sqr;
  ${dut}_driver drv; ${dut}_monitor mon;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    sqr = uvm_sequencer#(${dut}_txn)::type_id::create("sqr", this);
    drv = ${dut}_driver::type_id::create("drv", this);
    mon = ${dut}_monitor::type_id::create("mon", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    drv.seq_item_port.connect(sqr.seq_item_export);
  endfunction
endclass

class ${dut}_env extends uvm_env;
  `uvm_component_utils(${dut}_env)
  ${dut}_agent agent; ${dut}_scoreboard sb;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    agent = ${dut}_agent::type_id::create("agent", this);
    sb = ${dut}_scoreboard::type_id::create("sb", this);
  endfunction
  function void connect_phase(uvm_phase phase);
    agent.mon.ap.connect(sb.imp);
  endfunction
endclass

class ${dut}_random_seq extends uvm_sequence #(${dut}_txn);
  `uvm_object_utils(${dut}_random_seq)
  int unsigned n = ${num_txns};
  function new(string name="${dut}_random_seq"); super.new(name); endfunction
  task body();
    repeat (n) begin
      req = ${dut}_txn::type_id::create("req");
      start_item(req);
      if (!req.randomize()) `uvm_error("SEQ","randomize failed")
      finish_item(req);
    end
  endtask
endclass

class ${dut}_test extends uvm_test;
  `uvm_component_utils(${dut}_test)
  ${dut}_env env;
  function new(string name, uvm_component parent); super.new(name,parent); endfunction
  function void build_phase(uvm_phase phase);
    super.build_phase(phase);
    env = ${dut}_env::type_id::create("env", this);
  endfunction
  task run_phase(uvm_phase phase);
    ${dut}_random_seq seq;
    phase.raise_objection(this);
    seq = ${dut}_random_seq::type_id::create("seq");
    seq.start(env.agent.sqr);
    phase.drop_objection(this);
  endtask
endclass
""")
T_TOP = Template("""module tb_top;
  import uvm_pkg::*;
  logic ${clock} = 0;
  always #5 ${clock} = ~${clock};
  ${dut}_if vif(${clock});
  ${dut} dut (.${clock}(${clock}), .${reset}(vif.${reset})${conns});
  initial begin
    vif.${reset} = 0;
    uvm_config_db#(virtual ${dut}_if)::set(null, "*", "vif", vif);
    #23 vif.${reset} = 1;
    run_test("${dut}_test");
  end
endmodule
""")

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

if __name__ == "__main__":
    import sys
    spec = Spec.from_json(sys.argv[1])
    print(json.dumps(generate(spec, sys.argv[2]), indent=2))
